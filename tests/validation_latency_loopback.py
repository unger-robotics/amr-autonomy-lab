"""Prüfe IT-09, Teil 5.1 mit ROS 2 und WebSocket ausschließlich im netzlosen Container."""

import asyncio
import threading
from pathlib import Path
from unittest.mock import patch

import rclpy
import websockets
from my_bot import dashboard_bridge as bridge
from my_bot import dashboard_latency_test as latency
from my_bot.cliff_safety_node import CliffSafetyNode
from rclpy.executors import SingleThreadedExecutor
from sensor_msgs.msg import Range
from std_msgs.msg import Bool


async def _run(dashboard: bridge.DashboardBridge, probe: latency.DashboardTestNode) -> None:
    """Prüfe die Zuordnung mit freien Sensoren und anschließend bei simulierter Kante."""
    cliff = probe.create_publisher(Bool, "/cliff", 10)
    sonar = probe.create_publisher(Range, "/range/front", 10)
    blocked = False

    def send_sensors() -> None:
        """Halte beide Eingänge der echten Sicherheitslogik mit synthetischen Daten aktuell."""
        cliff.publish(Bool(data=blocked))
        sonar.publish(Range(range=1.0))

    probe.create_timer(0.05, send_sensors)
    await asyncio.sleep(1.0)
    assert dashboard.pub_cmd_vel.topic_name == "/dashboard_cmd_vel"
    publishers = probe.get_publishers_info_by_topic("/cmd_vel")
    assert [item.node_name for item in publishers] == ["cliff_safety_node"]
    assert dashboard.ws_server is not None
    async with websockets.serve(dashboard.ws_server.handler, "127.0.0.1", 0) as server:
        url = f"ws://127.0.0.1:{server.sockets[0].getsockname()[1]}"
        result = await latency.measure_command_latency(url, probe, samples=100)
        metrics = result["metrics"]
        assert result["complete"] and result["result"] == "PASS"
        assert metrics["samples"] == 100 and metrics["max_ms"] < 300
        assert len({row["velocity_x_mps"] for row in metrics["measurements"]}) == 100
        print(f"Freier Pfad 100/100, Maximum {metrics['max_ms']:.6f} ms")

        blocked = True
        await asyncio.sleep(0.2)
        result = await latency.measure_command_latency(url, probe, samples=3)
        metrics = result["metrics"]
        assert not result["complete"] and result["result"] == "FAIL"
        assert metrics["missing"] == metrics["timeouts"] == 3 and metrics["samples"] == 0
        print("Gesperrter Pfad 0/3, alle drei fehlenden Antworten erkannt")


def main() -> None:
    """Verhindere Verbindungen zu Fahrzeugen und binde den Server nur an Loopback."""
    if not Path("/.dockerenv").exists() or any(
        flags.parent.name != "lo" and int(flags.read_text(), 16) & 1
        for flags in Path("/sys/class/net").glob("*/flags")
    ):
        raise RuntimeError("Nur im isolierten Docker-Container mit --network none ausführen.")
    rclpy.init(args=["--ros-args", "-r", "dashboard_bridge:/cmd_vel:=/dashboard_cmd_vel"])
    executor = SingleThreadedExecutor()
    with patch.object(bridge.WebSocketServer, "start"), patch.object(bridge, "start_mjpeg_server"):
        dashboard = bridge.DashboardBridge()
    probe = latency.DashboardTestNode()
    nodes = (dashboard, CliffSafetyNode(), probe)
    for node in nodes:
        executor.add_node(node)
    thread = threading.Thread(target=executor.spin, daemon=True)
    thread.start()
    try:
        asyncio.run(_run(dashboard, probe))
    finally:
        executor.shutdown()
        thread.join(timeout=3)
        for node in nodes:
            node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
