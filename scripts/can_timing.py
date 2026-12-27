"""Werte periodische CAN-Empfangsplätze für T-10 ohne Zugriff auf den Bus aus."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from math import sqrt

from can_layout import FrameSpec
from can_telemetry import CURRENT, K2B, frame_specs

# Empfangszeit in µs, Standardkennung, Nutzdatenlänge und CAN-Daten.
Frame = tuple[int, int, int, bytes]
WINDOW_S = 120
G1_S = 600
SECOND_US = 1_000_000
TOLERANCE_US = 2000
MAX_DRIFT_PPM = 100
HEARTBEATS = {"sensor": 0x1F0, "drive": 0x2F0}
REQUIRED_COUNTERS = ("rx_over_errors", "bus_error")


@dataclass(frozen=True)
class Clock:
    """Bilde eine unabhängige Senderzeit in die Empfangszeit des Pi ab."""

    origin_us: float
    scale: float
    valid: bool


@dataclass(frozen=True)
class CycleResult:
    """Trenne gezählte Frames, belegte Zyklen und die drei Einzelurteile."""

    expected: int
    matched: int
    missing: tuple[int, ...]
    duplicates: int
    off_grid: int
    outside: int
    events: int
    invalid: int
    deviation_us: float | None
    loss: str
    nfa19: str
    nfa15: str
    ambiguous: bool


@dataclass(frozen=True)
class Report:
    """Beschreibe ausschließlich die CAN-Teilprüfung eines einzelnen Profils."""

    rows: dict[int, CycleResult]
    clocks: dict[str, Clock]
    other: dict[int, int]
    g1_can: str
    issues: tuple[str, ...]


def jitter(times_us: list[int], period_us: int) -> tuple[float | None, str]:
    """Vergleiche die Populationsstreuung mit 20 % der Periode ohne Rundung (NFA-15)."""
    count = len(times_us) - 1
    if count < 2:
        return None, "INCOMPLETE"
    squares = sum((right - left) ** 2 for left, right in zip(times_us, times_us[1:], strict=False))
    numerator = count * squares - (times_us[-1] - times_us[0]) ** 2
    passed = 25 * numerator <= (period_us * count) ** 2
    return sqrt(numerator) / count, "PASS" if passed else "FAIL"


def _clock(times_us: list[int], spec: FrameSpec) -> Clock:
    """Bestimme die Uhr aus Heartbeats, unabhängig von der auszuwertenden Daten-ID."""
    if len(times_us) < 2:
        return Clock(0, 1, False)
    span_us = times_us[-1] - times_us[0]
    period_us = spec.period_ms * 1000
    nominal_us = round(span_us / period_us) * period_us
    if not nominal_us or abs(span_us - nominal_us) * SECOND_US > MAX_DRIFT_PPM * nominal_us:
        return Clock(0, 1, False)
    scale = span_us / nominal_us
    return Clock(times_us[0] - spec.offset_ms * 1000 * scale, scale, True)


def _cycle_counts(
    times_us: list[int], spec: FrameSpec, clock: Clock, duration_s: int
) -> tuple[tuple[int, ...], int, int, int]:
    """Ordne jeden Frame höchstens einem Sollplatz zu, auch über Fenstergrenzen."""
    period_us = spec.period_ms * 1000
    step_us = period_us * clock.scale
    first_us = (
        clock.origin_us + spec.offset_ms * 1000 * clock.scale + TOLERANCE_US
    ) % step_us - TOLERANCE_US
    per_window = WINDOW_S * SECOND_US // period_us
    missing = [per_window] * (duration_s // WINDOW_S)
    occupied = bytearray(per_window * len(missing))
    duplicates = off_grid = outside = 0
    for received_at_us in times_us:
        slot = round((received_at_us - first_us) / step_us)
        if slot < 0 or slot >= len(occupied):
            outside += 1
        elif abs(received_at_us - (first_us + slot * step_us)) > TOLERANCE_US:
            off_grid += 1
        elif occupied[slot]:
            duplicates += 1
        else:
            occupied[slot] = 1
            missing[slot // per_window] -= 1
    return tuple(missing), duplicates, off_grid, outside


def _evaluate_id(
    samples: list[Frame],
    spec: FrameSpec,
    clock: Clock,
    duration_s: int,
    complete: bool,
    events: set[Frame] | None,
) -> CycleResult:
    """Bewerte eine einzelne Kennung einschließlich Null-Empfang und Mischbetrieb."""
    periodic = [frame for frame in samples if events is None or frame not in events]
    invalid = sum(frame[2] != spec.dlc or len(frame[3]) != spec.dlc for frame in periodic)
    times_us = [frame[0] for frame in periodic if frame[2] == len(frame[3]) == spec.dlc]
    missing, duplicates, off_grid, outside = _cycle_counts(times_us, spec, clock, duration_s)
    period_us = spec.period_ms * 1000
    expected = duration_s * SECOND_US // period_us
    per_window = WINDOW_S * SECOND_US // period_us
    # Ein einzelnes passendes Zeitintervall ist kein Herkunftsnachweis für Sofortmeldungen.
    ambiguous = (
        spec.can_trigger
        and bool(samples)
        and (events is None or (not events and len({frame[3] for frame in samples}) > 1))
    )
    deviation_us, nfa15 = jitter(times_us, period_us)
    nfa19 = loss = "INCOMPLETE"
    if not complete or ambiguous or invalid:
        nfa15 = "INCOMPLETE"
    if complete and not ambiguous and not invalid and (clock.valid or not samples):
        nfa19 = "PASS" if all(value * 100 <= per_window for value in missing) else "FAIL"
        if duration_s == G1_S:
            loss = "PASS" if sum(missing) * 1000 < expected else "FAIL"
    return CycleResult(
        expected,
        expected - sum(missing),
        missing,
        duplicates,
        off_grid,
        outside,
        len(samples) - len(periodic),
        invalid,
        deviation_us,
        loss,
        nfa19,
        nfa15,
        ambiguous,
    )


def _counter_status(deltas: dict[str, int], error_count: int, issues: list[str]) -> str:
    """Prüfe beide Zählerdifferenzen und protokollierte Fehler unabhängig voneinander."""
    failed = error_count > 0
    if failed:
        issues.append(f"{error_count} CAN-Fehlerframes")
    for key in REQUIRED_COUNTERS:
        value = deltas.get(key)
        if type(value) is not int or value < 0:
            issues.append(f"{key} fehlt oder ist rückläufig")
        elif value:
            failed = True
            issues.append(f"{key} stieg um {value}")
    if failed:
        return "FAIL"
    return "INCOMPLETE" if issues else "PASS"


def analyze(
    frames: list[Frame],
    duration_s: int,
    deltas: dict[str, int],
    profile: str,
    *,
    events: set[Frame] | None = None,
    error_count: int = 0,
    complete: bool = True,
) -> Report:
    """Bewerte Vollständigkeit, NFA-19, NFA-15 und den Verlustanteil von G1.

    Args:
        frames: Zeitlich geordnete candump-Daten in Mikrosekunden.
        duration_s: Vorgabe aus dem Protokoll, niemals aus der Framezahl abgeleitet.
        deltas: Zuwachs der Schnittstellenzähler zwischen Beginn und Ende.
        profile: Tatsächlich geflashtes Firmwarepaar.
        events: Belegte zusätzliche Frames mit absoluten Zeitstempeln. Eine leere
            Menge bestätigt Ereignisfreiheit, None kennzeichnet fehlende Evidenz.
        error_count: Anzahl der im Log erfassten CAN-Fehlerframes.
        complete: Dauer und Messaufbau sind im Protokoll belegt.

    Returns:
        Einzelbefunde und G1-CAN für das gewählte Profil. Keine Fahrfreigabe.
    """
    if duration_s not in (WINDOW_S, G1_S):
        raise ValueError("Für T-10 sind 120 oder 600 Sekunden erforderlich")
    specs = frame_specs(profile)
    issues: list[str] = []
    counter_status = _counter_status(deltas, error_count, issues)
    start_us = frames[0][0] if frames else 0
    end_us = start_us + duration_s * SECOND_US
    max_gap_us = min(s.period_ms for s in specs.values()) * 1000 + TOLERANCE_US
    if not frames or frames[-1][0] < end_us - max_gap_us or frames[-1][0] > end_us + TOLERANCE_US:
        complete = False
    if not complete:
        issues.append("Messzeit fehlt oder ist unvollständig")
    groups: dict[int, list[Frame]] = defaultdict(list)
    other: Counter[int] = Counter()
    marked: Counter[Frame] = Counter()
    previous_us = start_us
    for frame in frames:
        received_at_us, frame_id, _, _ = frame
        if received_at_us < previous_us:
            raise ValueError("Rückläufige Empfangszeit")
        previous_us = received_at_us
        if received_at_us >= end_us:
            continue
        if frame_id in specs:
            groups[frame_id].append(frame)
        else:
            other[frame_id] += 1
        if events and frame in events:
            marked[frame] += 1
    if events and any(
        marked[event] != 1
        or event[1] not in specs
        or not specs[event[1]].can_trigger
        or event[2] != len(event[3])
        or event[2] != specs[event[1]].dlc
        for event in events
    ):
        raise ValueError("Sofortmeldung fehlt, hat falsches Format oder ist nicht eindeutig")
    clocks = {}
    for node, heartbeat in HEARTBEATS.items():
        spec = specs[heartbeat]
        times_us = [f[0] - start_us for f in groups[heartbeat] if f[2] == len(f[3]) == spec.dlc]
        clock = _clock(times_us, spec) if profile in (K2B, CURRENT) else Clock(0, 1, False)
        if not clock.valid:
            issues.append(f"{node} ohne belastbare DBC-Taktlage")
        clocks[node] = clock
    rows = {}
    for frame_id, spec in specs.items():
        clock = clocks[spec.node]
        relative = [(t - start_us, i, n, d) for t, i, n, d in groups[frame_id]]
        marked_slots = (
            None
            if events is None
            else {(t - start_us, i, n, d) for t, i, n, d in events if i == frame_id}
        )
        row = _evaluate_id(relative, spec, clock, duration_s, complete, marked_slots)
        rows[frame_id] = row
        if row.ambiguous or row.invalid:
            issues.append(f"0x{frame_id:03X} mit unklaren Ereignissen oder ungültiger Länge")
    statuses = {counter_status, *(row.loss for row in rows.values())}
    verdict = "INCOMPLETE" if "INCOMPLETE" in statuses else "FAIL" if "FAIL" in statuses else "PASS"
    return Report(rows, clocks, dict(other), verdict, tuple(issues))
