# Python, C und C++ lokal testen und mit Git sichern

Ausgabe 2 · 27. Dezember 2026 · [Lernplan und Testtabelle CAN-01](Fahrzeugtechnik-Robotik-Software-und-Standards.md)

**Leitfrage – Ist die eigene Änderung getestet und landet genau diese Änderung im richtigen Repository?**

Die Anleitung unterscheidet den unabhängigen Vergleich in Abschnitt 2 von den Kursbefehlen in Abschnitt 3. Die Make-Ziele und Kursordner stammen aus der ursprünglichen Anleitung. Das zugehörige Makefile lag zur Prüfung nicht vor. Die Pfade setzen voraus, dass beide Markdown-Dateien in `Schaffranek/docs/` liegen. Bei einem Lernplan ohne den Dateizusatz `(1)` den Link oben entsprechend anpassen.

## 1. Arbeitsverzeichnis prüfen

Im Hauptordner `Schaffranek` ausführen. Die folgenden Befehle lesen den lokalen Stand.

```bash
pwd
git rev-parse --show-toplevel
git -C Python-Pro rev-parse --show-toplevel
git status --short
git -C Python-Pro status --short
python3 --version
cc --version
c++ --version
make --version
grep -nE '^(include|[[:alnum:]_-]+[[:space:]]*:)' Makefile
```

Die beiden Git-Befehle sollten für getrennte Repositories verschiedene Wurzelverzeichnisse ausgeben. Bei identischen Pfaden zuerst die Ordnerstruktur klären. Die Textsuche zeigt einfache Ziele und Einbindungen. Dynamisch erzeugte Regeln können fehlen. Bei einer Abweichung gilt das lokale Makefile einschließlich eingebundener Dateien.

## 2. Unabhängiger Vergleich für CAN-01

Dieser Block läuft mit Python 3 ohne Zusatzpakete und ohne Kursverzeichnis. Er überprüft die Logik des Lernplans. Für einen Test der eigenen Lösung den Aufruf von `reference_command_pct` durch einen passenden Aufruf der Kursfunktion ersetzen. Die erwarteten Werte bleiben unverändert.

```bash
python3 - <<'PY'
"""Vergleiche die CAN-01-Referenz mit festen Erwartungswerten."""

STOP_DISTANCE_MM = 200
TIMEOUT_MS = 50
REQUEST_PCT = 50


def reference_command_pct(
    has_sample: bool, is_sample_valid: bool, distance_mm: int, sample_age_ms: int
) -> int:
    """Liefere den Sollwert in Prozent für die Übung CAN-01.

    Vorausgesetzt sind nicht negative Ganzzahlen in mm und ms.
    Ohne Nachricht haben Abstand und Alter keine Bedeutung.
    """
    if not has_sample or not is_sample_valid:
        return 0
    if distance_mm <= STOP_DISTANCE_MM or sample_age_ms >= TIMEOUT_MS:
        return 0
    return REQUEST_PCT


# ID, Empfang, Signal gültig, Abstand in mm, Alter in ms, Soll in %
cases = [
    ("T01", False, False, 0, 0, 0),
    ("T02", True, True, 201, 49, 50),
    ("T03", True, True, 200, 10, 0),
    ("T04", True, True, 199, 10, 0),
    ("T05", True, False, 500, 10, 0),
    ("T06", True, True, 500, 50, 0),
    ("T07", True, True, 500, 60, 0),
    ("Z01", True, True, 201, 10, 50),
    ("Z02", True, True, 500, 49, 50),
    ("Z03", False, True, 500, 10, 0),
]

failures = 0
for case_id, *inputs, expected_pct in cases:
    actual_pct = reference_command_pct(*inputs)
    passed = actual_pct == expected_pct
    failures += int(not passed)
    print(case_id, "OK" if passed else "FEHLER", expected_pct, actual_pct)
raise SystemExit(1 if failures else 0)
PY
```

**Erwartung** – Zehn Zeilen mit `OK` und Exitcode 0. Die letzten beiden Zahlen jeder Zeile sind Soll- und Istwert in Prozent. Z01 und Z02 prüfen je eine Grenze isoliert. Z03 simuliert widersprüchliche Eingaben. Auch bei scheinbar plausiblen Restdaten verhindert der fehlende Empfang die Freigabe. Die drei Zusatzfälle sind lokale Prüfvorschläge, keine vorausgesetzten Kurs-IDs.

## 3. Kursprojekt mit Make prüfen

Nur im passenden Projekt ausführen. Bei Fehlern den jeweiligen Schritt untersuchen, bevor die Änderung übernommen wird.

```bash
make check SRC=Python-Pro/grundlagen/ergaenzung/can01.py &&
make all
```

Laut Kursanleitung umfasst `make all` fünf Python-Kurse und CAN-01 in C17, C23, C++17 und C++20. Andere C- oder C++-Lektionen einzeln über `SRC` prüfen. Im Protokoll kontrollieren, welche Dateien, Sprachmodi und Varianten tatsächlich liefen.

### Eigene C- und C++-Lösung

Die Aufgaben liegen laut Kursstruktur unter `C-Programmierung/grundlagen/05_Functions/Uebungen/Can01MotorRelease/Exercise.md` und `C++Programmierung/grundlagen/09_Objects/Uebungen/MotorRelease/Exercise.md`.

```bash
make test-c VARIANTE=Exercise &&
make test-cpp VARIANTE=Exercise
```

Die Ausgabe getrennt für C17, C23, C++17 und C++20 prüfen. Für jeden vorgesehenen Lauf müssen Tests gefunden worden sein und die eigene Variante muss erkennbar sein. Ein erfolgreicher Lauf der Musterlösung sagt nichts über die eigene Implementierung aus. Eine Vorlage, die stets 0 % liefert, besteht sechs der sieben Grundfälle. **T02** deckt diesen Fehler auf.

| Weitere Kursbefehle | Zweck laut Vorlage |
| --- | --- |
| `make python`, `make c`, `make cpp` | Eine Sprachgruppe prüfen |
| `make test FALL=T02` | Testnummer filtern. Bei Machine-Learning und Deep-Learning gehört sie zu ML-01 bzw. DL-01. |
| `make asan` | Mit AddressSanitizer nach Speicherzugriffsfehlern in ausgeführten C- und C++-Pfaden suchen |
| `make coverage` | Testabdeckung unter `build/lokal/coverage/` auswerten. Erwartete Berichte unter `python/`, `python/data-science/`, `python/machine-learning/`, `python/deep-learning/`, `Solution/c23/` und `Solution/cpp20/`, jeweils `index.html`. |
| `make kurse` | Weitere C- und C++-Kursprogramme bauen |
| `make tracker` | `kurs-tracker` mit Kursdaten, ESLint und Tests prüfen |
| `make status` | Git-Stand anzeigen |
| `make clean` | Laut Vorlage `build/lokal` löschen. Vorher benötigte Berichte sichern und Zielpfad prüfen. |

Eigene pytest-Dateien heißen `test_*.py` und liegen im jeweiligen Testverzeichnis, bei Python-Pro laut Vorlage unter `grundlagen/ergaenzung/`. Die zentralen GoogleTest-Dateien heißen `tests/test_c.cc` und `tests/test_cpp.cc`. Bei einem neuen Fall prüfen, ob der Testlauf ihn tatsächlich auflistet.

## 4. Nur die geprüfte Änderung sichern

Beispiel für eine vollständig geprüfte Datei im eigenständigen Repository Python-Pro. Der Pfad hinter `-C Python-Pro` beginnt innerhalb dieses Kurses.

```bash
git -C Python-Pro status --short
git -C Python-Pro add -- grundlagen/ergaenzung/can01.py &&
git -C Python-Pro diff --cached --check &&
git -C Python-Pro diff --cached
```

Die letzte Ausgabe zeigt **alle** vorgemerkten Änderungen. Nur wenn genau der gewünschte Umfang enthalten ist, den Commit ausführen. Für einzelne Abschnitte einer bereits bekannten Datei eignet sich vor dem Vormerken `git add -p` anstelle des vollständigen Hinzufügens. Tests laufen im Arbeitsverzeichnis und können dadurch auch noch nicht vorgemerkte Änderungen enthalten.

```bash
git -C Python-Pro commit -m "CAN-01: Altersgrenze bei 50 ms prüfen" &&
git -C Python-Pro show --stat -1 &&
git -C Python-Pro status --short
```

`git commit -am` würde weitere Änderungen an bereits verfolgten Dateien einbeziehen und neue, zuvor nicht vorgemerkte Dateien auslassen. Für Änderungen an `Makefile`, `tests/` oder `docs/` im Hauptprojekt den Git-Stand dort separat prüfen. Ein Commit bleibt lokal, bis ein Push erfolgt.

## 5. Fehler eingrenzen

| Meldung oder Beobachtung | Nächster Schritt |
| --- | --- |
| `No rule to make target` | Arbeitsordner, Schreibweise und eingebundene Makefiles prüfen. |
| `File would be reformatted` | `make -C Python-Pro fix` kann mehrere Dateien ändern. Danach Diff prüfen und Tests wiederholen. |
| `code should be clang-formatted` | `clang-format -i DATEI` ändert die angegebene Datei direkt. |
| Compilerfehler bei `-std=c23` | Tatsächlich verwendeten Compiler und unterstützte Optionen prüfen. Einen älteren Entwurfsmodus im Bericht separat kennzeichnen. |
| `FAILED` oder `***Failed` | Variante, Test-ID, Einheit und Vergleichsoperator prüfen. Bei T06 muss bereits 0 % herauskommen. |
| `.venv/bin/python: No such file` | Kursverzeichnis und Interpreter prüfen. Falls vorgesehen, `make -C Python-Pro setup` für diesen Kurs ausführen. |

Für eigene Module gelten [Namenskonventionen](namenskonventionen_fahrzeugtechnik_robotik.md) und [Kommentarkonventionen](kommentar_konventionen_fahrzeugtechnik_robotik.md). Formatierung, Namensprüfung, Funktionstests und Hardwaremessungen beantworten jeweils andere Fragen.

**Quellen** · [Git – Änderungen vormerken und sichern](https://git-scm.com/book/en/v2/Git-Basics-Recording-Changes-to-the-Repository) · [GNU Make – Ziele](https://www.gnu.org/software/make/manual/html_node/Goals.html) · [GCC – C-Sprachversionen](https://gcc.gnu.org/projects/c-status.html)
