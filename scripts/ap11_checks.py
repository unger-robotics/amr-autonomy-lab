"""Werte virtuelle Versuchsreihen für K7 bis K9c mit expliziten Zeit- und Raumbezügen aus."""

import math
from collections import Counter
from collections.abc import Sequence
from statistics import mean

import ap11_lab as lab
from ap08_checks import Finding, Row, integer, number, require, verdict
from ap10_routes import square_geometry

ASSOCIATION_MM = 50
CLEARANCE_MM = 300


def _xy(value: list[float]) -> tuple[float, float]:
    """Verlange zwei endliche Koordinaten in Millimetern."""
    require(isinstance(value, list) and len(value) == 2, "Zweidimensionale Position fehlt")
    return number(value[0]), number(value[1])


def _p95(values: Sequence[float]) -> float:
    """Bestimme das empirische 95-Prozent-Quantil mit aufgerundetem Rang."""
    require(len(values) >= 20, "Weniger als 20 Paare")
    return sorted(values)[(95 * len(values) - 1) // 100]


def _timestamps(rows: list[Row], key: str) -> list[int]:
    """Verlange eine streng aufsteigende Zeitfolge auf einer Uhr."""
    stamps = [integer(row[key]) for row in rows]
    require(
        len(stamps) >= 2 and stamps == sorted(set(stamps)), "Zeitmarken nicht eindeutig geordnet"
    )
    return stamps


def _cadence(rows: list[Row], key: str, period_us: int) -> bool:
    """Prüfe auch innere Lücken der einzelnen Zeitfolge."""
    stamps = _timestamps(rows, key)
    return all(b - a <= period_us for a, b in zip(stamps, stamps[1:], strict=False))


def radar(data: Row) -> Finding:
    """Prüfe T-12 mit Schalter, Objektliste, Taktrate und CAN-Abgrenzung.

    Args:
        data: Schaltprobe und 100 Objektlisten im Radarrahmen, Positionen in mm.

    Returns:
        Befund zu SA-13 und dem simulierten Rohdatenzähler nach SA-18.

    Raises:
        ValueError: Die Serie ist unvollständig oder ihre Zeitmarken sind unbrauchbar.
    """
    rows = data["frames"]
    require(len(rows) == 100, "100 Simulatorausgaben erforderlich")
    ok = (
        data["topic"] == "/radar/targets"
        and data["parent"] == "base_link"
        and data["frame"] == "radar_link"
        and data["clock"] == lab.CLOCK
        and data["disabled_frames"] == []
        and integer(data["can_raw_frames"]) == 0
        and _cadence(rows, "sensor_us", 100000)
    )
    for i, row in enumerate(rows):
        if integer(row["cycle"]) != i or len(row["targets"]) != 2:
            return verdict(False, "Fehlender Zyklus oder falsche Objektzahl")
        rack, cart = row["targets"]
        speed_mmps = number(data["speed_mmps"])
        elapsed_us = integer(row["sensor_us"]) - integer(rows[0]["sensor_us"])
        ok = ok and (
            rack["object_id"] == "rack"
            and cart["object_id"] == "cart"
            and _xy(rack["xy_mm"]) == (2000, 0)
            and _xy(rack["velocity_mmps"]) == (0, 0)
            and _xy(cart["velocity_mmps"]) == (0, speed_mmps)
            and _xy(cart["xy_mm"]) == (1500, -1500 + speed_mmps * elapsed_us / 1000000)
        )
    return verdict(ok, "100 simulierte Objektlisten, Takt, Abschaltung und Rohdatenzähler")


def chain(rows: list[Row]) -> Finding:
    """Prüfe SA-22 und die vorgeschlagene Ereignisfrist für FA-31 je Zyklus.

    Args:
        rows: Ereignisse mit einer Sensorzeit und je einem Abschluss pro Stufe.

    Returns:
        Maximale Stufenlaufzeiten und größte Dauer bis zur automatisierten Vorgabe.
    """
    require(len(rows) == 100, "Unvollständige Kette")
    previous_us = -1
    totals_us = []
    waiting = 0
    maxima_us = dict.fromkeys(lab.STAGES, 0)
    for cycle, row in enumerate(rows):
        start_us = integer(row["sensor_us"])
        require(
            start_us > previous_us
            and integer(row["cycle"]) == cycle
            and row["source"] == "radar_sim",
            "Ungültiger Ereignisschlüssel",
        )
        previous_us = start_us
        _, lateral_mm = _xy(row["cart"]["xy_mm"])
        _, speed_mmps = _xy(row["cart"]["velocity_mmps"])
        lookahead_s = 1
        blocked = abs(lateral_mm + speed_mmps * lookahead_s) <= 300
        expected = ("wait", 0) if blocked else ("proceed", 150)
        if (row["maneuver"], integer(row["command_mmps"])) != expected:
            return verdict(False, f"Falsche Reaktion auf die Querung in Zyklus {cycle}")
        waiting += blocked
        cursor_us = start_us
        for index, (stage, name) in enumerate(zip(row["stages"], lab.STAGES, strict=True)):
            if not (
                stage["name"] == name
                and stage["input"] == lab.TOPICS[index]
                and stage["output"] == lab.TOPICS[index + 1]
                and integer(stage["cycle"]) == cycle
                and stage["source"] == row["source"]
                and integer(stage["sensor_us"]) == start_us
            ):
                return verdict(False, f"Vertragsbruch in {name}, Ereignis {cycle}")
            done_us = integer(stage["done_us"])
            require(done_us >= cursor_us, "Stufenzeit rückläufig")
            maxima_us[name] = max(maxima_us[name], done_us - cursor_us)
            cursor_us = done_us
        totals_us.append(cursor_us - start_us)
    return verdict(
        0 < waiting < len(rows) and max(totals_us) < 100000,
        f"{waiting} Wartezyklen, Maximum {max(totals_us)} µs, Vorschlag. Stufenmaxima in µs {maxima_us}",
    )


def _skew_us(row: Row) -> int:
    """Prüfe die gesamte Zeitspanne bereits verfügbarer Messungen aus FA-18."""
    stamps = row["stamps_us"]
    require(
        set(stamps) == {"lidar", "ultrasound", "camera", "radar_sim"}, "Quellensatz unvollständig"
    )
    times = [integer(t) for t in stamps.values()]
    require(max(times) <= integer(row["observed_us"]), "Messung aus der Zukunft")
    require(stamps["lidar"] == row["observed_us"], "Falscher LiDAR-Bezugszyklus")
    return max(times) - min(times)


def perception(rows: list[Row]) -> Finding:
    """Bewerte je Bild ein vorgegebenes statisches Referenzziel und alle übrigen Meldungen.

    Args:
        rows: 100 LiDAR-Zyklen mit Quellzeiten in µs und Detektionen in mm.

    Returns:
        Größte Zeitspanne, Trefferzahl und Falschalarme nach Eins-zu-eins-Zuordnung.

    Raises:
        ValueError: Ein Bild oder eine kausal zuordenbare Quellzeit fehlt.
    """
    require(len(rows) == 100, "Genau 100 Bilder erforderlich")
    _timestamps(rows, "observed_us")
    hits = false_alarms = 0
    for i, row in enumerate(rows):
        require(integer(row["cycle"]) == i, "Bild fehlt oder doppelt")
        objects = row["objects"]
        match = any(
            obj["class"] == "static"
            and integer(obj["extent_mm"]) == 100
            and math.dist(_xy(obj["xy_mm"]), (2000, 0)) <= ASSOCIATION_MM
            for obj in objects
        )
        hits += int(match)
        false_alarms += len(objects) - int(match)
    skew_us = max(map(_skew_us, rows))
    return verdict(
        skew_us <= 50000 and hits >= 95 and false_alarms <= 1,
        f"Versatz {skew_us} µs, {hits}/100 Treffer, {false_alarms} Falschalarme (FA-32 Vorschlag)",
    )


def _same_object(track: Row, reference_mm: tuple[float, float]) -> bool:
    """Kontrolliere räumliche Zuordnung und die globale Kennung beider Beobachtungen."""
    key = track["track_id"]
    return (
        isinstance(key, str)
        and bool(key.strip())
        and key == track["lidar_id"] == track["radar_id"]
        and math.dist(_xy(track["lidar_mm"]), reference_mm) <= ASSOCIATION_MM
        and math.dist(_xy(track["radar_mm"]), reference_mm) <= ASSOCIATION_MM
        and math.dist(_xy(track["lidar_mm"]), _xy(track["radar_mm"])) <= ASSOCIATION_MM
    )


def environment(data: Row) -> Finding:
    """Prüfe IT-12 auf fünf Sekunden, einschließlich fehlender und zusammengelegter Spuren.

    Args:
        data: Versionierte Liste mit stationärem und querendem Ziel in mm.

    Returns:
        Häufigste Kennung je Spur als Anteil aller Zyklen und Anzahl zugeordneter Paare.

    Raises:
        ValueError: Das Zeitfenster, die Quellzeiten oder die Zyklusfolge sind unvollständig.
    """
    rows = data["frames"]
    require(
        len(rows) >= 26 and rows[-1]["observed_us"] - rows[0]["observed_us"] == 5000000,
        "Fünfsekundenfenster unvollständig",
    )
    valid = (
        _cadence(rows, "observed_us", 200000)
        and data["topic"] == "/environment/objects"
        and integer(data["version"]) == 1
    )
    tracks = {"stationary": Counter[str](), "moving": Counter[str]()}
    fused = 0
    for i, row in enumerate(rows):
        require(integer(row["cycle"]) == i, "Unklare Zyklusfolge")
        identifiers = set()
        for name, counter in tracks.items():
            track = row[name]
            if track is None:
                continue
            elapsed_s = (integer(row["observed_us"]) - rows[0]["observed_us"]) / 1000000
            reference_mm = (2000, 0) if name == "stationary" else (1500, -750 + 300 * elapsed_s)
            if not _same_object(track, reference_mm) or track["track_id"] in identifiers:
                return verdict(False, f"Ungültige Objektzuordnung bei Zyklus {i}")
            identifiers.add(track["track_id"])
            counter[track["track_id"]] += 1
            fused += 1
    stable = [max(counter.values(), default=0) for counter in tracks.values()]
    skew_us = max(map(_skew_us, rows))
    return verdict(
        valid and skew_us <= 50000 and min(stable) * 10 >= 9 * len(rows),
        f"Statisch {stable[0]}/{len(rows)}, bewegt {stable[1]}/{len(rows)}, Versatz {skew_us} µs, "
        f"{fused} Zuordnungen mit simuliertem Radar",
    )


def prediction(rows: list[Row]) -> Finding:
    """Vergleiche bei IT-15 die Einsekundenprognose mit der vorgegebenen unabhängigen Sollbahn.

    Args:
        rows: Unterschiedliche Prognosezeitpunkte und vorgegebene Wagenpositionen in mm.

    Returns:
        Mittelwert und empirischer p95 des euklidischen Fehlers nach einer Sekunde.

    Raises:
        ValueError: Die Stichprobe ist zu klein oder die Referenz ist zeitlich oder örtlich falsch.
    """
    require(len(rows) >= 30, "Weniger als 30 Prognosen")
    errors_mm = []
    last_us = -1
    for row in rows:
        stamp_us = integer(row["stamp_us"])
        require(
            stamp_us > last_us
            and row["reference_source"] == "scripted_cart"
            and integer(row["forecast_us"]) == integer(row["reference_us"]) == stamp_us + 1000000,
            "Falscher Prognose- oder Referenzzeitpunkt",
        )
        last_us = stamp_us
        horizon_us = integer(row["horizon_us"])
        if horizon_us < 2000000 or integer(row["end_us"]) != stamp_us + horizon_us:
            return verdict(False, "Horizont unter 2 s oder Endpunkt abweichend")
        _xy(row["end_mm"])
        reference_mm = _xy(row["reference_mm"])
        require(
            reference_mm == (1500, -750 + 300 * stamp_us / 1000000),
            "Referenz weicht von der Sollbahn ab",
        )
        errors_mm.append(math.dist(_xy(row["prediction_mm"]), reference_mm))
    mean_error_mm = mean(errors_mm)
    p95_mm = _p95(errors_mm)
    return verdict(
        mean_error_mm <= 250 and p95_mm <= 250,
        f"{len(rows)} Prognosen, Mittel {mean_error_mm:g} mm, p95 {p95_mm:g} mm",
    )


def behavior(rows: list[Row]) -> Finding:
    """Prüfe IT-13 gegen die vorab definierte Fallliste und unabhängige Sperrproben.

    Args:
        rows: 100 Szenarien mit Manöver, Zeitmarken in µs und paarweisen Sperrproben.

    Returns:
        Anzahl korrekter Entscheidungen und wirksamer Sperren sowie maximale Umschaltzeit.

    Raises:
        ValueError: Die Fallfolge, der Zeitbezug oder die Gegenprobe ist unbrauchbar.
    """
    require(len(rows) == 100, "100 Entscheidungen und Sperrproben nötig")
    _timestamps(rows, "event_us")
    expected = ("proceed", "follow", "stop", "wait", "detour")
    correct = blocked = 0
    delays_us = []
    for i, row in enumerate(rows):
        require(
            integer(row["case"]) == i and row["inputs"] == lab.situation(i),
            "Situation fehlt oder wurde verändert",
        )
        correct += row["maneuver"] == expected[i % 5]
        start_us = integer(row["event_us"])
        end_us = integer(row["decision_us"])
        require(end_us >= start_us, "Negative Umschaltzeit")
        delays_us.append(end_us - start_us)
        request = (number(row["requested_mps"]), number(row["requested_yaw_rate_radps"]))
        require(
            request != (0, 0) and row["veto"] == ("cliff", "emergency", "battery")[i % 3],
            "Kein definierter Vorrangversuch",
        )
        free = (number(row["free_mps"]), number(row["free_yaw_rate_radps"]))
        protected = (number(row["protected_mps"]), number(row["protected_yaw_rate_radps"]))
        blocked += free == request and protected == (0, 0)
    return verdict(
        correct == blocked == 100 and max(delays_us) <= 200000,
        f"{correct}/100 Wahl, {blocked}/100 Vorrang, max. {max(delays_us)} µs",
    )


def _separation_mm(start: Row, end: Row) -> float:
    """Minimiere im gemeinsamen Zeitintervall den Abstand zweier linear bewegter Punkte."""

    def relative(point: Row) -> tuple[float, float]:
        """Bilde den relativen Ortsvektor am selben Zeitpunkt."""
        x_mm, y_mm = _xy(point["ego_mm"])
        u_mm, v_mm = _xy(point["object_mm"])
        return x_mm - u_mm, y_mm - v_mm

    start_x_mm, start_y_mm = relative(start)
    end_x_mm, end_y_mm = relative(end)
    delta_x_mm, delta_y_mm = end_x_mm - start_x_mm, end_y_mm - start_y_mm
    length_squared_mm2 = delta_x_mm * delta_x_mm + delta_y_mm * delta_y_mm
    # Die Projektion auf die relative Strecke begrenzt das Minimum auf dieses Zeitintervall.
    fraction = (
        0.0
        if length_squared_mm2 == 0
        else max(
            0.0, min(1.0, -(start_x_mm * delta_x_mm + start_y_mm * delta_y_mm) / length_squared_mm2)
        )
    )
    return math.hypot(start_x_mm + fraction * delta_x_mm, start_y_mm + fraction * delta_y_mm)


def _matches_crossing(trial: int, points: list[Row]) -> bool:
    """Prüfe die vorgegebene Wagenbahn unabhängig von der berechneten AMR-Bahn.

    Args:
        trial: Fallnummer von 1 bis 10 im virtuellen Versuch.
        points: Synchrone Stützstellen mit Sensorzeit in µs und Wagenposition in mm.

    Returns:
        True bei vollständiger Querung mit 300 mm/s und dem vorgesehenen Startversatz.
    """
    start_us = integer(points[0]["sensor_us"])
    start_y_mm = -300 + 10 * (trial - 1)
    return len(points) == 21 and all(
        integer(point["sensor_us"]) == start_us + index * 500_000
        and _xy(point["object_mm"]) == (750, start_y_mm + 150 * index)
        for index, point in enumerate(points)
    )


def trajectory(runs: list[Row]) -> Finding:
    """Prüfe IT-14 mit zehn Fahrten, kontinuierlicher Abstandsprüfung und p95 bis zur Planung.

    Args:
        runs: Zehn Läufe mit synchronen Ortswerten in mm und Planungszeiten in µs.

    Returns:
        Zahl kollisionsfreier Ankünfte und p95 der Zeit bis zur Solltrajektorie.

    Raises:
        ValueError: Ein Lauf, ein Zeitpaar oder eine eindeutige zeitliche Reihenfolge fehlt.
    """
    require(
        len(runs) == 10 and {integer(r["trial"]) for r in runs} == set(range(1, 11)),
        "Zehn einzelne Fahrten nötig",
    )
    reached = 0
    mismatched_trials = []
    delays_us = []
    for run in runs:
        points = run["points"]
        require(len(points) >= 2, "Trajektorie unvollständig")
        regular = _cadence(points, "trajectory_us", 500000)
        stamps_us = _timestamps(points, "sensor_us")
        complete = len(points) == 21 and stamps_us[-1] - stamps_us[0] == 10000000
        for point in points:
            delay_us = integer(point["trajectory_us"]) - integer(point["sensor_us"])
            require(delay_us >= 0, "Trajektorie vor der Sensorzeit")
            delays_us.append(delay_us)
        minimum_mm = min(_separation_mm(a, b) for a, b in zip(points, points[1:], strict=False))
        if not _matches_crossing(run["trial"], points):
            mismatched_trials.append(run["trial"])
        reached += (
            regular
            and complete
            and _xy(points[0]["ego_mm"]) == (0, 0)
            and run["chain_active"] is True
            and run["safety_active"] is True
            and number(run["free_mps"]) == 0.15
            and number(run["veto_mps"]) == 0
            and (
                minimum_mm > CLEARANCE_MM
                and _xy(points[-1]["ego_mm"]) == _xy(run["target_mm"]) == (1500, 0)
            )
        )
    # Eine belegte Kollision bleibt auch bei abweichender Querung ein Fehler.
    if mismatched_trials:
        status = "FAIL" if reached < 10 else "INCOMPLETE"
        return Finding(
            status,
            f"{10 - len(mismatched_trials)}/10 Modellfälle passend, abweichende Querungen {mismatched_trials}",
        )
    p95_us = _p95(delays_us)
    return verdict(
        reached == 10 and p95_us <= 200000, f"{reached}/10 Zielanfahrten, p95 {p95_us:g} µs"
    )


def path_error(data: Row) -> Finding:
    """Berechne den mittleren absoluten Positionsfehler und den RMSE getrennt für IT-04.

    Args:
        data: Zeitgleiche Positionspaare der virtuellen Prüfbahn in map.

    Returns:
        Urteil zum Mittelwert nach NFA-11 und ergänzender RMSE, beide in mm.

    Raises:
        ValueError: Bezugssystem, Zeitfolge oder vorgegebene Referenzbahn passen nicht.
    """
    rows = data["pairs"]
    require(data["frame"] == "map", "Bezugssystem fehlt")
    require(
        _timestamps(rows, "stamp_us") == [1000000 + 100000 * i for i in range(20)],
        "Zeitreihe der Prüfbahn unvollständig",
    )
    require(
        all(_xy(row["reference_mm"]) == (15 * i, 0) for i, row in enumerate(rows)),
        "Referenz weicht von der Prüfbahn ab",
    )
    distances_mm = [math.dist(_xy(r["estimate_mm"]), _xy(r["reference_mm"])) for r in rows]
    mean_error_mm = mean(distances_mm)
    rmse_mm = math.sqrt(mean(x * x for x in distances_mm))
    return verdict(
        data["chain_active"] is True and mean_error_mm < 200,
        f"Mittlerer Positionsfehler {mean_error_mm:g} mm, RMSE {rmse_mm:g} mm",
    )


def square(row: Row) -> Finding:
    """Verlange IT-06 mit aktivem Pfad und den vier Originalkriterien von AP04a.

    Args:
        row: Startpose und vier Posen in odom, Position in m und Gierwinkel in rad.

    Returns:
        Gemeinsames Urteil zu den vier Zielen mit aktiver Sicherheitslogik.

    Raises:
        ValueError: Die Posen sind unvollständig oder das Bezugssystem ist falsch.
    """
    if not (
        row["chain_active"] is True and row["safety_active"] is True and row["interrupted"] is False
    ):
        return verdict(False, "Kette oder Sicherheitslogik fehlt, Fahrt unterbrochen")
    return square_geometry(row)
