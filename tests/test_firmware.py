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


def test_drive_send_plan_matches_dbc():
    """Jede Nachricht des Fahrkerns liegt auf dem Sendeplatz, den die DBC vorgibt (SA-20)."""
    db = can_model.load_database()
    config = (MCU / "drive_node" / "include" / "config_drive.h").read_text()
    slots = {
        name: (int(cycle), int(offset))
        for name, cycle, offset in re.findall(r"SendSlot (slot_\w+)\{(\d+), (\d+)\}", config)
    }
    source = (MCU / "drive_node" / "src" / "main.cpp").read_text()
    # Nach dem Zerlegen: Text davor, Platz 1, Code dazu, Platz 2, Code dazu, ...
    _, *parts = re.split(r"if \(amr::can::(slot_\w+)\.due\(pid_cycle\)\)", source)
    plan = {
        send: slots[slot]
        for slot, code in zip(parts[::2], parts[1::2], strict=True)
        for send in re.findall(r"\bcan\.(send\w+)\(", code)
    }
    frames = {
        "sendOdomPos": 0x200,
        "sendOdomHeading": 0x201,
        "sendEncoder": 0x210,
        "sendMotorPwm": 0x220,
        "sendHeartbeat": 0x2F0,
    }
    expected = {}
    for send, frame_id in frames.items():
        message = db.get_message_by_frame_id(frame_id)
        assert message.dbc is not None
        offset = message.dbc.attributes["GenMsgStartDelayTime"].value
        expected[send] = (message.cycle_time, offset)
    assert plan == expected
    assert len(re.findall(r"\bcan\.send\w+\(", source)) == len(frames)
