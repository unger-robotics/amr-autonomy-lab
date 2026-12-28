"""Inventarisiere lokale K7-V-Aufnahmen lesend und trenne Proben von Referenzszenen."""

import hashlib
import json
import re
import sqlite3
import subprocess
from collections import Counter
from contextlib import closing
from pathlib import Path

import yaml
from ap08_checks import Row, integer, require

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "amr/pi5/ros2_ws/src/my_bot/config/reference_bags.yaml"
TAG = "k7v-refbags-v1"
SCENES = ("a_stand", "b_nav2", "c_person")


def _digest(path: Path) -> str:
    """Lies große Dateien blockweise und bilde SHA-256 über die Originalbytes."""
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _git(*args: str) -> bytes | None:
    """Lies das lokale Tag oder ein darin gespeichertes Artefakt ohne Netzaufruf."""
    result = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, check=False)
    return result.stdout if result.returncode == 0 else None


def _tag_matches(folder: Path, hashes: dict[str, str]) -> bool:
    """Vergleiche Bericht, Metadaten und Manifest mit dem geplanten Referenz-Tag."""
    prefix = f"refs/tags/{TAG}:validation/P-AD1/{folder.name}/"
    manifest = _git("show", prefix + "sha256.json")
    if manifest is None or json.loads(manifest) != hashes:
        return False
    return all(
        _git("show", prefix + name) == (folder / name).read_bytes()
        for name in ("bag_check.md", "metadata_amr.yaml")
    )


def _counts(files: list[Path], catalog: Row, duration_ns: int) -> Counter[str]:
    """Zähle tatsächlich vorhandene Nachrichten ohne ROS-Import und ohne SQLite-Schreibzugriff."""
    counts: Counter[str] = Counter()
    starts_ns = []
    ends_ns = []
    for path in files:
        require(
            not any(Path(str(path) + suffix).exists() for suffix in ("-wal", "-journal")),
            "Nicht abgeschlossene SQLite-Aufnahme",
        )
        with closing(
            sqlite3.connect(path.resolve().as_uri() + "?mode=ro&immutable=1", uri=True)
        ) as db:
            for topic, kind, count, start_ns, end_ns in db.execute(
                "SELECT t.name,t.type,COUNT(*),MIN(m.timestamp),MAX(m.timestamp) "
                "FROM messages m LEFT JOIN topics t ON m.topic_id=t.id GROUP BY t.name,t.type"
            ):
                require(topic is not None, "Unbekannte Topic-ID")
                if topic in catalog["topics"]:
                    require(
                        kind == catalog["topics"][topic]["typ"],
                        f"Abweichender Nachrichtentyp bei {topic}",
                    )
                starts_ns.append(integer(start_ns))
                ends_ns.append(integer(end_ns))
                counts[topic] += count
    require(
        bool(starts_ns) and max(ends_ns) - min(starts_ns) == duration_ns, "Aufnahmedauer abweichend"
    )
    return counts


def inspect_bag(folder: Path, catalog: Row) -> Row:
    """Prüfe eine abgeschlossene SQLite-Aufnahme gegen den K7-V-Katalog.

    Args:
        folder: Einzelner lokaler Aufnahmeordner mit unveränderten Begleitdateien.
        catalog: Versionierter Projektkatalog mit Szenen, Pflicht-Topics und Startargumenten.

    Returns:
        Befund mit Nachrichtenanzahl, Herkunft, Dateiprüfsummen und Tagvergleich.
    """
    meta = yaml.safe_load((folder / "metadata_amr.yaml").read_text())
    scene = meta["szene"]
    spec = catalog["szenen"][scene]
    info = yaml.safe_load((folder / "metadata.yaml").read_text())["rosbag2_bagfile_information"]
    files = sorted(folder.glob("*.db3"))
    require(
        info["storage_identifier"] == "sqlite3"
        and bool(files)
        and sorted(info["relative_file_paths"]) == [p.name for p in files],
        "Unvollständige SQLite-Dateiliste",
    )
    duration_ns = integer(info["duration"]["nanoseconds"])
    counts = _counts(files, catalog, duration_ns)
    report = folder / "bag_check.md"
    hashes = {
        p.name: _digest(p)
        for p in [*files, folder / "metadata.yaml", folder / "metadata_amr.yaml", report]
    }
    missing = [topic for topic in spec["erwartet"] if counts[topic] == 0]
    launch = meta["launch_wirksam"]
    differences = [k for k, v in spec["launch"].items() if launch.get(k) != v]
    total = sum(counts.values())
    report_text = report.read_text()
    valid = (
        folder.name.endswith("_" + scene)
        and meta["format"] == "amr-referenzaufnahme/1"
        and meta["abgebrochen"] is False
        and meta["katalog_version"] == catalog["version"]
        and not differences
        and not missing
        and total == integer(info["message_count"])
        and total > 0
        and duration_ns > 0
        and meta["dauer_soll_s"] == spec["dauer_s"]
        and re.fullmatch(r"[a-f0-9]{40}", meta["git_commit"]) is not None
        and report_text.startswith("# bag_check: " + folder.name + "\n")
        and f"| Szene | {scene}:" in report_text
        and f"| Nachrichten | {total} |" in report_text
        and f"| Git-Commit | {meta['git_commit']}" in report_text
    )
    tagged = scene in SCENES and valid and _tag_matches(folder, hashes)
    return {
        "folder": folder.name,
        "scene": scene,
        "messages": total,
        "duration_ns": duration_ns,
        "requested_s": meta["dauer_soll_s"],
        "catalog_s": spec["dauer_s"],
        "catalog_match": valid,
        "missing_topics": missing,
        "launch_differences": differences,
        "git_commit": meta["git_commit"],
        "sha256": hashes,
        "tag_bound": tagged,
        "classification": "PROBE" if scene == "probe" else "MATCH" if tagged else "INCOMPLETE",
    }


def inventory(root: Path) -> Row:
    """Verlange alle drei Szenen und das Tag. Rohdaten und Git bleiben unverändert.

    Args:
        root: Ordner mit abgeschlossenen SQLite-Aufnahmen, jeweils in einem Unterordner.

    Returns:
        Inventar einschließlich Proben. Fehler einzelner Aufnahmen stehen im Befund.

    Raises:
        ValueError: Der lokale Aufnahmeordner fehlt.
    """
    require(root.is_dir(), "Lokaler Aufnahmeordner fehlt")
    catalog = yaml.safe_load(CATALOG.read_text())
    results = []
    for folder in sorted(root.iterdir()):
        if (
            not folder.is_dir()
            or not (folder / "metadata_amr.yaml").exists()
            and not list(folder.glob("*.db3"))
        ):
            continue
        try:
            results.append(inspect_bag(folder, catalog))
        except (
            OSError,
            ValueError,
            TypeError,
            AttributeError,
            KeyError,
            sqlite3.Error,
            yaml.YAMLError,
        ) as exc:
            results.append(
                {"folder": folder.name, "classification": "INCOMPLETE", "error": str(exc)}
            )
    tag = _git("rev-parse", "--verify", f"refs/tags/{TAG}^{{commit}}")
    references = [r for r in results if r["classification"] != "PROBE"]
    raw_hashes = [
        digest
        for r in references
        for name, digest in r.get("sha256", {}).items()
        if name.endswith(".db3")
    ]
    probe_hashes = {
        digest
        for r in results
        if r["classification"] == "PROBE"
        for name, digest in r["sha256"].items()
        if name.endswith(".db3")
    }
    distinct = len(raw_hashes) == len(set(raw_hashes)) and probe_hashes.isdisjoint(raw_hashes)
    ready = (
        tag is not None
        and distinct
        and len(references) == 3
        and {r.get("scene") for r in references} == set(SCENES)
        and all(r["classification"] == "MATCH" for r in references)
    )
    return {
        "status": "PASS" if ready else "INCOMPLETE",
        "tag": TAG,
        "tag_commit": tag.decode().strip() if tag else None,
        "duplicate_reference_data": not distinct,
        "required": SCENES,
        "bags": results,
        "K7-V": "OPEN",
    }
