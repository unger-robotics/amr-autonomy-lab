"""Erzeuge ausschließlich virtuelle P-CAN3-Beobachtungen ohne ROS- oder CAN-Zugriff."""

import can_e2e
from ap08_checks import Row
from ap09_shadow import FRAME_ID, MESSAGE, TIMEOUT_PHASES

IDENTITY = {"run_id": "demo", "boot_id": "model", "clock_id": "virtual"}
PERIOD_US = 20_000
STREAM_CYCLES = 300


def frame(counter: int, velocity_mmps: int, yaw_rate_mradps: int) -> str:
    """Kodiere einen synthetischen DBC-Testvektor im Modus CAN_SHADOW als Hextext.

    Args:
        counter: Fortlaufende Testnummer vor der Begrenzung auf vier Bit.
        velocity_mmps: Vorzeichenbehaftete Geschwindigkeit in mm/s.
        yaw_rate_mradps: Gierrate in mrad/s.

    Returns:
        Acht Nutzdatenbytes als Text einschließlich der Referenzprüfsumme aus K2.
    """
    raw = MESSAGE.encode(
        {
            "target_velocity": velocity_mmps,
            "target_yaw_rate": yaw_rate_mradps,
            "drive_cmd_enable": 1,
            "operating_mode": 1,
            "motor_limit_percent": 100,
            "drive_cmd_alive_counter": counter % 16,
            "drive_cmd_crc8": 0,
        },
        scaling=False,
        strict=True,
    )
    return can_e2e.apply_crc8(FRAME_ID, raw).hex()


def _serial(speed_mps: float, yaw_rate_radps: float) -> Row:
    """Bilde eine unveränderte serielle Sollwertauswahl nach."""
    return {
        "selected_source": "serial",
        "velocity_x_mps": speed_mps,
        "yaw_rate_radps": yaw_rate_radps,
        "selected_velocity_x_mps": speed_mps,
        "selected_yaw_rate_radps": yaw_rate_radps,
    }


def _gateway_target(sample_us: int) -> tuple[int, int]:
    """Lege die Sollwerte in mm/s und mrad/s für die vorgegebenen Zeitabschnitte fest."""
    if 100_000 <= sample_us < 174_000:
        return 100, 0
    if 174_000 <= sample_us < 240_000:
        return 120, 500
    if 240_000 <= sample_us < 540_000:
        return -150, 0
    if 5_600_000 <= sample_us < 5_800_000:
        return 100, -500
    if sample_us >= 5_800_000:
        return 120, 0
    return 0, 0


def comparison(count: int = 1000, *, gateway: bool = False) -> Row:
    """Erzeuge die beiden Empfangspfade einer virtuellen Vergleichsreihe.

    Args:
        count: Anzahl der gemeinsamen Quellzyklen.
        gateway: Nutze die Sollspur der Blockade statt der separaten IT-10-Stufenfolge.

    Returns:
        Referenz und CAN-Empfänge mit gleicher Zeitbasis und Zykluskennung.
    """

    reference = []
    frames = []
    for cycle in range(count):
        issued_us = cycle * PERIOD_US
        key = {**IDENTITY, "issued_us": issued_us, "source_cycle": cycle}
        sign = 1 if cycle % 10 < 5 else -1
        velocity_mmps, yaw_rate_mradps = (
            _gateway_target(issued_us) if gateway else (sign * 150, sign * -1000)
        )

        reference.append(
            {
                **key,
                **_serial(velocity_mmps / 1000, yaw_rate_mradps / 1000),
                "enable": 1,
                "limit_percent": 100,
                "received_us": issued_us + 1000,
            }
        )
        frames.append(
            {
                **key,
                "payload": frame(cycle, velocity_mmps, yaw_rate_mradps),
                "received_us": issued_us + 6000,
                "calculated_us": issued_us + 12000,
                "endpoint": "shadow_calculated",
            }
        )
    return {
        **IDENTITY,
        "start_us": 0,
        "duration_us": count * PERIOD_US,
        "expected": count,
        "reference": reference,
        "frames": frames,
    }


def stream() -> Row:
    """Modelliere eine Eingangspause mit fünf Sekunden blockierter Bedienung."""
    requests = [
        (100_000, 100, 0),
        (174_000, 120, 500),
        (240_000, -150, 0),
        (5_600_000, 100, -500),
        (5_800_000, 120, 0),
    ]
    inputs = [
        {
            "issued_us": t - 2000,
            "received_us": t,
            "valid": True,
            "velocity_x_mps": v / 1000,
            "yaw_rate_radps": w / 1000,
        }
        for t, v, w in requests
    ]
    frames = []
    for index in range(STREAM_CYCLES):
        sample_us = index * PERIOD_US
        values = _gateway_target(sample_us)

        frames.append(
            {
                **IDENTITY,
                "source_cycle": index,
                "issued_us": sample_us,
                "sample_us": sample_us,
                "bus_us": sample_us + 1000,
                "payload": frame(index, *values),
                "producer": "vehicle_can_gateway",
                "watchdog": False,
                "gateway_latched": False,
            }
        )
    return {
        **IDENTITY,
        "start_us": 0,
        "duration_us": STREAM_CYCLES * PERIOD_US,
        "block_start_us": 500_000,
        "block_end_us": 5_500_000,
        "bridge_blocked": True,
        "inputs": inputs,
        "frames": frames,
    }


def faults() -> list[Row]:
    """Erzeuge 34 CRC-Fehler, 33 Zählersprünge und 33 unveränderte Wiederholungen."""
    rows = []
    for i in range(100):
        previous = frame(i, 120, 0)
        control = frame(i + 1, 125, -50)
        fault = ("crc", "jump", "repeat")[i % 3]
        if fault == "crc":
            broken = bytearray.fromhex(control)
            broken[-1] ^= 1
            injected = broken.hex()
        elif fault == "jump":
            injected = frame(i + 2, 125, -50)
        else:
            injected = previous
        rows.append(
            {
                "trial": i + 1,
                "previous": previous,
                "control": control,
                "injected": injected,
                "control_detected": False,
                "control_accepted": True,
                "fault": fault,
                "detected": True,
                "accepted": False,
                "failsafe": False,
                **_serial(-0.1, 0),
            }
        )
    return rows


def timeouts() -> list[Row]:
    """Bilde zwei unabhängige Ausfälle, Wiederkehr und bestätigte Entriegelung nach."""
    rows = []
    for phase, (now_us, can_us, serial_us, missing, locked, unlock) in zip(
        TIMEOUT_PHASES,
        [
            (0, 0, 0, False, False, False),
            (299999, 0, 280000, False, False, False),
            (300000, 0, 300000, True, False, False),
            (320000, 320000, 320000, False, False, False),
            (819999, 800000, 320000, False, False, False),
            (820000, 820000, 320000, False, True, False),
            (840000, 840000, 320000, False, True, True),
            (860000, 860000, 860000, False, True, False),
            (880000, 880000, 880000, False, False, True),
        ],
        strict=True,
    ):
        rows.append(
            {
                "phase": phase,
                "observed_us": now_us,
                "last_can_us": can_us,
                "last_serial_us": serial_us,
                "can_missing": missing,
                "failsafe": locked,
                "confirmed_unlock": unlock,
                "selected_source": "blocked" if locked else "serial",
            }
        )
    return rows
