"""Prüfe AP09 mit künstlichen Zeitmarken und der realen DBC ohne Fahrzeugzugriff."""

import json
import sys
from pathlib import Path

import ap09
import ap09_demo as demo
import ap09_shadow as shadow
import can_e2e
import pytest


@pytest.mark.parametrize(
    ("missing", "expected", "status"), [(0, 1000, "PASS"), (1, 1000, "FAIL"), (1, 1001, "PASS")]
)
def test_strict_loss(missing: int, expected: int, status: str) -> None:
    """IT-10 unterscheidet die strikte Verlustgrenze von der inklusiven Gleichheit."""
    assert shadow.loss_status(missing, expected) == status


@pytest.mark.parametrize(
    ("errors", "status"), [([1], "PASS"), ([-1], "PASS"), ([2], "FAIL"), ([1, -1], "FAIL")]
)
def test_joint_tick(errors: list[int], status: str) -> None:
    """Zähle einen Takt nur bei Gleichheit beider Komponenten als exakt."""
    data = demo.comparison()
    for i, delta in enumerate(errors):
        row = data["frames"][i]
        row["payload"] = demo.frame(i, 150, -1000 + delta)
    assert shadow.compare(data).status == status


def test_source_pairs_and_counter_wrap() -> None:
    """Ordne nach Schlüssel zu und trenne Umbruch, echten Verlust und Duplikat."""
    data = demo.comparison()
    data["frames"].reverse()
    assert shadow.compare(data).status == "PASS"
    data["frames"].pop()
    assert shadow.compare(data).status == "FAIL"
    data["frames"].append(data["frames"][0])
    with pytest.raises(ValueError):
        shadow.compare(data)


@pytest.mark.parametrize(("skew_us", "status"), [(24999, "PASS"), (25000, "PASS"), (25001, "FAIL")])
def test_median(skew_us: int, status: str) -> None:
    """IT-10 wertet beide Vorzeichen der Ankunftsdifferenz als Betrag aus."""
    data = demo.comparison()
    for row in data["frames"]:
        row["received_us"] = row["issued_us"] + 1000 + skew_us
        row["calculated_us"] = row["received_us"] + 1000
    assert shadow.compare(data).status == status


@pytest.mark.parametrize(
    ("latency_us", "status"), [(39999, "PASS"), (40000, "PASS"), (40001, "FAIL")]
)
def test_calculated_latency(latency_us: int, status: str) -> None:
    """T-11 verwendet als Endpunkt ausschließlich die berechnete Stellgröße."""
    data = demo.comparison()
    for row in data["frames"]:
        row["calculated_us"] = row["issued_us"] + latency_us
    assert shadow.latency(data).status == status


def test_only_serial_can_act() -> None:
    """SIA-19 verbietet auch bei übereinstimmenden Werten eine CAN-Auswahl."""
    data = demo.comparison()
    data["reference"][22]["selected_source"] = "can"
    assert shadow.compare(data).status == "FAIL"


@pytest.mark.parametrize("kind", ["crc", "jump", "repeat"])
def test_fault_response(kind: str) -> None:
    """T-14 muss alle drei Fehlerarten erkennen und gültige Gegenproben zulassen."""
    rows = demo.faults()
    assert shadow.faults(rows).status == "PASS"
    row = next(row for row in rows if row["fault"] == kind)
    row["detected"] = False
    assert shadow.faults(rows).status == "FAIL"
    row.update(detected=True, control_accepted=False)
    assert shadow.faults(rows).status == "FAIL"


def test_bridge_block() -> None:
    """SIA-20 fordert eine lückenlose Gateway-Folge bei blockierter Bridge."""
    data = demo.stream()
    assert shadow.bridge(data).status == "PASS"
    data["frames"][50]["producer"] = "dashboard_bridge"
    assert shadow.bridge(data).status == "FAIL"


def test_cyclic_commands() -> None:
    """SA-11 erkennt einen fehlenden Takt auch bei guter mittlerer Frequenz."""
    data = demo.stream()
    assert shadow.cadence(data).status == "PASS"
    del data["frames"][11]
    assert shadow.cadence(data).status == "FAIL"


def test_initial_zero_and_renewal() -> None:
    """D-11 verlangt initial null und nach einer Pause wieder eine wirksame Vorgabe."""
    data = demo.stream()
    assert shadow.gateway(data).status == "PASS"
    data["frames"][0]["payload"] = demo.frame(0, 100, 0)
    assert shadow.gateway(data).status == "FAIL"


def test_independent_timeouts() -> None:
    """T-15 trennt die CAN-Diagnose von der verriegelten seriellen Störung."""
    rows = demo.timeouts()
    assert shadow.timeouts(rows).status == "PASS"
    rows[2]["failsafe"] = True
    assert shadow.timeouts(rows).status == "FAIL"
    rows = demo.timeouts()
    rows[-2]["failsafe"] = False
    assert shadow.timeouts(rows).status == "FAIL"


def test_demo_is_never_an_approval(tmp_path: Path) -> None:
    """Trenne synthetischen Test, G2, IT-18 und die Fahrfreigabe."""
    path = tmp_path / "replay.json"
    ap09.create(path)
    with pytest.raises(FileExistsError):
        ap09.create(path)
    result = ap09.evaluate(path)
    assert result["status"] == "PASS" and result["mode"] == "synthetic"
    assert result["g2"] == result["it18"] == result["release"] == "OPEN"
    assert "SYNTHETISCH" in ap09.render(result)
    data = json.loads(path.read_text())
    del data["faults"]
    path.write_text(json.dumps(data))
    assert ap09.evaluate(path)["status"] == "INCOMPLETE"


@pytest.mark.parametrize(
    ("offset_us", "expected"), [(59999, "PASS"), (60000, "PASS"), (60001, "FAIL")]
)
def test_empirical_p95(offset_us: int, expected: str) -> None:
    """Prüfe den aufgerundeten Rang und die separate Behandlung verspäteter Paare."""
    data = demo.comparison(20)
    for row in data["frames"][-2:]:
        row["received_us"] = row["issued_us"] + 1000 + offset_us
        row["calculated_us"] = row["received_us"] + 500
    result = shadow.compare(data)
    assert result.status == expected
    assert f"p95 {offset_us} µs" in result.detail


def test_late_pair_is_no_exact_tick() -> None:
    """Ein später Wert darf die Stufenstatistik nicht verfälschen."""
    data = demo.comparison()
    row = data["frames"][-1]
    row["received_us"] = row["issued_us"] + 61_001
    row["calculated_us"] = row["received_us"] + 1
    row["payload"] = demo.frame(999, 500, 0)
    result = shadow.compare(data)
    assert (
        result.status == "PASS" and "999/1000" in result.detail and "1 verspätet" in result.detail
    )


@pytest.mark.parametrize(
    ("delay_us", "expected"), [(349999, "PASS"), (350000, "PASS"), (350001, "FAIL")]
)
def test_deadline_from_topic(delay_us: int, expected: str) -> None:
    """SIA-21 misst ab dem Versand auf dem Topic einschließlich der ROS-Laufzeit."""
    data = demo.stream()
    data["inputs"][2]["issued_us"] = 541_000 - delay_us
    assert shadow.gateway(data).status == expected


def test_latest_valid_input_and_boundary() -> None:
    """Verlange Halten bis zur Frist und zyklische Null ab einschließlich 300 ms."""
    data = demo.stream()
    row = data["frames"][27]
    row["sample_us"] -= 1
    row["payload"] = demo.frame(27, -150, 0)
    assert shadow.gateway(data).status == "PASS"
    row["sample_us"] += 1
    assert shadow.gateway(data).status == "FAIL"
    data = demo.stream()
    data["frames"][-1]["payload"] = demo.frame(299, 0, 0)
    assert shadow.gateway(data).status == "FAIL"


def test_invalid_input_does_not_extend_hold() -> None:
    """Ein ungültiger Eingang erneuert die ROS-Frist nicht."""
    data = demo.stream()
    data["inputs"].insert(3, {"issued_us": 479000, "received_us": 480000, "valid": False})
    assert shadow.gateway(data).status == "PASS"
    data["inputs"][3].update(valid=True, velocity_x_mps=-0.15, yaw_rate_radps=0)
    assert shadow.gateway(data).status == "FAIL"


def test_controlled_loss_and_missing_marker() -> None:
    """Einzelner Verlust unterhalb der Grenze zählt trotzdem nicht als exakter Takt."""
    data = demo.comparison(1001)
    del data["frames"][200]
    assert shadow.compare(data).status == "PASS"
    data["frames"][2]["boot_id"] = "reset"
    with pytest.raises(ValueError):
        shadow.compare(data)


def test_dbc_and_e2e_errors() -> None:
    """Erkenne falsche Länge, CRC-Fehler, Sprung und fehlerhafte Versuchsanzahl."""
    data = demo.stream()
    data["frames"][30]["payload"] = "00" * 7
    assert shadow.cadence(data).status == "FAIL"
    data = demo.stream()
    data["frames"][30]["payload"] = demo.frame(14 + 1, 0, 0)
    assert shadow.bridge(data).status == "FAIL"
    data["frames"][30]["payload"] = demo.faults()[0]["injected"]
    with pytest.raises(ValueError, match="CRC"):
        shadow.bridge(data)
    with pytest.raises(ValueError):
        shadow.faults(demo.faults()[:-1])


@pytest.mark.parametrize(
    ("period_us", "expected"), [(18181, False), (18182, True), (22222, True), (22223, False)]
)
def test_period_bounds(period_us: int, expected: bool) -> None:
    """Vermeide eine gerundete Entscheidung an 45 und 55 Hz."""
    assert shadow._in_band(period_us) is expected


def test_failsafe_requires_confirmation() -> None:
    """Ein frischer Eingang erlaubt keinen automatischen Neustart aus FAILSAFE."""
    rows = demo.timeouts()
    rows[-1]["confirmed_unlock"] = False
    with pytest.raises(ValueError, match="Entriegelung"):
        shadow.timeouts(rows)


def test_wrong_semantics_and_provenance(tmp_path: Path) -> None:
    """Trenne ACDC-Lenkwinkel, AMR-Gierrate und geänderte Dateien."""
    path = tmp_path / "replay.json"
    ap09.create(path)
    original = ap09.evaluate(path)
    data = json.loads(path.read_text())
    data["units"]["target_yaw_rate"] = "rad"
    path.write_text(json.dumps(data))
    assert ap09.evaluate(path)["status"] == "INCOMPLETE"
    with pytest.raises(ValueError, match="Prüfsumme"):
        ap09.evaluate(path, original["sha256"])
    data["units"]["target_yaw_rate"] = "rad/s"
    data["hardware"]["controller"] = "MCP2518FD"
    path.write_text(json.dumps(data))
    assert ap09.evaluate(path)["status"] == "INCOMPLETE"
    path.write_text('{"mode":"recording","mode":"synthetic"}')
    with pytest.raises(ValueError, match="Doppelter"):
        ap09.evaluate(path)


def test_truncation_towards_zero() -> None:
    """L1 § 12.2 verlangt Abschneiden, auch bei negativen Werten."""
    assert shadow._steps(-0.1009) == -100 and shadow._steps(0.1009) == 100
    for value in (True, float("nan"), 32.768, -32.769):
        with pytest.raises(ValueError):
            shadow._steps(value)


def test_recording_form_without_evidence(tmp_path: Path) -> None:
    """Ein leeres Messformular weist keinen der Fahrzeugversuche nach."""
    path = tmp_path / "empty.json"
    ap09.create(path, synthetic=False)
    assert ap09.evaluate(path)["status"] == "INCOMPLETE"


@pytest.mark.parametrize("kind", ["crc", "jump", "repeat"])
def test_isolated_fault(kind: str) -> None:
    """Ein zusätzlicher Nutzdatenfehler macht die Einzelinjektion mehrdeutig."""
    rows = demo.faults()
    row = next(item for item in rows if item["fault"] == kind)
    if kind == "crc":
        row["injected"] = "ff" + row["injected"][2:]
    else:
        row["injected"] = demo.frame(3 if kind == "jump" else 2, 200, -50)
    with pytest.raises(ValueError, match="isoliert"):
        shadow.faults(rows)


def test_inert_reference_cannot_prove_encoding() -> None:
    """Eine reine Nullspur kann einen vertauschten oder feststehenden Kanal verdecken."""
    data = demo.comparison(20)
    for row in data["reference"]:
        row.update(
            velocity_x_mps=0, yaw_rate_radps=0, selected_velocity_x_mps=0, selected_yaw_rate_radps=0
        )
    for row in data["frames"]:
        row["payload"] = demo.frame(row["source_cycle"], 0, 0)
    with pytest.raises(ValueError, match="Vorzeichen"):
        shadow.compare(data)


def test_overdue_input_must_have_a_bus_sample() -> None:
    """Auch eine zweite nachweisbar lange Pause braucht eine eigene Ersatznull."""
    data = demo.stream()
    data["inputs"].append(
        {
            "issued_us": 6_500_000,
            "received_us": 6_502_000,
            "valid": True,
            "velocity_x_mps": 0.1,
            "yaw_rate_radps": 0,
        }
    )
    data["duration_us"] = 6_510_000
    with pytest.raises(ValueError, match="Pause"):
        shadow.gateway(data)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("mode", "recording"),
        ("frame_id", 0x410),
        ("operating_mode", "SERVICE"),
        ("dbc_sha256", "0" * 64),
        ("clock_id", "unrelated"),
    ],
)
def test_untrusted_export(tmp_path: Path, field: str, value: str | int) -> None:
    """Ein geänderter Kopf darf korrekte Demowerte nicht zum Fahrzeugbeleg machen."""
    path = tmp_path / "demo.json"
    ap09.create(path)
    data = json.loads(path.read_text())
    data[field] = value
    path.write_text(json.dumps(data))
    result = ap09.evaluate(path)
    assert result["checks"]["Aufbau"]["status"] == result["status"] == "INCOMPLETE"
    assert result["g2"] == result["release"] == "OPEN"


def test_shadow_mode_in_payload() -> None:
    """Ein serieller Modus im Nutzdatenfeld ist auch mit gültiger CRC kein Schattenbetrieb."""
    data = demo.comparison(20)
    row = data["frames"][0]
    payload = bytearray.fromhex(row["payload"])
    payload[4] &= 0xE1  # Bits 33 bis 36 laut DBC auf SERIAL_REFERENCE setzen.
    row["payload"] = can_e2e.apply_crc8(shadow.FRAME_ID, bytes(payload)).hex()
    with pytest.raises(ValueError, match="CAN_SHADOW"):
        shadow.compare(data)


def test_missing_can_is_diagnostic_only() -> None:
    """Prüfe den Diagnosewechsel auf der Mikrosekundengrenze unabhängig von der Sperre."""
    rows = demo.timeouts()
    for index in (1, 2, 3):
        rows[index]["can_missing"] = not rows[index]["can_missing"]
        assert shadow.timeouts(rows).status == "FAIL"
        rows[index]["can_missing"] = not rows[index]["can_missing"]


def test_no_pwm_endpoint_substitution() -> None:
    """T-11 braucht den Berechnungsmarker am Fahrkern für jede beobachtete Nachricht."""
    data = demo.comparison(20)
    data["frames"][0]["endpoint"] = "pwm"
    with pytest.raises(ValueError, match="Berechnungsmarker"):
        shadow.latency(data)


def test_too_few_received_frames() -> None:
    """Ein verlorener Takt bei 20 erwarteten Takten verletzt bereits die Verlustgrenze."""
    data = demo.comparison(20)
    data["frames"].pop()
    result = shadow.compare(data)
    assert result.status == "FAIL" and "19/20" in result.detail


@pytest.mark.parametrize("change", [{"selected_velocity_x_mps": 0.125}, {"failsafe": True}])
def test_injection_must_not_affect_drive(change: dict[str, object]) -> None:
    """Auch erkannte Fehler dürfen die serielle Vorgabe weder verändern noch sperren."""
    rows = demo.faults()
    rows[0].update(change)
    assert shadow.faults(rows).status == "FAIL"


def test_command_line_reports(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Prüfe Rückgabewerte, Bericht und Wiederholbarkeit der Dateiauswertung."""
    path = tmp_path / "demo.json"
    monkeypatch.setattr(sys, "argv", ["ap09.py", "demo", str(path), "--json"])
    assert ap09.main() == 0
    result = json.loads(capsys.readouterr().out)
    assert result["mode"] == "synthetic" and result["release"] == "OPEN"
    assert ap09.main() == 2
    assert "INCOMPLETE" in capsys.readouterr().err
    monkeypatch.setattr(sys, "argv", ["ap09.py", "check", str(path), "--sha256", result["sha256"]])
    assert ap09.main() == 0
    assert capsys.readouterr().out.strip() == ap09.render(result)
    monkeypatch.setattr(sys, "argv", ["ap09.py", "init", str(tmp_path / "empty.json")])
    assert ap09.main() == 0
    assert "Leervorlage" in capsys.readouterr().out
    monkeypatch.setattr(sys, "argv", [*sys.argv, "--sha256", result["sha256"]])
    with pytest.raises(SystemExit) as error:
        ap09.main()
    assert error.value.code == 2


def test_separate_series_cannot_prove_joint_latency(tmp_path: Path) -> None:
    """Trenne die schnelle Busspur von einer auf 10 Hz gestreckten Vergleichsreihe."""
    path = tmp_path / "separate.json"
    ap09.create(path)
    data = json.loads(path.read_text())
    for key in ("reference", "frames"):
        for row in data["comparison"][key]:
            offset_us = 4 * row["issued_us"]
            for field in ("issued_us", "received_us", "calculated_us"):
                if field in row:
                    row[field] += offset_us
    path.write_text(json.dumps(data))
    result = ap09.evaluate(path)
    checks = result["checks"]
    assert checks["T-11 Takt"]["status"] == checks["IT-10"]["status"] == "PASS"
    assert checks["T-11 Latenz"]["status"] == result["status"] == "INCOMPLETE"
    assert "12000 µs" in checks["Berechnung separat"]["detail"]
    assert result["g2"] == "OPEN"


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("run_id", "other"),
        ("boot_id", "restart"),
        ("clock_id", "local"),
        ("start_us", 1),
        ("duration_us", 6_000_001),
    ],
)
def test_independent_windows(tmp_path: Path, key: str, value: str | int) -> None:
    """Getrennte Messreihen behalten ihre Einzelbefunde ohne gemeinsame Aussage."""
    path = tmp_path / "windows.json"
    ap09.create(path)
    data = json.loads(path.read_text())
    stream = data["stream"]
    stream[key] = value
    if key.endswith("_id"):
        for row in stream["frames"]:
            row[key] = value
    path.write_text(json.dumps(data))
    result = ap09.evaluate(path)
    assert result["status"] == "INCOMPLETE"
    assert result["checks"]["T-11 Latenz"]["status"] == "INCOMPLETE"
    assert all(
        result["checks"][name]["status"] == "PASS"
        for name in ("IT-10", "T-11 Takt", "Berechnung separat")
    )


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("run_id", "other"),
        ("boot_id", "restart"),
        ("clock_id", "local"),
        ("source_cycle", 0),  # Gleicher 4-Bit-Zähler wie bei Zyklus 16.
        ("issued_us", 320_001),
        ("payload", demo.frame(16, 0, 0)),
    ],
)
def test_foreign_cycle(key: str, value: str | int) -> None:
    """Ein einziger fremder Rahmen hebt die gemeinsame Zuordnung auf."""
    stream = demo.stream()
    stream["frames"][16][key] = value
    assert shadow.cadence(stream).status == "PASS"
    with pytest.raises(ValueError, match="Zyklus 16"):
        shadow.joint_latency(demo.comparison(demo.STREAM_CYCLES, gateway=True), stream)


def test_latency_uses_each_issued_cycle() -> None:
    """Der Takt eines einzelnen Ausgabeintervalls zählt trotz korrekter Fensterlänge."""
    comparison = demo.comparison(demo.STREAM_CYCLES, gateway=True)
    stream = demo.stream()
    comparison["frames"].reverse()
    result = shadow.joint_latency(comparison, stream)
    assert result.status == "PASS" and "12000 µs" in result.detail
    for row in (comparison["reference"][8], comparison["frames"][-9], stream["frames"][8]):
        row["issued_us"] -= 3000
    with pytest.raises(ValueError, match="Ausgabetakt"):
        shadow.joint_latency(comparison, stream)


def test_missing_calculation_cycle() -> None:
    """Auch wenn die übrigen Berechnungen schnell sind, fehlt ein Zyklus."""
    comparison = demo.comparison(demo.STREAM_CYCLES, gateway=True)
    del comparison["frames"][7]
    assert shadow.latency(comparison).status == "PASS"
    with pytest.raises(ValueError, match="Zyklusabdeckung"):
        shadow.joint_latency(comparison, demo.stream())
