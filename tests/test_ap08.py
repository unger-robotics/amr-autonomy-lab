"""Prüfe AP08 lokal mit nachweislich künstlichen Grenzfällen ohne Fahrzeug."""

import json
import shutil
from collections.abc import Callable
from io import StringIO
from pathlib import Path

import ap08
import ap08_checks as checks
import ap08_demo as demo
import ap08_record
import pytest


@pytest.mark.parametrize(
    ("duration_us", "uncertainty_us", "expected"),
    [
        (19_998, 1, "PASS"),
        (19_999, 1, "INCOMPLETE"),
        (20_000, 1, "INCOMPLETE"),
        (20_001, 1, "FAIL"),
        (20_000, 0, "FAIL"),
    ],
)
def test_direct_interval(duration_us: int, uncertainty_us: int, expected: str) -> None:
    """Prüfe das Unsicherheitsband am strikten 20-ms-Endpunkt."""
    assert checks.interval_status(duration_us, uncertainty_us, 20_000) == expected


def test_wrong_endpoint_cannot_pass() -> None:
    """Akzeptiere weder 0x220 noch ein 80-ms-Raster als Sperrentscheidung."""
    row = demo.direct()
    assert checks.direct_stop([row]).status == "PASS"
    for change in ({"endpoint": "0x220"}, {"resolution_us": 80_000}, {"ros_active": True}):
        with pytest.raises(ValueError):
            checks.direct_stop([row | change])


@pytest.mark.parametrize(
    ("delay_us", "expected"), [(49_999, "PASS"), (50_000, "FAIL"), (50_001, "FAIL")]
)
def test_first_zero(delay_us: int, expected: str) -> None:
    """Berücksichtige den ersten vollständigen Nullbefehl nach der Kante."""
    assert checks.cliff_stop(demo.edge(delay_us)).status == expected


def test_constant_zero_is_no_stop() -> None:
    """Verlange einen wirksamen Befehl und die Zustandsänderung vor dem Stopp."""
    rows = demo.edge()
    for row in rows:
        if row["kind"] == "cmd":
            row["velocity_x_mps"] = 0
    with pytest.raises(ValueError):
        checks.cliff_stop(rows)


def test_ina260_modes(tmp_path: Path) -> None:
    """Erhalte Stromvorzeichen und trenne Bordmessung, Netzteil und Akkuschätzung."""
    trace = [
        {"kind": "start", "condition": "battery", "clock": "monotonic", "t_us": 0},
        {"kind": "battery", "voltage_v": 11.9, "current_a": -1.25, "t_us": 50},
        {"kind": "end", "complete": True, "t_us": 100},
    ]
    demo.write_rows(tmp_path / "battery.jsonl", trace)
    assert "-1.250" in ap08._monitor(tmp_path)
    assert "geschätzt" in ap08._power(tmp_path, {"power_source": "battery"})
    assert "abgeklemmt" in ap08._power(
        tmp_path, {"power_source": "bench_supply", "battery_disconnected": True}
    )
    assert "unbestätigt" in ap08._power(tmp_path, {"power_source": "bench_supply"})
    with pytest.raises(ValueError):
        checks.battery_summary([trace[0], trace[-1]])


def test_supply_drop_is_paired() -> None:
    """Vermeide eine fiktive Differenz aus zeitlich getrennten Extrema."""
    rows = [
        {"t_us": 0, "supply_voltage_v": 12.0, "vehicle_voltage_v": 11.9, "supply_current_a": 0.2},
        {"t_us": 100, "supply_voltage_v": 11.9, "vehicle_voltage_v": 11.6, "supply_current_a": 1.1},
    ]
    text = checks.power_summary(rows)
    assert "0.300 V" in text and "11.600 V" in text and "1.100 A" in text
    with pytest.raises(ValueError):
        checks.power_summary(rows[::-1])


def test_cliff_only_cannot_prove_standstill() -> None:
    """Reproduziere Gegenprobe 1 mit 12 000 freien Meldungen ohne Bewegungsmessung."""
    rows = [row for row in demo.ground() if row["kind"] in {"start", "cliff", "end"}]
    result = checks.ground(rows)
    assert result.status == "INCOMPLETE"
    assert "0 Fehlalarme" in result.detail


def test_manual_output_before_navigation_is_insufficient() -> None:
    """Reproduziere Gegenprobe 2 ohne Spur der Reaktion nach dem Nav2-Eingang."""
    rows = []
    for row in demo.priority():
        offset_us = row["t_us"] % 1_000_000
        if offset_us == 25_000:
            continue
        if offset_us == 20_000:
            row["t_us"] += 20_000
        row.pop("publication_seq", None)
        row.pop("publisher_gid", None)
        rows.append(row)
    result = checks.priority(sorted(rows, key=lambda row: row["t_us"]))
    assert result.status == "INCOMPLETE"
    assert "100 unbelegt" in result.detail


@pytest.mark.parametrize("speed_mps", [0.0, -0.1])
def test_commands_are_not_measurements(speed_mps: float) -> None:
    """Trenne bei T-05 eine empfangene Nullvorgabe von einer echten Messung."""
    rows = [row for row in demo.ground() if row["kind"] != "odom"]
    rows.insert(2, {"kind": "cmd", "t_us": 1, "velocity_x_mps": speed_mps, "yaw_rate_radps": 0})
    result = checks.ground(rows)
    assert result.status == ("INCOMPLETE" if speed_mps == 0 else "FAIL")
    assert "Befehle 1" in result.detail


@pytest.mark.parametrize(
    ("field", "value", "expected"),
    [
        ("velocity_x_mps", -0.001, "FAIL"),
        ("yaw_rate_radps", 0.001, "FAIL"),
        ("velocity_x_mps", float("nan"), "INCOMPLETE"),
        ("yaw_rate_radps", float("inf"), "INCOMPLETE"),
        ("velocity_x_mps", False, "INCOMPLETE"),
        ("stamp_ns", 0, "INCOMPLETE"),
        ("stamp_ns", 1_000_000_000, "INCOMPLETE"),
    ],
)
def test_ground_motion_and_stale_samples(field: str, value: float, expected: str) -> None:
    """Erkenne auch reine Drehung und wiederholt zugestellte Nullmessungen."""
    rows = demo.ground()
    odometry = [row for row in rows if row["kind"] == "odom"]
    odometry[1][field] = value
    assert checks.ground(rows).status == expected


@pytest.mark.parametrize("kind", ["cliff", "odom"])
@pytest.mark.parametrize("start_us", [0, 5_000_000, 599_900_000])
def test_ground_gaps_include_window_edges(kind: str, start_us: int) -> None:
    """Teste die inklusive Grenze von 100 ms am Anfang, in der Mitte und am Ende."""
    rows = demo.ground()
    # Beide Ränder zählen mit. Am Beginn fehlen zwei Werte bis zur Grenzlücke.
    stop_us = start_us + (100_000 if start_us == 0 else 50_000)
    rows = [r for r in rows if r["kind"] != kind or not start_us <= r["t_us"] < stop_us]
    assert checks.ground(rows).status == "PASS"
    rows = [r for r in rows if r["kind"] != kind or r["t_us"] != stop_us]
    assert checks.ground(rows).status == "INCOMPLETE"


def test_ground_requires_confirmation_without_masking_failures(tmp_path: Path) -> None:
    """Verlange den Aufbau zusätzlich und bewahre Fehlalarme bei fehlender Odometrie."""
    rows = demo.ground()
    demo.write_rows(tmp_path / "ground.jsonl", rows)
    run = {"ground_surface": "Laborboden", "stationary": False}
    assert ap08._ground(tmp_path, run).status == "INCOMPLETE"
    run["stationary"] = True
    assert ap08._ground(tmp_path, run).status == "PASS"
    rows = [r for r in rows if r["kind"] != "odom"]
    rows[1]["active"] = True
    assert checks.ground(rows).status == "FAIL"


@pytest.mark.parametrize(
    "change",
    [
        {"publication_seq": 99},
        {"publication_seq": None},
        {"publication_seq": True},
        {"publisher_gid": "02" * 16},
        {"publisher_gid": ""},
        {"t_us": 1_050_000},
    ],
)
def test_one_missing_suppression_proof_blocks_series(change: checks.Row) -> None:
    """Erkenne einen einzelnen unbelegten Konflikt trotz 99 vollständiger Fälle."""
    rows = demo.priority()
    stop = next(row for row in rows if row["t_us"] == 1_051_000)
    stop.update(change)
    result = checks.priority(rows)
    assert result.status == "INCOMPLETE"
    assert "99/100" in result.detail


def test_late_manual_reply_can_confirm_priority() -> None:
    """Prüfe eine erst nach beiden Eingängen empfangene Antwort ohne Sendezähler."""
    rows = demo.priority()
    manual = next(row for row in rows if row["t_us"] == 1_035_000)
    manual.pop("publication_seq")
    manual["t_us"] = 1_045_000
    rows.sort(key=lambda row: row["t_us"])
    assert checks.priority(rows).status == "PASS"
    manual["t_us"] = 1_040_000
    assert checks.priority(rows).status == "INCOMPLETE"


@pytest.mark.parametrize("time_us", [35_000, 1_035_000])
def test_wrong_source_outweighs_missing_evidence(time_us: int) -> None:
    """Lasse einen falschen Befehl auch neben einer anderen Lücke durchfallen."""
    rows = demo.priority()
    next(r for r in rows if r["t_us"] == time_us)["velocity_x_mps"] = 0.1
    assert checks.priority(rows).status == "FAIL"
    next(r for r in rows if r["t_us"] == 3_051_000).pop("publisher_gid")
    result = checks.priority(rows)
    assert result.status == "FAIL"
    assert "1 fehlerhaft, 1 unbelegt" in result.detail


def test_publisher_changes_and_ambiguous_time() -> None:
    """Verlange eindeutige Zeitfolge und Publisher auch zwischen Graphabfragen."""
    rows = demo.priority()
    rows[0]["uncertainty_us"] = 1_000
    assert checks.priority(rows).status == "INCOMPLETE"
    rows[0]["uncertainty_us"] = 999
    assert checks.priority(rows).status == "PASS"
    next(r for r in rows if r["kind"] == "cmd")["publisher_names"] = ["foreign"]
    assert checks.priority(rows).status == "FAIL"


def test_ground_alarm_and_truncation() -> None:
    """Vermeide ein positives Urteil bei Alarm oder zu kurzer Beobachtung."""
    rows = demo.ground()
    assert checks.ground(rows).status == "PASS"
    with pytest.raises(ValueError):
        checks.ground(rows[:-10])
    next(row for row in rows if row["kind"] == "cliff")["active"] = True
    assert checks.ground(rows).status == "FAIL"


def test_priority_and_competing_publishers() -> None:
    """Prüfe 100 eigenständige Fälle mit positivem Vorlauf und genau einer Quelle."""
    rows = demo.priority()
    assert checks.priority(rows).status == "PASS"
    with pytest.raises(ValueError):
        checks.priority(rows[:-1])
    with pytest.raises(ValueError):
        checks.priority([r for r in rows if r["t_us"] >= 1_000_000 or r["kind"] == "start"])
    last_cmd = next(r for r in reversed(rows) if r["kind"] == "cmd")
    last_cmd["velocity_x_mps"] = 0.1
    assert checks.priority(rows).status == "FAIL"
    rows = demo.priority()
    rows[1]["names"].append("other")
    assert checks.priority(rows).status == "FAIL"


@pytest.mark.parametrize(("gap_us", "expected"), [(500_000, "PASS"), (500_001, "FAIL")])
def test_heartbeat_gap(gap_us: int, expected: str) -> None:
    """Prüfe die inklusive Lückengrenze trotz ausreichender Gesamtrate."""
    rows = demo.controls()
    beats = [row for row in rows if row["kind"] == "heartbeat"]
    beats[1]["t_us"] = gap_us
    beats[2]["t_us"] = gap_us + 1
    assert checks.controls(rows, "driver").status == expected


@pytest.mark.parametrize(("latency_us", "expected"), [(299_999, "PASS"), (300_000, "FAIL")])
def test_command_latency(latency_us: int, expected: str) -> None:
    """Bereits ein zu langsamer eindeutig zugeordneter Befehl verfehlt das Maximum."""
    rows = demo.controls()
    reply = next(row for row in rows if row["kind"] == "cmd_rx")
    reply["t_us"] = latency_us
    assert checks.controls(rows, "driver").status == expected


def test_wrong_session_and_servo_evidence() -> None:
    """Erkenne Fremd-Heartbeats und den Austausch eines ECU-Empfangs durch ein Duplikat."""
    rows = demo.controls()
    assert checks.controls(rows, "driver").status == "PASS"
    for row in rows:
        if row["kind"] == "heartbeat":
            row["session"] = "viewer"
    assert checks.controls(rows, "driver").status != "PASS"
    rows = demo.controls()
    received = [row for row in rows if row["kind"] == "servo_rx"]
    received[-1]["seq"] = received[0]["seq"]
    with pytest.raises(ValueError, match="eindeutige"):
        checks.controls(rows, "driver")


def test_separate_deadman() -> None:
    """Prüfe die strikte Totmannfrist mit und ohne Heartbeat des Zuschauers."""
    rows = demo.deadman()
    rows[0]["zero_us"] = rows[0]["heartbeat_us"] + 499_999
    assert checks.deadman(rows).status == "PASS"
    rows[0]["zero_us"] += 1
    assert checks.deadman(rows).status == "FAIL"


def test_demo_never_closes_gate(tmp_path: Path) -> None:
    """Verlange getrennte Urteile und erkenne geänderte Rohdaten nach dem Versiegeln."""
    path = tmp_path / "demo"
    ap08.prepare(path, synthetic=True)
    result = ap08.evaluate(path)
    assert result["k3"] == result["g1"] == "PASS"
    assert result["release"] == "OPEN" and result["mode"] == "synthetic"
    assert result["checks"]["T-10 A2"]["status"] == "PASS"
    assert ap08.evaluate(path) == result
    (path / "A2" / "controls.jsonl").write_text("")
    with pytest.raises(ValueError, match="Prüfsumme"):
        ap08.evaluate(path)


def test_blank_run_is_incomplete(tmp_path: Path) -> None:
    """Schütze vor Leerfreigabe und vor dem Überschreiben bereits erfasster Daten."""
    path = tmp_path / "run"
    ap08.prepare(path, synthetic=False)
    with pytest.raises(FileExistsError):
        ap08.prepare(path, synthetic=False)
    assert json.loads((path / "run.json").read_text())["mode"] == "vehicle"
    with pytest.raises(ValueError):
        ap08.evaluate(path)


def test_record_clock_and_abort() -> None:
    """Prüfe die passive Messuhr, das offene Intervallende und einen Abbruch."""
    stream = StringIO()
    now_ns = 123_456

    def observe(emit: Callable[[checks.Row], None], finish_ns: int) -> None:
        """Erzeuge einen Messwert vor und einen direkt auf der Endmarke."""
        nonlocal now_ns
        now_ns += 2_000
        emit({"kind": "cliff", "active": False})
        now_ns = finish_ns
        emit({"kind": "cliff", "active": True})

    ap08_record.record(stream, "ground", 100, 1, observe, lambda: now_ns)
    rows = list(ap08_record.read_rows(stream.getvalue().splitlines()))
    assert [row["t_us"] for row in rows] == [0, 2, 100]
    assert rows[-1]["complete"] and rows[0]["start_ns"] == 123_456
    stream = StringIO()
    with pytest.raises(ValueError, match="vorzeitig"):
        ap08_record.record(stream, "edge", 100, 1, lambda _emit, _finish: None, lambda: now_ns)
    assert not json.loads(stream.getvalue().splitlines()[-1])["complete"]


def test_invalid_import() -> None:
    """Melde die Zeilennummer auch bei einem Defekt mitten in der Messung."""
    with pytest.raises(ValueError, match="Zeile 2"):
        list(ap08_record.read_rows(['{"kind":"start"}', "[", "{}"]))


def test_deadman_owner_and_viewer() -> None:
    """Nur die spätere Aktivität des Inhabers darf die Frist erneuern."""
    rows = demo.deadman()
    rows[1].update(command_us=40_000, viewer_us=150_000, zero_us=539_999)
    assert checks.deadman(rows).status == "PASS"
    rows[1]["zero_us"] += 1
    assert checks.deadman(rows).status == "FAIL"
    rows[1]["viewer_us"] = 1
    with pytest.raises(ValueError, match="Fremdsitzung"):
        checks.deadman(rows)


def test_lost_and_recovered() -> None:
    """Prüfe Frist, Wiederkehr und fehlende Empfangsalter der zwölf Kennungen."""
    rows = demo.health()
    ids = set(demo.PERIODIC)
    assert checks.health(rows, ids, 3_000_000).status == "PASS"
    assert checks.health(rows, ids, 2_999_999).status == "FAIL"
    last = rows[-2]["report"]
    last["heartbeat"] = {"drive": "ECU_LOST", "sensor": "OK"}
    assert checks.health(rows, ids, 3_000_000).status == "FAIL"
    last["frame_age_ms"]["0x120"] = None
    with pytest.raises(ValueError):
        checks.health(rows, ids, 3_000_000)


def test_servo_arrivals() -> None:
    """Verwerfe 5 999 Werte, Pi-Ersatz, falsche Winkel und angestaute Empfangsserien."""
    rows = demo.controls()
    with pytest.raises(ValueError):
        checks.controls(rows[:-1], "driver")
    rows[-1]["endpoint"] = "/servo_cmd"
    with pytest.raises(ValueError, match="Sensorsteuergerät"):
        checks.controls(rows, "driver")
    rows[-1].update(endpoint="sensor_ecu", pan_deg=42)
    with pytest.raises(ValueError, match="Sollwert"):
        checks.controls(rows, "driver")
    for row in rows:
        if row["kind"] == "servo_rx":
            row.update(t_us=599_950_000 + row["seq"], pan_deg=90 + row["seq"] % 2)
    assert checks.controls(rows, "driver").status == "INCOMPLETE"


def test_repeated_profiles_and_missing_load(tmp_path: Path) -> None:
    """Erkenne wiederverwendete CAN-Daten und eine Sekunde ohne kombinierte Last."""
    a = tmp_path / "A1"
    a.mkdir()
    demo._capture(a, "A1", 1_700_000_000)
    shutil.copytree(a, tmp_path / "A2")
    with pytest.raises(ValueError, match="identisch"):
        ap08._separate(tmp_path)
    rows = ap08._rows(a / "load.jsonl")
    for row in rows:
        row["detection"] = True
    rows[5]["overlay"] = False
    with pytest.raises(ValueError, match="Sekunde 5"):
        checks.load_profile(rows, "A2")


@pytest.fixture(scope="module")
def demo_path(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Lege eine unveränderte Referenz ausschließlich für isolierte Testkopien an."""
    path = tmp_path_factory.mktemp("ap08") / "original"
    ap08.prepare(path, synthetic=True)
    return path


def test_vehicle_reference(demo_path: Path) -> None:
    """Verhindere Verwechslungen mit K2b, anderem Controller oder einem Realversuch."""
    run = json.loads((demo_path / "run.json").read_text())
    for change in (
        {"controller": "MCP2518FD"},
        {"bit_timing": "bitrate 500000"},
        {"firmware_profile": "4.3.0/3.3.0"},
        {"hardware_verified": False},
        {"mode": "vehicle"},
    ):
        with pytest.raises(ValueError):
            ap08._identity(demo_path, run | change)
    assert "SYNTHETISCH" in ap08.render(ap08.evaluate(demo_path))


@pytest.mark.parametrize(
    ("fault", "k3", "g1"),
    [
        ("cliff", "FAIL", "PASS"),
        ("missing_standstill", "INCOMPLETE", "PASS"),
        ("missing_priority", "INCOMPLETE", "PASS"),
        ("can", "PASS", "FAIL"),
        ("origin", "PASS", "INCOMPLETE"),
        ("command", "FAIL", "PASS"),
        ("power", "INCOMPLETE", "PASS"),
    ],
)
def test_separate_assessment(tmp_path: Path, demo_path: Path, fault: str, k3: str, g1: str) -> None:
    """Halte beide Prüfgruppen bei gezielt eingespeisten Fehlern unabhängig."""
    path = tmp_path / "changed"
    shutil.copytree(demo_path, path, ignore=shutil.ignore_patterns("sha256.json"))
    if fault == "cliff":
        ground = path / "ground.jsonl"
        ground.write_text(ground.read_text().replace('"active": false', '"active": true', 1))
    elif fault == "missing_standstill":
        ground = path / "ground.jsonl"
        samples = [row for row in ap08._rows(ground) if row["kind"] != "odom"]
        ground.write_text("".join(json.dumps(row) + "\n" for row in samples))
    elif fault == "missing_priority":
        priority = path / "priority.jsonl"
        rows = ap08._rows(priority)
        next(row for row in rows if row["t_us"] == 1_051_000).pop("publication_seq")
        priority.write_text("".join(json.dumps(row) + "\n" for row in rows))
    elif fault == "can":
        (path / "A2/stats_after.txt").write_text("rx_over_errors=1\nbus_error=0\n")
    elif fault == "origin":
        trace = path / "A2/controls.jsonl"
        trace.write_text(trace.read_text().replace("1700001000", "1700001001", 1))
    elif fault == "command":
        log = path / "A1/candump.log"
        with log.open("a") as stream:
            print("(1700000599.999990) can0 400#0000000000000000", file=stream)
    else:
        reference = path / "reference.jsonl"
        reference.write_text(
            "".join(
                line
                for line in reference.read_text().splitlines(True)
                if "battery_power" not in line
            )
        )
    ap08.seal(path)
    result = ap08.evaluate(path)
    assert (result["k3"], result["g1"], result["release"]) == (k3, g1, "OPEN")
