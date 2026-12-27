#!/usr/bin/env python3
"""
Automatisierter Navigationstest fuer den AMR.

Sendet eine Sequenz von Waypoints ueber den Nav2 NavigateToPose Action-Server
und misst die Abweichung zwischen Soll- und Ist-Position.

Testparcours: 1m x 1m Rechteck im 10x10m Testfeld.

Akzeptanzkriterien:
  - Positionsfehler (xy) höchstens 0,03 m
  - Orientierungsfehler (yaw) höchstens 0,05 rad

Verwendung:
  python3 nav_test.py
  python3 nav_test.py --timeout 90
  python3 nav_test.py --output /tmp/nav_results
"""

import argparse
import math
import os
import sys
import time
from pathlib import Path
from typing import TYPE_CHECKING

# ROS2-Imports
try:
    import rclpy
    import tf2_ros
    from action_msgs.msg import GoalStatus
    from geometry_msgs.msg import PoseStamped
    from nav2_msgs.action import NavigateToPose
    from rclpy.action import ActionClient
    from rclpy.node import Node
    from tf2_ros import Buffer, TransformListener

    ROS2_AVAILABLE = True
except ImportError:
    ROS2_AVAILABLE = False
    Node = object

# Dieselben Quellen laufen direkt im Skriptordner und über den ROS-Paketeinstieg.
if TYPE_CHECKING or not __package__:
    import validation_results as validation

    from amr_utils import normalize_angle, quaternion_to_yaw, yaw_to_quaternion
else:
    from my_bot import validation_results as validation
    from my_bot.amr_utils import normalize_angle, quaternion_to_yaw, yaw_to_quaternion

# ---------------------------------------------------------------------------
# Waypoints im map-Frame (1m x 1m Rechteck)
# ---------------------------------------------------------------------------

WAYPOINTS: list[dict[str, float | str]] = [
    {"x": 1.0, "y": 0.0, "yaw": 0.0, "name": "WP1: 1m geradeaus"},
    {"x": 1.0, "y": 1.0, "yaw": 1.5708, "name": "WP2: 1m links"},
    {"x": 0.0, "y": 1.0, "yaw": 3.1416, "name": "WP3: zurueck (x-Richtung)"},
    {"x": 0.0, "y": 0.0, "yaw": 0.0, "name": "WP4: Start"},
]


class NavTestNode(Node):
    """ROS2-Node fuer den automatisierten Navigationstest."""

    def __init__(self, timeout):
        super().__init__("nav_test")
        self.timeout = timeout
        self.results = []

        # TF-Buffer fuer Ist-Position im map-Frame
        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)

        # NavigateToPose Action Client
        self.nav_client = ActionClient(self, NavigateToPose, "navigate_to_pose")

        self.get_logger().info("Navigationstest initialisiert. Warte auf Action-Server...")

    def get_current_pose(self):
        """Liest aktuelle Pose via TF-Lookup map -> base_link."""
        try:
            t = self.tf_buffer.lookup_transform(
                "map", "base_link", rclpy.time.Time(), timeout=rclpy.duration.Duration(seconds=1.0)
            )
            x = t.transform.translation.x
            y = t.transform.translation.y
            yaw = quaternion_to_yaw(t.transform.rotation)
            return (x, y, yaw)
        except (
            tf2_ros.LookupException,
            tf2_ros.ConnectivityException,
            tf2_ros.ExtrapolationException,
        ) as e:
            self.get_logger().warning(f"TF-Lookup fehlgeschlagen: {e}")
            return None

    def create_goal_pose(self, waypoint):
        """Erstellt PoseStamped aus Waypoint-Dict."""
        goal = PoseStamped()
        goal.header.frame_id = "map"
        goal.header.stamp = self.get_clock().now().to_msg()
        goal.pose.position.x = waypoint["x"]
        goal.pose.position.y = waypoint["y"]
        goal.pose.position.z = 0.0
        qx, qy, qz, qw = yaw_to_quaternion(waypoint["yaw"])
        goal.pose.orientation.x = qx
        goal.pose.orientation.y = qy
        goal.pose.orientation.z = qz
        goal.pose.orientation.w = qw
        return goal

    def navigate_to_waypoint(self, waypoint: dict) -> dict:
        """Erfasse Nav2-Status und drei TF-Messungen zum angefahrenen Ziel.

        Args:
            waypoint: Name und Zielpose im Kartenrahmen.

        Returns:
            Messwerte in Metern, Radiant und Sekunden für die gemeinsame Auswertung.
        """
        name = waypoint["name"]
        self.get_logger().info(
            f"Navigiere zu: {name} "
            f"(x={waypoint['x']}, y={waypoint['y']}, "
            f"yaw={waypoint['yaw']:.4f})"
        )

        # Warte auf Action-Server
        if not self.nav_client.wait_for_server(timeout_sec=10.0):
            self.get_logger().error("NavigateToPose Action-Server nicht erreichbar!")
            return {
                "waypoint": name,
                "status": "SERVER_NICHT_ERREICHBAR",
                "xy_error": float("nan"),
                "yaw_error": float("nan"),
                "duration": 0.0,
            }

        # Goal senden
        goal_msg = NavigateToPose.Goal()
        goal_msg.pose = self.create_goal_pose(waypoint)

        started_at_s = time.monotonic()
        send_goal_future = self.nav_client.send_goal_async(goal_msg)
        rclpy.spin_until_future_complete(self, send_goal_future, timeout_sec=10.0)

        goal_handle = send_goal_future.result()
        if goal_handle is None or not goal_handle.accepted:
            self.get_logger().error(f"Goal abgelehnt: {name}")
            return {
                "waypoint": name,
                "status": "ABGELEHNT",
                "xy_error": float("nan"),
                "yaw_error": float("nan"),
                "duration": 0.0,
            }

        self.get_logger().info(f"Goal akzeptiert: {name}")

        # Auf Ergebnis warten
        result_future = goal_handle.get_result_async()
        rclpy.spin_until_future_complete(self, result_future, timeout_sec=self.timeout)

        duration_s = time.monotonic() - started_at_s

        if not result_future.done():
            self.get_logger().warning(f"Timeout ({self.timeout}s) fuer: {name}")
            # Goal abbrechen und auf Cancel-Bestaetigung warten
            cancel_future = goal_handle.cancel_goal_async()
            rclpy.spin_until_future_complete(self, cancel_future, timeout_sec=5.0)
            action_status = "TIMEOUT"
        else:
            result = result_future.result()
            if result.status == GoalStatus.STATUS_SUCCEEDED:
                action_status = "ERREICHT"
            elif result.status == GoalStatus.STATUS_CANCELED:
                action_status = "ABGEBROCHEN"
            else:
                action_status = f"FEHLGESCHLAGEN (Status: {result.status})"

        # Laengere Settle-Time fuer TF-Konvergenz
        time.sleep(1.0)
        rclpy.spin_once(self, timeout_sec=0.1)

        # Mehrfach-TF-Messung (3 Samples, Mittelwert)
        samples = []
        for _ in range(3):
            rclpy.spin_once(self, timeout_sec=0.1)
            pose = self.get_current_pose()
            if pose is not None:
                samples.append(pose)
            time.sleep(0.3)

        if len(samples) != 3 or not all(
            validation.is_measurement(value) for pose in samples for value in pose
        ):
            self.get_logger().warning("Drei gültige TF-Messungen pro Ziel erforderlich.")
            return {
                "waypoint": name,
                "status": action_status,
                "xy_error": float("nan"),
                "yaw_error": float("nan"),
                "duration": duration_s,
            }

        # Die Gier ist am Übergang zwischen +π und −π zirkulär zu mitteln.
        measured = {
            "x": math.fsum(pose[0] for pose in samples) / len(samples),
            "y": math.fsum(pose[1] for pose in samples) / len(samples),
            "yaw": math.atan2(
                math.fsum(math.sin(pose[2]) for pose in samples),
                math.fsum(math.cos(pose[2]) for pose in samples),
            ),
        }
        target = {key: waypoint[key] for key in ("x", "y", "yaw")}
        position_error_m, yaw_error_rad = validation.pose_errors(target, measured)
        self.get_logger().info(
            f"  {action_status} | Abstand {position_error_m:.4f} m | "
            f"Gierfehler {yaw_error_rad:.4f} rad | Dauer {duration_s:.1f} s"
        )
        return {
            "waypoint": name,
            "status": action_status,
            "soll": target,
            "ist": measured,
            "xy_error": position_error_m,
            "yaw_error": yaw_error_rad,
            "duration": duration_s,
        }

    def run_test(self) -> list[dict]:
        """Fuehrt den vollstaendigen Navigationstest durch."""
        self.get_logger().info(
            f"Starte Navigationstest: {len(WAYPOINTS)} Waypoints, "
            f"Timeout={self.timeout}s pro Waypoint"
        )

        # Warte auf TF map -> base_link
        self.get_logger().info("Warte auf TF (map -> base_link)...")
        start_pose = None
        for _ in range(50):
            rclpy.spin_once(self, timeout_sec=0.1)
            start_pose = self.get_current_pose()
            if start_pose is not None and all(
                validation.is_measurement(value) for value in start_pose
            ):
                break
        else:
            self.get_logger().error("Kein TF map -> base_link nach 5s!")
            return []
        self.get_logger().info(
            f"Startposition: x={start_pose[0]:.3f}, y={start_pose[1]:.3f}, yaw={start_pose[2]:.3f}"
        )

        # Waypoints relativ zur Startposition transformieren
        start_x_m, start_y_m, start_yaw_rad = start_pose
        cos_yaw = math.cos(start_yaw_rad)
        sin_yaw = math.sin(start_yaw_rad)

        for target in WAYPOINTS:
            # Lokale Koordinaten in map-Frame rotieren + verschieben
            offset_x_m = float(target["x"])
            offset_y_m = float(target["y"])
            relative_yaw_rad = float(target["yaw"])
            map_target = dict(target)
            map_target["x"] = start_x_m + cos_yaw * offset_x_m - sin_yaw * offset_y_m
            map_target["y"] = start_y_m + sin_yaw * offset_x_m + cos_yaw * offset_y_m
            map_target["yaw"] = normalize_angle(start_yaw_rad + relative_yaw_rad)
            self.get_logger().info(
                f"  {target['name']}: lokal ({offset_x_m:.2f}, {offset_y_m:.2f}) "
                f"-> map ({map_target['x']:.3f}, {map_target['y']:.3f}, "
                f"yaw={map_target['yaw']:.3f})"
            )
            result = self.navigate_to_waypoint(map_target)
            self.results.append(result)

            # Bei kritischem Fehler (Server weg) abbrechen
            if result["status"] == "SERVER_NICHT_ERREICHBAR":
                self.get_logger().error("Action-Server verloren, breche ab.")
                break

        return self.results


# ---------------------------------------------------------------------------
# Report-Generierung
# ---------------------------------------------------------------------------


def generate_report(
    results: list[dict], output_dir: str | Path, *, interrupted: bool = False
) -> bool:
    """Schreibe das IT-05-Urteil für alle vier Nav2-Ziele (FA-03).

    Args:
        results: Messwerte in der Reihenfolge der angefahrenen Ziele.
        output_dir: Ordner für Markdown und JSON.
        interrupted: Abbruch vor dem regulären Testende.

    Returns:
        Wahr, wenn alle Ziele vollständig erfasst, erreicht und innerhalb der Grenzen sind.
    """
    report = validation.evaluate_waypoints(
        results,
        [str(goal["name"]) for goal in WAYPOINTS],
        require_nav2=True,
        interrupted=interrupted,
    )
    rows = report["waypoints"]
    duration_s = sum(row.get("duration", 0.0) for row in rows)
    report.update(
        timestamp=time.strftime("%Y-%m-%dT%H:%M:%S"),
        evaluation_frame="map",
        test="nav2",
        total_duration_s=duration_s,
    )
    output = Path(output_dir)
    validation.write_report(output / "nav_results.json", report)
    count = sum(row["passed"] for row in rows)
    lines = [
        "# IT-05 · Nav2-Zielanfahrt in map",
        "",
        f"**{report['result']}** · {count}/{len(WAYPOINTS)} Ziele bestanden · {duration_s:.1f} s",
        f"Messzeitpunkt {report['timestamp']}",
        "",
        f"Je Ziel muss Nav2 den Erfolg bestätigen. Es gelten höchstens {validation.MAX_POSITION_ERROR_M} m "
        f"und höchstens {validation.MAX_YAW_ERROR_RAD} rad.",
        "",
        "| Ziel | Status | Abstand (m) | Gierfehler (rad) | Dauer (s) | Bestanden |",
        "|---|---|---|---|---|---|",
    ]
    for row in rows:
        errors = [row.get("xy_error"), row.get("yaw_error")]
        position, yaw = [
            f"{value:.5f}" if validation.is_measurement(value) else "fehlt" for value in errors
        ]
        lines.append(
            f"| {row.get('waypoint', 'fehlt')} | {row.get('status', 'fehlt')} | {position} | {yaw} | "
            f"{row.get('duration', 0):.1f} | {'Ja' if row['passed'] else 'Nein'} |"
        )
    for key, label, unit in (("xy_error", "Abstand", "m"), ("yaw_error", "Gierfehler", "rad")):
        values = [abs(row[key]) for row in rows if validation.is_measurement(row.get(key))]
        if values:
            lines.append(
                f"\n{label} im Mittel {math.fsum(values) / len(values):.4f} {unit}, maximal {max(values):.4f} {unit}."
            )
    (output / "nav_test_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"IT-05 Nav2 · {report['result']} · {count}/{len(WAYPOINTS)} Ziele bestanden")
    return bool(report["all_passed"])


def main() -> None:
    """Starte IT-05 und gib bei fehlendem Nachweis einen Fehlercode zurück."""
    if not ROS2_AVAILABLE:
        print(
            "FEHLER: ROS2 (rclpy, nav2_msgs) nicht verfuegbar. "
            "Bitte ROS 2 Jazzy sourcing durchfuehren."
        )
        sys.exit(1)

    parser = argparse.ArgumentParser(description="Automatisierter Navigationstest fuer AMR")
    parser.add_argument(
        "--timeout", type=int, default=60, help="Timeout pro Waypoint in Sekunden (Standard: 60)"
    )
    script_dir = os.path.dirname(os.path.abspath(__file__))
    parser.add_argument(
        "--output",
        type=str,
        default=script_dir,
        help="Ausgabeverzeichnis fuer Report und JSON (Standard: Skript-Verzeichnis)",
    )

    args = parser.parse_args()
    os.makedirs(args.output, exist_ok=True)

    rclpy.init()
    node = NavTestNode(args.timeout)

    interrupted = False
    try:
        results = node.run_test()
    except KeyboardInterrupt:
        print("\nTest abgebrochen durch Benutzer.")
        interrupted = True
        results = node.results
    finally:
        node.destroy_node()
        rclpy.try_shutdown()

    passed = generate_report(results, args.output, interrupted=interrupted)

    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
