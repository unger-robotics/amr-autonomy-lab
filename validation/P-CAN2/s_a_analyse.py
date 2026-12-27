#!/usr/bin/env python3
"""Werte eine passive candump-Aufnahme als S-A-Diagnose oder T-10 aus.

Die Host-Zeitstempel des Pi entstehen beim Empfang über SPI. Sie belegen
weder den Sendezeitpunkt noch den internen Reglertakt. --t10 erfordert
das tatsächlich geflashte Versionspaar und den vollständigen Messordner.
"""

import argparse
import bisect
import json
import re
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[2]
if __name__ == "__main__":
    sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "amr/scripts")]

import can_telemetry as telemetry  # noqa: E402
import can_timing as timing  # noqa: E402

CAN_ERR_FLAG = 0x20000000
CAN_ERR_CRTL = 0x00000004
CAN_ERR_CRTL_RX_OVERFLOW = 0x01
LINE = re.compile(
    r"^\((\d+)\.(\d{1,6})\)\s+(\S+)\s+([0-9A-Fa-f]{3}|[0-9A-Fa-f]{8})#([0-9A-Fa-f]{0,16})$"
)


def read_log(
    path: Path, interface: str | None = None
) -> tuple[list[timing.Frame], list[timing.Frame]]:
    """Lies das klassische CAN-Format strikt, ohne Lücken oder Zeitrücksprünge zu verdecken."""
    frames: list[timing.Frame] = []
    errors: list[timing.Frame] = []
    previous_us = -1
    with path.open(encoding="ascii") as source:
        for number, line in enumerate(source, 1):
            match = LINE.fullmatch(line.strip())
            if not match:
                raise ValueError(f"{path.name} Zeile {number} ist kein klassischer CAN-Frame")
            seconds, fraction, device, identifier, payload = match.groups()
            interface = interface or device
            received_at_us = int(seconds) * 1_000_000 + int(fraction.ljust(6, "0"))
            if device != interface or received_at_us < previous_us:
                raise ValueError(f"Falsche Schnittstelle oder Zeitfolge in Zeile {number}")
            previous_us = received_at_us
            frame_id = int(identifier, 16)
            if not frame_id & CAN_ERR_FLAG and (len(identifier) != 3 or frame_id > 0x7FF):
                raise ValueError(f"Keine Standardkennung in Zeile {number}")
            data = bytes.fromhex(payload)
            target = errors if frame_id & CAN_ERR_FLAG else frames
            target.append((received_at_us, frame_id, len(data), data))
    return frames, errors


def read_stats(base: Path) -> dict[str, int]:
    """Zaehler aus <base>.json (bevorzugt) oder <base>.txt lesen."""
    stats: dict[str, int] = {}
    json_path = Path(f"{base}.json")
    txt_path = Path(f"{base}.txt")
    if json_path.exists():
        link = json.loads(json_path.read_text())[0]
        rx = link.get("stats64", {}).get("rx", {})
        stats["rx_packets"] = rx.get("packets")
        stats["rx_errors"] = rx.get("errors")
        stats["rx_over_errors"] = rx.get("over_errors")
        stats["rx_dropped"] = rx.get("dropped")
        xstats = link.get("linkinfo", {}).get("info_xstats", {})
        for k in (
            "bus_error",
            "restarts",
            "arbitration_lost",
            "error_warning",
            "error_passive",
            "bus_off",
        ):
            stats[k] = xstats.get(k)
    stats = {key: value for key, value in stats.items() if type(value) is int and value >= 0}
    if txt_path.exists():
        txt = txt_path.read_text()
        for k, v in re.findall(r"^(\w+)=(\d+)$", txt, re.M):
            stats.setdefault(k, int(v))
        # Zeile "re-started bus-errors arbit-lost error-warn error-pass bus-off", Werte darunter
        m = re.search(
            r"re-started\s+bus-errors\s+arbit-lost\s+error-warn\s+error-pass\s+bus-off\s*\n"
            r"\s*(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)",
            txt,
        )
        if m:
            for k, v in zip(
                (
                    "restarts",
                    "bus_error",
                    "arbitration_lost",
                    "error_warning",
                    "error_passive",
                    "bus_off",
                ),
                m.groups(),
                strict=True,
            ):
                stats.setdefault(k, int(v))
    return stats


def percentile(values: list[float], percent: int) -> float:
    """Bestimme die empirische Quantilposition für die Diagnose."""
    if not values:
        raise ValueError("Keine Empfangsabstände")
    s = sorted(values)
    k = min(len(s) - 1, max(0, int(round(percent / 100 * (len(s) - 1)))))
    return s[k]


def print_counter_deltas(out: Path) -> None:
    """Zeige die Rohzähler neben ihren Differenzen."""
    before = read_stats(out / "stats_before")
    after = read_stats(out / "stats_after")
    if not before or not after:
        print("(stats_before/after fehlen: Zaehler-Deltas uebersprungen)\n")
        return
    print("## Zaehler-Deltas (nachher - vorher)\n")
    print("| Zaehler | vorher | nachher | Delta |\n| --- | --- | --- | --- |")
    keys = (
        "rx_packets",
        "rx_errors",
        "rx_over_errors",
        "rx_fifo_errors",
        "rx_missed_errors",
        "rx_dropped",
        "bus_error",
        "arbitration_lost",
        "error_warning",
        "error_passive",
        "bus_off",
        "restarts",
    )
    for k in keys:
        if k not in before or k not in after:
            continue
        print(f"| {k} | {before[k]} | {after[k]} | {after[k] - before[k]} |")
    print()


def print_per_id(frames: list[timing.Frame], duration_s: float, profile: str) -> None:
    """Beschreibe die Raten auch bei fehlenden IDs. Nur T-10 bewertet den Zyklusverlust."""
    specs = telemetry.frame_specs(profile)
    per_id: dict[int, list[int]] = defaultdict(list)
    for received_at_us, frame_id, _, _ in frames:
        per_id[frame_id].append(received_at_us)
    print("## Empfang am Pi einschließlich Ereignissen und Randframes\n")
    print("| ID | Soll [Hz] | Sollzyklen | Empfang | Median [ms] | p99 [ms] | Maximum [ms] |")
    print("|---|---|---|---|---|---|---|")
    for frame_id in sorted(per_id.keys() | specs.keys()):
        times = per_id[frame_id]
        gaps_ms = [(right - left) / 1000 for left, right in zip(times, times[1:], strict=False)]
        spec = specs.get(frame_id)
        rate_hz = 1000 / spec.period_ms if spec else 0
        count = round(rate_hz * duration_s) if spec else "-"
        details = (
            f"{median(gaps_ms):.1f} | {percentile(gaps_ms, 99):.1f} | {max(gaps_ms):.1f}"
            if gaps_ms
            else "– | – | –"
        )
        print(f"| 0x{frame_id:03X} | {rate_hz or '-'} | {count} | {len(times)} | {details} |")
    bits = sum(47 + 8 * frame[2] for frame in frames)
    print(f"\nBuslast ohne Bitstopfen bei 1 Mbit/s {bits / duration_s / 10000:.2f} %\n")


def count_bursts(frames: list[timing.Frame], window_us: int) -> tuple[int, dict[int, int]]:
    """Zaehlt Fenster mit >= 3 Frames innerhalb window_us; liefert (Anzahl, IDs ab 3. Frame)."""
    bursts = 0
    third: dict[int, int] = {}
    i = 0
    while i < len(frames):
        j = i
        while j + 1 < len(frames) and frames[j + 1][0] - frames[i][0] <= window_us:
            j += 1
        if j - i + 1 >= 3:
            bursts += 1
            for _t, cid, _dlc, _data in frames[i + 2 : j + 1]:
                third[cid] = third.get(cid, 0) + 1
            i = j + 1
        else:
            i += 1
    return bursts, third


def print_bursts(frames: list[timing.Frame], window_us: int) -> None:
    """Burst-Fenster (Kandidaten fuer den 2-Puffer-Ueberlauf des MCP2515)."""
    print("## Burst-Fenster (>= 3 Frames innerhalb Fenster)\n")
    print("| Fenster [us] | Anzahl |\n| --- | --- |")
    for w in sorted({300, 500, 1000, 2000, window_us}):
        print(f"| {w} | {count_bursts(frames, w)[0]} |")
    print()
    _bursts, third = count_bursts(frames, window_us)
    if third:
        print(
            f"| ID als 3. oder spaeterer Frame im Burst ({window_us} us) | Anzahl |\n| --- | --- |"
        )
        for cid, n in sorted(third.items(), key=lambda x: -x[1]):
            print(f"| 0x{cid:03X} | {n} |")
        print()


def print_error_frames(frames: list[timing.Frame], errors: list[timing.Frame]) -> None:
    """Error-Frames zaehlen; bei RX-Ueberlauf die zuletzt empfangene Daten-ID zuordnen."""
    overflow = [
        e
        for e in errors
        if e[1] & CAN_ERR_CRTL and len(e[3]) > 1 and e[3][1] & CAN_ERR_CRTL_RX_OVERFLOW
    ]
    print(
        f"## Error-Frames im Log: {len(errors)}, davon RX-Ueberlauf (CAN_ERR_CRTL_RX_OVERFLOW): {len(overflow)}\n"
    )
    if not overflow:
        return
    # Fuer jeden Ueberlauf: welche Daten-ID kam unmittelbar davor am Pi an
    prev: dict[int, int] = {}
    times = [f[0] for f in frames]
    for t, _cid, _dlc, _data in overflow:
        k = bisect.bisect_right(times, t) - 1
        if k >= 0:
            cid = frames[k][1]
            prev[cid] = prev.get(cid, 0) + 1
    print("| Daten-ID unmittelbar vor dem Ueberlauf-Frame | Anzahl |\n| --- | --- |")
    for cid, n in sorted(prev.items(), key=lambda x: -x[1]):
        print(f"| 0x{cid:03X} | {n} |")
    print()


def metadata(path: Path) -> dict[str, str]:
    """Lies die Vorgaben des Aufnahmeskripts, falls sie vorliegen."""
    if not path.exists():
        return {}
    return dict(line.split("=", 1) for line in path.read_text().splitlines() if "=" in line)


def evaluate_capture(
    path: Path,
    frames: list[timing.Frame],
    errors: list[timing.Frame],
    profile: str,
    events: set[timing.Frame] | None,
) -> timing.Report:
    """Prüfe T-10 mit den echten Zeitgrenzen und den beiden Zählerständen.

    Args:
        path: Messordner mit meta.txt und Zählerpaar.
        frames: Klassische CAN-Datenframes aus dem Log.
        errors: Getrennt erfasste CAN-Fehlerframes.
        profile: Im Messprotokoll bestätigtes Firmwarepaar.
        events: Separat belegte Sofortmeldungen oder None bei unbekannter Herkunft.

    Returns:
        Einzelurteile für den angegebenen Messlauf.
    """
    meta = metadata(path / "meta.txt")
    duration_s = int(meta.get("duration_s", "0"))
    complete = False
    if frames and meta.get("start") and meta.get("end"):
        start = datetime.fromisoformat(meta["start"])
        end = datetime.fromisoformat(meta["end"])
        # date -Is rundet auf Sekunden ab. Das Log grenzt die Messzeit zusätzlich ein.
        complete = (
            start.tzinfo is not None
            and end.tzinfo is not None
            and duration_s <= (end - start).total_seconds() <= duration_s + 1
            and 0 <= frames[0][0] / 1e6 - start.timestamp() < 1
            and abs(frames[-1][0] / 1e6 - end.timestamp()) < 1
        )
    before = read_stats(path / "stats_before")
    after = read_stats(path / "stats_after")
    deltas = {key: after[key] - before[key] for key in before.keys() & after.keys()}
    return timing.analyze(
        frames,
        duration_s,
        deltas,
        profile,
        events=events,
        error_count=len(errors),
        complete=complete,
    )


def print_timing(report: timing.Report, profile: str) -> None:
    """Gib das Ergebnis als kopierbare Markdown-Tabellen aus."""
    print("## T-10 · Empfang am Pi mit candump -L\n")
    print(
        "Je Sollplatz ±2 ms. Doppelte, zusätzliche und verspätete Frames ersetzen keinen Verlust.\n"
    )
    for node, clock in report.clocks.items():
        state = (
            f"Phase {clock.origin_us:.1f} µs, Drift {(clock.scale - 1) * 1e6:.2f} ppm"
            if clock.valid
            else "Taktlage offen"
        )
        print(f"- {node} · {state}")
    print(
        "\n| ID | Soll | Belegt | Fehlend je 120 s | Verlust [%] | G1-Verlust | NFA-19 | σ [µs] | σ [%] | NFA-15 | Doppelt | Außer Takt | Rand | Ereignisse | DLC-Fehler |"
    )
    print("|---" * 15 + "|")
    specs = telemetry.frame_specs(profile)
    for frame_id, row in report.rows.items():
        missing = " / ".join(map(str, row.missing))
        deviation = row.deviation_us
        jitter_columns = (
            "– | –"
            if deviation is None
            else f"{deviation:.3f} | {deviation / (10 * specs[frame_id].period_ms):.4f}"
        )
        loss_percent = 100 * sum(row.missing) / row.expected
        events = "unklar" if row.ambiguous else str(row.events)
        print(
            f"| 0x{frame_id:03X} | {row.expected} | {row.matched} | {missing} | {loss_percent:.5f} | "
            f"{row.loss} | {row.nfa19} | {jitter_columns} | {row.nfa15} | {row.duplicates} | "
            f"{row.off_grid} | {row.outside} | {events} | {row.invalid} |"
        )
    print(
        f"\n**G1-CAN für diesen Lauf · {report.g1_can}**. Das Gesamtgate bleibt separat zu prüfen.\n"
    )
    for frame_id, count in sorted(report.other.items()):
        print(f"- 0x{frame_id:03X} außerhalb des periodischen Profils · {count} Frames")
    for issue in report.issues:
        print(f"- {issue}")


def main() -> int:
    """Trenne beschreibende S-A-Diagnose und T-10 mit verbindlichem Rückgabecode."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--window-us", type=int, default=1000)
    parser.add_argument("--t10", action="store_true", help="T-10 mit Messprotokoll auswerten")
    versions = parser.add_mutually_exclusive_group()
    versions.add_argument("--fw42", action="store_true", help="Historischer Stand 4.2.0/3.2.0")
    versions.add_argument("--profile", choices=telemetry.PROFILES)
    evidence = parser.add_mutually_exclusive_group()
    evidence.add_argument(
        "--no-events", action="store_true", help="Ereignisfreiheit ist im Versuch belegt"
    )
    evidence.add_argument(
        "--event-log", type=Path, help="Unabhängig identifizierte Sofortmeldungen im candump-Format"
    )
    args = parser.parse_args()
    if args.window_us <= 0:
        parser.error("Die Fensterbreite muss positiv sein")
    if args.t10 and not (args.profile or args.fw42):
        parser.error("T-10 erfordert das geflashte Versionspaar mit --profile")
    profile = telemetry.FW42 if args.fw42 else args.profile or telemetry.CURRENT
    meta = metadata(args.path / "meta.txt")
    frames, errors = read_log(args.path / "candump.log", meta.get("interface"))
    duration_s = float(meta.get("duration_s", 0))
    if duration_s <= 0 and not args.t10 and len(frames) > 1:
        duration_s = (frames[-1][0] - frames[0][0]) / 1e6
    if duration_s <= 0:
        raise ValueError("Messdauer fehlt")
    print(f"# S-A Auswertung · {args.path.name} · Firmware {profile}\n")
    print(
        f"{len(frames)} Datenframes in {duration_s:g} s. Quelle sind Empfangszeitstempel am Pi.\n"
    )
    print_counter_deltas(args.path)
    print_per_id(frames, duration_s, profile)
    print_bursts(frames, args.window_us)
    print_error_frames(frames, errors)
    if not args.t10:
        print("Nur Diagnose. Zyklusprüfung mit --t10 und --profile starten.")
        return 0
    events: set[timing.Frame] | None = set() if args.no_events else None
    if args.event_log:
        extra, invalid = read_log(args.event_log, meta.get("interface"))
        if not extra or invalid or len(set(extra)) != len(extra):
            raise ValueError("Ereignisnachweis leer oder mehrdeutig")
        events = set(extra)
    report = evaluate_capture(args.path, frames, errors, profile, events)
    print_timing(report, profile)
    return {"PASS": 0, "FAIL": 1, "INCOMPLETE": 2}[report.g1_can]


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (
        ValueError,
        OSError,
        KeyError,
        IndexError,
        TypeError,
        AttributeError,
        OverflowError,
    ) as error:
        print(f"INCOMPLETE · {error}", file=sys.stderr)
        sys.exit(2)
