# Gesamtprüfung AP00 bis AP11

**28.12.2026 · Prüfbasis [`fca5b98`](https://github.com/unger-robotics/amr-autonomy-lab/tree/fca5b98) · Mac und isolierter Linux-Container · kein Anschluss an den Roboter**

[Arbeitsplan für die nächsten Schritte](naechste-schritte.md) · [Korrekturauftrag B1 bis B8](arbeitsplan-korrekturen.md) · [L1](../anforderungsliste-L1.md) · [Phasenplan](phasenplan-v2.md) · [Hardware](../reference/hardware-software.md)

## Ergebnis

**Nachtrag vom 30.12.2026.** Die Zahlen unten beziehen sich auf die damalige Prüfung. [L1 1.18](../anforderungsliste-L1.md) führt FA-14 wegen des fehlenden Validierungstabs wieder offen. Aktuell sind 32 von 91 Anforderungen erfüllt, darunter unverändert 27 von 70 MUSS.

**Nachtrag vom 28.12.2026.** [Schritt 1](bericht-ap08.md#schritt-1) korrigiert die Auswertung der Gegenproben 1 und 2 am Mac. Die Tabelle dokumentiert den ursprünglichen Befund auf `fca5b98`. [Schritt 3](#schritt-3) sichert die Gegenproben 3 bis 5 ab. Alle fünf Gegenproben sind jetzt Teil der lokalen Tests. Die erste spätere Sitzung mit Roboter dient der Bestandsaufnahme und der Standprüfung BA-04 (T-05). Die Fahrversuche J5 bleiben gesondert freizugeben.

- **K0 bis K2 und G0** sind dokumentiert abgeschlossen. Das sind 3 von 14 Ausbaupaketen. AP-Nummern bezeichnen Korrekturarbeiten. K3 ist teilweise vorgezogen, K7-V vorbereitet. G1 bis G4, Z1 und Z2 sind offen.
- **33 von 91 Anforderungen** sind laut L1 1.17 erfüllt, darunter 27 von 70 MUSS. Von den übrigen 43 MUSS ist eine mit Messwert verfehlt, FA-16. Die anderen 42 haben unterschiedliche Umsetzungs- oder Nachweisstände. Die frühere Zahl 41 aus L1 1.15 wurde mit AP03 und AP05 anhand der vorhandenen Belege korrigiert.
- **Kein Fahrzeugnachweis aus den Demoläufen.** AP08 bis AP11 prüfen Messwerkzeuge, Datenverträge und Modelle. Der lokale Quellstand und die zuletzt als geflasht dokumentierten Binärdateien sind getrennt zu behandeln. Die Prüfung umfasst keine erneute Messung, kein Flashen und keine Änderung der Fahrsoftware.

## Welche Ergebnisse tragen weiter?

| Arbeit und Ausgangsbefund | Geprüfte Grundlage | Was für die nächste Stufe fehlt |
|---|---|---|
| [AP00](bericht-ap00.md) · B1–B8 | [Vier Konventionen](konventionen/), Dateiprüfung, positive und negative Testfälle | Physikalische Einheit, deutscher Kommentar und tatsächlicher Messpunkt bleiben Teil des Reviews. |
| [AP01](bericht-ap01.md) · B1 | [Dashboard-Bridge](../../amr/scripts/dashboard_bridge.py) bindet die Totmannfrist an die steuernde Sitzung. Zweiter Browser verlängert sie nicht. | IT-09 über WLAN bis zum ersten Nullbefehl auf `/cmd_vel`, auch bei Verbindungsabbruch und Last. Die Bridge-Ausgabe allein genügt nicht. |
| [AP02](bericht-ap02.md) · B2 | [Sicherheitsknoten](../../amr/scripts/cliff_safety_node.py) hält die manuelle Führung bis zur bewussten Rückgabe. Kante und Notstopp bleiben vorrangig. | IT-18 mit genau einem Publisher und 100 eindeutig beobachteten Konflikten. Integrierte Quelle nach der Freigabe prüfen. |
| [AP03](bericht-ap03.md) · B7 | a–c lokal geprüft. [Fahrkern](../../amr/mcu_firmware/drive_node/include/drive_safety.hpp) behandelt Fristablauf und Verlust eines zuvor gesehenen Kantensignals. | Sperrentscheidung, PWM links/rechts und mechanischen Stillstand separat messen. AP03d/OP-13 für Akku offen. Die fünf Modi sind kein Nachweis der Betriebsfirmware. |
| [AP04](bericht-ap04.md) · B4 | [Einzelwertung](../../amr/scripts/validation_results.py) trennt Nav2 in `map` von der Quadratfahrt in `odom`. Historisch IT-05 für vier Ziele bestanden, IT-06 unvollständig. | IT-07 scheitert an Fahrt 9 mit −3,18 cm trotz 10/10 Andockerfolgen. FA-16 verlangt je Erfolg einen Betrag < 2 cm. OP-12 wurde am 28.12.2026 für FA-13 geklärt. [Schritt 2](bericht-ap08.md#schritt-2) verlangt das Maximum über 100 zugeordnete Befehle. |
| [AP05](bericht-ap05.md) · B5/B8 | [Rückverfolgbarkeit](../../scripts/check_traceability.py) prüft 91 Anforderungen, 43 Ausbau-IDs mit 62 Zuordnungen, 38 Testfälle und 33 registrierte Programme. | Die Zuordnung ersetzt keine Abnahme. T-11 als Zusatz zu G2 und IT-11 als Zusatz zu G3 sind Vorschläge. |
| [AP06](bericht-ap06.md) · B3/B8 | T-09 mit [118 Signalen](can-signale-ap06.md). T-10 bestätigt historisch für K2b 126 000 von 126 000 Sollzyklen in A1. | SA-10 teilweise umgesetzt. A2, aktuelle Sensorfirmware und NFA-21 offen. Keine Umbaupflicht aus der früheren Verlustmessung. |
| [AP07](bericht-ap07.md) · B6 | [IT-10](../../amr/scripts/can_shadow_test.py) verbindet Referenz und CAN über Lauf, Start und Quellzyklus je Signal. Passive Diagnose über `/can/health`. | Durchgehende Quellmarken und passende Empfangszeiten. Der [Puffer](../../amr/mcu_firmware/common/source_trace.hpp) hält 256 Sendeversuche je Pfad. Die echte Ausfallmeldung unter Last bleibt offen. |
| [AP08](bericht-ap08.md) · B1–B8 | 15 Einzelbefunde. [Auswertung](../../scripts/ap08.py) trennt K3 von G1. Beide synthetisch PASS, Freigabe OPEN. | Standprüfung, Sperrmarker, Quellenkonflikt, IT-10, A1/A2 und Empfang von 6 000 Servovorgaben. Siehe Gegenproben 1 und 2. |
| [AP09](bericht-ap09.md) · B3/B5–B7 | Acht synthetische Befunde. T-14 und T-15 trennen ungültige Rahmen, ausbleibende ROS-Eingaben und Ausfall des CAN-Pfads. | K4 nach K3, G1 und IT-18. Gateway, Schattenberechnung und fehlende Stellwirkung belegen. Gegenprobe 3 betrifft die Zeitzuordnung. |
| [AP10](bericht-ap10.md) · B2/B4/B5/B7/B8 | Elf synthetische Befunde und [C++-Modell](../../tests/gtest/ap10_mode.hpp) zu fünf Modi. [Auswerter](../../scripts/ap10_routes.py) verwendet den langsameren Stellkanal. | G2, IT-11 am Prüfstand, eigene Bodenfreigabe, G3 und SV-04. Gegenprobe 4 betrifft doppelt zugeordnete Wirkzeiten. |
| [AP11](bericht-ap11.md) · B5/B8 | Neun synthetische Prüfungen von der Objektliste bis zur Bewegungsregelung. [Inventar](../../scripts/ap11_bags.py) bestätigt drei Proben, keine Referenz a–c und kein lokales Referenz-Tag. | K7-V, echte Zeitbasis, K7–K9c, Radarentscheidung, G4 und SV-05. Gegenprobe 5 betrifft die Unabhängigkeit der Fahrten. |

Die Einzelberichte sind datierte Momentaufnahmen. Eine Formulierung wie „AP09 nicht begonnen“ beschreibt den damaligen Stand. Diese Übersicht führt die Abfolge über `334a0e2`, `c4630b2`, `1139524`, `7d15d57` und `fca5b98` zusammen.

<a id="gegenproben"></a>

## Fünf zusätzliche Gegenproben

Alle fünf Versuche verwendeten künstliche Eingaben. **PASS ist hier der beobachtete Rückgabewert der jeweiligen Teilprüfung.** Die letzte Spalte beschreibt die zusätzlich benötigte Evidenz. Es wurde kein Fehlverhalten des Fahrzeugs beobachtet oder behauptet.

| Nr. | Versuch und Fundstelle | Beobachtung auf `fca5b98` | Konsequenz für die Abnahme |
|---|---|---|---|
| 1 | [AP08 · `ground`](../../scripts/ap08_checks.py), T-05 mit 12 000 freien Kantenmeldungen, ohne `cmd`-Einträge | PASS für die Fehlalarmzählung. Aus einer leeren Befehlsfolge lässt sich kein mechanischer Stillstand ableiten. | Fehlalarmzahl beibehalten. Versuchsaufbau und Stillstand separat dokumentieren. Ohne diesen Beleg Standprüfung offen lassen. |
| 2 | [AP08 · `_conflict`](../../scripts/ap08_checks.py), IT-18 mit Joystick bei 30 ms, manueller Ausgabe bei 35 ms, erster Nav2-Vorgabe bei 40 ms und Kante bei 50 ms | 100/100 PASS. Zwischen Nav2-Vorgabe und Kante fehlt die Beobachtung der Reaktion. | Pro Fall eine belegte Entscheidung nach dem Konflikt fordern. Wenn der Knoten bei Unterdrückung schweigt, das vollständige Beobachtungsfenster oder eine interne Entscheidungsmarke belegen. |
| 3 | [AP09 · `evaluate`](../../scripts/ap09.py), `stream` bei 50 Hz, `comparison` auf 10 Hz gestreckt | Takt PASS und Berechnung p95 12 ms PASS. Die getrennten Reihen belegen keine gleichzeitige Einhaltung bei 50 Hz. | Separate Versuche zulassen und kennzeichnen. Für eine gemeinsame Aussage Zyklus, Zeitfenster und Takt der Berechnungsspur mitprüfen. |
| 4 | [AP10 · `latency`](../../scripts/ap10_routes.py), dasselbe Paar von Pin-Zeitpunkten für zwei Befehle | 20 Paare, p95 24 ms, PASS. Der doppelte Beleg fällt beim Rangverfahren nicht auf. | Vor der Statistik die Eindeutigkeit der Wirkmarker je Motor prüfen. Bei unklarer Zuordnung Messreihe offen lassen. Einzelne lange Latenzen sind kein Grund, den p95 durch ein Maximum zu ersetzen. |
| 5 | [AP11 · `trajectory`](../../scripts/ap11_checks.py), erste Punktfolge unter zehn verschiedenen Laufnummern | 10/10 PASS, p95 120 ms. Die Laufnummern allein belegen keine zehn unabhängigen Anfahrten. | Im Modell die zehn erwarteten Querungsvarianten prüfen. Bei realen Wiederholungen getrennte Laufbelege verlangen. Gleiche Bewegungen können legitim sein. |

Die [ursprünglichen Versuche](https://github.com/unger-robotics/amr-autonomy-lab/blob/c620b9368b49e97bdd5bd5acbc19b43a65013dc2/docs/plan/gesamtpruefung-ap00-ap11.md#gegenproben) bleiben dokumentiert. Die aktuellen Prüfungen verwenden die jeweiligen Exportformate.

<a id="schritt-3"></a>

## Schritt 3 · AP09 bis AP11 und GitHub

Am 28.12.2026 auf dem Mac ohne Roboter geprüft. Ausgangsstand `c620b93`, neuer [Pfadfilter](https://github.com/unger-robotics/amr-autonomy-lab/commit/c6db08d05507cf7ae9147ee846f42b11ed1966c7) und [Auswertung](https://github.com/unger-robotics/amr-autonomy-lab/commit/27fd616e96776d1aabb17fccc167e1019a455af4). Vor der Korrektur scheiterten sieben neue Tests erwartungsgemäß. Fünf unzureichende Messreihen erhielten PASS. Für zwei GitHub-Ereignisse fehlte der Pfadfilter.

| Gegenprobe | Vollständige Reihe im Modell | Unvollständige Reihe | Nachgewiesener Fehler |
|---|---|---|---|
| [3 · AP09](bericht-ap09.md) | 300 Ausgaben und Rahmen in 6 s, p95 der Berechnung 12 ms bei 50 Hz | Bus 50 Hz, Vergleich 10 Hz. Beide Einzelbefunde sichtbar, T-11 gemeinsam INCOMPLETE | 40 001 µs bei zugeordneter Reihe ergeben FAIL |
| [4 · AP10](bericht-ap10.md) | 20 eindeutige Paare, Rang 19 ergibt 24 ms. Ein einzelner Ausreißer auf 90 ms ändert den Rangwert nicht | Gleicher Wirkzeitpunkt für zwei Befehle links, rechts oder beidseitig ergibt INCOMPLETE ohne p95 | 40 001 µs am maßgeblichen Rang ergeben FAIL |
| [5 · AP11](bericht-ap11.md) | 10/10 passende Querungen mit je 21 Punkten, p95 bis zur Planung 120 ms | Neun Kopien der ersten Bahn ergeben 1/10 passende Varianten und INCOMPLETE | Kollision zwischen freien Stützstellen ergibt FAIL, auch bei korrekter Wagenbahn |

**GitHub.** Die [Filterprüfung](../../tests/test_workflow_paths.py) liest die Konfiguration für `push` und `pull_request`. Alle 15 AP-Skripte sind einzeln erfasst. Je ein isolierter Git-Diff für `scripts/ap09.py`, `scripts/ap10_routes.py` und `scripts/ap11_checks.py` traf zuvor keinen, danach beide Filter. Der Kontrollpfad `scripts/experiment.py` blieb ausgeschlossen. Der [GitHub-Lauf zum reinen Skript-Push](https://github.com/unger-robotics/amr-autonomy-lab/actions/runs/52368755360) bestand beide Jobs. Der Filter für Pull Requests wurde lokal geprüft, ohne einen Pull Request zu eröffnen.

**Wiederholung im Repository**

```sh
.venv/bin/python -Bm pytest -q tests/test_ap09.py tests/test_ap10.py tests/test_ap11.py tests/test_workflow_paths.py
make test-cpp FALL=Ap10Mode
make check konventionen
make test
```

| Prüfung | Ergebnis vom 28.12.2026 |
|---|---|
| Umgebung | macOS 27.3.1, Python 3.14.11, pytest 9.1.1, Ruff 0.9.10, mypy 2.4.1, Apple clang 21.0.0 |
| Gezielte Tests | [AP09](../../tests/test_ap09.py) 73, [AP10](../../tests/test_ap10.py) 66, [AP11](../../tests/test_ap11.py) 61, Pfadfilter 2. Alle 202 bestanden. Betriebsartenmodell je 9 Tests mit C++17 und C++20 bestanden. |
| Kommandozeile | Jeweils `demo` und `check` mit SHA-256 und identischer Markdown-Ausgabe. Vollständig 0, nachgewiesener Fehler 1, unvollständig oder abweichende Prüfsumme 2. Neue Leervorlagen blieben offen. |
| [Vier Konventionen](konventionen/) | Alle neun Python-Dateien einzeln geprüft. Englische Bezeichner in `snake_case` mit Einheiten, deutsche Kommentare und Docstrings. Projektprüfung einschließlich 25 Konventionstests bestanden. |
| Dokumentation | 380 Tests für Zuordnung, Zeitbezug und AP08 bis AP11 einschließlich Pfadfilter bestanden. `mkdocs build --strict` erfolgreich. L1 unverändert bei 33/91, davon 27/70 MUSS. |
| Gesamtlauf | 949 Python-Tests auf dem Mac, 19 dort ausgelassene Linux- und ROS-Tests im lokalen netzlosen Jazzy-Container bestanden. C17 und C23 je 8, C++17 und C++20 je 47 bestanden. Gezielte Tests sind enthalten. |

Die Werkzeuge prüfen künstliche Eingaben. Fahrzeugsoftware, L1-Status, Grenzwerte und Freigaben bleiben unverändert. [Schritt 4](bericht-ap08.md#schritt-4) dokumentiert die spätere Vorprobe am aufgebockten AMR. Die Messung am Boden steht aus.

## Schnittstellen zwischen den Arbeitspaketen

1. **Hardwarestand.** K2b verwendete 4.3.0/3.3.0. Zuletzt dokumentiert sind Drive 4.3.0 (`3502628`) und Sensor 3.4.1 (`3d31ac4`). AP03 und AP07 änderten danach Quellen. Versionsnamen allein identifizieren diese Änderungen nicht. Für jeden Lauf Commit, lokale Abweichungen, Image, beide Binärdateien und Prüfsummen aufnehmen. Der MCP2515 bleibt gemäß D-01 im Einsatz.
2. **Getrennte Messpunkte.** T-07 misst vom Empfang von `/cliff` bis zum Nullbefehl auf `/cmd_vel`. IT-08 beginnt am Ende des positiven CAN-Frames `0x120` und endet an der Sperrentscheidung. IT-11 benötigt die Motorpins und für NFA-18 zusätzlich den mechanischen Stillstand. Die Telemetrie `0x220` im 80-ms-Raster kann die strikte 20-ms-Grenze von SIA-03 nicht auflösen. Das [aktive T-07-Prüfprogramm](../../amr/scripts/cliff_latency_test.py) besitzt einen eigenen Notausgang auf `/cmd_vel` und gehört deshalb nicht in die Ein-Publisher-Messung von IT-18.
3. **Gemeinsame Architektur.** AP07 prüft Sensorwerte, AP09 vergleicht Sollwerte im Schattenbetrieb, AP10 prüft die tatsächliche Wirkung. AP11 endet mit seiner virtuellen Vorgabe vor der realen Sicherheitslogik. Eine neue automatisierte Quelle muss denselben Vorrang wie Joystick und Nav2 durchlaufen. FA-31 und FA-32 bleiben Vorschläge.
4. **GitHub.** Der Workflow [Host-Tests](../../.github/workflows/can-dbc-check.yml) erfasst seit Schritt 3 auch reine Änderungen unter `scripts/ap*.py`. Der [Pages-Workflow](../../.github/workflows/deploy-docs.yml) baut die freigegebene Website getrennt vom Planungsordner. Die private Fachbibliothek und das Originalprotokoll K2b sind nur lokal verfügbar.

## Frühere Gesamtprüfung auf `fca5b98`

Die Testzahlen beziehen sich auf einen Gesamtlauf. Einzeltests und Wiederholungen werden nicht addiert.

| Prüfung | Ergebnis |
|---|---|
| `make check konventionen` und `make asan` | 25 Konventionsprüfungen, 103 Dateien in der Typprüfung. Generierter CAN-Code, clang-tidy sowie Sanitizer für alle vier Sprachstände bestanden |
| `make test` mit lokaler Fachbibliothek und K2b-Original | 859 Python-Fälle bestanden. 9 Linux- und 10 ROS-Fälle auf dem Mac plattformbedingt ausgelassen. C17 und C23 jeweils 8, C++17 und C++20 jeweils 47 bestanden |
| `make test-linux` | Alle 19 ausgelassenen Fälle im lokalen Jazzy-Container ohne Netzwerk bestanden |
| `scripts/check_traceability.py --status` und `--todo` | Zählung und Zuordnungen konsistent. Die externe To-do-Datei wurde nur gelesen |
| AP08 bis AP11 jeweils `demo`, `check` und leere Vorlage | Alle vier Beispiele synthetisch PASS. Alle vier leeren Vorlagen mit Rückgabe 2 abgewiesen. Keine Freigabe gesetzt |
| K2b und K7-V | SHA-256 der historischen CAN-Aufnahme stimmt mit AP06 überein. Das Inventar liefert erwartungsgemäß INCOMPLETE |
| Dokumentation | `mkdocs build --strict`, lokale Verweise und Git-Diff geprüft. Die nachfolgenden GitHub-Läufe sind am jeweiligen Commit einsehbar |

Die [ersten beiden Gegenproben](bericht-ap08.md#schritt-1) und die [weiteren drei](#schritt-3) sind in den regulären Tests enthalten.
