# AP05 · Anforderungen, Prüfungen und Phasenplan

**Prüfbericht 1.0 vom 27.12.2026 · B5 und B8 · Lokal auf dem Mac bestanden · Keine Fahrfreigabe**

[Arbeitsauftrag](arbeitsplan-korrekturen.md#ap05) · [Prüfplan](pruefplan-ap05.md) · [Anforderungsliste 1.17](../anforderungsliste-L1.md) · [Phasenplan 2.10](phasenplan-v2.md) · [Verzahnung 1.22](verzahnung-leitbuch-winner.md)

## 1. Ergebnis und Projektgrenze

Alle **91 Anforderungen** haben genau eine Zeile in der Zuordnung nach L1 § 8.2. Für alle **70 MUSS** steht ein Beleg, ein verfehltes Kriterium oder ein offener Prüfauftrag mit zuständigem Bereich und Prüfverfahren in den Tabellen. **33 der 91 Anforderungen sind erfüllt, darunter 27 der 70 MUSS.** Von den restlichen 43 MUSS sind 42 offen oder teilweise belegt. FA-16 ist verfehlt.

Der Auftraggeber hat das Ziel am 27.12.2026 präzisiert. Im Mittelpunkt steht **autonomes Fahren im Raum nach Winner (2025)**. Sensoren und Lokalisierung liefern die Grundlage für das Umfeldmodell. Daraus soll der AMR sein Verhalten und seine Fahrbewegung ableiten. Die industrielle Intralogistik, etwa ein Amazon-Lager, ist das Vorbild. Der Kleinladungsträger (KLT) dient als Anwendungsbeispiel. Z1 und Z2 verlangen keine zusätzliche Transportmission mit Nutzlast. Die Station hat keine Ladefunktion. Sie dient ausschließlich dazu, das Andocken nach dem Vorbild von Saugrobotern zu untersuchen.

Die Abgrenzung steht auch in [README](../../README.md), [Projektübersicht](../index.md), [Einleitung](../../projektarbeit/kapitel_01_einleitung.md) und [Anforderungsanalyse](../../projektarbeit/kapitel_03_anforderungsanalyse.md). Die Bewertung betrifft die Markdown-Quellen. Es wurde keine neue Ausgabe der Projektarbeit erzeugt.

<a id="winner"></a>

## 2. Winner in der Fachbibliothek

**Quelle.** H. Winner, K. C. J. Dietmayer, L. Eckstein, M. Jipp, M. Maurer und C. Stiller (Hrsg.), *Handbuch Assistiertes und Automatisiertes Fahren*, 4. Auflage, Springer Vieweg, Wiesbaden, 2024, korrigierte Publikation 2025. [DOI 10.1007/978-3-658-38486-9](https://doi.org/10.1007/978-3-658-38486-9). Der lokale Katalog führt den Schlüssel `winner-handbuch` mit dem Jahr 2024. Das Impressum auf PDF-Seite 5 nennt die Korrektur 2025. Das Erratum auf PDF-Seite 1411 betrifft die Kapitel 6, 19 und 34. Die in AP05 verwendete Kurzform „Winner (2025)“ bezog sich auf die Korrektur. Seit AP08 gilt **Winner (2024)** nach dem Erscheinungsjahr der vierten Auflage.

Die Suche im Fachbuchindex `stand-20261227-1832-heiderich-meyer-a0184878` ergab folgende Fundstellen. Die Seitenzahlen in der Tabelle sind die gedruckten Seiten. Die letzte Spalte beschreibt die Übertragung auf das AMR-Projekt.

| Fundstelle | Fachlicher Bezug | Anwendung im Projekt |
|---|---|---|
| Dietmayer et al. 2024, § 20.1, S. 478, Abb. 20.1 und § 20.4.2, S. 507, Abb. 20.13 | Verarbeitung von Sensordaten, Umgebungsmodell und Objektfusion | K8a und K8b. IT-19 prüft die Objektliste, IT-12 die Zeitzuordnung, stabile Kennungen und die Schnittstelle nach FA-18, FA-19 und SA-14. |
| Sons et al. 2024, § 21.1, S. 513 und § 21.5.1, S. 537 | SLAM und Bewegungsmodell | Kartenaufbau, Lokalisierung und Zielanfahrt nach FA-01 bis FA-03 getrennt belegen. IT-04 bewertet die Karte und den Pfad, IT-03 die Geradeausfahrt, IT-05 und IT-06 die jeweiligen Zielposen. |
| Spieker et al. 2024, § 42.1, S. 1146 und § 42.5, S. 1177 | Verhaltensplanung zwischen Umfeldmodell und Trajektorie | In K9b mit IT-13 die Manöverwahl nach FA-21 und den Vorrang nach SIA-15 prüfen. Die Trajektorie folgt in K9c. |
| Eckstein und Winner 2024, § 46.3.7.2, S. 1283, Abb. 46.16 | Funktionale Zerlegung für die Prüfung | Vom simulierten Ereignis in K7 bis zu SV-05 die Teilfunktionen einzeln prüfen. Eine simulierte Objektliste belegt keine reale Fusion. |

Die zwölf englischen Stufen in Z2 gliedern das Projekt. Die genaue Herkunft dieser Reihenfolge bleibt unter VZ-8 offen. Die Schwellwerte stammen aus L1 und den dokumentierten Projektentscheidungen.

## 3. Belege und Statusänderungen

| Stand | Erfüllt | Davon MUSS | Einordnung |
|---|---:|---:|---|
| 26.12.2026 | 39 | — | Historische Tabelle in L1 § 8.3, keine separate MUSS-Summe in dieser Tabelle |
| 27.12.2026, Git `86cebc8`, L1 1.15 | 41 | 35 | Ausgangsstand vor den lokalen Korrekturen |
| 27.12.2026, lokaler Eingang, L1 1.16 | 37 | 31 | [AP03](bericht-ap03.md) trennte SIA-01, SIA-04, SIA-07 und SIA-08 vom vollständigen Nachweis. [AP04](bericht-ap04.md) prüfte die Auswertungen. |
| 27.12.2026, AP05, L1 1.17 | **33** | **27** | Vier weitere MUSS-Urteile nach den vorliegenden Daten berichtigt |

| Anforderung | Entscheidung aus den vorhandenen Daten | Zuständig und Abschluss |
|---|---|---|
| FA-03 | Teilweise erfüllt. [P4, 4.1 Schritt 3](../../planung/messprotokoll_phase4.md) belegt vier Nav2-Ziele mit maximal 0,0217 m und 0,0366 rad. Schritt 1 enthält keine Einzelwerte für IT-06. | Navigation, IT-06 mit vier vollständigen Zielposen. Jeweils Position ≤ 0,03 m und Betrag des Gierfehlers ≤ 0,05 rad. |
| FA-10 | Teilweise erfüllt. Vier Wegpunkte in P4 und zehn Andockversuche ergeben keine Serie von zehn nachweislich kollisionsfreien Zielanfahrten. | Navigation und K6. Zehn definierte Zielanfahrten mit Kollisionsprotokoll für SV-04 nachweisen. |
| FA-13 | Teilweise erfüllt. [P5](../../planung/messprotokoll_phase5.md) vom 26.12. meldet bei 100 Befehlen maximal 251,6 ms und bei zehn Totmannversuchen maximal 348,2 ms. Die [Ergebnisdatei](../../validation/IT-09/20261226_1054/ergebnis.json) enthält keine vollständige Einzelzuordnung. | Bedienung, IT-09 mit getrennten Sitzungen, vollständiger Zuordnung und Funkstrecke wiederholen. Maximum < 300 ms bleibt die lokale Arbeitsregel bis OP-12 geklärt ist. Totmann < 500 ms. K3 prüft Volllast gesondert. |
| FA-16 | **Nicht erfüllt.** P4, 4.2 dokumentiert zehn Erfolge. Der mittlere Betrag von 0,726 cm verdeckt den Versatz von −3,18 cm bei Fahrt 9. | Andocken, IT-07 mit zehn neuen Versuchen nach Freigabe. Mindestens 80 % der geplanten Versuche müssen gelingen. Jeder Erfolg muss ungerundet unter 2 cm absolutem Versatz liegen. |

Die [DoD-Checkliste](../../planung/DoD-checkliste-phasen.md) und die [Einordnung der K0-Referenzwerte](../../planung/baseline_k0_referenzwerte.md) unterscheiden jetzt historische Urteile und aktuelle Kriterien. Die Originalprotokolle und ihre Messwerte bleiben unverändert.

## 4. Paketmatrix und Testverzeichnis

Die Gegenprüfung mit `git show` bei `86cebc8` fand 27 von 43 Ausbau-IDs im Phasenplan § 6.2. Es fehlten 16 eindeutige IDs, davon zehn MUSS. Im lokalen Entwurf fehlen **null**. Die Matrix enthält 43 eindeutige Zeilen und **62 Paketzuordnungen**. Mehrfachzuordnungen bezeichnen unterschiedliche Prüfschritte.

| Zuständig | Ergänzte IDs | Abschluss oder offener Nachweis |
|---|---|---|
| K3 | NFA-15, SA-15 | T-10 für Zeitverhalten und Zustandsmeldung |
| K4 und K5 | NFA-14, SA-11 | T-11 vom berechneten bis zum wirksamen Stellwert, IT-11 für den Modus |
| K5 | NFA-18, SIA-11 bis SIA-14 | IT-11, getrennte Messpunkte für Sperre, PWM und Stillstand |
| K6 | SA-12 | SV-04 mit einem zuständigen Gateway |
| K7, K8b und K10 | FA-23, SA-13, SA-17, SA-18 | SA-13 im Simulator, SA-17 mit Hardware, SA-18 in K7 und K10. FA-23 in K7 vorbereiten, in K8b zusammenführen und in K10 real wiederholen. |
| K8a, K8b und K9c | FA-18, NFA-17 | IT-19 und IT-12 für die Zeitzuordnung, IT-14 für die Latenz bis zur Solltrajektorie |

L1 § 8.1 enthält **38 Testfälle** aus 21 Bestandsfällen und zwei Gruppen mit zwölf und fünf geplanten Fällen. [setup.py](../../amr/pi5/ros2_ws/src/my_bot/setup.py) registriert **33 Programme**. 17 der 21 Bestandsfälle haben einzelne Programme. T-09 ist ein pytest-Test, SV-01 bis SV-03 sind Systemprüfungen. T-03 und IT-01 sind Hilfsmittel. NFA-08 wird über SV-03 unter Last bewertet, sobald OP-07 und OP-13 dies erlauben. Für SIA-10 stimmen der dokumentierte Sicherungswert von 10 A und `fuse_rating_a` im [Sensorknoten](../../amr/mcu_firmware/sensor_node/include/config_sensors.h) überein. Das ist eine Dokumenteninspektion ohne physische Auslöseprüfung. Es wurden keine neuen Anforderungs- oder Test-IDs vergeben.

### Stand der Entscheidungen

Die Regeln in Phasenplan §§ 4 und 7 gelten weiter. Die frühere 120-s-Prüfung aus K0 § 11.2 genügt für G1 nicht. Für NFA-19 gilt höchstens 1 % Verlust je ID in 120 s. G1 verlangt unter 0,1 % je ID in 600 s ohne Zuwachs der Überlauf- und Busfehlerzähler. Die Zusatzbedingungen aus AP08 bis AP11 sind als Vorschläge gekennzeichnet. Die Zuordnung zu einem Prüfzeitpunkt löst keine Freigabe aus.

| Übergang | Bestehende Regel | Ergänzung zur Entscheidung |
|---|---|---|
| G0 vor K3 | T-09 und P-CAN2 Teil A historisch belegt. K0–K2 abgeschlossen. | D-07 vor K4 klären. Der Vergleich von `k2-dbc-v1` mit der [DBC](../../hardware/can-bus/amr_vehicle.dbc) ergibt 28 Nachrichten und 116 bzw. 118 Signale. Hinzu kamen `sensor_reset_cause` und `drive_reset_cause`. `motor_limit_percent` steht bereits in 0x400. Die LED-Zuordnung bleibt offen. |
| G1 vor K4 | T-10 und erweitertes IT-09. A2 und NFA-21 fehlen. K4 bleibt blockiert. | K3 mit IT-10, IT-18, BA-04, BA-05 und dokumentierter Controllerentscheidung vollständig abschließen. Zum späteren Beschluss siehe [D-01 in Version 2.11](phasenplan-v2.md#d01). |
| G2 vor K5 | IT-10, T-14, T-15 und IT-18 aus K3 | T-11 im Schattenbetrieb ergänzen. Unbeabsichtigte Stellwirkung ausschließen. |
| G3 vor K6 | IT-02, IT-03 und IT-06 über CAN | IT-11 vor Bewegung und nach gesonderter Bodenfreigabe vervollständigen. NFA-14 bis zum wirksamen Stellwert und NFA-18 bis zum Stillstand messen. |
| G4 vor K10 | T-13, K8a und K6 | VZ-3 vor Beschaffung klären. SA-17 nennt SPI3 am Pi, D-02 eine Radar-ECU. FA-28 und IT-17 bleiben reserviert. Reale Fusion setzt K8b voraus. SV-05 für Simulation und reale Kette getrennt ausweisen. |

### Versionsabgleich

- [Fahrzeugstand](../reference/hardware-software.md) am 27.12.2026 laut Dokumentation mit 4.3.0 (`3502628`) und 3.4.1 (`3d31ac4`). [K2b](../../validation/P-CAN2/20261227_1605_K2b/README.md) lief dagegen mit 4.3.0 und 3.3.0 (`f03aa97`) auf dem MCP2515. Die 600 s ohne Verlust gelten für A1 ohne Objekterkennung. [P-CAN2-B](../../validation/P-CAN2/P-CAN2-B.md) ersetzt A1-B2 durch K2b. Die USB-Pufferkorrektur belegt keine Bedienlatenz unter Last. Die [Servomessung](../../validation/Servo/README.md) misst Bewegungsdauer. Für FA-29 muss K6 vor der Messung den Endpunkt je Achse festlegen.
- Die lokale To-do-Liste 1.17 bleibt außerhalb des Repositorys. Die protokollierten 30/30 Starts für SLAM/Nav2 und 990/990 für LiDAR betreffen das Labor. Auf dem Pi gelang S2 mit Reset. S1 ohne Reset blieb ohne `/odom` und `/scan`. Der Wiederanlauf nach hartem Treiberabbruch bleibt offen. AP05 hat diese Läufe nicht wiederholt.
- [CAN-Brücke](../../amr/scripts/can_bridge_node.py) mit fünf Publishern für `/imu`, `/range/front`, `/cliff`, `/battery` und `/battery_shutdown`. Sie nimmt `/servo_cmd` entgegen und sendet 0x150. Die README führt Odometrie, Encoder, Motor-PWM und Heartbeats nicht mehr als Publisher der Brücke.
- K7-V enthält Vorarbeiten. Drei Referenzszenen und der lokale Tag `k7v-refbags-v1` sind weiterhin offen. K3 bis K10 bleiben zurückgestellt.

## 5. Code und Prüfung

**Prüfer und Stand.** Codex am 27.12.2026 auf dem Mac, macOS 27.3.1 arm64, Git `main` bei `86cebc81fe613c2ecda03ffcf2b67021431beaa2` mit den bestehenden lokalen Änderungen AP00 bis AP04 und AP05. Python 3.14.11, pytest 9.1.1, Ruff 0.9.10 und mypy 2.4.1. Die Eingaben sind Markdown-Tabellen und der Python-Syntaxbaum von `setup.py`. Es gibt keine Messuhr und keinen neuen Firmware-Build für das Fahrzeug.

**Iterationen.** Die erste Gegenprobe deckte die 16 fehlenden IDs auf. Danach prüften 27 Tests die korrigierten Tabellen und absichtlich beschädigte Kopien. Die zweite Runde ergänzte die Projektfragen, die Kommandozeile und weitere Fehlerfälle. Eine Gegenprobe traf zunächst die falsche Tabellenüberschrift. Der Test adressiert jetzt den Zeilenanfang im Testverzeichnis. Die Paketprüfung ist eine eigene Funktion. Die Typprüfung führte zu getrennten Bezeichnern für die ID-Menge und die Katalogzeile sowie zur expliziten Typangabe für die Liste der Kennungen.

**Vier [Projektkonventionen](konventionen/).** [Prüfprogramm](../../scripts/check_traceability.py) und [Tests](../../tests/test_traceability.py) verwenden englische Bezeichner in `snake_case`, deutsche Docstrings und Kommentare sowie explizite Typen. `Inventory` bezeichnet eine Klasse. Die Zähler sind dimensionslos. Physikalische Größen stehen mit Einheiten in den Kriterien. Der Eingriff betrifft Python und Dokumentation. C und C++ blieben unverändert. Die [lokale Workflow-Datei](../../.github/workflows/can-dbc-check.yml) berücksichtigt Änderungen an Prüfprogramm und `setup.py` für die bestehende pytest-Prüfung.

| Prüfung | Ergebnis |
|---|---|
| L1, Plan, Verzahnung und lokale To-do-Datei | 91 IDs, 70 MUSS, 43 Ausbau-IDs, 62 Zuordnungen. PF1, PF2, PF3 und übergreifend mit 47, 24, 8 und 12 IDs. |
| Gezielte Tests | 40 für AP05 und 12 zur Verzahnung bestanden. Die Gegenproben erkennen unter anderem eine fehlende zweite Paketzuordnung, doppelte IDs, falsche Abschlüsse, ungültige Tests, fehlende Belege und veraltete Versionen. |
| Coverage.py 7.18.0 für das Prüfprogramm | 95 % mit Zweigabdeckung. Acht von 225 Anweisungen blieben unberührt. |
| `make check` und `make konventionen` | Beide neuen Python-Dateien einzeln und das Projekt bestanden. 83 Python-Dateien formatiert, 73 in der Typprüfung, 39 Dateien in clang-format, DBC-Abgleich und clang-tidy bestanden. 25 Tests im Prüflauf. |
| `make test` | 565 Python-Tests auf dem Mac bestanden, einschließlich der 52 gezielten Fälle. 9 für `launch_guard` und 10 für `lifecycle_start` auf dem Mac ausgelassen. C17 und C23 jeweils 6 bestanden, C++17 und C++20 jeweils 36 bestanden. |
| `make test-linux` | Alle 19 ausgelassenen Fälle im lokalen Container mit ROS 2 Jazzy und Python 3.12.3 ohne externes Netz bestanden. |
| Dokumentation und Arbeitsbaum | Strenger MkDocs-Bau bestanden. 100 lokale Verweise in fünf Planungsdateien und deren Tabellen zusätzlich geprüft. `git diff --check` ohne Befund, Index leer. |

**Grenzen.** Die automatische Prüfung erkennt Widersprüche zwischen Tabellen. Die Eignung eines Belegs erfordert weiterhin die inhaltliche Prüfung von Messpunkt, Versuchsaufbau und Rohdaten. Die Prozentzahl zur Testabdeckung beschreibt ausschließlich das Prüfprogramm. Für AP03d, OP-13 und die Fahrzeugabnahme fehlen Nachweise. AP06 wurde nicht begonnen. Kein Commit, Push, Flash, Fahrzeugzugriff oder Deployment.

### Wiederholung im Projektverzeichnis

```sh
.venv/bin/python -B scripts/check_traceability.py --status
.venv/bin/python -B scripts/check_traceability.py --todo ../amr-simulation/AMR-Mac-Lyrical-Start/todos-liste.md
export AMR_FACHBIBLIOTHEK="$HOME/daten/Fachbibliothek"
.venv/bin/python -Bm pytest -q tests/test_traceability.py tests/test_verzahnung.py
for file in scripts/check_traceability.py tests/test_traceability.py
do
    make check konventionen SRC="$file"
done
make check
make konventionen
make test
make test-linux IMAGE=sha256:4bd9b49ac82f9498c00d04542122c9207bfe90841a5677954ca541173fb6680a
.venv/bin/mkdocs build --strict --site-dir "$(mktemp -d)"
git diff --check
```

Die historische Gegenprobe liest die Referenz aus dem lokalen Git-Objektspeicher. Sie verändert weder Arbeitsbaum noch Index.

```sh
.venv/bin/python -B - <<'PY'
from subprocess import check_output
from scripts.check_traceability import missing_requirements

files = ("docs/anforderungsliste-L1.md", "docs/plan/phasenplan-v2.md")
l1, plan = [check_output(["git", "show", f"86cebc8:{name}"], text=True) for name in files]
missing, mandatory = missing_requirements(l1, plan)
assert (len(missing), len(mandatory)) == (16, 10)
print(sorted(missing), sorted(mandatory))
PY
```

| Datei | SHA-256 des geprüften Quelltexts |
|---|---|
| `scripts/check_traceability.py` | `ba196636aa8130c15b3c8f365621d5f9ddbafbc188eef9bed4b3cd21fa58e635` |
| `tests/test_traceability.py` | `e216cbe45e1e69291bdf887b83e0fb76a6900e7180b93cf6662e3d28a42bd046` |
