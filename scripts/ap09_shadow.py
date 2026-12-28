"""Werte normalisierte P-CAN3-Spuren im Modus CAN_SHADOW offline aus.

Kein ROS, kein Buszugriff und keine Aktoransteuerung. Zeiten sind ganzzahlige
Mikrosekunden auf einer gemeinsamen, vorab abgeglichenen Achse.
"""

from decimal import Decimal
from statistics import median

import can_e2e
import can_model
from ap08_checks import Finding, Row, integer, number, require, verdict
from can_shadow_test import MEDIAN_LIMIT_US, MIN_PAIRS, P95_LIMIT_US

FRAME_ID = 0x400
MESSAGE = can_model.load_database().get_message_by_frame_id(FRAME_ID)
SHADOW = 1
GATEWAY_TIMEOUT_US = 300_000
CAN_TIMEOUT_US = 300_000
SERIAL_TIMEOUT_US = 500_000
BRIDGE_BLOCK_US = 5_000_000
Pair = tuple[int, int]


def _decode(payload: str, *, valid_crc: bool = True) -> Row:
    """Lies die Rohwerte gemäß DBC und prüfe Modus, DLC und Integrität."""
    require(isinstance(payload, str) and len(payload) == 16, "0x400 erfordert acht Byte")
    data = bytes.fromhex(payload)
    require(len(data) == MESSAGE.length == 8, "Ungültige Nutzdatenlänge")
    if valid_crc:
        require(can_e2e.check_crc8(FRAME_ID, data), "Unerwarteter CRC-Fehler")
    raw = MESSAGE.decode_simple(data, decode_choices=False, scaling=False)
    require(
        raw["operating_mode"] == SHADOW and integer(raw["motor_limit_percent"]) <= 100,
        "Kein gültiger CAN_SHADOW-Rahmen",
    )
    return raw


def _counter(raw: Row) -> int:
    """Lies den rollierenden 4-Bit-Zähler des Gateways."""
    return integer(raw["drive_cmd_alive_counter"])


def _values(raw: Row) -> Pair:
    """Lies beide vorzeichenbehafteten DBC-Stufen ohne Zwischenrundung."""
    return raw["target_velocity"], raw["target_yaw_rate"]


def _steps(value: object) -> int:
    """Schneide nach L1 § 12.2 in Richtung null ab und verhindere Überlauf."""
    number(value)
    scaled = Decimal(str(value)) * 1000
    require(-32768 <= scaled <= 32767, "Vorgabe außerhalb des DBC-Bereichs")
    return int(scaled)


def _demand(row: Row) -> Pair:
    """Überführe die serielle Vorgabe in mm/s und mrad/s."""
    return _steps(row["velocity_x_mps"]), _steps(row["yaw_rate_radps"])


def _serial_only(row: Row) -> bool:
    """Vergleiche den beobachteten Ausgang der Quellenwahl mit der seriellen Referenz."""
    return (
        row["selected_source"] == "serial"
        and number(row["selected_velocity_x_mps"]) == number(row["velocity_x_mps"])
        and number(row["selected_yaw_rate_radps"]) == number(row["yaw_rate_radps"])
    )


def _p95_us(values_us: list[int]) -> int:
    """Bestimme wie in AP07 den aufgerundeten empirischen Rang ohne Interpolation."""
    require(len(values_us) >= MIN_PAIRS, "Weniger als 20 Zeitpaare")
    return sorted(values_us)[(95 * len(values_us) - 1) // 100]


def loss_status(missing: int, expected: int) -> str:
    """Prüfe den strikten K4-Verlust vor der Anzeige in Prozent."""
    require(integer(missing) <= integer(expected) and expected > 0, "Unplausible Anzahl")
    return "PASS" if missing * 1000 < expected else "FAIL"


def _index(rows: list[Row], data: Row) -> dict[int, Row]:
    """Ordne jede Beobachtung eindeutig einem gemeinsamen Quellzyklus zu."""
    index = {}
    for row in rows:
        require(
            all(
                row[key] == data[key] and isinstance(row[key], str) and row[key].strip()
                for key in ("run_id", "boot_id", "clock_id")
            ),
            "Lauf, Boot oder Uhr weichen ab",
        )
        cycle = integer(row["source_cycle"])
        require(
            cycle not in index and cycle < integer(data["expected"]),
            "Doppelter oder fremder Quellzyklus",
        )
        require(integer(row["received_us"]) >= integer(row["issued_us"]), "Empfang vor Ausgabe")
        index[cycle] = row
    return index


def _pairs(data: Row) -> tuple[dict[int, Row], dict[int, Row]]:
    """Verlange vollständige Referenz und gleiche Auslöser beider Pfade."""
    reference = _index(data["reference"], data)
    frames = _index(data["frames"], data)
    require(
        len(reference) == data["expected"] and len(reference) >= MIN_PAIRS, "Referenz unvollständig"
    )
    issued_us = [reference[i]["issued_us"] for i in range(len(reference))]
    require(issued_us == sorted(set(issued_us)), "Ausgabezeiten nicht eindeutig")
    require(
        all(row["issued_us"] == reference[i]["issued_us"] for i, row in frames.items()),
        "Auslöser unterscheiden sich",
    )
    return reference, frames


def compare(data: Row) -> Finding:
    """Prüfe IT-10 je Quellzyklus für Geschwindigkeit und Gierrate gemeinsam.

    Args:
        data: Getrennte Referenz- und Empfangsspur mit festem Sollumfang.

    Returns:
        Verlust, Anzahl exakter Takte, maximale Abweichung, Median und p95.

    Raises:
        ValueError: Wenn Paarbildung oder Zeitbasis nicht belastbar sind.
    """
    reference, frames = _pairs(data)
    expected = len(reference)
    if not all(_serial_only(row) for row in reference.values()):
        return verdict(False, "Abweichung am seriellen Ausgang oder andere Quelle aktiv")
    skews_us = []
    errors = []
    demands = []
    initial_counter = None
    for cycle, row in sorted(frames.items()):
        raw = _decode(row["payload"])
        if initial_counter is None:
            initial_counter = (_counter(raw) - cycle) % 16
        require(
            _counter(raw) == (initial_counter + cycle) % 16,
            "Zähler und Quellzyklus widersprechen sich",
        )
        original = reference[cycle]
        require(
            raw["drive_cmd_enable"] == integer(original["enable"])
            and raw["motor_limit_percent"] == integer(original["limit_percent"]),
            "Freigabe oder Stellgrenze abweichend",
        )
        skew_us = abs(row["received_us"] - original["received_us"])
        skews_us.append(skew_us)
        if skew_us <= P95_LIMIT_US:
            target = _demand(original)
            demands.append(target)
            errors.append(max(abs(a - b) for a, b in zip(_values(raw), target, strict=True)))
    missing = expected - len(frames)
    if len(skews_us) < MIN_PAIRS:
        # Bei mindestens 20 Solltakten und höchstens 19 Paaren beträgt der Verlust ≥ 5 %.
        return verdict(False, f"Nur {len(frames)}/{expected} auswertbare Zeitpaare")
    p95_us = _p95_us(skews_us)
    median_us = median(skews_us)
    exact = errors.count(0)
    maximum = max(errors, default=0)
    passed = (
        loss_status(missing, expected) == "PASS"
        and maximum <= 1
        and exact * 1000 >= 999 * expected
        and median_us <= MEDIAN_LIMIT_US
        and p95_us <= P95_LIMIT_US
    )
    if passed:
        require(
            all(min(axis) < 0 < max(axis) for axis in zip(*demands, strict=True)),
            "Vorzeichenwechsel auf beiden Sollwertkanälen fehlt",
        )
    return verdict(
        passed,
        f"{exact}/{expected} exakt, {missing} verloren, {len(skews_us) - len(errors)} verspätet, "
        f"max. {maximum} Stufen, Median {median_us} µs, p95 {p95_us} µs",
    )


def latency(data: Row) -> Finding:
    """Bewerte den Rechenweg für sich, ohne Aussage zum Takt oder zur Stellwirkung."""
    _, frames = _pairs(data)
    result = _calculation(frames)
    return Finding(result.status, f"{result.detail}, ohne Taktbezug")


def _calculation(frames: dict[int, Row]) -> Finding:
    """Prüfe den aufgerundeten p95-Rang von der Pi-Ausgabe bis zur Berechnung."""
    delays_us = []
    for row in frames.values():
        require(row["endpoint"] == "shadow_calculated", "Kein Berechnungsmarker am Fahrkern")
        require(integer(row["calculated_us"]) >= row["received_us"], "Berechnung vor Empfang")
        delays_us.append(row["calculated_us"] - row["issued_us"])
    p95_us = _p95_us(delays_us)
    return verdict(p95_us <= 40_000, f"{len(delays_us)} Berechnungen, p95 {p95_us} µs")


def _times(rows: list[Row], key: str) -> list[int]:
    """Verlange streng aufsteigende Zeitmarken mit unveränderter Reihenfolge."""
    values = [integer(row[key]) for row in rows]
    require(values == sorted(set(values)) and len(values) >= 2, f"Ungültige Zeitfolge {key}")
    return values


def _gaps(times_us: list[int]) -> list[int]:
    """Berechne die Zeitabstände aufeinanderfolgender Beobachtungen."""
    return [b - a for a, b in zip(times_us, times_us[1:], strict=False)]


def _in_band(period_us: int) -> bool:
    """Prüfe die Frequenzgrenzen 45 Hz und 55 Hz ohne Fließkommarundung."""
    return 45 * period_us <= 1_000_000 <= 55 * period_us


def _covered(times_us: list[int], duration_us: int) -> bool:
    """Prüfe den Takt einschließlich der beiden Ränder des halboffenen Messfensters."""
    return (
        times_us[-1] < duration_us
        and times_us[0] * 45 <= 1_000_000
        and (duration_us - times_us[-1]) * 45 <= 1_000_000
        and all(_in_band(gap_us) for gap_us in _gaps(times_us))
    )


def cadence(data: Row) -> Finding:
    """Prüfe T-11 über die ganze Spur einschließlich Ruhephasen und Fensterrändern."""
    frames = data["frames"]
    end_us = integer(data["duration_us"])
    times_us = _times(frames, "bus_us")
    require(end_us > times_us[-1], "Fenster ungültig")
    for row in frames:
        if len(row["payload"]) != 16:
            return verdict(False, "DLC abweichend von acht Byte")
        _decode(row["payload"])
    gaps_us = _gaps(times_us)
    passed = _covered(times_us, end_us)
    return verdict(
        passed, f"{len(frames)} Frames, 8 Byte, Abstände {min(gaps_us)} bis {max(gaps_us)} µs"
    )


def joint_latency(comparison: Row, stream: Row) -> Finding:
    """Ordne den p95 der Schattenberechnung nachweislich dem Takt der Busspur zu.

    Args:
        comparison: Referenz und Empfang am Fahrkern je Quellzyklus.
        stream: Zugehörige Busrahmen mit Zeitmarken relativ zum selben Start in µs.

    Returns:
        T-11-Befund für eine vollständig zugeordnete Reihe bei 50 Hz ± 10 %.

    Raises:
        ValueError: Bei getrennten Versuchen, fehlenden Zyklen oder unklarem Zeitbezug.
    """
    reference, frames = _pairs(comparison)
    duration_us = integer(comparison["duration_us"])
    require(
        integer(comparison["start_us"]) == integer(stream["start_us"])
        and duration_us == integer(stream["duration_us"])
        and all(comparison[key] == stream[key] for key in ("run_id", "boot_id", "clock_id")),
        "Getrennte Reihen, Lauf, Boot, Uhr oder Fenster weichen ab",
    )
    bus = stream["frames"]
    require(len(bus) == len(frames) == len(reference), "Zyklusabdeckung unvollständig")
    issued_us = [reference[i]["issued_us"] for i in range(len(reference))]
    require(_covered(issued_us, duration_us), "Ausgabetakt der Vergleichsreihe außerhalb 45–55 Hz")
    require(cadence(stream).status == "PASS", "Bustakt oder Rahmenformat abweichend")
    for cycle, row in enumerate(bus):
        received = frames[cycle]
        require(
            all(row[key] == stream[key] for key in ("run_id", "boot_id", "clock_id"))
            and integer(row["source_cycle"]) == cycle
            and integer(row["issued_us"]) == issued_us[cycle]
            and issued_us[cycle] <= row["bus_us"] <= received["received_us"]
            and bytes.fromhex(row["payload"]) == bytes.fromhex(received["payload"]),
            f"Bus und Berechnung in Zyklus {cycle} nicht eindeutig zugeordnet",
        )
    result = _calculation(frames)
    return Finding(result.status, f"Gemeinsame Reihe bei 45–55 Hz, {result.detail}")


def bridge(data: Row) -> Finding:
    """Prüfe T-14 bei unabhängig markierter fünfsekündiger Dashboard-Blockade."""
    start_us = integer(data["block_start_us"])
    end_us = integer(data["block_end_us"])
    require(
        end_us - start_us == BRIDGE_BLOCK_US
        and end_us <= integer(data["duration_us"])
        and data["bridge_blocked"] is True,
        "Blockade über 5 s nicht belegt",
    )
    frames = data["frames"]
    times_us = _times(frames, "bus_us")
    require(
        times_us[0] <= start_us and times_us[-1] >= end_us, "Blockade nicht vollständig beobachtet"
    )
    counters = []
    for row in frames:
        if row["producer"] != "vehicle_can_gateway" or row["watchdog"] is not False:
            return verdict(False, "Falscher E2E-Erzeuger oder Watchdog ausgelöst")
        counters.append(_counter(_decode(row["payload"])))
    count = sum(start_us <= t < end_us for t in times_us)
    passed = all(
        can_e2e.next_alive_counter(a) == b for a, b in zip(counters, counters[1:], strict=False)
    ) and all(_in_band(gap) for gap in _gaps(times_us))
    return verdict(
        passed, f"{count} Frames während 5 s Blockade, Zähler und CRC über gesamte Spur geprüft"
    )


def _valid_inputs(rows: list[Row]) -> list[Row]:
    """Lass nur gültige, zeitlich plausible ROS-Eingänge den Haltewert erneuern."""
    _times(rows, "received_us")
    valid = []
    for row in rows:
        require(
            type(row["valid"]) is bool and integer(row["issued_us"]) <= row["received_us"],
            "Unklare Gültigkeit oder Versand nach Empfang",
        )
        if row["valid"]:
            require(_demand(row) != (0, 0), "Nicht unterscheidbare Nullvorgabe im Ausfallversuch")
            valid.append(row)
    _times(valid, "issued_us")
    return valid


def gateway(data: Row) -> Finding:
    """Prüfe T-15 mit getrennter ROS-Empfangs-, Abtast- und Buszeit nach D-11.

    Args:
        data: Irreguläre Eingänge, zyklische Rahmen und markiertes Messfenster.

    Returns:
        Befund zu Initialnull, Halten, Frist, zyklischer Null und Wiederanlauf.

    Raises:
        ValueError: Wenn eine notwendige Phase oder Zeitmarke fehlt.
    """
    inputs = _valid_inputs(data["inputs"])
    arrivals_us = _times(inputs, "received_us")
    end_us = integer(data["duration_us"])
    require(data["inputs"][-1]["received_us"] < end_us, "Eingang außerhalb des Messfensters")
    require(len(set(_gaps(arrivals_us))) >= 2, "Unregelmäßiger Eingang fehlt")
    frames = data["frames"]
    _times(frames, "sample_us")
    require(_times(frames, "bus_us")[-1] < end_us, "Buszeit außerhalb des Messfensters")
    index = -1
    zero_delays_us: dict[int, int] = {}
    phases = set()
    for row in frames:
        sample_us = integer(row["sample_us"])
        require(sample_us <= row["bus_us"], "Buszeit vor Abtastung")
        while index + 1 < len(inputs) and arrivals_us[index + 1] <= sample_us:
            index += 1
        target = (0, 0)
        if index == -1:
            phases.add("initial")
        elif sample_us - arrivals_us[index] >= GATEWAY_TIMEOUT_US:
            phases.add("expired")
            # Die Haltefrist beginnt am Gateway. Die Gesamtfrist enthält auch den Weg dorthin.
            zero_delays_us.setdefault(index, row["bus_us"] - inputs[index]["issued_us"])
        else:
            target = _demand(inputs[index])
            phases.add("recovered" if zero_delays_us else "active")
        if _values(_decode(row["payload"])) != target or row["gateway_latched"] is not False:
            return verdict(False, f"Falscher Ersatzwert oder Verriegelung bei {sample_us} µs")
    require(
        phases == {"initial", "expired", "active", "recovered"},
        "Anlauf, Pause oder Wiederkehr fehlt",
    )
    # Erst nach der Gesamtfrist lässt sich das Fehlen einer Ersatznull sicher bewerten.
    for i, gap_us in enumerate(_gaps([*arrivals_us, end_us])):
        require(gap_us <= 350_000 or i in zero_delays_us, "Lange Pause ohne beobachtete Ersatznull")
    maximum_us = max(zero_delays_us.values())
    return verdict(
        maximum_us <= 350_000,
        f"Erste Ersatznull spätestens nach {maximum_us} µs, Wiederkehr geprüft",
    )


def _classify(previous: str, payload: str) -> str:
    """Klassifiziere eine isolierte Fehlerinjektion mit einem gültigen Vorgänger."""
    last = _decode(previous)
    raw = _decode(payload, valid_crc=False)
    if not can_e2e.check_crc8(FRAME_ID, bytes.fromhex(payload)):
        return "crc"
    if _counter(raw) == _counter(last):
        return "repeat"
    if _counter(raw) != can_e2e.next_alive_counter(_counter(last)):
        return "jump"
    return "valid"


def faults(rows: list[Row]) -> Finding:
    """Prüfe SIA-19 mit beschrifteten Paaren aus gültigem und beschädigtem Rahmen.

    Args:
        rows: Hundert unabhängige Versuche mit Vorzustand und realen Diagnosefeldern.

    Returns:
        Erkennungszahl und Nachweis der unveränderten seriellen Quellenwahl.

    Raises:
        ValueError: Bei unvollständiger Serie oder falsch beschriftetem Prüfvektor.
    """
    require(
        len(rows) == 100 and {integer(r["trial"]) for r in rows} == set(range(1, 101)),
        "100 unterschiedliche Versuche erforderlich",
    )
    kinds = {"crc", "jump", "repeat"}
    require({row["fault"] for row in rows} == kinds, "Fehlerklasse fehlt")
    recognized = 0
    controls = 0
    for row in rows:
        previous = row["previous"]
        require(_classify(previous, row["control"]) == "valid", "Gegenprobe ungültig")
        require(_classify(previous, row["injected"]) == row["fault"], "Fehlertyp falsch zugeordnet")
        control = bytes.fromhex(row["control"])
        injected = bytes.fromhex(row["injected"])
        if row["fault"] == "repeat":
            isolated = injected == bytes.fromhex(previous)
        elif row["fault"] == "crc":
            isolated = injected[:-1] == control[:-1]
        else:
            # Beim Zählersprung dürfen sich nur das obere Halbbyte von Byte 6 und die CRC ändern.
            isolated = injected[:6] == control[:6] and (injected[6] ^ control[6]) & 0x0F == 0
        require(isolated, "Fehlerinjektion nicht isoliert")
        require(
            _demand(row) != (0, 0)
            and _values(_decode(row["injected"], valid_crc=False)) != _demand(row),
            "Serielle Quelle und Prüfreiz nicht unterscheidbar",
        )
        recognized += row["detected"] is True and row["accepted"] is False
        controls += row["control_accepted"] is True and row["control_detected"] is False
        if not _serial_only(row) or row["failsafe"] is not False:
            return verdict(False, f"Unzulässige Wirkung in Versuch {row['trial']}")
    return verdict(
        recognized == controls == 100,
        f"{recognized}/100 erkannt und verworfen, {controls}/100 gültige Gegenproben angenommen",
    )


# Jeder Prüfpunkt gehört zur selben geordneten Beobachtungsreihe.
TIMEOUT_PHASES = (
    "baseline",
    "can_before",
    "can_due",
    "can_back",
    "serial_before",
    "serial_due",
    "unlock_while_faulty",
    "fresh_locked",
    "manual_unlock",
)


def timeouts(rows: list[Row]) -> Finding:
    """Trenne CAN-Schattendiagnose und seriellen FAILSAFE mit expliziter Entriegelung.

    Args:
        rows: Chronologische Messpunkte einschließlich der letzten gültigen Eingänge.

    Returns:
        Übereinstimmung der Diagnose und Verriegelung mit den beiden Altersgrenzen.

    Raises:
        ValueError: Wenn Grenzpunkte, Wiederkehr oder Entriegelungsversuche fehlen.
    """
    require(tuple(row["phase"] for row in rows) == TIMEOUT_PHASES, "Timeout-Reihe unvollständig")
    _times(rows, "observed_us")
    ages = []
    latched = False
    previous = (-1, -1)
    for row in rows:
        now_us = integer(row["observed_us"])
        last = (integer(row["last_can_us"]), integer(row["last_serial_us"]))
        require(
            all(a <= b <= now_us for a, b in zip(previous, last, strict=True)),
            "Unplausible Empfangszeiten",
        )
        previous = last
        can_us, serial_us = now_us - last[0], now_us - last[1]
        ages.append((can_us, serial_us))
        requested = row["phase"] in ("unlock_while_faulty", "manual_unlock")
        require(row["confirmed_unlock"] is requested, "Entriegelungsmarke fehlt")
        latched = serial_us >= SERIAL_TIMEOUT_US or (latched and not requested)
        expected_source = "blocked" if latched else "serial"
        if (
            row["can_missing"] is not (can_us >= CAN_TIMEOUT_US)
            or row["failsafe"] is not latched
            or row["selected_source"] != expected_source
        ):
            return verdict(
                False, f"Abweichung in {row['phase']} bei CAN {can_us} µs, seriell {serial_us} µs"
            )
    require(
        ages[1][0] == CAN_TIMEOUT_US - 1
        and ages[2][0] == CAN_TIMEOUT_US
        and ages[4][1] == SERIAL_TIMEOUT_US - 1
        and ages[5][1] == SERIAL_TIMEOUT_US,
        "Grenzpunkte fehlen",
    )
    require(
        all(
            (can >= CAN_TIMEOUT_US) == (i == 2) and (serial >= SERIAL_TIMEOUT_US) == (i in (5, 6))
            for i, (can, serial) in enumerate(ages)
        ),
        "Ausfälle nicht unabhängig beobachtet",
    )
    return verdict(
        True, "CAN ab 300 ms nur Diagnose, seriell ab 500 ms verriegelt, Entriegelung geprüft"
    )
