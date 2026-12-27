"""Prüfe L1, Testverzeichnis, Paketmatrix und Versionsbezüge lokal ohne ROS oder Netzwerk."""

import argparse
import ast
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
L1_PATH = ROOT / "docs/anforderungsliste-L1.md"
PLAN_PATH = ROOT / "docs/plan/phasenplan-v2.md"
GUIDE_PATH = ROOT / "docs/plan/verzahnung-leitbuch-winner.md"
SETUP_PATH = ROOT / "amr/pi5/ros2_ws/src/my_bot/setup.py"

REQUIREMENT = re.compile(r"\b(?:NFA|FA|SIA|SA)-\d{2}\b")
TEST_ID = re.compile(r"\b(?:IT|T|SV)-\d{2}\b")
STATUSES = (
    "Erfuellt",
    "Teilweise erfuellt",
    "Umgesetzt, Nachweis offen",
    "Teilweise umgesetzt",
    "Nicht nachgewiesen",
    "Nicht erfuellt",
    "Nicht umgesetzt",
)
# Orientierung für die Nachweisführung. Verbindliche Gate-Bedingungen stehen in § 7.
CHECKPOINTS = {
    "K2": "G0",
    "K3": "G1",
    "K4": "G2",
    "K5": "G3",
    "K6": "Z1",
    "K7": "K7",
    "K8a": "K8a",
    "K8b": "K8b",
    "K9a": "K9a",
    "K9b": "K9b",
    "K9c": "K9c",
    "K10": "Z2",
}


@dataclass(frozen=True)
class Inventory:
    """Halte die unabhängigen Eingaben für Dateiprüfung und Fehlerproben zusammen."""

    l1: str
    plan: str
    guide: str
    setup: str

    @classmethod
    def read(cls) -> "Inventory":
        """Lies ausschließlich den lokalen Arbeitsstand."""
        return cls(
            *(
                path.read_text(encoding="utf-8")
                for path in (L1_PATH, PLAN_PATH, GUIDE_PATH, SETUP_PATH)
            )
        )


def section(document: str, heading: str, end: str) -> str:
    """Begrenze die Auswertung auf einen Abschnitt und schließe die Historie aus."""
    start = document.index("\n" + heading)
    return document[start : document.index("\n" + end, start + 1)]


def table_rows(text: str) -> list[list[str]]:
    """Zerlege die einfachen Markdown-Tabellen der Projektunterlagen."""
    return [
        [cell.strip() for cell in line[1:-1].split("|")]
        for line in text.splitlines()
        if line.startswith("|") and line.endswith("|")
    ]


def _index(text: str, label: str, pattern: re.Pattern[str] = REQUIREMENT) -> dict[str, list[str]]:
    """Verlange genau eine Zeile je Kennung, bevor ein Wörterbuch Duplikate verdeckt."""
    result = {}
    for row in table_rows(text):
        if not pattern.search(row[0]):
            continue
        key = row[0]
        if not pattern.fullmatch(key) or key in result:
            raise ValueError(f"{label} enthält eine doppelte oder mehrdeutige ID {key}")
        result[key] = row
    if not result:
        raise ValueError(f"{label} enthält keine Kennungen")
    return result


def requirements(l1: str) -> dict[str, list[str]]:
    """Lies Priorität, Projektfrage, Prüfmittel und Status aus den L1-Einzelzeilen."""
    rows = _index(section(l1, "## 4 ", "## 8 "), "L1")
    for key, row in rows.items():
        if len(row) != 10 or row[2] not in {"MUSS", "SOLL", "KANN"}:
            raise ValueError(f"{key} hat ungültige Spalten oder Priorität")
        if row[-1].split(" (", 1)[0] not in STATUSES:
            raise ValueError(f"{key} hat einen unbekannten Status")
    return rows


def status_table(l1: str) -> str:
    """Erzeuge die zitierbare Statustabelle direkt aus §§ 4–7 einschließlich MUSS."""
    rows = requirements(l1)
    counts: Counter[tuple[str, str]] = Counter()
    groups = ("Alle", "MUSS", "FA", "NFA", "SA", "SIA")
    for key, row in rows.items():
        for group in ("Alle", row[2], key.split("-")[0]):
            counts[row[-1].split(" (", 1)[0], group] += 1
            counts["Summe", group] += 1
    lines = ["| Status | " + " | ".join(groups) + " |", "|---" * 7 + "|"]
    for status in (*STATUSES, "Summe"):
        values = [str(counts[status, group]) for group in groups]
        lines.append(f"| {status} | " + " | ".join(values) + " |")
    return "\n".join(lines)


def missing_requirements(l1: str, plan: str) -> tuple[set[str], set[str]]:
    """Vergleiche auch historische Matrizen mit mehreren IDs in einer Zelle.

    Args:
        l1: Anforderungsliste mit der Zuordnung zu den Ausbaupaketen.
        plan: Phasenplan desselben Stands.

    Returns:
        Fehlende Ausbauanforderungen und die darin enthaltenen MUSS-IDs.
    """
    links = _index(section(l1, "### 8.2 ", "### 8.3 "), "L1 § 8.2")
    expected = {key for key, row in links.items() if len(row) >= 6 and re.search(r"\bK\d", row[5])}
    matrix = table_rows(section(plan, "### 6.2 ", "### 6.3 "))
    actual = {key for row in matrix for key in REQUIREMENT.findall(row[0])}
    missing = expected - actual
    mandatory = {key for key, row in requirements(l1).items() if row[2] == "MUSS"}
    return missing, missing & mandatory


def registered_programs(setup: str) -> set[str]:
    """Lies die ROS-Einstiege statisch, ohne setup.py auszuführen."""
    for node in ast.walk(ast.parse(setup)):
        if isinstance(node, ast.keyword) and node.arg == "entry_points":
            commands = ast.literal_eval(node.value)["console_scripts"]
            names = {command.split("=")[0].strip() for command in commands}
            if len(names) != len(commands) or "" in names:
                raise ValueError("Doppelter oder leerer ROS-Einstieg")
            return names
    raise ValueError("setup.py enthält keine ROS-Einstiege")


def _check_tests(data: Inventory) -> set[str]:
    """Prüfe die drei ID-Gruppen unabhängig von der Anzahl ausführbarer Programme."""
    text = section(data.l1, "### 8.1 ", "### 8.2 ")
    catalog = _index(text, "Testverzeichnis", TEST_ID)
    programs = registered_programs(data.setup)
    groups = [
        {f"T-{number:02}" for number in range(1, 10)}
        | {f"IT-{number:02}" for number in range(1, 10)}
        | {"SV-01", "SV-02", "SV-03"},
        {
            "T-10",
            "T-11",
            "T-12",
            "T-13",
            "IT-10",
            "IT-11",
            "IT-12",
            "IT-13",
            "IT-14",
            "IT-15",
            "SV-04",
            "SV-05",
        },
        {"T-14", "T-15", "T-16", "IT-18", "IT-19"},
    ]
    blocks = text.split("| Testfall-ID |")[1:]
    if len(blocks) != 3:
        raise ValueError("Drei Testgruppen erwartet")
    for block, expected in zip(blocks, groups, strict=True):
        if set(_index(block, "Testgruppe", TEST_ID)) != expected:
            raise ValueError("Testgruppe stimmt nicht mit dem ID-Bestand überein")
    if len(programs) != 33 or f"**{len(programs)} registrierte Programme**" not in text:
        raise ValueError("Anzahl der ROS-Einstiege weicht von setup.py ab")
    if f"**{len(catalog)} Testfaelle**" not in text:
        raise ValueError("Anzahl der Testfälle stimmt nicht")
    for key in groups[0] - {"T-09", "SV-01", "SV-02", "SV-03"}:
        if catalog[key][1] not in programs:
            raise ValueError(f"{key} hat keinen registrierten Einstieg")
    if "tests/test_can_dbc_check.py" not in catalog["T-09"][1]:
        raise ValueError("T-09 ist ein Hosttest")
    planned = _index(section(data.plan, "### 6.1 ", "### 6.2 "), "Plan § 6.1", TEST_ID)
    repeat_tests = {"T-09", "IT-08", "IT-09"}
    _require_same_ids(groups[1] | groups[2] | repeat_tests, set(planned), "Plan § 6.1")
    for key, row in planned.items():
        catalog_row = catalog[key]
        if len(row) != 5 or not row[4] or row[: len(catalog_row)] != catalog_row:
            raise ValueError(f"{key} widerspricht dem Testverzeichnis")
    return set(catalog)


def _require_same_ids(expected: set[str], actual: set[str], label: str) -> None:
    """Melde die konkreten Fehlstellen statt nur die abweichende Gesamtzahl."""
    if expected != actual:
        raise ValueError(
            f"{label} abweichend, fehlend {sorted(expected - actual)}, zusätzlich {sorted(actual - expected)}"
        )


def _check_questions(l1: str, items: dict[str, list[str]]) -> None:
    """Vergleiche die gruppierten Kennungen in § 8.3 mit jeder einzelnen Projektfrage."""
    overview = table_rows(section(l1, "### 8.3 ", "## 9 "))
    for label in ("PF1", "PF2", "PF3", "Uebergreifend"):
        question = "ueberg." if label == "Uebergreifend" else label
        expected = {key for key, row in items.items() if row[1] == question}
        matches = [row for row in overview if row[0].startswith(label)]
        if len(matches) != 1 or len(matches[0]) != 4 or not expected:
            raise ValueError(f"{label} fehlt oder ist nicht eindeutig")
        _, ranges, count, _ = matches[0]
        listed: list[str] = []
        for group in ranges.split(", "):
            first, _, last = group.partition(" bis ")
            prefix, start = first.split("-")
            end = (last or first).removeprefix(prefix + "-")
            listed.extend(f"{prefix}-{number:02}" for number in range(int(start), int(end) + 1))
        if len(listed) != len(expected) or count != str(len(expected)) or set(listed) != expected:
            raise ValueError(f"{label} in L1 § 8.3 weicht von den Einzelzeilen ab")


def _check_package(key: str, link: list[str], target: list[str]) -> int:
    """Prüfe jedes Teilpaket mit seinem Abschluss und zähle die eindeutigen Zuordnungen."""
    if len(link) != 6 or len(target) != 7:
        raise ValueError(f"{key} hat eine unvollständige Paketzeile")
    packages = link[5].split(", ")
    if len(set(packages)) != len(packages) or not set(packages) <= CHECKPOINTS.keys():
        raise ValueError(f"{key} hat ungültige Pakete")
    if target[3] != link[5]:
        raise ValueError(f"{key} erwartet Pakete {link[5]}, gefunden {target[3]}")
    if target[1:3] != link[1:3] or target[5] != link[4]:
        raise ValueError(f"{key} weicht bei Test, Projektfrage oder Protokoll ab")
    if target[4] != ", ".join(CHECKPOINTS[package] for package in packages):
        raise ValueError(f"{key} hat einen falschen Abschluss")
    return len(packages)


def _check_routes(data: Inventory, tests: set[str]) -> int:
    """Verfolge jede Anforderung vom Einzelstatus bis zum Abschluss oder offenen Auftrag."""
    items = requirements(data.l1)
    links = _index(section(data.l1, "### 8.2 ", "### 8.3 "), "L1 § 8.2")
    matrix = _index(section(data.plan, "### 6.2 ", "### 6.3 "), "Plan § 6.2")
    _require_same_ids(set(items), set(links), "L1 § 8.2")
    for key, link in links.items():
        if len(link) < 6:
            raise ValueError(f"{key} hat eine unvollständige Verknüpfung")
    development = {key for key, row in links.items() if not row[5].startswith("Bestand")}
    _require_same_ids(development, set(matrix), "Plan § 6.2")
    if (
        len(items) != 91
        or sum(row[2] == "MUSS" for row in items.values()) != 70
        or len(matrix) != 43
    ):
        raise ValueError("Inventar weicht von 91 Anforderungen, 70 MUSS oder 43 Ausbau-IDs ab")
    assignments = 0
    used_tests: set[str] = set()
    for key, row in items.items():
        link = links[key]
        listed = TEST_ID.findall(row[-2])
        test_ids = set(listed)
        if key == "SIA-10":
            if row[-2] != "Inspektion" or link[1] != "Inspektion":
                raise ValueError("SIA-10 ohne Inspektion")
        elif (
            not test_ids
            or not test_ids <= tests
            or len(test_ids) != len(listed)
            or link[1] != ", ".join(listed)
        ):
            raise ValueError(f"{key} hat widersprüchliche oder unbekannte Test-IDs")
        used_tests.update(test_ids)
        if row[1] != link[2] or link[3] in ("", "—") or link[4] in ("", "—"):
            raise ValueError(f"{key} ohne passende Projektfrage, Prüfmethode oder Protokoll")
        if key in development:
            assignments += _check_package(key, link, matrix[key])
            evidence = matrix[key][6]
        else:
            if len(link) != 7 or not link[5].startswith("Bestand / ") or link[5].endswith(" / —"):
                raise ValueError(f"{key} ohne verantwortlichen Bereich")
            evidence = link[6]
        status = row[-1].split(" (", 1)[0]
        prefix = {"Erfuellt": "Beleg", "Nicht erfuellt": "Verfehlt"}.get(status, "Offen")
        label, _, detail = evidence.partition(" · ")
        if label != prefix or detail.strip().lower() in {"", "—", "offen", "todo"}:
            raise ValueError(f"{key} braucht einen konkreten Nachweis oder Auftrag ({prefix})")
    _require_same_ids({"T-03", "IT-01"}, tests - used_tests, "Hilfsmittel")
    return assignments


def _field(document: str, name: str) -> str:
    """Lies ein Feld des Versionskopfs ohne historische Verweise einzubeziehen."""
    for row in table_rows(document):
        if row[0] == name:
            return " | ".join(row[1:])
    raise ValueError(f"Kopffeld {name} fehlt")


def check(data: Inventory, todo: str | None = None) -> str:
    """Vergleiche aktuelle und abgeleitete Angaben. Historische Zahlen bleiben erhalten.

    Args:
        data: Lokale Projektdateien oder gezielt veränderte Testkopien.
        todo: Optionale, nur lokal zugängliche To-do-Liste.

    Returns:
        Kurzbericht mit der Anzahl der eindeutigen Paketzuordnungen.

    Raises:
        ValueError: Wenn eine Pflichtangabe fehlt oder sich Angaben widersprechen.
    """
    if status_table(data.l1) not in section(data.l1, "### Stand der Umsetzung", "## Kfz-Analogie"):
        raise ValueError("Statustabelle stimmt nicht mit den Einzelzeilen überein")
    items = requirements(data.l1)
    fulfilled = [row for row in items.values() if row[-1].split(" (", 1)[0] == "Erfuellt"]
    must_count = sum(row[2] == "MUSS" for row in fulfilled)
    current = f"{len(fulfilled)} von {len(items)} erfuellt, davon {must_count} von 70 MUSS"
    for text in (
        section(data.plan, "### 3.1 ", "## 4 "),
        _field(data.guide, "Anforderungsliste L1"),
    ):
        if current not in text:
            raise ValueError("Statusbezug in Phasenplan oder Verzahnung veraltet")
    _check_questions(data.l1, items)
    version = _field(data.l1, "Version").split()[0]
    plan_version = _field(data.plan, "Version").split()[0]
    if any(
        f"L1 v{version} " not in _field(data.plan, name).replace(",", " ")
        for name in ("Bezugsdokumente", "L1")
    ):
        raise ValueError("L1-Version im Phasenplan veraltet")
    if f"Phasenplan {plan_version}," not in section(data.l1, "### 8.2 ", "### 8.3 "):
        raise ValueError("Phasenplan-Version in L1 veraltet")
    if f"L1 v{version}," not in _field(
        data.guide, "L1"
    ) or f"Phasenplan v{plan_version}," not in _field(data.guide, "PLAN"):
        raise ValueError("Version im Quellenverzeichnis der Verzahnung veraltet")
    if todo is not None:
        match = re.search(r'^version: "(\d+\.\d+)"$', todo, re.MULTILINE)
        if not match or any(
            not re.search(rf"Version {re.escape(match[1])}(?![\d.])", _field(data.guide, name))
            for name in ("Bezug", "To-do-Liste Lyrical und ARM64", "TODO")
        ):
            raise ValueError("To-do-Version stimmt nicht mit der lokalen Datei überein")
        if (
            current.replace("erfuellt", "erfüllt") not in todo
            or f"L1 {version} " not in todo
            or f"Phasenplan {plan_version} " not in todo
            or f"Verzahnung {_field(data.guide, 'Version').split()[0]} " not in todo
        ):
            raise ValueError("Stand der lokalen To-do-Liste veraltet")
    tests = _check_tests(data)
    assignments = _check_routes(data, tests)
    return (
        f"{current.replace('erfuellt', 'erfüllt')}. 43 Ausbau-IDs mit {assignments} Zuordnungen. "
        f"{len(tests)} Testfälle, {len(registered_programs(data.setup))} registrierte Programme."
    )


def main() -> None:
    """Prüfe ohne Schreibzugriff oder gib die berechnete Markdown-Tabelle aus."""
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--status", action="store_true", help="Nur die L1-Statustabelle ausgeben")
    mode.add_argument("--todo", type=Path, help="Lokale To-do-Liste mitprüfen")
    args = parser.parse_args()
    try:
        if args.status:
            print(status_table(L1_PATH.read_text(encoding="utf-8")))
            return
        data = Inventory.read()
        todo = args.todo.read_text(encoding="utf-8") if args.todo else None
        print(check(data, todo))
    except (ValueError, KeyError, IndexError, OSError, SyntaxError) as error:
        raise SystemExit(f"Prüfung fehlgeschlagen. {error}") from error


if __name__ == "__main__":
    main()
