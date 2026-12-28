# AP09 · CAN-Schattenbetrieb lokal vorbereitet

**28.12.2026 · Mac · Gegenprobe 3 geprüft · K4 blockiert · G2 offen**

[Korrekturauftrag](arbeitsplan-korrekturen.md#ap09) · [Prüfplan](pruefplan-ap09.md) · [Ablauf und Datenvertrag](../../validation/P-CAN3/README.md) · [Prüfprotokoll](../../validation/P-CAN3/pruefprotokoll.md)

## Nachtrag vom 28.12.2026 · Gegenprobe 3

[Schritt 3](gesamtpruefung-ap00-ap11.md#schritt-3) ergänzt einen neunten Einzelbefund. Die aktuelle Demo verbindet 300 Ausgabezyklen über sechs Sekunden mit 300 Busrahmen. Takt 50 Hz, p95 bis zur Berechnung 12 ms. Die separate IT-10-Prüfung mit 1 000 Takten bleibt in den [Tests](../../tests/test_ap09.py). Der frühere Probelauf unten hatte zwei unterschiedliche Fenster.

Bei gestreckter Vergleichsreihe bleiben die Einzelmessungen des Takts und der Rechendauer sichtbar. Die gemeinsame Aussage zu T-11 ist INCOMPLETE. Das gilt auch bei abweichendem Lauf, Boot, Zeitbezug, Zyklus oder Nutzdaten. G2 und IT-18 bleiben offen.

## Ergebnis und Reichweite vom 27.12.2026

Der Mac kann die Sollwerte zweier Befehlswege, ihre Laufzeiten und die Reaktion auf Fehler anhand vorbereiteter Dateien vergleichen. Die [Auswertung](../../scripts/ap09.py) hat keine Schnittstelle zum Roboter. Alle hier berichteten AP09-Messwerte stammen aus der [synthetischen Versuchsreihe](../../scripts/ap09_demo.py). Die [Prüfregeln](../../scripts/ap09_shadow.py) verwenden die Projekt-DBC und die vorhandene CRC-Referenz. Geprüft wurde die Auswertung. Ein unabhängiger Nachweis für das Gateway oder die Firmware fehlt.

Die [Anforderungsliste](../anforderungsliste-L1.md) beschreibt nun in § 12 die beiden Sollwertstufen für 0x400. § 13 trennt Ersatznull, CAN-Diagnose und verriegelte Abschaltung. [K4 und D-11](phasenplan-v2.md) stimmen damit überein. In `CAN_SHADOW` bleibt allein die serielle Referenz wirksam. Die lokale Präzisierung verändert weder den Anforderungsstatus noch die Grenzwerte. T-11 bleibt ein Vorschlag für G2.

## Probelauf mit künstlichen Daten vom 27.12.2026

| Prüfung | Beobachtung im Beispiel | Aussage |
|---|---|---|
| IT-10 | 1 000/1 000 Takte in beiden Größen exakt, kein Verlust, keine Verspätung. Median und p95 jeweils 5 ms | Vergleich nach Quellzyklus und Stufen funktioniert |
| T-11 | 300 Rahmen zu je 8 Byte, Abstand 20 ms. Für 1 000 Berechnungen p95 12 ms | Vorprüfung bis zur berechneten Stellgröße |
| T-14 | 34 CRC-Fehler, 33 Zählersprünge und 33 Wiederholungen. 100/100 erkannt und verworfen, 100/100 Kontrollen angenommen | Erwartete Diagnose und unveränderte serielle Auswahl im Modell |
| T-14 Blockade | 250 Rahmen in 5 s bei blockierter Bridge, keine Zählerlücke | Erzeuger und Watchdog-Marker in der Beispielspur konsistent |
| T-15 ROS | Versand 238 ms, gültiger Empfang 240 ms, Ersatznull ab Abtastung bei 540 ms, Buszeit 541 ms | 300 ms Haltezeit und 303 ms seit Versand. Wiederkehr ohne Gateway-Sperre |
| T-15 Quellen | CAN ab 300 ms nur diagnostiziert, seriell ab 500 ms verriegelt | Neue Daten allein lösen keine Sperre. Bestätigte Entriegelung nach Wegfall der Ursache wirksam |

Der Probelauf ergab achtmal `PASS`. Ein absichtlich übersehener Fehler ergab Rückgabewert 1. Leervorlage, abweichende Prüfsumme und das erneute Anlegen einer vorhandenen Datei ergaben jeweils 2. Die erneute Prüfung mit separat berechneter SHA-256 lieferte denselben Markdown-Bericht. SHA-256 des Demodatensatzes ist `5b76c9ee35f374e106e4748055eb124e179cf719664f2cc19c4d20dd4f35f0a6`.

<a id="lernweg"></a>

## Von Schaffranek und ACDC zum AMR

| Lokale Quelle | Übertragung in AP09 |
|---|---|
| `$HOME/daten/entwicklung/Schaffranek` mit `tests/faelle.h` und `Python-Pro/grundlagen/ergaenzung/can01.py` | Bei CAN-01 ändern T03/Z01 nur den Abstand von 200 auf 201 mm und Z02/T06 nur das Alter von 49 auf 50 ms. Dieselbe Methode prüft beim AMR 299 999/300 000 µs und 499 999/500 000 µs. Die Grenzwerte stammen jeweils aus dem eigenen Vertrag. |
| `$HOME/daten/projekts/acdc_github` mit `acdc-ros/colcon_workspace/src/section_1/racing/src/vehicle_controller_node.cpp`, Zeilen 65–82 | `callbackLaserSensor` veröffentlicht nach einem Scan. Das AMR-Gateway soll den Eingang unabhängig davon mit 50 Hz abtasten. Im Kurs liefert `getTargetSteeringAngle()` einen Lenkwinkel für `Twist.angular.z`. Der [AMR-Fahrkern](../../amr/mcu_firmware/drive_node/src/main.cpp) liest hier die Gierrate in rad/s für die [Differentialkinematik](../../amr/mcu_firmware/drive_node/include/diff_drive_kinematics.hpp). |
| [AP09-Gegenproben](../../tests/test_ap09.py) | `test_wrong_semantics_and_provenance` weist die Einheit rad für die Gierrate zurück. Einen falsch als rad/s beschrifteten Lenkwinkel kann ein Einheitenvergleich allein nicht erkennen. `test_invalid_input_does_not_extend_hold` trennt den Eingang vom zyklischen Senden. |

Im Schaffranek-Ordner `Python-Pro/grundlagen/ergaenzung` bestanden alle 14 Tests aus `test_can01.py` mit dem AMR-Python und `-B -m pytest -p no:cacheprovider --noconftest -q`. Der ACDC-Code und `notizen/transfer/Verzahnung-Winner-AMR.md` dienten zum Vergleich. Keine Kursdatei geändert und keinen Racing-Knoten gestartet.

**Einordnung in das autonome Fahren im Raum.** Bei einem querenden Wagen auf dem Weg zum KLT-Ziel geht es zuerst um die Wahl eines zulässigen Manövers und dann um die zeitliche Belegung der Trajektorie. AP09 untersucht, ob die daraus abgeleiteten Vorgaben für Geschwindigkeit und Gierrate unverändert am Fahrkern ankommen. Die Manöverwahl nach Winner (2024), Kapitel 42.4.5, S. 1174–1175, und die Planung bei bewegten Hindernissen nach Botsch und Utschick (2020), Kapitel 5.7.3, S. 380–382, sind im [Lernweg mit Quellen](bericht-ap08.md#lernweg) eingeordnet. Der KLT ist ein Anwendungsbeispiel. Die Dockingstation dient allein dem Andockversuch und hat keine Ladefunktion.

## Iterationen und Schlussprüfung

Ausgangspunkt war der saubere lokale Zweig `main` bei `c4630b27a6149d59bb2d0e1d7dc76c7f036707cc`. macOS 27.3.1 arm64, Python 3.14.11, pytest 9.1.1, cantools 43.0.2, Ruff 0.9.10, mypy 2.4.1 und Apple Clang 21.0.0. Der lokale Jazzy-Container verwendet Python 3.12.3.

1. Den Prüfvertrag und erste Tests vor dem Modul angelegt. Nach der ersten Implementierung bestanden 23 Fälle. Die Typprüfung verlangte eine eindeutige DBC-Dekodierung und eine explizite Ganzzahlprüfung.
2. Zwei zusätzliche Gegenproben zeigten einen falschen Zeitbezug für die 350-ms-Grenze und einen fehlerhaften Zugriff auf ungültige Eingänge. Versand, gültigen Empfang und Buszeit getrennt. Danach bestanden 42 Fälle.
3. Fünf weitere Gegenproben deckten mehrdeutige Injektionen, eine reine Nullspur und eine unbeobachtete zweite Pause auf. Abdeckung und Fehlerisolierung ergänzt. Weitere Tests prüfen Herkunft, Modus, Diagnose, Endpunkt, Eingriffe in die serielle Auswahl und die Kommandozeile.
4. Die erste Gesamtprüfung beanstandete eine doppeldeutige Quellenzeile in L1. Die Erklärung steht jetzt außerhalb des Schlüsselfelds. Alle zehn Zeitkettenprüfungen bestehen. Der projektweite Typcheck erkannte zusätzlich einen veränderlichen Testpuffer an der CRC-Schnittstelle. Der Test übergibt jetzt unveränderliche Bytes.

| Prüfung | Ergebnis |
|---|---|
| `.venv/bin/python -Bm pytest -q tests/test_ap09.py` | 59 bestanden. Die Anweisungsabdeckung der drei AP09-Module beträgt 373/375 (99 %). Die beiden Starteinstiegspunkte wurden zusätzlich per Kommandozeile ausgeführt. |
| `make check konventionen` pro betroffener Python-Datei mit `SRC` und projektweit | Ruff, Format, mypy für 93 Dateien, CAN-Code, C/C++ und clang-tidy erfolgreich. 25 Konventionsprüfungen bestanden |
| `make test` mit lokalem K2b-Messordner und Fachbibliothek | 742 Python-Tests auf dem Mac bestanden, darunter die 59 AP09-Fälle. 9 Linux- und 10 ROS-Fälle plattformbedingt übersprungen |
| `make test-linux` im netzlosen lokalen Container | Alle 19 übersprungenen Fälle bestanden |
| C17, C23, C++17 und C++20 | Je 8, 8, 38 und 38 Tests bestanden |
| `scripts/check_traceability.py` mit lokaler To-do-Liste, Matrix und Verzahnung | Unverändert 33 von 91 erfüllt, davon 27 von 70 MUSS. 43 Ausbau-IDs mit 62 Zuordnungen. 38 Testfälle, 33 registrierte Programme |
| `.venv/bin/mkdocs build --strict` | Lokaler Dokumentationsbau erfolgreich |

Die [vier Projektleitfäden](konventionen/) bestimmen Aufbau und Testfolge. Englische Bezeichner in `snake_case`, Einheiten wie `yaw_rate_radps` und `received_us`, deutsche Docstrings und Kommentare. Die DBC-Signalnamen bleiben erhalten. C, C++, Firmware und generierte Dateien blieben unverändert.

## Was bis zur Fahrzeugabnahme fehlt

- K3, G1 und IT-18 aus [AP08](bericht-ap08.md) sind offen. Die verbaute Kombination aus Pi 5, SBC-CAN01/MCP2515 und zwei XIAO ESP32-S3 bleibt die Grundlage. Die zuletzt dokumentierte Firmware 4.3.0/3.4.1 liefert noch keine vollständige K4-Spur.
- Gateway, Schattenberechnung und unabhängige Messmarker fehlen am Fahrzeug. Für reale Aufnahmen Zeitbasis, Messunsicherheit und Zuordnung der Rohbelege prüfen. Prüfreize und Kontrollen dürfen die serielle Quelle und den Antrieb nicht beeinflussen. Eine eigene Beobachtung der Stellwirkung ist erforderlich.
- G2 bleibt offen. Es gab keinen Fahrzeugzugriff, Firmwarewechsel oder Fahrversuch. AP10 wurde nicht begonnen.
