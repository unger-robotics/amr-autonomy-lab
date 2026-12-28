"""Prüfe AP11 lokal mit virtuellen Daten oder inventarisiere bestehende K7-V-Aufnahmen."""

import argparse
import hashlib
import json
import sys
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path
from typing import Any

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "amr/scripts"))

import ap11_bags as bags
import ap11_checks as checks
import ap11_lab as lab
from ap08_checks import Finding, Row, combine, require

CHECKS: dict[str, tuple[str, Callable[..., Finding]]] = {
    "T-12": ("radar", checks.radar),
    "T-16": ("chain", checks.chain),
    "IT-19": ("perception", checks.perception),
    "IT-12": ("environment", checks.environment),
    "IT-15": ("prediction", checks.prediction),
    "IT-13": ("behavior", checks.behavior),
    "IT-14": ("trajectory", checks.trajectory),
    "IT-04": ("path_error", checks.path_error),
    "IT-06": ("square", checks.square),
}
GATES = (
    "K7-V",
    "K7",
    "K8a",
    "K8b",
    "K9a",
    "K9b",
    "K9c",
    "T-13",
    "G4",
    "K10",
    "SV-05",
    "Z2",
    "Fahrfreigabe",
)


def create(path: Path, *, synthetic: bool) -> None:
    """Lege ein neues virtuelles Beispiel oder ein leeres Versuchsformular an.

    Args:
        path: Noch nicht verwendeter Dateiname.
        synthetic: Bei True alle Testreihen ausfüllen, sonst leer lassen.

    Raises:
        FileExistsError: Vorhandene Versuche werden nicht überschrieben.
    """
    data = {
        "mode": "synthetic",
        "clock": lab.CLOCK,
        "cases": lab.scenarios() if synthetic else dict.fromkeys(key for key, _ in CHECKS.values()),
    }
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, ensure_ascii=False, allow_nan=False, indent=2)
        stream.write("\n")


def _unique(items: list[tuple[str, Any]]) -> Row:
    """Weise doppelte JSON-Schlüssel auch in geschachtelten Messwerten ab."""
    data = dict(items)
    require(len(data) == len(items), "Doppelter JSON-Schlüssel")
    return data


def evaluate(path: Path, expected_sha256: str | None = None) -> Row:
    """Werte nur virtuelle Versuche aus und lasse alle Projektabnahmen offen.

    Args:
        path: Datei mit den neun voneinander abgegrenzten Versuchen.
        expected_sha256: Optionale Prüfsumme über die unveränderten Dateibytes.

    Returns:
        Einzelbefunde, Prüfsumme und Gesamturteil des lokalen Werkzeugtests.

    Raises:
        ValueError: Prüfsumme, Zeitbasis oder Herkunft ist unklar.
    """
    content = path.read_bytes()
    digest = hashlib.sha256(content).hexdigest()
    require(expected_sha256 is None or digest == expected_sha256, "Prüfsumme abweichend")
    data = json.loads(content, object_pairs_hook=_unique)
    require(
        isinstance(data, dict)
        and data.get("mode") == "synthetic"
        and data.get("clock") == lab.CLOCK,
        "Nur synthetische Versuche auf virtueller Uhr zulässig",
    )
    results = {}
    for name, (key, check) in CHECKS.items():
        try:
            cases = data["cases"]
            if key == "chain":
                require(
                    [(row["sensor_us"], row["cart"]) for row in cases[key]]
                    == [
                        (frame["sensor_us"], frame["targets"][1])
                        for frame in cases["radar"]["frames"]
                    ],
                    "Sensorzeiten oder Wagenbeobachtungen weichen von T-12 ab",
                )
            results[name] = check(cases[key])
        except (
            ValueError,
            TypeError,
            KeyError,
            AttributeError,
            ArithmeticError,
            IndexError,
        ) as error:
            results[name] = Finding("INCOMPLETE", f"{key} · {error}")
    return {
        "mode": data["mode"],
        "sha256": digest,
        "status": combine([r.status for r in results.values()]),
        "checks": {name: asdict(result) for name, result in results.items()},
        "gates": dict.fromkeys(GATES, "OPEN"),
    }


def render(result: Row) -> str:
    """Kennzeichne im Markdown-Bericht die Grenzen der lokalen Prüfung.

    Args:
        result: Ergebnis der synthetischen Dateiprüfung.

    Returns:
        Markdown mit Prüfsumme, Abgrenzung und einem Befund je Test.
    """
    lines = [
        "# AP11 · Funktionskette",
        "",
        "**SYNTHETISCH · virtuelle Uhr · kein Fahrzeugnachweis**",
        "",
        f"SHA-256 `{result['sha256']}`",
        "",
        f"Werkzeugtest **{result['status']}**. Alle Abnahmen einschließlich G4, SV-05 und Z2 bleiben offen.",
        "",
        "| Prüfung | Urteil | Beobachtung |",
        "|---|---|---|",
    ]
    for name, row in result["checks"].items():
        detail = row["detail"].replace("|", r"\|").replace("\n", " ")
        lines.append(f"| {name} | {row['status']} | {detail} |")
    return "\n".join(lines)


def main() -> int:
    """Erzeuge oder prüfe Dateien. Rückgabe 0 für Erfolg, 1 für Fehler und 2 für offene Befunde."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("init", "demo", "check", "bags"))
    parser.add_argument("path", type=Path)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--sha256")
    args = parser.parse_args()
    if args.sha256 is not None and args.operation != "check":
        parser.error("--sha256 nur bei check")
    try:
        if args.operation in ("init", "demo"):
            create(args.path, synthetic=args.operation == "demo")
        if args.operation == "init":
            print(f"Leervorlage · {args.path} · nur Simulation")
            return 0
        if args.operation == "bags":
            result = bags.inventory(args.path)
        else:
            result = evaluate(args.path, args.sha256)
        print(
            json.dumps(result, ensure_ascii=False, indent=2)
            if args.json or args.operation == "bags"
            else render(result)
        )
        return {"PASS": 0, "FAIL": 1, "INCOMPLETE": 2}[result["status"]]
    except (OSError, ValueError) as error:
        print(f"INCOMPLETE · {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
