"""Prüfe D-10 und AP01 mit lokalen ROS-Knoten in einem isolierten Jazzy-Container.

Keine Verbindung zu einem Fahrzeug. Sensorik, Ziele und Nav2-Befehle sind
synthetisch. Der einzige Ausgang endet im Prozess der Messung.
"""

import asyncio
import json
import time
from itertools import product
from pathlib import Path
from unittest.mock import patch

import dashboard_bridge as bridge
import rclpy
import websockets
from action_msgs.msg import GoalStatus, GoalStatusArray
from cliff_safety_node import CliffSafetyNode
from geometry_msgs.msg import Twist
from nav2_msgs.action import NavigateToPose
from rclpy.executors import SingleThreadedExecutor
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile
from sensor_msgs.msg import Range
from std_msgs.msg import Bool
from std_srvs.srv import Trigger


def _check_launch() -> None:
    """Prüfe die Startbedingungen des Original-Launchfiles ohne einen Prozess zu starten."""
    from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction
    from launch.launch_context import LaunchContext
    from launch.launch_description_sources import get_launch_description_from_python_launch_file
    from launch_ros.actions import Node as LaunchNode

    path = Path("amr/pi5/ros2_ws/src/my_bot/launch/full_stack.launch.py")
    description = get_launch_description_from_python_launch_file(str(path.resolve()))
    for safety, dashboard, navigation in product((False, True), repeat=3):
        context = LaunchContext()
        for argument in description.entities:
            if isinstance(argument, DeclareLaunchArgument) and argument.name.startswith("use_"):
                argument.execute(context)
        context.launch_configurations.update(
            use_cliff_safety=str(safety), use_dashboard=str(dashboard), use_nav=str(navigation)
        )
        forbidden = not safety and dashboard and navigation
        guard = next(item for item in description.entities if type(item) is OpaqueFunction)
        try:
            guard.execute(context)
        except RuntimeError as error:
            assert forbidden and "SIA-15" in str(error)
            continue
        assert not forbidden
        active = [
            item
            for item in description.entities
            if isinstance(item, LaunchNode | IncludeLaunchDescription)
            and (item.condition is None or item.condition.evaluate(context))
        ]
        nav_targets = [
            dict(item.launch_arguments)["cmd_vel_topic"]
            for item in active
            if isinstance(item, IncludeLaunchDescription)
            and "cmd_vel_topic" in dict(item.launch_arguments)
        ]
        assert nav_targets == (["/nav_cmd_vel" if safety else "/cmd_vel"] if navigation else [])
        names = [item.node_executable for item in active if isinstance(item, LaunchNode)]
        assert names.count("dashboard_bridge") == int(dashboard), names
        assert names.count("cliff_safety_node") == int(safety)
    print("Launch-Kombinationen 8/8")


async def _run(
    executor: SingleThreadedExecutor, dashboard: bridge.DashboardBridge, probe: Node
) -> None:
    """Vergleiche den Stopp mit und ohne Zuschauer und prüfe die Rückgabe per Dienst."""
    cliff = probe.create_publisher(Bool, "/cliff", 10)
    sonar = probe.create_publisher(Range, "/range/front", 10)
    nav = probe.create_publisher(Twist, "/nav_cmd_vel", 10)
    upstream = probe.create_publisher(Twist, "/cmd_vel_nav", 10)
    status = probe.create_publisher(
        GoalStatusArray,
        "/navigate_to_pose/_action/status",
        QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL),
    )
    feedback = probe.create_publisher(
        NavigateToPose.Impl.FeedbackMessage, "/navigate_to_pose/_action/feedback", 10
    )
    release = probe.create_client(Trigger, "/cliff_safety_node/release_to_nav")
    outputs: list[tuple[int, float]] = []

    def record(msg: Twist) -> None:
        outputs.append((time.monotonic_ns(), msg.linear.x))

    probe.create_subscription(Twist, "/cmd_vel", record, 10)
    goal = GoalStatus(status=GoalStatus.STATUS_EXECUTING)
    goal.goal_info.goal_id.uuid[0] = 1
    forward = Twist()
    forward.linear.x = 0.1

    async def pump(duration_s: float, *, send_upstream: bool = True) -> None:
        end_s = time.monotonic() + duration_s
        while time.monotonic() < end_s:
            cliff.publish(Bool(data=False))
            sonar.publish(Range(range=1.0))
            status.publish(GoalStatusArray(status_list=[goal]))
            feedback.publish(NavigateToPose.Impl.FeedbackMessage(goal_id=goal.goal_info.goal_id))
            if send_upstream:
                upstream.publish(forward)
            nav.publish(forward)
            tick_end_s = time.monotonic() + 0.02
            while time.monotonic() < tick_end_s:
                executor.spin_once(timeout_sec=0.001)
                await asyncio.sleep(0)

    await pump(0.6)
    publishers = probe.get_publishers_info_by_topic("/cmd_vel")
    assert [item.node_name for item in publishers] == ["cliff_safety_node"]
    assert dashboard.pub_cmd_vel.topic_name == "/dashboard_cmd_vel"
    assert outputs and outputs[-1][1] == 0.1
    assert release.service_is_ready()
    assert dashboard.ws_server is not None
    async with websockets.serve(dashboard.ws_server.handler, "127.0.0.1", 0) as server:
        url = f"ws://127.0.0.1:{server.sockets[0].getsockname()[1]}"
        async with websockets.connect(url) as controller, websockets.connect(url) as observer:
            await controller.recv()
            await observer.recv()
            for with_observer in (False, True):
                outputs.clear()
                sent_ns = time.monotonic_ns()
                await controller.send(
                    json.dumps({"op": "cmd_vel", "linear_x": -0.1, "angular_z": 0.0})
                )
                for _ in range(4):
                    await pump(0.195)
                    if with_observer:
                        await observer.send('{"op":"heartbeat"}')
                await pump(0.18)
                takeover = next(i for i, (_, speed_mps) in enumerate(outputs) if speed_mps == -0.1)
                stopped_ns = outputs[takeover + 1][0]
                assert all(speed_mps == 0.0 for _, speed_mps in outputs[takeover + 1 :])
                elapsed_ms = (stopped_ns - sent_ns) / 1e6
                assert 300 < elapsed_ms < 500
                print(f"Zuschauer-HB {with_observer}, Stopp nach {elapsed_ms:.2f} ms")
            await controller.send('{"op":"heartbeat"}')
            await pump(0.04)
            outputs.clear()
            result = release.call_async(Trigger.Request())
            await pump(0.08, send_upstream=False)
            assert result.done() and result.result().success
            assert not outputs
            await pump(0.10)
            assert outputs and outputs[-1][1] == 0.1
            print("Ein Publisher, Glätter allein gesperrt, neue Eingabe nach Rückgabe wirksam")


def main() -> None:
    """Verlange einen netzlosen Testcontainer und beende alle Testknoten."""
    if not Path("/.dockerenv").exists() or any(
        flags.parent.name != "lo" and int(flags.read_text(), 16) & 1
        for flags in Path("/sys/class/net").glob("*/flags")
    ):
        raise RuntimeError("Nur im isolierten Docker-Container mit --network none ausführen.")
    _check_launch()
    rclpy.init(args=["--ros-args", "-r", "dashboard_bridge:/cmd_vel:=/dashboard_cmd_vel"])
    executor = SingleThreadedExecutor()
    with patch.object(bridge.WebSocketServer, "start"), patch.object(bridge, "start_mjpeg_server"):
        dashboard = bridge.DashboardBridge()
    safety = CliffSafetyNode()
    probe = Node("ap02_probe")
    for node in (dashboard, safety, probe):
        executor.add_node(node)
    try:
        asyncio.run(_run(executor, dashboard, probe))
    finally:
        executor.shutdown()
        for node in (dashboard, safety, probe):
            node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
