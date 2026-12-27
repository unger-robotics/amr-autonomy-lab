"""Prüfe IT-05/06/07/09 durch die realen Programme mit simulierten Ein- und Ausgängen."""

import asyncio
import importlib.util
import json
import math
import queue
import sys
from collections.abc import Sequence
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from test_dashboard_deadman import FREMDMODULE, SCRIPTS


@pytest.fixture
def scripts(monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    """Lade die Programme mit Attrappen für externe ROS-, Kamera- und WebSocket-Module."""
    for name in [*FREMDMODULE, "rclpy.utilities", "tf2_ros", "action_msgs", "action_msgs.msg"]:
        monkeypatch.setitem(sys.modules, name, MagicMock())
    monkeypatch.setattr(sys.modules["rclpy.node"], "Node", type("Node", (), {}))

    def load(name: str) -> ModuleType:
        """Lade genau das angegebene Skript aus dem Projekt."""
        spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    return SimpleNamespace(
        nav=load("nav_test"),
        square=load("nav_square_test"),
        dock=load("docking_test"),
        latency=load("dashboard_latency_test"),
        bridge=load("dashboard_bridge"),
        summary=load("validation_report"),
    )


def _run_square(
    module: Any, output_dir: Path, position_error_m: float, yaw_error_rad: float
) -> Any:
    """Spiele vier Odometrieziele ein, ohne Bewegungen auszulösen."""
    node = object.__new__(module.NavSquareTestNode)
    node.output_dir = output_dir
    node.waypoint_results = []
    node.odom_x = node.odom_y = node.odom_yaw = node.imu_heading = 0.0
    node.linear_vel = node.angular_vel = 0.1
    node.use_map_correction = False
    node.get_logger = MagicMock()
    node._wait_for_sensors = lambda: True
    node.get_map_pose = lambda: (0, 0, 0)
    node.reset_imu_heading = node.turn_to_heading = node.drive_straight = MagicMock()
    poses = iter(
        [
            (0, 0, 0),
            (1 - position_error_m, 0, yaw_error_rad),
            (1, 1, math.pi / 2),
            (0, 1, math.pi),
            (0, 0, -math.pi / 2),
        ]
    )

    def snapshot(label: str) -> dict:
        """Erzeuge getrennte Messpunkte für Fahrt und anschließende Drehung."""
        if "Drehung" not in label:
            node.odom_x, node.odom_y, node.odom_yaw = next(poses)
        pose = {"x": node.odom_x, "y": node.odom_y, "yaw": node.odom_yaw}
        return {"odom": pose, "map": pose}

    node.take_snapshot = snapshot
    return node


def _dock_node(
    module: Any, output_dir: Path, offsets_cm: list[float | None], successes: int
) -> Any:
    """Erzeuge eine vollständige oder bewusst abgebrochene IT-07-Serie."""
    node = object.__new__(module.DockingTestNode)
    node.planned_trials = 10
    node.output_dir = output_dir
    node.get_logger = MagicMock()
    node.trials = [
        {
            "versuch": index,
            "erfolg": index <= successes,
            "lat_versatz_cm": offset_cm,
            "dauer_s": 1.0,
            "orient_fehler_deg": 0.0,
            "ultraschall_m": 0.29,
        }
        for index, offset_cm in enumerate(offsets_cm, 1)
    ]
    return node


def _measure(module: Any, delays_ms: Sequence[float | None], fault: str = "") -> dict:
    """Speise Antworten mit virtueller monotoner Uhr in den IT-09-Messablauf ein."""
    node = SimpleNamespace(cmd_vel_queue=queue.Queue(), get_logger=MagicMock())
    now_ns = 1_000_000_000_000
    speeds: list[float] = []

    async def advance(duration_s: float) -> None:
        """Ersetze Wartezeiten durch exakte Schritte in Nanosekunden."""
        nonlocal now_ns
        now_ns += round(duration_s * 1e9)

    async def send(payload: str) -> None:
        """Spiegle nur Fahrbefehle und erzeuge gezielt falsche Rückmeldungen."""
        speed_mps = json.loads(payload).get("linear_x", 0.0)
        if not speed_mps:
            return
        assert 0 < speed_mps <= 0.05
        delay_ms = delays_ms[len(speeds)]
        speeds.append(speed_mps)
        if delay_ms is None:
            return
        received_s = (now_ns + round(delay_ms * 1e6)) / 1e9
        if fault == "previous" and len(speeds) == 2:
            speed_mps = speeds[0]
        if fault == "foreign" and len(speeds) == 1:
            speed_mps = 0.2
        node.cmd_vel_queue.put((received_s, speed_mps, 0.0))
        if fault == "duplicate" and len(speeds) == len(delays_ms):
            node.cmd_vel_queue.put((received_s + 0.001, speed_mps, 0.0))

    connection = MagicMock()
    connection.__aenter__.return_value = SimpleNamespace(send=send)
    module.websockets = SimpleNamespace(connect=lambda _: connection)
    module.time = SimpleNamespace(monotonic=lambda: now_ns / 1e9, monotonic_ns=lambda: now_ns)
    module.asyncio = SimpleNamespace(sleep=advance)
    return asyncio.run(module.measure_command_latency("offline", node, samples=len(delays_ms)))


def test_square_rejects_old_tolerances(scripts: Any, tmp_path: Path) -> None:
    """Prüfe die IT-06-Gegenprobe aus B4 direkt im erzeugten JSON."""
    node = _run_square(scripts.square, tmp_path, 0.04, 0.08)
    node.run_test()
    assert not json.loads((tmp_path / "nav_square_results.json").read_text())["all_passed"]


def test_nav_requires_every_target(scripts: Any, tmp_path: Path) -> None:
    """Verhindere eine IT-05-Freigabe nach nur einem erreichten Wegpunkt."""
    wp = scripts.nav.WAYPOINTS[0]
    row = {
        "waypoint": wp["name"],
        "status": "ERREICHT",
        "xy_error": 0.0,
        "yaw_error": 0.0,
        "duration": 1.0,
        "passed": True,
    }
    assert not scripts.nav.generate_report([row], tmp_path)


def test_docking_rejects_large_offsets(scripts: Any, tmp_path: Path) -> None:
    """Verweigere IT-07 trotz zehn Erfolgen bei je drei Zentimetern."""
    assert not _dock_node(scripts.dock, tmp_path, [3.0] * 10, 10).write_results()


def test_latency_rejects_outlier(scripts: Any) -> None:
    """Verhindere ein positives IT-09-Urteil bei einem einzigen Ausreißer."""
    result = _measure(scripts.latency, [5.0] * 99 + [400.0])
    assert result["metrics"]["max_ms"] == 400.0
    assert result["result"] == "FAIL"


def _read_report(path: Path) -> dict:
    """Verlange standardkonformes JSON, auch für unvollständige Läufe."""
    return json.loads(path.read_text(encoding="utf-8"), parse_constant=pytest.fail)


def _assert_dashboard(module: Any, key: str, code: int, output: str, passed: bool) -> None:
    """Übergib den tatsächlichen Prozessstatus und die Ausgabe an die Dashboard-Bridge."""
    server = object.__new__(module.WebSocketServer)
    server._send_response = AsyncMock()
    process = SimpleNamespace(
        returncode=code, communicate=AsyncMock(return_value=(output.encode(), None))
    )
    module.asyncio = SimpleNamespace(
        create_subprocess_exec=AsyncMock(return_value=process),
        subprocess=asyncio.subprocess,
        wait_for=asyncio.wait_for,
    )
    asyncio.run(server._execute_test(None, key))
    _, message, success = server._send_response.await_args.args
    assert (code == 0) is passed
    assert success is passed
    assert (": PASS" if passed else ": FAIL") in message
    if "UNVOLLSTÄNDIG" in output:
        assert "UNVOLLSTÄNDIG" in message


def _node_output(node: Any) -> str:
    """Lies die tatsächlich an den ROS-Logger übergebenen Zeilen."""
    return "\n".join(call.args[0] for call in node.get_logger().info.call_args_list)


def _run_cli(module: Any, node: Any, factory: str, output_dir: Path) -> int:
    """Starte den echten Programmeinstieg mit simulierten ROS-Ressourcen."""
    setattr(module, factory, MagicMock(return_value=node))
    node.destroy_node = MagicMock()
    node.stop_robot = MagicMock()
    module.signal = MagicMock()
    module.remove_ros_args = lambda args: args
    module.sys = SimpleNamespace(exit=sys.exit)
    with pytest.MonkeyPatch.context() as patch:
        arguments = [factory, "--output", str(output_dir)]
        if factory == "DockingTestNode":
            arguments.extend(["--auto", "--versuche", str(node.planned_trials)])
        patch.setattr(sys, "argv", arguments)
        with pytest.raises(SystemExit) as exit_info:
            if factory in {"NavSquareTestNode", "DockingTestNode"}:
                module.main(sys.argv)
            else:
                module.main()
    code = exit_info.value.code
    assert isinstance(code, int)
    return code


def _assert_summary(module: Any, directory: Path, test_id: str, expected: str) -> None:
    """Prüfe auch den separat aus JSON erzeugten Gesamtbericht."""
    markdown = module.generiere_report(directory)
    (row,) = [line for line in markdown.splitlines() if line.startswith("| ") and test_id in line]
    if expected == "UNVOLLSTÄNDIG":
        assert "UNVOLLSTÄNDIG" in row
        expected = "AUSSTEHEND"
    assert row.endswith(f"| {expected} |")


def _nav_node(module: Any, position_error_m: float, yaw_error_rad: float) -> Any:
    """Simuliere Nav2-Aktionsantworten und jeweils drei unabhängige TF-Abfragen."""
    node = object.__new__(module.NavTestNode)
    node.timeout = 60
    node.results = []
    node.get_logger = MagicMock()
    node.create_goal_pose = MagicMock()
    node.nav_client = MagicMock()
    handle = node.nav_client.send_goal_async.return_value.result.return_value
    handle.get_result_async.return_value.result.return_value.status = (
        module.GoalStatus.STATUS_SUCCEEDED
    )
    module.time = SimpleNamespace(
        monotonic=lambda: 0.0, sleep=lambda _: None, strftime=lambda _: "test"
    )
    poses = [(0.0, 0.0, 0.0)]
    for index, target in enumerate(module.WAYPOINTS):
        offset_m = position_error_m if not index else 0
        angle_rad = yaw_error_rad if not index else 0
        poses.extend([(target["x"] - offset_m, target["y"], target["yaw"] + angle_rad)] * 3)
    node.get_current_pose = MagicMock(side_effect=poses)
    return node


@pytest.mark.parametrize("program", ["nav", "nav_square"])
@pytest.mark.parametrize(
    ("position_error_m", "yaw_error_rad", "expected"),
    [
        (0.029, 0, "PASS"),
        (0.030, 0, "PASS"),
        (0.031, 0, "FAIL"),
        (0, 0.049, "PASS"),
        (0, 0.050, "PASS"),
        (0, 0.051, "FAIL"),
        (0, -0.049, "PASS"),
        (0, -0.050, "PASS"),
        (0, -0.051, "FAIL"),
        (0.03, 0.05, "PASS"),
        (0.04, 0.08, "FAIL"),
        (math.nan, 0, "UNVOLLSTÄNDIG"),
        (0, math.inf, "UNVOLLSTÄNDIG"),
    ],
)
def test_waypoint_outputs_agree(
    scripts: Any,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    program: str,
    position_error_m: float,
    yaw_error_rad: float,
    expected: str,
) -> None:
    """Vergleiche FA-03 an beiden Eingängen bis zum Urteil der Dashboard-Bridge."""
    if program == "nav":
        node = _nav_node(scripts.nav, position_error_m, yaw_error_rad)
        code = _run_cli(scripts.nav, node, "NavTestNode", tmp_path)
        output = capsys.readouterr().out
        assert f"**{expected}**" in (tmp_path / "nav_test_report.md").read_text()
    else:
        node = _run_square(scripts.square, tmp_path, position_error_m, yaw_error_rad)
        code = _run_cli(scripts.square, node, "NavSquareTestNode", tmp_path)
        output = _node_output(node)
        node.stop_robot.assert_called()
    report = _read_report(tmp_path / f"{program}_results.json")
    assert report["evaluation_frame"] == ("map" if program == "nav" else "odom")
    assert expected in output
    assert report["result"] == expected
    assert report["all_passed"] is (expected == "PASS")
    _assert_dashboard(scripts.bridge, program, code, output, expected == "PASS")
    _assert_summary(scripts.summary, tmp_path, "IT-05" if program == "nav" else "IT-06", expected)


@pytest.mark.parametrize("program", ["nav", "nav_square"])
def test_aborted_navigation_replaces_old_success(
    scripts: Any, tmp_path: Path, program: str
) -> None:
    """Verlange eine neue unvollständige Messung nach Abbruch beider Fahrprogramme."""
    report_path = tmp_path / f"{program}_results.json"
    report_path.write_text('{"all_passed":true}')
    if program == "nav":
        node = _nav_node(scripts.nav, 0.0, 0.0)
        node.get_current_pose.side_effect = KeyboardInterrupt
        code = _run_cli(scripts.nav, node, "NavTestNode", tmp_path)
    else:
        node = _run_square(scripts.square, tmp_path, 0.0, 0.0)
        node.drive_straight = MagicMock(side_effect=[None, KeyboardInterrupt])
        code = _run_cli(scripts.square, node, "NavSquareTestNode", tmp_path)
    report = _read_report(report_path)
    assert code != 0 and not report["all_passed"]
    assert report["result"] == "UNVOLLSTÄNDIG"


def test_duplicate_goal_and_missing_measurements_are_incomplete(scripts: Any) -> None:
    """Prüfe, dass ein altes positives Einzelurteil keine fehlende Messung verdeckt."""
    validation = scripts.nav.validation
    names = list(scripts.square.SQUARE_TARGETS)
    rows = [{"waypoint": name, "xy_error": 0.0, "yaw_error": 0.0, "passed": True} for name in names]
    for invalid in [
        [],
        rows[:-1],
        [*rows[:-1], rows[0]],
        [*rows[:-1], {"waypoint": names[-1], "passed": True}],
    ]:
        assert (
            validation.evaluate_waypoints(invalid, names, require_nav2=False)["result"]
            == "UNVOLLSTÄNDIG"
        )
    assert not validation.evaluate_waypoints(rows, names, require_nav2=True)["all_passed"]
    target = {"x": 0, "y": 0, "yaw": math.pi - 0.01}
    assert math.isclose(validation.pose_errors(target, {**target, "yaw": -math.pi + 0.01})[1], 0.02)


@pytest.mark.parametrize(
    ("successes", "offsets_cm", "expected"),
    [
        (7, [1.0] * 7 + [None] * 3, "FAIL"),
        (8, [1.0] * 8 + [None] * 2, "PASS"),
        (10, [1.99] * 10, "PASS"),
        (10, [2.00] * 10, "FAIL"),
        (10, [2.01] * 10, "FAIL"),
        (10, [1.999] * 10, "PASS"),
        (10, [3.0] * 10, "FAIL"),
        (10, [1.99, -1.99] * 5, "PASS"),
        (10, [3.0, -3.0] * 5, "FAIL"),
        (10, [0.1] * 9 + [-3.18], "FAIL"),
        (10, [1.0] * 9 + [None], "UNVOLLSTÄNDIG"),
        (10, [1.0] * 9 + [math.nan], "UNVOLLSTÄNDIG"),
        (10, [1.0] * 9 + [math.inf], "UNVOLLSTÄNDIG"),
        (0, [None] * 10, "FAIL"),
        (9, [1.0] * 9, "UNVOLLSTÄNDIG"),
        (0, [], "UNVOLLSTÄNDIG"),
    ],
)
def test_docking_outputs_agree(
    scripts: Any, tmp_path: Path, successes: int, offsets_cm: list[float | None], expected: str
) -> None:
    """Prüfe FA-16 mit festem Nenner, Ausreißern und Fehlern bis zum Dashboard."""
    node = _dock_node(scripts.dock, tmp_path, offsets_cm, successes)
    node.start_trial = MagicMock()
    node.cancel_requested = len(offsets_cm) < 10
    scripts.dock.os = SimpleNamespace(isatty=lambda _: False, path=scripts.dock.os.path)
    code = _run_cli(scripts.dock, node, "DockingTestNode", tmp_path)
    report = _read_report(tmp_path / "docking_results.json")
    output = _node_output(node)
    assert expected in output
    assert report["result"] == expected
    assert report["all_passed"] is (expected == "PASS")
    assert report["statistik"]["erfolgsquote_pct"] == successes * 10
    assert report["statistik"]["erfolge"] == successes
    _assert_dashboard(scripts.bridge, "docking", code, output, expected == "PASS")
    _assert_summary(scripts.summary, tmp_path, "IT-07", expected)


def test_docking_keeps_raw_offset_and_requires_unique_trials(scripts: Any, tmp_path: Path) -> None:
    """Prüfe die echte Ablage vor der Rundung und eine versehentlich doppelte Nummer."""
    node = _dock_node(scripts.dock, tmp_path, [0.1] * 9, 9)
    node.trial_number = 10
    node.state = node.DOCKED
    node.last_marker_width_px = None
    node.started_at_s = 0.0
    node.range_m = 0.29
    node.odom_yaw = node.odom_yaw_start = 0.0
    node.finish_trial(-1.999)
    assert node.write_results()
    report = _read_report(tmp_path / "docking_results.json")
    assert report["statistik"]["max_abs_offset_cm"] == 1.999
    assert report["versuche"][-1]["lat_versatz_cm"] == -1.999
    node.trials[-1]["versuch"] = 9
    assert not node.write_results()
    assert not _read_report(tmp_path / "docking_results.json")["complete"]


@pytest.mark.parametrize(
    ("last_delay_ms", "fault", "passed", "counts"),
    [
        (5.0, "", True, {}),
        (299.0, "", True, {}),
        (299.9999, "", True, {}),
        (300.0, "", False, {}),
        (301.0, "", False, {}),
        (400.0, "", False, {}),
        (500.0, "", False, {"late": 1, "timeouts": 1}),
        (550.0, "", False, {"late": 1, "timeouts": 1}),
        (None, "", False, {"missing": 1, "timeouts": 1}),
        (5.0, "duplicate", False, {"duplicates": 1}),
        (5.0, "previous", False, {"duplicates": 1, "missing": 1, "timeouts": 1}),
        (5.0, "foreign", False, {"unmatched": 1, "missing": 1, "timeouts": 1}),
        (120.0, "average", True, {}),
        (5.0, "other_test", False, {}),
    ],
)
def test_latency_outputs_agree(
    scripts: Any,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    last_delay_ms: float | None,
    fault: str,
    passed: bool,
    counts: dict[str, int],
) -> None:
    """Prüfe vollständige Zuordnung, Maximum und IT-09-Gesamturteil bis zum Dashboard."""
    module = scripts.latency
    delays_ms = [120.0] * 99 if fault == "average" else [5.0] * 99
    latency = _measure(module, [*delays_ms, last_delay_ms], fault)
    metrics = latency["metrics"]
    assert len({row["velocity_x_mps"] for row in metrics["measurements"]}) == 100
    for name in ("missing", "late", "timeouts", "duplicates", "unmatched"):
        assert metrics[name] == counts.get(name, 0)
    assert metrics["samples"] == 100 - counts.get("missing", 0)
    assert latency["result"] == ("PASS" if passed or fault == "other_test" else "FAIL")
    if last_delay_ms == 400:
        assert metrics["p95_ms"] == 5.0 and metrics["avg_ms"] < 10.0
    tests = [latency, *[{"name": name, "result": "PASS"} for name in module.PHASE_TESTS[1:]]]
    if fault == "other_test":
        tests[2]["result"] = "FAIL"
    module.run_all_tests = AsyncMock(return_value=tests)
    module.asyncio = asyncio
    module.time = SimpleNamespace(sleep=lambda _: None)
    module.threading = MagicMock()
    code = _run_cli(module, MagicMock(), "DashboardTestNode", tmp_path)
    output = capsys.readouterr().out
    report = _read_report(tmp_path / "dashboard_results.json")
    assert report["tests"][0] == latency
    assert report["all_passed"] is passed
    assert f"max={metrics['max_ms']} ms" in output
    assert ("PHASE 5: PASS" if passed else "PHASE 5: FAIL") in output
    if counts:
        assert "UNVOLLSTÄNDIG" in output
    _assert_dashboard(scripts.bridge, "dashboard_latency", code, output, passed)
    expected = "UNVOLLSTÄNDIG" if counts else "PASS" if passed else "FAIL"
    _assert_summary(scripts.summary, tmp_path, "IT-09", expected)
    assert report["complete"] is (not counts)
    assert report["result"] == expected


@pytest.mark.parametrize("error", [KeyboardInterrupt, ConnectionError])
def test_latency_aborted_run_cannot_reuse_success(
    scripts: Any, tmp_path: Path, error: type[BaseException]
) -> None:
    """Ersetze ein positives IT-09-Ergebnis bei Abbruch und verweigere leere Testreihen."""
    module = scripts.latency
    assert not module.evaluate_dashboard([])["all_passed"]
    assert not module.evaluate_dashboard([{"name": "notaus", "result": "PASS"}])["all_passed"]
    assert not _measure(module, [])["complete"]
    module.run_all_tests = AsyncMock(side_effect=error)
    module.asyncio = asyncio
    module.time = SimpleNamespace(sleep=lambda _: None)
    module.threading = MagicMock()
    path = tmp_path / "dashboard_results.json"
    path.write_text('{"all_passed":true}')
    assert _run_cli(module, MagicMock(), "DashboardTestNode", tmp_path) != 0
    assert not _read_report(path)["all_passed"]
    _assert_summary(scripts.summary, tmp_path, "IT-09", "UNVOLLSTÄNDIG")


def test_latency_rejects_replies_before_send_and_wrong_turn_rate(scripts: Any) -> None:
    """Verlange die passende Kennung, nichtnegative Dauer und unveränderte Gierrate."""
    for reply in ((0.999, 0.04, 0.0), (1.001, 0.04, 0.1), (math.nan, 0.04, 0.0)):
        result = scripts.latency.evaluate_latency({0.04: 1_000_000_000}, [reply], 1)
        assert not result["complete"] and result["metrics"]["unmatched"] == 1
    assert (
        scripts.latency.evaluate_latency(
            {0.04: 1_000_000_000}, [(1.002, 0, 0), (1.003, 0.04, 0)], 1
        )["result"]
        == "PASS"
    )


def test_recorded_navigation_and_docking(scripts: Any, tmp_path: Path) -> None:
    """Wiederhole nur die belegten Teile von P4 anhand der protokollierten Einzelwerte."""
    source = SCRIPTS.parents[1] / "planung/messprotokoll_phase4.md"
    navigation, docking = source.read_text(encoding="utf-8").split("### Testfall 4.2", 1)
    navigation = navigation.split("#### Schritt 3: Nav2-Waypoint-Navigation", 1)[1]
    fields = {
        label.strip(): value.strip()
        for line in navigation.splitlines()
        if line.startswith("| WP")
        for label, value in [line.strip("|").split("|")]
    }

    def number(field: str) -> float:
        """Lies den Dezimalwert vor der Einheit im historischen Protokoll."""
        return float(field.split()[0].replace(",", "."))

    rows = [
        {
            "waypoint": goal["name"],
            "status": fields[f"WP{index} Status"],
            "duration": number(fields[f"WP{index} Dauer"]),
            "xy_error": number(fields[f"WP{index} xy-Fehler"]),
            "yaw_error": number(fields[f"WP{index} Gier-Fehler"]),
        }
        for index, goal in enumerate(scripts.nav.WAYPOINTS, 1)
    ]
    assert scripts.nav.generate_report(rows, tmp_path)
    assert max(row["xy_error"] for row in rows) == 0.0217
    assert max(row["yaw_error"] for row in rows) == 0.0366
    _assert_summary(scripts.summary, tmp_path, "IT-05", "PASS")
    assert not (tmp_path / "nav_square_results.json").exists()

    trials = []
    for line in docking.split("### Bewertung Phase 4", 1)[0].splitlines():
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) == 6 and cells[0].isdigit():
            trials.append(
                {
                    "versuch": int(cells[0]),
                    "erfolg": cells[1] == "Ja",
                    "lat_versatz_cm": number(cells[3]),
                }
            )
    node = _dock_node(scripts.dock, tmp_path, [], 0)
    node.trials = trials
    assert not node.write_results()
    report = _read_report(tmp_path / "docking_results.json")
    assert report["complete"] and report["statistik"]["erfolge"] == 10
    assert math.isclose(report["statistik"]["mittlerer_versatz_cm"], 0.726)
    assert report["statistik"]["max_abs_offset_cm"] == 3.18
    assert trials[8]["lat_versatz_cm"] == -3.18
    _assert_summary(scripts.summary, tmp_path, "IT-07", "FAIL")


def test_legacy_summaries_do_not_prove_completion(scripts: Any, tmp_path: Path) -> None:
    """Verhindere eine nachträgliche Freigabe mit alten Zusammenfassungen ohne Einzeldaten."""
    archive = SCRIPTS.parents[1] / "validation/IT-09/20261226_1054/ergebnis.json"
    old_dashboard = _read_report(archive)
    metrics = old_dashboard["tests"][0]["metrics"]
    assert metrics["samples"] == 100 and metrics["max_ms"] == 251.6
    assert "measurements" not in metrics
    assert not scripts.latency.evaluate_dashboard(old_dashboard["tests"])["complete"]
    old_reports = {
        "nav": {"waypoints": [{"xy_error": 0.04, "yaw_error": 0.08}]},
        "nav_square": {"all_passed": True},
        "docking": {"statistik": {"erfolgsquote_pct": 100.0, "mittlerer_versatz_cm": 0.73}},
        "dashboard": old_dashboard,
    }
    for key, report in old_reports.items():
        (tmp_path / f"{key}_results.json").write_text(json.dumps(report), encoding="utf-8")
    for test_id in ("IT-05", "IT-06", "IT-07", "IT-09"):
        _assert_summary(scripts.summary, tmp_path, test_id, "UNVOLLSTÄNDIG")


def test_nav_requires_action_and_exact_limits(scripts: Any, tmp_path: Path) -> None:
    """Trenne abgelehnte Ziele und fehlenden Status und prüfe die nächste größere Zahl."""
    rows = [
        {"waypoint": goal["name"], "xy_error": 0.03, "yaw_error": -0.05, "status": "ERREICHT"}
        for goal in scripts.nav.WAYPOINTS
    ]
    assert scripts.nav.generate_report(rows, tmp_path)
    for fault in (
        {"status": "ABGEBROCHEN"},
        {"xy_error": math.nextafter(0.03, math.inf)},
        {"yaw_error": math.nextafter(-0.05, -math.inf)},
    ):
        assert not scripts.nav.generate_report([{**rows[0], **fault}, *rows[1:]], tmp_path)
        _assert_summary(scripts.summary, tmp_path, "IT-05", "FAIL")
    del rows[0]["status"]
    assert not scripts.nav.generate_report(rows, tmp_path)
    _assert_summary(scripts.summary, tmp_path, "IT-05", "UNVOLLSTÄNDIG")


@pytest.mark.parametrize(
    ("elapsed_s", "expected"), [(59.99, "PASS"), (60.0, "FAIL"), (60.01, "FAIL")]
)
def test_timeout_precedes_docking_decision(
    scripts: Any, tmp_path: Path, elapsed_s: float, expected: str
) -> None:
    """Ein zu spät beobachteter Marker darf den achten Erfolg nicht nachliefern."""
    module = scripts.dock
    module.time = SimpleNamespace(monotonic=lambda: 100.0)
    node = _dock_node(module, tmp_path, [1.0] * 7 + [None, None], 7)
    node.stop_robot = MagicMock()
    node._estimate_lateral_offset_cm = MagicMock(return_value=-1.999)
    node.trial_number = 10
    node.trial_active = True
    node.state = node.APPROACHING
    node.last_marker_width_px = 120.0
    node.last_marker_at_s = 99.95
    node.last_marker_corners = object()
    node.started_at_s = 100.0 - elapsed_s
    node.trial_timeout_s = 60.0
    node.backup_until_s = 0.0
    node.range_m = 0.29
    node.docking_distance_m = 0.30
    node.odom_yaw = node.odom_yaw_start = 0.0
    node.watchdog_callback()
    node.stop_robot.assert_called_once()
    assert not node.trial_active
    assert node.write_results() is (expected == "PASS")
    if expected == "PASS":
        node._estimate_lateral_offset_cm.assert_called_once()
        assert node.trials[-1]["lat_versatz_cm"] == -1.999
    else:
        node._estimate_lateral_offset_cm.assert_not_called()
        assert node.trials[-1]["state"] == "TIMEOUT"
    _assert_summary(scripts.summary, tmp_path, "IT-07", expected)


@pytest.mark.parametrize("with_failure", [False, True])
def test_summary_command_writes_to_results_directory(
    scripts: Any, tmp_path: Path, with_failure: bool
) -> None:
    """Prüfe den eigenständigen Aufruf ohne Schreibzugriff auf den Projektordner."""
    import subprocess

    script = tmp_path / "validation_report.py"
    script.write_bytes((SCRIPTS / script.name).read_bytes())
    directory = tmp_path / "results"
    directory.mkdir()
    if with_failure:
        assert not _dock_node(scripts.dock, directory, [3.0] * 10, 10).write_results()
    process = subprocess.run(
        [sys.executable, "-B", str(script), str(directory)],
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    assert process.returncode == 1, process.stderr
    (report_path,) = directory.glob("validation_report_*.md")
    content = report_path.read_text(encoding="utf-8")
    assert content in process.stdout
    status = "NICHT BESTANDEN" if with_failure else "UNVOLLSTAENDIG"
    assert f"Gesamtbewertung: {status}" in content
    assert not list(tmp_path.glob("validation_report_*.md"))


def test_summary_rejects_truncated_reports(scripts: Any, tmp_path: Path) -> None:
    """Ein alter PASS-Kopf darf keine nachträglich gekürzte Messreihe aufwerten."""
    assert _dock_node(scripts.dock, tmp_path, [1.0] * 10, 10).write_results()
    dock_file = tmp_path / "docking_results.json"
    docking = _read_report(dock_file)
    docking["versuche"].pop()
    dock_file.write_text(json.dumps(docking), encoding="utf-8")
    _assert_summary(scripts.summary, tmp_path, "IT-07", "UNVOLLSTÄNDIG")

    module = scripts.latency
    tests = [_measure(module, [5.0] * 100)]
    tests.extend({"name": name, "result": "PASS"} for name in module.PHASE_TESTS[1:])
    assert module.write_results(tests, str(tmp_path))
    latency_file = tmp_path / "dashboard_results.json"
    dashboard = _read_report(latency_file)
    dashboard["tests"][0]["metrics"]["measurements"].pop()
    latency_file.write_text(json.dumps(dashboard), encoding="utf-8")
    _assert_summary(scripts.summary, tmp_path, "IT-09", "UNVOLLSTÄNDIG")


def test_missing_tf_sample_blocks_nav2_success(scripts: Any, tmp_path: Path) -> None:
    """Verlange alle drei TF-Abfragen auch bei erfolgreicher Nav2-Aktion."""
    node = _nav_node(scripts.nav, 0.0, 0.0)
    poses = list(node.get_current_pose.side_effect)
    poses[2] = None
    node.get_current_pose.side_effect = poses
    assert _run_cli(scripts.nav, node, "NavTestNode", tmp_path) != 0
    report = _read_report(tmp_path / "nav_results.json")
    assert report["waypoints"][0]["xy_error"] is None
    assert report["result"] == "UNVOLLSTÄNDIG"
    _assert_summary(scripts.summary, tmp_path, "IT-05", "UNVOLLSTÄNDIG")


def test_summary_passes_with_all_selected_criteria_proven(
    scripts: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Kontrolliere den Positivpfad des Generators mit einem auf IT-07 begrenzten Katalog."""
    module = scripts.summary
    criteria = [item for item in module.KRITERIEN if item["datei"] == "docking"]
    assert len(criteria) == 1
    monkeypatch.setattr(module, "KRITERIEN", criteria)
    assert _dock_node(scripts.dock, tmp_path, [1.99] * 10, 10).write_results()
    report, passed = module.build_report(tmp_path)
    assert passed and "Gesamtbewertung: BESTANDEN" in report
