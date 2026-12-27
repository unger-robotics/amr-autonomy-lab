"""Prüfe FA-13 mit zwei lokalen WebSockets und dem echten Jazzy-Timer.

Nur für den isolierten Testcontainer ohne Netzwerk. Der Fahrbefehl endet in
einer Warteschlange im Prozess. Kein Fahrtest und kein Nachweis für IT-09.
"""

import asyncio
import json
import threading
import time
from types import SimpleNamespace
from unittest.mock import patch

import dashboard_bridge as bridge
import rclpy
import websockets

COMMAND = json.dumps({"op": "cmd_vel", "linear_x": 0.1, "angular_z": 0.0})
HEARTBEAT = json.dumps({"op": "heartbeat"})


async def _run_scenario(
    node: bridge.DashboardBridge, initial_heartbeat: bool, observer: bool
) -> None:
    """Vergleiche bei offener Verbindung den ersten Fahrbefehl und den ersten Stopp."""
    loop = asyncio.get_running_loop()
    outputs: asyncio.Queue[tuple[int, float, float]] = asyncio.Queue()

    def record_output(message: bridge.Twist) -> None:
        """Erfasse die Ausgabe aus dem WebSocket- oder ROS-Timer-Thread."""
        sample = (time.monotonic_ns(), message.linear.x, message.angular.z)
        loop.call_soon_threadsafe(outputs.put_nowait, sample)

    node.pub_cmd_vel = SimpleNamespace(publish=record_output)
    async with websockets.serve(node.ws_server.handler, "127.0.0.1", 0) as server:
        port = server.sockets[0].getsockname()[1]
        url = f"ws://127.0.0.1:{port}"
        async with websockets.connect(url) as controller, websockets.connect(url) as spectator:
            await controller.recv()
            await spectator.recv()
            if initial_heartbeat:
                await controller.send(HEARTBEAT)
            sent_at_ns = time.monotonic_ns()
            await controller.send(COMMAND)
            _, velocity_x_mps, yaw_rate_radps = await asyncio.wait_for(outputs.get(), 1)
            assert (velocity_x_mps, yaw_rate_radps) == (0.1, 0.0)
            if observer:
                for _ in range(4):
                    await asyncio.sleep(0.2)
                    await spectator.send(HEARTBEAT)
            stopped_at_ns, velocity_x_mps, yaw_rate_radps = await asyncio.wait_for(outputs.get(), 1)
            assert (velocity_x_mps, yaw_rate_radps) == (0.0, 0.0)
            elapsed_ms = (stopped_at_ns - sent_at_ns) / 1_000_000
            print(
                f"Start-HB {initial_heartbeat}, Zuschauer-HB {observer}, Stopp {elapsed_ms:.2f} ms"
            )
            assert 300 < elapsed_ms < 500


def main() -> None:
    """Prüfe alle Kombinationen mit und ohne initialen bzw. fremden Heartbeat."""
    rclpy.init(args=["--ros-args", "-r", "/cmd_vel:=/ap01/unused"])
    # Nur die Testverbindungen öffnen. Der reguläre Server und die Kamera bleiben aus.
    with patch.object(bridge.WebSocketServer, "start"), patch.object(bridge, "start_mjpeg_server"):
        node = bridge.DashboardBridge()
    thread = threading.Thread(target=rclpy.spin, args=(node,))
    thread.start()
    try:
        for initial_heartbeat in (False, True):
            for observer in (False, True):
                asyncio.run(_run_scenario(node, initial_heartbeat, observer))
    finally:
        rclpy.shutdown()
        thread.join()
        node.destroy_node()


if __name__ == "__main__":
    main()
