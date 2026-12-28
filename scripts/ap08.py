#!/usr/bin/env python3
"""Bereite die getrennte K3- und G1-Prüfung vor und werte vorhandene Spuren offline aus."""

import argparse
import hashlib
import json
import platform
import re
import subprocess
import sys
from collections.abc import Callable
from dataclasses import asdict
from datetime import datetime
from functools import partial
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "amr/scripts"))
sys.path.insert(0, str(ROOT / "validation/P-CAN2"))

import ap08_checks as checks  # noqa: E402
import ap08_demo  # noqa: E402
import can_shadow_test  # noqa: E402
import can_telemetry  # noqa: E402
import s_a_analyse  # noqa: E402
from ap08_checks import Finding, Row, integer, require  # noqa: E402
from ap08_record import read_rows  # noqa: E402

del sys.path[0]

HARDWARE = {
    "host": "Raspberry Pi 5 Model B Rev 1.1 8 GB",
    "can_board": "SBC-CAN01",
    "bitrate_bps": 1_000_000,
    "drive": "XIAO ESP32-S3 #1 / TWAI / SN65HVD230 / Cytron MDD3A",
    "sensor": "XIAO ESP32-S3 #2 / TWAI / SN65HVD230 / MH-B/YL-63 / HC-SR04 / MPU6050 / INA260",
    "servo": "PCA9685 / 2 x MG996R / 6 V",
    "vision": "IMX296 / Hailo-8L / YOLOv8",
    "lidar": "RPLIDAR A1",
}
SIGNALS = [
    "range_front",
    "cliff_detected",
    "accel_x",
    "accel_y",
    "accel_z",
    "gyro_z",
    "heading",
    "battery_voltage",
    "battery_current",
    "battery_power",
    "battery_shutdown",
]
DBC = "hardware/can-bus/amr_vehicle.dbc"
TOOLS = [
    "amr/docker/Dockerfile",
    "amr/docker/docker-compose.yml",
    "amr/pi5/ros2_ws/src/my_bot/launch/full_stack.launch.py",
    "amr/scripts/dashboard_bridge.py",
    "scripts/ap08.py",
    "scripts/ap08_checks.py",
    "scripts/ap08_record.py",
    "scripts/ap08_demo.py",
    "scripts/can_timing.py",
    "amr/scripts/can_telemetry.py",
    "amr/scripts/can_layout.py",
    "amr/scripts/can_shadow_test.py",
    "amr/scripts/can_health.py",
    "amr/scripts/can_bridge_node.py",
    "amr/scripts/cliff_safety_node.py",
    "amr/mcu_firmware/common/source_trace.hpp",
    "validation/P-CAN2/s_a_analyse.py",
    "validation/P-CAN2/s_a_vorher.sh",
    DBC,
]
INPUT_ERRORS = (ValueError, TypeError, KeyError, IndexError, OSError, AttributeError, OverflowError)


def _sha(path: Path) -> str:
    """Bestimme die SHA-256-Prüfsumme der unveränderten Dateibytes."""
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _git(*arguments: str) -> bytes:
    """Lies den Softwarestand im Projekt und vermeide Änderungen am Index."""
    return subprocess.check_output(["git", "--no-optional-locks", *arguments], cwd=ROOT)


def _software() -> Row:
    """Binde Git-Stand, lokale Abweichung und Messwerkzeuge an den Lauf."""
    return {
        "commit": _git("rev-parse", "HEAD").decode().strip(),
        "dirty": bool(_git("status", "--porcelain")),
        "diff_sha256": hashlib.sha256(_git("diff", "--binary", "HEAD")).hexdigest(),
        "untracked": _git(
            "ls-files", "--others", "--exclude-standard", "--", "amr", "hardware/can-bus", "scripts"
        )
        .decode()
        .splitlines(),
        "host": platform.platform(),
        "python": platform.python_version(),
        "tools": {name: _sha(ROOT / name) for name in TOOLS},
    }


def _write(path: Path, payload: Row) -> None:
    """Lege ein neues Protokoll an und verweigere das Überschreiben."""
    with path.open("x", encoding="utf-8") as stream:
        print(json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False), file=stream)


def _json(path: Path) -> Row:
    """Lies eine einzelne Objektdatei."""
    data = json.loads(path.read_text(encoding="utf-8"))
    require(isinstance(data, dict), f"{path.name} enthält kein Objekt")
    return data


def _rows(path: Path) -> list[Row]:
    """Lies eine vollständige Zeitspur ohne stilles Verwerfen von Fehlern."""
    with path.open(encoding="utf-8") as stream:
        return list(read_rows(stream))


def _inventory(path: Path) -> dict[str, str]:
    """Erfasse alle regulären Eingaben und verwerfe Verweise auf fremde Daten."""
    result = {}
    for item in sorted(path.rglob("*")):
        require(not item.is_symlink(), "Keine Symlinks im Messordner")
        if item.is_dir() or item == path / "sha256.json":
            continue
        require(item.is_file(), "Nur reguläre Dateien im Messordner")
        result[item.relative_to(path).as_posix()] = _sha(item)
    return result


def seal(path: Path) -> None:
    """Schreibe einmalig das Prüfsummenverzeichnis für einen abgeschlossenen Lauf."""
    require((path / "run.json").is_file(), "Laufbeschreibung fehlt")
    _write(path / "sha256.json", _inventory(path))


def prepare(path: Path, *, synthetic: bool) -> None:
    """Erstelle einen neuen Lauf mit Formular oder vollständigen Testdaten.

    Args:
        path: Neuer privater Ordner für Aufnahmen und Konfiguration.
        synthetic: Erzeuge nur auf ausdrücklichen Wunsch künstliche Testdaten.

    Raises:
        FileExistsError: Der Zielordner ist bereits vorhanden.
    """
    software = _software()
    path.mkdir(mode=0o700, parents=True, exist_ok=False)
    for profile in ("A1", "A2"):
        (path / profile).mkdir()
    run: Row = {
        "mode": "synthetic" if synthetic else "vehicle",
        "software": software,
        "run_id": uuid4().hex,
        "installation": {
            "pi_commit": "",
            "pi_diff_sha256": "",
            "dbc_sha256": "",
            "image_ref": "",
            "start_arguments": "",
            **{
                node: {"commit": "", "sha256": "", "trace_enabled": None, "flash_log_sha256": ""}
                for node in ("drive", "sensor")
            },
        },
        "operator": "",
        "date": "",
        "platform": "",
        "firmware_profile": "",
        "image_sha256": "",
        "hardware": HARDWARE,
        "hardware_verified": False,
        "controller": "MCP2515",
        "driver": "mcp251x",
        "bit_timing": "",
        "ground_surface": "",
        "stationary": False,
        "clock_alignment": "",
        "owner": "",
        "deadline_us": None,
        "scope_confirmed": False,
        "overlap_us": None,
        "overlap_probe_sha256": "",
        "events": {"A1": "", "A2": ""},
        "controller_decision": "D-01 MCP2515",
        "power_source": "bench_supply",
        "battery_disconnected": None,
        "cable_length_m": None,
    }
    if synthetic:
        run.update(
            run_id="demo",
            operator="Simulation",
            date="2026-12-27",
            platform="synthetic",
            power_source="synthetic",
            hardware_verified=True,
            firmware_profile=can_telemetry.CURRENT,
            image_sha256="0" * 64,
            controller="MCP2515",
            driver="mcp251x",
            bit_timing="bitrate 1000000",
            ground_surface="simuliert",
            stationary=True,
            clock_alignment="gemeinsame Modelluhr",
            owner="driver",
            deadline_us=3_000_000,
            scope_confirmed=True,
            overlap_us=500,
            events={"A1": "none", "A2": "none"},
        )
        ap08_demo.populate(path, SIGNALS)
        installation = run["installation"]
        installation.update(
            pi_commit=software["commit"],
            pi_diff_sha256=software["diff_sha256"],
            dbc_sha256=software["tools"][DBC],
            image_ref="synthetic",
            start_arguments="synthetic",
        )
        for node in ("drive", "sensor"):
            installation[node].update(
                commit=software["commit"], sha256=_sha(path / f"{node}.bin"), trace_enabled=True
            )
    _write(path / "run.json", run)
    if synthetic:
        seal(path)


def _installation(path: Path, run: Row) -> None:
    """Vergleiche angegebene Zielstände mit den tatsächlich beigelegten Dateien.

    Args:
        path: Privater Laufordner mit Binärdateien und Flashprotokollen.
        run: Laufblatt mit Messwerkzeugen und getrennt erfasster Installation.

    Raises:
        ValueError: Bei Lücken oder Abweichungen zwischen Angaben und Belegen.
    """
    target = run["installation"]
    software = run["software"]
    require(
        target["pi_commit"] == software["commit"]
        and target["pi_diff_sha256"] == software["diff_sha256"]
        and target["dbc_sha256"] == software["tools"][DBC],
        "Pi-Stand, lokale Änderungen oder DBC abweichend",
    )
    for key in ("image_ref", "start_arguments"):
        require(
            isinstance(target[key], str) and target[key].strip().lower() not in ("", "offen"),
            f"{key} fehlt",
        )
    for node in ("drive", "sensor"):
        build = target[node]
        binary = path / f"{node}.bin"
        require(
            bool(re.fullmatch("[0-9a-f]{40}", build["commit"]))
            and type(build["trace_enabled"]) is bool
            and binary.stat().st_size > 0
            and build["sha256"] == _sha(binary),
            f"{node} ohne passenden Buildbeleg",
        )
        if run["mode"] == "vehicle":
            with binary.open("rb") as stream:
                require(stream.read(14) != b"AP08-SYNTHETIC", "Testdaten im Fahrzeuglauf")
            log = path / f"{node}.flash.log"
            require(
                log.stat().st_size > 0 and build["flash_log_sha256"] == _sha(log),
                f"{node} ohne passenden Flashbeleg",
            )


def _identity(path: Path, run: Row) -> Finding:
    """Prüfe den angegebenen Zielstand getrennt von den Einzelmessungen."""
    for key in (
        "run_id",
        "operator",
        "platform",
        "controller",
        "driver",
        "bit_timing",
        "clock_alignment",
        "owner",
    ):
        require(
            isinstance(run[key], str)
            and run[key].strip().lower() not in ("", "unknown", "unbekannt", "offen"),
            f"{key} fehlt",
        )
    datetime.strptime(run["date"], "%Y-%m-%d")
    require(bool(re.fullmatch("[0-9a-f]{64}", run["image_sha256"])), "Image-Prüfsumme fehlt")
    require(
        run["hardware"] == HARDWARE
        and run["hardware_verified"] is True
        and run["controller"] == "MCP2515"
        and run["driver"] == "mcp251x"
        and bool(re.search(r"\bbitrate\s+1000000\b", run["bit_timing"])),
        "Aufbau oder 1-Mbit/s-Bitzeit nicht bestätigt",
    )
    require(
        bool(re.fullmatch("[0-9a-f]{40}", run["software"]["commit"]))
        and bool(re.fullmatch("[0-9a-f]{64}", run["software"]["diff_sha256"])),
        "Git-Stand fehlt",
    )
    require(
        run["firmware_profile"] == can_telemetry.CURRENT,
        "Kein Nachweis für das Zielpaar 4.3.0/3.4.1",
    )
    require(
        run["software"]["tools"] == {name: _sha(ROOT / name) for name in TOOLS},
        "DBC oder Messwerkzeuge weichen vom erfassten Stand ab",
    )
    _installation(path, run)
    if run["mode"] == "vehicle":
        require(not run["software"]["untracked"], "Unversionierte Quellen vor dem Lauf klären")
        require(
            run["software"]["dirty"] is False
            or _sha(path / "local.patch") == run["software"]["diff_sha256"],
            "Für den Fahrzeugnachweis fehlt ein reproduzierbarer Git-Stand",
        )
        require(run["run_id"] != "demo" and run["image_sha256"] != "0" * 64, "Demokennung ungültig")
    return Finding("PASS", f"{run['firmware_profile']}, {run['controller']}, {run['bit_timing']}")


def _profile(folder: Path, run: Row) -> Finding:
    """Prüfe Lastprotokoll und CAN-Fenster auf gemeinsame Zeit und Konfiguration."""
    meta = s_a_analyse.metadata(folder / "meta.txt")
    require(
        meta["label"] == folder.name
        and meta["driver"] == run["driver"]
        and meta["bittiming"].strip() == run["bit_timing"].strip()
        and meta["duration_s"] == "600",
        "Profil, Controller, Bitzeit oder Dauer abweichend",
    )
    if run["mode"] == "vehicle":
        require(
            bool(re.fullmatch(r"[a-f0-9]{7,40}", meta["git_commit"]))
            and run["software"]["commit"].startswith(meta["git_commit"])
            and (meta["git_describe"].endswith("-dirty") == run["software"]["dirty"]),
            "Pi-Aufnahme und geprüfter Git-Stand weichen ab",
        )
    start = datetime.fromisoformat(meta["start"])
    require(start.tzinfo is not None, "Zeitzone fehlt")
    rows = _rows(folder / "load.jsonl")
    require(
        all(integer(r["epoch_s"]) == int(start.timestamp()) + integer(r["second"]) for r in rows),
        "Zeitachse der Lastspur stimmt nicht mit CAN überein",
    )
    return checks.load_profile(rows, folder.name)


def _overlap(frames: list[tuple[int, int, int, bytes]], profile: str) -> int:
    """Bestimme den kleinsten beobachteten Empfangsabstand zwischen beiden Sendern."""
    specs = can_telemetry.frame_specs(profile)
    previous = None
    minimum = checks.DURATION_US
    for at_us, frame_id, _, _ in frames:
        if frame_id not in specs:
            continue
        node = specs[frame_id].node
        if previous is not None and previous[0] != node:
            minimum = min(minimum, at_us - previous[1])
        previous = (node, at_us)
    return minimum


def _window(folder: Path, run: Row, name: str) -> list[Row]:
    """Prüfe die Bindung eines Exports an das aufgenommene Lastprofil.

    Args:
        folder: Profilordner mit den ursprünglichen CAN-Metadaten.
        run: Zugehöriges Laufblatt.
        name: Dateiname der Zeitspur.

    Returns:
        Zeilen mit bestätigter Laufkennung, Profil und Zeitursprung.
    """
    start = datetime.fromisoformat(s_a_analyse.metadata(folder / "meta.txt")["start"])
    rows = _rows(folder / name)
    header = rows[0]
    require(
        start.tzinfo is not None
        and header["kind"] == "origin"
        and header["profile"] == folder.name
        and header["run_id"] == run["run_id"]
        and integer(header["epoch_s"]) == int(start.timestamp())
        and integer(header["duration_us"]) == checks.DURATION_US,
        f"{name} nicht im Zeitfenster von {folder.name}",
    )
    return rows


def _bus_evidence(folder: Path, run: Row, nodes: dict[int, str]) -> Finding:
    """Trenne kurze Vorprobe, vereinbarte Grenze und unabhängige Hauptmessung.

    Args:
        folder: Laufprofil A1 oder A2.
        run: Laufblatt mit Freigabe der Messregel.
        nodes: Senderzuordnung aus dem gewählten DBC-Profil.

    Returns:
        Befund zum Lastfall auf der Analysatoruhr.
    """
    frames = _window(folder, run, "bus.jsonl")
    if run["mode"] == "vehicle":
        probe = folder.parent / "bus_probe.jsonl"
        require(
            _sha(probe) == run["overlap_probe_sha256"],
            "Unabhängige CAN-Vorprobe fehlt oder weicht ab",
        )
        sample = _rows(probe)
        header = sample[0]
        duration_us = integer(header["duration_us"])
        lead_s = integer(frames[0]["epoch_s"]) - integer(header["epoch_s"])
        require(
            header["kind"] == "origin"
            and isinstance(header["run_id"], str)
            and header["run_id"].strip() not in ("", "demo", run["run_id"])
            and 0 < duration_us < checks.DURATION_US
            and duration_us <= lead_s * 1_000_000,
            "Vorprobe mit eigener Kennung vor dem Hauptfenster erforderlich",
        )
        # Prüfe nur Messpunkt und Senderwechsel. Die Grenze wird erst danach vereinbart.
        checks.bus_spacing(sample, nodes, None)
    return checks.bus_spacing(frames, nodes, run.get("overlap_us"))


def _can(folder: Path, run: Row, details: Row) -> Finding:
    """Nutze die T-10-Logik aus AP06 mit belegtem Ereignisanteil pro Profil."""
    meta = s_a_analyse.metadata(folder / "meta.txt")
    frames, errors = s_a_analyse.read_log(folder / "candump.log", meta["interface"])
    require(bool(frames), "Leere CAN-Aufnahme")
    require(meta["interface"] == "can0", "Unerwartete CAN-Schnittstelle")
    details.setdefault("commands", {})[folder.name] = sorted(
        {f"0x{frame[1]:03X}" for frame in frames if frame[1] in (0x150, 0x400, 0x410)}
    )
    evidence = run["events"][folder.name]
    events = None
    if evidence == "none":
        events = set()
    elif evidence == "marked":
        marked, failures = s_a_analyse.read_log(folder / "events.log", meta["interface"])
        require(
            bool(marked) and not failures and len(marked) == len(set(marked)),
            "Ereignisliste uneindeutig",
        )
        events = set(marked)
    profile = run["firmware_profile"]
    report = s_a_analyse.evaluate_capture(folder, frames, errors, profile, events)
    overlap_us = _overlap(frames, profile)
    details[folder.name] = {f"0x{key:03X}": asdict(row) for key, row in report.rows.items()}
    missing = sum(sum(r.missing) for r in report.rows.values())
    nfa19 = checks.combine([r.nfa19 for r in report.rows.values()])
    nfa15 = checks.combine([r.nfa15 for r in report.rows.values()])
    nodes = {frame_id: spec.node for frame_id, spec in can_telemetry.frame_specs(profile).items()}
    overlap = _checked(lambda: _bus_evidence(folder, run, nodes))

    counters = [s_a_analyse.read_stats(folder / f"stats_{phase}") for phase in ("before", "after")]
    deltas = {
        key: counters[1][key] - counters[0][key]
        if key in counters[0] and key in counters[1]
        else "offen"
        for key in ("rx_over_errors", "bus_error")
    }
    details.setdefault("counters", {})[folder.name] = deltas
    return Finding(
        checks.combine([report.g1_can, overlap.status]),
        f"Δrx_over_errors {deltas['rx_over_errors']}, Δbus_error {deltas['bus_error']}, "
        f"{len(frames)} Frames, {missing} freie Plätze, NFA-19 {nfa19}, NFA-15 {nfa15}, "
        f"Pi-Empfangsabstand {overlap_us} µs, Busbeleg {overlap.status} ({overlap.detail}). "
        + " ".join(report.issues),
    )


def _transport(path: Path, run: Row, details: Row) -> Finding:
    """Prüfe beide AP07-Spuren mit allen vorgegebenen K3-Signalen."""
    result = can_shadow_test.analyze(
        _rows(path / "reference.jsonl"), _rows(path / "can.jsonl"), SIGNALS
    )
    details["IT-10"] = result["signals"]
    require(result["run_ids"] == [run["run_id"]], "Laufkennung stimmt nicht überein")
    require(run["scope_confirmed"] is True, "Signalsatz und Umfang nicht bestätigt")
    problems = [key for key, report in result["signals"].items() if report["status"] != "PASS"]
    return Finding(
        result["status"],
        "Offene oder fehlerhafte Signale " + ", ".join(problems)
        if problems
        else f"{len(SIGNALS)} Signale mit identischem Quellzyklus je Paar",
    )


def _health(path: Path, run: Row) -> Finding:
    """Verbinde unabhängige Marker auf der Pi-Uhr mit der unveränderten ROS-Spur."""
    rows = _rows(path / "health.jsonl")
    marks = _rows(path / "markers.jsonl")
    require(
        rows[0]["kind"] == "start"
        and rows[-1]["kind"] == "end"
        and all(r["kind"] == "health" for r in rows[1:-1]),
        "Ungültige ROS-Spur",
    )
    require(all(r["kind"] == "marker" for r in marks), "Ungültige Ausfallmarken")
    for trace in (marks, rows):
        times = [integer(r["t_us"]) for r in trace]
        require(times == sorted(times), "Ungeordnete Eingabe")
    merged = sorted([*marks, *rows[1:-1]], key=lambda r: r["t_us"])
    return checks.health(
        [rows[0], *merged, rows[-1]],
        set(can_telemetry.frame_specs(run["firmware_profile"])),
        run["deadline_us"],
    )


def _separate(path: Path) -> Finding:
    """Verhindere das Wiederverwenden eines Laufs unter zwei Profilnamen."""
    first, second = [path / name for name in ("A1", "A2")]
    meta_a = s_a_analyse.metadata(first / "meta.txt")
    meta_b = s_a_analyse.metadata(second / "meta.txt")
    times = sorted(
        (datetime.fromisoformat(m["start"]), datetime.fromisoformat(m["end"]))
        for m in (meta_a, meta_b)
    )
    require(
        times[0][1] <= times[1][0] and _sha(first / "candump.log") != _sha(second / "candump.log"),
        "A1 und A2 identisch oder überlappend",
    )
    return Finding("PASS", "Zeitlich getrennte CAN-Aufnahmen")


def _ground(path: Path, run: Row) -> Finding:
    """Ergänze die Messwerte um die unabhängige Bestätigung des Aufbaus.

    Args:
        path: Versiegelter Laufordner mit der Standaufnahme.
        run: Laufblatt mit Untergrund und Bestätigung der Standprüfung.

    Returns:
        T-05 mit Vorrang eines gemessenen Fehlers vor fehlenden Angaben.
    """
    result = checks.ground(_rows(path / "ground.jsonl"))
    surface = run.get("ground_surface")
    if run.get("stationary") is True and isinstance(surface, str) and surface.strip():
        return result
    return Finding(
        checks.combine([result.status, "INCOMPLETE"]),
        f"{result.detail} Bestätigung von Stand oder Untergrund fehlt.",
    )


def _control_window(path: Path, run: Row) -> Finding:
    """Verbinde IT-09 mit der eigenen Empfangsspur am zweiten XIAO.

    Args:
        path: A2-Ordner mit den beiden Zeitspuren.
        run: Zugehöriges Laufblatt.

    Returns:
        Urteil nach Zuordnung von Versand und tatsächlichem Servoempfang.
    """
    origin, *controls = _window(path, run, "controls.jsonl")
    header, *arrivals = _window(path, run, "servo_rx.jsonl")
    for start in (origin, header):
        require(
            start["clock_id"] == "pi-monotonic"
            and 0 < integer(start["resolution_us"]) <= integer(start["uncertainty_us"]),
            "Gemeinsame Messuhr, Auflösung oder Unsicherheit fehlt",
        )
    require(
        header["point"] == "servo_cmd_callback"
        and isinstance(header["boot_id"], str)
        and header["boot_id"].strip() not in ("", "offen")
        and all(row["kind"] != "servo_rx" for row in controls)
        and all(row["kind"] == "servo_rx" for row in arrivals),
        "Servoempfang muss separat am Sensor-XIAO erfasst sein",
    )
    return checks.controls([*controls, *arrivals], run["owner"], origin["uncertainty_us"])


def _power(path: Path, run: Row) -> str:
    """Beschreibe die Versorgung separat, ohne eine Akku- oder Fahrfreigabe abzuleiten."""
    source = run.get("power_source")
    if source == "synthetic":
        return "Versorgung simuliert, keine Messung am Fahrzeug"
    if source == "battery":
        return "Akkubetrieb laut Protokoll. Ladezustand im Dashboard geschätzt. OP-13 bleibt offen."
    if source != "bench_supply" or run.get("battery_disconnected") is not True:
        return "Netzteilbetrieb mit abgeklemmtem Akku unbestätigt. OP-13 für Akkubetrieb beachten."
    length_m = run.get("cable_length_m")
    text = (
        f"Labornetzteil, Akku abgeklemmt, Leitung {length_m} m"
        if length_m
        else "Labornetzteil, Akku abgeklemmt, Leitungslänge offen"
    )
    if not (path / "power.jsonl").exists():
        return text + ". Keine ergänzende Spannungsmessung."
    try:
        return text + ". " + checks.power_summary(_rows(path / "power.jsonl"))
    except INPUT_ERRORS as error:
        return text + f". Spannungsmessung unvollständig ({error})"


def _monitor(path: Path) -> str:
    """Werte die optionale Messspur des eingebauten Stromsensors getrennt aus."""
    if not (path / "battery.jsonl").exists():
        return "Keine zusätzliche INA260-Spur"
    try:
        return checks.battery_summary(_rows(path / "battery.jsonl"))
    except INPUT_ERRORS as error:
        return f"INA260-Spur unvollständig ({error})"


def _commands(details: Row) -> Finding:
    """Prüfe die Aufnahmen getrennt vom CAN-Verlust auf Fahrkommandos."""
    commands = details.get("commands", {})
    if any(commands.values()):
        return Finding("FAIL", f"Kommandos im passiven Betrieb erkannt {commands}")
    require(set(commands) == {"A1", "A2"}, "CAN-Aufnahmen fehlen")
    return Finding(
        "PASS", "Kein 0x400, 0x150 oder 0x410 in beiden Aufnahmen. Wirksamkeit separat prüfen"
    )


def _checked(action: Callable[[], Finding]) -> Finding:
    """Lasse unvollständige Teilaufnahmen offen und prüfe weitere Teile unabhängig."""
    try:
        return action()
    except INPUT_ERRORS as error:
        return Finding("INCOMPLETE", str(error))


def evaluate(path: Path) -> Row:
    """Prüfe den unveränderten Eingabestand und bewerte die beiden Prüfgruppen.

    Args:
        path: Laufordner mit unveränderten Eingaben und sha256.json.

    Returns:
        Einzelbefunde, technische Gruppenurteile und stets offene Freigabe.

    Raises:
        ValueError: Bei fehlender Versiegelung oder geänderten Dateien.
    """
    require(
        not path.is_symlink() and (path / "sha256.json").is_file(), "Prüfsummenverzeichnis fehlt"
    )
    inventory = _inventory(path)
    require(inventory == _json(path / "sha256.json"), "Prüfsumme oder Dateiliste stimmt nicht")
    run = _json(path / "run.json")
    require(run["mode"] in ("vehicle", "synthetic"), "Unbekannte Datenherkunft")
    details: Row = {}
    identity = _checked(lambda: _identity(path, run))
    k3 = {
        "T-05": _checked(lambda: _ground(path, run)),
        "T-07": _checked(lambda: checks.cliff_stop(_rows(path / "edge.jsonl"))),
        "IT-08": _checked(lambda: checks.direct_stop(_rows(path / "direct.jsonl"))),
        "IT-10": _checked(lambda: _transport(path, run, details)),
        "SA-15 / SIA-18": _checked(lambda: _health(path, run)),
        "IT-18": _checked(lambda: checks.priority(_rows(path / "priority.jsonl"))),
    }
    g1 = {"Messfenster": _checked(lambda: _separate(path))}
    for name in ("A1", "A2"):
        g1[f"Last {name}"] = _checked(partial(_profile, path / name, run))
        g1[f"T-10 {name}"] = _checked(partial(_can, path / name, run, details))
    k3["Passiver CAN-Betrieb"] = _checked(lambda: _commands(details))
    g1["IT-09 Last"] = _checked(lambda: _control_window(path / "A2", run))
    g1["IT-09 Ausfall"] = _checked(lambda: checks.deadman(_rows(path / "deadman.jsonl")))
    return {
        "mode": run["mode"],
        "release": "OPEN",
        "power_note": _power(path, run),
        "monitor": _monitor(path),
        "run": run,
        "inventory": inventory,
        "k3": checks.combine([identity.status, *(r.status for r in k3.values())]),
        "g1": checks.combine([identity.status, *(r.status for r in g1.values())]),
        "checks": {
            name: asdict(result) for name, result in {"Stand": identity, **k3, **g1}.items()
        },
        "details": details,
    }


def _cell(value: object) -> str:
    """Halte mehrzeilige Diagnosen in einer einzigen Tabellenzelle."""
    return str(value).strip().replace("|", r"\|").replace("\n", " ")


def render(result: Row) -> str:
    """Erzeuge ein Markdown-Protokoll mit Einzelbefunden und getrennten Teilurteilen.

    Args:
        result: Ergebnis des geprüften, versiegelten Laufordners.

    Returns:
        Markdown mit Herkunft, Grenzprüfungen, Signalpaaren und CAN-Fenstern.
    """
    run = result["run"]
    software = run.get("software")
    commit = software.get("commit", "offen") if isinstance(software, dict) else "offen"
    origin = (
        "SYNTHETISCH · kein Fahrzeugnachweis"
        if result["mode"] == "synthetic"
        else "Fahrzeugdaten laut Laufprotokoll"
    )
    lines = [
        "# AP08 · Messauswertung",
        "",
        f"**{origin}**",
        "",
        f"Lauf {_cell(run.get('run_id'))} · {_cell(run.get('date'))} · {len(result['inventory'])} Eingaben gemäß `sha256.json`",
        "",
        f"Git `{_cell(commit)}` · Konfiguration `run.json`",
        "",
        f"Image-SHA-256 `{_cell(run.get('image_sha256') or 'offen')}`",
        "",
        *(
            f"{node}-SHA-256 `{result['inventory'].get(node + '.bin', 'offen')}`"
            for node in ("drive", "sensor")
        ),
        "",
        f"Technische Teilprüfungen · K3 **{result['k3']}** · G1 **{result['g1']}**",
        "",
        "Freigabe OPEN. Dieser Lauf ändert D-01 nicht. Die fachliche Abnahme steht aus.",
        "",
        _cell(result["power_note"]),
        "",
        _cell(result["monitor"]),
        "",
        "| Prüfung | Urteil | Messwert oder Grund |",
        "|---|---|---|",
    ]
    for name, finding in result["checks"].items():
        lines.append(f"| {name} | {finding['status']} | {_cell(finding['detail'])} |")
    for profile in ("A1", "A2"):
        if profile not in result["details"]:
            continue
        lines.extend(
            [
                "",
                f"## {profile} · T-10",
                "",
                "| ID | Soll | Belegt | Fehlend je 120 s | G1-Verlust | NFA-19 | σ in µs | NFA-15 |",
                "|---|---:|---:|---|---|---|---:|---|",
            ]
        )
        for key, row in result["details"][profile].items():
            windows = " / ".join(map(str, row["missing"]))
            deviation = "offen" if row["deviation_us"] is None else f"{row['deviation_us']:.2f}"
            lines.append(
                f"| {key} | {row['expected']} | {row['matched']} | {windows} | "
                f"{row['loss']} | {row['nfa19']} | {deviation} | {row['nfa15']} |"
            )
    if "IT-10" in result["details"]:
        lines.extend(
            [
                "",
                "## IT-10 · Signalvergleich",
                "",
                "| Signal | Paare | Zeit | Kodierung |",
                "|---|---:|---|---|",
            ]
        )
        for key, row in result["details"]["IT-10"].items():
            lines.append(f"| {key} | {row['matched']} | {row['timing']} | {row['encoding']} |")
    return "\n".join(lines)


def main() -> int:
    """Verarbeite einen lokalen Lauf ohne Verbindung zu Fahrzeug oder Netzwerk."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("init", "sample", "demo", "seal", "check"))
    parser.add_argument("path", type=Path)
    parser.add_argument("--json", action="store_true", help="Ergebnis maschinenlesbar ausgeben")
    args = parser.parse_args()
    try:
        if args.operation == "sample":
            ap08_demo.sample(args.path)
            print(f"SYNTHETISCH · Kurzexport {args.path} · keine Fahrzeugmessung oder Freigabe")
            return 0
        if args.operation in {"init", "demo"}:
            prepare(args.path, synthetic=args.operation == "demo")
        if args.operation == "seal":
            seal(args.path)
        if args.operation in {"init", "seal"}:
            print(f"{args.operation} · {args.path} · keine Freigabe")
            return 0
        result = evaluate(args.path)
        print(
            json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2)
            if args.json
            else render(result)
        )
        return {"PASS": 0, "FAIL": 1, "INCOMPLETE": 2}[checks.combine([result["k3"], result["g1"]])]
    except (*INPUT_ERRORS, subprocess.CalledProcessError) as error:
        print(f"INCOMPLETE · {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
