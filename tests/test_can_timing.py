"""Prüfe T-10 mit absichtlich gestörten, unabhängig berechneten Empfangszeiten."""

import hashlib
import os
import subprocess
import sys
from pathlib import Path

import can_timing as timing
import pytest

COUNTERS = {"rx_over_errors": 0, "bus_error": 0}
# Nominalperioden und Phasen von Hand, damit ein falscher Generator auffällt.
SCHEDULE = {
    0x110: (100, 15, 4),
    0x120: (50, 5, 1),
    0x130: (20, 0, 8),
    0x131: (20, 10, 4),
    0x140: (500, 25, 6),
    0x141: (1000, 45, 1),
    0x1F0: (1000, 35, 8),
    0x200: (40, 0, 8),
    0x201: (40, 0, 8),
    0x210: (80, 20, 8),
    0x220: (80, 60, 4),
    0x2F0: (1000, 60, 2),
}


@pytest.fixture(scope="module")
def clean_log() -> list[timing.Frame]:
    """Erzeuge 600 s ohne Drift, Ereignisse oder Verluste."""
    return sorted(
        (at_ms * 1000, frame_id, length, bytes(length))
        for frame_id, (period_ms, offset_ms, length) in SCHEDULE.items()
        for at_ms in range(offset_ms, 600000, period_ms)
    )


def evaluate(frames: list[timing.Frame], duration_s: int = 600) -> timing.Report:
    """Bestätige die Ereignisfreiheit nur für die synthetischen Testdaten."""
    return timing.analyze(frames, duration_s, COUNTERS, "4.3.0/3.3.0", events=set())


@pytest.mark.parametrize(
    ("frame_id", "received", "expected"),
    [
        (0x200, 15000, "PASS"),
        (0x200, 14986, "PASS"),
        (0x200, 14985, "FAIL"),
        (0x200, 13680, "FAIL"),
        (0x141, 600, "PASS"),
        (0x141, 599, "FAIL"),
        (0x141, 0, "FAIL"),
    ],
)
def test_g1_loss_threshold(
    clean_log: list[timing.Frame], frame_id: int, received: int, expected: str
) -> None:
    """Vergleiche den Verlust ohne Prozent-Rundung für schnelle und langsame IDs."""
    period_ms = SCHEDULE[frame_id][0]
    frames = [f for f in clean_log if f[1] != frame_id or f[0] < received * period_ms * 1000]
    result = evaluate(frames)
    assert result.rows[frame_id].matched == received
    assert result.rows[frame_id].loss == expected
    assert result.g1_can == expected


@pytest.mark.parametrize(("lost", "expected"), [(30, "PASS"), (31, "FAIL")])
def test_nfa19_window(clean_log: list[timing.Frame], lost: int, expected: str) -> None:
    """Prüfe die inklusive Ein-Prozent-Grenze im zweiten Fenster und separat G1."""
    frames = [
        f for f in clean_log if f[1] != 0x200 or not 120000000 <= f[0] < 120000000 + lost * 40000
    ]
    result = evaluate(frames)
    assert result.rows[0x200].missing == (0, lost, 0, 0, 0)
    assert result.rows[0x200].nfa19 == expected
    assert result.g1_can == "FAIL"
    short = evaluate([f for f in frames if 120000000 <= f[0] < 240000000], 120)
    assert short.rows[0x200].nfa19 == expected
    assert short.g1_can == "INCOMPLETE"


def test_duplicates_cannot_replace_losses(clean_log: list[timing.Frame]) -> None:
    """Entferne eine ganze ID und 15 Zyklen auf einer zweiten trotz kompensierter Anzahl."""
    frames = [f for f in clean_log if f[1] != 0x141 and (f[1] != 0x200 or f[0] >= 600000)]
    frames += [(1000000 + delta, 0x200, 8, bytes(8)) for delta in range(1, 16)]
    result = evaluate(sorted(frames))
    assert set(result.rows) == set(SCHEDULE)
    assert result.rows[0x200].missing == (15, 0, 0, 0, 0)
    assert result.rows[0x200].duplicates == 15
    assert result.rows[0x200].loss == result.rows[0x141].loss == "FAIL"
    assert result.rows[0x141].missing == (120,) * 5


def test_event_in_gap_cannot_replace_cycle(clean_log: list[timing.Frame]) -> None:
    """Ein zusätzlicher Frame im fehlenden Sollplatz bleibt ohne Beleg mehrdeutig."""
    event = (45000, 0x141, 1, b"\x01")
    frames = sorted([event if f[:2] == event[:2] else f for f in clean_log])
    event_options: tuple[None, set[timing.Frame]] = (None, set())
    for events in event_options:
        result = timing.analyze(frames, 600, COUNTERS, "4.3.0/3.3.0", events=events)
        assert result.g1_can == "INCOMPLETE"
        assert result.rows[0x141].loss == "INCOMPLETE"
    result = timing.analyze(frames, 600, COUNTERS, "4.3.0/3.3.0", events={event})
    assert result.rows[0x141].events == 1
    assert result.rows[0x141].loss == "FAIL"
    assert result.g1_can == "FAIL"


def test_event_and_legacy_command_are_separate(clean_log: list[timing.Frame]) -> None:
    """Zähle belegte Sofortmeldungen und die reine Ereignis-ID getrennt."""
    events = {(51000, 0x141, 1, b"\x01"), (52000, 0x120, 1, b"\x01")}
    frames = sorted([*clean_log, *events, (69000, 0x150, 4, bytes(4))])
    result = timing.analyze(frames, 600, COUNTERS, "4.3.0/3.4.1", events=events)
    assert result.g1_can == "PASS"
    assert result.rows[0x141].events == result.rows[0x120].events == 1
    assert result.other == {0x150: 1}


@pytest.mark.parametrize(
    ("key", "value", "expected"),
    [
        ("bus_error", 1, "FAIL"),
        ("rx_over_errors", 1, "FAIL"),
        ("bus_error", None, "INCOMPLETE"),
        ("rx_over_errors", -1, "INCOMPLETE"),
    ],
)
def test_counter_evidence(
    clean_log: list[timing.Frame], key: str, value: int | None, expected: str
) -> None:
    """Verlange beide vollständigen, monotonen Zählerpaare."""
    counters = dict(COUNTERS)
    if value is None:
        del counters[key]
    else:
        counters[key] = value
    result = timing.analyze(clean_log, 600, counters, "4.3.0/3.3.0", events=set())
    assert result.g1_can == expected


def test_truncated_recording_is_incomplete(clean_log: list[timing.Frame]) -> None:
    """Verkürze das Log ohne die Sollzahlen zu senken."""
    result = evaluate(clean_log[:-1000])
    assert result.g1_can == result.rows[0x200].nfa19 == "INCOMPLETE"
    assert result.rows[0x200].expected == 15000


@pytest.mark.parametrize(("delta_us", "lost"), [(2000, 0), (-2000, 0), (2001, 1), (-2001, 1)])
def test_slot_tolerance(clean_log: list[timing.Frame], delta_us: int, lost: int) -> None:
    """Prüfe beide Ränder des Annahmefensters."""
    frames = sorted(
        [
            (t + delta_us, i, n, d) if (t, i) == (1045000, 0x141) else (t, i, n, d)
            for t, i, n, d in clean_log
        ]
    )
    row = evaluate(frames).rows[0x141]
    assert row.missing[0] == lost
    assert row.off_grid == lost


@pytest.mark.parametrize(
    ("offset_us", "expected"), [(3999, "PASS"), (4000, "PASS"), (4001, "FAIL")]
)
def test_population_jitter(offset_us: int, expected: str) -> None:
    """Zwei Abstände mit gegensätzlicher Abweichung haben genau diese Streuung."""
    deviation_us, status = timing.jitter([0, 20000 - offset_us, 40000], 20000)
    assert deviation_us == offset_us
    assert status == expected


def test_k2b_when_provided(monkeypatch: pytest.MonkeyPatch) -> None:
    """Prüfe die private Originalaufnahme nur bei explizit gesetztem Pfad."""
    if "AMR_K2B" not in os.environ:
        pytest.skip("K2b liegt ausschließlich lokal vor")
    path = Path(os.environ["AMR_K2B"])
    assert (
        hashlib.sha256((path / "candump.log").read_bytes()).hexdigest()
        == "fcb7333508adbdd67bcab259c2f8ef4e51b1dfb4cde34c0fa02de7811a7dfc1c"
    )
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "validation/P-CAN2"))
    import s_a_analyse

    frames, errors = s_a_analyse.read_log(path / "candump.log")
    assert len(frames) == 126002 and not errors
    result = s_a_analyse.evaluate_capture(path, frames, errors, "4.3.0/3.3.0", set())
    assert result.g1_can == "PASS" and set(result.rows) == set(SCHEDULE)
    assert all(row.missing == (0,) * 5 and row.nfa15 == "PASS" for row in result.rows.values())
    assert result.rows[0x120].outside == result.rows[0x130].outside == 1
    assert result.rows[0x141].matched == 600
    assert result.rows[0x131].deviation_us == pytest.approx(51.32, abs=0.01)


def test_event_membership(clean_log: list[timing.Frame]) -> None:
    """Verwerfe uneindeutige, nicht empfangene und nicht ereignisfähige Meldungen."""
    event = (45000, 0x141, 1, bytes(1))
    for sample in (event, (1000, 0x141, 1, bytes(1)), (0, 0x200, 8, bytes(8))):
        with pytest.raises(ValueError, match="Sofortmeldung"):
            timing.analyze(
                sorted([*clean_log, event]), 600, COUNTERS, "4.3.0/3.3.0", events={sample}
            )


def test_missing_clock_and_historical_schedule(clean_log: list[timing.Frame]) -> None:
    """Verlange beide Taktgeber und verhindere ein G1-Urteil für ungetaktete Altstände."""
    result = evaluate([frame for frame in clean_log if frame[1] != 0x1F0])
    assert result.rows[0x1F0].loss == "FAIL"
    assert result.rows[0x110].loss == result.g1_can == "INCOMPLETE"
    assert result.rows[0x200].loss == "PASS"
    legacy = timing.analyze(clean_log, 600, COUNTERS, "4.2.0/3.2.0", events=set())
    assert legacy.g1_can == "INCOMPLETE" and legacy.rows[0x200].expected == 12000


def test_cli_evidence(tmp_path: Path, clean_log: list[timing.Frame]) -> None:
    """Prüfe Rückgabecodes und Beleglücken am echten Dateieingang ohne Fahrzeug."""
    script = Path(__file__).resolve().parents[1] / "validation/P-CAN2/s_a_analyse.py"

    def run(*options: str) -> subprocess.CompletedProcess[str]:
        """Starte das Auswertewerkzeug in einem unabhängigen Arbeitsverzeichnis."""
        return subprocess.run(
            [sys.executable, str(script), str(tmp_path), "--t10", *options],
            cwd=tmp_path,
            capture_output=True,
            text=True,
            check=False,
        )

    (tmp_path / "meta.txt").write_text(
        "interface=can0\nduration_s=600\nstart=1970-01-01T00:00:00+00:00\nend=1970-01-01T00:10:00+00:00\n"
    )
    counters = "rx_over_errors=12\nbus_error=0\n"
    (tmp_path / "stats_before.txt").write_text(counters)
    after = tmp_path / "stats_after.txt"
    after.write_text(counters)
    log = tmp_path / "candump.log"
    with log.open("w") as stream:
        for time_us, identifier, _, data in clean_log:
            stream.write(f"({time_us / 1e6:.6f}) can0 {identifier:03X}#{data.hex()}\n")
    profile = ("--profile", "4.3.0/3.3.0")
    assert run("--no-events").returncode == 2
    assert run(*profile).returncode == 2
    assert run(*profile, "--no-events").returncode == 0
    after.write_text("rx_over_errors=13\nbus_error=0\n")
    assert run(*profile, "--no-events").returncode == 1
    after.write_text("rx_over_errors=12\n")
    assert run(*profile, "--no-events").returncode == 2
    log.write_text("(1.000000) can0 141#00\nDefekt\n")
    invalid = run(*profile, "--no-events")
    assert invalid.returncode == 2 and "Zeile 2" in invalid.stderr
