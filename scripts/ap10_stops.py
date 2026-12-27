"""Prüfe IT-11 für AP10 an synchronisierten Zeitmarken ohne Fahrzeugzugriff."""

from dataclasses import dataclass

import can_e2e
import can_model
from ap08_checks import Finding, Row, combine, integer, number, require, verdict

DBC = can_model.load_database()
REFERENCE = "SERIAL_REFERENCE"
SHADOW = "CAN_SHADOW"
PRIMARY = "CAN_PRIMARY"
FLOOR_CASES = ("reference_ack", "reference_lost", "shadow_ack", "shadow_lost", "primary")


@dataclass(frozen=True)
class StopPlan:
    """Beschreibe eine Messstrecke ab Versand und die Frist ab lokalem Empfang."""

    mode: str
    timeout_us: int
    limit_us: int
    period_ms: int


PLANS = {
    **{
        name: StopPlan(REFERENCE if name.startswith("reference") else SHADOW, 500000, 700000, 10)
        for name in FLOOR_CASES[:-1]
    },
    "primary": StopPlan(PRIMARY, 300000, 350000, 20),
    "gateway": StopPlan(PRIMARY, 300000, 400000, 20),
    "estop": StopPlan(PRIMARY, 0, 50000, 10),
    **{
        f"cliff_{direction}": StopPlan(PRIMARY, 200000, 250000, 50)
        for direction in ("forward", "reverse", "turn_left", "turn_right")
    },
}


def upper_bound(duration_us: int, uncertainty_us: int, limit_us: int) -> str:
    """Bewerte eine inklusive Zeitgrenze mit konservativem Unsicherheitsband."""
    integer(duration_us)
    integer(uncertainty_us)
    if duration_us + uncertainty_us <= limit_us:
        return "PASS"
    return "FAIL" if duration_us - uncertainty_us > limit_us else "INCOMPLETE"


def payload_bytes(row: Row, frame_id: int) -> bytes:
    """Lies die unveränderten Nutzdaten mit der DBC-Länge der geforderten Kennung."""
    require(integer(row["frame_id"]) == frame_id, "Falsche CAN-Kennung")
    payload = bytes.fromhex(row["payload"])
    require(len(payload) == DBC.get_message_by_frame_id(frame_id).length, "DLC weicht ab")
    return payload


def battery(row: Row) -> Finding:
    """Prüfe SIA-14 separat am Bus, ohne eine Lasttrennung abzuleiten."""
    data = payload_bytes(row, 0x141)
    passed = row["agent_running"] is False and row["endpoint"] == "bus" and data == b"\x01"
    return verdict(passed, f"0x141, Daten {data.hex()}, Agent aktiv {row['agent_running']}")


def _direction_matches(row: Row) -> bool:
    """Prüfe die Anregung vor dem Ausfall für beide vorzeichenbehafteten Motorwerte."""
    left = number(row["left_pwm"])
    right = number(row["right_pwm"])
    require(0 < abs(left) <= 255 and 0 < abs(right) <= 255, "Wirksamer Ausgang vor Ausfall fehlt")
    if row["case"].startswith("cliff_"):
        signs = {
            "cliff_forward": (True, True),
            "cliff_reverse": (False, False),
            "cliff_turn_left": (False, True),
            "cliff_turn_right": (True, False),
        }
        return (left > 0, right > 0) == signs[row["case"]]
    return left > 0 and right > 0


def stop_case(row: Row) -> str:
    """Prüfe einen Ausfall einschließlich Quelle, Erkennung und beider Motorpins.

    Args:
        row: Vollständige Beobachtung in µs relativ zum gemeinsamen Zeitursprung.

    Returns:
        Einzelurteil mit Unsicherheitsband und dem späteren der beiden Ausgänge.

    Raises:
        ValueError: Bei unvollständiger Anregung, ungeeigneter Zeitbasis oder falschem Messpunkt.
    """
    name = row["case"]
    plan = PLANS[name]
    start_us = integer(row["start_us"])
    received_us = integer(row["received_us"])
    decision_us = integer(row["decision_us"])
    left_us = integer(row["left_zero_us"])
    right_us = integer(row["right_zero_us"])
    uncertainty_us = integer(row["uncertainty_us"])
    require(
        row["endpoint"] == "motor_pins" and row["sustained_zero"] is True,
        "Dauerhafte Null an beiden Motorpins unbelegt",
    )
    require(row["interrupted"] is False, "Ausfallversuch abgebrochen")
    require(
        0 < integer(row["resolution_us"]) <= (1000 if name == "estop" else 10000),
        "Zeitauflösung unzureichend",
    )
    require(
        start_us <= received_us <= decision_us <= min(left_us, right_us),
        "Unklare Ereignisreihenfolge",
    )
    if not (
        _direction_matches(row)
        and row["safety_active"] is True
        and row["mode"] == plan.mode
        and row["source"] == ("can" if plan.mode == PRIMARY else "serial")
        and row["failsafe"] is (name != "gateway")
    ):
        return "FAIL"
    statuses = [upper_bound(max(left_us, right_us) - start_us, uncertainty_us, plan.limit_us)]
    if name == "estop":
        data = payload_bytes(row, 0x160)
        sensor_us = integer(row["sensor_blocked_us"])
        if not (
            row["agent_running"] is False
            and row["pi_app_running"] is False
            and row["sensor_was_active"] is True
            and row["sensor_endpoint"] == "actuator_blocked"
            and can_e2e.check_crc8(0x160, data)
            and data[0] & 1
        ):
            return "FAIL"
        statuses.append(upper_bound(sensor_us - start_us, uncertainty_us, 50000))
    else:
        # Geräteinterne Taktmarken sind diskret. U gilt für die synchronisierten Endpunkte.
        tick_us = 20000 if name == "gateway" else 10000
        due_us = received_us + plan.timeout_us
        if not due_us <= decision_us < due_us + tick_us or decision_us % tick_us:
            return "FAIL"
        cutoff_start_us = decision_us
        if plan.mode != PRIMARY:
            require(row["odom_ack"] is name.endswith("_ack"), "Bestätigungsfall falsch zugeordnet")
            statuses.append(upper_bound(received_us - start_us, uncertainty_us, 150000))
        if name == "gateway":
            null_us = integer(row["null_frame_us"])
            require(
                decision_us <= null_us <= min(left_us, right_us), "Ersatznull nicht vor Motorstopp"
            )
            if row["cyclic_zero"] is not True:
                return "FAIL"
            statuses.append(upper_bound(null_us - start_us, uncertainty_us, 350000))
            cutoff_start_us = null_us
        # L1 § 13.5 lässt freie Zeit des Transports nicht zum Abschaltbudget hinzukommen.
        statuses.append(
            upper_bound(max(left_us, right_us) - cutoff_start_us, uncertainty_us, 50000)
        )
    return combine(statuses)


def _summary(results: dict[str, str], description: str) -> Finding:
    """Nenne abweichende Einzelversuche und erhalte Fehler trotz weiterer Datenlücken."""
    status = combine(list(results.values()))
    first = next(key for key, value in results.items() if value == status)
    detail = f"{len(results)} Fälle, {description}"
    if status != "PASS":
        detail += f", erster Befund {first}"
    return Finding(status, detail)


def bench(rows: list[Row]) -> Finding:
    """Verlange jeden Phasenpunkt in drei getrennten Wiederholungen nach AP03.

    Args:
        rows: Ausfallversuche am virtuellen oder später instrumentierten Prüfstand.

    Returns:
        Schlechtestes Einzelurteil mit Kennung der betroffenen Messung.
    """
    expected = {
        (name, phase, trial)
        for name, plan in PLANS.items()
        for phase in range(plan.period_ms)
        for trial in (1, 2, 3)
    }
    results = {}
    for row in rows:
        key = (row["case"], integer(row["phase_ms"]), integer(row["trial"]))
        require(key in expected, "Doppelter oder fremder Versuch")
        expected.remove(key)
        plan = PLANS[key[0]]
        require(
            integer(row["received_us"]) // 1000 % plan.period_ms == key[1], "Falsche Phasenlage"
        )
        results[str(key)] = stop_case(row)
    require(not expected, f"{len(expected)} Phasenversuche fehlen")
    maxima: dict[str, int] = {}
    for row in rows:
        name = row["case"].split("_")[0]
        end_us = max(row["left_zero_us"], row["right_zero_us"])
        maxima[name] = max(maxima.get(name, 0), end_us - row["start_us"])
        if name == "estop":
            maxima["sensor"] = max(
                maxima.get("sensor", 0), row["sensor_blocked_us"] - row["start_us"]
            )
        if name == "gateway":
            maxima["null"] = max(maxima.get("null", 0), row["null_frame_us"] - row["start_us"])
    details = ", ".join(f"{key} {value}" for key, value in maxima.items())
    return _summary(results, f"Maxima in µs ab Auslöser, {details}")


def standstill(row: Row) -> str:
    """Trenne NFA-18 von einer bloßen Nullausgabe der Endstufe.

    Args:
        row: Geradeausfahrt mit zusätzlichen Zeitmarken der kalibrierten Bewegungsmessung.

    Returns:
        Gemeinsames Urteil für Abschaltung, mechanischen Stillstand und Auslauf.
    """
    require(
        row["case"] in FLOOR_CASES
        and number(row["initial_velocity_mps"]) == 0.2
        and number(row["initial_yaw_rate_radps"]) == 0,
        "Startbedingung 0,2 m/s fehlt",
    )
    require(
        row["motion_endpoint"] == "external"
        and row["calibrated"] is True
        and integer(row["hold_us"]) > 0,
        "Kalibrierung, unabhängige Messung oder Haltezeit fehlt",
    )
    if (
        number(row["velocity_mps"]) != 0
        or number(row["yaw_rate_radps"]) != 0
        or row["both_wheels_still"] is not True
    ):
        return "FAIL"
    still_us = integer(row["still_us"])
    pwm_us = max(integer(row["left_zero_us"]), integer(row["right_zero_us"]))
    limit_us = 550000 if row["case"] == "primary" else 900000
    uncertainty_us = integer(row["uncertainty_us"])
    return combine(
        [
            stop_case(row),
            upper_bound(still_us - integer(row["start_us"]), uncertainty_us, limit_us),
            upper_bound(still_us - pwm_us, uncertainty_us, 200000),
        ]
    )


def floor(rows: list[Row]) -> Finding:
    """Erfasse für jede aktive Quelle einen vollständigen Bodenversuch."""
    require(
        len(rows) == len(FLOOR_CASES) and {r["case"] for r in rows} == set(FLOOR_CASES),
        "Bodenversuch fehlt oder doppelt",
    )
    results = {row["case"]: standstill(row) for row in rows}
    durations = ", ".join(f"{r['case']} {r['still_us'] - r['start_us']}" for r in rows)
    return _summary(results, f"Stillstand in µs, {durations}")
