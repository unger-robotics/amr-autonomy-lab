#!/usr/bin/env python3
"""Prüfe P-CAN3-Dateien lokal. Das Werkzeug besitzt keine Fahrzeug- oder Netzwerkschnittstelle."""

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

import ap09_demo as demo
import ap09_shadow as shadow
import can_model
from ap08_checks import Finding, Row, combine, require

ERRORS = (ValueError, TypeError, KeyError, AttributeError, ArithmeticError, IndexError)
UNITS = {"target_velocity": "m/s", "target_yaw_rate": "rad/s", "time": "us"}
HARDWARE = {
    "host": "Raspberry Pi 5",
    "controller": "SBC-CAN01 / MCP2515",
    "interface": "can0",
    "bitrate_bps": 1_000_000,
    "drive": "XIAO ESP32-S3 #1 / TWAI / SN65HVD230",
}


def _digest(content: bytes) -> str:
    """Bilde eine Prüfsumme über die unveränderten Dateibytes."""
    return hashlib.sha256(content).hexdigest()


def create(path: Path, *, synthetic: bool = True) -> None:
    """Lege ein neues Testbeispiel oder ein leeres Messformular an.

    Args:
        path: Neue JSON-Datei außerhalb des Repositorys.
        synthetic: Erzeuge bei demo ausdrücklich virtuelle Beobachtungen.

    Raises:
        FileExistsError: Das Ziel existiert bereits.
    """
    data: Row = {
        "mode": "synthetic" if synthetic else "recording",
        "operating_mode": "CAN_SHADOW",
        "hardware": HARDWARE,
        "units": UNITS,
        "frame_id": shadow.FRAME_ID,
        "dbc_sha256": _digest(Path(can_model.DBC_PATH).read_bytes()),
        "run_id": "demo" if synthetic else "",
        "boot_id": "model" if synthetic else "",
        "clock_id": "virtual" if synthetic else "",
        "evidence": "synthetic" if synthetic else "",
        "comparison": {},
        "stream": {},
        "faults": [],
        "timeouts": [],
    }
    if synthetic:
        data.update(
            comparison=demo.comparison(demo.STREAM_CYCLES, gateway=True),
            stream=demo.stream(),
            faults=demo.faults(),
            timeouts=demo.timeouts(),
        )
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, ensure_ascii=False, allow_nan=False, indent=2)
        stream.write("\n")


def _identity(data: Row) -> Finding:
    """Trenne Prüfdaten vom Fahrzeug und kontrolliere Hardware, Messgrößen und DBC."""
    require(
        data["hardware"] == HARDWARE and data["frame_id"] == shadow.FRAME_ID,
        "Aufbau oder CAN-Kennung abweichend",
    )
    require(
        data["operating_mode"] == "CAN_SHADOW" and data["units"] == UNITS,
        "Modus oder Einheit unzulässig. Lenkwinkel ist keine Gierrate.",
    )
    require(data["dbc_sha256"] == _digest(Path(can_model.DBC_PATH).read_bytes()), "DBC abweichend")
    for key in ("run_id", "boot_id", "clock_id"):
        require(
            isinstance(data[key], str)
            and data[key].strip()
            and data[key] == data["comparison"][key],
            f"{key} fehlt oder weicht ab",
        )
    if data["mode"] == "recording":
        require(
            data["run_id"] != "demo"
            and data["clock_id"] != "virtual"
            and isinstance(data["evidence"], str)
            and data["evidence"].strip() not in ("", "synthetic"),
            "Messbeleg fehlt oder Demodaten umetikettiert",
        )
    return Finding("PASS", "CAN_SHADOW, 0x400, MCP2515, DBC und Einheiten geprüft")


def _check(action: Callable[[], Finding]) -> Finding:
    """Halte bei fehlenden Markern die betroffene Einzelprüfung offen."""
    try:
        return action()
    except ERRORS as error:
        return Finding("INCOMPLETE", str(error))


def _unique(items: list[tuple[str, Any]]) -> Row:
    """Verhindere das stille Überschreiben doppelter JSON-Felder."""
    result = dict(items)
    require(len(items) == len(result), "Doppelter JSON-Schlüssel")
    return result


def evaluate(path: Path, expected_sha256: str | None = None) -> Row:
    """Prüfe einen unveränderten Export mit getrennten Einzelurteilen.

    Args:
        path: Normalisierte JSON-Datei nach dem P-CAN3-Protokoll.
        expected_sha256: Optional separat gesicherte Prüfsumme des Exports.

    Returns:
        Lokale Werkzeugurteile ohne Entscheidung über K3, IT-18 oder G2.

    Raises:
        ValueError: Prüfsumme, JSON-Struktur oder Herkunft ist unbrauchbar.
    """
    content = path.read_bytes()
    digest = _digest(content)
    require(expected_sha256 is None or digest == expected_sha256, "Prüfsumme abweichend")
    data = json.loads(content, object_pairs_hook=_unique)
    require(
        isinstance(data, dict) and data.get("mode") in ("synthetic", "recording"), "Herkunft fehlt"
    )
    checks = {
        "Aufbau": _check(lambda: _identity(data)),
        "IT-10": _check(lambda: shadow.compare(data["comparison"])),
        "T-11 Takt": _check(lambda: shadow.cadence(data["stream"])),
        "Berechnung separat": _check(lambda: shadow.latency(data["comparison"])),
        "T-11 Latenz": _check(lambda: shadow.joint_latency(data["comparison"], data["stream"])),
        "T-14 Fehler": _check(lambda: shadow.faults(data["faults"])),
        "T-14 Blockade": _check(lambda: shadow.bridge(data["stream"])),
        "T-15 ROS": _check(lambda: shadow.gateway(data["stream"])),
        "T-15 Quellen": _check(lambda: shadow.timeouts(data["timeouts"])),
    }
    return {
        "mode": data["mode"],
        "sha256": digest,
        "status": combine([r.status for r in checks.values()]),
        "checks": {name: asdict(result) for name, result in checks.items()},
        "g2": "OPEN",
        "it18": "OPEN",
        "release": "OPEN",
    }


def render(result: Row) -> str:
    """Formatiere den Bericht mit hervorgehobener Herkunft und offener Freigabe."""
    origin = (
        "SYNTHETISCH · kein Fahrzeugnachweis"
        if result["mode"] == "synthetic"
        else "Messdaten laut Export · Herkunft fachlich prüfen"
    )
    lines = [
        "# P-CAN3 · AP09",
        "",
        f"**{origin}**",
        "",
        f"SHA-256 `{result['sha256']}`",
        "",
        f"Lokale Prüfung **{result['status']}** · IT-18, G2 und Fahrfreigabe bleiben offen.",
        "",
        "| Prüfung | Urteil | Beobachtung |",
        "|---|---|---|",
    ]
    for name, row in result["checks"].items():
        detail = row["detail"].replace("|", r"\|").replace("\n", " ")
        lines.append(f"| {name} | {row['status']} | {detail} |")
    lines.extend(
        ["", "T-11 ist ein Vorschlag für G2. Die Berechnung belegt keine PWM oder Bewegung."]
    )
    return "\n".join(lines)


def main() -> int:
    """Erzeuge ein Formular oder prüfe einen synthetischen bzw. aufgezeichneten Lauf."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("init", "demo", "check"))
    parser.add_argument("path", type=Path)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--sha256", help="Erwartete SHA-256-Prüfsumme für check")
    args = parser.parse_args()
    if args.sha256 and args.operation != "check":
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
