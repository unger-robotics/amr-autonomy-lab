"""Prüfe AP10 mit virtuellen Messkanälen ohne ROS, CAN-Gerät oder Antrieb."""

import json
import math
import sys
from pathlib import Path

import ap10
import ap10_demo as demo
import ap10_routes as routes
import ap10_stops as stops
import can_e2e
import pytest


@pytest.mark.parametrize(
    ("delay_us", "status"), [(349999, "PASS"), (350000, "PASS"), (350001, "FAIL")]
)
def test_last_motor_pin(delay_us: int, status: str) -> None:
    """Der langsamere Ausgang entscheidet ab dem letzten gültigen CAN-Frame."""
    row = demo.stop("primary", 0, 1)
    row["right_zero_us"] = row["start_us"] + delay_us
    assert stops.stop_case(row) == status
    row["uncertainty_us"] = 2
    assert stops.stop_case(row) == "INCOMPLETE"


@pytest.mark.parametrize("name", ["reference_ack", "reference_lost", "shadow_ack", "shadow_lost"])
def test_serial_deadline(name: str) -> None:
    """Verlange die Zeitkette ab Versand unabhängig von der Odometriebestätigung."""
    row = demo.stop(name, 0, 1)
    row["start_us"] = row["received_us"] - 150000
    row["left_zero_us"] = row["start_us"] + 700000
    assert stops.stop_case(row) == "PASS"
    row["left_zero_us"] += 1
    assert stops.stop_case(row) == "FAIL"


def test_gateway_expiry_is_independent() -> None:
    """Eine verspätete Ersatznull scheitert auch bei rechtzeitiger Motorabschaltung."""
    row = demo.stop("gateway", 0, 1)
    row["null_frame_us"] = row["start_us"] + 350000
    row["left_zero_us"] = row["right_zero_us"] = row["start_us"] + 400000
    assert stops.stop_case(row) == "PASS"
    row["null_frame_us"] += 1
    assert stops.stop_case(row) == "FAIL"


def test_two_ecus_without_host() -> None:
    """Die langsamere Aktorsperre zählt auch ohne Fahrwirkung am Sensor."""
    row = demo.stop("estop", 0, 1)
    row["sensor_blocked_us"] = row["start_us"] + 50000
    assert stops.stop_case(row) == "PASS"
    row["sensor_blocked_us"] += 1
    assert stops.stop_case(row) == "FAIL"
    row["sensor_blocked_us"] -= 1
    row["agent_running"] = True
    assert stops.stop_case(row) == "FAIL"


def test_phase_coverage_and_provenance() -> None:
    """Eine doppelte Phase gleicht eine fehlende Wiederholung nicht aus."""
    rows = demo.bench()
    assert stops.bench(rows).status == "PASS"
    rows[-1] = rows[0]
    with pytest.raises(ValueError):
        stops.bench(rows)


def test_rest_rotation_is_motion() -> None:
    """NFA-18 verlangt Stillstand in beiden Freiheitsgraden."""
    row = demo.floor("primary")
    row["yaw_rate_radps"] = 0.01
    assert stops.standstill(row) == "FAIL"


def test_mechanical_standstill_and_coasting() -> None:
    """Ein zu langer Auslauf scheitert auch bei eingehaltenem Gesamtbudget."""
    row = demo.floor("primary")
    row["still_us"] = max(row["left_zero_us"], row["right_zero_us"]) + 200001
    assert stops.standstill(row) == "FAIL"


@pytest.mark.parametrize(
    ("angle_deg", "status"), [(0, "FAIL"), (355, "FAIL"), (356, "PASS"), (365, "FAIL")]
)
def test_unwrapped_rotation(angle_deg: int, status: str) -> None:
    """Null und eine volle Umdrehung dürfen nicht über Modulo gleichgesetzt werden."""
    row = demo.rotation()
    row["turned_deg"] = angle_deg
    assert routes.rotation(row).status == status


@pytest.mark.parametrize("field", ["drift_mm", "heading_error_deg"])
def test_straight_strict_bound(field: str) -> None:
    """Beide Vorzeichen der strikten Drift- und Richtungsgrenze prüfen."""
    row = demo.straight()
    for sign in (-1, 1):
        row[field] = sign * (50 if field == "drift_mm" else 5)
        assert routes.straight(row).status == "FAIL"


def test_recompute_waypoint_results() -> None:
    """AP04a wertet vor der Drehung je Ecke und unabhängig vom gespeicherten Urteil aus."""
    row = demo.square()
    point = row["waypoints"][0]
    pose = point["after_drive"]["odom"]
    pose.update(x=0.97, yaw=0.05)
    assert routes.square(row).status == "PASS"
    point["passed"] = True
    pose["x"] = 0.969999
    assert routes.square(row).status == "FAIL"
    row["evaluation_frame"] = "map"
    with pytest.raises(ValueError):
        routes.square(row)


def test_shortest_angle_and_target_integrity() -> None:
    """Winkel auf beiden Seiten von π sind benachbart, frei erfundene Ziele bleiben offen."""
    row = demo.square()
    point = row["waypoints"][2]
    point["after_drive"]["odom"]["yaw"] = -math.pi + 0.01
    assert routes.square(row).status == "PASS"
    point["soll"]["x"] = 0.1
    with pytest.raises(ValueError):
        routes.square(row)


def test_p95_at_the_actuator() -> None:
    """Der 19. von 20 sortierten Werten bestimmt das Quantil am wirksamen Stellpfad."""
    rows = demo.latencies()
    for row in rows[-2:]:
        row["right_effective_us"] = row["issued_us"] + 40000
    assert routes.latency(rows).status == "PASS"
    for row in rows[-2:]:
        row["right_effective_us"] += 1
    assert routes.latency(rows).status == "FAIL"
    rows[0]["endpoint"] = "shadow_calculated"
    with pytest.raises(ValueError):
        routes.latency(rows)


@pytest.mark.parametrize("field", ["gateway_count", "usb_runtime_topics", "flashed"])
def test_no_hidden_runtime_or_flash(field: str) -> None:
    """SV-04 verlangt einen exklusiven Betriebspfad und den expliziten Rückweg."""
    row = demo.system()
    row[field] = {"gateway_count": 2, "usb_runtime_topics": 1, "flashed": True}[field]
    assert routes.system(row).status == "FAIL"


def test_every_approach_is_independent() -> None:
    """Ein einzelner Zusammenstoß verhindert den Nachweis, ein Duplikat macht ihn unvollständig."""
    rows = demo.targets()
    rows[-1]["collision"] = True
    assert routes.targets(rows).status == "FAIL"
    rows[-1] = rows[0]
    with pytest.raises(ValueError):
        routes.targets(rows)


@pytest.mark.parametrize(
    ("delay_us", "status"), [(299999, "PASS"), (300000, "FAIL"), (300001, "FAIL")]
)
def test_servo_first_pulse(delay_us: int, status: str) -> None:
    """Die zweite Achse bekommt ein eigenes Zeitfenster ohne Änderung der ersten Frist."""
    rows = demo.servos()
    rows[0]["pan"]["pulse_us"] = rows[0]["issued_us"] + delay_us
    assert routes.servos(rows).status == status


def test_wrong_servo_payload() -> None:
    """Ein beschädigter Stellbefehl darf keine gültige Latenz ergeben."""
    rows = demo.servos()
    rows[0]["payload"] = rows[0]["payload"][:14] + f"{int(rows[0]['payload'][14:], 16) ^ 1:02x}"
    assert routes.servos(rows).status == "FAIL"


def test_demo_cannot_release_vehicle(tmp_path: Path) -> None:
    """Alle Gates und die Fahrfreigabe bleiben trotz bestandener lokaler Prüfung offen."""
    path = tmp_path / "demo.json"
    ap10.create(path, synthetic=True)
    result = ap10.evaluate(path)
    assert result["status"] == "PASS" and set(result["gates"].values()) == {"OPEN"}
    assert "SYNTHETISCH" in ap10.render(result)
    data = json.loads(path.read_text())
    data["mode"] = "recording"
    path.write_text(json.dumps(data))
    assert ap10.evaluate(path)["status"] == "INCOMPLETE"
    with pytest.raises(FileExistsError):
        ap10.create(path, synthetic=False)


def test_slow_driver_after_early_detection() -> None:
    """Ein zu langsames Abschalten darf sich nicht hinter kurzem Transport verstecken."""
    row = demo.stop("reference_ack", 0, 1)
    row["left_zero_us"] = row["decision_us"] + 50001
    assert stops.stop_case(row) == "FAIL"


def test_missing_cliff_and_reaction_direction() -> None:
    """Auch Rückwärtsfahrt muss bei Kantenverlust nach 200 ms gesperrt werden."""
    row = demo.stop("cliff_reverse", 0, 1)
    row["decision_us"] -= 1
    assert stops.stop_case(row) == "FAIL"
    row["decision_us"] += 1
    row["right_zero_us"] = row["start_us"] + 250000
    assert stops.stop_case(row) == "PASS"
    row["right_zero_us"] += 1
    assert stops.stop_case(row) == "FAIL"
    row = demo.stop("cliff_reverse", 0, 1)
    row["right_pwm"] = 80
    assert stops.stop_case(row) == "FAIL"


@pytest.mark.parametrize("name", ["primary", "reference_ack", "gateway"])
def test_unqualified_evidence(name: str) -> None:
    """Grobe Zeitraster und die abgetastete Stellwertmeldung ersetzen keine Pinmessung."""
    row = demo.stop(name, 2, 1)
    row["resolution_us"] = 80000
    with pytest.raises(ValueError):
        stops.stop_case(row)
    row.update(resolution_us=1, endpoint="0x220")
    with pytest.raises(ValueError):
        stops.stop_case(row)


@pytest.mark.parametrize("field", ["pi_app_running", "agent_running"])
def test_independent_emergency_frame(field: str) -> None:
    """Prüfe beide Hostbedingungen und das Anforderungsbit getrennt von der CRC."""
    row = demo.stop("estop", 4, 2)
    row[field] = True
    assert stops.stop_case(row) == "FAIL"
    row[field] = False
    payload = bytearray.fromhex(row["payload"])
    payload[0] &= 0xFE
    row["payload"] = can_e2e.apply_crc8(0x160, bytes(payload)).hex()
    assert stops.stop_case(row) == "FAIL"


def test_battery_is_separate() -> None:
    """SIA-14 erfordert eine echte Abschaltanforderung im Busprotokoll ohne Agent."""
    row = {"frame_id": 0x141, "payload": "01", "agent_running": False, "endpoint": "bus"}
    assert stops.battery(row).status == "PASS"
    row["payload"] = "00"
    assert stops.battery(row).status == "FAIL"
    row.update(payload="01", agent_running=True)
    assert stops.battery(row).status == "FAIL"


@pytest.mark.parametrize(("name", "limit_us"), [("primary", 550000), ("shadow_lost", 900000)])
def test_floor_boundaries(name: str, limit_us: int) -> None:
    """Prüfe Gesamtdauer, Auslauf und notwendige Kalibrierung."""
    row = demo.floor(name)
    row["start_us"] = row["received_us"] - (150000 if name == "shadow_lost" else 0)
    row["right_zero_us"] = row["decision_us"] + 50000
    row["still_us"] = row["start_us"] + limit_us
    assert stops.standstill(row) == "PASS"
    row["still_us"] += 1
    assert stops.standstill(row) == "FAIL"
    row["calibrated"] = False
    with pytest.raises(ValueError):
        stops.standstill(row)


def test_effective_latency_uncertainty() -> None:
    """NFA-14 berücksichtigt das langsamere Rad und die Unsicherheit vor der Rangwahl."""
    rows = demo.latencies()
    for row in rows[:2]:
        row.update(left_effective_us=row["issued_us"] + 40000, uncertainty_us=1)
    assert routes.latency(rows).status == "INCOMPLETE"
    rows[0]["cycle"] = 1
    with pytest.raises(ValueError):
        routes.latency(rows)


@pytest.mark.parametrize("key", ["safety_active", "transport", "mode", "interrupted"])
def test_per_drive_evidence(key: str) -> None:
    """Eine unvollständige oder über USB gesteuerte Fahrt darf G3 nicht stützen."""
    for factory, check in [
        (demo.rotation, routes.rotation),
        (demo.straight, routes.straight),
        (demo.square, routes.square),
    ]:
        row = factory()
        row[key] = {
            "safety_active": False,
            "transport": "usb",
            "mode": "CAN_SHADOW",
            "interrupted": True,
        }[key]
        assert check(row).status == "FAIL"


@pytest.mark.parametrize(
    "field", ["sensor_link", "drive_link", "return_modes", "return_confirmed", "return_requested"]
)
def test_explicit_rollback(field: str) -> None:
    """Ein direkter oder unbestätigter Rückweg verletzt die Modusfolge."""
    row = demo.system()
    row[field] = (
        "usb"
        if field.endswith("link")
        else ["CAN_PRIMARY", "SERIAL_REFERENCE"]
        if field == "return_modes"
        else [True, False]
    )
    assert routes.system(row).status == "FAIL"


def test_servo_mechanics_and_counter() -> None:
    """Eine gültige DBC-Zahl kann den mechanischen Bereich überschreiten."""
    rows = demo.servos()
    row = rows[0]
    payload = bytearray.fromhex(row["payload"])
    payload[:2] = (1201).to_bytes(2, "little")
    row.update(pan_ddeg=1201, payload=can_e2e.apply_crc8(0x410, bytes(payload)).hex())
    assert routes.servos(rows).status == "FAIL"
    rows = demo.servos()
    payload = bytearray.fromhex(rows[1]["payload"])
    payload[6] ^= 0x10
    rows[1]["payload"] = can_e2e.apply_crc8(0x410, bytes(payload)).hex()
    assert routes.servos(rows).status == "FAIL"
    rows[1]["frame_id"] = 0x150
    with pytest.raises(ValueError):
        routes.servos(rows)


def test_servo_second_axis_and_uncertainty() -> None:
    """Ein gültiger erster Impuls macht den fehlenden zweiten Kanal nicht entbehrlich."""
    rows = demo.servos()
    rows[0]["uncertainty_us"] = 200000
    assert routes.servos(rows).status == "INCOMPLETE"
    rows[-1]["tilt"]["pulse_us"] = rows[-1]["pan"]["pulse_us"]
    with pytest.raises(ValueError):
        routes.servos(rows)


def test_report_preserves_failure(tmp_path: Path) -> None:
    """Bekannte Fehler bleiben neben einer unvollständigen Messreihe sichtbar."""
    path = tmp_path / "fault.json"
    ap10.create(path, synthetic=True)
    data = json.loads(path.read_text())
    data["cases"]["targets"][3]["collision"] = True
    data["cases"]["bench"].pop()
    path.write_text(json.dumps(data))
    result = ap10.evaluate(path)
    assert result["status"] == "FAIL"
    assert result["checks"]["a · IT-11 Prüfstand"]["status"] == "INCOMPLETE"
    assert result["checks"]["c · SV-04 Anfahrten"]["status"] == "FAIL"


def test_file_integrity(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Prüfe Leervorlage, Prüfsummenbindung und die Rückgabewerte der Kommandozeile."""
    path = tmp_path / "input.json"
    monkeypatch.setattr(sys, "argv", ["ap10.py", "init", str(path)])
    assert ap10.main() == 0
    assert "Leervorlage" in capsys.readouterr().out
    monkeypatch.setattr(sys, "argv", ["ap10.py", "check", str(path), "--json"])
    assert ap10.main() == 2
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "INCOMPLETE"
    path.write_text('{"mode":"recording","mode":"synthetic"}')
    with pytest.raises(ValueError, match="Prüfsumme"):
        ap10.evaluate(path, result["sha256"])
    assert ap10.main() == 2
    assert "Doppelter" in capsys.readouterr().err


def test_missing_goal_and_false_rollback() -> None:
    """Unbenannte Ziele und numerische Pseudobestätigungen sind keine Rohbelege."""
    rows = demo.targets()
    rows[-1]["target_id"] = ""
    with pytest.raises(ValueError):
        routes.targets(rows)
    state = demo.system()
    state["return_confirmed"] = [1, 1]
    assert routes.system(state).status == "FAIL"


def test_initial_servo_limits_and_unmoved_axis() -> None:
    """Auch ein unplausibler Startwert oder ein Impuls der ruhenden Achse ist ein Befund."""
    rows = demo.servos()
    rows[0]["initial_pan_ddeg"] = 1300
    with pytest.raises(ValueError):
        routes.servos(rows)
    rows = demo.servos()
    rows[0]["tilt"] = rows[0]["pan"]
    assert routes.servos(rows).status == "FAIL"


def test_gateway_sends_periodic_zero_and_holds_mode() -> None:
    """D-11 verlangt eine zyklische Null ohne Quellenwechsel oder FAILSAFE."""
    rows = demo.bench()
    case = next(row for row in rows if row["case"] == "gateway")
    case["cyclic_zero"] = False
    finding = stops.bench(rows)
    assert finding.status == "FAIL" and "gateway" in finding.detail
    case.update(cyclic_zero=True, failsafe=True)
    assert stops.stop_case(case) == "FAIL"
    case.update(failsafe=False, interrupted=True)
    with pytest.raises(ValueError):
        stops.stop_case(case)


def test_wrong_latency_source() -> None:
    """Der wirksame Stellpfad muss für jedes Wertepaar dokumentiert sein."""
    rows = demo.latencies()
    rows[-1]["transport"] = "usb"
    assert routes.latency(rows).status == "FAIL"


def test_real_header_requires_measured_uncertainty(tmp_path: Path) -> None:
    """Auch nach dem Eintragen von Rohbelegen bleibt eine künstliche Nullunsicherheit offen."""
    path = tmp_path / "series.json"
    ap10.create(path, synthetic=True)
    data = json.loads(path.read_text())
    data.update(
        mode="recording",
        run_id="run_01",
        clock_id="analyzer",
        evidence={key: key + ".csv" for key in data["cases"]},
    )
    path.write_text(json.dumps(data))
    result = ap10.evaluate(path)
    assert (
        result["status"] == "INCOMPLETE" and "Unsicherheit" in result["checks"]["Aufbau"]["detail"]
    )
    for key in ("bench", "floor", "latency", "servos"):
        for row in data["cases"][key]:
            row["uncertainty_us"] = 1
    path.write_text(json.dumps(data))
    result = ap10.evaluate(path)
    assert result["status"] == "PASS" and set(result["gates"].values()) == {"OPEN"}
    assert "Herkunft prüfen" in ap10.render(result)


def test_firmware_servo_limits() -> None:
    """Vergleiche die lokalen mechanischen Grenzen direkt mit der Sensorkonfiguration."""
    config = (
        Path(__file__).resolve().parents[1]
        / "amr/mcu_firmware/sensor_node/include/config_sensors.h"
    )
    for axis, (minimum, maximum) in routes.SERVO_LIMITS_DDEG.items():
        for key, value in (("min", minimum), ("max", maximum)):
            assert f"{axis}_limit_{key}_deg = {value / 10:.1f}f;" in config.read_text()


@pytest.mark.parametrize("sides", [("left",), ("right",), ("left", "right")])
def test_reused_motor_marker(sides: tuple[str, ...]) -> None:
    """Jeder Pinwechsel darf auch bei günstigem p95 nur einen Befehl belegen."""
    rows = demo.latencies()
    for side in sides:
        key = f"{side}_effective_us"
        rows[0][key] = rows[1][key]
    result = routes.latency(rows)
    assert result.status == "INCOMPLETE"
    assert "p95" not in result.detail


def test_simultaneous_motor_markers() -> None:
    """Gleichzeitige Reaktionen verschiedener Motoren sind auf derselben Uhr zulässig."""
    rows = demo.latencies()
    for row in rows:
        row["left_effective_us"] = row["right_effective_us"]
    result = routes.latency(rows)
    assert result.status == "PASS" and "p95 24000 µs" in result.detail


def test_p95_preserves_single_outlier() -> None:
    """Der neunzehnte Rang von zwanzig Paaren bleibt trotz eines Ausreißers gültig."""
    rows = demo.latencies()
    rows[-1]["left_effective_us"] = rows[-1]["issued_us"] + 90_000
    result = routes.latency(rows)
    assert result.status == "PASS" and "p95 24000 µs" in result.detail
    rows[-2]["right_effective_us"] = rows[-2]["issued_us"] + 41_000
    assert routes.latency(rows).status == "FAIL"


def test_repeated_non_adjacent_marker(tmp_path: Path) -> None:
    """Ein wiederverwendeter Einzelmarker sperrt ausschließlich den betroffenen Nachweis."""
    path = tmp_path / "motor.json"
    ap10.create(path, synthetic=True)
    data = json.loads(path.read_text())
    rows = data["cases"]["latency"]
    rows[0]["right_effective_us"] = rows[-1]["right_effective_us"]
    path.write_text(json.dumps(data))
    result = ap10.evaluate(path)
    assert result["checks"]["b · NFA-14"]["status"] == result["status"] == "INCOMPLETE"
    assert all(value == "OPEN" for value in result["gates"].values())
