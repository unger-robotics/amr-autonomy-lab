#!/usr/bin/env python3
"""Vergleiche getrennte Aufzeichnungen eines Messlaufs für IT-10 (NFA-16 und NFA-20).

Der Schlüssel stammt aus dem Quellwert vor der Übertragung. Die Empfangszeit
dient ausschließlich zur Auswertung der Dauer zwischen den beiden Eingängen.
"""

import argparse
import json
import math
import sys
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from statistics import median

MIN_PAIRS = 20  # Lokale Prüfregel. Die Fahrzeugabnahme steht aus.
MEDIAN_LIMIT_US = 25000
P95_LIMIT_US = 60000
ANGLE_TOLERANCE_RAD = 1e-6
STATES = {"cliff_detected", "battery_shutdown"}
ANGLES = {"heading", "odom_theta"}
STEPS = {
    "accel_x": "0.001",
    "accel_y": "0.001",
    "accel_z": "0.001",
    "gyro_z": "0.01",
    "battery_voltage": "0.001",
    "battery_current": "0.001",
    "battery_power": "0.001",
    "motor_pwm_left": "1",
    "motor_pwm_right": "1",
}
DIRECT = {
    "range_front",
    "odom_x",
    "odom_y",
    "odom_v_linear",
    "wheel_speed_left",
    "wheel_speed_right",
}
SIGNALS = sorted(DIRECT | STATES | ANGLES | STEPS.keys())
Key = tuple[str, str, int]
Index = dict[Key, list[dict]]


def _number(value: object) -> Decimal:
    """Lies endliche SI-Werte ohne zusätzliche Rundung an einer Stufengrenze."""
    if type(value) not in (int, float, Decimal):
        raise ValueError("Keine Zahl")
    result = Decimal(str(value))
    if not result.is_finite() or abs(result) > 1e9:
        raise ValueError("Ungültiger Messwert")
    return result


def _angle(value: dict) -> tuple[Decimal, float]:
    """Vergleiche die ROS-Orientierung mit dem Quellwinkel vor der Umrechnung."""
    x, y, z, w = (float(_number(v)) for v in value["quaternion_xyzw"])
    if abs(math.hypot(x, y, z, w) - 1) > 1e-6:
        raise ValueError("Quaternion nicht normiert")
    yaw_rad = math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))
    source_rad = _number(value["source_rad"])
    error_rad = abs(math.remainder(yaw_rad - float(source_rad), math.tau))
    return source_rad, error_rad


def _compare(signal: str, reference: object, can: object) -> tuple[Decimal, float]:
    """Ermittle die Abweichung im Signalmaß und getrennt den Orientierungsfehler."""
    if signal in STATES:
        if any(type(v) not in (int, bool) or v not in (0, 1) for v in (reference, can)):
            raise ValueError("Zustand außerhalb von 0 und 1")
        return Decimal(int(reference != can)), 0.0
    angle_error_rad = 0.0
    if signal in ANGLES:
        if not isinstance(reference, dict):
            raise ValueError("Quellwinkel und Quaternion erforderlich")
        source, angle_error_rad = _angle(reference)
    else:
        source = _number(reference)
    return abs(source - _number(can)), angle_error_rad


def _index(rows: list[dict], path: str) -> tuple[dict[str, Index], dict[str, int]]:
    """Indiziere jede Spur ohne Ersatzschlüssel aus Ankunft, Reihenfolge oder Wert."""
    grouped: dict[str, Index] = defaultdict(dict)
    rejected: dict[str, int] = defaultdict(int)
    for row in rows:
        signal = row.get("signal")
        if signal not in SIGNALS:
            raise ValueError(f"Unbekanntes Signal {signal}")
        cycle = row.get("source_cycle")
        received_at_us = row.get("received_at_us")
        if (
            row.get("path") != path
            or row.get("clock_id") != "pi-monotonic"
            or any(
                not isinstance(row.get(k), str) or not row[k].strip() for k in ("run_id", "boot_id")
            )
            or type(cycle) is not int
            or cycle <= 0
            or type(received_at_us) is not int
            or not 0 <= received_at_us < 2**63
            or "value" not in row
        ):
            rejected[signal] += 1
            continue
        key = (row["run_id"], row["boot_id"], cycle)
        grouped[signal].setdefault(key, []).append(row)
    return grouped, rejected


def _verdict(statuses: set[str]) -> str:
    """Bewahre bekannte Fehler auch bei weiteren unvollständigen Belegen."""
    if "FAIL" in statuses:
        return "FAIL"
    return "INCOMPLETE" if "INCOMPLETE" in statuses else "PASS"


def _signal_report(signal: str, reference: Index, can: Index, rejected: int) -> dict:
    """Trenne Zeitfehler, Kodierungsfehler und nicht eindeutige Beobachtungen."""
    common = reference.keys() & can.keys()
    duplicates_ref = sum(len(rows) - 1 for rows in reference.values())
    duplicates_can = sum(len(rows) - 1 for rows in can.values())
    discarded = rejected + sum(
        len(index[key])
        for index, other in ((reference, can), (can, reference))
        for key in index.keys() - other.keys()
        if len(index[key]) > 1
    )
    delays_us: list[int] = []
    errors: list[Decimal] = []
    angle_errors_rad: list[float] = []
    late = invalid = 0
    for key in common:
        if len(reference[key]) != 1 or len(can[key]) != 1:
            discarded += len(reference[key]) + len(can[key])
            continue
        left, right = reference[key][0], can[key][0]
        delay_us = abs(right["received_at_us"] - left["received_at_us"])
        delays_us.append(delay_us)
        if delay_us > P95_LIMIT_US:
            late += 1
            continue
        try:
            error, angle_error_rad = _compare(signal, left["value"], right["value"])
        except (ValueError, KeyError, TypeError, ArithmeticError):
            invalid += 1
            continue
        errors.append(error)
        angle_errors_rad.append(angle_error_rad)

    delays_us.sort()
    median_us = median(delays_us) if delays_us else None
    p95_us = delays_us[(95 * len(delays_us) - 1) // 100] if delays_us else None
    gaps = bool(reference.keys() ^ can.keys() or duplicates_ref or duplicates_can or rejected)
    timing = encoding = "INCOMPLETE"
    if len(delays_us) >= MIN_PAIRS and median_us is not None and p95_us is not None:
        if median_us > MEDIAN_LIMIT_US or p95_us > P95_LIMIT_US:
            timing = "FAIL"
        elif not gaps:
            timing = "PASS"
    step = Decimal(STEPS.get(signal, "0"))
    maximum = max(errors, default=None)
    angle_max = max(angle_errors_rad, default=None) if signal in ANGLES else None
    if (maximum is not None and maximum > step) or (
        angle_max is not None and angle_max > ANGLE_TOLERANCE_RAD
    ):
        encoding = "FAIL"
    elif len(errors) >= MIN_PAIRS and not (invalid or gaps):
        encoding = "PASS"
    return {
        "status": _verdict({timing, encoding}),
        "timing": timing,
        "encoding": encoding,
        "reference_cycles": len(reference),
        "can_cycles": len(can),
        "matched": len(delays_us),
        "matched_fraction": len(delays_us) / len(reference.keys() | can.keys())
        if reference or can
        else None,
        "compared": len(errors),
        "excluded_late": late,
        "missing_can": len(reference.keys() - can.keys()),
        "missing_reference": len(can.keys() - reference.keys()),
        "duplicates_reference": duplicates_ref,
        "duplicates_can": duplicates_can,
        "discarded": discarded,
        "invalid_pairs": invalid,
        "median_us": median_us,
        "p95_us": p95_us,
        "allowed_error": float(step),
        "max_error": float(maximum) if maximum is not None else None,
        "max_orientation_error_rad": angle_max,
    }


def analyze(reference: list[dict], can: list[dict], signals: list[str]) -> dict:
    """Prüfe die vorab festgelegten Pflichtsignale eines einzelnen Laufs.

    Args:
        reference: Referenzspur mit SI-Werten aus dem micro-ROS-Pfad.
        can: Separat erfasste CAN-Spur, nach der Dekodierung in SI-Einheiten.
        signals: Vollständige Pflichtliste, einschließlich ausbleibender Signale.

    Returns:
        Einzelbefunde und lokales Urteil für diesen Datensatz.

    Raises:
        ValueError: Bei unbekannten oder mehrfach gewählten Signalen.
    """
    if not signals or len(set(signals)) != len(signals) or set(signals) - set(SIGNALS):
        raise ValueError("Eindeutige Pflichtsignale erforderlich")
    left, bad_left = _index(reference, "reference")
    right, bad_right = _index(can, "can")
    runs = {run for index in (left, right) for group in index.values() for run, _, _ in group}
    reports = {
        name: _signal_report(name, left[name], right[name], bad_left[name] + bad_right[name])
        for name in signals
    }
    if len(runs) != 1:
        for report in reports.values():
            report["status"] = report["timing"] = report["encoding"] = "INCOMPLETE"
    return {
        "scope": "IT-10",
        "run_ids": sorted(runs),
        "clock_id": "pi-monotonic",
        "minimum_pairs": MIN_PAIRS,
        "signals": reports,
        "status": _verdict({row["status"] for row in reports.values()}),
    }


def _read(path: Path) -> list[dict]:
    """Lies eine Zeile pro Messwert, ohne defekte Zeilen zu überspringen."""
    rows = []
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line, parse_float=Decimal)
            if not isinstance(row, dict):
                raise ValueError("JSON-Objekt erwartet")
            rows.append(row)
    return rows


def main() -> int:
    """Schreibe den JSON-Bericht und liefere 0, 1 oder 2 für PASS, FAIL oder INCOMPLETE."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("can", type=Path)
    parser.add_argument("--signals", required=True, choices=SIGNALS, nargs="+")
    args = parser.parse_args()
    try:
        if args.reference.samefile(args.can):
            raise ValueError("Zwei getrennte Spuren erforderlich")
        result = analyze(_read(args.reference), _read(args.can), args.signals)
    except (OSError, ValueError, TypeError, ArithmeticError) as error:
        print(f"INCOMPLETE · {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    return {"PASS": 0, "FAIL": 1, "INCOMPLETE": 2}[result["status"]]


if __name__ == "__main__":
    sys.exit(main())
