"""CAN-Bestand aus amr_vehicle.dbc, erzeugt mit scripts/can_generate.sh."""

from typing import NamedTuple


class FrameSpec(NamedTuple):
    """Beschreibe Länge, Zyklus, Startversatz und mögliche Sofortmeldung."""

    node: str
    dlc: int
    period_ms: int
    offset_ms: int
    can_trigger: bool


PERIODIC = {
    0x110: FrameSpec("sensor", 4, 100, 15, False),
    0x120: FrameSpec("sensor", 1, 50, 5, True),
    0x130: FrameSpec("sensor", 8, 20, 0, False),
    0x131: FrameSpec("sensor", 4, 20, 10, False),
    0x140: FrameSpec("sensor", 6, 500, 25, False),
    0x141: FrameSpec("sensor", 1, 1000, 45, True),
    0x1F0: FrameSpec("sensor", 8, 1000, 35, False),
    0x200: FrameSpec("drive", 8, 40, 0, False),
    0x201: FrameSpec("drive", 8, 40, 0, False),
    0x210: FrameSpec("drive", 8, 80, 20, False),
    0x220: FrameSpec("drive", 4, 80, 60, False),
    0x2F0: FrameSpec("drive", 2, 1000, 60, False),
}
ACCEL_X_SCALE = 0.001
ACCEL_Y_SCALE = 0.001
ACCEL_Z_SCALE = 0.001
GYRO_Z_SCALE = 0.01
