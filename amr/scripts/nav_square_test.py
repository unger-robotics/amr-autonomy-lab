#!/usr/bin/env python3
"""
Quadrat-Navigationstest (1 m x 1 m) via /dashboard_cmd_vel mit Vektornavigation.

Vektorbasierte Steuerung: Vor jedem Segment wird der Soll-Vektor (Laenge +
Richtung) vom aktuellen Standort zum Ziel berechnet. Dadurch werden
akkumulierte Positionsfehler aus vorherigen Segmenten kompensiert.

Sensorfusion:
  - Odom (Encoder): Regelschleife 20 Hz, Heading-Lock + Distanz
  - IMU  (Gyro-Z):  PD-Daempfung waehrend Fahrt
  - Map  (SLAM/TF): Heading-Korrektur vor/nach Segmenten

Bewertung: Odom-Frame (Soll vs. Ist), Segment-Vektoren (Odom vs. Map).
"""

# SIA-15: Im Prüfmodus belegt genau ein Werkzeug den manuellen Eingang.
# Ein direkt auf /cmd_vel umgeleiteter Einzelversuch zählt nicht als Systemnachweis.

import argparse
import math
import os
import signal
import time
from pathlib import Path
from typing import TYPE_CHECKING

import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.qos import HistoryPolicy, QoSProfile, ReliabilityPolicy
from rclpy.signals import SignalHandlerOptions
from rclpy.utilities import remove_ros_args
from sensor_msgs.msg import Imu
from tf2_ros import Buffer, TransformListener

# Dieselben Quellen laufen direkt im Skriptordner und über den ROS-Paketeinstieg.
if TYPE_CHECKING or not __package__:
    import validation_results as validation

    from amr_utils import normalize_angle, quaternion_to_yaw
else:
    from my_bot import validation_results as validation
    from my_bot.amr_utils import normalize_angle, quaternion_to_yaw

SQUARE_TARGETS = ("WP1", "WP2", "WP3", "WP4")


class NavSquareTestNode(Node):
    """Erfasse die Pose an den vier Ecken der Teststrecke."""

    def __init__(self, output_dir, linear_vel=0.10, angular_vel=0.3):
        super().__init__("nav_square_test")
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.linear_vel = linear_vel
        self.angular_vel = angular_vel

        self.cmd_pub = self.create_publisher(Twist, "/dashboard_cmd_vel", 10)
        self.odom_sub = self.create_subscription(Odometry, "/odom", self._odom_cb, 10)
        imu_qos = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            history=HistoryPolicy.KEEP_LAST,
            depth=10,
        )
        self.imu_sub = self.create_subscription(Imu, "/imu", self._imu_cb, imu_qos)
        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)

        self.odom_x = self.odom_y = self.odom_yaw = 0.0
        self.odom_received = False
        self.imu_gyro_z = 0.0
        self.imu_heading = 0.0
        self._imu_t = None
        self._imu_active = False
        self.imu_received = False
        self.waypoint_results = []

        self.use_map_correction = True
        self.get_logger().info(
            f"Quadrat-Test bereit. v={linear_vel} m/s, omega={angular_vel} rad/s"
        )

    def _odom_cb(self, msg):
        """Verwerfe ungültige Posen vor der Vektorberechnung."""
        self.odom_x = msg.pose.pose.position.x
        self.odom_y = msg.pose.pose.position.y
        self.odom_yaw = quaternion_to_yaw(msg.pose.pose.orientation)
        if not all(math.isfinite(value) for value in (self.odom_x, self.odom_y, self.odom_yaw)):
            raise ValueError("Ungültige Odometrie")
        self.odom_received = True

    def _imu_cb(self, msg):
        """Verhindere ungültige Gierraten im Winkelintegral."""
        self.imu_gyro_z = msg.angular_velocity.z
        if not math.isfinite(self.imu_gyro_z):
            raise ValueError("Ungültige Gierrate")
        now = time.time()
        if self._imu_active and self._imu_t is not None:
            dt = now - self._imu_t
            if dt <= 0 or dt > 0.5:
                self._imu_t = now
                self.imu_received = True
                return
            self.imu_heading = normalize_angle(self.imu_heading + self.imu_gyro_z * dt)
        self._imu_t = now
        self.imu_received = True

    def reset_imu_heading(self):
        """Setze das Gyrointegral für den nächsten Abschnitt zurück."""
        self.imu_heading = 0.0
        self._imu_active = True
        self._imu_t = time.time()

    def stop_robot(self):
        """Fordere den Stillstand über den manuellen Eingang an."""
        cmd = Twist()
        for _ in range(5):
            self.cmd_pub.publish(cmd)
            rclpy.spin_once(self, timeout_sec=0.05)
        time.sleep(0.5)

    def spin_ms(self, duration=0.5):
        """Verarbeite ROS-Nachrichten für die angegebene Dauer in Sekunden."""
        t_end = time.time() + duration
        while time.time() < t_end:
            rclpy.spin_once(self, timeout_sec=0.05)

    def get_map_pose(self):
        """Lies die Pose in der Karte oder liefere None bei fehlender Transformation."""
        for _ in range(10):
            rclpy.spin_once(self, timeout_sec=0.1)
            try:
                t = self.tf_buffer.lookup_transform(
                    "map",
                    "base_link",
                    rclpy.time.Time(),
                    timeout=rclpy.duration.Duration(seconds=0.5),
                )
                pose = (
                    t.transform.translation.x,
                    t.transform.translation.y,
                    quaternion_to_yaw(t.transform.rotation),
                )
                if all(math.isfinite(value) for value in pose):
                    return pose
            except Exception:
                pass
        return None

    def take_snapshot(self, label):
        """Erfasse Odometrie, IMU und Kartenpose für den Messpunkt."""
        self.spin_ms(0.5)
        odom = {"x": self.odom_x, "y": self.odom_y, "yaw": self.odom_yaw}
        imu = {"heading": self.imu_heading, "gyro_z": self.imu_gyro_z}
        mp = self.get_map_pose()
        map_d = (
            {"x": mp[0], "y": mp[1], "yaw": mp[2]}
            if mp
            else {"x": float("nan"), "y": float("nan"), "yaw": float("nan")}
        )

        self.get_logger().info(f"  [{label}]")
        self.get_logger().info(
            f"    Odom: ({odom['x']:.3f}, {odom['y']:.3f}, {math.degrees(odom['yaw']):.1f} deg)"
        )
        self.get_logger().info(
            f"    IMU:  hdg={math.degrees(imu['heading']):.1f} deg  gz={imu['gyro_z']:.3f} rad/s"
        )
        self.get_logger().info(
            f"    Map:  ({map_d['x']:.3f}, {map_d['y']:.3f}, {math.degrees(map_d['yaw']):.1f} deg)"
        )
        return {"label": label, "odom": odom, "imu": imu, "map": map_d}

    # ------------------------------------------------------------------ Aktorik

    def drive_straight(self, distance_m):
        """Geradeausfahrt mit Odom-Heading-Lock + IMU-Gyro-Daempfung + Bremsrampe."""
        start_x, start_y = self.odom_x, self.odom_y
        target_yaw = self.odom_yaw
        self.get_logger().info(
            f"  Fahre {distance_m:.3f} m (Lock {math.degrees(target_yaw):.1f} deg)..."
        )

        cmd = Twist()
        kp, kd, max_c = 1.0, 0.1, 0.2
        ramp_dist = 0.15
        min_vel = 0.03

        while True:
            rclpy.spin_once(self, timeout_sec=0.01)
            dx = self.odom_x - start_x
            dy = self.odom_y - start_y
            traveled = math.sqrt(dx * dx + dy * dy)
            remaining = distance_m - traveled
            if remaining <= 0.0:
                break
            if remaining < ramp_dist:
                vel = max(min_vel, self.linear_vel * (remaining / ramp_dist))
            else:
                vel = self.linear_vel
            cmd.linear.x = vel
            err = normalize_angle(target_yaw - self.odom_yaw)
            cmd.angular.z = max(-max_c, min(max_c, kp * err - kd * self.imu_gyro_z))
            self.cmd_pub.publish(cmd)
            time.sleep(0.05)

        self.stop_robot()

    def turn_to_heading(self, target_yaw_odom):
        """P-geregelte Drehung auf absoluten Odom-Heading mit IMU-Daempfung.

        Proportionalregler bremst sanft zum Ziel-Heading ab.
        IMU-Gyro-z dient als D-Anteil (Daempfung gegen Ueberschwingen).
        Nach dem Stopp: Nachkorrektur bei Restfehler > 1 deg (max 2 Versuche).
        """
        kp, kd = 1.5, 0.15
        min_omega = 0.08
        tolerance = math.radians(0.8)
        settle_tol = math.radians(1.0)
        max_corrections = 2
        cmd = Twist()

        error = normalize_angle(target_yaw_odom - self.odom_yaw)
        if abs(error) < tolerance:
            self.get_logger().info(f"  Heading OK ({math.degrees(error):+.1f} deg)")
            return

        self.get_logger().info(
            f"  Drehe auf {math.degrees(target_yaw_odom):.1f} deg "
            f"(Fehler: {math.degrees(error):+.1f} deg)..."
        )

        for attempt in range(1 + max_corrections):
            timeout = time.time() + 30.0
            while time.time() < timeout:
                rclpy.spin_once(self, timeout_sec=0.02)
                error = normalize_angle(target_yaw_odom - self.odom_yaw)
                if abs(error) < tolerance:
                    break
                omega = kp * error - kd * self.imu_gyro_z
                if 0 < abs(omega) < min_omega:
                    omega = min_omega * (1.0 if error > 0 else -1.0)
                omega = max(-self.angular_vel, min(self.angular_vel, omega))
                cmd.angular.z = omega
                self.cmd_pub.publish(cmd)
                time.sleep(0.05)

            self.stop_robot()
            self.spin_ms(0.3)
            final_err = normalize_angle(target_yaw_odom - self.odom_yaw)

            if abs(final_err) <= settle_tol or attempt == max_corrections:
                break
            self.get_logger().info(
                f"  Nachkorrektur {attempt}: Restfehler {math.degrees(final_err):+.1f} deg"
            )

        self.get_logger().info(
            f"  Drehung: Soll={math.degrees(target_yaw_odom):.1f} "
            f"Ist={math.degrees(self.odom_yaw):.1f} "
            f"Fehler={math.degrees(final_err):+.1f} deg"
        )

    def turn_by_angle(self, angle_rad):
        """Dreht um relativen Winkel (Wrapper fuer turn_to_heading)."""
        target = normalize_angle(self.odom_yaw + angle_rad)
        self.turn_to_heading(target)

    def correct_heading_map(self, target_yaw_map):
        """Map-Heading-Korrektur. Schwelle 2 deg."""
        mp = self.get_map_pose()
        if not mp:
            return
        error = normalize_angle(target_yaw_map - mp[2])
        if abs(error) < math.radians(2.0):
            self.get_logger().info(f"  Map-Korrektur: {math.degrees(error):+.1f} deg < 2 deg, OK")
            return
        self.get_logger().info(f"  Map-Korrektur: {math.degrees(error):+.1f} deg -> korrigiere")
        self.turn_by_angle(error)

    # ------------------------------------------------------------------ Vektorberechnung

    @staticmethod
    def compute_vector(x1, y1, x2, y2):
        """Berechnet Verschiebungsvektor: (laenge, winkel_rad)."""
        dx = x2 - x1
        dy = y2 - y1
        return math.sqrt(dx * dx + dy * dy), math.atan2(dy, dx)

    # ------------------------------------------------------------------ Testablauf

    def _wait_for_sensors(self):
        """Wartet auf Odom, TF (map->base_link) und IMU. Gibt False bei Timeout."""
        self.get_logger().info("Warte auf Odometrie + Map (TF) + IMU (max 30 s)...")
        t_end = time.time() + 30.0
        tf_ok = False
        next_st = time.time() + 5.0

        while time.time() < t_end:
            rclpy.spin_once(self, timeout_sec=0.1)
            if not tf_ok:
                try:
                    self.tf_buffer.lookup_transform(
                        "map",
                        "base_link",
                        rclpy.time.Time(),
                        timeout=rclpy.duration.Duration(seconds=0.2),
                    )
                    tf_ok = True
                except Exception:
                    pass
            if self.odom_received and tf_ok and self.imu_received:
                self.get_logger().info("  Odom: OK | Map (TF): OK | IMU: OK")
                return True
            if time.time() >= next_st:
                el = int(30.0 - (t_end - time.time()))
                self.get_logger().info(
                    f"  Odom: {'OK' if self.odom_received else 'WARTET'} | "
                    f"Map: {'OK' if tf_ok else 'WARTET'} | "
                    f"IMU: {'OK' if self.imu_received else 'WARTET'} ({el}/30 s)"
                )
                next_st = time.time() + 5.0

        if not self.odom_received:
            self.get_logger().error("Keine Odometrie!")
        elif not tf_ok:
            self.get_logger().error("Kein TF!")
        return False

    def _print_summary(self, report: dict) -> None:
        """Protokolliere dasselbe IT-06-Urteil wie im JSON-Export."""
        self.get_logger().info("")
        self.get_logger().info("=" * 75)
        self.get_logger().info("ERGEBNIS")
        self.get_logger().info("=" * 75)
        self.get_logger().info("")
        self.get_logger().info(
            "| WP   | xy-Err  | yaw-Err  | Soll (m) | Odom (m) | Karte (m)  | Pass |"
        )
        self.get_logger().info(
            "|------|---------|----------|---------|---------|----------|------|"
        )
        for row in report["waypoints"]:
            target_vector = row["soll_vector"]
            odom_vector = row["odom_vector"]
            map_vector = row["map_vector"]
            self.get_logger().info(
                f"| {row['waypoint']:<4} | {row['xy_error']:>5.3f} m | "
                f"{row['yaw_error']:>6.4f} rad | {target_vector['dist']:>5.3f} m | "
                f"{odom_vector['dist']:>5.3f} m | {map_vector['dist']:>6.3f} m | "
                f"{'Ja' if row['passed'] else 'NEIN':>4} |"
            )

        self.get_logger().info("")
        self.get_logger().info("| WP   | Soll dir | Odom dir | Map dir  | IMU hdg  |")
        self.get_logger().info("|------|----------|----------|----------|----------|")
        for row in report["waypoints"]:
            target_vector = row["soll_vector"]
            odom_vector = row["odom_vector"]
            map_vector = row["map_vector"]
            self.get_logger().info(
                f"| {row['waypoint']:<4} | {math.degrees(target_vector['dir']):>6.1f} d | "
                f"{math.degrees(odom_vector['dir']):>6.1f} d | {math.degrees(map_vector['dir']):>6.1f} d | "
                f"{math.degrees(row['imu_heading']):>6.1f} d |"
            )

        self.get_logger().info("")
        self.get_logger().info("Drehungs-Analyse (Soll-Heading aus WP-Koordinaten):")
        self.get_logger().info("| WP   | Dreh-Soll | Odom vor | Odom nach | Dreh-Err | Map-Ref  |")
        self.get_logger().info("|------|-----------|----------|-----------|----------|----------|")
        for row in report["waypoints"]:
            turn = row["turn_ref"]
            turn_error_rad = normalize_angle(turn["target"] - turn["odom_after"])
            self.get_logger().info(
                f"| {row['waypoint']:<4} | {math.degrees(turn['target']):>7.1f} d | "
                f"{math.degrees(turn['odom_before']):>6.1f} d | "
                f"{math.degrees(turn['odom_after']):>7.1f} d | "
                f"{math.degrees(turn_error_rad):>+6.1f} d | "
                f"{math.degrees(turn['map_ref']):>6.1f} d |"
            )

        passed_count = sum(row["passed"] for row in report["waypoints"])
        self.get_logger().info(
            f"IT-06 Odometrie · {report['result']} · {passed_count}/{len(SQUARE_TARGETS)} Ziele "
            f"bestanden in {report['total_duration_s']:.1f} s"
        )

    def run_test(self) -> bool:
        """Prüfe für IT-06 jede Ecke in Odometrie und sichere auch abgebrochene Läufe."""
        self.waypoint_results.clear()
        started_at_s = time.monotonic()
        context: dict = {}
        interrupted = False
        try:
            if self._wait_for_sensors():
                self._drive_square(context)
        except (KeyboardInterrupt, ValueError) as error:
            interrupted = True
            self.stop_robot()
            self.get_logger().error(f"Test abgebrochen. {error}")

        report = validation.evaluate_waypoints(
            self.waypoint_results, list(SQUARE_TARGETS), require_nav2=False, interrupted=interrupted
        )
        self.waypoint_results = report["waypoints"]
        report.update(
            context,
            timestamp=time.strftime("%Y-%m-%dT%H:%M:%S"),
            test="nav_square_cmd_vel",
            evaluation_frame="odom",
            total_duration_s=round(time.monotonic() - started_at_s, 1),
            linear_vel=self.linear_vel,
            angular_vel=self.angular_vel,
        )
        validation.write_report(self.output_dir / "nav_square_results.json", report)
        self._print_summary(report)
        return bool(report["all_passed"])

    def _drive_square(self, context: dict) -> None:
        """Erfasse Startpose und vier Zielmessungen vor der jeweiligen Folgedrehung."""
        # --- Referenz ---
        start_x_m, start_y_m, start_yaw_rad = self.odom_x, self.odom_y, self.odom_yaw
        cos_yaw, sin_yaw = math.cos(start_yaw_rad), math.sin(start_yaw_rad)
        start_map = self.get_map_pose()
        if not start_map or not all(
            math.isfinite(value) for value in (start_x_m, start_y_m, start_yaw_rad, *start_map)
        ):
            self.get_logger().error("Keine Map-Pose!")
            return
        start_map_yaw_rad = start_map[2]
        self.reset_imu_heading()

        self.get_logger().info("=" * 60)
        self.get_logger().info("QUADRAT-TEST START (Vektornavigation)")
        start_snap = self.take_snapshot("Start")

        # Soll-Positionen (Odom-Frame)
        relative_targets = [
            (1, 0, 0, "WP1"),
            (1, 1, math.pi / 2, "WP2"),
            (0, 1, math.pi, "WP3"),
            (0, 0, -math.pi / 2, "WP4"),
        ]
        targets = []
        for offset_x_m, offset_y_m, relative_yaw_rad, name in relative_targets:
            targets.append(
                {
                    "name": name,
                    "x": start_x_m + cos_yaw * offset_x_m - sin_yaw * offset_y_m,
                    "y": start_y_m + sin_yaw * offset_x_m + cos_yaw * offset_y_m,
                    "yaw": normalize_angle(start_yaw_rad + relative_yaw_rad),
                }
            )

        context.update(
            start_odom={"x": start_x_m, "y": start_y_m, "yaw": start_yaw_rad},
            start_map={"x": start_map[0], "y": start_map[1], "yaw": start_map[2]},
            start=start_snap,
        )
        prev_odom = start_snap["odom"]
        prev_map = start_snap["map"]

        for index, target in enumerate(targets):
            self.get_logger().info("")
            self.get_logger().info(f"{'=' * 35} {target['name']} {'=' * 35}")

            # --- Soll-Vektor: vom aktuellen Standort zum Ziel ---
            target_distance_m, target_direction_rad = self.compute_vector(
                self.odom_x, self.odom_y, target["x"], target["y"]
            )
            self.get_logger().info(
                f"  Soll-Vektor: {target_distance_m:.3f} m @ {math.degrees(target_direction_rad):.1f} deg (Odom)"
            )

            # --- Heading-Korrektur: Odom-Richtung drehen, optional Map feinjustieren ---
            self.turn_to_heading(target_direction_rad)
            if self.use_map_correction:
                map_heading_rad = normalize_angle(start_map_yaw_rad + index * math.pi / 2)
                self.correct_heading_map(map_heading_rad)

            # --- Fahrt mit berechneter Distanz ---
            self.drive_straight(target_distance_m)

            # --- Snapshot ---
            drive_snapshot = self.take_snapshot(f"{target['name']} nach Fahrt")

            # --- Ist-Vektoren berechnen ---
            odom_distance_m, odom_direction_rad = self.compute_vector(
                prev_odom["x"],
                prev_odom["y"],
                drive_snapshot["odom"]["x"],
                drive_snapshot["odom"]["y"],
            )
            map_distance_m, map_direction_rad = self.compute_vector(
                prev_map["x"], prev_map["y"], drive_snapshot["map"]["x"], drive_snapshot["map"]["y"]
            )

            position_error_m, yaw_error_rad = validation.pose_errors(target, drive_snapshot["odom"])
            if not math.isfinite(position_error_m) or not math.isfinite(yaw_error_rad):
                raise ValueError(f"Ungültige Messung an {target['name']}")

            # --- Log: Vektorvergleich ---
            self.get_logger().info(
                f"  Soll-Vektor:  |d|={target_distance_m:.3f} m  dir={math.degrees(target_direction_rad):.1f} deg"
            )
            self.get_logger().info(
                f"  Odom-Vektor:  |d|={odom_distance_m:.3f} m  dir={math.degrees(odom_direction_rad):.1f} deg  "
                f"(d_err={abs(odom_distance_m - target_distance_m):.3f} m  "
                f"a_err={math.degrees(abs(normalize_angle(odom_direction_rad - target_direction_rad))):.1f} deg)"
            )
            self.get_logger().info(
                f"  Map-Vektor:   |d|={map_distance_m:.3f} m  dir={math.degrees(map_direction_rad):.1f} deg  "
                f"(d_err={abs(map_distance_m - target_distance_m):.3f} m  "
                f"a_err={math.degrees(abs(normalize_angle(map_direction_rad - target_direction_rad))):.1f} deg)"
            )
            self.get_logger().info(f"  IMU-Heading:  {math.degrees(self.imu_heading):.1f} deg")
            self.get_logger().info(
                f"  Abstand {position_error_m:.5f} m, Gierfehler {yaw_error_rad:.5f} rad"
            )

            # --- Soll-Heading aus WP-Koordinaten berechnen ---
            self.get_logger().info("")
            if index < len(targets) - 1:
                next_target = targets[index + 1]
                turn_target_rad = math.atan2(
                    next_target["y"] - self.odom_y, next_target["x"] - self.odom_x
                )
                self.get_logger().info(
                    f"  Dreh-Referenz: Richtung WP{index + 2} aus Ist-Position "
                    f"-> {math.degrees(turn_target_rad):.1f} deg"
                )
            else:
                turn_target_rad = start_yaw_rad
                self.get_logger().info(
                    f"  Dreh-Referenz: Start-Heading -> {math.degrees(turn_target_rad):.1f} deg"
                )

            map_before_turn = self.get_map_pose()
            self.get_logger().info(
                f"  Istwerte VOR Drehung: Odom={math.degrees(self.odom_yaw):.1f}, "
                f"IMU={math.degrees(self.imu_heading):.1f}"
                + (f", Map={math.degrees(map_before_turn[2]):.1f}" if map_before_turn else "")
            )

            self.turn_to_heading(turn_target_rad)
            next_map_yaw_rad = normalize_angle(start_map_yaw_rad + (index + 1) * math.pi / 2)
            if self.use_map_correction:
                self.correct_heading_map(next_map_yaw_rad)

            turn_snapshot = self.take_snapshot(f"{target['name']} nach Drehung")

            turn_error_rad = normalize_angle(turn_target_rad - turn_snapshot["odom"]["yaw"])
            self.get_logger().info(
                f"  Dreh-Ergebnis: Soll={math.degrees(turn_target_rad):.1f} "
                f"Ist={math.degrees(turn_snapshot['odom']['yaw']):.1f} "
                f"Fehler={math.degrees(turn_error_rad):+.1f} deg"
            )

            self.waypoint_results.append(
                {
                    "waypoint": target["name"],
                    "soll": target,
                    "soll_vector": {"dist": target_distance_m, "dir": target_direction_rad},
                    "odom_vector": {"dist": odom_distance_m, "dir": odom_direction_rad},
                    "map_vector": {"dist": map_distance_m, "dir": map_direction_rad},
                    "imu_heading": self.imu_heading,
                    "turn_ref": {
                        "target": turn_target_rad,
                        "odom_before": drive_snapshot["odom"]["yaw"],
                        "odom_after": turn_snapshot["odom"]["yaw"],
                        "map_ref": next_map_yaw_rad,
                    },
                    "after_drive": drive_snapshot,
                    "after_turn": turn_snapshot,
                    "xy_error": position_error_m,
                    "yaw_error": yaw_error_rad,
                }
            )
            prev_odom = drive_snapshot["odom"]
            prev_map = drive_snapshot["map"]


def main(args: list[str] | None = None) -> None:
    """Prüfe die Quadratfahrt über den Eingang der Sicherheitslogik."""
    parser = argparse.ArgumentParser(description="Quadrat-Navigationstest mit Vektornavigation")
    parser.add_argument("--output", default=os.path.dirname(os.path.abspath(__file__)))
    parser.add_argument("--speed", type=float, default=0.10)
    parser.add_argument(
        "--no-map-correction",
        action="store_true",
        help="Map-Heading-Korrektur deaktivieren (nur Odom+IMU)",
    )
    parsed = parser.parse_args(remove_ros_args(args=args)[1:])

    # Eigene Signalbehandlung (wie dashboard_bridge): Mit den Handlern von rclpy
    # ist der Kontext nach Strg+C schon geschlossen, der Stopp-Befehl auf
    # /dashboard_cmd_vel scheitert dann. SIGTERM wie SIGINT behandeln.
    rclpy.init(args=args, signal_handler_options=SignalHandlerOptions.NO)
    signal.signal(signal.SIGINT, signal.default_int_handler)
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    node = NavSquareTestNode(output_dir=parsed.output, linear_vel=parsed.speed)
    node.use_map_correction = not parsed.no_map_correction
    try:
        passed = node.run_test()
    finally:
        node.stop_robot()
        node.destroy_node()
        rclpy.try_shutdown()
    raise SystemExit(0 if passed else 1)


if __name__ == "__main__":
    main()
