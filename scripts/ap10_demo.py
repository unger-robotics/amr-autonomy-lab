"""Erzeuge ausschließlich virtuelle, lokal reproduzierbare Beobachtungen für AP10."""

import math

import can_e2e
from ap08_checks import Row
from ap10_stops import DBC, FLOOR_CASES, PLANS, PRIMARY, REFERENCE, SHADOW

DRIVE = {"mode": PRIMARY, "safety_active": True, "transport": "can", "interrupted": False}


def _encode(frame_id: int, signals: Row) -> str:
    """Kodiere einen DBC-Prüfvektor für die Datei mit dem vorhandenen K2-Verfahren."""
    data = DBC.get_message_by_frame_id(frame_id).encode(signals, scaling=False, strict=True)
    return can_e2e.apply_crc8(frame_id, data).hex()


def stop(name: str, phase_ms: int, trial: int) -> Row:
    """Erzeuge eine künstliche Pinmessung für eine definierte Ausfallphase.

    Args:
        name: Variante der Messkette.
        phase_ms: Abstand zum Periodenursprung in Millisekunden.
        trial: Unabhängige Wiederholung von eins bis drei.

    Returns:
        Zeitmarken beider Richtungsendstufen und die für den Ausfall nötigen Zusatzkanäle.
    """
    plan = PLANS[name]
    received_us = 1000000 + phase_ms * 1000
    serial = plan.mode != PRIMARY
    transport_us = (130000 if name.endswith("_lost") else 10000) if serial else 2000
    tick_us = 20000 if name == "gateway" else 10000
    due_us = received_us + plan.timeout_us
    decision_us = ((due_us + tick_us - 1) // tick_us) * tick_us
    row: Row = {
        "case": name,
        "mode": plan.mode,
        "source": "serial" if serial else "can",
        "phase_ms": phase_ms,
        "trial": trial,
        "resolution_us": 1,
        "uncertainty_us": 0,
        "endpoint": "motor_pins",
        "sustained_zero": True,
        "interrupted": False,
        "safety_active": True,
        "start_us": received_us - transport_us,
        "received_us": received_us,
        "decision_us": decision_us,
        "left_pwm": -80 if name in ("cliff_reverse", "cliff_turn_left") else 80,
        "right_pwm": -80 if name in ("cliff_reverse", "cliff_turn_right") else 80,
        "left_zero_us": decision_us + 12000,
        "right_zero_us": decision_us + 15000,
        "failsafe": name != "gateway",
    }
    if serial:
        row["odom_ack"] = name.endswith("_ack")
    if name == "gateway":
        row.update(cyclic_zero=True, null_frame_us=decision_us + 1000)
    if name == "estop":
        payload = _encode(
            0x160,
            {
                "estop_request": 1,
                "estop_source": 1,
                "estop_counter": trial,
                "estop_alive_counter": trial,
                "estop_crc8": 0,
            },
        )
        row.update(
            frame_id=0x160,
            payload=payload,
            pi_app_running=False,
            agent_running=False,
            sensor_endpoint="actuator_blocked",
            sensor_was_active=True,
            sensor_blocked_us=received_us + 22000,
        )
    return row


def bench() -> list[Row]:
    """Erzeuge das vollständige Raster einschließlich der vier Bewegungsrichtungen."""
    return [
        stop(name, phase, trial)
        for name, plan in PLANS.items()
        for phase in range(plan.period_ms)
        for trial in (1, 2, 3)
    ]


def floor(name: str) -> Row:
    """Ergänze die Pinmessung um virtuelle externe Bewegungswerte bei Geradeausfahrt."""
    row = stop(name, 0, 1)
    row.update(
        initial_velocity_mps=0.2,
        initial_yaw_rate_radps=0,
        motion_endpoint="external",
        calibrated=True,
        hold_us=100000,
        velocity_mps=0,
        yaw_rate_radps=0,
        both_wheels_still=True,
        still_us=row["right_zero_us"] + 130000,
    )
    return row


def rotation() -> Row:
    """Bilde eine durchgehende Drehung über fast 360 Grad ab."""
    return {**DRIVE, "target_deg": 360, "turned_deg": 358, "unwrapped": True}


def straight() -> Row:
    """Erzeuge eine 1-m-Strecke mit seitlicher Abweichung und kleinem Gierfehler."""
    return {**DRIVE, "baseline_mm": 1000, "drift_mm": -12, "heading_error_deg": 0.4}


def square() -> Row:
    """Bilde das Format der AP04a-Quadratfahrt im Odometriesystem nach."""
    points = []
    for i, (x_m, y_m, yaw_rad) in enumerate(
        ((1, 0, 0), (1, 1, math.pi / 2), (0, 1, math.pi), (0, 0, -math.pi / 2)), 1
    ):
        target = {"x": x_m, "y": y_m, "yaw": yaw_rad}
        points.append(
            {"waypoint": f"WP{i}", "soll": target, "after_drive": {"odom": target.copy()}}
        )
    return {
        **DRIVE,
        "evaluation_frame": "odom",
        "start_odom": {"x": 0, "y": 0, "yaw": 0},
        "waypoints": points,
    }


def latencies() -> list[Row]:
    """Erzeuge zwanzig zugeordnete Wirkzeitpunkte am langsameren Motorpin."""
    return [
        {
            **DRIVE,
            "cycle": i,
            "endpoint": "motor_pins",
            "issued_us": i * 50000,
            "left_effective_us": i * 50000 + 22000,
            "right_effective_us": i * 50000 + 24000,
            "uncertainty_us": 0,
        }
        for i in range(20)
    ]


def system() -> Row:
    """Modelliere getrennte Beobachtungen für CAN-Betrieb, Dienst und Rückweg."""
    return {
        "gateway_count": 1,
        "gateway": "vehicle_can_gateway",
        "runtime_mode": PRIMARY,
        "drive_link": "can",
        "sensor_link": "can",
        "usb_runtime_topics": 0,
        "usb_runtime_bytes": 0,
        "supply_5v_both": True,
        "service_micro_ros": True,
        "service_drive_blocked": True,
        "return_modes": [PRIMARY, SHADOW, REFERENCE],
        "return_requested": [True, True],
        "return_confirmed": [True, True],
        "serial_verified": True,
        "flashed": False,
    }


def targets() -> list[Row]:
    """Erzeuge zehn einzeln referenzierte virtuelle Zielanfahrten."""
    return [
        {
            **DRIVE,
            "trial": i,
            "trace_id": f"run_{i}",
            "target_id": f"target_{i}",
            "target_reached": True,
            "collision": False,
        }
        for i in range(1, 11)
    ]


def servos() -> list[Row]:
    """Erzeuge Achsversuche ab Stillstand mit Zählerüberlauf von 15 auf 0."""
    rows = []
    initial_pan, initial_tilt = 900, 900
    for i, (pan, tilt) in enumerate(((1100, 900), (1100, 1150), (900, 900))):
        issued_us = i * 2000000
        payload = _encode(
            0x410,
            {
                "servo_pan": pan,
                "servo_tilt": tilt,
                "servo_speed": 4,
                "sensor_cmd_alive_counter": (15 + i) % 16,
                "sensor_cmd_crc8": 0,
            },
        )
        row: Row = {
            "issued_us": issued_us,
            "uncertainty_us": 0,
            "bus_us": issued_us + 25000,
            "frame_id": 0x410,
            "payload": payload,
            "endpoint": "pca9685_pulse",
            "accepted": True,
            "initial_pan_ddeg": initial_pan,
            "initial_tilt_ddeg": initial_tilt,
            "pan_ddeg": pan,
            "tilt_ddeg": tilt,
            "speed_raw": 4,
        }
        for axis, initial, target in (("pan", initial_pan, pan), ("tilt", initial_tilt, tilt)):
            if initial != target:
                start_us = issued_us + (550000 if axis == "tilt" and "pan" in row else 0)
                row[axis] = {
                    "pulse_us": start_us + 100000,
                    "motion_us": start_us + 310000,
                    "reached_us": start_us + 520000,
                }
        initial_pan, initial_tilt = pan, tilt
        rows.append(row)
    return rows


def scenarios() -> Row:
    """Stelle die synthetischen Teilversuche für den lokalen Probelauf zusammen."""
    return {
        "bench": bench(),
        "battery": {"agent_running": False, "frame_id": 0x141, "endpoint": "bus", "payload": "01"},
        "floor": [floor(name) for name in FLOOR_CASES],
        "rotation": rotation(),
        "straight": straight(),
        "square": square(),
        "latency": latencies(),
        "system": system(),
        "targets": targets(),
        "servos": servos(),
    }
