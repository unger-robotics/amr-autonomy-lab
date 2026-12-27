"""Echte Firmware-Header mit nachgebildetem I2C- und CAN-Controller und virtueller Uhr testen."""

import re
import subprocess
from pathlib import Path

import can_model
import pytest

HERE = Path(__file__).parent / "firmware"
MCU = HERE.parents[1] / "amr" / "mcu_firmware"


@pytest.mark.parametrize("node", ["sensor_node", "drive_node"])
def test_firmware(node, tmp_path):
    """Übersetze und prüfe den echten Firmwarepfad mit Hardwareattrappen."""
    binary = tmp_path / node
    subprocess.run(
        [
            "c++",
            "-std=c++17",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-I",
            str(HERE),
            "-I",
            str(MCU / "common"),
            "-I",
            str(MCU / node / "include"),
            str(HERE / f"{node}.cpp"),
            "-o",
            str(binary),
        ],
        check=True,
    )
    subprocess.run([binary], check=True, timeout=10)


@pytest.mark.parametrize("node", ["sensor_node", "drive_node"])
def test_topics_only_via_ros_topics(node):
    """Direkt angelegte Topics haetten wieder 1 s Wartezeit und zehn Empfangspuffer."""
    source = (MCU / node / "src" / "main.cpp").read_text()
    assert not re.search(r"\brclc_(publisher|subscription)_init", source)
    assert "amr::ros::linkHeartbeat();" in source


@pytest.mark.parametrize("node", ["sensor_node", "drive_node"])
def test_setup_checks_every_step(node):
    """Ohne Neustart nach einem Fehler bliebe der Knoten auf ROS stumm."""
    source = (MCU / node / "src" / "main.cpp").read_text()
    setup = source[source.index("void setup()") : source.index("void loop()")]
    steps = r"\b(?:rclc_(?:support|node|executor)_\w+|amr::ros::(?:advertise|subscribeLatest))\("
    assert len(re.findall(steps, setup)) == len(re.findall(r"\brequire\(\s*" + steps, setup)) >= 10
    assert "amr::health::restartUnless(rc == RCL_RET_OK" in setup
    assert not re.search(r"while \((?:1|true)\)|for \(;;\)", setup)


def test_servo_limits_match():
    """Schieberegler und Sprachbefehle bleiben in den Grenzen der Firmware."""
    root = MCU.parents[1]
    config = (MCU / "sensor_node" / "include" / "config_sensors.h").read_text()
    limit = {
        name: float(value)
        for name, value in re.findall(r"(\w+_limit_\w+_deg) = ([\d.]+)f;", config)
    }
    sliders = (root / "dashboard" / "src" / "components" / "ServoControl.tsx").read_text()
    for axis in ("pan", "tilt"):
        pattern = rf"{axis.upper()}_LIMITS = {{ min: (\d+), max: (\d+) }}"
        [(low, high)] = re.findall(pattern, sliders)
        assert limit[f"{axis}_limit_min_deg"] == float(low)
        assert limit[f"{axis}_limit_max_deg"] == float(high)
    bridge = (root / "amr" / "scripts" / "dashboard_bridge.py").read_text()
    [pan_map] = re.findall(r"pan_map = {(.*?)}", bridge, re.S)
    pan = {word: float(angle) for word, angle in re.findall(r'"(\w+)": (\d+)', pan_map)}
    assert pan["links"] == limit["pan_limit_max_deg"]
    assert pan["rechts"] == limit["pan_limit_min_deg"]


DRIVE_FRAMES = {
    "sendOdomPos": 0x200,
    "sendOdomHeading": 0x201,
    "sendEncoder": 0x210,
    "sendMotorPwm": 0x220,
    "sendHeartbeat": 0x2F0,
}
SENSOR_FRAMES = {
    "send_range": 0x110,
    "send_cliff": 0x120,
    "send_imu_acceleration": 0x130,
    "send_imu_heading": 0x131,
    "send_battery": 0x140,
    "send_battery_shutdown": 0x141,
    "send_heartbeat": 0x1F0,
}


@pytest.mark.parametrize(
    ("node", "config", "frames"),
    [
        ("drive_node", "config_drive.h", DRIVE_FRAMES),
        ("sensor_node", "config_sensors.h", SENSOR_FRAMES),
    ],
    ids=["drive_node", "sensor_node"],
)
def test_send_plan_matches_dbc(node, config, frames):
    """Jede zyklische Nachricht liegt auf dem Sendeplatz, den die DBC vorgibt (SA-20)."""
    db = can_model.load_database()
    slots = {
        name: (int(cycle), int(offset))
        for name, cycle, offset in re.findall(
            r"SendSlot (slot_\w+)\{(\d+), (\d+)\}", (MCU / node / "include" / config).read_text()
        )
    }
    source = (MCU / node / "src" / "main.cpp").read_text()
    # Jede Sendung gehoert zum zuletzt genannten Platz und kommt im Quelltext genau einmal vor.
    plan, slot = [], None
    for name, send in re.findall(r"\bcan::(slot_\w+)\.due\(|\bcan\.(send\w+)\(", source):
        if name:
            slot = name
        else:
            plan.append((send, slots[slot]))
    expected = []
    for send, frame_id in frames.items():
        message = db.get_message_by_frame_id(frame_id)
        assert message.dbc is not None
        offset = message.dbc.attributes["GenMsgStartDelayTime"].value
        expected.append((send, (message.cycle_time, offset)))
    assert sorted(plan) == sorted(expected)
