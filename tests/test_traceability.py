"""Prüfe die Nachweiskette mit echten Dokumenten und gezielt beschädigten Kopien."""

import sys
from dataclasses import replace
from pathlib import Path

import check_traceability as trace
import pytest


@pytest.fixture(scope="module")
def inventory() -> trace.Inventory:
    """Lies das Projekt einmal, ohne die externe To-do-Datei vorauszusetzen."""
    return trace.Inventory.read()


def test_project_inventory(inventory: trace.Inventory) -> None:
    """Schließe alle L1-Zeilen einschließlich der mehrfach belegten Pakete ein."""
    summary = trace.check(inventory)
    assert "43 Ausbau-IDs mit 62 Zuordnungen" in summary
    assert "38 Testfälle, 33 registrierte Programme" in summary
    assert trace.missing_requirements(inventory.l1, inventory.plan) == (set(), set())


def test_historical_groups(inventory: trace.Inventory) -> None:
    """Zähle eine Sammelzeile vollständig und eine reservierte Kennung gar nicht."""
    rows = trace.section(inventory.plan, "### 6.2 ", "### 6.3 ")
    remaining = [
        row[0]
        for row in trace.table_rows(rows)
        if trace.REQUIREMENT.fullmatch(row[0]) and row[0] not in {"FA-18", "FA-23"}
    ]
    grouped = "\n### 6.2 Alt\n| " + ", ".join(remaining) + " | Test |\n| FA-28 | IT-17 |\n"
    old_plan = inventory.plan.replace(rows, grouped)
    assert trace.missing_requirements(inventory.l1, old_plan) == ({"FA-18", "FA-23"}, {"FA-18"})


@pytest.mark.parametrize(
    ("source", "start", "end", "key", "operation", "message"),
    [
        ("plan", "### 6.2 ", "### 6.3 ", "SA-15", "remove", "fehlend .*SA-15"),
        ("plan", "### 6.2 ", "### 6.3 ", "SA-18", "duplicate", "doppelte"),
        ("l1", "## 4 ", "## 8 ", "FA-13", "duplicate", "doppelte"),
        ("l1", "### 8.2 ", "### 8.3 ", "FA-16", "remove", "fehlend .*FA-16"),
        ("l1", "### 8.1 ", "### 8.2 ", "T-03", "duplicate", "doppelte"),
        ("l1", "### 8.1 ", "### 8.2 ", "IT-01", "remove", "Testgruppe"),
        ("plan", "### 6.1 ", "### 6.2 ", "T-11", "remove", "fehlend .*T-11"),
    ],
)
def test_missing_or_duplicate_row(
    inventory: trace.Inventory,
    source: str,
    start: str,
    end: str,
    key: str,
    operation: str,
    message: str,
) -> None:
    """Lösche oder verdopple genau eine Zeile im angegebenen Abschnitt."""
    document = getattr(inventory, source)
    block = trace.section(document, start, end)
    row = next(line for line in block.splitlines() if line.startswith(f"| {key} |"))
    substitute = "" if operation == "remove" else row + "\n" + row
    changed = document.replace(block, block.replace(row, substitute))
    with pytest.raises(ValueError, match=message):
        trace.check(replace(inventory, **{source: changed}))


@pytest.mark.parametrize(
    ("source", "before", "after", "message"),
    [
        ("plan", "| K7, K8b, K10 |", "| K7, K10 |", "FA-23 erwartet Pakete"),
        ("l1", "| K7, K8b, K10 |", "| K7, K7, K10 |", "ungültige Pakete"),
        ("l1", "FA-01 bis FA-05,", "FA-01 bis FA-04,", "PF2 in L1"),
        ("l1", "| 47 | Regelfrequenz", "| 46 | Regelfrequenz", "PF1 in L1"),
        ("l1", "| Uebergreifend | FA-08", "| Veraltet | FA-08", "Uebergreifend fehlt"),
        ("l1", "| FA-01 | PF2 | MUSS |", "| FA-01 | PF2 | — |", "Priorität"),
        (
            "l1",
            "| NFA-08 | SV-03 | ueberg. | Systemversuch unter Last | SV-03, OP-07 und OP-13 | Bestand / Energie |",
            "| NFA-08 |",
            "unvollständige Verknüpfung",
        ),
        ("l1", "**33 registrierte Programme**", "**31 registrierte Programme**", "ROS-Einstiege"),
        ("l1", "**38 Testfaelle**", "**33 Testfaelle**", "Testfälle"),
        ("l1", "\n| Testfall-ID |", "\n| Eintrag |", "Drei Testgruppen"),
        (
            "l1",
            "Phasenplan 2.11, Abschnitt 6.2",
            "Phasenplan 2.9, Abschnitt 6.2",
            "Phasenplan-Version",
        ),
        (
            "plan",
            "| L1 | Anforderungsliste L1 v1.18,",
            "| L1 | Anforderungsliste L1 v1.16,",
            "L1-Version",
        ),
        ("plan", "| K7, K8b, Z2 |", "| K7, K8b, G4 |", "falschen Abschluss"),
        ("plan", "| FA-23 | T-12, IT-12, T-13 |", "| FA-23 | T-12, T-13 |", "FA-23 weicht"),
        ("plan", "| FA-23 | T-12,", "| FA-28 | T-12,", "zusätzlich .*FA-28"),
        ("plan", "| T-12 | radar_sim_test |", "| T-12 | radar_test |", "Testverzeichnis"),
        ("l1", "| NFA-08 | SV-03 |", "| NFA-08 | IT-17 |", "NFA-08 hat"),
        ("l1", "| SIA-10 | Inspektion |", "| SIA-10 | — |", "SIA-10 ohne"),
        ("l1", "| FA-03 | IT-05, IT-06 |", "| FA-03 | IT-05, IT-05, IT-06 |", "FA-03 hat"),
        ("l1", "| Bestand / Navigation |", "| Bestand / — |", "verantwortlichen Bereich"),
        ("l1", "| P4, 4.2 | Bestand", "| — | Bestand", "Protokoll"),
        ("l1", "| Offen · IT-05 erreicht", "| IT-05 erreicht", "konkreten Nachweis"),
        ("l1", "| Erfuellt | 32 | 27 |", "| Erfuellt | 34 | 27 |", "Statustabelle"),
        ("l1", "| Summe | 91 | 70 |", "| Summe | 91 | 69 |", "Statustabelle"),
        ("guide", "32 von 91 erfuellt", "41 von 91 erfuellt", "Statusbezug"),
        ("guide", "| PLAN | Phasenplan v2.11,", "| PLAN | Phasenplan v2.9,", "Version"),
        ("setup", "pid_tuning =", "other_name =", "T-03 hat keinen"),
    ],
)
def test_inconsistent_cell(
    inventory: trace.Inventory,
    source: str,
    before: str,
    after: str,
    message: str,
) -> None:
    """Verlange einen konkreten Befund auch bei unveränderter Zeilenzahl."""
    document = getattr(inventory, source)
    assert before in document
    changed = document.replace(before, after, 1)
    with pytest.raises(ValueError, match=message):
        trace.check(replace(inventory, **{source: changed}))


def test_external_version(inventory: trace.Inventory) -> None:
    """Prüfe bei lokaler Angabe Version und Zahlen, ohne die private Liste zu kopieren."""
    todo = 'version: "1.18"\nL1 1.18 meldet 32 von 91 erfüllt, davon 27 von 70 MUSS. Phasenplan 2.11 und Verzahnung 1.23 lokal.'
    trace.check(inventory, todo)
    with pytest.raises(ValueError, match="To-do-Version"):
        trace.check(inventory, todo.replace("1.18", "1.1", 1))
    with pytest.raises(ValueError, match="Stand der lokalen"):
        trace.check(inventory, todo.replace("27 von 70", "31 von 70"))


def test_duplicate_entry_point() -> None:
    """Verhindere, dass ein doppelt eingetragenes Programm im Mengenvergleich verschwindet."""
    with pytest.raises(ValueError, match="Doppelter"):
        trace.registered_programs("setup(entry_points={'console_scripts':['go=a:b','go=b:c']})")


def test_cli_status_and_check(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Unterscheide die erzeugte Tabelle von der Prüfung aller Unterlagen."""
    monkeypatch.setattr(sys, "argv", ["check_traceability.py", "--status"])
    trace.main()
    assert "| Summe | 91 | 70 |" in capsys.readouterr().out
    monkeypatch.setattr(sys, "argv", ["check_traceability.py"])
    trace.main()
    assert "43 Ausbau-IDs" in capsys.readouterr().out


def test_missing_todo(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Eine ausdrücklich angegebene fehlende To-do-Datei darf keinen Erfolg melden."""
    monkeypatch.setattr(
        sys, "argv", ["check_traceability.py", "--todo", str(tmp_path / "missing.md")]
    )
    with pytest.raises(SystemExit, match="Prüfung fehlgeschlagen"):
        trace.main()
