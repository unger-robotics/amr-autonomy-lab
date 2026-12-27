"""Teile DBC-Sendeplan und IMU-Dekodierung zwischen Pi und lokalen Prüfwerkzeugen."""

import struct
from typing import TYPE_CHECKING

if TYPE_CHECKING or not __package__:
    import can_layout as layout
else:
    from . import can_layout as layout


# Getrennte Versionspaare verhindern, dass ein altes Messprotokoll neue Takte erbt.
LEGACY = "4.0.0/3.0.0"
FW42 = "4.2.0/3.2.0"
DRIVE_ONLY = "4.3.0/3.2.0"
K2B = "4.3.0/3.3.0"
CURRENT = "4.3.0/3.4.1"
PROFILES = (LEGACY, FW42, DRIVE_ONLY, K2B, CURRENT)


def frame_specs(profile: str) -> dict[int, layout.FrameSpec]:
    """Lies die periodischen Bestands-IDs für ein explizites Firmwarepaar.

    Args:
        profile: Versionen von Fahrkern und Sensorbasis aus dem Messprotokoll.

    Returns:
        Eigene Kopie der DBC-Daten mit den belegten historischen Abweichungen.

    Raises:
        ValueError: Wenn die Kombination keinem dokumentierten Stand entspricht.
    """
    if profile not in PROFILES:
        raise ValueError(f"Unbekannter Firmwarestand {profile}")
    specs = layout.PERIODIC.copy()
    if profile in (LEGACY, FW42):
        for frame_id, period_ms in {0x200: 50, 0x201: 50, 0x210: 100, 0x220: 100}.items():
            specs[frame_id] = specs[frame_id]._replace(period_ms=period_ms)
    if profile == LEGACY:
        # Sensor 3.0.0 sendete 0x141 nur beim Wechsel der Batteriesperre.
        del specs[0x141]
        specs[0x120] = specs[0x120]._replace(can_trigger=False)
    return specs


def decode_imu(data: bytes) -> dict[str, int | float]:
    """Dekodiere 0x130 als vier vorzeichenbehaftete Little-Endian-Werte.

    Args:
        data: Acht Bytes mit drei Beschleunigungen und einer Gierrate.

    Returns:
        Rohschritte von −32768 bis 32767 sowie m/s² und rad/s gemäß DBC.

    Raises:
        struct.error: Bei einer Nutzdatenlänge ungleich acht Bytes.
    """
    acceleration_x_raw, acceleration_y_raw, acceleration_z_raw, yaw_rate_raw = struct.unpack(
        "<hhhh", data
    )
    return {
        "acceleration_x_raw": acceleration_x_raw,
        "acceleration_y_raw": acceleration_y_raw,
        "acceleration_z_raw": acceleration_z_raw,
        "yaw_rate_raw": yaw_rate_raw,
        "acceleration_x_mps2": acceleration_x_raw * layout.ACCEL_X_SCALE,
        "acceleration_y_mps2": acceleration_y_raw * layout.ACCEL_Y_SCALE,
        "acceleration_z_mps2": acceleration_z_raw * layout.ACCEL_Z_SCALE,
        "yaw_rate_radps": yaw_rate_raw * layout.GYRO_Z_SCALE,
    }
