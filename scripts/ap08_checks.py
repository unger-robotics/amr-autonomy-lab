"""Werte AP08-Einzelversuche aus. Alle Zeiten sind ganze Mikrosekunden je Messuhr."""

import math
from collections import defaultdict
from dataclasses import dataclass
from typing import Any

DURATION_US = 600_000_000
MAX_GAP_US = 100_000  # Lokale Abdeckungsregel für die beiden 20-Hz-Spuren in T-05.
SERVO_COUNT = 6000
PUBLISHER = ["cliff_safety_node"]
Row = dict[str, Any]


@dataclass(frozen=True)
class Finding:
    """Beschreibe das Urteil einer Teilprüfung mit dem entscheidenden Messwert."""

    status: str
    detail: str


def require(condition: bool, reason: str) -> None:
    """Brich bei fehlender oder unbrauchbarer Evidenz ohne positives Urteil ab."""
    if not condition:
        raise ValueError(reason)


def number(value: object) -> float:
    """Verlange einen endlichen Zahlenwert ohne Umdeutung von Wahrheitswerten."""
    if not isinstance(value, float | int) or isinstance(value, bool) or not math.isfinite(value):
        raise ValueError("Endlicher Messwert fehlt")
    return float(value)


def integer(value: object) -> int:
    """Akzeptiere nur nichtnegative ganze Zeitstempel, Zähler und Sequenznummern."""
    if type(value) is not int or value < 0:
        raise ValueError("Nichtnegative ganze Zahl erwartet")
    return value


def verdict(passed: bool, detail: str) -> Finding:
    """Bilde das Urteil für eine vollständig auswertbare Probe."""
    return Finding("PASS" if passed else "FAIL", detail)


def combine(states: list[str]) -> str:
    """Bewahre bekannte Fehler auch bei anderen fehlenden Belegen."""
    if "FAIL" in states:
        return "FAIL"
    return "PASS" if states and set(states) == {"PASS"} else "INCOMPLETE"


def interval_status(duration_us: int, uncertainty_us: int, limit_us: int) -> str:
    """Bewerte eine strikte Obergrenze mit dem Unsicherheitsband aus AP03.

    Args:
        duration_us: Zeit vom vereinbarten Auslöser bis zum Endpunkt.
        uncertainty_us: Konservative Unsicherheit der gesamten Differenz.
        limit_us: Strikte Obergrenze derselben Messgröße.

    Returns:
        PASS unterhalb, FAIL ab der Grenze, INCOMPLETE bei Überschneidung.
    """
    integer(duration_us)
    integer(uncertainty_us)
    if duration_us + uncertainty_us < limit_us:
        return "PASS"
    if duration_us - uncertainty_us >= limit_us:
        return "FAIL"
    return "INCOMPLETE"


def _gap_us(times_us: list[int], end_us: int) -> int:
    """Ermittle die größte Lücke einschließlich beider Fensterränder."""
    require(all(0 <= t <= end_us for t in times_us), "Zeit außerhalb der Aufnahme")
    edges = [0, *sorted(times_us), end_us]
    return max(b - a for a, b in zip(edges, edges[1:], strict=False))


def _capture(rows: list[Row]) -> tuple[int, list[Row]]:
    """Prüfe Anfang, Ende, Uhr und Eingangsreihenfolge einer passiven Aufnahme."""
    require(
        len(rows) >= 3 and rows[0]["kind"] == "start" and rows[-1]["kind"] == "end",
        "Aufnahme ohne vollständige Zeitklammer",
    )
    require(
        rows[0]["clock"] == "monotonic" and rows[-1]["complete"] is True,
        "Uhr fehlt oder Aufnahme abgebrochen",
    )
    times = [integer(row["t_us"]) for row in rows]
    require(times[0] == 0 and times == sorted(times), "Ungültige Zeitfolge")
    require(not any(row["kind"] in {"start", "end"} for row in rows[1:-1]), "Gemischte Läufe")
    return times[-1], rows[1:-1]


def battery_summary(rows: list[Row]) -> str:
    """Berichte die INA260-Messwerte unabhängig von der Ladezustandsschätzung des Dashboards."""
    end_us, data = _capture(rows)
    require(
        rows[0]["condition"] == "battery" and all(row["kind"] == "battery" for row in data),
        "Falscher Messkanal für den INA260",
    )
    voltage_v = [number(row["voltage_v"]) for row in data]
    current_a = [number(row["current_a"]) for row in data]
    gap_us = _gap_us([row["t_us"] for row in data], end_us)
    return (
        f"INA260 über /battery · {len(data)} Werte, {min(voltage_v):.3f} bis {max(voltage_v):.3f} V, "
        f"{min(current_a):.3f} bis {max(current_a):.3f} A, größte Lücke {gap_us} µs"
    )


def power_summary(rows: list[Row]) -> str:
    """Beschreibe zeitgleiche Spannungspaare ohne einen neuen Grenzwert zu setzen.

    Args:
        rows: Gleichzeitige Messungen an Netzteil und Fahrzeugeingang bei Last.

    Returns:
        Niedrigste Eingangsspannung, größte Spannungsdifferenz und Spitzenstrom.

    Raises:
        ValueError: Bei fehlenden, unplausiblen oder ungeordneten Wertepaaren.
    """
    times_us = [integer(row["t_us"]) for row in rows]
    require(
        bool(rows) and times_us == sorted(set(times_us)), "Zeitachse fehlt oder ist uneindeutig"
    )
    supply_v = [number(row["supply_voltage_v"]) for row in rows]
    vehicle_v = [number(row["vehicle_voltage_v"]) for row in rows]
    current_a = [number(row["supply_current_a"]) for row in rows]
    require(min(supply_v + vehicle_v + current_a) >= 0, "Messwert außerhalb des Messbereichs")
    drops_v = [a - b for a, b in zip(supply_v, vehicle_v, strict=True)]
    return (
        f"{len(rows)} Messpaare, Fahrzeug min. {min(vehicle_v):.3f} V, "
        f"Netzteil minus Fahrzeug max. {max(drops_v):.3f} V, Strom max. {max(current_a):.3f} A"
    )


def _motion(rows: list[Row]) -> Finding:
    """Prüfe die Radodometrie über das ganze Standfenster.

    Args:
        rows: Messungen der Längsgeschwindigkeit und Gierrate aus /odom.

    Returns:
        FAIL bei Bewegung, INCOMPLETE bei fehlender oder veralteter Messung.
    """
    if not rows:
        return Finding("INCOMPLETE", "keine Odometrie")
    try:
        if any(_twist(row) != (0, 0) for row in rows):
            return verdict(False, "Bewegung in /odom")
        stamps_ns = [integer(row["stamp_ns"]) for row in rows]
        gap_us = _gap_us([row["t_us"] for row in rows], DURATION_US)
        # Empfangszeiten allein würden wiederholt zugestellte alte Nullen akzeptieren.
        require(
            stamps_ns[0] > 0
            and all(
                0 < second - first <= MAX_GAP_US * 1000
                for first, second in zip(stamps_ns, stamps_ns[1:], strict=False)
            ),
            "fehlende, wiederholte oder lückenhafte Odometrie-Zeitmarken",
        )
    except (ValueError, KeyError) as error:
        return Finding("INCOMPLETE", f"Odometrie unbrauchbar ({error})")
    status = "PASS" if gap_us <= MAX_GAP_US else "INCOMPLETE"
    return Finding(status, f"{len(rows)} Odometriewerte null, größte Lücke {gap_us} µs")


def ground(rows: list[Row]) -> Finding:
    """Trenne bei T-05 Fehlalarme, Sollwerte und gemessene Bewegung.

    Args:
        rows: Passive Aufnahme mit Bodenkontakt, relativ zum gemeinsamen Start.

    Returns:
        Gemeinsames Urteil mit getrennten Befunden über die ersten 600 Sekunden.

    Raises:
        ValueError: Bei falschem Aufbau, Abbruch oder unlesbaren Messwerten.
    """
    end_us, data = _capture(rows)
    require(
        end_us >= DURATION_US and rows[0]["condition"] == "ground", "Keine 600 s mit Bodenkontakt"
    )
    window = [row for row in data if row["t_us"] < DURATION_US]
    samples = [row for row in window if row["kind"] == "cliff"]
    require(all(type(row["active"]) is bool for row in samples), "Ungültiger Kantenzustand")
    alarms = sum(row["active"] for row in samples)
    gap_us = _gap_us([row["t_us"] for row in samples], DURATION_US)
    commands = [_twist(row) for row in window if row["kind"] == "cmd"]
    moving = sum(command != (0, 0) for command in commands)
    motion = _motion([row for row in window if row["kind"] == "odom"])
    status = combine(
        [
            "FAIL" if alarms or moving else "PASS",
            "PASS" if gap_us <= MAX_GAP_US else "INCOMPLETE",
            motion.status,
        ]
    )
    return Finding(
        status,
        f"{alarms} Fehlalarme bei {len(samples)} Meldungen, größte Lücke {gap_us} µs. "
        f"Befehle {len(commands)}, davon {moving} Bewegungsvorgaben. {motion.detail}.",
    )


def _twist(row: Row) -> tuple[float, float]:
    """Lies beide Komponenten einer Fahrvorgabe."""
    return number(row["velocity_x_mps"]), number(row["yaw_rate_radps"])


def cliff_stop(rows: list[Row]) -> Finding:
    """Messe T-07 vom ersten Zustandswechsel bis zum ersten vollständigen Nullbefehl."""
    _, data = _capture(rows)
    require(rows[0]["condition"] == "edge", "Kantenversuch fehlt")
    state = None
    moving_since_us: int | None = None
    started_us: int | None = None
    stopped_us: int | None = None
    for row in data:
        if row["kind"] == "cliff":
            active = row["active"]
            require(type(active) is bool, "Ungültiger Kantenwert")
            if active and state is not True:
                require(
                    state is False
                    and moving_since_us is not None
                    and row["t_us"] - moving_since_us <= 500_000
                    and started_us is None,
                    "Übergang nicht eindeutig",
                )
                started_us = row["t_us"]
            if not active and state is True:
                require(stopped_us is not None, "Kante vor der Nullmeldung zurückgenommen")
            state = active
        elif row["kind"] == "cmd":
            is_zero = _twist(row) == (0, 0)
            if started_us is None:
                moving_since_us = None if is_zero else row["t_us"]
            elif state and is_zero and stopped_us is None:
                stopped_us = row["t_us"]
            elif state and not is_zero and stopped_us is not None:
                return verdict(False, "Fahrtvorgabe bei weiter anstehender Kante")
    require(state is False, "Rückkehr zur freien Fläche fehlt")
    if started_us is None or stopped_us is None:
        raise ValueError("Auslöser oder erster Nullbefehl fehlt")
    delay_us = stopped_us - started_us
    return Finding(
        interval_status(delay_us, integer(rows[0]["uncertainty_us"]), 50_000),
        f"Erste Null nach {delay_us} µs, U = {rows[0]['uncertainty_us']} µs",
    )


def direct_stop(rows: list[Row]) -> Finding:
    """Trenne die Sperrentscheidung von den beiden PWM-Ausgängen.

    Args:
        rows: Kantenversuche auf jeweils einer gemeinsamen Analysatoruhr.

    Returns:
        Urteil zur Sperrfrist und gesonderte Pinzeiten für beide Motoren.
    """
    require(bool(rows), "Direktmessung fehlt")
    states = []
    details = []
    for row in rows:
        require(
            row["endpoint"] == "drive_inhibit"
            and row["trigger"] == "first_positive_0x120_end"
            and row["ros_active"] is False
            and row["clock"] == "analyzer",
            "Falsche Messpunkte, Uhr oder ROS aktiv",
        )
        resolution_us = integer(row["resolution_us"])
        uncertainty_us = integer(row["uncertainty_us"])
        require(
            0 < resolution_us <= 1000 and uncertainty_us >= resolution_us,
            "Auflösung oder U unzureichend",
        )
        sensor_us = integer(row["sensor_us"])
        bus_us = integer(row["frame_end_us"])
        inhibit_us = integer(row["inhibit_us"])
        require(sensor_us <= bus_us <= inhibit_us, "Unplausible Messreihenfolge")
        require(row["enabled_before"] is True, "Keine belegte Ausgangsfreigabe")
        status = interval_status(inhibit_us - bus_us, uncertainty_us, 20_000)
        require(type(row["both_inhibited"]) is bool, "Zustand der Sperre unbekannt")
        states.append(status if row["both_inhibited"] else "FAIL")
        details.append(
            f"Sensor bis Bus {bus_us - sensor_us} µs, Sperre {inhibit_us - bus_us} ± {uncertainty_us} µs"
        )
        # Eine fehlende Pinspur darf einen belegten Fristverstoß nicht verdecken.
        for side, label in (("left", "links"), ("right", "rechts")):
            pin_us = row.get(f"pwm_{side}_zero_us")
            if type(pin_us) is int and pin_us >= inhibit_us:
                details.append(f"PWM {label} nach Sperre {pin_us - inhibit_us} µs")
            else:
                states.append("INCOMPLETE")
                details.append(f"PWM {label} unbelegt")

    return Finding(combine(states), " / ".join(details))


def bus_spacing(rows: list[Row], nodes: dict[int, str], bound_us: int | None) -> Finding:
    """Prüfe den Senderwechsel am Bus unabhängig von der SPI-Empfangsfolge.

    Args:
        rows: Aufeinanderfolgende Rahmenanfänge auf einer Analysatoruhr.
        nodes: Zuordnung der DBC-Kennungen zu den beiden Sendern.
        bound_us: Vor der Hauptmessung vereinbarter größter Abstand für den Lastfall.

    Returns:
        Beleg der zeitlichen Nähe oder offener Befund bei unbekannter Abdeckung.
    """
    header = rows[0]
    require(header["clock"] == "analyzer" and header["point"] == "sof", "Busmesspunkt fehlt")
    resolution_us = integer(header["resolution_us"])
    uncertainty_us = integer(header["uncertainty_us"])
    require(0 < resolution_us <= uncertainty_us, "Auflösung oder Unsicherheit fehlt")
    duration_us = integer(header["duration_us"])
    previous_node = None
    previous_us = -1
    gaps_us = []
    for index, frame in enumerate(rows[1:]):
        node = nodes[integer(frame["frame_id"])]
        start_us = integer(frame["t_us"])
        require(
            integer(frame["seq"]) == index and previous_us < start_us < duration_us,
            "Busfolge unvollständig oder außerhalb des Messfensters",
        )
        if previous_node is not None and previous_node != node:
            gaps_us.append(start_us - previous_us)
        previous_node, previous_us = node, start_us
    require(bool(gaps_us), "Kein Wechsel zwischen Drive und Sensor am Bus")
    gap_us = min(gaps_us)
    detail = f"Busabstand {gap_us} ± {uncertainty_us} µs"
    if type(bound_us) is not int or not 0 < bound_us < DURATION_US:
        return Finding("INCOMPLETE", detail + ", Grenze nach Vorprobe festlegen")
    # Ein größerer Abstand lässt die Prüflast offen, unabhängig vom Frameverlust.
    status = "PASS" if gap_us + uncertainty_us <= bound_us else "INCOMPLETE"
    return Finding(status, f"{detail}, vereinbart ≤ {bound_us} µs")


def _source(rows: list[Row], kind: str) -> Row:
    """Suche die letzte wirksame Vorgabe einer der beiden Quellen."""
    values = [row for row in rows if row["kind"] == kind]
    require(bool(values) and _twist(values[-1]) != (0, 0), f"Wirksamer Eingang {kind} fehlt")
    return values[-1]


def _continuous_output(last_manual: Row, first_stop: Row) -> bool:
    """Belege das Ausbleiben einer Ausgabe nach Nav2 über benachbarte Publikationen.

    Args:
        last_manual: Letzte beobachtete manuelle Ausgabe vor der Nav2-Vorgabe.
        first_stop: Erster Nullbefehl nach der Kante.

    Returns:
        True bei derselben beobachteten Publisher-ID und lückenloser Sequenz.
    """
    gid = last_manual.get("publisher_gid")
    previous = last_manual.get("publication_seq")
    following = first_stop.get("publication_seq")
    return (
        isinstance(gid, str)
        and len(gid) == 32
        and all(digit in "0123456789abcdef" for digit in gid)
        and gid != "0" * 32
        and gid == first_stop.get("publisher_gid")
        and type(previous) is int
        and type(following) is int
        and previous > 0
        and following == previous + 1
    )


def _conflict(before: list[Row], during: list[Row], uncertainty_us: int) -> str:
    """Prüfe IT-18 vom manuellen Eingriff bis zur Sperre gemäß AP02.

    Args:
        before: Freie Phase unmittelbar vor der Kante.
        during: Gesperrte Phase bis zur Rückkehr auf freie Fläche.
        uncertainty_us: Unsicherheit einer Zeitdifferenz in Mikrosekunden.

    Returns:
        PASS bei wirksamer Handführung oder belegter Nav2-Unterdrückung und Stopp.
    """
    manual = _source(before, "joystick")
    nav = _source(before, "navigation")
    edge_us = during[0]["t_us"]
    require(
        _twist(manual) != _twist(nav) and edge_us - min(manual["t_us"], nav["t_us"]) <= 500_000,
        "Kein frischer Konflikt zwischen Joystick und Nav2",
    )
    last: Row | None = None
    current: Row | None = None
    for row in before:
        if row["kind"] == "joystick":
            current = row
            last = None
        elif row["kind"] == "cmd" and current is not None:
            if row["t_us"] - current["t_us"] <= uncertainty_us:
                return "INCOMPLETE"
            if _twist(row) != _twist(current):
                return "FAIL"
            last = row
    stopped = [row for row in during if row["kind"] == "cmd"]
    if any(_twist(row) != (0, 0) for row in stopped):
        return "FAIL"

    for kind in ("joystick", "navigation"):
        _source(during, kind)
    if last is None or not stopped:
        return "INCOMPLETE"
    if (
        min(
            last["t_us"] - manual["t_us"],
            edge_us - max(last["t_us"], nav["t_us"]),
            stopped[0]["t_us"] - edge_us,
            abs(last["t_us"] - nav["t_us"]),
        )
        <= uncertainty_us
    ):
        return "INCOMPLETE"
    # AP02 quittiert einen unterdrückten Nav2-Befehl nicht mit einem neuen Twist.
    if last["t_us"] > nav["t_us"] or _continuous_output(last, stopped[0]):
        return "PASS"
    return "INCOMPLETE"


def priority(rows: list[Row]) -> Finding:
    """Prüfe IT-18 direkt aus der ROS-Aufnahme mit 100 getrennten Kantenphasen.

    Args:
        rows: Zeitlich geordnete Kantenwechsel, Vorgaben, Ausgaben und Graphabfragen.

    Returns:
        Zahl der bestandenen, fehlerhaften und unbelegten Vorrangfälle.

    Raises:
        ValueError: Bei unvollständiger Abdeckung oder fehlender Gegenprobe.
    """
    end_us, data = _capture(rows)
    require(rows[0]["condition"] == "priority", "Keine Vorrangprüfung")
    graph = [row for row in data if row["kind"] == "publishers"]
    require(
        bool(graph) and _gap_us([r["t_us"] for r in graph], end_us) <= 1_000_000,
        "Graphabfrage fehlt oder ist lückenhaft",
    )
    if any(row["names"] != PUBLISHER for row in graph) or any(
        row["publisher_names"] != PUBLISHER for row in data if "publisher_names" in row
    ):
        return verdict(False, "Abweichende Publisher auf /cmd_vel")
    edges = [i for i, row in enumerate(data) if row["kind"] == "cliff"]
    require(bool(edges) and data[edges[0]]["active"] is False, "Freie Fläche vor Versuch fehlt")
    transitions = []
    active = False
    for index in edges:
        state = data[index]["active"]
        require(type(state) is bool, "Ungültiger Kantenzustand")
        if state != active:
            transitions.append(index)
            active = state
    require(len(transitions) == 200, "100 abgeschlossene Kantenwechsel erforderlich")
    previous = edges[0]
    states: list[str] = []
    uncertainty_us = integer(rows[0]["uncertainty_us"])
    for start, stop in zip(transitions[::2], transitions[1::2], strict=True):
        try:
            state = _conflict(data[previous:start], data[start:stop], uncertainty_us)
        except (ValueError, KeyError):
            state = "INCOMPLETE"
        states.append(state)
        previous = stop
    return Finding(
        combine(states),
        f"{states.count('PASS')}/100 Vorrangfälle bestanden, "
        f"{states.count('FAIL')} fehlerhaft, {states.count('INCOMPLETE')} unbelegt",
    )


def _pairs(rows: list[Row], expected: int) -> dict[int, int]:
    """Ordne jede Sequenz genau einer gültigen Beobachtung im Lastfenster zu."""
    pairs = {integer(row["seq"]): integer(row["t_us"]) for row in rows}
    require(
        len(rows) == expected and set(pairs) == set(range(expected)),
        f"Erwartet {expected} eindeutige Beobachtungen, erhalten {len(rows)}, IDs {len(pairs)}",
    )
    return pairs


def _check_targets(groups: dict[str, list[Row]]) -> None:
    """Prüfe nach eindeutiger Paarbildung den Endpunkt und beide Sollwertkomponenten."""
    require(
        all(row["endpoint"] == "/cmd_vel" for row in groups["cmd_rx"]),
        "Falscher Ausgang für die Befehlslatenz",
    )
    for kind, keys in (
        ("cmd", ("velocity_x_mps", "yaw_rate_radps")),
        ("servo", ("pan_deg", "tilt_deg")),
    ):
        sent = {row["seq"]: tuple(number(row[key]) for key in keys) for row in groups[kind + "_tx"]}
        for row in groups[kind + "_rx"]:
            target = sent[row["seq"]]
            require(
                target == tuple(number(row[key]) for key in keys),
                f"Abweichender Sollwert bei {kind} {row['seq']}",
            )
            require(kind != "cmd" or target != (0, 0), "Keine wirksame Fahrtvorgabe")


def controls(rows: list[Row], owner: str, uncertainty_us: int = 0) -> Finding:
    """Prüfe die IT-09-Lastspur mit Zeitstempeln auf derselben relativen Pi-Uhr.

    Args:
        rows: Heartbeats, WebSocket-Aufträge, Twist-Antworten und Servoempfang der ECU.
        owner: Ausschließlich die aktive Steuersitzung aus dem Laufprotokoll.
        uncertainty_us: Konservative Unsicherheit der Latenz, null für exakte Testwerte.

    Returns:
        Maximum der Befehlslatenz, Heartbeat-Anzahl, größte Lücke und Servoempfang.

    Raises:
        ValueError: Bei unvollständiger Einzelzuordnung oder falschen Messpunkten.
    """
    groups: dict[str, list[Row]] = defaultdict(list)
    for row in rows:
        require(integer(row["t_us"]) < DURATION_US, "Außerhalb des 600-s-Fensters")
        kind = row["kind"]
        require(
            kind in {"heartbeat", "cmd_tx", "cmd_rx", "servo_tx", "servo_rx"},
            "Unbekannter Messpunkt",
        )
        if kind == "heartbeat" and row["session"] != owner:
            continue
        if kind in {"cmd_tx", "servo_tx"}:
            require(row["session"] == owner, "Fremde Steuersitzung")
        groups[kind].append(row)
    beats = {row["t_us"] for row in groups["heartbeat"]}
    gap_us = _gap_us(list(beats), DURATION_US)
    sent = _pairs(groups["cmd_tx"], 100)
    replies = _pairs(groups["cmd_rx"], 100)
    delays_us = [replies[i] - start for i, start in sent.items()]
    require(min(delays_us) >= 0, "Antwort vor WebSocket-Versand")
    requested = _pairs(groups["servo_tx"], SERVO_COUNT)
    arrivals = _pairs(groups["servo_rx"], SERVO_COUNT)
    require(
        all(row["endpoint"] == "sensor_ecu" for row in groups["servo_rx"]),
        "Nur der Empfang am Sensorsteuergerät zählt",
    )
    _check_targets(groups)
    require(all(arrivals[i] >= t for i, t in requested.items()), "Servoempfang vor Versand")
    cadence = all(t // 100_000 == i for i, t in requested.items())
    reception = [arrivals[i] for i in range(SERVO_COUNT)]
    ordered = all(a < b for a, b in zip(reception, reception[1:], strict=False))
    passed = (
        max(delays_us) < 300_000
        and len(beats) >= 3000
        and gap_us <= 500_000
        and cadence
        and ordered
    )
    if passed and max(delays_us) + integer(uncertainty_us) >= 300_000:
        return Finding(
            "INCOMPLETE", f"Maximum {max(delays_us)} ± {uncertainty_us} µs berührt die Grenze"
        )
    if passed and any(t // 1_000_000 != index // 10 for index, t in enumerate(reception)):
        return Finding("INCOMPLETE", "Abweichung von zehn Servoempfängen je Sekunde, Takt prüfen")
    return verdict(
        passed,
        f"Maximum {max(delays_us)} ± {uncertainty_us} µs, {len(beats)} Heartbeats, Lücke {gap_us} µs, "
        f"{len(arrivals)} Servoempfänge, größte Lücke {_gap_us(reception, DURATION_US)} µs, Takt und Reihenfolge {'korrekt' if cadence and ordered else 'abweichend'}",
    )


def deadman(rows: list[Row]) -> Finding:
    """Bewerte Totmannversuche getrennt vom durchgängigen Heartbeat der Volllastspur."""
    require(
        {row["case"] for row in rows} >= {"silent", "viewer", "disconnect"},
        "Ausfallversuche fehlen",
    )
    delays_us = []
    for row in rows:
        require(
            row["moving_before"] is True
            and row["load_active"] is True
            and row["zero_topic"] == "/cmd_vel",
            "Vorlauf, Last oder Nullbefehl nicht belegt",
        )
        last_owner_us = max(integer(row["heartbeat_us"]), integer(row["command_us"]))
        if row["case"] == "viewer":
            require(
                last_owner_us < integer(row["viewer_us"]) < integer(row["zero_us"]),
                "Lebenszeichen der Fremdsitzung fehlt",
            )
        delay_us = integer(row["zero_us"]) - last_owner_us
        require(delay_us >= 0, "Nullbefehl vor letzter Aktivität")
        delays_us.append(delay_us)
    return verdict(max(delays_us) < 500_000, f"{len(rows)} Ausfälle, Maximum {max(delays_us)} µs")


def load_profile(rows: list[Row], profile: str) -> Finding:
    """Prüfe, ob die belegte Last im selben 600-s-Fenster durchgehend anlag."""
    require(
        len(rows) == 600 and {integer(r["second"]) for r in rows} == set(range(600)),
        "Lastnachweis muss jede Sekunde abdecken",
    )
    require(profile in ("A1", "A2"), "Unbekanntes Profil")
    for row in rows:
        require(
            row["detection"] is (profile == "A2") and row["stack"] is True,
            f"Falsches Lastprofil in Sekunde {row['second']}",
        )
        if profile == "A2":
            require(
                all(row[key] is True for key in ("mjpeg", "overlay", "gemini", "operator")),
                f"Kombinierte Last fehlt in Sekunde {row['second']}",
            )
    return verdict(True, f"{profile} über 600 zusammenhängende Sekunden belegt")


def health(rows: list[Row], frame_ids: set[int], deadline_us: int) -> Finding:
    """Prüfe /can/health und beobachtete Ausfälle mit externen Markern.

    Args:
        rows: Chronologische Gesundheitsmeldungen und unabhängige Ausfallmarken.
        frame_ids: Periodische Kennungen des geprüften Firmwareprofils.
        deadline_us: Vor der Messung vereinbarte Frist bis zur Meldung.

    Returns:
        Empfangslücken, Ausfall- und Wiederkehrprüfung beider Knoten.
    """
    end_us, data = _capture(rows)
    require(rows[0]["condition"] == "health", "Diagnosespur fehlt")
    require(integer(deadline_us) > 0, "Ausfallfrist nicht bestätigt")
    ids = {f"0x{i:03X}" for i in frame_ids}
    marks = [row for row in data if row["kind"] == "marker"]
    messages = [row for row in data if row["kind"] == "health"]
    require(
        [mark["lost"] for mark in marks]
        == [[], ["sensor"], [], ["drive"], [], ["drive", "sensor"], []],
        "Einzelausfälle, gemeinsamer Ausfall oder Rückkehr fehlen",
    )
    for row in messages:
        report = row["report"]
        ages = report["frame_age_ms"]
        require(
            set(ages) == ids and all(number(value) >= 0 for value in ages.values()),
            "Empfangsalter unvollständig",
        )
        require(
            report["bus_state"] in {"NO_ERROR_OBSERVED", "ERROR_OBSERVED", "BUS_OFF", "RESTARTED"}
            and report["error_filter"] is True
            and report["reader_failed"] is False
            and report["passive"] is True
            and integer(report["queue_drops"]) == 0,
            "Passive Diagnose oder Fehlerfilter nicht belegbar",
        )
    delays = []
    for mark, stop_us in zip(marks, [r["t_us"] for r in marks[1:]] + [end_us], strict=True):
        expected = {
            name: "ECU_LOST" if name in mark["lost"] else "OK" for name in ("drive", "sensor")
        }
        start_us = mark["t_us"]
        require(stop_us - start_us >= deadline_us, "Beobachtungszeit nach Marker zu kurz")
        segment = [r for r in messages if start_us <= r["t_us"] < stop_us]
        hits = [r for r in segment if r["report"]["heartbeat"] == expected]
        if not hits:
            return verdict(False, f"Zielzustand {expected} nicht gemeldet")
        if any(
            r["report"]["heartbeat"] != expected for r in segment if r["t_us"] >= hits[0]["t_us"]
        ):
            return verdict(False, "Instabiler ECU-Zustand")
        if mark["lost"]:
            delays.append(hits[0]["t_us"] - start_us)
    gap_us = _gap_us([r["t_us"] for r in messages], end_us)
    return verdict(
        gap_us <= 1_000_000 and max(delays) <= deadline_us,
        f"Größte Diagnoselücke {gap_us} µs, maximale Meldezeit {max(delays)} µs",
    )
