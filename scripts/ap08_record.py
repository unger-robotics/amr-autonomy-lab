#!/usr/bin/env python3
"""Erfasse ROS-Eingänge für AP08 passiv oder übernimm bereits markierte JSONL-Daten.

Nur der ausdrücklich gewählte Modus ros benötigt ROS 2. Der Beobachter besitzt
keine Publisher, Fahrbefehle, Parameterzugriffe auf andere Knoten oder CAN-Sockets.
"""

import argparse
import json
import sys
import time
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import TextIO

from ap08_checks import Row, integer, require


def read_rows(stream: Iterable[str]) -> Iterable[Row]:
    """Lies genau ein Objekt pro Zeile und gib die Fehlerstelle an."""
    for line_number, line in enumerate(stream, 1):
        try:
            row = json.loads(line)
        except ValueError as error:
            raise ValueError(f"Defektes JSON in Zeile {line_number}") from error
        require(isinstance(row, dict), f"Kein Objekt in Zeile {line_number}")
        yield row


def record(
    stream: TextIO,
    condition: str,
    duration_us: int,
    uncertainty_us: int,
    observe: Callable[[Callable[[Row], None], int], None],
    clock_ns: Callable[[], int] = time.monotonic_ns,
) -> None:
    """Protokolliere Empfang und Zeitgrenzen auf derselben monotonen Uhr.

    Args:
        stream: Frisch geöffnete Datei, die auch bei Abbruch erhalten bleibt.
        condition: Versuchsart für Boden, Kantenwechsel, Vorrang, Diagnose oder INA260.
        duration_us: Vorgesehene Beobachtungsdauer in µs.
        uncertainty_us: Konservative Unsicherheit einer Differenz in µs.
        observe: Übergib dem Beobachter die Schreibfunktion und die Endzeit in ns.
        clock_ns: Gemeinsame Zeitbasis, im Test durch eine virtuelle Uhr ersetzt.
    """
    require(integer(duration_us) > 0, "Positive Messdauer erforderlich")
    start_ns = clock_ns()
    finish_ns = start_ns + duration_us * 1000

    def emit(row: Row) -> None:
        """Erfasse die Eingangszeit vor dem Schreiben auf den Datenträger."""
        elapsed_us = (clock_ns() - start_ns) // 1000
        if elapsed_us < duration_us:
            print(json.dumps({**row, "t_us": elapsed_us}, allow_nan=False), file=stream)

    print(
        json.dumps(
            {
                "kind": "start",
                "t_us": 0,
                "clock": "monotonic",
                "start_ns": start_ns,
                "condition": condition,
                "uncertainty_us": integer(uncertainty_us),
            }
        ),
        file=stream,
        flush=True,
    )
    complete = False
    try:
        observe(emit, finish_ns)
        complete = clock_ns() >= finish_ns
    finally:
        print(
            json.dumps(
                {
                    "kind": "end",
                    "t_us": duration_us if complete else (clock_ns() - start_ns) // 1000,
                    "complete": complete,
                }
            ),
            file=stream,
            flush=True,
        )
    require(complete, "Beobachtung vorzeitig beendet")


def _ros(stream: TextIO, condition: str, duration_us: int, uncertainty_us: int) -> None:
    """Beobachte Empfang, Publisher und passive Diagnose ohne Steuereingriff."""
    import rclpy
    from geometry_msgs.msg import Twist
    from rclpy.node import Node
    from rclpy.qos import qos_profile_sensor_data
    from sensor_msgs.msg import BatteryState
    from std_msgs.msg import Bool, String

    rclpy.init(args=[])
    node = Node("ap08_observer", enable_rosout=False, start_parameter_services=False)
    writer: Callable[[Row], None] | None = None

    def emit(row: Row) -> None:
        """Verwirf Beobachtungen aus der Anlaufphase der ROS-Knotensuche."""
        if writer is not None:
            writer(row)

    def callback(label: str) -> Callable[[Twist], None]:
        """Binde jede Twist-Quelle fest an ihren Namen."""

        def receive(msg: Twist) -> None:
            """Übernehme beide Komponenten aus derselben Nachricht."""
            emit({"kind": label, "velocity_x_mps": msg.linear.x, "yaw_rate_radps": msg.angular.z})

        return receive

    def listen_until(end_ns: int) -> None:
        """Begrenze die Wartezeit auch bei vollständig ausbleibenden Daten."""
        while rclpy.ok() and time.monotonic_ns() < end_ns:
            rclpy.spin_once(node, timeout_sec=0.02)

    def observe(write: Callable[[Row], None], finish_ns: int) -> None:
        """Aktiviere die Ausgabe erst mit dem Beginn des Messfensters."""
        nonlocal writer
        writer = write
        listen_until(finish_ns)

    try:
        if condition == "battery":
            node.create_subscription(
                BatteryState,
                "/battery",
                lambda msg: emit(
                    {"kind": "battery", "voltage_v": msg.voltage, "current_a": msg.current}
                ),
                qos_profile_sensor_data,
            )
        elif condition == "health":
            node.create_subscription(
                String,
                "/can/health",
                lambda msg: emit({"kind": "health", "report": json.loads(msg.data)}),
                10,
            )
        else:
            node.create_subscription(
                Bool,
                "/cliff",
                lambda msg: emit({"kind": "cliff", "active": msg.data}),
                qos_profile_sensor_data,
            )
            node.create_subscription(Twist, "/cmd_vel", callback("cmd"), qos_profile_sensor_data)
        if condition == "priority":
            for topic, kind in (("/dashboard_cmd_vel", "joystick"), ("/nav_cmd_vel", "navigation")):
                node.create_subscription(Twist, topic, callback(kind), qos_profile_sensor_data)
            node.create_timer(
                0.5,
                lambda: emit(
                    {
                        "kind": "publishers",
                        "names": [
                            info.node_name for info in node.get_publishers_info_by_topic("/cmd_vel")
                        ],
                    }
                ),
            )
        listen_until(time.monotonic_ns() + 2_000_000_000)
        record(stream, condition, duration_us, uncertainty_us, observe)
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


def main() -> int:
    """Übernimm eine JSONL-Spur oder starte die ausdrücklich gewählte passive ROS-Aufnahme."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=("import", "ros"))
    parser.add_argument("output", type=Path)
    parser.add_argument("--condition", choices=("ground", "edge", "health", "priority", "battery"))
    parser.add_argument("--duration-s", type=int)
    parser.add_argument("--uncertainty-us", type=int)
    args = parser.parse_args()
    if args.source == "ros" and (
        not args.condition
        or not args.duration_s
        or args.duration_s < 0
        or args.uncertainty_us is None
        or args.uncertainty_us < 0
    ):
        parser.error("ROS benötigt Versuchsart, positive Dauer und Unsicherheit")
    try:
        with args.output.open("x", encoding="utf-8") as stream:
            if args.source == "ros":
                _ros(stream, args.condition, args.duration_s * 1_000_000, args.uncertainty_us)
            else:
                count = 0
                for row in read_rows(sys.stdin):
                    print(json.dumps(row, allow_nan=False), file=stream)
                    count += 1
                require(count > 0, "Keine Eingabedaten")
    except (OSError, ValueError, ImportError, KeyboardInterrupt) as error:
        print(f"INCOMPLETE · {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
