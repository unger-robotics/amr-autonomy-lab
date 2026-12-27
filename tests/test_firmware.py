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


DRIVE_FRAMES = {
    "sendOdomPos": 0x200,
    "sendOdomHeading": 0x201,
    "sendEncoder": 0x210,
    "sendMotorPwm": 0x220,
    "sendHeartbeat": 0x2F0,
}
SENSOR_FRAMES = {
    "sendRange": 0x110,
    "sendCliff": 0x120,
    "sendImuAccel": 0x130,
    "sendImuHeading": 0x131,
    "sendBattery": 0x140,
    "sendBatteryShutdown": 0x141,
    "sendHeartbeat": 0x1F0,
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
