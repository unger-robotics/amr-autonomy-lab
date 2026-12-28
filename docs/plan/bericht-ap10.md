# AP10 · Lokale Prüfung von K5, G3 und K6

**28.12.2026 · Mac · Gegenprobe 4 geprüft · Fahrzeugabnahme offen**

[Korrekturauftrag](arbeitsplan-korrekturen.md#ap10) · [Prüfplan](pruefplan-ap10.md) · [Ablauf mit Befehlen](../../validation/P-CAN3/ap10.md) · [Leeres Protokoll](../../validation/P-CAN3/pruefprotokoll-ap10.md)

## Nachtrag vom 28.12.2026 · Gegenprobe 4

[Schritt 3](gesamtpruefung-ap00-ap11.md#schritt-3) prüft in NFA-14 die Wirkzeiten beider Motoren vor der Rangbildung. Eine Mehrfachzuordnung links, rechts oder beidseitig ergibt INCOMPLETE ohne p95. Im vollständigen Beispiel bleibt Rang 19 von 20 bei 24 ms, auch mit einem einzelnen Ausreißer auf 90 ms. Ein zweiter hoher Wert von 41 ms führt zu FAIL. [Tests](../../tests/test_ap10.py) und [Messablauf](../../validation/P-CAN3/ap10.md) gelten für die Auswertung. Der Fahrversuch bleibt offen.

## Ergebnis vom 27.12.2026

Die lokale Vorbereitung für AP10a bis AP10c ist geprüft. Ein isoliertes [C++-Modell](../../tests/gtest/ap10_mode.hpp) untersucht die fünf Betriebsarten. Der [Dateiauswerter](../../scripts/ap10.py) trennt Prüfstand, Boden und Systemtest. Es gab keinen Zugriff auf den Roboter, keinen Flashvorgang, keine Änderung an der Betriebssoftware und keine Fahrt.

**Die Zahlen im Probelauf sind synthetisch.** Sie zeigen, wie die Auswertung entscheidet. Für K5 fehlen G2, die Zielimplementierung und IT-11 am Prüfstand. Für die Fahrversuche J5 und den Bodenversuch mit CAN steht die Freigabe aus. G3, SV-04 und die dokumentierte Systemabnahme Z1 bleiben offen. Die Bewertung in L1 bleibt bei 33 von 91 erfüllten Anforderungen, davon 27 von 70 MUSS.

## AP10a · Betriebsarten und Stoppzeiten

Die [GoogleTests](../../tests/gtest/ap10_mode_test.cpp) verwenden den Übergangsgraphen aus [AP03](pruefplan-ap03.md) und die seriellen und kantenbezogenen Zeitkonstanten aus [config_drive.h](../../amr/mcu_firmware/drive_node/include/config_drive.h). Die 300-ms-CAN-Frist stammt aus D-05. Alle 25 Moduspaare werden mit und ohne Bestätigung sowie mit und ohne Stillstand geprüft. In den Fahrmodi wirkt nur der ausgewählte Eingang. Die Tests decken unter anderem den Zählerüberlauf der Millisekundenuhr und eine gleichzeitige Wechselanforderung beim Quelltimeout ab.

Zwei Festlegungen des lokalen Modells bleiben bei der Zielintegration zu bestätigen. Eine bei der ersten Freimeldung bereits gespeicherte CAN-Vorgabe wird verworfen. Ein im selben Takt fälliger Ausfall hat Vorrang vor einem Wechselwunsch. Für den Wiederanlauf ist ein neuer Befehl nach bestätigter Wahl erforderlich.

Die [Zeitprüfung](../../scripts/ap10_stops.py) wertete 870 künstliche Prüfstandsfälle in drei Wiederholungen je Phasenpunkt aus. In der Tabelle stehen die Maxima ab Versand bzw. Frame-Ende mit exakt vorgegebenen Zeitpunkten und U = 0. Bei echten Aufzeichnungen muss U belegt und positiv sein.

| Auslöser | Ergebnis der künstlichen Serie | Projektgrenze |
|---|---|---|
| Serielle Referenz und CAN_SHADOW, jeweils mit und ohne Bestätigung | Beide PWM spätestens nach 654 ms null | ≤ 700 ms |
| CAN_PRIMARY, 0x400 bleibt aus | 326 ms bis beide PWM null | ≤ 350 ms |
| ROS-Eingang bleibt aus | 322 ms bis Ersatznull auf dem Bus, 336 ms bis beide PWM null | ≤ 350 ms und ≤ 400 ms |
| 0x120 bleibt aus, vier Bewegungsrichtungen | 226 ms bis beide PWM null | ≤ 250 ms |
| 0x160 ohne Pi-Anwendung und Agent | Fahrkern 26 ms, Sensoraktor 24 ms | Je ≤ 50 ms |
| 0x141 ohne Agent | Ein Byte mit Abschaltcode 1 ausgewertet | Sendefähigkeit separat nachweisen |

Der Busbeobachter für 0x141 belegt im Modell allein das Auftreten des Rahmens. Der historische Beleg für SIA-14 mit Firmware 3.2.0 bleibt getrennt vom späteren Nachweis mit aktuellem Build. Ein Notstopp benötigt außerdem einen unabhängigen Messpunkt am zweiten XIAO. Die 80-ms-Meldung 0x220 reicht für eine Pinmessung nicht aus.

## AP10b · Bodenversuche und G3

| Prüfung | Künstliches Ergebnis | Bewertung |
|---|---|---|
| IT-11, NFA-18 | Aus 0,2 m/s seriell und im Schatten 655 bzw. 775 ms, CAN 447 ms, Auslauf jeweils 130 ms | Beide Räder, v und ω einzeln berücksichtigt. 600 ms beim Gateway bleiben Rechenwert. |
| NFA-14 | 20 Paare, p95 des jeweils späteren Pinwechsels 24 ms | Die 12 ms aus dem AP09-Beispiel endeten bereits bei der Berechnung. Die Versuche lassen sich nicht zu einer Messung kombinieren. |
| IT-02 | 358° gemessen im Modell, Fehler 2° | Keine Gleichsetzung einer ausgebliebenen Drehung mit 360° |
| IT-03 | 1 m mit 12 mm Drift und 0,4° Richtungsfehler | Beide Beträge unter der strikten Grenze |
| IT-06 | 4/4 Ziele in odom | AP04a neu aus den Posen vor der Folgedrehung berechnet |

Die [Auswertung](../../scripts/ap10_routes.py) verlangt pro Fahrt den wirksamen CAN-Pfad und die aktive Sicherheitslogik. G3 umfasst bisher IT-02, IT-03 und IT-06. Die Erweiterung um IT-11 und den Nachweis der wirksamen Latenz ist als Vorschlag gekennzeichnet.

## AP10c · CAN-Betrieb und Servos

- **SV-04** prüft genau ein Gateway, exklusive CAN-Betriebsdaten für beide ECUs, SERVICE getrennt, zwei explizit bestätigte Übergänge zurück zur seriellen Referenz ohne Flashen und zehn einzeln belegte Anfahrten. Im Modell erreichten 10/10 ihr Ziel kollisionsfrei. Eine einzelne Kollision erzeugte FAIL.
- **SA-21** prüft 0x410 gemäß [DBC](../../hardware/can-bus/amr_vehicle.dbc) mit Winkel, Geschwindigkeitsrohwert, 4-Bit-Zähler einschließlich Übergang 15 auf 0 und CRC-8. Die mechanischen Sollgrenzen werden mit [config_sensors.h](../../amr/mcu_firmware/sensor_node/include/config_sensors.h) abgeglichen. Der bisherige 0x150 genügt diesem Prüfvertrag nicht.
- **FA-29** bleibt eine offene Entscheidung. Für das Beispiel gilt der Vorschlag < 300 ms bis zum ersten wirksamen Impuls. Im künstlichen Doppelbefehl lag der erste Impuls bei 100 ms, die erste Bewegung bei 310 ms, der zweite Impuls bei 650 ms, die zweite Bewegung bei 860 ms und das gemeinsame Ziel bei 1 070 ms. Damit würde die Wahl des Bewegungsbeginns das Beispielurteil ändern. Vor IT-09 den Endpunkt ausdrücklich festlegen.
- **Planungsunterschied** Die DBC-Kommentare zu 0x150 und 0x410 nennen K5 für die Ablösung. [Phasenplan](phasenplan-v2.md) und Arbeitsauftrag ordnen die wirksame Servosteuerung K6 zu. Die Vorbereitung folgt AP10c. Vor der Integration den Umschaltpunkt klären. Der Busvertrag und seine generierten Dateien sind unverändert.

### Verbauter Stand

Grundlage ist die [Hardwareübersicht](../reference/hardware-software.md) mit Pi 5 und SBC-CAN01/MCP2515 nach D-01, zwei XIAO ESP32-S3 mit TWAI/SN65HVD230, Cytron MDD3A, JGA25-370 sowie PCA9685 mit zwei MG996R. Die zuletzt dokumentierten Firmwarestände sind 4.3.0/3.4.1. Die K6-Versorgung beider XIAO aus der 5-V-Schiene ist als spätere Prüfbedingung erfasst.

Das Labornetzteil mit langen Leitungen und abgeklemmtem Akku bleibt als Aufbau vorgesehen. Bei Kabelbetrieb Spannung am Fahrzeug und mechanische Einflüsse festhalten. Netzteil und Akku erhalten getrennte Laufkennungen. Das fehlende BMS blockiert die lokale Entwicklung nicht. INA260 und Dashboard unterstützen die Kontrolle. OP-13 und der separate Nachweis für den Akku bleiben offen.

<a id="lernweg"></a>

## Schaffranek, ACDC und das autonome Fahren im Raum

| Lokale Quelle | Übertragung in das AMR-Fahrzeuglabor |
|---|---|
| `$HOME/daten/entwicklung/Schaffranek/tests/test_cpp.cc` und `tests/faelle.h` | CAN-01 übergibt eine kontrollierte Uhr und prüft Alter 49/50 ms sowie den nächsten Eingang. In AP10 prüft die gleiche Methode ein Mikrocontroller-Zeitmodell mit 200/300/500 ms, allen zehn Phasen des Grundtakts und Zeitüberlauf. Die Kursgrenzen bleiben im Kurs. |
| `$HOME/daten/projekts/acdc_github/transkripte/notizen_de/05_vehicle-guidance/05-09-01_task-trajectory-control-using-feedback-pid-controllers.md` | ACDC 05.09.01 unterscheidet Trajektoriensollwerte, Odometrie, Längs- und Querrückführung. Beim AMR verarbeitet der [Differentialantrieb](../../amr/mcu_firmware/drive_node/include/diff_drive_kinematics.hpp) Geschwindigkeit und Gierrate. Einen Ackermann-Lenkwinkel darf man hier nicht direkt einsetzen. |
| AMR-Versuch | Bei einer Korrektur vor einer Hallenkreuzung messen wir getrennt, wann der Stellwert wirksam wird, wie sich das Fahrzeug bewegt und mit welchem Fehler es das Ziel erreicht. Eine reine Stellwertmessung kann die Fahrzeugbewegung nicht belegen. |

Die Manöverentscheidung nach Winner (2024), Kapitel 42.4.5, S. 1174–1175, und die Trajektorienplanung bei beweglichen Hindernissen nach Botsch und Utschick (2020), Kapitel 5.7.3, S. 380–382, sind im [Lernweg mit Quellen](bericht-ap08.md#lernweg) eingeordnet. AP10 untersucht die Ausführung der Vorgaben. Der KLT veranschaulicht einen Transportauftrag in der Intralogistik. Die Dockingstation dient allein der Untersuchung des Andockens und hat keine Ladefunktion.

## Iterationen und Schlussprüfung

Ausgangspunkt war der saubere lokale Zweig `main` bei `113952492a6709c18046d558caeef51068c22476`. Entwicklungsumgebung macOS 27.3.1 arm64, Python 3.14.11, Apple Clang 21.0.0 und Python 3.12.3 im lokalen Jazzy-Container. Die [vier Konventionen](konventionen/) wurden auf die neuen Dateien angewendet. Englische Bezeichner in `snake_case`, Zeit- und Einheitensuffixe, deutsche Kommentare, Python-Docstrings und Doxygen-Verträge zu Zeitbasis und Rücksetzung.

1. Prüfplan und Gegenproben vor dem jeweiligen Modul angelegt. Der erste C++-Build meldete den fehlenden Modellheader, pytest das fehlende AP10-Modul. Danach bestanden sieben GoogleTests je Standard und 30 Python-Fälle.
2. Drei neue Gegenproben zeigten, dass eine kurze Übertragung eine zu lange Abschaltung verdecken konnte und dass ein gemeinsamer Zeitwert für beide Motoren die Einzelkanäle nicht belegt. Das 50-ms-Teilbudget und beide Zeitmarken werden jetzt getrennt geprüft. Das p95-Unsicherheitsband entsteht aus zwei getrennt sortierten Rangfolgen.
3. Weitere Fälle deckten fehlende Zielkennungen und unplausible Servostartwerte auf. Mechanische Grenzen, unerwartete Impulse einer ruhenden Achse, Wiederanlauf und die Priorität eines fälligen Timeouts werden jetzt geprüft.

| Prüfung | Ergebnis |
|---|---|
| `make test-cpp FALL=Ap10Mode` | Je 9 GoogleTests unter C++17 und C++20 |
| `.venv/bin/python -Bm pytest -q tests/test_ap10.py` | 60 bestanden. Anweisungsabdeckung der vier AP10-Module 379/383, gerundet 99 % |
| `make check konventionen` pro neuer Quell- und Testdatei und projektweit | Ruff, Format, mypy für 98 Dateien, Doxygen, clang-tidy, CAN-Code und 25 Konventionsprüfungen erfolgreich. Für die C++-Einzelprüfung lag GoogleTest im Homebrew-Include-Pfad. |
| `make test` mit lokalem K2b-Messordner und Fachbibliothek | 802 Python-Tests auf dem Mac bestanden, darunter 60 AP10-Fälle. 9 Linux- und 10 ROS-Fälle plattformbedingt übersprungen |
| `make test-linux` im Container ohne Netzwerk | Alle 19 übersprungenen Fälle bestanden |
| C17, C23, C++17, C++20 und `make asan` | Jeweils 8, 8, 47 und 47 Tests bestanden, auch mit AddressSanitizer und UndefinedBehaviorSanitizer |
| Schaffranek CAN-01 aus dem C++-Lösungsordner | Je 15 Tests unter C++17 und C++20 in getrennten temporären Build-Ordnern. ACDC lokal gelesen. Keine Änderung an den Kursprojekten |
| `scripts/check_traceability.py` und `mkdocs build --strict` | 43 Ausbau-IDs mit 62 Zuordnungen, 38 Testfälle und 33 registrierte Programme. Lokaler Dokumentationsbau erfolgreich |

Der [Beispielgenerator](../../scripts/ap10_demo.py) lieferte SHA-256 `6d06482e821c1b276ab4334241026eccf4add6a5e327c2c90b41ac13bd18c497`. Die Wiederholungsprüfung mit separat gebildeter Prüfsumme erzeugte denselben Bericht. Demolauf 0, Kollision 1, Leervorlage, geänderte Datei und Überschreibversuch jeweils 2. Die [Gegenproben](../../tests/test_ap10.py) prüfen auch, dass ein positiver Dateibefund alle Freigaben offen lässt.

**Offene Nachweise.** Die Dateiwerte ersetzen keine Rohspuren. Messmarker, Uhrenabgleich, reale Unsicherheiten, Nulltoleranzen, Haltezeit und Sensor-Aktorsperre sind am künftigen Aufbau zu belegen. Das Modell wird ausschließlich für den Host gebaut. Es gab keinen Zielbuild und keine Systemabnahme.
