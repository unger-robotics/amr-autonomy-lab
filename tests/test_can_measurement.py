"""Prüfe IT-08 und T-10 ohne Bus, Fahrzeug oder Systemzeit."""

import json
import struct
from pathlib import Path

import can_telemetry as telemetry
import can_validation_test as validation
import pytest


def sample_input() -> tuple[dict[int, list[float]], dict[int, bytes]]:
    """Erzeuge die Sollzahlen aus einem unabhängigen Beispiel für 600 s."""
    counts = {
        0x110: 6000,
        0x120: 12000,
        0x130: 30000,
        0x131: 30000,
        0x140: 1200,
        0x141: 600,
        0x1F0: 600,
        0x200: 15000,
        0x201: 15000,
        0x210: 7500,
        0x220: 7500,
        0x2F0: 600,
    }
    frames = {key: [0.0] * count for key, count in counts.items()}
    payloads = {key: bytes(spec["dlc"]) for key, spec in validation.EXPECTED.items()}
    return frames, payloads


@pytest.mark.parametrize(
    ("received", "shutdown", "status"),
    [
        (15000, 600, "PASS"),
        (13680, 600, "WARN"),
        (15000, 0, "FAIL"),
        (13680, 0, "FAIL"),
    ],
)
def test_function_check_detects_known_regressions(
    received: int, shutdown: int, status: str
) -> None:
    """Prüfe die früheren Fehlurteile samt gleichzeitiger Störung."""
    frames, payloads = sample_input()
    frames[0x200] = frames[0x200][:received]
    frames[0x141] = frames[0x141][:shutdown]
    result = validation.analyze(frames, payloads, 600)
    assert result["overall_status"] == status
    assert result["frame_rates"]["0x141"]["expected_hz"] == 1
    assert result["missing_ids"] == ([] if shutdown else ["0x141"])
    assert result["scope"] == "IT-08"
    assert result["frame_rates"]["0x200"]["status"] == ("WARN" if received < 15000 else "PASS")


@pytest.mark.parametrize("raw", [-32768, -1000, 0, 1000, 32767])
def test_imu_signed_units(raw: int) -> None:
    """Vergleiche die vorzeichenbehafteten Rohwerte mit den SI-Werten aus 0x130."""
    decoded = validation.EXPECTED[0x130]["decode"](struct.pack("<4h", raw, raw, raw, raw))
    for axis in "xyz":
        assert decoded[f"acceleration_{axis}_raw"] == raw
        assert decoded[f"acceleration_{axis}_mps2"] == pytest.approx(raw / 1000)
    assert decoded["yaw_rate_raw"] == raw
    assert decoded["yaw_rate_radps"] == pytest.approx(raw / 100)
    assert not any(key.endswith("_mg") for key in decoded)


@pytest.mark.parametrize(
    "filename", ["baseline_k0_can_validation.json", "messprotokoll_can_validation.json"]
)
def test_historical_samples(filename: str) -> None:
    """Lies alte Berichte unverändert und interpretiere die früheren mg-Felder als Rohschritte."""
    path = Path(__file__).resolve().parents[1] / "planung" / filename
    previous = json.loads(path.read_text(encoding="utf-8"))["sample_values"]["0x130"]
    frames, payloads = sample_input()
    payloads[0x130] = struct.pack(
        "<4h", *(previous[key] for key in ("ax_mg", "ay_mg", "az_mg", "gz_001rads"))
    )
    report = validation.analyze(frames, payloads, 600)
    assert report["schema_version"] == 2
    current = report["sample_values"]["0x130"]
    for axis in "xyz":
        assert current[f"acceleration_{axis}_mps2"] == pytest.approx(previous[f"a{axis}_mg"] / 1000)
    assert current["yaw_rate_radps"] == pytest.approx(previous["gz_001rads"] / 100)


def test_periods_by_firmware() -> None:
    """Trenne historische Ereignisse und Fahrertakte vom neuen Sollprofil."""
    legacy = telemetry.frame_specs(telemetry.LEGACY)
    before = telemetry.frame_specs(telemetry.FW42)
    assert len(legacy) == 11 and 0x141 not in legacy
    assert not legacy[0x120].can_trigger
    assert before[0x120].can_trigger and before[0x141].can_trigger
    for specs in (legacy, before):
        assert [specs[key].period_ms for key in (0x200, 0x201, 0x210, 0x220)] == [50, 50, 100, 100]
    for profile in (telemetry.DRIVE_ONLY, telemetry.K2B, telemetry.CURRENT):
        specs = telemetry.frame_specs(profile)
        assert len(specs) == 12 and 0x150 not in specs
        assert [specs[key].period_ms for key in (0x200, 0x201, 0x210, 0x220)] == [40, 40, 80, 80]
    with pytest.raises(ValueError):
        telemetry.frame_specs("unbekannt")


@pytest.mark.parametrize("reason", range(4))
def test_heartbeat_bit_fields(reason: int) -> None:
    """Trenne Resetgrund, Statusbits und die drei Sensorzähler."""
    frame = struct.pack("<BBHHH", (reason << 6) | 0x25, 255, 513, 27, 65535)
    sensor = validation.decode_sensor_heartbeat(frame)
    drive = validation.decode_drive_heartbeat(frame[:2])
    assert sensor["reset_cause_raw"] == drive["reset_cause_raw"] == reason
    assert sensor["imu_ok"] and sensor["pca9685_ok"] and not sensor["ina260_ok"]
    assert drive["encoder_ok"] and drive["pid_active"] and drive["failsafe"]
    assert not drive["motor_ok"] and not drive["bat_shutdown"]
    assert [sensor[key] for key in ("i2c_errors", "servo_errors", "servo_writes")] == [
        513,
        27,
        65535,
    ]


@pytest.mark.parametrize("payload", [bytes(7), bytes(9), struct.pack("<ff", float("nan"), 1.0)])
def test_bad_payload(payload: bytes) -> None:
    """Verwerfe falsche Längen und nicht endliche Werte trotz korrekter Rate."""
    frames, payloads = sample_input()
    payloads[0x200] = payload
    result = validation.analyze(frames, payloads, 600)
    assert result["overall_status"] == result["frame_rates"]["0x200"]["status"] == "FAIL"
    assert "error" in result["sample_values"]["0x200"]


def test_report_matches_dbc(db) -> None:
    """Prüfe alle IT-08-Felder aus der Signaltabelle mit der DBC als Gegenstelle."""
    audit = Path(__file__).resolve().parents[1] / "docs/plan/can-signale-ap06.md"
    fields: dict[int, dict[str, str]] = {}
    for row in audit.read_text(encoding="utf-8").splitlines():
        if row.startswith("| 0x"):
            identifier, name, _, _, _, keys = (
                value.strip(" `") for value in row.strip("|").split("|")
            )
            if keys != "–":
                fields.setdefault(int(identifier, 16), {})[name] = keys.split(", ")[-1]
    assert set(fields) == set(validation.EXPECTED)
    for frame_id, names in fields.items():
        message = db.get_message_by_frame_id(frame_id)
        assert set(names) == {signal.name for signal in message.signals}
        # Ein Signal einzeln auslenken, damit auch vertauschte Kanäle auffallen.
        for target in message.signals:
            values = dict.fromkeys(names, 0)
            values[target.name] = target.minimum if target.minimum < 0 else target.maximum
            payload = message.encode(values)
            decoded = validation.EXPECTED[frame_id]["decode"](payload)
            for name, value in message.decode(payload, decode_choices=False).items():
                actual = decoded[names[name]]
                if frame_id == 0x140:
                    actual /= 1000
                assert actual == pytest.approx(value, abs=0.0005), name
