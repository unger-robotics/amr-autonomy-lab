"""Erzeugt den einzelnen Alarmton für audio_feedback_node ohne Samples."""

import math
import struct
import wave
from pathlib import Path


def generate(target: Path) -> None:
    rate = 44100
    count = rate // 2
    data = bytearray()
    for i in range(count):
        fade = min(1.0, i / 220, (count - 1 - i) / 220)
        value = round(16000 * fade * math.sin(2 * math.pi * 880 * i / rate))
        data.extend(struct.pack("<h", value))
    with wave.open(str(target), "wb") as stream:
        stream.setparams((1, 2, rate, count, "NONE", "not compressed"))
        stream.writeframes(data)


if __name__ == "__main__":
    generate(Path(__file__).resolve().parents[1] / "pi5/ros2_ws/src/my_bot/sounds/alert.wav")
