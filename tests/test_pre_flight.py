"""Prüfe die Sicherungsabfrage und ihr Ergebnis ohne Gerätezugriff."""

import re
from pathlib import Path

import pre_flight_check as flight
import pytest


def test_main_fuse_rating():
    """Vergleiche den Nennstrom mit SIA-10 und dem Firmwarewert."""
    root = Path(__file__).resolve().parents[1]
    header = root / "amr/mcu_firmware/sensor_node/include/config_sensors.h"
    value = re.search(r"fuse_rating_a\s*=\s*([0-9.]+)f", header.read_text(encoding="utf-8"))
    assert value and float(value[1]) == 10.0
    assert flight.MAIN_FUSE == "Hauptsicherung 10 A"


@pytest.mark.parametrize(
    ("answer", "expected", "code"),
    [
        ("j", "PASS", 0),
        ("n", "FAIL", 1),
        ("s", "INCOMPLETE", 2),
        ("abort", "INCOMPLETE", 2),
        ("abort_after", "INCOMPLETE", 2),
    ],
)
def test_main_fuse_outcome(monkeypatch, capsys, answer, expected, code):
    """Prüfe Frage, Anzeige, Markdown-Protokoll und Rückgabecode."""
    reports: list[str] = []

    def respond(prompt):
        if "Hauptsicherung" in prompt:
            assert "10 A" in prompt
            if answer == "abort":
                raise KeyboardInterrupt
            return "j" if answer == "abort_after" else answer
        if answer == "abort_after" and "GND" in prompt:
            raise KeyboardInterrupt
        return "j"

    for step in ("usb_enumeration", "pin_belegung", "firmware", "micro_ros", "sensoren"):
        monkeypatch.setattr(flight, f"check_{step}", lambda result: None)
    monkeypatch.setattr(flight, "ask_value", lambda *args: "")
    monkeypatch.setattr("builtins.input", respond)
    monkeypatch.setattr(flight, "save_protocol", reports.append)
    assert flight.main() == code
    output = capsys.readouterr().out
    assert f"ERGEBNIS: {expected}" in output
    assert "Hauptsicherung 10 A" in output
    assert f"| Gesamtergebnis | **{expected}** |" in reports[0]
    assert "15 A" not in output + reports[0]
    if answer.startswith("abort"):
        assert "| Abgebrochen | Ja |" in reports[0]
    if answer != "abort":
        assert "| Hauptsicherung 10 A |" in reports[0]


def test_failure_takes_precedence_over_abort():
    """Ein bereits erkannter Fehler bleibt auch nach einem Abbruch sichtbar."""
    result = flight.CheckResult()
    result.add("Spannung", flight.MAIN_FUSE, False)
    result.aborted = True
    assert result.overall_status() == "FAIL"


def test_firmware_commands(monkeypatch, capsys):
    """Prüfe die Anweisungen gegen beide PlatformIO-Projekte ohne Upload."""
    result = flight.CheckResult()
    monkeypatch.setattr("builtins.input", lambda prompt: "j")
    flight.check_firmware(result)
    output = capsys.readouterr().out
    root = Path(__file__).resolve().parents[1]
    for node in ("drive_node", "sensor_node"):
        config = root / "amr/mcu_firmware" / node / "platformio.ini"
        settings = config.read_text(encoding="utf-8")
        assert f"[env:{node}]" in settings
        assert "monitor_speed = 921600" in settings
        for target in ("upload", "monitor"):
            assert f"(cd amr/mcu_firmware/{node} && pio run -e {node} -t {target})" in output
    assert "921600 Baud" in output
    assert "115200" not in output
