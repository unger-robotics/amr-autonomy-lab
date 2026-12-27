#!/usr/bin/env python3
"""Wähle die Fahrquelle und filtere ihren Sollwert für /cmd_vel (SIA-15).

Die manuelle Führung bleibt bis zur ausdrücklichen Rückgabe erhalten.
Kante und Notstopp sperren jede Bewegung. Der Abstand und das Alter der
Sensorwerte begrenzen ausschließlich positive Längsgeschwindigkeiten.
"""

from __future__ import annotations

import math
import signal
import struct
import time
from enum import Enum, auto

import rclpy
from action_msgs.msg import GoalStatus, GoalStatusArray
from geometry_msgs.msg import Twist
from nav2_msgs.action import NavigateThroughPoses, NavigateToPose
from rclpy.duration import Duration
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
from rclpy.signals import SignalHandlerOptions
from sensor_msgs.msg import Range
from std_msgs.msg import Bool, String
from std_srvs.srv import Trigger

# Hoechste Wartezeit auf die Bestaetigung des finalen Stopps
FINAL_STOP_ACK_S = 0.5
# Aeltere Sensorwerte gelten als ausgefallen (/cliff kommt mit 20 Hz, /range/front mit 10 Hz)
SENSOR_TIMEOUT_S = 0.5
# Fahrbefehle aus Nav2 gelten nur, solange eine dieser Aktionen ein Ziel verfolgt
NAV_ACTIONS = {
    "navigate_to_pose": NavigateToPose,
    "navigate_through_poses": NavigateThroughPoses,
}
# Lebenszeichen des bt_navigator: Rueckmeldung zum laufenden Ziel, 100 Hz (bt_loop_duration 10 ms)
NAV_FEEDBACK_TIMEOUT_S = 0.5
ACTIVE_GOAL = (
    GoalStatus.STATUS_ACCEPTED,
    GoalStatus.STATUS_EXECUTING,
)


class CommandSource(Enum):
    """Unterscheide die Berechtigung von der tatsächlich ausgegebenen Bewegung."""

    NAVIGATION = auto()
    MANUAL = auto()


def _range_float32(distance_m: float) -> float:
    """Vergleiche die Grenzen im selben Zahlenformat wie sensor_msgs/Range."""
    return struct.unpack("f", struct.pack("f", distance_m))[0]


def _moves(command: Twist) -> bool:
    """Prüfe die ebenen Geschwindigkeiten in m/s und die Gierrate in rad/s."""
    return bool(command.linear.x or command.linear.y or command.angular.z)


class CliffSafetyNode(Node):
    """Sicherheitsknoten: blockiert Fahrbefehle bei Cliff-Erkennung."""

    def __init__(self) -> None:
        super().__init__("cliff_safety_node")

        # Zustand
        self._cliff_detected = False
        self._obstacle_too_close = False
        self._estop_active = False
        self._is_moving = False
        self._is_moving_forward = False
        # Lokale Empfangszeit, unabhaengig von /clock und der Uhr des Sensor-Knotens
        self._received_at_s: dict[str, float | None] = {"/cliff": None, "/range/front": None}
        self._sensors_stale = True
        self._active_source = CommandSource.NAVIGATION
        self._manual_stop_received = False
        # DDS-Sendezeiten auf demselben Rechner. Keine Dauer mit dieser Uhr messen.
        self._cleared_at_ns = 0
        self._requires_controller = False
        self._new_controller_cmd_ns: int | None = None
        self._active_goals: dict[str, set[bytes]] = {}
        self._nav_feedback_at_s: dict[tuple[str, bytes], float] = {}
        self._nav_block_logged: str | None = None  # Zuletzt gemeldeter Sperrgrund

        # Ultraschall-Schwellen (Hysterese)
        self._obstacle_stop_m = _range_float32(0.10)  # Stopp bei < 100 mm
        self._obstacle_clear_m = _range_float32(0.14)  # Freigabe bei > 140 mm

        # QoS: Best-Effort fuer Sensor-Daten (Cliff), Reliable fuer cmd_vel
        qos_sensor = QoSProfile(depth=10, reliability=ReliabilityPolicy.BEST_EFFORT)
        qos_reliable = QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE)
        # Wie der Aktionsserver: Der letzte Stand kommt auch nach einem spaeteren Start an
        qos_status = QoSProfile(
            depth=1,
            reliability=ReliabilityPolicy.RELIABLE,
            durability=DurabilityPolicy.TRANSIENT_LOCAL,
        )

        # Subscriber
        self.create_subscription(Bool, "/cliff", self._cliff_callback, qos_sensor)
        self.create_subscription(Range, "/range/front", self._range_callback, qos_sensor)
        # /cmd_vel_nav dient nur als Frischenachweis vor dem velocity_smoother.
        self.create_subscription(Twist, "/cmd_vel_nav", self._controller_callback, qos_reliable)
        self.create_service(Trigger, "~/release_to_nav", self._release_to_nav)
        self.create_subscription(Twist, "/nav_cmd_vel", self._nav_cmd_vel_callback, qos_reliable)
        self.create_subscription(
            Twist, "/dashboard_cmd_vel", self._dashboard_cmd_vel_callback, qos_reliable
        )
        self.create_subscription(Bool, "/emergency_stop", self._estop_callback, 10)
        for action, action_type in NAV_ACTIONS.items():
            self.create_subscription(
                GoalStatusArray,
                f"/{action}/_action/status",
                lambda msg, action=action: self._nav_status_callback(action, msg),
                qos_status,
            )
            self.create_subscription(
                action_type.Impl.FeedbackMessage,
                f"/{action}/_action/feedback",
                lambda msg, action=action: self._nav_feedback_callback(
                    action, bytes(msg.goal_id.uuid)
                ),
                QoSProfile(depth=1, reliability=ReliabilityPolicy.BEST_EFFORT),
            )

        # Publisher
        self._cmd_vel_pub = self.create_publisher(Twist, "/cmd_vel", 10)
        self._audio_pub = self.create_publisher(String, "/audio/play", 10)

        # 20 Hz Timer fuer Null-Twist bei aktivem Cliff-Stopp
        self._safety_timer = self.create_timer(0.05, self._safety_timer_callback)

        self.get_logger().info(
            "Cliff-Safety-Node gestartet. Ueberwache /cliff und /range/front "
            f"(Stopp < {self._obstacle_stop_m * 1000:.0f} mm, "
            f"Freigabe > {self._obstacle_clear_m * 1000:.0f} mm). "
            "Vorwaertsfahrt gesperrt, bis beide Sensorwerte eintreffen. "
            "Nav2-Fahrbefehle nur bei aktivem Navigationsziel und laufendem Navigator."
        )

    def _cliff_callback(self, msg: Bool) -> None:
        """Stoppe bei erkannter Kante und melde den Alarm einmalig."""
        self._received_at_s["/cliff"] = time.monotonic()
        if msg.data and not self._cliff_detected:
            # Cliff neu erkannt
            self._cliff_detected = True
            self._publish(Twist())
            self.get_logger().warn("CLIFF ERKANNT! Fahrbefehle blockiert.")

            # Die Flanke löst den Alarm genau einmal aus.
            alarm_msg = String()
            alarm_msg.data = "cliff_alarm"
            self._audio_pub.publish(alarm_msg)

        elif not msg.data and self._cliff_detected:
            # Cliff aufgehoben
            self._cliff_detected = False
            self._require_fresh_commands()
            self.get_logger().info("Cliff aufgehoben. Übrige Sperren bleiben wirksam.")

    def _range_callback(self, msg: Range) -> None:
        """Aktualisiere die Hysterese mit dem Frontabstand in Metern."""
        distance_m = msg.range
        if not math.isfinite(distance_m):
            self._received_at_s["/range/front"] = None
            if self._is_moving_forward:
                self._publish(Twist())
            return
        self._received_at_s["/range/front"] = time.monotonic()
        distance_m = _range_float32(distance_m)
        if distance_m < self._obstacle_stop_m and not self._obstacle_too_close:
            self._obstacle_too_close = True
            if self._is_moving_forward:
                self._publish(Twist())
            self.get_logger().warn(
                f"HINDERNIS bei {distance_m * 1000:.0f} mm! Vorwaertsfahrt blockiert."
            )
        elif distance_m > self._obstacle_clear_m and self._obstacle_too_close:
            self._obstacle_too_close = False
            self.get_logger().info("Hindernis frei. Übrige Sperren bleiben wirksam.")

    def _estop_callback(self, msg: Bool) -> None:
        """Sperre bei Notstopp beide Quellen unabhängig von der Kante."""
        if msg.data and not self._estop_active:
            self._estop_active = True
            self._publish(Twist())
            self.get_logger().warn("E-STOP aktiv! Alle Fahrbefehle blockiert.")
        elif not msg.data and self._estop_active:
            self._estop_active = False
            self._require_fresh_commands()
            self.get_logger().info("E-Stop aufgehoben. Übrige Sperren bleiben wirksam.")

    @property
    def _hard_blocked(self) -> bool:
        """True wenn Cliff oder E-Stop aktiv (alle Richtungen blockiert)."""
        return self._cliff_detected or self._estop_active

    def _stale_topics(self) -> list[str]:
        """Sensor-Topics ohne aktuellen Wert."""
        now_s = time.monotonic()
        return [
            topic
            for topic, received_at_s in self._received_at_s.items()
            if received_at_s is None or now_s - received_at_s > SENSOR_TIMEOUT_S
        ]

    @property
    def _is_forward_blocked(self) -> bool:
        """Sperre positive Längsgeschwindigkeiten bei Hindernis oder Messausfall."""
        return self._obstacle_too_close or bool(self._stale_topics())

    def _is_blocked(self, command: Twist) -> bool:
        """Wende dieselben Sperren auf jede ausgewählte Quelle an."""
        return self._hard_blocked or (command.linear.x > 0 and self._is_forward_blocked)

    def _nav_status_callback(self, action: str, msg: GoalStatusArray) -> None:
        """Verwirf alte Ziel-IDs und stoppe beim Ende des letzten gültigen Ziels."""
        active_ids = {
            bytes(goal.goal_info.goal_id.uuid)
            for goal in msg.status_list
            if goal.status in ACTIVE_GOAL
        }
        for previous_id in self._active_goals.get(action, set()) - active_ids:
            self._nav_feedback_at_s.pop((action, previous_id), None)
        self._active_goals[action] = active_ids
        self._stop_blocked_nav()

    def _nav_feedback_callback(self, action: str, goal_id: bytes) -> None:
        """Ordne die Rückmeldung ausschließlich ihrer Aktion und Ziel-ID zu."""
        if goal_id in self._active_goals.get(action, set()):
            self._nav_feedback_at_s[action, goal_id] = time.monotonic()

    def _nav_block_reason(self) -> str | None:
        """Liefere den Sperrgrund für Nav2 oder None bei gültiger Rückmeldung."""
        if not any(self._active_goals.values()):
            return "ohne aktives Navigationsziel"
        oldest_s = time.monotonic() - NAV_FEEDBACK_TIMEOUT_S
        if any(received_s >= oldest_s for received_s in self._nav_feedback_at_s.values()):
            return None
        return f"ohne Rueckmeldung des Navigators seit mehr als {NAV_FEEDBACK_TIMEOUT_S:.1f} s"

    def _publish(self, command: Twist) -> None:
        """Merke nur die Richtung einer tatsächlichen Ausgabe, keinen Sollwert."""
        self._cmd_vel_pub.publish(command)
        self._is_moving = _moves(command)
        self._is_moving_forward = command.linear.x > 0

    def _stop_blocked_nav(self) -> None:
        """Stoppe beim Verlust des Ziels oder seiner aktuellen Rückmeldung."""
        if self._active_source is CommandSource.NAVIGATION and self._nav_block_reason():
            self._new_controller_cmd_ns = None
            if self._is_moving:
                self._publish(Twist())

    def _release_to_nav(
        self, _request: Trigger.Request, response: Trigger.Response
    ) -> Trigger.Response:
        """Gib nach manuellem Nullbefehl und gültigem Ziel an Nav2 zurück.

        Args:
            _request: Leere, ausdrückliche Anforderung über den ROS-Dienst.
            response: Dienstantwort mit Erfolg und Begründung.

        Returns:
            Entscheidung ohne Fahrbefehl. Eine Ablehnung speichert keinen Auftrag.
        """
        response.success = False
        if self._active_source is not CommandSource.MANUAL or not self._manual_stop_received:
            response.message = "Zuerst manuell anhalten."
        elif self._hard_blocked or self._is_forward_blocked:
            response.message = "Sicherheitssperre oder fehlende Sensorwerte."
        elif reason := self._nav_block_reason():
            response.message = f"Keine Übergabe {reason}."
        else:
            self._active_source = CommandSource.NAVIGATION
            self._require_fresh_commands()
            self._manual_stop_received = False
            response.success = True
            response.message = "Nav2 freigegeben. Warte auf neuen Reglerbefehl."
        return response

    def _require_fresh_commands(self) -> None:
        """Verwerfe alle vor Freigabe gesendeten Bewegungen beider Quellen."""
        self._cleared_at_ns = time.time_ns()
        self._requires_controller = True
        self._new_controller_cmd_ns = None

    def _is_fresh(self, sent_ns: int) -> bool:
        """Vergleiche den DDS-Sendezeitpunkt mit der letzten Freigabe auf diesem Host."""
        return not self._cleared_at_ns or self._cleared_at_ns < sent_ns <= time.time_ns()

    def _controller_callback(self, msg: Twist, info: dict) -> None:
        """Erkenne neue Eingaben vor dem Glätter, ohne sie weiterzuleiten."""
        if not self._requires_controller or self._active_source is CommandSource.MANUAL:
            return
        sent_ns = info["source_timestamp"]
        if not self._is_fresh(sent_ns) or self._hard_blocked or self._nav_block_reason():
            return
        if not _moves(msg):
            self._new_controller_cmd_ns = None
        elif self._new_controller_cmd_ns is None:
            # Der erste neue Eingang reicht. Ein schnellerer Regler darf den
            # zeitlich nachfolgenden Glätter nicht ständig überholen.
            self._new_controller_cmd_ns = sent_ns

    def _navigation_ready(self, sent_ns: int) -> bool:
        """Verlange ein aktives Ziel und nach Freigabe eine neue Glättereingabe."""
        reason = self._nav_block_reason()
        if reason:
            if reason != self._nav_block_logged:
                self._nav_block_logged = reason
                self.get_logger().warn(f"Nav2-Fahrbefehl {reason} gesperrt.")
            return False
        self._nav_block_logged = None
        if not self._is_fresh(sent_ns):
            return False
        return not self._requires_controller or (
            self._new_controller_cmd_ns is not None and self._new_controller_cmd_ns < sent_ns
        )

    def _nav_cmd_vel_callback(self, msg: Twist, info: dict) -> None:
        """Filtere auch Nullbefehle der nachrangigen Quelle bei manueller Führung."""
        if self._active_source is CommandSource.MANUAL:
            return
        if _moves(msg) and not self._navigation_ready(info["source_timestamp"]):
            return
        self._apply_selected_command(msg)
        if self._is_moving:
            self._requires_controller = False

    def _dashboard_cmd_vel_callback(self, msg: Twist, info: dict) -> None:
        """Übernimm sofort, auch bei Nullbefehl oder gesperrter Fahrtrichtung."""
        if _moves(msg) and not self._is_fresh(info["source_timestamp"]):
            return
        self._active_source = CommandSource.MANUAL
        self._manual_stop_received = not _moves(msg)
        self._apply_selected_command(msg)

    def _apply_selected_command(self, command: Twist) -> None:
        """Beende eine alte Bewegung, wenn ihr Nachfolger gesperrt ist."""
        if not self._is_blocked(command):
            self._publish(command)
        elif self._is_moving:
            self._publish(Twist())

    def _safety_timer_callback(self) -> None:
        """Prüfe alle 50 ms die Sperren und das Alter der Eingänge."""
        if self._hard_blocked:
            self._publish(Twist())
        self._stop_blocked_nav()

        stale = self._stale_topics()
        if stale and self._is_moving_forward:
            self._publish(Twist())
        if stale and not self._sensors_stale:
            self._sensors_stale = True
            self.get_logger().warn(
                f"Kein aktueller Wert von {' und '.join(stale)} seit mehr als "
                f"{SENSOR_TIMEOUT_S:.1f} s! Vorwaertsfahrt blockiert."
            )
        elif not stale and self._sensors_stale:
            self._sensors_stale = False
            self.get_logger().info("Sensorwerte aktuell. Uebrige Sperren bleiben wirksam.")

    def send_final_stop(self) -> None:
        """Finaler Null-Twist beim Herunterfahren, solange der Kontext noch gueltig ist."""
        if not self.context.ok():
            return
        # Erst stoppen, dann melden: Die Logausgabe kann auf den Datentraeger warten.
        self._publish(Twist())
        self.get_logger().info("Shutdown: Finaler Stopp-Befehl gesendet.")
        # Ohne das Warten geht der Nullbefehl vereinzelt verloren, weil der Knoten den Publisher
        # gleich danach abbaut. Fehler beim Warten duerfen das Beenden nicht aufhalten.
        try:
            if not self._cmd_vel_pub.wait_for_all_acked(Duration(seconds=FINAL_STOP_ACK_S)):
                self.get_logger().warning("Finaler Stopp nicht von allen Empfaengern bestaetigt.")
        except Exception as e:
            self.get_logger().warning(f"Bestaetigung des finalen Stopps nicht pruefbar: {e}")


def _raise_keyboard_interrupt(_signum, _frame):
    raise KeyboardInterrupt


def main(args: list[str] | None = None) -> None:
    """Starte die Sicherheitslogik und stoppe vor dem Abbau des ROS-Kontexts."""
    # Eigene Signalbehandlung statt der von rclpy: Der rclpy-Handler faehrt den
    # Kontext bei SIGINT sofort herunter, danach laesst sich der finale
    # Null-Twist nicht mehr senden (on_shutdown-Callbacks laufen erst nach
    # rcl_shutdown). SIGTERM (Eskalation von ros2 launch) und SIGHUP (launch am
    # Terminal weggefallen) wie SIGINT behandeln.
    rclpy.init(args=args, signal_handler_options=SignalHandlerOptions.NO)
    signal.signal(signal.SIGTERM, _raise_keyboard_interrupt)
    signal.signal(signal.SIGHUP, _raise_keyboard_interrupt)
    node = CliffSafetyNode()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        # Weitere Signale (Strg+C im Terminal und SIGINT von ros2 launch kommen
        # beide an) duerfen das Aufraeumen nicht unterbrechen.
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        signal.signal(signal.SIGHUP, signal.SIG_IGN)
        node.send_final_stop()
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
