# AP08 · Lokale Vorbereitung der Fahrzeugmessungen

**28.12.2026 · AP08 Schritt 1 am Mac abgeschlossen · K3 und G1 am Fahrzeug offen**

[Korrekturauftrag](arbeitsplan-korrekturen.md#ap08) · [Prüfplan](pruefplan-ap08.md) · [Testabläufe](../../validation/AP08/README.md) · [Prüfprotokoll](../../validation/AP08/pruefprotokoll.md) · [Phasenplan 2.11](phasenplan-v2.md#d01)

<a id="schritt-1"></a>

## Schritt 1 · Stillstand und Befehlsvorrang

Am 28.12.2026 wurden auf Basis von `d549c0f` beide [Gegenproben](gesamtpruefung-ap00-ap11.md#gegenproben) zuerst mit dem alten Auswerter reproduziert. Er gab beide Male PASS aus. Nach der Korrektur ergeben beide unvollständigen Spuren INCOMPLETE. [Schritt 2](naechste-schritte.md) wurde nicht begonnen. Fahrzeugsoftware und L1 blieben unverändert.

| Prüfung | Vollständige synthetische Spur | Gegenprobe nach der Korrektur |
|---|---|---|
| BA-04 · OP-11 · T-05 | 600 s, 12 000 freie Kantenmeldungen, 12 000 ruhende Odometriewerte, jeweils größte Lücke 50 ms, keine Befehle. Mit bestätigtem Aufbau PASS. | 0 Fehlalarme ohne Odometrie bleiben als Zähler sichtbar, Stand INCOMPLETE. Auch nur Nullbefehle reichen nicht aus. Fehlalarm, Bewegungsvorgabe, Drehung oder Fahrt ergeben FAIL. |
| SIA-15 · IT-18 | 50 Fälle mit Nav2 zuerst, 50 mit Joystick zuerst. Manuelle Ausgabe nach beiden Eingängen oder belegte Unterdrückung, bei Kante null. 100/100 PASS. | Joystick bei 30 ms, Ausgabe bei 35 ms, Nav2 bei 40 ms, Kante bei 50 ms ohne weiteren Beleg ergibt INCOMPLETE. Eine Lücke unter 100 Fällen verhindert PASS. Eine falsche Quelle ergibt FAIL. |

**Was die Messwerte aussagen.** Die [Radodometrie](../../amr/mcu_firmware/drive_node/src/main.cpp) misst die Radbewegung unabhängig vom Sollwert. Für die Standprüfung setzt die lokale Auswertung Längsgeschwindigkeit und Gierrate exakt null voraus. Sie prüft beide Empfangsspuren bis zu den Fensterrändern und die Quellzeiten der Odometrie auf Lücken über 100 ms. Die beiden Uhren werden getrennt ausgewertet. Schlupf und Verschieben ohne Raddrehung bleiben möglich. Deshalb sind der beobachtete Stillstand und der Untergrund zusätzlich zu bestätigen.

Die [manuelle Führung nach AP02](bericht-ap02.md#d10) kann Nav2 ohne neue Ausgabe unterdrücken. Dann müssen die manuelle Ausgabe und der erste Nullbefehl nach der Kante vom selben Endpunkt stammen und unmittelbar aufeinanderfolgende Sendenummern tragen. Der [Messablauf](../../validation/AP08/README.md) beschreibt die Felder. Diese Beobachtung betrifft den Ausgang. Sie liefert weder einen internen Entscheidungszeitpunkt noch einen lückenlosen ROS-Graphen. Fehlen die Metadaten oder ist die Reihenfolge zeitlich mehrdeutig, bleibt die Unterdrückung unbelegt.

### Lokale Prüfung am 28.12.2026

| Prüflauf | Ergebnis |
|---|---|
| [AP08](../../tests/test_ap08.py), Sicherheitsknoten und Totmann | 64 AP08-Fälle, zusammen 335 bestanden. Zwei Fehler in versiegelten Testkopien ließen jeweils nur K3 unvollständig, G1 blieb PASS. |
| `scripts/ap08.py demo` und `check` | Identische Markdown-Berichte, JSON geprüft. K3 und G1 synthetisch PASS, Freigabe OPEN. |
| Aufnahme im netzlosen Jazzy-Container auf dem Mac | Getrennte Kurzläufe mit Testsendern. Odometrie mit Quellzeit empfangen. 17 Ausgaben mit derselben Endpunkt-ID und Sendenummern 52 bis 68 beobachtet. |
| `make check` und `make konventionen` | Alle fünf geänderten Python-Dateien und das Projekt geprüft. 25 Konventionstests bestanden. Beim ersten parallelen Lauf brach Doxygen ab. Der getrennte Lauf bestand. |
| `make test` und `make test-linux` | 889 Python-Tests auf dem Mac, 19 dort ausgelassene Tests im netzlosen Container bestanden. C17/C23 jeweils 8 und C++17/C++20 jeweils 47 bestanden. Für die lokalen Testsockets war ein Lauf außerhalb der Sandbox erforderlich. |

Die [vier Konventionen](konventionen/) gelten für die geänderten Skripte und Tests. Englische Namen in `snake_case` tragen Einheiten wie `stamp_ns` und `yaw_rate_radps`. Kommentare und Docstrings sind deutsch. C und C++ blieben unverändert.

**Abnahme offen.** Kein Fahrzeugzugriff, kein Flash und keine Fahrt. Der synthetische Lauf liefert keinen neuen L1-Nachweis. Die folgenden Abschnitte dokumentieren die ursprüngliche Vorbereitung.

## Ergebnis und Grenzen vom 27.12.2026

Die Messwerkzeuge sind lokal geprüft. Sie lesen Aufnahmen, prüfen die Vollständigkeit und geben für K3 und G1 getrennte technische Urteile aus. Ein Probelauf mit künstlichen Daten bestand beide Prüfgruppen. Die Freigabe blieb `OPEN`. Ein Lauf ohne Messwerte ergab zweimal `INCOMPLETE` mit Rückgabecode 2. Es gab keinen Zugriff auf den Roboter, keinen Flash, keine Fahrt und keine externe Veröffentlichung.

**Controller.** [D-01](phasenplan-v2.md#d01) behält den verbauten SBC-CAN01 mit MCP2515 am Pi 5 bei. Die beiden XIAO ESP32-S3 nutzen weiterhin TWAI und je einen SN65HVD230. Das Ergebnis [K2b](../../validation/P-CAN2/20261227_1605_K2b/README.md) belegt in A1 mit 4.3.0/3.3.0 alle 126 000 periodischen Sollzyklen ohne Überlauf oder Busfehler. Damit entfällt der geplante Umbau für K3. Für den aktuellen Stand 4.3.0/3.4.1 fehlen A1, A2 und der Nachweis unter kombinierter Bedienlast. Bei messbaren Grenzen oder neuen Anforderungen, etwa durch Radar, ist die Controllerfrage neu zu bewerten.

**Versorgung.** Für jeden Lauf die tatsächlich gewählte Quelle angeben. Der Betreiber kann zwischen Netzteil und Akku wechseln. Am Labornetzteil mit abgeklemmtem Akku blockiert OP-13 weder Entwicklung noch Prüfstand oder nach Freigabe für J5 kabelgebundene Fahrversuche. Bei langen Leitungen den Spannungsabfall aus gleichzeitigen Wertepaaren ermitteln und mechanische Einflüsse protokollieren. OP-13, SIA-09 und der Akkulaufzeitnachweis bleiben getrennt offen. Ein Wechsel bei laufendem Betrieb war kein Prüfgegenstand.

Der [Sensor-Knoten](../../amr/mcu_firmware/sensor_node/src/main.cpp) meldet die Messwerte des INA260 über `/battery`. Das Dashboard übernimmt Spannung und Strom. Für die Prozentanzeige nutzt die [Bridge](../../amr/scripts/dashboard_bridge.py) eine Spannungskennlinie und für die Laufzeitschätzung zusätzlich den geglätteten Strombetrag. Die Firmware berechnet ihr eigenes Feld `BatteryState.percentage` linear. Beide Schätzungen müssen daher nicht übereinstimmen. Der Beobachter speichert die Messgrößen mit Stromvorzeichen. Die Anzeige dient im Akkubetrieb zur Kontrolle. Einzelzellspannungen und unabhängige Lasttrennung sind damit nicht nachgewiesen. Ein BMS ist vorerst nicht verbaut.

<a id="lernweg"></a>

## Lernweg vom Messwert zum Verhalten

**Beispiel.** Der AMR nähert sich auf dem Weg zum KLT-Ziel einer Kreuzung. Ein anderer Wagen quert den Gang. Aus Sicht der autonomen Fahrt sind drei Fragen zu unterscheiden. Wo sind die beiden Fahrzeuge jetzt? Welche Manöver sind zulässig und zweckmäßig? Wo wären beide Fahrzeuge zur selben Zeit? Eine geometrisch freie Ausweichroute allein beantwortet die letzte Frage nicht.

| Bezug | Anwendung im Beispiel | Prüfung oder Grenze |
|---|---|---|
| Schaffranek | Das C-Beispiel `09_Graph/Main.c` stellt Knoten, Kanten und Gewichte dar. `10_kalman_filter.py` vergleicht eine Zustandsschätzung mit simulierten Referenzdaten. | Bei Zeitreihen erst die Zuordnung prüfen. Ein Filter darf einen Ausfall im Rohdatennachweis nicht verdecken. |
| ACDC | Einheiten 02 bis 05 verbinden Bilder und Punktwolken, Karten und Lokalisierung, Objektfusion und Tracking sowie Fahrzeugführung. | Lage und Bewegung in ein gemeinsames Koordinatensystem und auf einen nachvollziehbaren Messzeitpunkt beziehen. |
| AMR-Fahrzeuglabor | IT-10 prüft die Messwertübertragung. IT-18 prüft den Vorrang der Sicherheitslogik. T-07 und IT-08 messen zwei Reaktionswege. | Diese Zeiten enden beim Nullbefehl bzw. bei der Sperrentscheidung. Zum tatsächlichen Stillstand fehlen Bremsweg und Fahrversuch. |
| Winner (2024) | Zuerst unzulässige Optionen verwerfen, dann beispielsweise Warten und Ausweichen nach Wartezeit und Umweg bewerten. | Die Übertragung auf die Hallenkreuzung ist ein Projektbeispiel. Ein Sicherheitsstopp darf durch günstigere Kosten nicht verdrängt werden. |
| Botsch und Utschick (2020) | Vorhergesagte Belegung des kreuzenden Wagens und geplante AMR-Bewegung zeitlich vergleichen. | Ändert sich die Bewegung des Wagens, muss die Gültigkeit der Trajektorie erneut geprüft werden. |

**In der Fachbibliothek geprüft.** Die Seitenangaben bezeichnen die Druckseiten. Der lokale Fachbuchindex wurde mit Stand `stand-20261227-1832-heiderich-meyer-a0184878` abgefragt. Für die genaue Zuordnung wurden zusätzlich die Kapiteldateien kontrolliert.

- P. Spieker, J. Fischer und C. Stiller, *Verhaltensentscheidung für automatisches Fahren*, in H. Winner u. a. (Hrsg.), *Handbuch Assistiertes und Automatisiertes Fahren*, 4. Auflage 2024, Abschnitt 42.4.5 „Kosten-Arbitrator“, S. 1174–1175. Kapiteldatei `winner-handbuch/k42.pdf`, Seiten 30–31. [Buch und Editionshinweis](bericht-ap05.md#winner).
- M. Botsch und W. Utschick, *Fahrzeugsicherheit und automatisiertes Fahren*, Hanser, 2020, Abschnitt 5.7.3 „Trajektorienplanung zur Kollisionsvermeidung“, S. 380–382. Kapiteldatei `botsch/k05.7.pdf`, Seiten 11–13. ISBN 978-3-446-45326-5.

Der [Lernweg](verzahnung-leitbuch-winner.md#51-vom-messwert-zur-manoeverwahl) ordnet die fünf Beiträge ein. Schwerpunkt bleibt das autonome Fahren im Raum. Der KLT ist ein Anwendungsbeispiel aus der industriellen Intralogistik. Die Dockingstation dient allein der Andockuntersuchung ohne Ladefunktion. In AP08 wurden weder Manöverauswahl noch Trajektorienplanung implementiert oder am Fahrzeug bewertet.

## Vorgehen und Testdaten

Geprüft auf `main` ab `334a0e218f43b194612584bec647620fb58fde68` mit den lokalen Änderungen für AP08. macOS 27.3.1 arm64, Python 3.14.11, pytest 9.1.1, Ruff 0.9.10, mypy 2.4.1. Im vorhandenen, netzlosen ROS-2-Jazzy-Container lief Python 3.12.3.

1. Vor dem Code die [Gegenproben](pruefplan-ap08.md) und die ersten [Tests](../../tests/test_ap08.py) angelegt. Der erste Lauf brach erwartungsgemäß beim Import des noch fehlenden Moduls `ap08` ab.
2. [Erfassung](../../scripts/ap08_record.py), [Einzelprüfungen](../../scripts/ap08_checks.py), [Testdatengenerator](../../scripts/ap08_demo.py) und [Laufverwaltung](../../scripts/ap08.py) getrennt. Zeitgrenzen vor Rundung in µs prüfen. AP06 für CAN und AP07 für IT-10 wiederverwenden.
3. IT-18 von vorausgewerteten Angaben auf die passive ROS-Zeitreihe umgestellt. Fremde Sitzungen, vertauschte Sollwerte, falsche Messpunkte und doppelte Sequenzen gezielt geprüft. Die Ausfallmarken bleiben von der Diagnoseaufnahme getrennt.
4. Überwachung der Energieversorgung ergänzt. Die Gegenprobe mit zwei zeitgleichen Spannungspaaren ergab maximal 0,300 V Differenz. Die fälschliche Kombination getrennter Extrema hätte 0,400 V ergeben.
5. Die vier [Konventionen](konventionen/) angewendet. Englische Bezeichner in `snake_case` mit Einheiten wie `uncertainty_us` und `vehicle_voltage_v`, deutsche Docstrings und Kommentare. Die Firmware blieb unverändert. Ein Umlaut im Änderungsvermerk der Verzahnung wurde durch den projektspezifischen Test erkannt und gemäß Dateikonvention korrigiert.

## Probelauf mit synthetischen Daten

**Alle Zahlen dieser Tabelle sind künstliche Testwerte.** Der Aufruf `demo` erzeugte 23 Eingabedateien unter einem temporären Pfad. Eine erneute Auswertung mit `check` erzeugte einen bytegleichen Markdown-Bericht. JSON-Ausgabe, Import einer Analysatorzeile, Prüfsummen und Leerlauf wurden separat geprüft.

| Prüfung | Beobachtung | Ausgewählte Gegenprobe |
|---|---|---|
| T-05 | 12 000 Meldungen in 600 s, 0 Fehlalarme, größte Lücke 50 ms | Ein positiver Wert führt zu FAIL. Abbruch ergibt kein PASS. |
| T-07 | Erster Nullbefehl nach 1 700 µs | 49 999 µs bestehen bei U = 0. 50 000 µs scheitern. Dauerhaft null belegt keinen Stopp. |
| IT-08 | Vorlauf 1 000 µs, Sperre nach 5 300 ± 50 µs, PWM weitere 700 µs später | 19 999 ± 1 µs bleiben offen. 20 001 ± 1 µs scheitern. `0x220` und aktive ROS-Beteiligung sind ungeeignet. |
| IT-10 | 11 Signale mit je 20 Quellpaaren | Fehlende Referenz der Batterieleistung lässt K3 offen. |
| SA-15, SIA-18 | Diagnoselücke 500 ms, Ausfallmeldung nach höchstens 3 s | Eine um 1 µs kürzere Frist scheitert. Drei Perioden bleiben ein Vorschlag. |
| IT-18 | 100 von 100 Vorrangfällen mit einem Publisher | Zweiter Publisher oder eine Bewegung während der Sperre führt zu FAIL. |
| T-10 | 126 000 Frames pro Profil, 12 IDs, je 5 Zeitfenster, 0 Verluste, beide Zählerdifferenzen 0 | Ein Überlauf in A2 ergibt G1 FAIL bei unverändertem K3. Ein beobachteter `0x400` ergibt K3 FAIL bei unverändertem G1. |
| IT-09 unter Last | 100 Befehle, Maximum 15 ms, 3 000 Heartbeats, größte Lücke 200 ms, 6 000 Servoempfänge | 300 ms Latenz scheitern. Eine Lücke von 500 ms besteht, 500 001 µs scheitern. 5 999 Empfänge und ein reines Pi-Topic reichen nicht. |
| IT-09 Ausfall | Drei getrennte Ausfälle, Maximum 349 ms | Ab 500 ms FAIL. Eine fremde Sitzung verlängert die Frist nicht. |

Der kleinste künstliche Abstand beim Senderwechsel lag bei 150 µs. Die 500-µs-Vergleichsgrenze, 100-ms-Abdeckung der Bodenprobe und Kontrolle der Servorate je Sekunde sind lokale Prüfregeln. Eine SPI-Empfangsfolge allein belegt keine tatsächliche Überlagerung auf dem Bus.

## Schlussprüfung vom 27.12.2026

| Ausführung | Ergebnis |
|---|---|
| `.venv/bin/python -Bm pytest -q tests/test_ap08.py` | 34 bestanden |
| `make check konventionen` einzeln für die betroffenen Python-Dateien und projektweit | Ruff, Format, mypy, generierter CAN-Code, C/C++ und clang-tidy erfolgreich. 25 Konventionsprüfungen bestanden |
| `make test` mit lokaler Fachbibliothek und ursprünglichem K2b-Messordner | 683 Python-Fälle bestanden, einschließlich AP08. 9 Linux- und 10 ROS-Fälle auf dem Mac ausgelassen |
| `make test-linux` lokal mit isoliertem Netzwerk | Alle 19 ausgelassenen Fälle bestanden |
| C17, C23, C++17 und C++20 | 8, 8, 38 und 38 bestanden |
| Zusätzlicher passiver ROS-Test im netzlosen Container | Ohne Sender nur Zeitgrenzen. In 2 s mit Testsender 40 Kantenmeldungen und 4 Graphabfragen. Separat 4 künstliche INA260-Meldungen mit 11,900 V und 1,250 A in 2 s |
| `scripts/check_traceability.py` mit externer To-do-Liste 1.18, `tests/test_traceability.py` und `tests/test_verzahnung.py` | 52 Tests bestanden. 33 von 91 Anforderungen erfüllt, darunter 27 von 70 MUSS. 43 Ausbau-IDs mit 62 Zuordnungen, 38 Testfälle und 33 registrierte Programme |
| `.venv/bin/mkdocs build --strict` | Lokaler Dokumentationsbau erfolgreich. Planungsdokumente liegen zusätzlich im Repository. |

## Für die spätere Abnahme offen

- Sicherheitsreaktion im Fahrkern unabhängig vom 80-ms-PWM-Bericht messen. Reale Messmarke, Auflösung und Unsicherheit nachweisen.
- Signalumfang und Ausfallfrist bestätigen. Quellzyklen und unabhängige Leistung am Fahrzeug zuordnen. 6 000 reale Servoempfänge am zweiten XIAO belegen.
- A1 und A2 am aktuellen Stand, WLAN, Totmannfälle, IT-18 und Bodenprobe nach den getrennten Freigaben durchführen. Bei Kabelbetrieb den mechanischen Einfluss kennzeichnen.
- K3 und G1 getrennt prüfen. AP08 ist lokal vorbereitet. K4 bleibt blockiert.
