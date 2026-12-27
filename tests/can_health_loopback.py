"""Prüfe die passive Brücke mit ROS 2 und einem lokalen Datagrammpaar ohne CAN-Hardware."""

import json
import socket
import struct
import time
from types import SimpleNamespace
from unittest.mock import patch

import can_bridge_node as bridge
import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class LocalReceiver:
    """Ersetze ausschließlich den CAN-Treiber durch einen lokalen Datagrammempfänger."""

    def __init__(self, receiver: socket.socket) -> None:
        """Übernimm den lokalen Empfangskanal."""
        self.fileno = receiver.fileno
        self.setblocking = receiver.setblocking
        self.recv = receiver.recv
        self.close = receiver.close

    def bind(self, address: tuple[str]) -> None:
        """Prüfe den Namen der vorgesehenen Schnittstelle."""
        assert address == ("can0",)

    def setsockopt(self, level: int, option: int, mask: bytes) -> None:
        """Kontrolliere die Aktivierung sämtlicher Fehlerklassen."""
        assert (level, option, mask) == (101, 2, struct.pack("=I", 0x1FFFFFFF))


def main() -> None:
    """Beobachte Alter, Ausfall und Wiederkehr beider ECUs am ROS-Empfänger."""
    receiver, sender = socket.socketpair(type=socket.SOCK_DGRAM)
    local_socket = SimpleNamespace(
        socket=lambda *_args: LocalReceiver(receiver),
        AF_CAN=socket.AF_CAN,
        SOCK_RAW=socket.SOCK_RAW,
        CAN_RAW=socket.CAN_RAW,
    )
    rclpy.init(args=["--ros-args", "-p", "passive:=true"])
    with patch.object(bridge, "socket", local_socket):
        node = bridge.CanBridgeNode()
    observer = Node("health_observer")
    observations: list[tuple[float, dict]] = []

    def store_report(message: String) -> None:
        """Erfasse den Zeitpunkt am unabhängigen Empfänger."""
        observations.append((time.monotonic(), json.loads(message.data)))

    observer.create_subscription(String, "/can/health", store_report, 10)
    try:
        assert node.passive
        assert node.count_subscribers("/servo_cmd") == 0
        assert node.count_publishers("/imu") == 0 and node.count_publishers("/can/imu") == 1
        start_s = time.monotonic()
        next_send_s = 0.0
        while (elapsed_s := time.monotonic() - start_s) < 5.5:
            if elapsed_s >= next_send_s:
                next_send_s += 0.2
                for identifier, size in ((0x1F0, 8), (0x2F0, 2)):
                    if identifier == 0x1F0 and 0.6 < elapsed_s < 4.5:
                        continue
                    sender.send(
                        struct.pack(bridge.CAN_FRAME_FMT, identifier, size, bytes([4]) + bytes(7))
                    )
            rclpy.spin_once(node, timeout_sec=0.005)
            rclpy.spin_once(observer, timeout_sec=0.005)
        assert len(observations) >= 8
        gaps_s = [b[0] - a[0] for a, b in zip(observations, observations[1:], strict=False)]
        assert max(gaps_s) <= 1.0
        states = [report["heartbeat"] for _, report in observations]
        assert {"sensor": "ECU_LOST", "drive": "OK"} in states
        assert states[-1] == {"sensor": "OK", "drive": "OK"}
        assert all(report["error_filter"] and report["passive"] for _, report in observations)
        print(f"{len(states)} Diagnosen, größte Lücke {max(gaps_s):.3f} s, Wiederkehr bestätigt")
    finally:
        node.destroy_node()
        observer.destroy_node()
        receiver.close()
        sender.close()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
