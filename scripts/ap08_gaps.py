#!/usr/bin/env python3
"""Untersuche Zeitlücken der AP08-Standaufnahmen offline, ohne ein Testurteil zu vergeben."""

import argparse
import hashlib
import json
import sys
from bisect import bisect_left, bisect_right
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path
from statistics import median

import ap08_checks as checks
from ap08_checks import MAX_GAP_US, Row, integer, require
from ap08_record import read_rows


@dataclass(frozen=True)
class Trace:
    """Halte die Empfangszeit je Kanal und die Quellstempel von /odom in Eingangsreihenfolge."""

    start_ns: int
    duration_us: int
    cliff_us: list[int]
    odom_us: list[int]
    stamps_ns: list[int]


def parse_trace(rows: list[Row]) -> Trace:
    """Validiere die Zeitachsen eines vollständigen Beobachtungsfensters.

    Args:
        rows: Dekodierte JSONL-Zeilen einschließlich Start und Ende.

    Returns:
        Beide Empfangsreihen und die eindeutig zugeordneten Odometrie-Zeitstempel.

    Raises:
        ValueError: Bei unbrauchbarer Zeitfolge oder ungeeigneter Versuchsart.
        KeyError: Bei fehlenden Pflichtfeldern.
    """
    duration_us, data = checks._capture(rows)
    require(rows[0]["condition"] in ("ground", "raised"), "Standaufnahme erforderlich")
    require(duration_us > 0 and data[-1]["t_us"] < duration_us, "Ungültiges Messfenster")
    require(all(row["kind"] in ("cliff", "odom", "cmd") for row in data), "Fremder Kanal")
    cliff_us = [row["t_us"] for row in data if row["kind"] == "cliff"]
    odom = [row for row in data if row["kind"] == "odom"]
    require(len(cliff_us) >= 2 and len(odom) >= 2, "Zu wenige Messwerte für beide Kanäle")
    stamps_ns = [integer(row["stamp_ns"]) for row in odom]
    require(
        stamps_ns[0] > 0 and all(b > a for a, b in pairwise(stamps_ns)),
        "Quellstempel müssen positiv sein und streng steigen",
    )
    return Trace(
        integer(rows[0]["start_ns"]),
        duration_us,
        cliff_us,
        [row["t_us"] for row in odom],
        stamps_ns,
    )


def _reception(times_us: list[int], duration_us: int) -> Row:
    """Zähle auch stille Fensterränder, aber ohne erfundene Quellzeit an den Rändern."""
    bounds_us = [0, *times_us, duration_us]
    gaps = [
        {"start_us": start_us, "end_us": end_us, "gap_us": end_us - start_us}
        for start_us, end_us in pairwise(bounds_us)
        if end_us - start_us > MAX_GAP_US
    ]
    return {"count": len(gaps), "max_us": checks._gap_us(times_us, duration_us), "gaps": gaps}


def _odometry(trace: Trace) -> Row:
    """Vergleiche identische und direkt folgende Paare ohne Subtraktion fremder Uhren."""
    receive_us = [b - a for a, b in pairwise(trace.odom_us)]
    source_ns = [b - a for a, b in pairwise(trace.stamps_ns)]
    late = {i for i, dt_us in enumerate(receive_us) if dt_us > MAX_GAP_US}
    sparse = {i for i, dt_ns in enumerate(source_ns) if dt_ns > MAX_GAP_US * 1000}
    # Das Folgeintervall darf kurz oder lang sein. Seine Länge ist das
    # Untersuchungsergebnis und darf die Auswahl der Dreiergruppen nicht bestimmen.
    paired = sorted(i for i in late - sparse if i + 1 < len(source_ns))
    events = [
        {
            "start_us": trace.odom_us[i],
            "receive_us": receive_us[i],
            "source_ns": source_ns[i],
            "next_receive_us": receive_us[i + 1],
            "next_source_ns": source_ns[i + 1],
        }
        for i in paired
    ]
    return {
        "source_count": len(sparse),
        "max_source_ns": max(source_ns),
        "source_gaps": [
            {"start_us": trace.odom_us[i], "gap_ns": source_ns[i]} for i in sorted(sparse)
        ],
        "same_pair": len(late & sparse),
        "next_pair": sum(i + 1 in sparse for i in late),
        "receive_only_with_followup": len(paired),
        "min_next_receive_us": min((receive_us[i + 1] for i in paired), default=None),
        "max_next_receive_us": max((receive_us[i + 1] for i in paired), default=None),
        "median_delta_ns": median(receive_us[i] * 1000 - source_ns[i] for i in paired)
        if paired
        else None,
        "max_abs_two_pair_delta_ns": max(
            (
                abs((receive_us[i] + receive_us[i + 1]) * 1000 - source_ns[i] - source_ns[i + 1])
                for i in paired
            ),
            default=None,
        ),
        "events": events,
    }


def analyze(trace: Trace) -> Row:
    """Trenne Kanalpausen, gemeinsame Empfangspausen und Quellzeitabstände.

    Args:
        trace: Geprüfte Spuren desselben passiven Beobachters.

    Returns:
        Zeitabstände und Fundstellen ohne Zusammenzählen verschiedener Fenster.
    """
    cliff = _reception(trace.cliff_us, trace.duration_us)
    # Nur Werte strikt zwischen den beiden Grenzen belegen zwischenzeitlichen Empfang.
    for gap in cliff["gaps"]:
        gap["odom_inside"] = bisect_left(trace.odom_us, gap["end_us"]) - bisect_right(
            trace.odom_us, gap["start_us"]
        )
    return {
        "duration_us": trace.duration_us,
        "limit_us": MAX_GAP_US,
        "cliff": cliff,
        "odom": _reception(trace.odom_us, trace.duration_us),
        "both_silent": _reception(sorted(trace.cliff_us + trace.odom_us), trace.duration_us),
        "odometry": _odometry(trace),
    }


def compare(first: Trace, second: Trace) -> Row:
    """Vergleiche /odom bei exakt gleichem Quellstempel auf einer gemeinsamen Pi-Uhr.

    Args:
        first: Aufnahme mit dem zu untersuchenden Empfangsabstand.
        second: Parallelaufnahme derselben Quelle und desselben Pi-Boots.

    Returns:
        Dauer der Überlappung, Empfangsversatz und einseitig erfasste Zwischenwerte.
        Positive Werte bedeuten späteren Empfang in der ersten Spur.

    Raises:
        ValueError: Falls die Fenster keine zwei gemeinsamen Stempel enthalten.
    """
    begin_ns = max(first.start_ns, second.start_ns)
    end_ns = min(t.start_ns + t.duration_us * 1000 for t in (first, second))
    require(begin_ns < end_ns, "Keine Überlappung")

    def index(trace: Trace) -> dict[int, int]:
        """Indexiere nur Empfänge innerhalb des gemeinsamen halboffenen Zeitfensters."""
        return {
            stamp_ns: arrival_ns
            for stamp_ns, t_us in zip(trace.stamps_ns, trace.odom_us, strict=True)
            if begin_ns <= (arrival_ns := trace.start_ns + t_us * 1000) < end_ns
        }

    left, right = index(first), index(second)
    shared = sorted(left.keys() & right.keys())
    require(len(shared) >= 2, "Zu wenige identische Quellstempel in der Überlappung")

    def intermediate(own: dict[int, int], peer: dict[int, int]) -> list[Row]:
        """Begrenze einseitige Stempel auf den Bereich zwischen gemeinsamen Ankern."""
        return [
            {"stamp_ns": stamp, "receive_ns": arrival}
            for stamp, arrival in own.items()
            if shared[0] < stamp < shared[-1] and stamp not in peer
        ]

    return {
        "overlap_ns": end_ns - begin_ns,
        "first_only": intermediate(left, right),
        "second_only": intermediate(right, left),
        "matches": len(shared),
        "pairs": [
            {
                "stamp_ns": stamp,
                "first_ns": left[stamp],
                "second_ns": right[stamp],
                "delta_ns": left[stamp] - right[stamp],
            }
            for stamp in shared
        ],
    }


def _load(path: Path) -> tuple[Trace, str]:
    """Berechne den Dateihash über genau die gelesenen Bytes."""
    raw = path.read_bytes()
    trace = parse_trace(list(read_rows(raw.decode("utf-8").splitlines())))
    return trace, hashlib.sha256(raw).hexdigest()


def main() -> int:
    """Schreibe die Diagnose einer Standaufnahme als JSON auf die Standardausgabe."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    parser.add_argument(
        "--same-clock-peer",
        type=Path,
        help="Parallelspur, nur bei bestätigter gleicher Quelle und gleichem Pi-Boot",
    )
    args = parser.parse_args()
    try:
        trace, digest = _load(args.trace)
        report = {"sha256": digest, **analyze(trace)}
        if args.same_clock_peer:
            peer, peer_digest = _load(args.same_clock_peer)
            require(digest != peer_digest, "Identische Datei ist kein zweiter Beobachter")
            report["comparison"] = {"sha256": peer_digest, **compare(trace, peer)}
    except (OSError, KeyError, ValueError, TypeError) as error:
        print(f"Diagnose abgebrochen · {error}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
