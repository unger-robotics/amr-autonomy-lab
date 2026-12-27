"""Prüfe die passive Diagnose und deren Zeitgrenzen mit virtueller Uhr."""

from pathlib import Path

import can_health as health
import pytest


@pytest.mark.parametrize(("frame_id", "size", "node"), [(0x1F0, 8, "sensor"), (0x2F0, 2, "drive")])
def test_heartbeat_timeout_and_recovery(frame_id: int, size: int, node: str) -> None:
    """Prüfe die vorläufige Schwelle direkt davor, darauf und bei Wiederkehr."""
    observer = health.CanHealth(0)
    assert observer.snapshot(0)["heartbeat"] == {"sensor": "WAITING", "drive": "WAITING"}
    assert observer.observe(frame_id, size, 1_000_000_000)
    assert not observer.observe(frame_id, size - 1, 2_000_000_000)
    other = "sensor" if node == "drive" else "drive"
    assert observer.snapshot(3_999_999_999)["heartbeat"] == {node: "OK", other: "ECU_LOST"}
    assert set(observer.snapshot(4_000_000_000)["heartbeat"].values()) == {"ECU_LOST"}
    assert observer.observe(frame_id, size, 4_000_000_001)
    report = observer.snapshot(4_000_000_001)
    assert report["heartbeat"] == {node: "OK", other: "ECU_LOST"}
    assert len(report["frame_age_ms"]) == 12 and report["frame_age_ms"][f"0x{frame_id:03X}"] == 0
    assert report["frame_age_ms"]["0x141"] is None


def test_bus_off_and_restart() -> None:
    """Bewahre Bus-Off bis zum expliziten Neustart und trenne Daten von Fehlern."""
    observer = health.CanHealth(0)
    observer.observe(health.ERROR_FLAG | health.BUS_OFF, 8, 0)
    observer.observe(health.ERROR_FLAG | 4, 8, 1)
    observer.observe(0x141, 1, 2)
    assert observer.snapshot(3)["bus_state"] == "BUS_OFF"
    observer.observe(health.ERROR_FLAG | health.RESTARTED, 8, 4)
    state = observer.snapshot(1_000_002)
    assert state["error_frames"] == 3 and state["bus_state"] == "RESTARTED"
    assert state["frame_age_ms"]["0x141"] == 1
    assert health.PUBLISH_PERIOD_S <= 1


def test_full_stack_passive_parameter() -> None:
    """Kopple den Schutz der Standard-Topics an den gleichzeitig gestarteten Sensor-Agenten."""
    launch = Path(__file__).parents[1] / "amr/pi5/ros2_ws/src/my_bot/launch/full_stack.launch.py"
    source = launch.read_text(encoding="utf-8").split("can_bridge_node = Node(", 1)[1]
    assert (
        '"passive": ParameterValue(LaunchConfiguration("use_sensors"), value_type=bool)' in source
    )
