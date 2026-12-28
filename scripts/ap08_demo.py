"""Erzeuge ausschließlich künstliche AP08-Rohspuren ohne Hardware und ohne Netzwerk."""

import json
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ap08_checks import DURATION_US, PUBLISHER, Row
from can_layout import PERIODIC


def write_rows(path: Path, rows: Iterable[Row]) -> None:
    """Schreibe jede Beobachtung als eigene JSON-Zeile in eine neue Datei."""
    with path.open("x", encoding="utf-8") as stream:
        for row in rows:
            print(json.dumps(row, allow_nan=False), file=stream)


def _start(condition: str) -> Row:
    """Bilde eine gemeinsame monotone Messuhr nach."""
    return {
        "kind": "start",
        "clock": "monotonic",
        "condition": condition,
        "t_us": 0,
        "uncertainty_us": 0,
    }


def _end(end_us: int) -> Row:
    """Beende das synthetische Messfenster."""
    return {"kind": "end", "t_us": end_us, "complete": True}


def ground() -> list[Row]:
    """Erzeuge zehn Minuten separate Radodometrie und Kantenmeldungen.

    Returns:
        Synthetische Messwerte mit 20 Hz ohne Fahrtvorgabe.
    """
    rows = [_start("ground")]
    for time_us in range(0, DURATION_US, 50_000):
        rows.append(
            {
                "kind": "odom",
                "t_us": time_us,
                "stamp_ns": (1_000_000 + time_us) * 1000,
                "velocity_x_mps": 0.0,
                "yaw_rate_radps": 0.0,
            }
        )
        rows.append({"kind": "cliff", "t_us": time_us, "active": False})
    return [*rows, _end(DURATION_US)]


def edge(delay_us: int = 1700) -> list[Row]:
    """Erzeuge einen separaten Wechsel von frei zu gesperrt und zurück."""
    return [
        _start("edge"),
        {"kind": "cliff", "t_us": 1, "active": False},
        {"kind": "cmd", "t_us": 2, "velocity_x_mps": 0.1, "yaw_rate_radps": 0},
        {"kind": "cliff", "t_us": 10_000, "active": True},
        {"kind": "cmd", "t_us": 10_000 + delay_us, "velocity_x_mps": 0, "yaw_rate_radps": 0},
        {"kind": "cliff", "t_us": 200_000, "active": False},
        _end(250_000),
    ]


def direct() -> Row:
    """Erzeuge einen eindeutig zugeordneten Messpin-Versuch auf einer Analysatoruhr."""
    return {
        "trigger": "first_positive_0x120_end",
        "endpoint": "drive_inhibit",
        "ros_active": False,
        "clock": "analyzer",
        "resolution_us": 10,
        "uncertainty_us": 50,
        "sensor_us": 1000,
        "frame_end_us": 2000,
        "inhibit_us": 7300,
        "pwm_left_zero_us": 7800,
        "pwm_right_zero_us": 8000,
        "enabled_before": True,
        "both_inhibited": True,
    }


def priority() -> list[Row]:
    """Erzeuge 100 Konflikte in wechselnder Eingangsreihenfolge.

    Returns:
        Je 50 Fälle mit direkter Antwort und unterdrückter Nav2-Vorgabe.
    """
    rows = [_start("priority")]
    for index in range(100):
        base_us = index * 1_000_000
        rows.append({"kind": "publishers", "t_us": base_us, "names": PUBLISHER.copy()})
        rows.append({"kind": "cliff", "t_us": base_us + 1, "active": False})
        manual = ((30_000, "joystick", -0.1), (35_000, "cmd", -0.1))
        inputs: tuple[tuple[int, str, float], ...]
        if index % 2 == 0:
            inputs = ((20_000, "navigation", 0.1), (25_000, "cmd", 0.1), *manual)
        else:
            inputs = (*manual, (40_000, "navigation", 0.1))
        for delta_us, kind, speed_mps in inputs:
            rows.append(
                {
                    "kind": kind,
                    "velocity_x_mps": speed_mps,
                    "yaw_rate_radps": 0,
                    "t_us": base_us + delta_us,
                }
            )
        rows.append({"kind": "cliff", "t_us": base_us + 50_000, "active": True})
        for delta_us, kind, speed_mps in (
            (51_000, "cmd", 0),
            (60_000, "joystick", -0.1),
            (70_000, "navigation", 0.1),
        ):
            rows.append(
                {
                    "kind": kind,
                    "velocity_x_mps": speed_mps,
                    "yaw_rate_radps": 0,
                    "t_us": base_us + delta_us,
                }
            )
        rows.append({"kind": "cliff", "t_us": base_us + 100_000, "active": False})
        rows.append({"kind": "publishers", "t_us": base_us + 500_000, "names": PUBLISHER.copy()})
    commands = (row for row in rows if row["kind"] == "cmd")
    for seq, row in enumerate(commands, start=1):
        row.update(publisher_gid="01" * 16, publication_seq=seq)
    return [*rows, _end(100_000_000)]


def controls(duration_us: int = DURATION_US) -> list[Row]:
    """Erzeuge modellierte Bedienereignisse ab dem gemeinsamen Start.

    Args:
        duration_us: Eine Sekunde für den Kurzexport oder 600 s für die Demo.

    Returns:
        Befehls- und Servopaare sowie Heartbeats der steuernden Sitzung.
    """
    rows: list[Row] = [
        {"kind": "heartbeat", "t_us": t, "session": "driver"}
        for t in range(0, duration_us, 200_000)
    ]
    for index, start_us in enumerate(range(0, duration_us, 6_000_000)):
        command = {"velocity_x_mps": 0.1 if index % 2 == 0 else -0.1, "yaw_rate_radps": 0.0}
        rows.extend(
            [
                {**command, "kind": "cmd_tx", "seq": index, "t_us": start_us, "session": "driver"},
                {
                    **command,
                    "kind": "cmd_rx",
                    "endpoint": "/cmd_vel",
                    "seq": index,
                    "t_us": start_us + 15_000,
                },
            ]
        )
    for index, start_us in enumerate(range(0, duration_us, 100_000)):
        target = {"pan_deg": 90 + index % 2, "tilt_deg": 90}
        rows.extend(
            [
                {**target, "kind": "servo_tx", "seq": index, "t_us": start_us, "session": "driver"},
                {
                    **target,
                    "kind": "servo_rx",
                    "seq": index,
                    "t_us": start_us + 8000,
                    "endpoint": "sensor_ecu",
                },
            ]
        )
    return rows


def deadman() -> list[Row]:
    """Trenne Schweigen, Zuschauer und Verbindungstrennung von der Lastspur."""
    return [
        {
            "case": name,
            "heartbeat_us": 1000,
            "command_us": 500,
            "viewer_us": 50000 if name == "viewer" else None,
            "zero_us": 350_000,
            "zero_topic": "/cmd_vel",
            "moving_before": True,
            "load_active": True,
        }
        for name in ("silent", "viewer", "disconnect")
    ]


def health() -> list[Row]:
    """Simuliere die Diagnose mit separaten Ausfallmarken und anschließender Wiederkehr."""
    rows = [_start("health")]
    states = {"drive": "OK", "sensor": "OK"}
    for index, lost in enumerate([[], ["sensor"], [], ["drive"], [], ["drive", "sensor"], []]):
        start_us = index * 5_000_000
        rows.append({"kind": "marker", "t_us": start_us, "lost": lost})
        for delta_us in range(0, 5_000_000, 500_000):
            if delta_us >= (3_000_000 if lost else 0):
                states = {key: "ECU_LOST" if key in lost else "OK" for key in states}
            ages = {
                f"0x{key:03X}": delta_us / 1000 if spec.node in lost else 1
                for key, spec in PERIODIC.items()
            }
            rows.append(
                {
                    "kind": "health",
                    "t_us": start_us + delta_us,
                    "report": {
                        "heartbeat": states,
                        "frame_age_ms": ages,
                        "bus_state": "NO_ERROR_OBSERVED",
                        "passive": True,
                        "error_filter": True,
                        "reader_failed": False,
                        "queue_drops": 0,
                    },
                }
            )
    return [*rows, _end(35_000_000)]


def _shadow(signals: list[str], path: str) -> Iterable[Row]:
    """Liefere eindeutig markierte Werte einschließlich eines künstlichen Leistungskanals."""
    for name in signals:
        for index in range(20):
            value: Any = 0 if name in {"cliff_detected", "battery_shutdown", "heading"} else 1
            if name == "heading" and path == "reference":
                value = {"source_rad": 0, "quaternion_xyzw": [0, 0, 0, 1]}
            yield {
                "run_id": "demo",
                "boot_id": "synthetic",
                "source_cycle": index + 1,
                "signal": name,
                "value": value,
                "t_source": "synthetic",
                "path": path,
                "clock_id": "pi-monotonic",
                "received_at_us": index * 1_000_000 + (20_000 if path == "can" else 0),
            }


def origin(profile: str, epoch_s: int) -> Row:
    """Kennzeichne den gemeinsamen Zeitbezug einer künstlichen Aufnahme.

    Args:
        profile: Lastprofil A1 oder A2.
        epoch_s: Zugehöriger Start aus der synthetischen CAN-Aufnahme.

    Returns:
        Modellierte Zeitachse mit Zuordnung zur Demo.
    """
    return {
        "kind": "origin",
        "run_id": "demo",
        "profile": profile,
        "epoch_s": epoch_s,
        "duration_us": DURATION_US,
    }


def bus(profile: str, epoch_s: int) -> list[Row]:
    """Erzeuge einen kurzen Analysatorausschnitt mit beiden Sendern.

    Args:
        profile: Zugehöriger Lastfall.
        epoch_s: Beginn des 600-s-Fensters.

    Returns:
        Zwei aufeinanderfolgende CAN-Rahmen mit Zeitmarken am Rahmenanfang.
    """
    return [
        {
            **origin(profile, epoch_s),
            "clock": "analyzer",
            "point": "sof",
            "resolution_us": 1,
            "uncertainty_us": 2,
        },
        {"frame_id": 0x130, "seq": 0, "t_us": 40000},
        {"frame_id": 0x200, "seq": 1, "t_us": 40150},
    ]


def _capture(folder: Path, profile: str, epoch_s: int) -> None:
    """Schreibe einen künstlichen 600-s-Lauf im vorhandenen P-CAN2-Format."""
    folder.joinpath("meta.txt").write_text(
        f"label={profile}\ninterface=can0\nduration_s=600\ndriver=mcp251x\nbittiming=bitrate 1000000\n"
        f"start={datetime.fromtimestamp(epoch_s, UTC).isoformat()}\n"
        f"end={datetime.fromtimestamp(epoch_s + 600, UTC).isoformat()}\n",
        encoding="utf-8",
    )
    for name in ("before", "after"):
        folder.joinpath(f"stats_{name}.txt").write_text(
            "rx_over_errors=0\nbus_error=0\n", encoding="ascii"
        )
    # Beide Sender liegen im selben Takt. Der zweite Frame trifft 150 µs später ein.
    frames = sorted(
        (
            t * 1000 + (150 if spec.node == "drive" else 0) + (130 if key == 0x201 else 0),
            key,
            spec.dlc,
        )
        for key, spec in PERIODIC.items()
        for t in range(spec.offset_ms, 600_000, spec.period_ms)
    )
    with folder.joinpath("candump.log").open("x", encoding="ascii") as stream:
        for time_us, identifier, length in frames:
            print(
                f"({epoch_s + time_us // 1_000_000}.{time_us % 1_000_000:06d}) can0 {identifier:03X}#{'00' * length}",
                file=stream,
            )
    write_rows(
        folder / "load.jsonl",
        (
            {
                "second": i,
                "epoch_s": epoch_s + i,
                "stack": True,
                "detection": profile == "A2",
                "mjpeg": True,
                "overlay": True,
                "gemini": True,
                "operator": True,
            }
            for i in range(600)
        ),
    )


def sample(path: Path) -> None:
    """Schreibe einen künstlichen Formattest ohne abnahmefähiges Laufblatt.

    Args:
        path: Neuer privater Ordner für getrennte Kurzspuren.

    Raises:
        FileExistsError: Der Ordner existiert bereits.
    """
    path.mkdir(mode=0o700, parents=True, exist_ok=False)
    folder = path / "A2"
    folder.mkdir()
    write_rows(path / "direct.jsonl", [direct()])
    for name in ("reference", "can"):
        # Ein kurzer Ausschnitt nach dem Export, keine Rekonstruktion aus dem Ring.
        pairs = list(_shadow(["cliff_detected"], name))[:3]
        for index, row in enumerate(pairs):
            row.update(
                source_cycle=1002 + 10 * index,
                received_at_us=50_000 * index + (1200 if name == "can" else 0),
            )
        write_rows(path / f"{name}.jsonl", pairs)

    epoch_s = 1_700_001_000
    bus_rows = bus("A2", epoch_s)
    bus_rows[0]["duration_us"] = 1_000_000
    write_rows(folder / "bus.jsonl", bus_rows)
    write_controls(folder, epoch_s, 1_000_000, controls(1_000_000))


def write_controls(folder: Path, epoch_s: int, duration_us: int, rows: list[Row]) -> None:
    """Trenne synthetische Pi-Ausgaben und Empfangsmarken am Sensorsteuergerät.

    Args:
        folder: Neuer A2-Profilordner.
        epoch_s: Gemeinsamer Start des Modellversuchs.
        duration_us: Länge des Ausschnitts oder der vollständigen Demo.
        rows: Ereignisse beider Messorte auf der gemeinsamen Modellzeitachse.
    """
    header = {
        **origin("A2", epoch_s),
        "duration_us": duration_us,
        "clock_id": "pi-monotonic",
        "resolution_us": 1,
        "uncertainty_us": 50,
    }
    write_rows(
        folder / "controls.jsonl",
        [header, *(row for row in rows if row["kind"] != "servo_rx")],
    )
    write_rows(
        folder / "servo_rx.jsonl",
        [
            {**header, "boot_id": "synthetic", "point": "servo_cmd_callback"},
            *(row for row in rows if row["kind"] == "servo_rx"),
        ],
    )


def populate(path: Path, signals: list[str]) -> None:
    """Fülle einen neuen Demo-Ordner. Die Binärplatzhalter sind keine Firmware."""
    for name in ("drive", "sensor"):
        path.joinpath(f"{name}.bin").write_bytes(b"AP08-SYNTHETIC-" + name.encode())
    for name, rows in {
        "ground": ground(),
        "edge": edge(),
        "direct": [direct()],
        "priority": priority(),
        "health": [row for row in health() if row["kind"] != "marker"],
        "markers": [row for row in health() if row["kind"] == "marker"],
        "deadman": deadman(),
        "reference": _shadow(signals, "reference"),
        "can": _shadow(signals, "can"),
    }.items():
        write_rows(path / f"{name}.jsonl", rows)
    for index, profile in enumerate(("A1", "A2")):
        _capture(path / profile, profile, 1_700_000_000 + index * 1000)
        write_rows(path / profile / "bus.jsonl", bus(profile, 1_700_000_000 + index * 1000))
    write_controls(path / "A2", 1_700_001_000, DURATION_US, controls())
