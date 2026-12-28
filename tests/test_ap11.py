"""Prüfe AP11 mit Grenzfällen und getrennten Belegen für Probe, Simulation und Fahrzeug."""

import hashlib
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import ap11
import ap11_bags as bags
import ap11_checks as checks
import ap11_lab as lab
import pytest
import yaml


def test_simulation_never_qualifies_as_radar(tmp_path: Path) -> None:
    """Ein bestandener Durchlauf lässt alle realen Nachweise offen."""
    path = tmp_path / "virtual.json"
    ap11.create(path, synthetic=True)
    result = ap11.evaluate(path)
    assert result["status"] == "PASS" and set(result["gates"].values()) == {"OPEN"}
    assert "SYNTHETISCH" in ap11.render(result)
    with pytest.raises(FileExistsError):
        ap11.create(path, synthetic=True)
    data = json.loads(path.read_text())
    data["mode"] = "hardware"
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        ap11.evaluate(path)
    with pytest.raises(ValueError):
        ap11.evaluate(path, result["sha256"])


def test_t12_off_and_no_raw_can() -> None:
    """Ein ausgeschalteter Simulator liefert keine Ziele, auch keine CAN-Rohdaten."""
    data = lab.radar()
    assert checks.radar(data).status == "PASS"
    assert lab.radar(enabled=False)["frames"] == []
    data["disabled_frames"] = data["frames"][:1]
    assert checks.radar(data).status == "FAIL"
    data["disabled_frames"] = []
    data["can_raw_frames"] = 1
    assert checks.radar(data).status == "FAIL"


@pytest.mark.parametrize(
    ("delay_us", "status"), [(99999, "PASS"), (100000, "FAIL"), (100001, "FAIL")]
)
def test_command_proposal(delay_us: int, status: str) -> None:
    """T-16 prüft den automatisierten Eingang mit strikter Grenze."""
    data = lab.chain()
    event = data[0]
    event["stages"][-1]["done_us"] = event["sensor_us"] + delay_us
    assert checks.chain(data).status == status


@pytest.mark.parametrize("key", ["source", "sensor_us", "cycle", "input", "output"])
def test_lineage(key: str) -> None:
    """Kein Umstempeln oder Vertauschen der Quellzyklen zwischen den Stufen."""
    data = lab.chain()
    data[2]["stages"][2][key] = data[1]["stages"][1][key] if key != "source" else "camera"
    assert checks.chain(data).status == "FAIL"


@pytest.mark.parametrize(
    ("delta_us", "status"), [(49999, "PASS"), (50000, "PASS"), (50001, "FAIL")]
)
def test_sync_applies_to_full_span(delta_us: int, status: str) -> None:
    """Einzelne benachbarte Messwerte reichen für FA-18 nicht aus."""
    frames = lab.perception()
    times = frames[0]["stamps_us"]
    times["camera"] = times["lidar"] - delta_us
    assert checks.perception(frames).status == status


@pytest.mark.parametrize(
    ("lost", "extras", "status"), [(5, 1, "PASS"), (6, 1, "FAIL"), (5, 2, "FAIL")]
)
def test_detection_is_one_to_one(lost: int, extras: int, status: str) -> None:
    """Mehrfacherkennung desselben Ziels bringt keinen zweiten Treffer."""
    frames = lab.perception()
    for frame in frames[:lost]:
        frame["objects"] = []
    frames[-1]["objects"] *= 1 + extras
    assert checks.perception(frames).status == status


def test_radar_and_lidar_need_one_identity() -> None:
    """Für dasselbe Ziel ist eine gemeinsame Kennung notwendig."""
    model = lab.environment()
    model["frames"][3]["moving"]["radar_id"] = "other"
    assert checks.environment(model).status == "FAIL"


def test_continuity_of_each_target() -> None:
    """Die bessere Objektspur gleicht eine schlechtere nicht aus."""
    model = lab.environment()
    for frame in model["frames"][:3]:
        frame["moving"] = None
    assert checks.environment(model).status == "FAIL"


@pytest.mark.parametrize(("bad_count", "status"), [(1, "PASS"), (2, "FAIL")])
def test_prediction_p95(bad_count: int, status: str) -> None:
    """Bei 30 Vorhersagen ist Rang 29 maßgeblich."""
    rows = lab.predictions()
    for row in rows[:bad_count]:
        row["prediction_mm"][0] += 300
    assert checks.prediction(rows).status == status


def test_missing_forecast_stops() -> None:
    """Fehlt eine Prognose, darf kein günstiger Umweg den Halt verdrängen."""
    assert (
        lab.choose(
            forecast=False, blocked=True, leader=False, wait_ms=9000, onward_ms=1000, detour_ms=1
        )
        == "stop"
    )


@pytest.mark.parametrize(
    ("detour_ms", "expected"), [(6999, "detour"), (7000, "wait"), (7001, "wait"), (None, "wait")]
)
def test_only_faster_eligible_detour(detour_ms: int | None, expected: str) -> None:
    """Gleiche Kosten und eine unzulässige Route lassen den AMR warten."""
    assert (
        lab.choose(
            forecast=True,
            blocked=True,
            leader=False,
            wait_ms=2000,
            onward_ms=5000,
            detour_ms=detour_ms,
        )
        == expected
    )


def test_safety_has_independent_veto() -> None:
    """Ein einziger durchgelassener Drehbefehl verletzt den Vorrang."""
    rows = lab.decisions()
    rows[-1]["protected_yaw_rate_radps"] = 0.01
    assert checks.behavior(rows).status == "FAIL"


def test_contact_between_samples() -> None:
    """Eine Querung zur selben Zeit kann zwischen zwei freien Stützstellen liegen."""
    runs = lab.trips()
    runs[0]["points"][0].update(ego_mm=[0, 0], object_mm=[500, -500])
    runs[0]["points"][1].update(ego_mm=[1000, 0], object_mm=[500, 500])
    assert checks.trajectory(runs).status == "FAIL"


def test_mean_is_not_rmse() -> None:
    """IT-04 weist zusätzlich zum maßgeblichen Mittel auch den RMSE aus."""
    data = lab.path_errors()
    data["pairs"][0]["estimate_mm"] = [1000, 0]
    assert checks.path_error(data).status == "PASS"
    data["chain_active"] = False
    assert checks.path_error(data).status == "FAIL"


def test_waypoints_require_chain_and_pose() -> None:
    """IT-06 darf ein altes Urteil bei falscher Einzelpose nicht wiederverwenden."""
    data = lab.square()
    data["waypoints"][3]["after_drive"]["odom"]["x"] = 0.031
    assert checks.square(data).status == "FAIL"


@pytest.mark.parametrize(
    ("delay_us", "status"), [(199999, "PASS"), (200000, "PASS"), (200001, "FAIL")]
)
def test_planning_and_switch_limit(delay_us: int, status: str) -> None:
    """IT-13 und IT-14 erlauben jeweils genau 200 ms, aber messen verschiedene Intervalle."""
    runs = lab.trips()
    for run in runs:
        for point in run["points"]:
            point["trajectory_us"] = point["sensor_us"] + delay_us
    assert checks.trajectory(runs).status == status
    decisions = lab.decisions()
    decisions[-1]["decision_us"] = decisions[-1]["event_us"] + delay_us
    assert checks.behavior(decisions).status == status


def test_planning_percentile() -> None:
    """Für 210 Punkte entscheidet Rang 200. Zehn Überschreitungen verändern ihn noch nicht."""
    trips = lab.trips()
    for run in trips:
        run["points"][0]["trajectory_us"] += 90000
    assert checks.trajectory(trips).status == "PASS"
    trips[0]["points"][1]["trajectory_us"] += 90000
    assert checks.trajectory(trips).status == "FAIL"


def test_invalid_trip() -> None:
    """Ein am Ziel beginnender Lauf und eine fehlende Planungsperiode zählen nicht."""
    runs = lab.trips()
    runs[1]["points"][0]["ego_mm"] = [1500, 0]
    assert checks.trajectory(runs).status == "FAIL"
    runs = lab.trips()
    runs[1]["points"].pop(10)
    assert checks.trajectory(runs).status == "FAIL"


def test_reference_and_mean() -> None:
    """Exakt 200 mm mittlerer Fehler verfehlen die strikte Anforderung."""
    data = lab.path_errors()
    for row in data["pairs"]:
        row["estimate_mm"][1] = 200
    assert checks.path_error(data).status == "FAIL"
    data["pairs"][0]["reference_mm"] = [0, 200]
    with pytest.raises(ValueError):
        checks.path_error(data)


def test_predicted_times_and_reference() -> None:
    """Ein Horizont ohne passenden Endpunkt oder eine kopierte Prognose zählt nicht."""
    rows = lab.predictions()
    with pytest.raises(ValueError):
        checks.prediction(rows[:-1])
    rows[0]["horizon_us"] = 1999999
    assert checks.prediction(rows).status == "FAIL"
    rows[0]["horizon_us"] = 3000000
    assert checks.prediction(rows).status == "FAIL"
    rows[0].update(horizon_us=2000000, reference_mm=rows[0]["prediction_mm"])
    with pytest.raises(ValueError):
        checks.prediction(rows)


def test_mean_exceeds_limit_despite_low_percentile() -> None:
    """Ein einzelner hoher Fehler kann das Mittel über 250 mm anheben."""
    rows = lab.predictions()
    for row in rows:
        row["prediction_mm"][1] += 230
    assert checks.prediction(rows).status == "PASS"
    rows[1]["prediction_mm"][1] += 1
    assert checks.prediction(rows).status == "FAIL"


def test_target_identity_requires_correct_location() -> None:
    """Ein gemeinsames Etikett an der falschen Position belegt keine Zuordnung."""
    data = lab.environment()
    track = data["frames"][0]["moving"]
    track.update(radar_mm=[2000, 0], lidar_mm=[2000, 0])
    assert checks.environment(data).status == "FAIL"


def test_inconsistent_sensors() -> None:
    """Alte Messpakete und Zukunftswerte sind auch bei kleinem Versatz ungültig."""
    rows = lab.perception()
    rows[0]["stamps_us"]["camera"] = rows[0]["observed_us"] + 1
    with pytest.raises(ValueError):
        checks.perception(rows)
    rows = lab.perception()
    rows[1]["stamps_us"] = rows[0]["stamps_us"]
    with pytest.raises(ValueError):
        checks.perception(rows)


def test_broken_time_and_class() -> None:
    """Lücken, negative Stufenzeiten und falsche Klassen bleiben erkennbar."""
    data = lab.radar()
    data["frames"][1]["sensor_us"] += 1
    assert checks.radar(data).status == "FAIL"
    events = lab.chain()
    events[2]["stages"][2]["done_us"] = 0
    with pytest.raises(ValueError):
        checks.chain(events)
    events = lab.chain()
    events[2]["stages"].pop()
    with pytest.raises(ValueError):
        checks.chain(events)
    rows = lab.perception()
    for row in rows[:2]:
        row["objects"][0]["class"] = "dynamic"
    assert checks.perception(rows).status == "FAIL"


def test_cli(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Unterscheide leere, bestandene und verletzte Versuche sowie das leere Inventar."""

    def run(*args: str) -> int:
        """Rufe denselben Einstieg wie im Terminal auf."""
        monkeypatch.setattr(sys, "argv", ["ap11.py", *args])
        return ap11.main()

    path = tmp_path / "demo.json"
    assert run("init", str(tmp_path / "empty.json")) == 0
    assert run("check", str(tmp_path / "empty.json")) == 2
    assert run("demo", str(path)) == 0
    capsys.readouterr()
    assert (
        run("check", str(path), "--json", "--sha256", hashlib.sha256(path.read_bytes()).hexdigest())
        == 0
    )
    assert json.loads(capsys.readouterr().out)["status"] == "PASS"
    data = json.loads(path.read_text())
    data["cases"]["behavior"][0]["maneuver"] = "stop"
    data["cases"]["chain"][0]["sensor_us"] += 1
    path.write_text(json.dumps(data))
    assert ap11.evaluate(path)["checks"]["T-16"]["status"] == "INCOMPLETE"
    assert run("check", str(path)) == 1
    path.write_text('{"mode":"synthetic","mode":"synthetic"}')
    assert run("check", str(path)) == 2
    assert run("bags", str(tmp_path)) == 2


def _reference(folder: Path, scene: str, start_ns: int) -> dict[str, bytes]:
    """Erzeuge nur im Testordner eine kleine SQLite-Aufnahme samt simuliertem Tag-Inhalt."""
    folder.mkdir()
    catalog = yaml.safe_load(bags.CATALOG.read_text())
    spec = catalog["szenen"][scene]
    meta = {
        "format": "amr-referenzaufnahme/1",
        "szene": scene,
        "katalog_version": catalog["version"],
        "launch_wirksam": spec["launch"],
        "git_commit": "a" * 40,
        "abgebrochen": False,
        "dauer_soll_s": spec["dauer_s"],
    }
    (folder / "metadata_amr.yaml").write_text(yaml.safe_dump(meta))
    topics = spec["erwartet"]
    duration_ns = spec["dauer_s"] * 1000000000
    with closing(sqlite3.connect(folder / "test.db3")) as db:
        db.execute("CREATE TABLE topics (id INTEGER, name TEXT, type TEXT)")
        db.execute("CREATE TABLE messages (topic_id INTEGER, timestamp INTEGER)")
        for i, topic in enumerate(topics):
            db.execute(
                "INSERT INTO topics VALUES (?, ?, ?)", (i, topic, catalog["topics"][topic]["typ"])
            )
            db.execute(
                "INSERT INTO messages VALUES (?, ?)",
                (i, start_ns + duration_ns * i // (len(topics) - 1)),
            )
        db.commit()
    info = {
        "storage_identifier": "sqlite3",
        "relative_file_paths": ["test.db3"],
        "message_count": len(topics),
        "duration": {"nanoseconds": duration_ns},
    }
    (folder / "metadata.yaml").write_text(yaml.safe_dump({"rosbag2_bagfile_information": info}))
    (folder / "bag_check.md").write_text(
        f"# bag_check: {folder.name}\n| Szene | {scene}: Test |\n| Nachrichten | {len(topics)} |\n| Git-Commit | {'a' * 40} |\n"
    )
    return _tag_files(folder)


def _tag_files(folder: Path) -> dict[str, bytes]:
    """Binde die aktuelle Dateiliste an ein Tag ausschließlich im Arbeitsspeicher."""
    prefix = f"refs/tags/{bags.TAG}:validation/P-AD1/{folder.name}/"
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.iterdir()}
    return {
        prefix + "sha256.json": json.dumps(hashes).encode(),
        **{
            prefix + name: (folder / name).read_bytes()
            for name in ("bag_check.md", "metadata_amr.yaml")
        },
    }


@pytest.mark.parametrize(
    "defect",
    [
        "none",
        "tag",
        "checksum",
        "report",
        "duplicate",
        "copy",
        "type",
        "missing",
        "probe",
        "wal",
        "relabel",
        "duration",
        "other_probe",
    ],
)
def test_inventory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, defect: str) -> None:
    """Nur drei unterschiedliche, passende Aufnahmen mit Tag ergeben ein vollständiges Inventar."""
    tagged = {}
    for i, scene in enumerate(bags.SCENES):
        tagged.update(_reference(tmp_path / ("record_" + scene), scene, i + 1))

    def git(*args: str) -> bytes | None:
        """Ersetze jeglichen Git-Aufruf durch den Speicherinhalt des Tests."""
        if args[0] == "rev-parse":
            return None if defect == "tag" else b"tag-commit"
        return tagged.get(args[1])

    monkeypatch.setattr(bags, "_git", git)
    folder = tmp_path / "record_c_person"
    if defect == "checksum":
        (folder / "metadata.yaml").write_text((folder / "metadata.yaml").read_text() + "\n")
    elif defect == "report":
        (folder / "bag_check.md").unlink()
    elif defect == "duplicate":
        tagged.update(_reference(tmp_path / "second_a_stand", "a_stand", 9))
    elif defect == "copy":
        (folder / "test.db3").write_bytes((tmp_path / "record_a_stand/test.db3").read_bytes())
        tagged.update(_tag_files(folder))
    elif defect in ("type", "missing"):
        with closing(sqlite3.connect(folder / "test.db3")) as db:
            column = "type" if defect == "type" else "name"
            db.execute(f"UPDATE topics SET {column}='unexpected' WHERE id=0")
            db.commit()
        tagged.update(_tag_files(folder))
    elif defect == "probe":
        meta = folder / "metadata_amr.yaml"
        meta.write_text(meta.read_text().replace("c_person", "probe"))
        tagged.update(_tag_files(folder))
    elif defect == "wal":
        (folder / "test.db3-wal").touch()
    elif defect in ("relabel", "other_probe"):
        probe = tmp_path / "test_probe"
        _reference(probe, "probe", 46)
        if defect == "relabel":
            (probe / "test.db3").write_bytes((folder / "test.db3").read_bytes())
            (probe / "metadata.yaml").write_bytes((folder / "metadata.yaml").read_bytes())
    elif defect == "duration":
        meta = folder / "metadata.yaml"
        meta.write_text(meta.read_text().replace("60000000000", "60000000001"))
        tagged.update(_tag_files(folder))
    result = bags.inventory(tmp_path)
    assert result["status"] == ("PASS" if defect in ("none", "other_probe") else "INCOMPLETE")
    assert result["K7-V"] == "OPEN"


def test_chain_uses_radar_observations() -> None:
    """Ein langsamerer Wagen verschiebt die Wartephase im virtuellen Durchstich."""
    events = lab.chain(lab.radar(speed_mmps=200))
    waiting = [r["cycle"] for r in events if r["maneuver"] == "wait"]
    assert waiting == list(range(50, 81))
    assert checks.chain(events).status == "PASS"
    events[50]["command_mmps"] = 150
    assert checks.chain(events).status == "FAIL"


def test_no_release_on_interrupted_run() -> None:
    """Weder eine unterbrochene Quadratfahrt noch eine Zielanfahrt trotz Veto zählt."""
    data = lab.square()
    data["interrupted"] = True
    assert checks.square(data).status == "FAIL"
    runs = lab.trips()
    runs[0]["veto_mps"] = 0.15
    assert checks.trajectory(runs).status == "FAIL"


def test_cycle_and_decision_time() -> None:
    """Verlorene Zyklen und doppelte Ereignisse dürfen die Stichprobe nicht auffüllen."""
    data = lab.radar()
    data["frames"][3]["cycle"] = 4
    assert checks.radar(data).status == "FAIL"
    decisions = lab.decisions()
    decisions[5]["event_us"] = decisions[4]["event_us"]
    with pytest.raises(ValueError):
        checks.behavior(decisions)


def test_copied_crossings() -> None:
    """Auch zehn verschiedene Laufnummern können dieselbe Querung wiederholen."""
    runs = lab.trips()
    for run in runs[1:]:
        run["points"] = [dict(point) for point in runs[0]["points"]]
    result = checks.trajectory(runs)
    assert result.status == "INCOMPLETE"
    assert "p95" not in result.detail


def test_shifted_copy_is_still_the_same_crossing() -> None:
    """Eine andere Uhrzeit und ein passender Startpunkt reichen als Unterscheidung nicht aus."""
    runs = lab.trips()
    runs.reverse()
    assert checks.trajectory(runs).status == "PASS"
    for point in runs[0]["points"]:
        point["sensor_us"] += 500_000
        point["trajectory_us"] += 500_000
    assert checks.trajectory(runs).status == "PASS"
    for i in range(1, 20):
        runs[0]["points"][i]["object_mm"] = runs[1]["points"][i]["object_mm"]
    result = checks.trajectory(runs)
    assert result.status == "INCOMPLETE" and "9/10" in result.detail


def test_contact_on_prescribed_crossing() -> None:
    """Treffe den Wagen zwischen freien Stützstellen der unveränderten ersten Querung."""
    runs = lab.trips()
    runs[0]["points"][1]["ego_mm"] = [1500, -450]
    assert checks.trajectory(runs).status == "FAIL"


def test_duplicate_trajectory_in_export(tmp_path: Path) -> None:
    """Eine fehlende Variante hält IT-14 und das Gesamtergebnis offen."""
    path = tmp_path / "crossing.json"
    ap11.create(path, synthetic=True)
    data = json.loads(path.read_text())
    runs = data["cases"]["trajectory"]
    runs[5]["points"] = runs[2]["points"]
    path.write_text(json.dumps(data))
    result = ap11.evaluate(path)
    assert result["checks"]["IT-14"]["status"] == result["status"] == "INCOMPLETE"
    assert all(value == "OPEN" for value in result["gates"].values())
