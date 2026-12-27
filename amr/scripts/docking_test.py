#!/usr/bin/env python3
"""
Docking-Validierungstest fuer AMR.

Prüft standardmäßig zehn Versuche interaktiv oder drei im Automatikmodus.
FA-16 verlangt mindestens 80 % Erfolg und je Erfolg weniger als 2 cm Versatzbetrag.

Ablauf pro Versuch:
  1. Benutzer positioniert Roboter manuell (~1.5 m vor Marker)
  2. Kamera erkennt ArUco-Marker und steuert Roboter darauf zu
  3. Bei erfüllter Dreifachbedingung stoppen und DOCKED melden
  4. Versatz derselben Schätzung und Orientierung protokollieren
  5. Im Automatikmodus beginnt der nächste Versuch nach 3 s Wartezeit.

Zustaende:
  SEARCHING   — Marker nicht sichtbar, Roboter dreht sich um Hochachse suchend.
                Nach Ruecksetzen wegen Fehlausrichtung ebenfalls SEARCHING.
  APPROACHING — Marker sichtbar, Kamera steuert Richtung, Roboter faehrt vor.
                Bei kurzem Marker-Verlust: Drehung um Hochachse bis Marker
                wieder sichtbar, dann geradeaus weiter.
  DOCKED      — Dreifach-Bedingung erfuellt: Ultraschall <= 0.30 m UND
                Marker aktuell sichtbar UND lateraler Versatz <= 5 cm.
                Roboter stoppt (Erfolg).
  TIMEOUT     — 60 s ohne Docking (Fehlschlag)

Fehlausrichtungs-Recovery:
  Wenn Ultraschall nah aber Marker nicht sichtbar oder Versatz > 5 cm:
  Roboter setzt 1.5 s zurueck, wechselt zu SEARCHING, dreht um Hochachse
  bis Marker wieder per Kamera erkannt wird, dann erneute Anfahrt.

Topics:
  - Subscribes: /camera/image_raw, /odom, /range/front
  - Publiziert auf /dashboard_cmd_vel

Ergebnis: Markdown-Tabelle + JSON-Export (docking_results.json)
"""

# SIA-15: Im Prüfmodus belegt genau ein Werkzeug den manuellen Eingang.
# Ein direkt auf /cmd_vel umgeleiteter Einzelversuch zählt nicht als Systemnachweis.

import argparse
import contextlib
import math
import os
import signal
import statistics
import time
from pathlib import Path
from typing import TYPE_CHECKING

import cv2
import numpy as np
import rclpy
from cv_bridge import CvBridge
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.signals import SignalHandlerOptions
from rclpy.utilities import remove_ros_args
from sensor_msgs.msg import Image, Range

# Dieselben Quellen laufen direkt im Skriptordner und über den ROS-Paketeinstieg.
if TYPE_CHECKING or not __package__:
    import validation_results as validation

    from amr_utils import quaternion_to_yaw
else:
    from my_bot import validation_results as validation
    from my_bot.amr_utils import quaternion_to_yaw

# ArUco-Marker physische Groesse [m] — muss mit gedrucktem Marker uebereinstimmen
MARKER_SIZE_M = 0.10  # 10 cm Seitenlaenge (DICT_4X4_50, ID 0)

# Kamerakalibrierung (IMX296 640x480, aus amr_camera.yaml)
CAMERA_MATRIX = np.array(
    [[864.435907, 0.0, 309.080247], [0.0, 862.648938, 263.741198], [0.0, 0.0, 1.0]]
)
DIST_COEFFS = np.array([-0.573493, 1.144172, -0.009577, -0.000665, -3.194487])

# Akzeptanzkriterium lateraler Versatz
MAX_LATERAL_OFFSET_CM = 2.0
MIN_SUCCESS_PCT = 80.0

# Maximaler lateraler Versatz fuer Docking-Akzeptanz waehrend Anfahrt [cm]
# Wenn Ultraschall nah aber Versatz groesser: zuruecksetzen + neu ausrichten
APPROACH_LIMIT_CM = 5.0


def evaluate_docking(trials: list[dict], planned_trials: int, *, interrupted: bool = False) -> dict:
    """Bewerte alle geplanten Versuche nach FA-16, ohne Ausreißer wegzumitteln.

    Args:
        trials: Protokollierte Versuche mit Nummer, Ausgang und Versatz in Zentimetern.
        planned_trials: Vor dem Lauf festgelegter Nenner einschließlich der Fehlschläge.
        interrupted: Kennzeichne den Lauf als abgebrochen.

    Returns:
        Einzelmessungen, Statistik und gemeinsames Urteil für IT-07.
    """
    successes = [trial for trial in trials if trial.get("erfolg") is True]
    offsets_cm = [
        abs(trial["lat_versatz_cm"])
        for trial in successes
        if validation.is_measurement(trial.get("lat_versatz_cm"))
    ]
    complete = (
        not interrupted
        and planned_trials > 0
        and len(trials) == planned_trials
        and all(
            type(trial.get("versuch")) is int
            and trial["versuch"] == number
            and isinstance(trial.get("erfolg"), bool)
            for number, trial in enumerate(trials, 1)
        )
        and len(offsets_cm) == len(successes)
    )
    success_pct = 100.0 * len(successes) / planned_trials if planned_trials > 0 else 0.0
    max_offset_cm = max(offsets_cm, default=None)
    rate_passed = success_pct >= MIN_SUCCESS_PCT
    offset_passed = (
        max_offset_cm is not None
        and len(offsets_cm) == len(successes)
        and max_offset_cm < MAX_LATERAL_OFFSET_CM
    )
    angles_deg = [
        abs(trial["orient_fehler_deg"])
        for trial in successes
        if validation.is_measurement(trial.get("orient_fehler_deg"))
    ]
    durations_s = [
        trial["dauer_s"] for trial in successes if validation.is_measurement(trial.get("dauer_s"))
    ]
    return {
        "test": "docking",
        "num_versuche": len(trials),
        "planned_trials": planned_trials,
        "versuche": trials,
        "statistik": {
            "erfolgsquote_pct": success_pct,
            "erfolge": len(successes),
            "gesamt": len(trials),
            "valid_offsets": len(offsets_cm),
            "mittlerer_versatz_cm": statistics.fmean(offsets_cm) if offsets_cm else None,
            "max_abs_offset_cm": max_offset_cm,
            "std_versatz_cm": statistics.pstdev(offsets_cm) if offsets_cm else None,
            "mittlerer_orient_deg": statistics.fmean(angles_deg) if angles_deg else None,
            "std_orient_deg": statistics.pstdev(angles_deg) if angles_deg else None,
            "mittlere_dauer_s": statistics.fmean(durations_s) if durations_s else None,
        },
        "akzeptanz": {
            "erfolgsquote_pass": rate_passed,
            "versatz_pass": offset_passed,
            "min_success_pct": MIN_SUCCESS_PCT,
            "max_abs_offset_cm_exclusive": MAX_LATERAL_OFFSET_CM,
        },
        **validation.result_fields(complete, rate_passed and offset_passed),
    }


class DockingTestNode(Node):
    """Fuehrt wiederholte Docking-Tests durch und sammelt Ergebnisse."""

    SEARCHING = "SEARCHING"
    APPROACHING = "APPROACHING"
    DOCKED = "DOCKED"
    TIMEOUT = "TIMEOUT"

    def __init__(self, output_dir: str | Path | None = None, planned_trials: int = 10) -> None:
        super().__init__("docking_test")

        # Ausgabeverzeichnis
        if output_dir is not None:
            self.output_dir = Path(output_dir)
        else:
            self.output_dir = Path(os.path.dirname(os.path.abspath(__file__)))
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Publisher / Subscriber
        self.cmd_pub = self.create_publisher(Twist, "/dashboard_cmd_vel", 10)
        self.image_sub = self.create_subscription(
            Image, "/camera/image_raw", self.image_callback, 10
        )
        self.odom_sub = self.create_subscription(Odometry, "/odom", self.odom_callback, 10)
        self.range_sub = self.create_subscription(Range, "/range/front", self.range_callback, 10)

        # Steuerungsparameter
        self.bridge = CvBridge()
        self.kp_angular = 0.3
        self.approach_speed_mps = 0.08  # m/s Vorwaertsgeschwindigkeit
        self.search_rate_radps = 0.3  # rad/s Suchrotation
        self.target_marker_id = 0
        self.docking_distance_m = 0.30  # Ultraschall-Distanz fuer DOCKED [m]
        self.trial_timeout_s = 60.0
        self.marker_loss_timeout_s = 3.0
        self.planned_trials = planned_trials
        self.cancel_requested = False

        # ArUco Detector (kompatibel mit OpenCV 4.5+)
        self.aruco_dict = cv2.aruco.Dictionary_get(cv2.aruco.DICT_4X4_50)
        self.aruco_params = cv2.aruco.DetectorParameters_create()

        # Test-Zustand
        self.trial_number = 0
        self.state = self.SEARCHING
        self.started_at_s = 0.0
        self.last_marker_at_s = 0.0
        self.last_marker_center_x_px: float | None = None
        self.last_marker_width_px: float | None = None
        self.last_marker_corners: np.ndarray | None = None
        self.image_width_px: int = 0
        self.trial_active = False
        self.backup_until_s = 0.0  # Zeitpunkt bis Rueckwaertsfahrt endet
        self.auto_mode = False

        # Ultraschall-Distanz
        self.range_m = float("inf")

        # Odometrie
        self.odom_yaw = 0.0
        self.odom_yaw_start = 0.0

        # Ergebnisse
        self.trials: list[dict] = []

        self.get_logger().info(f"Docking-Test bereit. {self.planned_trials} Versuche geplant.")
        self.get_logger().info(f"Ausgabeverzeichnis: {self.output_dir}")
        self.get_logger().info(f"Docking-Distanz: {self.docking_distance_m:.2f} m (Ultraschall)")
        self.get_logger().info('Eingabe "s" + Enter im Terminal startet den naechsten Versuch.')

    def range_callback(self, msg):
        """Speichert aktuelle Ultraschall-Distanz. Werte <= min_range werden ignoriert."""
        val = float(msg.range)
        if val > msg.min_range:
            self.range_m = val

    def odom_callback(self, msg):
        """Speichert aktuelle Gier-Orientierung aus Odometrie."""
        q = msg.pose.pose.orientation
        self.odom_yaw = quaternion_to_yaw(q)

    def _check_docked(self):
        """Prueft Dreifach-Bedingung: Ultraschall nah + Marker sichtbar + Versatz akzeptabel."""
        if self.range_m > self.docking_distance_m:
            return False

        marker_is_fresh = (
            self.last_marker_at_s > 0 and (time.monotonic() - self.last_marker_at_s) < 0.5
        )

        if marker_is_fresh and self.last_marker_corners is not None:
            lateral_offset_cm = self._estimate_lateral_offset_cm(self.last_marker_corners)
            if lateral_offset_cm is not None and abs(lateral_offset_cm) <= APPROACH_LIMIT_CM:
                self.state = self.DOCKED
                self.get_logger().info(
                    f"  Versuch {self.trial_number}: DOCKED "
                    f"(Ultraschall: {self.range_m:.2f} m, Versatz: {lateral_offset_cm:.1f} cm)"
                )
                self.stop_robot()
                self.finish_trial(lateral_offset_cm)
                return True
            else:
                offset_text = f"{lateral_offset_cm:.1f}" if lateral_offset_cm is not None else "N/A"
                self.get_logger().warning(
                    f"  Versuch {self.trial_number}: Nah ({self.range_m:.2f} m) "
                    f"aber Versatz {offset_text} cm -> zuruecksetzen + suchen",
                    throttle_duration_sec=2.0,
                )
                self._backup_and_search()
                return False
        else:
            self.get_logger().warning(
                f"  Versuch {self.trial_number}: Ultraschall nah ({self.range_m:.2f} m) "
                f"aber Marker nicht sichtbar -> zuruecksetzen + suchen",
                throttle_duration_sec=2.0,
            )
            self._backup_and_search()
            return False

    def _backup_and_search(self):
        """Faehrt 1.5 s rueckwaerts und wechselt in SEARCHING."""
        self.state = self.SEARCHING
        self.backup_until_s = time.monotonic() + 1.5
        self.last_marker_at_s = 0.0
        cmd = Twist()
        cmd.linear.x = -self.approach_speed_mps
        self.cmd_pub.publish(cmd)

    def image_callback(self, msg):
        """Verarbeitet Kamerabild waehrend aktivem Docking-Versuch."""
        if not self.trial_active:
            return
        if self.state in (self.DOCKED, self.TIMEOUT):
            return

        # Waehrend Rueckwaertsfahrt keine Steuerung
        now_s = time.monotonic()
        if self._expire_trial(now_s):
            return
        if now_s < self.backup_until_s:
            cmd = Twist()
            cmd.linear.x = -self.approach_speed_mps
            self.cmd_pub.publish(cmd)
            return

        try:
            frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding="bgr8")
        except Exception as e:
            self.get_logger().warning(f"CvBridge Fehler: {e}")
            return

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        self.image_width_px = frame.shape[1]
        image_center_x_px = self.image_width_px / 2.0

        corners, ids, _rejected = cv2.aruco.detectMarkers(
            gray, self.aruco_dict, parameters=self.aruco_params
        )

        # Dreifach-Pruefung: Ultraschall nah + Marker sichtbar + Versatz ok
        if self._expire_trial(time.monotonic()) or self._check_docked():
            return

        cmd = Twist()
        marker_visible = ids is not None and self.target_marker_id in ids.flatten()

        if marker_visible:
            # --- Marker sichtbar: Richtung korrigieren + vorwaerts ---
            index = np.where(ids.flatten() == self.target_marker_id)[0][0]
            c = corners[index][0]

            center_x_px = np.mean(c[:, 0])
            marker_width_px = np.max(c[:, 0]) - np.min(c[:, 0])

            self.last_marker_center_x_px = center_x_px
            self.last_marker_width_px = marker_width_px
            self.last_marker_corners = corners[index]
            self.last_marker_at_s = now_s

            error_x = (center_x_px - image_center_x_px) / image_center_x_px

            if self.state == self.SEARCHING:
                self.state = self.APPROACHING
                self.get_logger().info(
                    f"  Versuch {self.trial_number}: Marker erkannt -> APPROACHING"
                )

            yaw_rate_radps = error_x * self.kp_angular
            cmd.angular.z = yaw_rate_radps
            cmd.linear.x = self.approach_speed_mps
            self.get_logger().info(
                f"  center_x_px={center_x_px:.0f} img_center={image_center_x_px:.0f} "
                f"error_x={error_x:.3f} angular_z={yaw_rate_radps:.3f} "
                f"range={self.range_m:.2f}m width={marker_width_px:.0f}px",
                throttle_duration_sec=1.0,
            )

        else:
            # --- Kein Marker sichtbar: Drehung um Hochachse suchen ---
            cmd.angular.z = self.search_rate_radps

        self.cmd_pub.publish(cmd)

    def _estimate_lateral_offset_cm(self, corners: np.ndarray) -> float | None:
        """Berechnet lateralen Versatz in cm via solvePnP mit Kamerakalibrierung."""
        obj_points = np.array(
            [
                [-MARKER_SIZE_M / 2, MARKER_SIZE_M / 2, 0],
                [MARKER_SIZE_M / 2, MARKER_SIZE_M / 2, 0],
                [MARKER_SIZE_M / 2, -MARKER_SIZE_M / 2, 0],
                [-MARKER_SIZE_M / 2, -MARKER_SIZE_M / 2, 0],
            ],
            dtype=np.float64,
        )
        img_points = corners.reshape(4, 2).astype(np.float64)
        success, _rotation_vector, translation_m = cv2.solvePnP(
            obj_points, img_points, CAMERA_MATRIX, DIST_COEFFS
        )
        if not success:
            return None
        # translation_m[0] = lateraler Versatz (x in Kamera-Frame), Meter -> cm
        return float(translation_m[0][0]) * 100.0

    def start_trial(self) -> None:
        """Initialisiert einen neuen Docking-Versuch."""
        if self.trial_active or self.trial_number >= self.planned_trials:
            return
        self.trial_number += 1
        self.state = self.SEARCHING
        self.started_at_s = time.monotonic()
        self.last_marker_at_s = 0.0
        self.last_marker_center_x_px = None
        self.last_marker_width_px = None
        self.last_marker_corners = None
        self.range_m = float("inf")
        self.odom_yaw_start = self.odom_yaw
        self.backup_until_s = 0.0
        self.trial_active = True

        self.get_logger().info(
            f"--- Versuch {self.trial_number}/{self.planned_trials} gestartet ---"
        )

        # Watchdog-Timer fuer Timeout und Marker-Verlust
        self.watchdog_timer = self.create_timer(0.1, self.watchdog_callback)

    def _expire_trial(self, now_s: float) -> bool:
        """Beende den Versuch ab der Frist vor jeder weiteren Andockentscheidung."""
        if now_s - self.started_at_s < self.trial_timeout_s:
            return False
        self.backup_until_s = 0.0
        self.state = self.TIMEOUT
        self.get_logger().warning(
            f"  Versuch {self.trial_number} abgebrochen nach {self.trial_timeout_s:g} s"
        )
        self.stop_robot()
        self.finish_trial()
        return True

    def watchdog_callback(self) -> None:
        """Überwache Frist und Marker unabhängig von der Bildrate."""
        if not self.trial_active or self.state in (self.DOCKED, self.TIMEOUT):
            return
        now_s = time.monotonic()
        if self._expire_trial(now_s) or now_s < self.backup_until_s:
            return
        if self._check_docked():
            return

        if self.state == self.APPROACHING and (
            self.last_marker_at_s > 0
            and (now_s - self.last_marker_at_s) > self.marker_loss_timeout_s
        ):
            self.state = self.SEARCHING
            self.get_logger().warning(
                f"  Versuch {self.trial_number}: Marker verloren -> SEARCHING"
            )

    def finish_trial(self, lateral_offset_cm: float | None = None) -> None:
        """Übernimm den Messwert der Andockentscheidung ohne erneute Schätzung.

        Args:
            lateral_offset_cm: Vorzeichenbehafteter Versatz in cm, bei Timeout ohne Messung.
        """
        # Watchdog-Timer entfernen
        if hasattr(self, "watchdog_timer"):
            self.watchdog_timer.cancel()
            self.destroy_timer(self.watchdog_timer)

        duration_s = time.monotonic() - self.started_at_s
        docked = self.state == self.DOCKED

        # Orientierungsfehler [rad -> Grad] mit Wraparound-Korrektur
        yaw_difference_rad = math.atan2(
            math.sin(self.odom_yaw - self.odom_yaw_start),
            math.cos(self.odom_yaw - self.odom_yaw_start),
        )
        orientation_error_deg = math.degrees(yaw_difference_rad)

        trial = {
            "versuch": self.trial_number,
            "erfolg": docked,
            "dauer_s": round(duration_s, 2),
            "lat_versatz_cm": lateral_offset_cm,
            "orient_fehler_deg": round(orientation_error_deg, 2),
            "ultraschall_m": round(self.range_m, 3),
            "marker_breite_px": float(round(self.last_marker_width_px, 0))
            if self.last_marker_width_px
            else None,
            "state": self.state,
        }
        self.trials.append(trial)
        self.trial_active = False

        status = "ERFOLG" if docked else "FEHLSCHLAG"
        offset_text = f"{lateral_offset_cm:.2f} cm" if lateral_offset_cm is not None else "N/A"
        self.get_logger().info(
            f"  Ergebnis: {status}, Dauer: {duration_s:.1f} s, "
            f"Versatz: {offset_text}, Orient: {orientation_error_deg:.1f} deg, "
            f"Distanz: {self.range_m:.2f} m"
        )

        # Naechster Versuch oder Auswertung
        if self.trial_number < self.planned_trials:
            if self.auto_mode:
                self.get_logger().info("  Auto-Modus wartet 3 s auf den nächsten Versuch.")
                self._auto_next_timer = self.create_timer(3.0, self._start_next_trial)
            else:
                self.get_logger().info(
                    '  Roboter fuer naechsten Versuch positionieren. Dann "s" + Enter druecken.'
                )

    def _start_next_trial(self) -> None:
        """Auto-Modus: Timer-Callback startet naechsten Versuch."""
        self._auto_next_timer.cancel()
        self.destroy_timer(self._auto_next_timer)
        self.start_trial()

    def stop_robot(self) -> None:
        """Sende einen Nullbefehl an die Sicherheitslogik."""
        self.cmd_pub.publish(Twist())

    def write_results(self, *, interrupted: bool = False) -> bool:
        """Protokolliere dasselbe Urteil für Konsole, JSON und Prozessende.

        Args:
            interrupted: Der Lauf wurde vorzeitig beendet.

        Returns:
            Wahr nur bei vollständiger, bestandener Versuchsserie.
        """
        report = evaluate_docking(self.trials, self.planned_trials, interrupted=interrupted)
        validation.write_report(self.output_dir / "docking_results.json", report)
        log = self.get_logger().info
        log("| Versuch | Erfolg | Dauer [s] | Versatz [cm] | Orient. [deg] | Dist. [m] |")
        log("|---|---|---|---|---|---|")
        for trial in report["versuche"]:
            values = [
                trial.get(key)
                for key in ("dauer_s", "lat_versatz_cm", "orient_fehler_deg", "ultraschall_m")
            ]
            fields = " | ".join(
                f"{value:.5g}" if validation.is_measurement(value) else "fehlt" for value in values
            )
            log(f"| {trial.get('versuch', '?')} | {trial.get('erfolg', '?')} | {fields} |")
        stats = report["statistik"]
        log(
            f"Erfolgsquote {stats['erfolge']}/{self.planned_trials} ({stats['erfolgsquote_pct']:.2f} %), "
            f"mindestens {MIN_SUCCESS_PCT:g} % erforderlich"
        )
        log(
            f"Versatzbetrag aus {stats['valid_offsets']} Messungen in cm, "
            f"Mittel {stats['mittlerer_versatz_cm']}, Maximum {stats['max_abs_offset_cm']}. "
            f"Jeder Erfolg muss unter {MAX_LATERAL_OFFSET_CM:g} cm bleiben."
        )
        log(f"IT-07 · {report['result']}")
        return bool(report["all_passed"])


def main(args: list[str] | None = None) -> None:
    """Prüfe das Andocken über den Eingang der Sicherheitslogik."""
    parser = argparse.ArgumentParser(description="Docking-Validierungstest fuer AMR")
    parser.add_argument(
        "--output",
        default=os.path.dirname(os.path.abspath(__file__)),
        help="Ausgabeverzeichnis fuer JSON-Ergebnisse (Default: Skriptverzeichnis)",
    )
    parser.add_argument(
        "--auto",
        action="store_true",
        help="Automatischer Modus: Startet Versuche ohne Tastatureingabe (fuer Dashboard)",
    )
    parser.add_argument(
        "--versuche",
        type=int,
        default=None,
        help="Anzahl Versuche (Default: 10 interaktiv, 3 auto)",
    )
    parsed = parser.parse_args(remove_ros_args(args=args)[1:])

    if parsed.versuche is not None and parsed.versuche <= 0:
        parser.error("--versuche muss positiv sein")

    # Eigene Signalbehandlung (wie dashboard_bridge): Mit den Handlern von rclpy
    # ist der Kontext nach Strg+C schon geschlossen, der Stopp-Befehl auf
    # /dashboard_cmd_vel scheitert dann. SIGTERM wie SIGINT behandeln.
    rclpy.init(args=args, signal_handler_options=SignalHandlerOptions.NO)
    signal.signal(signal.SIGINT, signal.default_int_handler)
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    auto_mode = parsed.auto or not os.isatty(0)
    planned_trials = parsed.versuche if parsed.versuche is not None else (3 if auto_mode else 10)
    node = DockingTestNode(output_dir=parsed.output, planned_trials=planned_trials)
    node.auto_mode = auto_mode

    if auto_mode:
        node.get_logger().info(f"Auto-Modus: {planned_trials} Versuche ohne Tastatureingabe.")
        node.start_trial()
    else:
        import threading

        def input_thread() -> None:
            """Wartet auf Benutzereingabe um Versuche zu starten."""
            while node.trial_number < node.planned_trials:
                try:
                    user_input = input(
                        f"\n[Versuch {node.trial_number + 1}/"
                        f"{node.planned_trials}] "
                        f'Roboter positionieren, dann "s" + Enter: '
                    )
                    if user_input.strip().lower() == "s":
                        node.start_trial()
                    elif user_input.strip().lower() == "q":
                        node.get_logger().info("Test abgebrochen durch Benutzer.")
                        node.cancel_requested = True
                        break
                except EOFError:
                    node.cancel_requested = True
                    node.get_logger().info("Stdin geschlossen — beende Test.")
                    break

        thread = threading.Thread(target=input_thread, daemon=True)
        thread.start()

    try:
        # Auswertung und Beenden erfolgen in beiden Betriebsarten im Hauptthread.
        while not node.cancel_requested and len(node.trials) < node.planned_trials:
            rclpy.spin_once(node, timeout_sec=0.1)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        node.cancel_requested = True
    finally:
        with contextlib.suppress(Exception):
            node.stop_robot()
        try:
            passed = node.write_results(interrupted=node.cancel_requested)
        finally:
            node.destroy_node()
            rclpy.try_shutdown()
    raise SystemExit(0 if passed else 1)


if __name__ == "__main__":
    main()
