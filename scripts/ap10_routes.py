"""Werte die vorbereiteten Fahr-, System- und Servoversuche aus AP10b/c aus."""

import math

import can_e2e
import validation_results as ap04
from ap08_checks import Finding, Row, combine, integer, interval_status, number, require, verdict
from ap10_stops import DBC, PRIMARY, REFERENCE, SHADOW, payload_bytes
from can_shadow_test import MIN_PAIRS

# Mechanische Sollgrenzen vor den Kalibrieroffsets, in Zehntelgrad.
SERVO_LIMITS_DDEG = {"pan": (600, 1200), "tilt": (850, 1200)}

# Koordinaten vor der Folgedrehung gemäß nav_square_test, bezogen auf die Startpose.
CORNERS = ((1, 0, 0.0), (1, 1, math.pi / 2), (0, 1, math.pi), (0, 0, -math.pi / 2))


def _can_drive(row: Row) -> bool:
    """Prüfe für jede Fahrt den Transport und die vorgeschaltete Sicherheitslogik."""
    return (
        row["mode"] == PRIMARY
        and row["transport"] == "can"
        and row["safety_active"] is True
        and row["interrupted"] is False
    )


def rotation(row: Row) -> Finding:
    """Prüfe IT-02 mit einem fortlaufend erfassten Drehwinkel ohne Modulo."""
    require(
        abs(number(row["target_deg"])) == 360 and row["unwrapped"] is True,
        "Vollständige Drehung nicht auswertbar",
    )
    error_deg = abs(number(row["turned_deg"]) - row["target_deg"])
    return verdict(_can_drive(row) and error_deg < 5, f"Drehfehler {error_deg:g}°")


def straight(row: Row) -> Finding:
    """Prüfe IT-03 über genau eine 1-m-Messstrecke mit beiden Fehlerbeträgen."""
    require(integer(row["baseline_mm"]) == 1000, "Messstrecke ungleich 1 m")
    drift_mm = abs(number(row["drift_mm"]))
    error_deg = abs(number(row["heading_error_deg"]))
    return verdict(
        _can_drive(row) and drift_mm < 50 and error_deg < 5,
        f"Drift {drift_mm:g} mm, Richtungsfehler {error_deg:g}°",
    )


def square(row: Row) -> Finding:
    """Prüfe für AP10 die Zielgeometrie und zusätzlich den wirksamen CAN-Pfad."""
    result = square_geometry(row)
    if not _can_drive(row):
        return verdict(False, "CAN, Sicherheitslogik oder vollständige Fahrt fehlt")
    return result


def square_geometry(row: Row) -> Finding:
    """Berechne die vier Fehler aus den AP04a-Posen erneut.

    Args:
        row: Vier Odometrieposen und Startpose. Der Aufrufer prüft den Betriebspfad.

    Returns:
        Einzelzielergebnis nach FA-03 für die vier Positionen vor der Folgedrehung.
    """
    require(row["evaluation_frame"] == "odom", "IT-06 benötigt odom")
    start = row["start_odom"]
    yaw_rad = number(start["yaw"])
    cos_yaw, sin_yaw = math.cos(yaw_rad), math.sin(yaw_rad)
    measured = []
    for point, (dx_m, dy_m, angle_rad) in zip(row["waypoints"], CORNERS, strict=True):
        expected = {
            "x": number(start["x"]) + cos_yaw * dx_m - sin_yaw * dy_m,
            "y": number(start["y"]) + sin_yaw * dx_m + cos_yaw * dy_m,
            "yaw": yaw_rad + angle_rad,
        }
        # Nur die Rekonstruktion des Sollwerts braucht eine numerische Toleranz.
        require(max(ap04.pose_errors(expected, point["soll"])) <= 1e-9, "Falsche Zielgeometrie")
        distance_m, error_rad = ap04.pose_errors(point["soll"], point["after_drive"]["odom"])
        measured.append(
            {"waypoint": point["waypoint"], "xy_error": distance_m, "yaw_error": error_rad}
        )
    report = ap04.evaluate_waypoints(measured, ["WP1", "WP2", "WP3", "WP4"], require_nav2=False)
    require(report["complete"], "Vier gültige Zielposen in Reihenfolge erforderlich")
    count = sum(p["passed"] for p in report["waypoints"])
    return verdict(report["all_passed"], f"{count}/4 Ziele in odom")


def latency(rows: list[Row]) -> Finding:
    """Prüfe NFA-14 am wirksamen Stellpfad mit aufgerundetem empirischem p95-Rang.

    Args:
        rows: Einer Ausgabe und beiden Motoren eindeutig zugeordnete Wirkzeitpunkte.

    Returns:
        Quantil mit Unsicherheitsband für den langsameren Kanal.
    """
    require(len(rows) >= MIN_PAIRS, "Weniger als 20 Paare")
    lower_us = []
    upper_us = []
    delays_us = []
    previous_us = -1
    used_left_us: set[int] = set()
    used_right_us: set[int] = set()
    for cycle, row in enumerate(rows):
        require(
            row["endpoint"] == "motor_pins" and integer(row["cycle"]) == cycle,
            "Fehlender Stellmarker oder falscher Zyklus",
        )
        if not _can_drive(row):
            return verdict(False, "CAN oder Sicherheitslogik fehlt")
        issued_us = integer(row["issued_us"])
        left_us = integer(row["left_effective_us"])
        right_us = integer(row["right_effective_us"])
        require(
            previous_us < issued_us <= min(left_us, right_us),
            "Wirkzeitpunkt nicht eindeutig",
        )
        # Zwei Motoren dürfen gleichzeitig reagieren. Ein Pinwechsel belegt nur einen Zyklus.
        if left_us in used_left_us or right_us in used_right_us:
            return Finding("INCOMPLETE", f"Zyklus {cycle} mit mehrfach verwendetem Wirkmarker")
        used_left_us.add(left_us)
        used_right_us.add(right_us)
        previous_us = issued_us
        delay_us = max(left_us, right_us) - issued_us
        uncertainty_us = integer(row["uncertainty_us"])
        delays_us.append(delay_us)
        lower_us.append(delay_us - uncertainty_us)
        upper_us.append(delay_us + uncertainty_us)
    rank = (95 * len(rows) - 1) // 100
    low_us, high_us = sorted(lower_us)[rank], sorted(upper_us)[rank]
    status = "PASS" if high_us <= 40000 else "FAIL" if low_us > 40000 else "INCOMPLETE"
    return Finding(
        status, f"{len(rows)} Paare, p95 {sorted(delays_us)[rank]} µs, Band {low_us}–{high_us} µs"
    )


def system(row: Row) -> Finding:
    """Verlange SV-04 für beide ECUs einschließlich getrennter Service- und Rückkehrphase."""
    passed = (
        integer(row["gateway_count"]) == 1
        and row["gateway"] == "vehicle_can_gateway"
        and row["runtime_mode"] == PRIMARY
        and row["drive_link"] == "can"
        and row["sensor_link"] == "can"
        and integer(row["usb_runtime_topics"]) == 0
        and integer(row["usb_runtime_bytes"]) == 0
        and row["supply_5v_both"] is True
        and row["service_micro_ros"] is True
        and row["service_drive_blocked"] is True
        and row["return_modes"] == [PRIMARY, SHADOW, REFERENCE]
        and all(
            len(row[key]) == 2 and all(value is True for value in row[key])
            for key in ("return_requested", "return_confirmed")
        )
        and row["serial_verified"] is True
        and row["flashed"] is False
    )
    return verdict(passed, "Gateway, beide CAN-Pfade, SERVICE und bestätigter Rückweg")


def targets(rows: list[Row]) -> Finding:
    """Bewerte alle zehn geplanten Zielanfahrten einzeln einschließlich Kollisionsprotokoll."""
    require(
        len(rows) == 10 and {integer(r["trial"]) for r in rows} == set(range(1, 11)),
        "Zehn eigenständige Anfahrten erforderlich",
    )
    require(
        len({r["trace_id"] for r in rows}) == 10
        and all(isinstance(r["trace_id"], str) and r["trace_id"].strip() for r in rows),
        "Rohbeleg fehlt oder doppelt",
    )
    require(
        all(isinstance(row["target_id"], str) and row["target_id"].strip() for row in rows),
        "Verweis auf das vorab festgelegte Ziel fehlt",
    )
    count = sum(
        _can_drive(row) and row["target_reached"] is True and row["collision"] is False
        for row in rows
    )
    return verdict(count == 10, f"{count}/10 Ziele erreicht und kollisionsfrei")


def _axis_times(row: Row, axis: str) -> tuple[int, int, int]:
    """Ordne Stellimpuls, Bewegungsbeginn und Zielerreichung derselben Achse zu."""
    markers = row[axis]
    pulse_us = integer(markers["pulse_us"])
    motion_us = integer(markers["motion_us"])
    reached_us = integer(markers["reached_us"])
    require(
        integer(row["bus_us"]) <= pulse_us <= motion_us <= reached_us, "Unklare Achsenzeitfolge"
    )
    return pulse_us, motion_us, reached_us


def servos(rows: list[Row]) -> Finding:
    """Prüfe SA-21 und den vorgeschlagenen Endpunkt für FA-29.

    Args:
        rows: Lückenlose 0x410-Folge mit Pan, Tilt und Doppelbefehl aus Ruhelage.

    Returns:
        Vorprüfung ab Bedienbefehl mit separaten Zeiten für die zweite Achse.
    """
    kinds = set()
    previous_counter = None
    previous_end_us = -1
    statuses = []
    first_pulses_us = []
    second_pulses_us = []
    second_movement_us = []
    movement_us = []
    completion_us = []
    for row in rows:
        data = payload_bytes(row, 0x410)
        if not can_e2e.check_crc8(0x410, data):
            return verdict(False, "CRC-8 fehlerhaft")
        raw = DBC.get_message_by_frame_id(0x410).decode_simple(
            data, decode_choices=False, scaling=False
        )
        counter = integer(raw["sensor_cmd_alive_counter"])
        if previous_counter is not None and counter != can_e2e.next_alive_counter(previous_counter):
            return verdict(False, "Zählerlücke oder Wiederholung")
        previous_counter = counter
        pan = integer(raw["servo_pan"])
        tilt = integer(raw["servo_tilt"])
        for axis, (minimum, maximum) in SERVO_LIMITS_DDEG.items():
            require(
                minimum <= integer(row[f"initial_{axis}_ddeg"]) <= maximum,
                "Unplausibler Ausgangswinkel",
            )
            if not minimum <= integer(row[f"{axis}_ddeg"]) <= maximum:
                return verdict(False, f"{axis} außerhalb des mechanischen Bereichs")
        if not (
            pan == integer(row["pan_ddeg"])
            and tilt == integer(row["tilt_ddeg"])
            and raw["servo_speed"] == integer(row["speed_raw"])
            and row["accepted"] is True
            and row["endpoint"] == "pca9685_pulse"
        ):
            return verdict(False, "Stellauftrag, Messpunkt oder Achsgrenze verletzt")
        issued_us = integer(row["issued_us"])
        require(previous_end_us < issued_us <= integer(row["bus_us"]), "Überlagerte Stellaufträge")
        axes = tuple(
            axis
            for axis in ("pan", "tilt")
            if integer(row[f"initial_{axis}_ddeg"]) != row[f"{axis}_ddeg"]
        )
        require(bool(axes), "Keine Sollwertänderung")
        if any(axis in row and axis not in axes for axis in SERVO_LIMITS_DDEG):
            return verdict(False, "Unerwartete Stellwirkung auf ruhender Achse")
        kinds.add(axes)
        pulse_us, motion_us, reached_us = _axis_times(row, axes[0])
        first_pulses_us.append(pulse_us - issued_us)
        movement_us.append(motion_us - issued_us)
        statuses.append(
            interval_status(pulse_us - issued_us, integer(row["uncertainty_us"]), 300000)
        )
        if len(axes) == 2:
            second_us, second_motion_us, end_us = _axis_times(row, "tilt")
            require(second_us >= reached_us, "Zweite Achse vor Abschluss der ersten")
            second_pulses_us.append(second_us - issued_us)
            second_movement_us.append(second_motion_us - issued_us)
            reached_us = end_us
        completion_us.append(reached_us - issued_us)
        previous_end_us = reached_us
    require(kinds == {("pan",), ("tilt",), ("pan", "tilt")}, "Einzel- oder Doppelbefehl fehlt")
    return Finding(
        combine(statuses),
        f"Maxima in µs ab Kommando, erster Impuls {max(first_pulses_us)}, "
        f"Bewegung {max(movement_us)}, zweiter Impuls {max(second_pulses_us)}, "
        f"zweite Bewegung {max(second_movement_us)}, Ziel {max(completion_us)}. FA-29 Vorschlag",
    )
