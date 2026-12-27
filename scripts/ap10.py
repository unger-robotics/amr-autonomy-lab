"""Prüfe AP10 anhand von Dateien. Keine Verbindung zum Fahrzeug, keine Freigaben."""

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

import ap10_demo as demo
import ap10_routes as routes
import ap10_stops as stops
import can_model
from ap08_checks import Finding, Row, combine, require

HARDWARE = {
    "host": "Raspberry Pi 5",
    "can": "SBC-CAN01 / MCP2515",
    "bitrate_bps": 1000000,
    "ecus": "2 XIAO ESP32-S3 / TWAI / SN65HVD230",
    "drive": "Cytron MDD3A",
    "servo": "PCA9685 / 2 MG996R",
    "power_sensor": "INA260",
}
CHECKS: dict[str, tuple[str, Callable[..., Finding]]] = {
    "a · IT-11 Prüfstand": ("bench", stops.bench),
    "a · SIA-14": ("battery", stops.battery),
    "b · IT-11 Boden": ("floor", stops.floor),
    "b · NFA-14": ("latency", routes.latency),
    "b · IT-02": ("rotation", routes.rotation),
    "b · IT-03": ("straight", routes.straight),
    "b · IT-06": ("square", routes.square),
    "c · SV-04 Betrieb": ("system", routes.system),
    "c · SV-04 Anfahrten": ("targets", routes.targets),
    "c · SA-21 und FA-29": ("servos", routes.servos),
}


def _dbc_digest() -> str:
    """Ermittle die Prüfsumme der zum Vergleich verwendeten Projekt-DBC."""
    return hashlib.sha256(Path(can_model.DBC_PATH).read_bytes()).hexdigest()


def create(path: Path, *, synthetic: bool) -> None:
    """Lege eine neue Beispieldatei oder ein leeres Formular an.

    Args:
        path: Noch nicht verwendeter Dateiname.
        synthetic: Wahr für eine als synthetisch markierte Versuchsreihe.

    Raises:
        FileExistsError: Das Ziel existiert bereits.
    """
    data: Row = {
        "mode": "synthetic" if synthetic else "recording",
        "hardware": HARDWARE,
        "dbc_sha256": _dbc_digest(),
        "run_id": "demo" if synthetic else "",
        "clock_id": "virtual" if synthetic else "",
        "supply": "bench" if synthetic else "",
        "evidence": {key: "synthetic" if synthetic else "" for key, _ in CHECKS.values()},
        "cases": demo.scenarios() if synthetic else {key: None for key, _ in CHECKS.values()},
    }
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, ensure_ascii=False, allow_nan=False, indent=2)
        stream.write("\n")


def _unique(items: list[tuple[str, Any]]) -> Row:
    """Verhindere verdeckte Mehrfachbelegung von Messfeldern."""
    data = dict(items)
    require(len(data) == len(items), "Doppelter JSON-Schlüssel")
    return data


def _header(data: Row) -> Finding:
    """Verlange übereinstimmende DBC und Hardware sowie getrennte Messbelege."""
    require(
        data["hardware"] == HARDWARE and data["dbc_sha256"] == _dbc_digest(),
        "Aufbau oder DBC abweichend",
    )
    require(data["supply"] in ("bench", "battery"), "Versorgungsart fehlt")
    if data["mode"] == "recording":
        fields = [
            data["run_id"],
            data["clock_id"],
            *(data["evidence"][key] for key, _ in CHECKS.values()),
        ]
        require(
            all(
                isinstance(field, str) and field.strip() not in ("", "demo", "virtual", "synthetic")
                for field in fields
            ),
            "Lauf, Zeitbasis oder Rohbelege fehlen",
        )
        for key in ("bench", "floor", "latency", "servos"):
            require(
                all(row["uncertainty_us"] > 0 for row in data["cases"][key]),
                "Reale Zeitmessung ohne Unsicherheitsband",
            )
    return Finding("PASS", f"DBC und Aufbau zugeordnet, Versorgung {data['supply']}")


def evaluate(path: Path, expected_sha256: str | None = None) -> Row:
    """Bewerte alle Teilversuche unabhängig von den Freigabeentscheidungen.

    Args:
        path: AP10-Export in JSON.
        expected_sha256: Optional zuvor separat ermittelte Prüfsumme der Rohdatei.

    Returns:
        Einzelbefunde und dauerhaft offene Freigaben.

    Raises:
        ValueError: Prüfsumme, JSON-Struktur oder Herkunft ist unklar.
    """
    content = path.read_bytes()
    digest = hashlib.sha256(content).hexdigest()
    require(expected_sha256 is None or digest == expected_sha256, "Prüfsumme abweichend")
    data = json.loads(content, object_pairs_hook=_unique)
    require(
        isinstance(data, dict) and data.get("mode") in ("synthetic", "recording"), "Herkunft fehlt"
    )
    results = {}
    for name, (key, check) in {"Aufbau": ("", _header), **CHECKS}.items():
        try:
            results[name] = check(data["cases"][key] if key else data)
        except (
            ValueError,
            TypeError,
            KeyError,
            AttributeError,
            ArithmeticError,
            IndexError,
        ) as error:
            results[name] = Finding("INCOMPLETE", f"{key or 'Kopf'} · {error}")
    return {
        "mode": data["mode"],
        "sha256": digest,
        "status": combine([r.status for r in results.values()]),
        "checks": {name: asdict(result) for name, result in results.items()},
        "gates": dict.fromkeys(("G2", "IT-11", "J5", "G3", "SV-04", "Z1", "Fahrfreigabe"), "OPEN"),
    }


def render(result: Row) -> str:
    """Stelle die Herkunft und die offenen Entscheidungen vor die Einzelwerte."""
    origin = (
        "SYNTHETISCH · kein Fahrzeugnachweis"
        if result["mode"] == "synthetic"
        else "Export · Herkunft prüfen"
    )
    lines = [
        "# P-CAN3 · AP10",
        "",
        f"**{origin}**",
        "",
        f"SHA-256 `{result['sha256']}`",
        "",
        f"Lokale Auswertung **{result['status']}**. G2, IT-11, J5, G3, SV-04, Z1 und Fahrfreigabe bleiben offen.",
        "",
        "| Prüfung | Urteil | Beobachtung |",
        "|---|---|---|",
    ]
    for name, row in result["checks"].items():
        detail = row["detail"].replace("|", r"\|").replace("\n", " ")
        lines.append(f"| {name} | {row['status']} | {detail} |")
    return "\n".join(lines)


def main() -> int:
    """Erzeuge oder prüfe Dateien und liefere 0 für PASS, 1 für FAIL oder 2 für offene Befunde."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("demo", "init", "check"))
    parser.add_argument("path", type=Path)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--sha256", help="Erwartete SHA-256-Prüfsumme für check")
    args = parser.parse_args()
    if args.sha256 is not None and args.operation != "check":
        parser.error("--sha256 erfordert check")
    try:
        if args.operation != "check":
            create(args.path, synthetic=args.operation == "demo")
        if args.operation == "init":
            print(f"Leervorlage · {args.path} · keine Freigabe")
            return 0
        result = evaluate(args.path, args.sha256)
        print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else render(result))
        return {"PASS": 0, "FAIL": 1, "INCOMPLETE": 2}[result["status"]]
    except (OSError, ValueError) as error:
        print(f"INCOMPLETE · {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
