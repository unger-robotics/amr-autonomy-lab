"""Tests fuer die ROS-freie Auswertung von amr/scripts/nav_cmd_gap_test.py (VZ-19).

Die Aufzeichnung selbst (rclpy) ist hier nicht abgedeckt; sie wird im Container
gegen den velocity_smoother geprueft.
"""

from __future__ import annotations

import ast
from pathlib import Path

import nav_cmd_gap_test as gap
import pytest

START_TIME_S = 1_798_000_000.0  # Dezember 2026, Systemuhr
PERIOD_S = 0.05  # controller_server, 20 Hz


def _sequence(*segments: tuple[int, float, bool]) -> list[gap.Befehl]:
    """Befehle aus Abschnitten (Anzahl, Abstand zum Vorgaenger in s, Fahrt)."""
    elapsed_s, commands = 0.0, []
    for count, period_s, is_moving in segments:
        for _ in range(count):
            elapsed_s += period_s
            commands.append(gap.Befehl(START_TIME_S + elapsed_s, elapsed_s, is_moving))
    return commands


def _end(commands: list[gap.Befehl], delay_s: float = 0.0) -> gap.Befehl:
    """Bilde den letzten Empfangszeitpunkt mit optionaler Pause ab."""
    last = commands[-1]
    return gap.Befehl(last.gesendet + delay_s, last.empfangen + delay_s, False)


def test_regular_period_stays_within_limits() -> None:
    """Prüfe 35 s Fahrt mit konstantem Reglerzyklus."""
    commands = _sequence((700, PERIOD_S, True), (1, PERIOD_S, False))
    result = gap.werte_aus(commands, _end(commands, 5.0))
    assert result["auswertbar"]
    assert result["fahrzeit_s"] == pytest.approx(35.0)
    assert result["median_ms"] == result["groesste_ms"] == pytest.approx(50.0)
    assert set(result["ueberschreitungen"].values()) == {0}


def test_gaps_per_hold_time() -> None:
    """Zähle die beiden vorgegebenen Lücken pro Haltezeit."""
    commands = _sequence(
        (400, PERIOD_S, True), (1, 0.25, True), (400, PERIOD_S, True), (1, 0.45, False)
    )
    result = gap.werte_aus(commands, _end(commands))
    assert result["ueberschreitungen"] == {"0.2": 2, "0.3": 1, "0.4": 1, "0.5": 0, "1.0": 0}
    assert [x["sendezeit_ms"] for x in result["groesste_luecken"][:2]] == pytest.approx(
        [450.0, 250.0]
    )


def test_pause_after_zero_command_is_excluded() -> None:
    """Zähle die Pause nach dem Nullbefehl am Ziel nicht als Lücke."""
    commands = _sequence(
        (400, PERIOD_S, True), (1, PERIOD_S, False), (1, 20.0, True), (400, PERIOD_S, True)
    )
    result = gap.werte_aus(commands, _end(commands))
    assert result["groesste_ms"] == pytest.approx(50.0)
    assert result["fahrzeit_s"] == pytest.approx(40.0)


def test_controller_loss_ends_driving_time() -> None:
    """Verstummt der Regler waehrend der Fahrt, zaehlt die Luecke, nicht aber als Fahrzeit."""
    commands = _sequence((100, PERIOD_S, True))
    result = gap.werte_aus(commands, _end(commands, 40.0))
    assert result["ueberschreitungen"]["1.0"] == 1
    assert result["groesste_luecken"][0]["offen"]
    assert not result["auswertbar"]
    assert "NICHT AUSWERTBAR" in gap.bericht(result)


def test_clock_jump_cannot_hide_gap() -> None:
    """Springt die Systemuhr waehrend einer Luecke zurueck, zaehlt die monotone Uhr."""
    a = gap.Befehl(START_TIME_S, 0.0, True)
    b = gap.Befehl(START_TIME_S - 1.6, 0.4, False)
    (interval,) = gap.bilde_luecken([a, b], _end([b]))
    assert interval.sendezeit < 0
    assert interval.dauer == pytest.approx(0.4)


def test_empty_input_is_inconclusive() -> None:
    """Verlange Messwerte für ein gültiges Ergebnis."""
    result = gap.werte_aus([], gap.Befehl(START_TIME_S, 0.0, False))
    assert not result["auswertbar"]
    assert result["groesste_ms"] is None
    assert "NICHT AUSWERTBAR" in gap.bericht(result)


def test_recorder_is_passive() -> None:
    """Verlange eine passive Aufzeichnung ohne eigene Befehle."""
    source = Path(gap.__file__).read_text(encoding="utf-8")
    for call in ("create_publisher", "create_client", "ActionClient", ".publish("):
        assert call not in source


def test_controller_reference_matches_launch_path() -> None:
    """Prüfe die Reihenfolge von Regler, Glätter und Sicherheitsknoten im Launchfile."""
    launch = Path(gap.__file__).parents[1] / "pi5/ros2_ws/src/my_bot/launch"
    navigation = (launch / "nav2_navigation.launch.py").read_text()
    stack = (launch / "full_stack.launch.py").read_text()
    assert gap.TOPIC == "/cmd_vel_nav"
    assert navigation.count('("cmd_vel", "cmd_vel_nav")') == 3
    assert '("cmd_vel_smoothed", cmd_vel_topic)' in navigation
    assert '"cmd_vel_topic": "/nav_cmd_vel"' in stack
    assert 'remappings=[("/cmd_vel", "/dashboard_cmd_vel")]' in stack


@pytest.mark.parametrize(
    "tool",
    ["rotation_test", "straight_drive_test", "nav_square_test", "docking_test", "aruco_docking"],
)
def test_integrated_tool_uses_safety_input(tool: str) -> None:
    """Prüfe den deklarierten Twist-Ausgang ohne Ausführung eines Fahrprogramms."""
    path = Path(gap.__file__).with_name(f"{tool}.py")
    publishers = [
        call.args[1]
        for call in ast.walk(ast.parse(path.read_text()))
        if isinstance(call, ast.Call)
        and isinstance(call.func, ast.Attribute)
        and call.func.attr == "create_publisher"
        and isinstance(call.args[0], ast.Name)
        and call.args[0].id == "Twist"
    ]
    assert [ast.literal_eval(topic) for topic in publishers] == ["/dashboard_cmd_vel"]
