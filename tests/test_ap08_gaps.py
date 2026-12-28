"""Prüfe die Offline-Diagnose der AP08-Zeitlücken ohne ROS und Fahrzeug."""

import hashlib
import json
import sys
from pathlib import Path

import ap08_gaps as gaps
import pytest
from ap08_checks import Row


def _rows() -> list[Row]:
    """Erzeuge drei Stempel mit zwei Intervallen genau auf der Grenze."""
    return [
        {"kind": "start", "clock": "monotonic", "condition": "raised", "start_ns": 10, "t_us": 0},
        {"kind": "cliff", "t_us": 5000},
        {"kind": "odom", "t_us": 5000, "stamp_ns": 1},
        {"kind": "cliff", "t_us": 105000},
        {"kind": "odom", "t_us": 105000, "stamp_ns": 100000001},
        {"kind": "cliff", "t_us": 205000},
        {"kind": "odom", "t_us": 205000, "stamp_ns": 200000001},
        {"kind": "end", "t_us": 305000, "complete": True},
    ]


def test_exact_limit_and_one_nanosecond() -> None:
    """Trenne genau 100 ms von einer Überschreitung um 1 ns in der Quellzeit."""
    rows = _rows()
    result = gaps.analyze(gaps.parse_trace(rows))
    assert result["cliff"]["count"] == result["odom"]["count"] == 0
    assert result["odometry"]["source_count"] == 0
    assert result["odometry"]["median_delta_ns"] is None
    rows[6]["stamp_ns"] += 1
    assert gaps.analyze(gaps.parse_trace(rows))["odometry"]["source_count"] == 1


def test_shifted_source_gap() -> None:
    """Verfolge einen um ein Wertepaar verschobenen Sprung ohne ihn doppelt zu zählen."""
    trace = gaps.Trace(
        1, 200000, [1, 50001, 100001, 150001], [1, 154001, 175001], [1, 54000001, 175000001]
    )
    result = gaps.analyze(trace)
    assert result["both_silent"]["count"] == 0
    assert result["odom"]["count"] == 1
    odom = result["odometry"]
    assert odom["same_pair"] == 0 and odom["next_pair"] == 1
    assert odom["median_delta_ns"] == 100000000
    assert odom["max_abs_two_pair_delta_ns"] == 0
    assert odom["events"][0]["next_receive_us"] == 21000


def test_subthreshold_followup() -> None:
    """Berücksichtige den Zeitausgleich auch bei kurzem zweitem Quellabstand."""
    trace = gaps.Trace(
        0, 200000, [1, 50001, 100001, 150001], [1, 110001, 130001], [1, 50000001, 130000001]
    )
    odom = gaps.analyze(trace)["odometry"]
    assert odom["next_pair"] == 0
    assert odom["receive_only_with_followup"] == 1
    assert odom["min_next_receive_us"] == odom["max_next_receive_us"] == 20000
    assert odom["median_delta_ns"] == 60000000
    assert odom["max_abs_two_pair_delta_ns"] == 0


def test_last_gap_without_followup() -> None:
    """Erfinde für eine Lücke am letzten Wertepaar kein Folgeintervall."""
    trace = gaps.Trace(0, 120000, [1, 60001], [1, 110001], [1, 50000001])
    report = gaps.analyze(trace)
    assert report["odom"]["count"] == 1
    assert report["odometry"]["receive_only_with_followup"] == 0
    assert report["odometry"]["events"] == []
    assert report["odometry"]["max_next_receive_us"] is None


def test_boundary_gaps_and_simultaneous_silence() -> None:
    """Zähle Fensterränder nur beim Empfang und prüfe die echte Schnittdauer."""
    trace = gaps.Trace(
        0, 450002, [100001, 300001], [0, 200000, 310001], [100, 100000100, 200000101]
    )
    result = gaps.analyze(trace)
    assert result["cliff"]["count"] == 3
    assert result["odom"]["count"] == 3
    assert result["both_silent"]["count"] == 3
    assert result["odometry"]["same_pair"] == 1
    assert result["odometry"]["next_pair"] == 1
    assert result["odometry"]["source_count"] == 1


def test_odom_strictly_inside_cliff_gap() -> None:
    """Schließe gleichzeitige Empfänge an beiden Grenzen der Kantenlücke aus."""
    trace = gaps.Trace(0, 150000, [1, 140001], [1, 120001, 140001], [1, 2, 3])
    report = gaps.analyze(trace)
    assert report["cliff"]["gaps"][0]["odom_inside"] == 1
    assert report["both_silent"]["max_us"] == 120000


def test_short_intersection_does_not_count_as_joint_silence() -> None:
    """Bei 80 ms Überlappung liegen zwei Einzelbefunde und keine gemeinsame Pause vor."""
    trace = gaps.Trace(0, 180000, [0, 120000], [40000, 160000], [1, 50000001])
    report = gaps.analyze(trace)
    assert report["cliff"]["count"] == report["odom"]["count"] == 1
    assert report["both_silent"]["count"] == 0
    assert report["both_silent"]["max_us"] == 80000


def test_parallel_observers_match_only_identical_stamps() -> None:
    """Berücksichtige den Startversatz und verwerfe einen um 1 ns abweichenden Stempel."""
    first = gaps.Trace(0, 200000, [1, 2], [30, 40, 50, 180000], [10, 20, 30, 40])
    second = gaps.Trace(10100, 200000, [1, 2], [20, 30, 40000, 199990], [10, 21, 30, 40])
    report = gaps.compare(first, second)
    assert report["matches"] == 2
    assert [row["delta_ns"] for row in report["pairs"]] == [-100, -39960100]
    assert report["overlap_ns"] == 199989900


def test_intermediate_messages_in_only_one_trace() -> None:
    """Trenne zwei fehlende Zwischenwerte von einseitigen Werten an den Rändern."""
    first = gaps.Trace(0, 400000, [1, 2], [1, 300001], [10, 40])
    second = gaps.Trace(
        0, 400000, [1, 2], [0, 1, 50001, 100001, 150001, 200001], [9, 10, 20, 30, 40, 50]
    )
    report = gaps.compare(first, second)
    assert report["matches"] == 2
    assert report["first_only"] == []
    assert report["second_only"] == [
        {"stamp_ns": 20, "receive_ns": 50001000},
        {"stamp_ns": 30, "receive_ns": 100001000},
    ]
    assert gaps.compare(second, first)["first_only"] == report["second_only"]


def test_unrelated_windows() -> None:
    """Verlange zeitliche Überlappung und mindestens zwei identische Quellstempel."""
    first = gaps.parse_trace(_rows())
    rows = _rows()
    rows[0]["start_ns"] += first.duration_us * 1000
    with pytest.raises(ValueError, match="Überlappung"):
        gaps.compare(first, gaps.parse_trace(rows))
    rows = _rows()
    rows[2]["stamp_ns"] += 1
    rows[4]["stamp_ns"] += 1
    with pytest.raises(ValueError, match="Quellstempel"):
        gaps.compare(first, gaps.parse_trace(rows))


@pytest.mark.parametrize(
    ("index", "field", "value"),
    [
        (0, "condition", "edge"),
        (0, "clock", "wall"),
        (0, "start_ns", True),
        (2, "stamp_ns", 0),
        (4, "stamp_ns", 1),
        (6, "stamp_ns", 5),
        (4, "t_us", 10),
        (6, "t_us", 305000),
        (7, "complete", False),
    ],
)
def test_invalid_trace(index: int, field: str, value: object) -> None:
    """Lehne defekte Zeitfolgen und unvollständige Spuren ab.

    Args:
        index: Position der zu ändernden Zeile.
        field: Feld der Gegenprobe.
        value: Ungültiger Ersatzwert.
    """
    rows = _rows()
    rows[index][field] = value
    with pytest.raises(ValueError):
        gaps.parse_trace(rows)


def test_cli_preserves_input(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Prüfe Prüfsumme, unveränderte Eingabe und Abbruch bei Selbstvergleich.

    Args:
        tmp_path: Temporärer Messordner.
        monkeypatch: Austausch der Aufrufargumente.
        capsys: Getrennte Ausgabe für Bericht und Fehler.
    """
    path = tmp_path / "input.jsonl"
    raw = "".join(json.dumps(row) + "\n" for row in _rows()).encode()
    path.write_bytes(raw)
    args = ["ap08_gaps.py", str(path)]
    monkeypatch.setattr(sys, "argv", args)
    assert gaps.main() == 0
    assert json.loads(capsys.readouterr().out)["sha256"] == hashlib.sha256(raw).hexdigest()
    monkeypatch.setattr(sys, "argv", [*args, "--same-clock-peer", str(path)])
    assert gaps.main() == 2
    output = capsys.readouterr()
    assert "Identische Datei" in output.err and not output.out
    assert path.read_bytes() == raw
