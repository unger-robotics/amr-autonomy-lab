"""Prüfe IT-10 mit einem kontrollierten Quelltakt und zwei unabhängigen Transporten."""

import json
import math
import subprocess
import sys
from pathlib import Path

import can_shadow_test as shadow
import pytest


def samples(
    signal: str = "range_front", value: object = 0.5, delay_us: int = 20000, count: int = 20
) -> tuple[list[dict], list[dict]]:
    """Erzeuge gleiche Quellzyklen mit um einen Takt versetzter Ankunft."""
    reference: list[dict] = [
        {
            "run_id": "stand",
            "boot_id": "a",
            "source_cycle": index + 1,
            "clock_id": "pi-monotonic",
            "received_at_us": index * 20000,
            "path": "reference",
            "signal": signal,
            "value": value,
        }
        for index in range(count)
    ]
    can = [
        dict(row, path="can", received_at_us=row["received_at_us"] + delay_us) for row in reference
    ]
    return reference, can


def evaluate(reference: list[dict], can: list[dict]) -> dict:
    """Prüfe ein einzelnes vorgegebenes Pflichtsignal."""
    signal = reference[0]["signal"]
    return shadow.analyze(reference, can, [signal])["signals"][signal]


def test_constant_cycle_shift() -> None:
    """Gleiche Werte und Empfangszeiten aus Nachbarzyklen sind keine Paare."""
    reference, can = samples()
    assert reference[1]["received_at_us"] == can[0]["received_at_us"]
    result = evaluate(reference, can)
    assert result["status"] == "PASS"
    assert result["matched"] == 20
    assert result["median_us"] == result["p95_us"] == 20000


def test_nonuniform_rates_and_duplicate() -> None:
    """Zähle 25 und 20 Hz selbst bei veränderlichen Werten ohne Wiederverwendung."""
    reference, can = samples("odom_x", count=100)
    for row in reference + can:
        row["value"] = row["source_cycle"] / 2
        row["received_at_us"] = row["source_cycle"] * 10000
    reference = reference[::5]
    can = can[::4]
    can.append(can[0])
    result = evaluate(reference, list(reversed(can)))
    assert result["matched"] == 4 and result["duplicates_can"] == 1
    assert result["missing_can"] == 15 and result["missing_reference"] == 20
    # Zwei CAN-Zeilen und ihr nicht mehr eindeutig zuordenbares Gegenstück.
    assert result["discarded"] == 3 and result["status"] == "INCOMPLETE"


@pytest.mark.parametrize(
    ("signal", "value", "received", "expected"),
    [
        ("range_front", 0.5, 0.50000001, "FAIL"),
        ("cliff_detected", False, False, "PASS"),
        ("cliff_detected", True, False, "FAIL"),
        ("battery_shutdown", 0, 1, "FAIL"),
        ("battery_voltage", 12.5, 12.501, "PASS"),
        ("accel_x", -1, -1, "PASS"),
        ("accel_x", -1, -0.999, "PASS"),
        ("accel_x", -1, -1.002, "FAIL"),
        ("gyro_z", 0, 0.02, "FAIL"),
    ],
)
def test_encoding(signal: str, value: float, received: float, expected: str) -> None:
    """Vergleiche die Stufengrenze exakt, auch bei negativem Vorzeichen."""
    reference, can = samples(signal, value)
    can[0]["value"] = received
    assert evaluate(reference, can)["status"] == expected


@pytest.mark.parametrize(("delay_us", "expected"), [(25000, "PASS"), (25001, "FAIL")])
def test_median_boundary(delay_us: int, expected: str) -> None:
    """Prüfe beide Seiten der Medianschwelle."""
    assert evaluate(*samples(delay_us=delay_us))["timing"] == expected


@pytest.mark.parametrize(("delay_us", "expected"), [(60000, "PASS"), (60001, "FAIL")])
def test_p95_boundary(delay_us: int, expected: str) -> None:
    """Zähle verspätete Paare für die Zeit und schließe sie beim Encoding aus."""
    reference, can = samples(count=40)
    for row in can[-3:]:
        row["received_at_us"] += delay_us - 20000
    result = evaluate(reference, can)
    assert result["p95_us"] == delay_us and result["timing"] == expected
    assert result["excluded_late"] == (3 if delay_us > 60000 else 0)


def test_quaternion_branch_cut_and_missing_angle() -> None:
    """Unterscheide den rekonstruierten Winkel vom direkt kopierten Quellwert."""
    reference, can = samples("odom_theta", math.pi)
    for row in reference:
        row["value"] = {"quaternion_xyzw": [0, 0, -1, 0], "source_rad": math.pi}
    assert evaluate(reference, can)["status"] == "PASS"
    del reference[0]["value"]["source_rad"]
    assert evaluate(reference, can)["status"] == "INCOMPLETE"
    reference[0]["value"] = {"quaternion_xyzw": [0, 0, 0, 1], "source_rad": math.pi}
    assert evaluate(reference, can)["status"] == "FAIL"


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("source_cycle", None),
        ("source_cycle", True),
        ("boot_id", "b"),
        ("clock_id", "other"),
        ("run_id", "x"),
        ("path", "reference"),
        ("value", float("nan")),
        ("received_at_us", -1),
    ],
)
def test_invalid_provenance(key: str, value: object) -> None:
    """Lasse unzuordenbare Pflichtwerte ausdrücklich offen."""
    reference, can = samples(count=25)
    can[0][key] = value
    assert evaluate(reference, can)["status"] == "INCOMPLETE"


def test_absent_reference_and_short_run() -> None:
    """Eine fehlende Leistung hat keinen Nullfehler, 19 Paare sind zu wenig."""
    reference, can = samples(count=19)
    report = shadow.analyze(reference, can, ["range_front", "battery_power"])
    assert report["status"] == "INCOMPLETE"
    assert report["signals"]["battery_power"]["max_error"] is None
    assert report["signals"]["range_front"]["status"] == "INCOMPLETE"


def test_cli_separate_traces(tmp_path: Path) -> None:
    """Führe die vollständige JSONL-Schnittstelle mit getrennten Aufzeichnungen aus."""
    script = Path(shadow.__file__)
    paths = [tmp_path / "reference.jsonl", tmp_path / "can.jsonl"]
    for path, rows in zip(paths, samples(), strict=True):
        path.write_text("".join(json.dumps(row) + "\n" for row in rows))
    command = [sys.executable, str(script), *map(str, paths), "--signals", "range_front"]
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    assert result.returncode == 0 and json.loads(result.stdout)["status"] == "PASS"
    paths[1].write_text("ungültig\n")
    assert subprocess.run(command, capture_output=True, check=False).returncode == 2


def test_slow_battery_and_shutdown_event() -> None:
    """Prüfe 2 Hz und 1 Hz unabhängig und bewahre die zusätzliche Zustandsänderung."""
    voltage, voltage_can = samples("battery_voltage", 12.25, count=40)
    shutdown, shutdown_can = samples("battery_shutdown", 0)
    for interval_us, left, right in (
        (500000, voltage, voltage_can),
        (1000000, shutdown, shutdown_can),
    ):
        for index, (first, second) in enumerate(zip(left, right, strict=True)):
            first["received_at_us"] = index * interval_us
            second["received_at_us"] = first["received_at_us"] + 25000
    shutdown.append(dict(shutdown[-1], source_cycle=21, received_at_us=19300000, value=1))
    shutdown_can.append(dict(shutdown_can[-1], source_cycle=21, received_at_us=19320000, value=1))
    results = shadow.analyze(
        voltage + shutdown, voltage_can + shutdown_can, ["battery_voltage", "battery_shutdown"]
    )
    assert results["status"] == "PASS"
    assert results["signals"]["battery_shutdown"]["matched"] == 21
    assert results["signals"]["battery_voltage"]["matched"] == 40
    assert results["signals"]["battery_shutdown"]["p95_us"] == 25000


def test_late_pair_is_not_silently_removed() -> None:
    """Ein zu später Wert bleibt in der Zeitstatistik und erhöht den eigenen Zähler."""
    reference, can = samples(count=21)
    can[-1]["received_at_us"] += 50000
    can[-1]["value"] = 2
    result = evaluate(reference, can)
    assert result["matched"] == 21 and result["compared"] == 20
    assert result["max_error"] == 0 and result["excluded_late"] == 1
    assert result["status"] == "PASS"
