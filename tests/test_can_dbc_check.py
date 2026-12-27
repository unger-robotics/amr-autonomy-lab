"""T-09 can_dbc_check: Pruefung der CAN-Signaldatenbank.

Testtyp R1 (Pruefstandtest ohne Hardware). Pruefe die generierten Anteile
von SA-10. Die Laufzeitpfade nutzen weiterhin auch eigene Definitionen.

Testplan: docs/plan/arbeitsplan-k0-k2-s-a.md, Abschnitt 3.6 (Schritte 1 bis 10).
Ausbaupaket K2, Phasenplan v2.1.

Aufruf: .venv/bin/python -m pytest tests/ -v
"""

from __future__ import annotations

import os
import random
import struct
import subprocess
from pathlib import Path

import can_e2e
import can_model
import pytest

REPO_ROOT = can_model.REPO_ROOT

#: Erwarteter Sendertakt je Steuergeraet (Schritt 9).
TICK_MS = can_model.TICK_MS

#: Zuordnung Signalbedarf (docs/architecture/signalbedarf.md) zu Nachricht und
#: Signal (Schritt 10). Jede Zeile des Signalbedarfs muss abgedeckt sein.
SIGNAL_REQUIREMENTS = {
    "P-01": (0x400, "target_velocity"),
    "P-02": (0x400, "target_yaw_rate"),
    "P-03": (0x400, "operating_mode"),
    "P-04": (0x400, "motor_limit_percent"),
    "P-05": (0x160, "estop_request"),
    "P-06": (0x170, "vcu_hb_counter"),
    "P-07": (0x410, "servo_pan"),
    "P-07-legacy": (0x150, "servo_pan_legacy"),
    "D-01": (0x200, "odom_x"),
    "D-02": (0x201, "odom_theta"),
    "D-03": (0x210, "wheel_speed_left"),
    "D-04": (0x220, "motor_pwm_left"),
    "D-05": (0x230, "path_active_source"),
    "D-06": (0x2F0, "drive_failsafe_active"),
    "S-01": (0x120, "cliff_detected"),
    "S-02": (0x141, "battery_shutdown"),
    "S-03": (0x110, "range_front"),
    "S-04": (0x130, "accel_x"),
    "S-05": (0x131, "heading"),
    "S-06": (0x140, "battery_power"),
    "S-07": (0x1F0, "sensor_imu_ok"),
}

#: Bekannte Pruefsummenvektoren (Schritt 7). Der erste Wert ist der
#: Pruefwert des Verfahrens CRC-8/SAE-J1850 aus dem CRC-Katalog und dient als
#: unabhaengiger Anker; die beiden anderen sind Rahmen dieser Datenbank.
CRC8_VECTORS = (
    (b"123456789", 0x4B),
    (bytes([0x00] * 7) + bytes([can_e2e.DATA_ID[0x400]]), 0xE9),
    (bytes([0x01, 0x2A, 0x07]) + bytes([can_e2e.DATA_ID[0x160]]), 0x96),
)


def _float32(value):
    """Rundet einen Wert auf die Genauigkeit von IEEE-754 mit einfacher Breite."""
    return struct.unpack("<f", struct.pack("<f", value))[0]


def _sample(message, mode, rng):
    """Erzeugt einen Signalsatz an der Unter-, Obergrenze oder zufaellig."""
    values = {}
    for signal in message.signals:
        low = signal.minimum
        high = signal.maximum
        if signal.is_float:
            if mode == "min":
                value = low
            elif mode == "max":
                value = high
            else:
                value = rng.uniform(low, high)
        else:
            raw_low = round((low - signal.offset) / signal.scale)
            raw_high = round((high - signal.offset) / signal.scale)
            if mode == "min":
                raw = raw_low
            elif mode == "max":
                raw = raw_high
            else:
                raw = rng.randint(raw_low, raw_high)
            value = raw * signal.scale + signal.offset
        values[signal.name] = value
    return values


# --- Schritt 1: Laden ------------------------------------------------------


def test_strict_database(dbc_path) -> None:
    """Prüfe die vier Teilnehmer beim strikten Laden."""
    database = can_model.load_database(dbc_path)
    assert database.messages, "Signaldatenbank enthaelt keine Nachrichten"
    assert [node.name for node in database.nodes] == [
        "PI_VCU",
        "DRIVE_ECU",
        "SENSOR_ECU",
        "RADAR_ECU",
    ]


# --- Schritt 2: Kennungen --------------------------------------------------


def test_complete_identifiers(db) -> None:
    """Vergleiche den vollständigen Kennungsraum einschließlich der Reserven."""
    actual_ids = tuple(sorted(message.frame_id for message in db.messages))
    assert actual_ids == can_model.EXPECTED_FRAME_IDS
    assert len(actual_ids) == 28, "13 Bestand, 5 neu, 10 Radar-Platzhalter"


def test_legacy_payload_lengths(db) -> None:
    """Nutzdatenlaengen des Ist-Zustands nach Arbeitsplan Anhang A.3."""
    expected_lengths = {
        0x110: 4,
        0x120: 1,
        0x130: 8,
        0x131: 4,
        0x140: 6,
        0x141: 1,
        0x150: 4,
        0x1F0: 8,
        0x200: 8,
        0x201: 8,
        0x210: 8,
        0x220: 4,
        0x2F0: 2,
    }
    for frame_id, dlc in expected_lengths.items():
        assert db.get_message_by_frame_id(frame_id).length == dlc, hex(frame_id)


# --- Schritt 3: Roundtrip --------------------------------------------------


@pytest.mark.parametrize("frame_id", can_model.EXPECTED_FRAME_IDS)
def test_signal_roundtrip(db, frame_id) -> None:
    """Vergleiche Grenzwerte und reproduzierbare Stichproben nach dem Dekodieren."""
    message = db.get_message_by_frame_id(frame_id)
    rng = random.Random(frame_id)
    for mode in ("min", "max", "random"):
        values = _sample(message, mode, rng)
        data = message.encode(values, strict=True)
        assert len(data) == message.length
        decoded = message.decode(data, decode_choices=False)
        for signal in message.signals:
            expected = values[signal.name]
            observed = decoded[signal.name]
            if signal.is_float:
                assert observed == _float32(expected), f"{message.name}.{signal.name}"
            else:
                deviation = abs(observed - expected)
                assert deviation <= abs(signal.scale) + 1e-9, f"{message.name}.{signal.name}"


# --- Schritt 4: Attribute --------------------------------------------------


def test_schedule_attributes(db) -> None:
    """Verlange für jede zyklische Nachricht eine positive Periode und Startphase."""
    for message in db.messages:
        attributes = {name: value.value for name, value in message.dbc.attributes.items()}
        assert "GenMsgSendType" in attributes, message.name
        assert "GenMsgStartDelayTime" in attributes, message.name
        assert "GenMsgCycleTime" in attributes, message.name
        if message.send_type in ("cyclic", "cyclicAndEvent"):
            assert message.cycle_time and message.cycle_time > 0, message.name


def test_transmission_modes(db) -> None:
    """Unterscheide periodische, gemischte und reine Ereignisnachrichten."""
    assert db.get_message_by_frame_id(0x120).send_type == "cyclicAndEvent"
    assert db.get_message_by_frame_id(0x150).send_type == "event"
    assert db.get_message_by_frame_id(0x141).send_type == "cyclicAndEvent"
    assert db.get_message_by_frame_id(0x141).cycle_time == 1000
    unexpected = [
        m.name
        for m in db.messages
        if m.frame_id not in (0x150,) and m.send_type not in ("cyclic", "cyclicAndEvent")
    ]
    assert unexpected == [], f"unerwartet nicht zyklische Nachrichten: {unexpected}"


# --- Schritt 5: Codegenerierung -------------------------------------------


def test_generated_files() -> None:
    """Vergleiche alle Generierungsprodukte mit der DBC."""
    script = os.path.join(REPO_ROOT, "scripts", "can_generate.sh")
    result = subprocess.run(
        [script, "--check"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr


# --- Schritt 6: Buslast ----------------------------------------------------


def test_bus_load(db) -> None:
    """Prüfe das rechnerische Budget bei der projektierten Bitrate."""
    load_percent = can_model.bus_load_percent(db)
    print(f"\nRechnerische Buslast: {load_percent:.2f} Prozent bei {can_model.BITRATE_BIT_S} bit/s")
    assert load_percent < 30.0, "NFA-13: Buslast hoechstens 30 Prozent"


# --- Schritt 7: Pruefsumme -------------------------------------------------


def test_crc8_vectors() -> None:
    """Prüfe CRC-8 anhand unabhängiger Prüfwerte."""
    for payload, expected in CRC8_VECTORS:
        assert can_e2e.crc8(payload) == expected, payload.hex()


def test_frame_crc8(db) -> None:
    """Verwerfe eine Nachricht nach einer einzelnen Bitänderung."""
    message = db.get_message_by_frame_id(0x400)
    payload = message.encode(
        {
            "target_velocity": 0.15,
            "target_yaw_rate": -1.0,
            "drive_cmd_enable": 1,
            "operating_mode": 2,
            "motor_limit_percent": 100,
            "drive_cmd_alive_counter": 7,
            "drive_cmd_crc8": 0,
        },
        strict=True,
    )
    protected = can_e2e.apply_crc8(0x400, payload)
    assert can_e2e.check_crc8(0x400, protected)
    corrupted = bytearray(protected)
    corrupted[0] ^= 0x01
    assert not can_e2e.check_crc8(0x400, bytes(corrupted))
    decoded = message.decode(protected, decode_choices=False)
    assert abs(decoded["target_velocity"] - 0.15) <= 0.001
    assert decoded["drive_cmd_alive_counter"] == 7


def test_alive_counter() -> None:
    """Prüfe Überlauf und Lückenerkennung des Zählers."""
    assert can_e2e.next_alive_counter(15) == 0
    assert can_e2e.alive_counter_gap(15, 0) == 0
    assert can_e2e.alive_counter_gap(3, 6) == 2


# --- Schritt 8: Kennungsregel ---------------------------------------------


def test_command_identifiers(db) -> None:
    """Prüfe den reservierten Bereich vor den Pi-Kommandos."""
    for message in db.messages:
        if can_model.sender_of(message) == "PI_VCU":
            assert message.frame_id > 0x141, message.name


def test_safety_priority(db) -> None:
    """signalbedarf.md 7.4: Sicherheitssignale gewinnen gegen Diagnosesignale."""
    emergency_stop_id = db.get_message_by_frame_id(0x160).frame_id
    heartbeat_id = db.get_message_by_frame_id(0x170).frame_id
    assert db.get_message_by_frame_id(0x120).frame_id < emergency_stop_id
    assert db.get_message_by_frame_id(0x141).frame_id < emergency_stop_id
    assert emergency_stop_id < heartbeat_id
    for diagnostic_id in (0x1F0, 0x200, 0x210, 0x220, 0x230, 0x2F0):
        assert heartbeat_id < diagnostic_id, hex(diagnostic_id)


# --- Schritt 9: Tick-Regel -------------------------------------------------


def test_sender_ticks(db) -> None:
    """Prüfe die ganzzahlige Teilbarkeit der Perioden durch den Sendertakt."""
    for message in db.messages:
        sender = can_model.sender_of(message)
        tick_ms = TICK_MS.get(sender)
        if tick_ms is None or not message.cycle_time:
            continue
        assert message.cycle_time % tick_ms == 0, (
            f"{message.name}: {message.cycle_time} ms ist kein Vielfaches von {tick_ms} ms"
        )


def test_odometry_period(db) -> None:
    """Prüfe beide Odometrieframes auf 40 ms."""
    assert db.get_message_by_frame_id(0x200).cycle_time == 40
    assert db.get_message_by_frame_id(0x201).cycle_time == 40


# --- Schritt 10: Abdeckung des Signalbedarfs ------------------------------


@pytest.mark.parametrize("requirement", sorted(SIGNAL_REQUIREMENTS))
def test_signal_requirements(db, requirement) -> None:
    """Prüfe jeden Eintrag aus dem Signalbedarf."""
    frame_id, signal_name = SIGNAL_REQUIREMENTS[requirement]
    message = db.get_message_by_frame_id(frame_id)
    assert signal_name in [signal.name for signal in message.signals], requirement


def test_message_coverage(db) -> None:
    """Ordne jede Nachricht außerhalb der Radarreserve einem Bedarf zu."""
    assigned = {frame_id for frame_id, _ in SIGNAL_REQUIREMENTS.values()}
    missing = [
        hex(message.frame_id)
        for message in db.messages
        if message.frame_id not in assigned and message.frame_id not in can_model.RADAR_FRAME_IDS
    ]
    assert missing == [], f"Nachrichten ohne Zeile im Signalbedarf: {missing}"


def test_radar_reservations(db) -> None:
    """Prüfe Bereich und Sender der reservierten Kennungen."""
    for frame_id in can_model.RADAR_FRAME_IDS:
        message = db.get_message_by_frame_id(frame_id)
        assert can_model.sender_of(message) == "RADAR_ECU", hex(frame_id)
        assert 0x300 <= frame_id <= 0x3F0


def test_signal_audit(db) -> None:
    """Prüfe für jedes Signal die C-Deklaration, Definition und dokumentierte Verwendung."""
    root = Path(REPO_ROOT)
    generator_path = root / "amr/mcu_firmware/common/can"
    header = (generator_path / "amr_vehicle.h").read_text(encoding="utf-8")
    source = (generator_path / "amr_vehicle.c").read_text(encoding="utf-8")
    audit = (root / "docs/plan/can-signale-ap06.md").read_text(encoding="utf-8")
    rows = [line.strip("|").split("|") for line in audit.splitlines() if line.startswith("| 0x")]
    assert len(rows) == 118
    documented = set()
    for row in rows:
        assert len(row) == 6 and all(item.strip() for item in row)
        documented.add((int(row[0].strip(), 16), row[1].strip(" `"), row[2].strip(" `")))
    expected = set()
    for message in db.messages:
        for signal in message.signals:
            symbol = f"amr_vehicle_{message.name.lower()}_{signal.name}_decode"
            assert symbol + "(" in header and symbol + "(" in source
            expected.add((message.frame_id, signal.name, symbol))
    assert len(expected) == 118 and expected == documented


def test_reset_codes_and_motor_limit(db) -> None:
    """Sichere die neuen Bits und das bereits definierte Motorlimit getrennt ab."""
    for frame_id, node in ((0x1F0, "sensor"), (0x2F0, "drive")):
        message = db.get_message_by_frame_id(frame_id)
        cause = message.get_signal_by_name(f"{node}_reset_cause")
        assert (cause.start, cause.length) == (6, 2)
        assert [str(cause.choices[value]) for value in range(4)] == [
            "NORMAL",
            "PANIC",
            "WATCHDOG",
            "BROWNOUT",
        ]
    limit = db.get_message_by_frame_id(0x400).get_signal_by_name("motor_limit_percent")
    assert (limit.start, limit.length, limit.minimum, limit.maximum) == (37, 7, 0, 100)
