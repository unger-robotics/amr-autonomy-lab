# AP00 · Referenzstand, Programmierkonventionen und Abnahme

**27.12.2026 · Lokal auf dem Mac abgeschlossen · AP01 nicht begonnen**

[Arbeitsplan](arbeitsplan-korrekturen.md#ap00) · [Pruefwerkzeuge](../quality_checks.md) · [Selbsttests](../../tests/konventionen/check_style.py) · [Doxygen](../../tests/konventionen/Doxyfile)

Die unveraenderte Testsuite hat vor und nach AP00 dieselben Ergebnisse geliefert. Die neuen Stilpruefungen laufen auf ausdruecklichen Aufruf. Es gab keine Aenderung an der Robotersoftware, den bestehenden Tests, der DBC, den ROS-Schnittstellen oder den CI-Jobs. Ein Zeitfehler im ersten Linux-Lauf bleibt als Beobachtung dokumentiert.

## 1. Was ab jetzt gilt

| Gegenstand | Automatisch geprueft | Zusaetzlich im Review zu pruefen |
|---|---|---|
| Eigener Python-Code | Ruff mit N801, N802, N803, N806 und D100, D101, D102, D103, D417 nach Google-Konvention. Namensform fuer Klassen, Funktionen, Parameter und lokale Variablen sowie ausgewaehlte Docstring-Regeln. | Englische Bezeichner, praezise Typen, Einheiten und deutsche Erklaerungen. `Args`, `Returns` und `Raises` nach tatsaechlichem Verhalten. Insbesondere D417 prueft angegebene Parameterlisten, erzwingt aber keinen vollstaendigen Vertrag. |
| Eigener C- und C++-Code | clang-tidy mit `readability-identifier-naming`. Funktionen und Methoden verwenden `snake_case`, Typen `CamelCase`. Private C++-Felder erhalten ein abschliessendes `_`. | Modulnamen in C, Konstanten je Sprache, Herkunft und Einheit eines Werts, Vorzeichen und Bezugssystem. Vorgegebene API-, Bibliotheks- und Generatornamen erhalten. |
| Oeffentliche C/C++-Header | Nach bestandener Namenspruefung wertet Doxygen die Dokumentation genau dieses Headers aus. Warnungen beenden den Lauf mit Fehler. | Deutscher Zweck, Gueltigkeitsbereich, Einheit, Fehlerreaktion und echte Anforderungs-ID. Kein doppelter Vertrag in Header und Implementierung. |
| Selbsttests und Makefile | Positiv- und Negativproben rufen den wirklichen Einzeldateibefehl auf. Bei Negativproben werden Rueckgabewert und passende Diagnose geprueft. | Eine Eingabe zur Zeit veraendern. Das Soll unabhaengig von der zu pruefenden Implementierung festlegen. |

**Entscheidung zur Schreibweise.** Vor AP00 beanstandete die [.clang-tidy](../../.clang-tidy) bei der Vergleichsprobe `read_speed` und `wheel_read_speed`. Jetzt sind beide zulaessig. `readSpeed` und `wheelReadSpeed` scheitern in der Einzelpruefung. Der Konfigurationswert fuer `snake_case` heisst `lower_case`. Die Benutzeroberflaeche, Nachrichtenfelder, Topics und bestehenden Funktionsnamen blieben unveraendert.

## 2. Ergebnis vor und nach der Umstellung

| Pruefung | Ausgangsstand | Abschluss AP00 |
|---|---:|---:|
| pytest auf dem Mac mit lokalem Bibliotheksindex, 13 Testdateien | 198 bestanden, 19 ausgelassen | 198 bestanden, 19 ausgelassen |
| Linux mit `/proc` im lokalen Container | 9/9 | 9/9 |
| ROS 2 Jazzy im selben Container | 9/10 beim ersten Lauf, 10/10 bei Wiederholung | 10/10 |
| C17, GoogleTest | 6/6 | 6/6 |
| C23, GoogleTest | 6/6 | 6/6 |
| C++17, GoogleTest und Firmware-Nachbildungen | 27/27 | 27/27 |
| C++20, GoogleTest und Firmware-Nachbildungen | 27/27 | 27/27 |
| `make check` mit DBC-Vergleich, Builds, Format- und Fehlerpruefungen | bestanden | bestanden |
| `make konventionen` | noch nicht vorhanden | 25/25 |

Die Inventur fand 217 vorhandene Python-Faelle. Die 19 Auslassungen auf macOS sind genau die neun Tests aus `test_launch_guard.py` und die zehn aus `test_lifecycle_start.py`. Im abschliessenden Lauf sind damit alle 217 Faelle in der jeweils geeigneten Umgebung bestanden. Die 65 T-09-Faelle sind bereits enthalten. Die 25 neuen Selbsttests werden separat erfasst. Der Vergleich der CTest-Testnamen ergab in jedem Sprachmodus dieselbe Auswahl wie vorher.

Beim Abschluss prueften Ruff und der Python-Formatter 75 Dateien, mypy 66 und clang-format 36. Vor AP00 waren es 74, 65 und 36. Die zusaetzliche Python-Datei enthaelt die Selbsttests. Der Generatorvergleich bestaetigte die vorhandenen CAN-Artefakte. Die regulaeren clang-tidy-Fehlerregeln bestanden fuer die durch die Host-Tests erfassten Firmware-Header.

### Beobachtungen zu den Testumgebungen

- Beim ersten Aufruf sperrte die Ausfuehrungsumgebung den lokalen Testserver. Die fuenf Streamtests bestanden mit freigegebenem Loopback ohne Aenderung am Test oder Server.
- Ohne `AMR_FACHBIBLIOTHEK` ergaben sich 197 bestandene und 20 ausgelassene Python-Tests. Der zusaetzliche Fall prueft Seitenangaben gegen `INDEX.md`. Die gewerteten Vergleichslaeufe nutzten beide denselben lokalen Index.
- Im ersten gemeinsamen Containerlauf erreichte `test_nach_drei_ablehnungen_schluss` die erwarteten drei Ablehnungen. Anschliessend war `get_state` innerhalb von 5 s nicht verfuegbar. Drei Einzelwiederholungen, der wiederholte Gesamtlauf und der Abschlusslauf bestanden ohne geaenderte Fristen. Die Ursache des einmaligen Zeitfehlers ist offen. Die Wiederholungen sind keine zusaetzlichen Testfaelle.
- Die Bestandspruefung umfasst keine Fahrten, keinen angeschlossenen Roboter und keine geflashte Firmware. Die bestehenden Tests zur Totmannfunktion liefen nur als unveraenderter Teil der Referenzsuite. Es wurde kein AP01-Fall programmiert oder gezielt ausgefuehrt.

## 3. Neue Positiv- und Negativproben

| Gruppe | Faelle | Aussage |
|---|---:|---|
| Python | 9 | Jede der neun ausgewaehlten Ruff-Regeln erkennt die zugehoerige Abweichung. Das vollstaendige Beispiel besteht. |
| Umrechnung | 1 | 125 mm ergeben 0,125 m. Bei einem Divisor von 100 statt 1 000 bleiben die Namen formal richtig. Der feste Sollwert erkennt die falsche Umrechnung. |
| C++-Namensformen | 11 | Unter anderem Methoden, freie Funktionen, Namensraum, Klasse, Struktur, Parameter, private und oeffentliche Felder sowie `constexpr`. |
| C und C++ | 2 | Je ein Durchlauf fuer globale Variablen und Funktionen in C17 und C++17. |
| Doxygen | 2 | Je ein C- und C++-Header. Der vollstaendige Vertrag besteht. Falscher Parametername, fehlende Rueckgabedokumentation und undokumentierte Funktion werden jeweils abgelehnt. |

Die fachliche Gegenprobe verwendet ausschliesslich einen kuenstlichen Messwert. Sie veraendert keine Grenzwerte des Fahrzeugs. Eine zusaetzliche Einzelpruefung erkannte die fehlenden Suffixe im vorhandenen `pid_controller.hpp`. Der generierte CAN-Header wurde vom Stilziel mit Verweis auf `make can-code` zurueckgewiesen.

### Bestand und Abgrenzung

Die reine Bestandsaufnahme mit den neun Zusatzregeln in `amr`, `scripts` und `tests` ergab vor und nach AP00 **263 Ruff-Hinweise**. Davon entfallen 168 auf D103, 62 auf D102, 19 auf D101, 3 auf D100, 10 auf N806 und 1 auf N802. Die neue Testdatei besteht die Einzelpruefung.

`make tidy ALLE=1` meldete mit dem alten Stil 41, mit dem vereinbarten Stil 68 Namenshinweise in den erfassten Dateien. Die 68 Hinweise verteilen sich auf 32 private Felder, 28 Methoden und 8 Funktionen. Die Regel hat sich geaendert, der untersuchte Firmwarecode blieb gleich. Vor einer Umbenennung jeweils Schnittstelle und Aufrufer pruefen. Beispielsweise ist bei einem vorgegebenen Linker-Symbol die genaue Schreibweise entscheidend. Es gibt keine pauschale Umbenennung des Bestands.

## 4. Wiederholung auf dem Mac

**Referenz.** Repository `amr-fahrzeuglabor/amr-autonomy-lab`, Zweig `main`, [Ausgangscommit 86cebc8](https://github.com/unger-robotics/amr-autonomy-lab/tree/86cebc81fe613c2ecda03ffcf2b67021431beaa2). Das Arbeitsverzeichnis war vor AP00 laut Git sauber. Alle Aenderungen fuer AP00 liegen lokal im Arbeitsverzeichnis. Pruefausgaben unter `build/lokal` sind regenerierbar.

| Umgebung | Gepruefter Stand |
|---|---|
| Mac | macOS 27.3.1, arm64, GNU Make 3.81, CMake 4.5.2 |
| Python | Projekt-`.venv` mit Python 3.14.11, pytest 9.1.1, Ruff 0.9.10 und mypy 2.4.1. Zielversion der bestehenden Konfiguration ist 3.12. |
| C und C++ | Apple Clang 21.0.0, GoogleTest 1.18.0, LLVM clang-tidy und clang-format 23.1.8, Doxygen 1.18.0 |
| Sprachmodi | C17 mit `201710L`, C23 mit `202311L`. CMake nutzt hier `-std=c2x` fuer C23. C++17 mit `201703L`, C++20 mit `202002L`. C-Quellen werden als C uebersetzt. |
| Lokaler Docker Desktop | Linux arm64, ROS 2 Jazzy, Python 3.12.3, pytest 7.4.4. Temporaerer Container ohne Netzwerk und ohne Hardwarezugriff. Image-ID `sha256:4bd9b49ac82f9498c00d04542122c9207bfe90841a5677954ca541173fb6680a`. |

Im Repository-Stamm mit der vorhandenen Entwicklungsumgebung ausfuehren. Die Zeile fuer den lokalen Bibliotheksindex setzt die hier verwendete Ordnerstruktur voraus. Vor der Wiederholung benoetigte Ausgaben aus `build/lokal` sichern.

```bash
git rev-parse --show-toplevel HEAD
git status --short --branch
.venv/bin/python -B -m pytest --collect-only -p no:cacheprovider -q tests
make konventionen
make konventionen SRC=tests/konventionen/check_style.py
make check SRC=tests/konventionen/check_style.py
make check
AMR_FACHBIBLIOTHEK="$HOME/daten/Fachbibliothek" make test
make test-linux IMAGE=sha256:4bd9b49ac82f9498c00d04542122c9207bfe90841a5677954ca541173fb6680a
```

Die Bestandsaufnahme erfolgt separat. Fuer die nachstehende Ruff-Auswertung ist ein Rueckgabewert 1 wegen der genannten Altbefunde zu erwarten.

```bash
make tidy ALLE=1
.venv/bin/python -m ruff check --config ruff.toml --select N801,N802,N803,N806,D100,D101,D102,D103,D417 --statistics amr scripts tests
```

## 5. Arbeitsunterlagen und Abschluss

Der [Arbeitsplan](arbeitsplan-korrekturen.md) ist die fuehrende Fassung. Die vier Leitfaeden aus `Schaffranek/docs` liegen als eigenstaendiger Projektstand vom 27.12.2026 unter [konventionen](konventionen/). Nur lokale Querverweise wurden an die Dateinamen angepasst. Die Lehrbeispiele und Kursbefehle bleiben Anschauungsmaterial. Fuer das AMR gelten die Projektanforderungen und das [AMR-Makefile](../../Makefile).

- [Fahrzeugtechnik, Robotik, Software und Standards](konventionen/Fahrzeugtechnik-Robotik-Software-und-Standards.md)
- [Namenskonventionen](konventionen/namenskonventionen_fahrzeugtechnik_robotik.md)
- [Kommentarkonventionen](konventionen/kommentar_konventionen_fahrzeugtechnik_robotik.md)
- [Python, C und C++ lokal testen und mit Git sichern](konventionen/Python-C-Cpp-lokal-testen-mit-Git.md)

Die lokalen Originalarchive liegen unter `amr-archiv/2026-12-27-ap00` neben dem Repository. Die Pruefunterlagen liegen in `amr-auswertung/AMR-Pruefung-86cebc8`. Diese beiden Verzeichnisse bleiben ausserhalb von Git.

**Ablage geprueft.** Alle fuenf Markdown-Dateien in `Archiv.zip` stimmen bytegenau mit den Projektquellen ueberein. Die vier Dateien der archivierten Pruefung stimmen bis auf die aktualisierten lokalen Aufrufpfade mit der Arbeitsfassung ueberein. Alle 64 lokalen Verweise in Arbeitsplan, AP00-Protokoll, Leitfaeden, Pruefbericht und Pruefmatrix waren erreichbar. Der lokale Dokumentationsbau mit `mkdocs build --strict` bestand. Der Planungsordner ist gemaess `mkdocs.yml` von der Website ausgeschlossen.

**Abnahme AP00.** Referenzlauf, wirksame Konfiguration, Gegenproben und manuelle Pruefpunkte sind belegt. AP01 und alle weiteren Arbeitspakete bleiben offen.
