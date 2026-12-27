"""Prüfe FA-13 an der Bridge und am IT-09-Auswerter ohne Fahrzeug und ROS-Graph.

Die virtuelle Uhr misst bis zur Ausgabe der Bridge. Den tatsächlichen Nullbefehl
auf /cmd_vel muss IT-09 später am integrierten System nachweisen.
"""

import asyncio
import importlib.util
import json
import queue
import sys
import threading
import time
from collections.abc import Callable
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

SCRIPTS = Path(__file__).parents[1] / "amr" / "scripts"
# Auch test_dashboard_stream importiert diese Liste unter ihrem bisherigen Namen.
FREMDMODULE = """numpy websockets cv2 cv_bridge rclpy rclpy.action rclpy.clock rclpy.duration
rclpy.node rclpy.qos rclpy.signals geometry_msgs geometry_msgs.msg nav2_msgs nav2_msgs.action
nav_msgs nav_msgs.msg sensor_msgs sensor_msgs.msg std_msgs std_msgs.msg tf2_msgs tf2_msgs.msg""".split()
COMMAND = {"op": "cmd_vel", "linear_x": 0.1, "angular_z": -0.2}
HEARTBEAT = {"op": "heartbeat"}


@pytest.fixture
def load_script(monkeypatch: pytest.MonkeyPatch) -> Callable[[str], ModuleType]:
    """Lade ein Projektskript mit Attrappen für externe Laufzeitmodule."""
    for name in FREMDMODULE:
        monkeypatch.setitem(sys.modules, name, MagicMock())
    monkeypatch.setattr(sys.modules["rclpy.node"], "Node", type("Node", (), {}))

    def load(name: str) -> ModuleType:
        spec = importlib.util.spec_from_file_location(f"{name}_probe", SCRIPTS / f"{name}.py")
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    return load


class BridgeProbe:
    """Führe echte Client- und Timer-Callbacks mit einem aufzeichnenden Publisher aus."""

    def __init__(self, module: Any) -> None:
        self.now_ms = 0
        self.wall_s = 1000.0
        self.period_ms = round(module.DEADMAN_CHECK_S * 1000)
        self.outputs: list[tuple[int, float, float]] = []
        module.time = SimpleNamespace(
            monotonic_ns=lambda: self.now_ms * 1_000_000, time=lambda: self.wall_s
        )
        module.Twist = lambda: SimpleNamespace(
            linear=SimpleNamespace(x=0.0), angular=SimpleNamespace(z=0.0)
        )
        module.websockets.exceptions.ConnectionClosed = ConnectionError
        self.node = module.DashboardBridge.__new__(module.DashboardBridge)
        self.node.lock = threading.Lock()
        self.node.shutting_down = False
        self.node._last_controller_activity_ns = None
        self.node._last_deadman_stop_ns = None
        self.node.vision_enabled = False
        self.node.get_logger = MagicMock()
        self.node.cancel_nav_goal = MagicMock()
        self.node.pub_cmd_vel = MagicMock()
        self.node.pub_cmd_vel.publish.side_effect = lambda msg: self.outputs.append(
            (self.now_ms, msg.linear.x, msg.angular.z)
        )
        self.server = module.WebSocketServer(self.node)
        self.controller, self.observer = object(), object()
        self.server.clients.update((self.controller, self.observer))

    def send(self, client: object, message: dict) -> None:
        """Übergebe eine Nachricht an die originale WebSocket-Verarbeitung."""
        self.server._handle_message(client, message)

    def advance(self, duration_ms: int, phase_ms: int = 0) -> None:
        """Prüfe ab dem Phasenversatz im festen Raster bis vor das Intervallende."""
        end_ms = self.now_ms + duration_ms
        for tick_ms in range(self.now_ms + phase_ms, end_ms, self.period_ms):
            self.now_ms = tick_ms
            self.node._deadman_cb()
        self.now_ms = end_ms

    @property
    def stop_times_ms(self) -> list[int]:
        """Liefere die Zeitpunkte der tatsächlich ausgegebenen Nullbefehle."""
        return [
            time_ms
            for time_ms, velocity_x_mps, yaw_rate_radps in self.outputs
            if velocity_x_mps == 0.0 and yaw_rate_radps == 0.0
        ]


@pytest.fixture
def bridge(load_script: Callable[[str], ModuleType]) -> BridgeProbe:
    """Erzeuge zwei verbundene Clients ohne vorherige Steuerberechtigung."""
    return BridgeProbe(load_script("dashboard_bridge"))


@pytest.mark.parametrize("initial_heartbeat", [True, False])
def test_observer_heartbeat_does_not_extend_controller_timeout(
    load_script: Callable[[str], ModuleType], initial_heartbeat: bool
) -> None:
    """Vergleiche bei offener Verbindung die Zeitspur mit und ohne Zuschauer."""
    traces = []
    for with_observer in (False, True):
        probe = BridgeProbe(load_script("dashboard_bridge"))
        if initial_heartbeat:
            probe.send(probe.controller, HEARTBEAT)
        probe.send(probe.controller, COMMAND)
        assert probe.server.controller_ws is probe.controller
        assert probe.outputs == [(0, 0.1, -0.2)]
        for _ in range(4):
            probe.advance(200)
            if with_observer:
                probe.send(probe.observer, HEARTBEAT)
        probe.advance(200)
        traces.append(probe.stop_times_ms)
    assert traces[0] == traces[1]
    assert traces[0] and 300 < traces[0][0] <= 350


@pytest.mark.parametrize("phase_ms", range(50))
def test_first_command_arms_deadman_at_every_timer_phase(
    bridge: BridgeProbe, phase_ms: int
) -> None:
    """Prüfe alle Millisekundenlagen im 50-ms-Raster, auch bei Zeitursprung null."""
    bridge.send(bridge.controller, COMMAND)
    bridge.advance(1000, phase_ms)
    assert bridge.stop_times_ms[0] == 300 + (phase_ms or 50)


def test_repeated_stops_are_at_least_300_ms_apart(bridge: BridgeProbe) -> None:
    """Begrenze die Wiederholrate bei dauerhaft offener, stummer Verbindung."""
    bridge.send(bridge.controller, COMMAND)
    bridge.advance(3000)
    times_ms = bridge.stop_times_ms
    assert len(times_ms) > 1
    assert all(
        next_ms - previous_ms >= 300
        for previous_ms, next_ms in zip(times_ms, times_ms[1:], strict=False)
    )


def test_heartbeat_alone_does_not_claim_control(bridge: BridgeProbe) -> None:
    """Vermeide Stoppbefehle ohne vorherige Steuerung."""
    bridge.node.record_heartbeat()
    bridge.advance(1000)
    bridge.send(bridge.observer, HEARTBEAT)
    bridge.advance(1000)
    assert bridge.outputs == []
    assert bridge.server.controller_ws is None
    bridge.send(bridge.controller, COMMAND)
    assert bridge.outputs == [(2000, 0.1, -0.2)]


@pytest.mark.parametrize("activity", [HEARTBEAT, COMMAND])
def test_only_controller_activity_refreshes_timeout(bridge: BridgeProbe, activity: dict) -> None:
    """Ignoriere fremde Befehle auch dann, wenn der Controller später verstummt."""
    bridge.send(bridge.controller, COMMAND)
    for _ in range(5):
        bridge.advance(200)
        bridge.send(bridge.controller, activity)
    bridge.advance(200)
    before = bridge.outputs.copy()
    bridge.send(bridge.observer, {**COMMAND, "linear_x": -0.3})
    assert bridge.outputs == before and not bridge.stop_times_ms
    bridge.advance(300)
    assert bridge.stop_times_ms == [1350]


def test_fresh_activity_resets_stop_interval(bridge: BridgeProbe) -> None:
    """Überwache nach dem ersten Stopp wieder die letzte gültige Aktivität."""
    bridge.send(bridge.controller, COMMAND)
    bridge.advance(400)
    bridge.send(bridge.controller, HEARTBEAT)
    bridge.advance(400)
    assert bridge.stop_times_ms == [350, 750]


def test_wall_clock_jumps_do_not_shift_deadline(bridge: BridgeProbe) -> None:
    """Ignoriere Vor- und Rücksprünge der Kalenderuhr."""
    bridge.send(bridge.controller, COMMAND)
    bridge.wall_s += 3600
    bridge.advance(200)
    bridge.wall_s -= 7200
    bridge.advance(300)
    assert bridge.stop_times_ms == [350]


def test_disconnect_and_takeover_ignore_delayed_messages(bridge: BridgeProbe) -> None:
    """Stoppe beim Trennen und übertrage keine alte Frist auf die neue Verbindung."""
    server = bridge.server
    bridge.send(bridge.controller, COMMAND)
    bridge.advance(200)
    server._disconnect_client(bridge.controller)
    assert bridge.stop_times_ms == [200]
    bridge.send(bridge.controller, COMMAND)
    assert server.controller_ws is None
    bridge.advance(500)
    bridge.send(bridge.observer, COMMAND)
    bridge.advance(200)
    bridge.send(bridge.controller, HEARTBEAT)
    bridge.send(bridge.controller, COMMAND)
    server._disconnect_client(bridge.controller)
    assert server.controller_ws is bridge.observer
    bridge.advance(300)
    assert bridge.outputs == [(0, 0.1, -0.2), (200, 0, 0), (700, 0.1, -0.2), (1050, 0, 0)]


def test_regular_close_stops_last_controller_once(bridge: BridgeProbe) -> None:
    """Prüfe das Ende des echten Empfangsloops inklusive der letzten Verbindung."""
    server = bridge.server
    server.clients.clear()
    client = MagicMock()
    client.send = AsyncMock()
    client.__aiter__.return_value = ["{", "null", json.dumps(COMMAND)]
    asyncio.run(server.handler(client))
    bridge.advance(1000)
    assert not server.clients and server.controller_ws is None
    assert bridge.outputs == [(0, 0.1, -0.2), (0, 0, 0)]
    bridge.node.cancel_nav_goal.assert_called_once_with()


def test_connection_error_stops_controller_with_observer_present(bridge: BridgeProbe) -> None:
    """Prüfe Verbindungsabbruch und das getrennte Aufräumen des letzten Zuschauers."""
    server = bridge.server
    server.clients = {bridge.observer}
    client = MagicMock()
    client.send = AsyncMock()

    async def interrupted_stream():
        yield json.dumps(COMMAND)
        raise ConnectionError

    client.__aiter__.side_effect = interrupted_stream
    asyncio.run(server.handler(client))
    assert bridge.outputs == [(0, 0.1, -0.2), (0, 0, 0)]
    bridge.node.cancel_nav_goal.assert_not_called()
    bridge.advance(500)
    server._disconnect_client(bridge.observer)
    bridge.node.cancel_nav_goal.assert_called_once_with()
    assert bridge.stop_times_ms == [0, 500]
    asyncio.run(server.broadcast("no clients"))
    assert bridge.stop_times_ms == [0, 500]


def test_broadcast_failure_releases_only_failed_controller(bridge: BridgeProbe) -> None:
    """Beende eine ausgefallene Sitzung auch bei einem Sendefehler."""
    server = bridge.server
    controller = SimpleClient()
    observer = SimpleClient()
    server.clients = {controller, observer}
    bridge.send(controller, COMMAND)
    observer.send.side_effect = ConnectionError
    asyncio.run(server.broadcast("first"))
    active_client = server.controller_ws
    assert active_client is controller and not bridge.stop_times_ms
    controller.send.side_effect = ConnectionError
    asyncio.run(server.broadcast("second"))
    assert not server.clients and server.controller_ws is None
    assert bridge.stop_times_ms == [0]


class SimpleClient:
    """Biete eine nachgebildete asynchrone Sendefunktion je Verbindung an."""

    def __init__(self) -> None:
        self.send = AsyncMock()


def test_shutdown_rejects_controller_command(bridge: BridgeProbe) -> None:
    """Erhalte die Sperre gegen Fahrbefehle nach dem finalen Stopp."""
    bridge.node.publish_final_stop()
    bridge.send(bridge.controller, COMMAND)
    bridge.advance(1000)
    assert bridge.outputs == [(0, 0, 0)]
    assert bridge.server.controller_ws is None


def test_internal_command_cannot_refresh_controller(bridge: BridgeProbe) -> None:
    """Unterscheide intern veröffentlichte Sollwerte vom WebSocket-Lebenszeichen."""
    bridge.send(bridge.controller, COMMAND)
    bridge.advance(200)
    bridge.node.publish_cmd_vel(0.2, 0.0)
    bridge.advance(300)
    assert bridge.stop_times_ms == [350]


def test_velocity_limits_and_zero_command(bridge: BridgeProbe) -> None:
    """Erhalte die Begrenzung beider Achsen und akzeptiere den expliziten Nullbefehl."""
    bridge.send(bridge.controller, {"op": "cmd_vel", "linear_x": -2, "angular_z": 4})
    bridge.advance(200)
    bridge.send(bridge.controller, {"op": "cmd_vel", "linear_x": 0, "angular_z": 0})
    bridge.advance(400)
    assert bridge.outputs == [(0, -0.4, 1.0), (200, 0, 0), (550, 0, 0)]


@pytest.mark.parametrize("missing", ["linear_x", "angular_z"])
def test_incomplete_command_does_not_claim_control(bridge: BridgeProbe, missing: str) -> None:
    """Verlange beide Komponenten des vereinbarten CmdVelMsg-Formats."""
    incomplete = COMMAND.copy()
    del incomplete[missing]
    bridge.send(bridge.observer, incomplete)
    assert not bridge.outputs and bridge.server.controller_ws is None


def test_failed_publication_does_not_arm_deadman(bridge: BridgeProbe) -> None:
    """Übernimm den Client erst nach erfolgreicher Ausgabe."""
    bridge.node.pub_cmd_vel.publish.side_effect = RuntimeError("Ausgabe gescheitert")
    with pytest.raises(RuntimeError, match="Ausgabe gescheitert"):
        bridge.send(bridge.controller, COMMAND)
    assert bridge.server.controller_ws is None
    bridge.advance(500)
    bridge.node.pub_cmd_vel.publish.assert_called_once()


def test_server_schedules_only_on_started_loop(bridge: BridgeProbe) -> None:
    """Prüfe die Weitergabe an den Eventloop mit einer lokalen Aufgabe ohne Fahrzeug."""
    server = bridge.server
    with pytest.raises(RuntimeError, match="Eventloop"):
        server._schedule(asyncio.sleep(0))

    async def run_task() -> None:
        server.loop = asyncio.get_running_loop()
        completed = asyncio.Event()

        async def signal_completion() -> None:
            completed.set()

        server._schedule(signal_completion())
        await asyncio.wait_for(completed.wait(), 1)

    asyncio.run(run_task())


@pytest.mark.parametrize(
    "invalid", [None, True, "bad", float("nan"), float("inf"), pytest.param(10**400, id="overflow")]
)
def test_invalid_command_cannot_claim_or_refresh_control(
    bridge: BridgeProbe, invalid: object
) -> None:
    """Lasse fehlerhafte Komponenten weder die Steuerung übernehmen noch die Frist ändern."""
    bad_command = {**COMMAND, "angular_z": invalid}
    bridge.send(bridge.observer, bad_command)
    assert bridge.server.controller_ws is None
    bridge.send(bridge.controller, COMMAND)
    bridge.advance(200)
    bridge.send(bridge.controller, bad_command)
    bridge.advance(300)
    assert bridge.outputs == [(0, 0.1, -0.2), (350, 0, 0)]


def _measure_deadman(module: Any, delay_s: float | None = None, moving: bool = True) -> dict:
    """Simuliere die Gegenstelle von IT-09 mit einem Stopp nach dem letzten Heartbeat."""
    module.DEADMAN_LAEUFE, module.DEADMAN_FAHRT_S = 2, 0.2
    node = SimpleNamespace(cmd_vel_queue=queue.Queue(), get_logger=MagicMock())

    class Peer:
        """Plane je Lebenszeichen höchstens einen ausstehenden Stopp."""

        stop_handle: asyncio.TimerHandle | None = None

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            if self.stop_handle:
                self.stop_handle.cancel()

        async def send(self, text: str) -> None:
            """Liefere den Fahrbefehl oder plane die verzögerte Stoppantwort."""
            if json.loads(text)["op"] == "cmd_vel":
                if moving:
                    node.cmd_vel_queue.put((time.monotonic(), 0.05, 0.0))
                return
            if delay_s is None:
                return
            if self.stop_handle:
                self.stop_handle.cancel()
            self.stop_handle = asyncio.get_running_loop().call_later(
                delay_s, lambda: node.cmd_vel_queue.put((time.monotonic(), 0.0, 0.0))
            )

    module.websockets = SimpleNamespace(connect=lambda _url: Peer())
    return asyncio.run(module.test_deadman_timer("ws://probe", node))


@pytest.mark.parametrize(("delay_s", "expected"), [(0.35, "PASS"), (0.55, "FAIL")])
def test_measurement_starts_at_last_heartbeat(
    load_script: Callable[[str], ModuleType], delay_s: float, expected: str
) -> None:
    """Prüfe, dass IT-09 die Zeit ab dem letzten Lebenszeichen misst."""
    result = _measure_deadman(load_script("dashboard_latency_test"), delay_s)
    assert result["result"] == expected
    assert delay_s * 1000 - 5 <= result["metrics"]["stopp_ms"] <= delay_s * 1000 + 100
    assert len(result["metrics"]["stopp_ms_laeufe"]) == 2


@pytest.mark.parametrize(
    ("scenario", "reason"),
    [
        ({"delay_s": None}, "kein Stopp-Twist"),
        ({"delay_s": 0.02}, "nicht vom Deadman"),
        ({"delay_s": 0.35, "moving": False}, "kein Fahrbefehl"),
    ],
)
def test_measurement_rejects_invalid_runs(
    load_script: Callable[[str], ModuleType], scenario: dict, reason: str
) -> None:
    """Verwirf fehlende oder verfrühte Stopps sowie Läufe ohne vorherige Fahrt."""
    result = _measure_deadman(load_script("dashboard_latency_test"), **scenario)
    assert result["result"] == "FAIL" and reason in result["metrics"]["fehler"]


@pytest.mark.parametrize(("stop_ms", "expected"), [(499, "PASS"), (500, "FAIL"), (501, "FAIL")])
def test_deadman_evaluator_has_strict_limit(
    load_script: Callable[[str], ModuleType], stop_ms: int, expected: str
) -> None:
    """Prüfe die echte IT-09-Entscheidung mit exakt vorgegebenen Laufzeiten in ms."""
    module: Any = load_script("dashboard_latency_test")
    module.DEADMAN_LAEUFE = 2
    module.websockets = SimpleNamespace(connect=lambda _url: MagicMock())
    module.asyncio = SimpleNamespace(sleep=AsyncMock())
    module._deadman_lauf = AsyncMock(side_effect=[(350, None), (stop_ms, None)])
    result = asyncio.run(module.test_deadman_timer("ws://probe", MagicMock()))
    assert result["metrics"]["stopp_ms"] == stop_ms
    assert result["result"] == expected


def test_measurement_uses_bridge_timeout(load_script: Callable[[str], ModuleType]) -> None:
    """Halte die Erkennungsfrist von Bridge und IT-09 konsistent."""
    timeout_s = load_script("dashboard_bridge").DEADMAN_TIMEOUT_S
    assert timeout_s * 1000 == load_script("dashboard_latency_test").DEADMAN_TIMEOUT_MS
