"""Bewerte FA-03 je Wegpunkt und speichere auch unvollständige Prüfläufe als gültiges JSON."""

import json
import math
from decimal import Decimal
from pathlib import Path
from typing import Any

MAX_POSITION_ERROR_M = 0.03
MAX_YAW_ERROR_RAD = 0.05


def result_fields(complete: bool, within_limits: bool) -> dict:
    """Gib nur vollständig nachgewiesene und bestandene Ergebnisse frei."""
    passed = complete and within_limits
    return {
        "complete": complete,
        "all_passed": passed,
        "result": "UNVOLLSTÄNDIG" if not complete else "PASS" if passed else "FAIL",
    }


def is_measurement(value: object) -> bool:
    """Prüfe, ob ein Messwert eine endliche Zahl ist."""
    return isinstance(value, int | float) and not isinstance(value, bool) and math.isfinite(value)


def _json_value(value: Any) -> Any:
    """Ersetze nicht endliche Zahlen auch in verschachtelten Messdaten durch JSON-null."""
    if isinstance(value, dict):
        return {key: _json_value(item) for key, item in value.items()}
    if isinstance(value, list | tuple):
        return [_json_value(item) for item in value]
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def write_report(path: Path, report: dict) -> None:
    """Speichere das vollständige Urteil ohne herstellerspezifische NaN-Literale.

    Args:
        path: Zieldatei des Prüfprogramms.
        report: Messwerte und Urteil desselben Laufs.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(_json_value(report), ensure_ascii=False, indent=2, allow_nan=False)
    path.write_text(data + "\n", encoding="utf-8")


def pose_errors(target: dict, measured: dict) -> tuple[float, float]:
    """Berechne die Positions- und Gierabweichung im gemeinsamen Bezugsrahmen.

    Args:
        target: Ziel mit x und y in Metern sowie yaw in Radiant.
        measured: Messpose in denselben Einheiten und demselben Rahmen.

    Returns:
        Euklidischer Abstand in Metern und Betrag der kürzesten Winkeldifferenz in Radiant.
    """
    if not all(
        is_measurement(pose.get(key)) for pose in (target, measured) for key in ("x", "y", "yaw")
    ):
        return math.nan, math.nan
    # Dezimal dargestellte Koordinaten vor der Differenzbildung übernehmen.
    # So ergibt 1,00 − 0,97 genau 0,03, ohne den Grenzwert zu erhöhen.
    delta_x_m, delta_y_m, delta_yaw_rad = (
        float(Decimal(str(target[key])) - Decimal(str(measured[key]))) for key in ("x", "y", "yaw")
    )
    position_error_m = math.hypot(delta_x_m, delta_y_m)
    yaw_error_rad = abs(math.remainder(delta_yaw_rad, math.tau))
    return position_error_m, yaw_error_rad


def evaluate_waypoints(
    rows: list[dict], expected_names: list[str], *, require_nav2: bool, interrupted: bool = False
) -> dict:
    """Bewerte alle geplanten Ziele aus den Messwerten gemäß FA-03.

    Args:
        rows: Messungen in Fahrreihenfolge. Früher gespeicherte Urteile werden ignoriert.
        expected_names: Vollständige Folge der geplanten Kennungen.
        require_nav2: Verlange in IT-05 zusätzlich den erfolgreichen Nav2-Aktionsstatus.
        interrupted: Kennzeichne den Lauf auch bei bereits erfassten Zielen als abgebrochen.

    Returns:
        Gemeinsame Grundlage für Einzelwerte, Bericht und Prozessstatus.
    """
    complete = bool(expected_names) and not interrupted
    complete &= [row.get("waypoint") for row in rows] == expected_names
    evaluated = []
    for row in rows:
        position_error_m = row.get("xy_error", math.nan)
        yaw_error_rad = row.get("yaw_error", math.nan)
        valid = is_measurement(position_error_m) and is_measurement(yaw_error_rad)
        valid = valid and position_error_m >= 0
        complete &= valid and (not require_nav2 or bool(row.get("status")))
        reached = not require_nav2 or row.get("status") == "ERREICHT"
        passed = (
            valid
            and reached
            and position_error_m <= MAX_POSITION_ERROR_M
            and abs(yaw_error_rad) <= MAX_YAW_ERROR_RAD
        )
        evaluated.append({**row, "passed": passed})
    return {
        "waypoints": evaluated,
        "expected_waypoints": len(expected_names),
        **result_fields(complete, all(row["passed"] for row in evaluated)),
    }
