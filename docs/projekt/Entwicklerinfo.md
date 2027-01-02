---
title: Entwicklerinfo
description: >-
  AMR lokal prüfen, einen Fahrbefehl vom Dashboard bis zum Antrieb verfolgen
  und Änderungen an Firmware, ROS 2 und Dokumentation testen.
---

# AMR – Entwicklerinfo

**Stand 02.01.2027** · Softwarebasis [`23c32c2`](https://github.com/unger-robotics/amr-autonomy-lab/commit/23c32c2db01053aeb0369c67a91c41088af4d421) · Mitwirkung von GPT-6 (Codex)

## Wie prüfe ich den ersten Fehlerfall ohne Fahrzeug?

Zwei Browser zeigen das Dashboard. Einer steuert, der andere schaut zu. Wenn der steuernde Browser verstummt, darf das Lebenszeichen des zweiten Browsers die Fahrt nicht verlängern. Dieser Test spielt beide Rollen mit einer virtuellen Uhr durch.

Mit eingerichteter [Python-Umgebung](#entwicklungsumgebung) im Projektstamm ausführen. Für diesen Test brauchst du weder ROS 2 noch die beiden ESP32-S3.

```bash
git status --short --branch
.venv/bin/python -m pytest -q tests/test_dashboard_deadman.py -k observer_heartbeat
```

**Erwartetes Ergebnis** · `2 passed`. Die beiden Varianten unterscheiden sich darin, ob der steuernde Browser schon vor dem ersten Fahrbefehl ein Lebenszeichen sendet. Jede Variante vergleicht den Verlauf mit und ohne Zuschauer.

1. Bei 0 ms nimmt die [Dashboard-Bridge](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/amr/scripts/dashboard_bridge.py) den ersten gültigen Fahrbefehl an. Damit steht die steuernde Verbindung fest.
2. Der steuernde Browser schweigt. Im Durchlauf mit Zuschauer sendet nur der zweite Browser alle 200 ms ein Lebenszeichen.
3. Die Bridge prüft alle 50 ms. Bei genau 300 ms ist die Frist noch eingehalten. Beim nächsten Prüftermin nach 300 ms gibt sie einen Nullbefehl aus, in diesem Versuch also bei 350 ms.

Der [Test](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/tests/test_dashboard_deadman.py) vergleicht alle Zeitpunkte der Nullbefehle. Weichen die Reihen voneinander ab, prüfe zuerst in `_handle_message`, welche Verbindung `record_heartbeat()` aufrufen darf. Sind beide Reihen gleich, aber der erste Stopp kommt zu spät, prüfe die Frist und den Timer in `_deadman_cb`.

Die virtuelle Uhr erfasst die Ausgabe der Bridge. Für die Weiterleitung auf `/cmd_vel` ist der [Integrationstest IT-09](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/amr/scripts/dashboard_latency_test.py) vorgesehen. Wann die Räder tatsächlich stillstehen, muss am Fahrzeug gemessen werden.

## Entwicklungsumgebung

Auf dem Mac setzt die vollständige Prüfung Python 3.14, die Xcode Command Line Tools und Homebrew voraus. In einem frischen Klon im Projektstamm ausführen.

```bash
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
brew install cmake googletest llvm
make all
```

Für den ersten Python-Test reichen die ersten beiden Befehle. Die [Entwicklungsabhängigkeiten](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/requirements-dev.txt) enthalten auch die Werkzeuge für die Dokumentation.

| Bereich | Auf dem Entwicklungsrechner geprüft |
|---|---|
| Mac mit Apple Silicon | Python 3.14.11, GNU Make 3.81, Apple Clang 21.0.0 |
| Python und CAN | pytest 9.1.1, Ruff 0.9.10, mypy 2.4.1, cantools 43.0.2 |
| C und C++ | CMake 4.5.2, GoogleTest 1.18.0, LLVM 23.1.8 |
| Dashboard | Node.js 24.24.0, npm 11.21.3, Vite 7.3.8 |
| Dokumentation | MkDocs 1.6.1, Material for MkDocs 9.8.1 |

Die Tabelle beschreibt den Testrechner. Für den Raspberry Pi 5 mit ROS 2 Jazzy im Container und die beiden Mikrocontroller gilt der separat dokumentierte [Hardware- und Softwarestand](../reference/hardware-software.md).

### Wie baue ich diese Anleitung als PDF?

Die [aktuelle Druckfassung im Messlabor](https://www.messlabor.cloud/amr-entwicklerinfo.pdf) entsteht aus `docs/projekt/Entwicklerinfo.md`. Zum Nachbauen brauchst du Git, GNU Make, Python 3, Pandoc, XeLaTeX, `rsvg-convert`, qpdf und `pdfinfo` aus Poppler.

Das Makefile liest die [Vorlage schreiben_md_pdf](https://github.com/unger-robotics/schreiben_md_pdf) am Stand `7edb8b3` aus einem lokalen Git-Klon. Liegt der Klon unter `../../../latex/schreiben_md_pdf_github`, genügt `make entwicklerinfo`. Die folgende Variante sucht den Klon direkt neben dem AMR-Projekt.

```bash
make entwicklerinfo VORLAGE=../schreiben_md_pdf
```

Die Zwischendateien liegen in `build/entwicklerinfo/`. Nach der Prüfung der PDF und ihrer internen Sprungziele ersetzt Make die Druckfassung neben der Markdown-Datei. Prüfe vor dem Commit die Seitenumbrüche und öffne das Schaubild sowie den Download der Projektarbeit.

Die Vorlage liefert die Schriften Oswald, TeX Gyre Pagella und JetBrains Mono. Die [Lizenztexte der Schriften](https://github.com/unger-robotics/schreiben_md_pdf/tree/7edb8b388b6415de7a03ea506e2b4766c46c6655/latex/fonts) liegen bei den Schriftdateien.

## Wie gelangt ein Fahrbefehl zum Antrieb?

Bei aktivierter Sicherheitslogik und eingeschaltetem Dashboard treffen die Befehle der Handsteuerung und der Navigation auf dem Raspberry Pi zusammen.

[![Vom Joystick und von Nav2 über die Sicherheitslogik zum Antrieb. Der Fahrkern erhält den gefilterten Befehl auf /cmd_vel.](../assets/diagramme/fahrbefehle.svg)](../assets/diagramme/fahrbefehle.svg)

| Station | Was prüfe ich bei einer Änderung? |
|---|---|
| [Dashboard](../dashboard.md) | `dashboard/src/hooks/useJoystick.ts` sendet Fahrbefehle. `useWebSocket.ts` hält die Verbindung mit Lebenszeichen aktiv. |
| [Startdatei](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/amr/pi5/ros2_ws/src/my_bot/launch/full_stack.launch.py) | Die Bridge veröffentlicht intern auf `/cmd_vel`. Die Startdatei leitet diese Ausgabe auf `/dashboard_cmd_vel` um. Nav2 liefert `/nav_cmd_vel`. |
| [Sicherheitslogik](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/amr/scripts/cliff_safety_node.py) | Der Knoten wertet Befehlsquelle, Kantenmeldung und Frontabstand aus. Sein Ausgang ist `/cmd_vel`. |
| [Fahrkern](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/amr/mcu_firmware/drive_node/src/main.cpp) | Der erste ESP32-S3 setzt Geschwindigkeit und Gierrate in Sollwerte für beide Räder um. Die Encoder liefern die Rückmeldung. |
| [Sensorknoten](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/amr/mcu_firmware/sensor_node/src/main.cpp) | Der zweite ESP32-S3 erfasst unter anderem die Kante. Verfolge für diesen Fehlerfall auch den [direkten CAN-Pfad](../assets/diagramme/kantenerkennung.svg). |

Zur Fehlersuche die beiden Eingänge und den Ausgang der Sicherheitslogik getrennt betrachten. Ein Nullbefehl auf `/dashboard_cmd_vel` belegt zunächst nur, was die Bridge ausgegeben hat.

## Wie prüfe ich meine Änderung?

Das [Makefile](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/Makefile) zeigt mit `make` die verfügbaren Ziele. Die folgenden Befehle laufen vom Projektstamm aus.

| Geänderter Bereich | Passende Prüfung |
|---|---|
| Python-Datei | `make check SRC=amr/scripts/dashboard_bridge.py` prüft Stil, Format und Typen. `make test-python` führt die Python-Tests aus. |
| CAN-Signale | Die [DBC-Datei](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/hardware/can-bus/amr_vehicle.dbc) bearbeiten. Mit `./scripts/can_generate.sh` C-Code, Python-Layout und Signalkatalog neu erzeugen. Danach `make can-code` und `make test-c` ausführen. |
| Regelung und Sensorik | `make test-cpp` prüft beide Sprachstände. Mit `make test FALL=Battery` lassen sich gezielt Fälle zur Batterie auswählen. |
| Dashboard | Im frischen Klon `(cd dashboard && npm ci && npm run lint && npm run build)` ausführen. Das Ergebnis liegt in `dashboard/dist/`. |
| Dokumentation | `.venv/bin/mkdocs build --strict` baut die Website. Mit `.venv/bin/mkdocs serve` die Seite unter `http://127.0.0.1:8000/` öffnen. |

### Was sollte `make all` melden?

Im sauberen Klon auf dem Mac ergaben sich folgende Vergleichswerte.

| Lauf | Ergebnis |
|---|---|
| pytest | 982 bestanden, 21 übersprungen |
| C17 und C23 | je 8 von 8 bestanden |
| C++17 und C++20 | je 47 von 47 bestanden |

Die Sprachvarianten wiederholen dieselben Fälle. Von den 21 ausgelassenen Python-Tests benötigen neun das Linux-Dateisystem `/proc` und zehn ROS 2. Diese 19 Fälle lassen sich mit `make test-linux` im vorbereiteten Jazzy-Container prüfen. Die beiden übrigen lesen lokale K2b-Daten über `AMR_K2B` und den Buchindex über `AMR_FACHBIBLIOTHEK`.

Bei einem Fehler zuerst das betroffene Ziel wiederholen. Die Protokolle stehen unter `build/lokal/pytest/` und je Sprachstand etwa in `build/lokal/cpp17-debug/test.log`. Weitere Prüfungen zu Speicherfehlern und Testabdeckung beschreibt die [Qualitätssicherung](../quality_checks.md).

## Wie baue ich die Firmware ohne Upload?

Mit eingerichtetem PlatformIO die beiden Projekte getrennt übersetzen. Die folgenden Aufrufe schreiben keine Firmware auf die Boards. Diese Builds sind getrennt von `make all` auszuführen.

```bash
(cd amr/mcu_firmware/drive_node && pio run -e drive_node)
(cd amr/mcu_firmware/sensor_node && pio run -e sensor_node)
```

Für die Zuordnung der Geräte, das Übertragen der Firmware und den Start des ROS-Systems siehe [Build und Deployment](../build_and_deploy.md). Die [Validierung](../validation.md) beschreibt die Versuche am vollständigen System.

## Projektarbeit und Veröffentlichung

**[AMR-Projektarbeit nach VDI 2206 im Messlabor herunterladen (PDF, 46 Seiten)](https://www.messlabor.cloud/amr-projektarbeit.pdf)** · [Vorschau auf GitHub](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/projektarbeit/AMR-Projektarbeit.pdf)

Die [Bauanleitung für die Projektarbeit](../build_and_deploy.md#entwicklerinfo-zur-projektarbeit) erklärt den Unterschied zwischen der lokalen Ausgabe und der versionierten Druckfassung.

Vor dem Commit mit `git diff --cached --stat` und `git diff --cached --check` die Auswahl prüfen. Änderungen an `docs/` oder `mkdocs.yml` veröffentlicht der [Pages-Workflow](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/.github/workflows/deploy-docs.yml) nach dem Push auf `main`. Die Downloads auf der [AMR-Projektkarte im Messlabor](https://www.messlabor.cloud/#amr-modell) werden separat aktualisiert.

### Wie prüfe ich die veröffentlichten PDFs?

Vergleiche nach dem Update jede PDF mit der Datei aus dem veröffentlichten Commit. Wenn `HEAD` diesem Commit entspricht, kannst du im Projektstamm beide SHA-256-Prüfsummenpaare berechnen.

```bash
web=https://www.messlabor.cloud
git show HEAD:docs/projekt/Entwicklerinfo.pdf | shasum -a 256
curl -fsS "$web/amr-entwicklerinfo.pdf" | shasum -a 256

git show HEAD:projektarbeit/AMR-Projektarbeit.pdf | shasum -a 256
curl -fsS "$web/amr-projektarbeit.pdf" | shasum -a 256
```

Jeder Abruf muss ohne Fehler enden. Die ersten beiden Prüfsummen gehören zur Entwicklerinfo, die letzten beiden zur Projektarbeit. Innerhalb jedes Paares müssen die Werte übereinstimmen.
