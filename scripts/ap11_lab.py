"""Erzeuge virtuelle AP11-Versuche für ein Hallenszenario ohne ROS oder Fahrzeugzugriff."""

import ap10_demo
from ap08_checks import Row, integer, require

# Lokale Schnittstellenskizze von der Objektliste bis vor die Sicherheitslogik.
TOPICS = (
    "/radar/targets",
    "/preprocessed",
    "/perception/objects",
    "/localized/objects",
    "/environment/objects",
    "/prediction",
    "/behavior",
    "/trajectory",
    "/automated_cmd_vel",
)
STAGES = (
    "preprocessing",
    "perception",
    "localization",
    "environment",
    "prediction",
    "behavior",
    "trajectory_planning",
    "trajectory_control",
)
CLOCK = "virtual_us"


def radar(*, enabled: bool = True, speed_mmps: int = 300) -> Row:
    """Erzeuge ein stationäres und ein querendes Ziel mit konstanter Geschwindigkeit.

    Args:
        enabled: Aktiviere die simulierte Ausgabe für genau diesen Lauf.
        speed_mmps: Quergeschwindigkeit des zweiten Ziels in mm/s.

    Returns:
        Virtuelle Objektliste mit 100 Zeitmarken oder leere Ausgabe bei Abschaltung.
    """
    require(type(enabled) is bool and type(speed_mmps) is int, "Unklare Simulatorparameter")
    frames = []
    if enabled:
        for i in range(100):
            frames.append(
                {
                    "cycle": i,
                    "sensor_us": 1000000 + 100000 * i,
                    "targets": [
                        {"object_id": "rack", "xy_mm": [2000, 0], "velocity_mmps": [0, 0]},
                        {
                            "object_id": "cart",
                            "xy_mm": [1500, -1500 + speed_mmps * i / 10],
                            "velocity_mmps": [0, speed_mmps],
                        },
                    ],
                }
            )
    return {
        "topic": TOPICS[0],
        "parent": "base_link",
        "frame": "radar_link",
        "clock": CLOCK,
        "can_raw_frames": 0,
        "frames": frames,
        "speed_mmps": speed_mmps,
        "disabled_frames": radar(enabled=False)["frames"] if enabled else [],
    }


def chain(source: Row | None = None) -> list[Row]:
    """Reiche die Objektliste mit Sensorzeit und Zyklus über acht modellierte Stufen weiter.

    Args:
        source: Ausgabe des lokalen Simulators oder die Standardquerung bei 300 mm/s.

    Returns:
        Zeitspur und virtuelle Vorgabe vor der unabhängigen Sicherheitslogik.
    """
    events = []
    if source is None:
        source = radar()
    for frame in source["frames"]:
        stamp_us = frame["sensor_us"]
        key = {"cycle": frame["cycle"], "sensor_us": stamp_us, "source": "radar_sim"}
        stages = []
        # Die Kosten sind kontrollierte Eingabedaten in µs, keine gemessenen CPU-Zeiten.
        cursor_us = stamp_us
        for i, (name, cost_us) in enumerate(
            zip(STAGES, (3000, 12000, 5000, 8000, 6000, 4000, 16000, 6000), strict=True)
        ):
            cursor_us += cost_us
            stages.append(
                {
                    **key,
                    "name": name,
                    "input": TOPICS[i],
                    "output": TOPICS[i + 1],
                    "done_us": cursor_us,
                }
            )
        # Die Querung sperrt im Modell den Korridor, wenn der Wagen ihn in einer Sekunde belegt.
        cart = frame["targets"][1]
        lookahead_s = 1
        predicted_y_mm = cart["xy_mm"][1] + cart["velocity_mmps"][1] * lookahead_s
        maneuver = choose(
            forecast=True,
            blocked=abs(predicted_y_mm) <= 300,
            leader=False,
            wait_ms=2000,
            onward_ms=5000,
            detour_ms=None,
        )
        events.append(
            {
                **key,
                "stages": stages,
                "cart": cart.copy(),
                "maneuver": maneuver,
                "command_mmps": 150 if maneuver == "proceed" else 0,
            }
        )
    return events


def _stamps(sensor_us: int) -> Row:
    """Modelliere kausal verfügbare Beobachtungen auf einer gemeinsamen Uhr."""
    return {
        "camera": sensor_us - 30000,
        "ultrasound": sensor_us - 10000,
        "lidar": sensor_us,
        "radar_sim": sensor_us - 5000,
    }


def perception() -> list[Row]:
    """Bilde eine Serie mit genau einem statischen Prüfziel in 2 m Entfernung."""
    frames = []
    for i in range(100):
        sensor_us = 1000000 + 200000 * i
        frames.append(
            {
                "cycle": i,
                "observed_us": sensor_us,
                "stamps_us": _stamps(sensor_us),
                "objects": [{"xy_mm": [2000, 0], "extent_mm": 100, "class": "static"}],
            }
        )
    return frames


def environment() -> Row:
    """Führe zwei Objektspuren über fünf Sekunden mit getrennten Sensorzuordnungen."""
    frames = []
    for i in range(26):
        sensor_us = 1000000 + 200000 * i
        frame: Row = {"observed_us": sensor_us, "stamps_us": _stamps(sensor_us), "cycle": i}
        for target, track, position in (
            ("stationary", "rack", [2000, 0]),
            ("moving", "cart", [1500, -750 + 60 * i]),
        ):
            frame[target] = {
                "track_id": track,
                "lidar_id": track,
                "radar_id": track,
                "lidar_mm": position,
                "radar_mm": [position[0] + 10, position[1]],
            }
        frames.append(frame)
    return {"topic": "/environment/objects", "version": 1, "frames": frames}


def predictions() -> list[Row]:
    """Extrapoliere die letzten zwei Beobachtungen und hinterlege eine eigene Sollbahn."""
    rows = []
    for i in range(30):
        now_us = 1000000 + 100000 * i
        # Der simulierte Sensor hat einen konstanten lateralen Versatz von 20 mm.
        y_mm = -750 + 30 * i + 20
        previous_mm = y_mm - 30
        velocity_mmps = (y_mm - previous_mm) * 10
        rows.append(
            {
                "stamp_us": now_us,
                "horizon_us": 2000000,
                "end_us": now_us + 2000000,
                "forecast_us": now_us + 1000000,
                "prediction_mm": [1500, y_mm + velocity_mmps],
                "end_mm": [1500, y_mm + 2 * velocity_mmps],
                "reference_us": now_us + 1000000,
                "reference_mm": [1500, -750 + 30 * (i + 10)],
                "reference_source": "scripted_cart",
            }
        )
    return rows


def choose(
    *,
    forecast: bool,
    blocked: bool,
    leader: bool,
    wait_ms: int,
    onward_ms: int,
    detour_ms: int | None,
) -> str:
    """Vergleiche bei einer Querung die verbleibenden Reisezeiten ab demselben Punkt.

    Args:
        forecast: Liegt eine gültige Vorhersage vor?
        blocked: Ist die direkte Strecke vorübergehend blockiert?
        leader: Gibt ein vorausfahrender Wagen das Tempo vor?
        wait_ms: Restliche Wartezeit in ms.
        onward_ms: Fahrzeit nach der Freigabe in ms.
        detour_ms: Fahrzeit des zulässigen Umwegs in ms oder None bei gesperrtem Weg.

    Returns:
        Manöver vor dem unabhängigen Sicherheitsvorrang.
    """
    if not forecast:
        return "stop"
    if not blocked:
        return "follow" if leader else "proceed"
    total_ms = integer(wait_ms) + integer(onward_ms)
    if detour_ms is not None and integer(detour_ms) < total_ms:
        return "detour"
    return "wait"


def situation(case_index: int) -> Row:
    """Erzeuge fünf kontrollierte Grundsituationen mit jeweils zwanzig Zeitvarianten.

    Args:
        case_index: Nullbasierte Nummer des virtuellen Falls.

    Returns:
        Verfügbarkeit der Prognose, Streckenzustand und verbleibende Reisezeiten in ms.
    """
    variant = case_index % 5
    return {
        "forecast": variant != 2,
        "leader": variant == 1,
        "blocked": variant >= 2,
        "wait_ms": 2000 + case_index,
        "onward_ms": 5000,
        "detour_ms": 6999 + case_index if variant == 4 else 7000 + case_index,
    }


def protect(speed_mps: float, yaw_rate_radps: float, veto: bool) -> tuple[float, float]:
    """Setze bei einer modellierten Vollsperre beide Komponenten der Vorgabe auf null.

    Args:
        speed_mps: Angeforderte Geschwindigkeit in m/s.
        yaw_rate_radps: Angeforderte Gierrate in rad/s.
        veto: Bei True beide Vorgaben sperren.

    Returns:
        Geschwindigkeit und Gierrate nach dem virtuellen Eingriff.
    """
    return (0.0, 0.0) if veto else (speed_mps, yaw_rate_radps)


def decisions() -> list[Row]:
    """Protokolliere Wahl und unabhängige Gegenprobe mit einem aktiven Fahrwunsch."""
    rows = []
    for i in range(100):
        inputs = situation(i)
        start_us = 1000000 + i * 300000
        # Auch eine bereits haltende Wahl braucht eine wirksame Gegenprobe.
        request_mps = 0.1 if i % 2 else -0.1
        veto = ("cliff", "emergency", "battery")[i % 3]
        free = protect(request_mps, 0.2, False)
        protected = protect(request_mps, 0.2, True)
        rows.append(
            {
                "case": i,
                "inputs": inputs,
                "maneuver": choose(**inputs),
                "event_us": start_us,
                "decision_us": start_us + 40000,
                "veto": veto,
                "requested_mps": request_mps,
                "requested_yaw_rate_radps": 0.2,
                "free_mps": free[0],
                "free_yaw_rate_radps": free[1],
                "protected_mps": protected[0],
                "protected_yaw_rate_radps": protected[1],
            }
        )
    return rows


def trips() -> list[Row]:
    """Erzeuge zehn zeitlich versetzte Querungen mit linearer Bewegung je Segment."""
    runs = []
    for trial in range(10):
        free_mps, _ = protect(0.15, 0.0, False)
        veto_mps, _ = protect(0.15, 0.0, True)
        points = []
        for i in range(21):
            sensor_us = 1000000 + 500000 * i
            points.append(
                {
                    "sensor_us": sensor_us,
                    "trajectory_us": sensor_us + 120000,
                    "ego_mm": [75 * i, 0],
                    "object_mm": [750, -300 + 150 * i + 10 * trial],
                }
            )
        runs.append(
            {
                "trial": trial + 1,
                "free_mps": free_mps,
                "veto_mps": veto_mps,
                "chain_active": True,
                "safety_active": True,
                "target_mm": [1500, 0],
                "points": points,
            }
        )
    return runs


def path_errors() -> Row:
    """Modelliere IT-04 mit getrennten zeitgleichen Schätz- und Referenzpositionen."""
    return {
        "chain_active": True,
        "frame": "map",
        "pairs": [
            {
                "stamp_us": 1000000 + i * 100000,
                "reference_mm": [15 * i, 0],
                "estimate_mm": [15 * i, 20],
            }
            for i in range(20)
        ],
    }


def square() -> Row:
    """Verwende die AP10-Geometrie der vier AP04-Ziele ohne Aussage zum realen Transport."""
    data = ap10_demo.square()
    return {
        "chain_active": True,
        "safety_active": True,
        "interrupted": False,
        **{key: data[key] for key in ("start_odom", "evaluation_frame", "waypoints")},
    }


def scenarios() -> Row:
    """Erzeuge voneinander getrennte Versuche mit derselben lokalen Zeitkonvention."""
    source = radar()
    return {
        "radar": source,
        "chain": chain(source),
        "perception": perception(),
        "environment": environment(),
        "prediction": predictions(),
        "behavior": decisions(),
        "trajectory": trips(),
        "path_error": path_errors(),
        "square": square(),
    }
