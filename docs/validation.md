---
description: >-
  Validierungsskripte, ROS2-Testknoten und
  Hardware-in-the-Loop-Pruefungen nach V-Modell.
---

# Validierung

Bedienorientierte Validierungsanleitung: [benutzerhandbuch.md](benutzerhandbuch.md) Abschnitt 6.

## Zweck

Beschreibung von Testablaeufen, Validierungsskripten und Nachweisen.

## Inhalte

- Standalone-Skripte
- ROS2-Testknoten
- Hardware-in-the-loop-Pruefungen
- Messgroessen, Kriterien und Ergebnisablage

<a id="gesamtpruefung"></a>

## Gesamtprüfung AP00 bis AP11

**28.12.2026.** Die lokale Prüfung umfasst die Steuerung, die Auswertung früherer Protokolle und vier synthetische Versuchsreihen. Bei allen vier Beispielen bleibt die Fahrzeugfreigabe offen. Die [Gesamtprüfung mit Gegenproben](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/docs/plan/gesamtpruefung-ap00-ap11.md) und der [Arbeitsplan](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/docs/plan/naechste-schritte.md) stehen im Repository.

| Umfang | Befund | Grenze |
|---|---|---|
| AP00–AP03 | Programmierregeln, Totmann der steuernden Sitzung, manuelle Führung und Stoppfristen lokal geprüft | Tatsächliche Sperrentscheidung, Wirkung an beiden Motoren und Stillstand separat belegen. OP-13 betrifft den Akku. |
| AP04–AP05 | Navigation, Andocken und Befehlslatenz mit [L1](anforderungsliste-L1.md) abgeglichen | IT-07 verfehlt die Einzelgrenze in Fahrt 9. Die zehn Andockerfolge reichen für FA-16 nicht aus. |
| AP06–AP07 | CAN-Belegung je Sollzyklus, Signalvergleich und passive Diagnose | Die historische Messung K2b betrifft das Profil A1 mit 4.3.0/3.3.0. |
| AP08–AP11 | Vier Werkzeuge mit künstlichen Eingaben geprüft | Alle fünf Gegenproben sind lokal abgesichert. [Schritt 3](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/docs/plan/gesamtpruefung-ap00-ap11.md#schritt-3) dokumentiert die Ergebnisse und den GitHub-Filter. |

**Nachtrag vom 30.12.2026.** Die [aktuelle Zählung](anforderungsliste-L1.md#stand-der-umsetzung) umfasst 32 erfüllte Anforderungen von 91. FA-14 ist wieder offen. Der historische Test P5.5 sendet fünf manuelle Nullbefehle. Der aktuelle [STOP-Button](dashboard.md#softwarestopp-und-freigabe) sendet einmal `estop`. Ein Test der Nachrichtenfolge ersetzt keine Messung des mechanischen Stillstands.

**Standprüfung BA-04 (T-05)** bedeutet 600 Sekunden mit Bodenkontakt ohne Fahrt. Der Stillstand ist zusätzlich zur Zahl der Kantenmeldungen zu belegen. **J5** bezeichnet ausschließlich die gesondert freizugebenden Fahrversuche unter Jazzy. Bei den [Referenzaufnahmen K7-V](ros2/referenz-bags.md) steht der Roboter in den Szenen a und c. Nur Szene b umfasst eine Fahrt.

## AP08

**[Schritt 1 am Mac](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/docs/plan/bericht-ap08.md#schritt-1)** ist mit Testdaten geprüft. Bei T-05 erfasst die Auswertung Fehlalarme, Befehle und Radodometrie getrennt. Bei IT-18 muss in allen 100 Fällen nach beiden Eingängen der manuelle Vorrang belegt sein. Eine frühe manuelle Ausgabe allein lässt den Fall offen. K3 und G1 sind am Fahrzeug noch zu prüfen.

**[Schritt 2 am Mac](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/docs/plan/bericht-ap08.md#schritt-2)** trennt beide PWM-Ausgänge von der Sperrentscheidung. IT-09 verlangt eine eigene Spur für 6 000 Servoempfänge am zweiten XIAO. Für den CAN-Vergleich ist eine unabhängige Vorprobe nötig. Danach wird vor A1 und A2 die zeitliche Grenze festgelegt. Die drei Sekunden für SIA-18 bleiben ein Vorschlag. Das [Prüfprotokoll](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/validation/AP08/pruefprotokoll.md) enthält Messstellen, Zeiten und offene Belege.

**[Schritt 4 am AMR](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/docs/plan/bericht-ap08.md#schritt-4)** umfasst den Bestand und eine aufgebockte Vorprobe. Beim Entfernen und Zurücklegen einer weißen Karte meldete `/cliff` die Folge `false → true → false` mit 210 positiven Werten. Die Radodometrie zeigte in den empfangenen Werten keine Bewegung. Auch im 229-s-Fenster mit dem Wechsel überschritten beide Messkanäle die 100-ms-Regel. Die größte Empfangslücke betrug bei `/cliff` 166,606 ms und bei `/odom` 155,806 ms. 600 s mit Bodenkontakt, Fehlalarmzahl und lückenloser Stillstand bleiben für BA-04 offen. Es gab keine Fahrt.

**[Zeitlücken in Schritt 4](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/docs/plan/bericht-ap08.md#zeitluecken)** wurden auf dem Mac ausgewertet. Während der längsten `/odom`-Pause von 359,440 ms erfasste der zweite Beobachter zwei Zwischenwerte, die beim ersten fehlen. In 136 der 152 langen Empfangsabstände aus A, B und C überschritt der Quellabstand erst beim nächsten Wertepaar 100 ms. In 22 von 23 langen `/cliff`-Pausen kam mindestens ein `/odom`-Wert an. Ohne Quellzeit auf `/cliff` bleibt die Ursache offen. Vor dem Bodenlauf sind der Empfang in der Middleware und die Verarbeitung im Beobachter getrennt zu prüfen.

Der [verbaute Aufbau](reference/hardware-software.md) bestimmt die Messpunkte. Für K3 werden Kantenwechsel, Sperrentscheidung, Sensorpfad, Busdiagnose und Befehlsvorrang getrennt geprüft. G1 umfasst zwei 600-s-CAN-Aufnahmen mit dem MCP2515 und die Bedienung unter gleichzeitiger Last. Die letzte dokumentierte Firmwarekombination ist 4.3.0/3.4.1. Die frühere Messung K2b gehört zu 4.3.0/3.3.0.

Im Repository liegen der Ablauf in `validation/AP08/README.md`, das Formular in `validation/AP08/pruefprotokoll.md` und der lokale Bericht in `docs/plan/bericht-ap08.md`. `.venv/bin/python -Bm pytest -q tests/test_ap08.py tests/test_ap08_gaps.py` prüft die Auswertung ohne Fahrzeug. Das Messskript `scripts/ap08_record.py` beobachtet ROS passiv oder übernimmt externe JSONL-Spuren. `scripts/ap08.py` erzeugt mit `sample` sechs kurze Musterdateien, mit `demo` einen vollständigen künstlichen Lauf und prüft mit `check` einen versiegelten Lauf. Die optionale Aufnahme `--condition battery` liest Spannung und Strom am INA260 über `/battery`. Bei Versorgungswechsel einen neuen Lauf anlegen. Testdaten ergeben keine Fahrzeugfreigabe.

## AP09

`scripts/ap09.py` prüft Dateien für den geplanten Modus `CAN_SHADOW`. IT-10 vergleicht Geschwindigkeit und Gierrate am Fahrkern. T-14 behandelt fehlerhafte Rahmen und eine blockierte Dashboard-Bridge. T-15 unterscheidet den ROS-Eingang am Gateway vom CAN-Empfang am Fahrkern. T-11 ist als Ergänzung zu G2 vorgeschlagen. Die gemeinsame Aussage über Takt und Latenz setzt dieselben Zyklen, Nutzdaten und Zeitfenster voraus. Bei 50 Hz am Bus und einer Vergleichsreihe mit 10 Hz bleibt sie offen.

Der Ablauf und das leere Protokoll liegen unter `validation/P-CAN3/`, der lokale Bericht unter `docs/plan/bericht-ap09.md`. `.venv/bin/python -Bm pytest -q tests/test_ap09.py` prüft die Auswertung ohne Fahrzeug. Die installierte Drive-Firmware 4.3.0 unterstützt den geplanten Modus noch nicht. G2 bleibt offen.

## AP10

`make test-cpp FALL=Ap10Mode` prüft das Betriebsartenmodell ausschließlich auf dem Host. `.venv/bin/python -Bm pytest -q tests/test_ap10.py` prüft die Dateiauswertung. IT-11 trennt Motorausgänge und mechanischen Stillstand. NFA-14 verlangt für jeden Befehl eine eindeutige Wirkung je Motor. Ein doppelt zugeordneter Pinwechsel verhindert die Berechnung des p95. IT-02, IT-03 und IT-06 bilden die bisherigen G3-Kriterien. Für SV-04 werden beide CAN-Pfade, der Dienstbetrieb, die zehn Einzelanfahrten und die bestätigte Rückkehr getrennt erfasst.

Ablauf und Leervorlage liegen in `validation/P-CAN3/ap10.md` und `validation/P-CAN3/pruefprotokoll-ap10.md`. Der Bericht `docs/plan/bericht-ap10.md` nennt auch die noch fehlenden Messungen. Die Befunde der lokalen Beispiele erteilen keine Freigabe.

## AP11

`.venv/bin/python -Bm pytest -q tests/test_ap11.py` prüft das lokale Modell mit einer virtuellen Uhr. `scripts/ap11.py` trennt das Inventar der ROS-Aufnahmen von neun synthetischen Prüfungen für K7 bis K9c. IT-14 prüft alle zehn vorgegebenen Querungen auf der gesamten Wagenbahn. Neun Kopien der ersten Bahn belegen nur eine Variante. Bei jeder Querung zählt auch der kleinste Abstand zwischen zwei Stützstellen.

Der Ablauf und das leere Protokoll liegen unter `validation/P-AD2/`. Der Bericht `docs/plan/bericht-ap11.md` nennt die offenen Referenzszenen, die Vorschläge für FA-31 und FA-32 und die Voraussetzungen für die Radarprüfung. G4 und Z2 bleiben offen.

## Stoppzeiten und Betriebsarten

Der lokale Entwurf AP03 ergaenzt [L1](anforderungsliste-L1.md) und die
Testfaelle T-01, T-05, T-07, IT-08 und IT-11. Im Repository enthaelt
`docs/plan/pruefplan-ap03.md` die Messpunkte, Gegenproben und offenen
Freigaben. Der Ablauf ist fuer die spaetere Pruefung vorgesehen.

| Messung | Beginn | Ende und Grenze |
|---|---|---|
| SIA-01 | positives `/cliff` am Pi | erster Nullbefehl auf `/cmd_vel` in < 50 ms, Bremsweg separat |
| SIA-03 | erstes positives 0x120 auf dem Bus | Sperrentscheidung im Fahrkern ohne ROS in < 20 ms |
| SIA-12 | letzter Kantenframe nach Aktivierung | alle Motor-PWM null in <= 250 ms, auch rueckwaerts und bei Drehung |
| SIA-13 | CAN-Notstopp ohne Pi und Agent | je Steuergeraet Aktoren gesperrt in <= 50 ms |
| SIA-17, NFA-18 | letzter serieller Befehl gesendet, mit und ohne Bestaetigung von `/odom` | PWM null in <= 700 ms, Stillstand in <= 900 ms |
| SIA-17, NFA-18 | letzter CAN-Befehl in CAN_PRIMARY | PWM null in <= 350 ms, Stillstand in <= 550 ms |
| SIA-21 | letzter ROS-Befehl vor dem Gateway | Nullframe in <= 350 ms, PWM null in <= 400 ms, 600 ms bis Stillstand nur Rechenwert |

Die Stillstandszeiten gelten aus 0,2 m/s, der Auslauf ab PWM null darf
200 ms dauern. Beide Raeder beobachten. Taktlage variieren, Uhren abgleichen,
Aufloesung hoechstens 10 ms waehlen und die Messunsicherheit einrechnen.
0x220 meldet den PID-Ausgang vor der Totzone. Der physische Abschaltnachweis
erfordert die PWM-Kanaele. Grobe Abtastung, fehlende Messwerte und
abgebrochene Laeufe bleiben offen. OP-13 und die Fahrfreigabe sind separat
zu pruefen.

## Fahrbefehle im integrierten Pruefaufbau

IT-02 (`rotation_test`), IT-03 (`straight_drive_test`), IT-06 (`nav_square_test`), `docking_test` und `aruco_docking` belegen standardmaessig den Eingang `/dashboard_cmd_vel` der Sicherheitslogik. Jeweils nur ein Werkzeug verwenden. Gleichzeitige Joystick- oder weitere Testbefehle auf diesem Eingang sind nicht unterscheidbar. Ein Nullbefehl beendet die Bewegung und behaelt den manuellen Vorrang. Details zur [Rueckgabe an Nav2](ros2/navigation.md#vorrang-und-rueckgabe-an-nav2).

Im integrierten Aufbau muss `ros2 topic info /cmd_vel --verbose` genau den `cliff_safety_node` als Publisher zeigen. Ein alleiniger Direktversuch oder eine Umleitung an der Sicherheitslogik vorbei zaehlt nicht als IT-18. Motor-, Kinematik- und PID-Einzelversuche sowie T-07 mit eigenem Notfallausgang sind getrennt zu bewerten.

## CAN-Bus Validierung

**IT-08** prüft am Pi mit `python-can` auf SocketCAN den Empfang, die Nutzdatenlänge, die letzte dekodierte Stichprobe und die grobe Rate. Eine ausbleibende ID oder ein Dekodierfehler ergibt FAIL. Schon WARN liefert Rückgabecode 1. Die Funktionsprobe ersetzt weder die direkte Reaktionszeitmessung noch die zyklusgenaue Verlustprüfung.

```bash
python3 amr/scripts/can_validation_test.py --duration 30 --profile 4.3.0/3.4.1
```

`can_results.json` enthält ab `schema_version` 2 neben dem Profil die Rohschritte und SI-Werte von 0x130. In Altdateien entsprechen `ax_mg`, `ay_mg`, `az_mg` den vorzeichenbehafteten Rohschritten. Für `acceleration_x_mps2` zum Beispiel `ax_mg` durch 1000 teilen. `gz_001rads` geteilt durch 100 ergibt `yaw_rate_radps`. Die alte Bezeichnung mg war irreführend.

**T-10** wertet einen vorhandenen Messordner mit `candump.log`, `meta.txt` und `stats_before` sowie `stats_after` als JSON oder Text aus. Das Profil nennt zuerst den Fahrkern und dann die Sensorbasis. Nur bei dokumentierter Ereignisfreiheit wie in K2b folgendes Beispiel verwenden.

```bash
.venv/bin/python -B validation/P-CAN2/s_a_analyse.py "$AMR_K2B" --t10 --profile 4.3.0/3.3.0 --no-events
```

Bei Sofortmeldungen die vollständige, unabhängig belegte Liste mit `--event-log DATEI` angeben. Jede Zeile muss mit Zeitstempel, ID und Nutzdaten einem eindeutigen Frame im selben `candump -L`-Format entsprechen. Ohne Beleg bleibt die Zuordnung für 0x120 und 0x141 offen. 0x150 hat keinen Periodensollwert.

Ausgangspunkt ist der erste Empfang am Pi. Die zwei Heartbeats bestimmen getrennte Senderuhren mit maximal 100 ppm Drift. Ein Sollplatz nimmt höchstens einen Frame innerhalb von ±2 ms an. Fünf aufeinanderfolgende 120-s-Fenster prüfen jeweils höchstens 1 % Verlust (NFA-19). Über 600 s gelten für den CAN-Anteil von G1 strikt unter 0,1 % je ID und kein Zuwachs von `rx_over_errors` oder `bus_error`. Die Streuung der Empfangsabstände (NFA-15, Population) darf 20 % der jeweiligen Nominalperiode erreichen. Die Jitterbewertung steht getrennt im Bericht.

Die Rückgabecodes 0, 1 und 2 stehen für PASS, FAIL und INCOMPLETE des CAN-Anteils im betrachteten Lauf. Über nur 120 s bleibt G1 offen. Ohne `--t10` entsteht eine reine Diagnose. Das Gesamtgate benötigt zusätzlich die Lastprofile und den Nachweis für NFA-21.

## IT-10

Mit `use_can:=True use_sensors:=True` arbeitet die CAN-Brücke passiv. Die fünf Sensorausgänge liegen unter `/can/imu`, `/can/range/front`, `/can/cliff`, `/can/battery` und `/can/battery_shutdown`. Die Standard-Topics gehören dem Sensor-Agenten. Die Brücke abonniert in diesem Modus kein `/servo_cmd` und sendet kein 0x150. Mit `use_sensors:=False` bleibt die bisherige aktive Brücke verfügbar. Beide Modi melden `/can/health`.

Bei Einzelstart für den passiven Vergleich ausdrücklich `--ros-args -p passive:=true` verwenden. `/can/health` liefert bei laufender Brücke alle 500 ms JSON in `std_msgs/String`. `frame_age_ms` enthält für alle zwölf periodischen IDs das Alter seit dem letzten gültigen Empfang auf der monotonen Pi-Uhr. `null` steht für noch nie empfangen. `heartbeat` kennzeichnet Fahrkern und Sensorbasis getrennt mit WAITING, OK oder ECU_LOST. Drei Perioden ohne gültige Meldung sind eine vorläufige Diagnosegrenze. Die Veröffentlichung kann durch Timer und Auslastung später eintreffen.

`bus_state` beschreibt die beobachteten SocketCAN-Fehler. `NO_ERROR_OBSERVED` beweist keine Fehlerfreiheit. `BUS_OFF` bleibt bis zur Neustartmeldung sichtbar. `error_frames`, `last_error_mask`, `last_error_age_ms`, `queue_drops`, `reader_failed` und `error_filter` machen fehlende oder eingeschränkte Evidenz sichtbar. Der Zustand UNKNOWN erfordert eine Prüfung des Empfangspfads.

### Getrennte Aufzeichnungen auswerten

Die Pflichtliste wird vor der Aufnahme gewählt. Das Offline-Programm benötigt zwei getrennte UTF-8-Dateien mit einem JSON-Objekt pro Signal und Zeile. Beispiel für eine Entfernung, zunächst die Referenz und darunter der CAN-Eingang. Jede Zeile gehört in ihre eigene Datei.

```json
{"run_id":"stand-01","boot_id":"sensor-01","clock_id":"pi-monotonic","source_cycle":17,"signal":"range_front","path":"reference","received_at_us":80000,"value":0.5}
```

```json
{"run_id":"stand-01","boot_id":"sensor-01","clock_id":"pi-monotonic","source_cycle":17,"signal":"range_front","path":"can","received_at_us":100000,"value":0.5}
```

```bash
.venv/bin/python -B amr/scripts/can_shadow_test.py reference.jsonl can.jsonl --signals range_front accel_x accel_y accel_z gyro_z cliff_detected
```

Der Aufruf ist ein Beispiel für eine Teilprüfung. Ein einzelnes Paar reicht nicht aus. Mit `--help` alle unterstützten Signalnamen anzeigen. Die Namen folgen der DBC. `value` enthält die dekodierte physikalische Größe in SI-Einheiten, PWM in Zählschritten, Zustände als 0 oder 1. Für `heading` und `odom_theta` auf dem Referenzpfad ein Objekt wie `{"source_rad":0.0,"quaternion_xyzw":[0,0,0,1]}` übergeben. Am CAN-Eingang steht der Winkel in rad.

| Messpunkt | Schlüssel im optionalen Messbuild | Referenz |
|---|---|---|
| 0x110 | Laufende Nummer der abgeschlossenen Entfernungsmessung | `Range.range` |
| 0x120 | Sensorschritt mit der Kantenprobe | `/cliff` |
| 0x130, 0x131 | Erfassungszeit der IMU in ms | `Imu.linear_acceleration`, `angular_velocity.z` und Quellwinkel vor der Quaternionbildung |
| 0x140, 0x141 | Zeit der zugrunde liegenden frischen Batterieprobe in ms | `BatteryState.voltage`, `current`, `/battery_shutdown`. Leistung fehlt im ROS-Standardtopic. |
| 0x200, 0x201 | Regelzyklus des Odometriezustands | `Odometry.pose.pose.position`, Quellwinkel und `twist.twist.linear.x` |

Der optionale Build mit `AMR_IT10_TRACE` hält pro ECU und Pfad die letzten 256 **Sendeversuche** im RAM. Die Schlüssel stammen direkt aus dem gemeinsamen Messwert. Nur bei angehaltenen Tasks auslesen. `sequence` erkennt überschriebenen Inhalt. Null ist kein gültiger Quellzyklus. Der Schlüssel darf erst nach unabhängig belegter Zuordnung zum tatsächlich empfangenen Wert in eine Auswertung eingehen. Bei verlorenem Versuch, Überlauf, Reset, mehrdeutiger Wiederholung oder fehlender Bindung bleibt die Zuordnung offen. Die normale Firmware ändert weder CAN-Layout noch ROS-Nachrichten. Ein alter Bag ohne Schlüssel, die Reihenfolge der Frames oder der nächstgelegene Zeitstempel allein reichen nicht aus.

`received_at_us` bezeichnet auf beiden Pfaden den Eingang auf derselben monotonen Pi-Uhr vor der Auswertung. Die Referenz wird am ROS-Eingang erfasst, CAN beim Lesen vom Socket. Die vom CAN-Knoten publizierte IMU kann eine ältere Orientierung enthalten. 0x131 daher am eigenen Originalframe prüfen. Beim Wechsel der ECU oder einem Neustart `boot_id` wechseln. Unabhängige Läufe getrennt auswerten.

### Lokale Kriterien

- Jeder Schlüssel wird höchstens einmal verwendet. Bei mehrfach belegten Schlüsseln werden sämtliche betroffenen Zeilen verworfen. Fehlende Gegenstücke je Richtung und die Zuordnungsquote bezogen auf die Vereinigung der Schlüssel bleiben sichtbar. Unterschiedliche Raten können zu berechtigten Lücken führen. Ohne vollständige Pflichtzuordnung bleibt das lokale Urteil offen.
- Mindestens 20 zeitlich verwendbare Paare je Signal als lokale Arbeitsregel. Median der absoluten Differenzen höchstens 25 ms und p95 höchstens 60 ms, empirischer Rang aufgerundet. Verzögerungen über 60 ms bleiben in der Zeitstatistik und werden getrennt aus der Werteprüfung ausgeschlossen. Batterie mit 2 Hz und Batteriesperre mit 1 Hz plus Ereignissen werden eigenständig bewertet. Auch eine Sofortmeldung braucht eine eindeutige Referenz.
- Direkte Werte und Zustände verlangen Gleichheit, quantisierte Werte erlauben eine Stufe. Die Rückrechnung aus einer normierten Orientierung wird mit Winkelumlauf und lokal 10⁻⁶ rad Toleranz geprüft. Der direkte Quellwinkel bleibt Voraussetzung. Für Leistung, Raddrehzahlen und Stellgrößen ohne Referenz keinen Nullfehler eintragen.
- Prozesscode 0 meldet PASS für den ausgewählten Signalsatz, 1 einen belegten Fehler, 2 unvollständige oder ungeeignete Daten. Kein Ergebnis erteilt eine Fahrfreigabe. Die Fahrzeugabnahme bleibt offen.

## Sensor-Validierung (Ultraschall + Cliff)

`amr/scripts/sensor_test.py` — ROS2-Knoten, subscribt `/range/front` und `/cliff`.

```bash
ros2 run my_bot sensor_test
```

8 Tests: US-Konnektivitaet (>= 7 Hz), statische Messung (< 5% Fehler, interaktiv), Bereichstest (min/max/fov), Wiederholgenauigkeit (Std < 15 mm), Cliff-Konnektivitaet (>= 15 Hz), Cliff-Boden (0 Fehlalarme), Cliff-Erkennung (interaktiv), Temperaturkorrektur (optional). Ergebnis: `sensor_results.json`.

**Hinweis:** Der Test abonniert `/cliff` mit Best-Effort-QoS; der Sensor-Knoten publiziert Reliable. Cliff-Sensor (MH-B) erkennt dunkle/matte Oberflaechen schlecht — weisses Papier als Boden-Ersatz beim Test auf dem Tisch verwenden.

## Validierungsskripte (Entry-Points aus setup.py)

Alle Skripte werden im Docker-Container ausgefuehrt:

```bash
cd ~/amr-autonomy-lab/amr/docker
./run.sh ros2 run my_bot <skriptname>
```

| Entry-Point | Zweck |
|---|---|
| `motor_test` | Einzelmotoransteuerung, PWM-Rampen und Richtungspruefung |
| `encoder_test` | Encoder-Tick-Zaehlung, CPR-Kalibrierung und Richtungserkennung |
| `pid_tuning` | Interaktives PID-Tuning mit Live-Sollwert/Istwert-Vergleich |
| `kinematic_test` | Differentialkinematik-Pruefung (Geradeaus, Drehung, Bogen) |
| `straight_drive_test` | Geradeausfahrt-Genauigkeit mit IMU-Korrektur |
| `rotation_test` | 360-Grad-Drehung, Winkelgenauigkeit (Open-Loop und Closed-Loop) |
| `imu_test` | IMU-Konnektivitaet, Gyro-Drift und Bias-Messung |
| `rplidar_test` | RPLidar-Rate, Aufloesung, Noise und Scan-Qualitaet |
| `slam_validation` | SLAM-Genauigkeit: Odom-Drift vs. SLAM-korrigierte Pose |
| `nav_test` | IT-05 · Nav2-Zielanfahrt in `map` |
| `nav_square_test` | IT-06 · Vektorfahrt über `/dashboard_cmd_vel`, Auswertung in `odom` |
| `docking_test` | IT-07 · Andockquote und größter absoluter Versatz |
| `dashboard_latency_test` | IT-09 · Befehlslatenz und vier weitere Dashboard-Prüfungen |
| `sensor_test` | Ultraschall- und Cliff-Validierung (siehe oben) |
| `cliff_latency_test` | Kantenstopp: Latenz auf dem Pi 5 von `/cliff` bis zum Nullbefehl auf `/cmd_vel`, Bremsweg aus `/odom` |
| `can_validation_test` | CAN-Bus Frame-Raten und Plausibilitaet (Standalone) |
| `serial_latency_logger` | Messung der seriellen Latenz (USB-CDC) |
| `aruco_docking` | ArUco-Marker-basiertes Docking |
| `validation_report` | Aggregiert JSON-Ergebnisse aller Validierungsskripte zu einem Gesamtbericht (Standalone-Skript, kein ROS2-Entry-Point) |

### Ergebnisformat

Jedes Validierungsskript erzeugt eine JSON-Datei (`<name>_results.json`). Der `validation_report` aggregiert alle Einzelergebnisse:

```bash
python3 amr/scripts/validation_report.py
```

Für IT-05, IT-06, IT-07 und IT-09 gilt das jeweilige Gesamturteil des Prüfprogramms. Nur ein vollständiges PASS liefert Prozesscode 0. Der Sammelbericht übernimmt die Urteile aus dem als Argument angegebenen Ergebnisordner und speichert dort die Markdown-Datei. Er liefert Code 1, solange ein Kriterium offen oder durchgefallen ist. Bei alten Dateien ohne Vollständigkeitsbeleg oder abgebrochenen Messungen bleibt der Nachweis ausstehend. Für jede Messreihe einen eigenen Ergebnisordner verwenden.

## SLAM-Validierung (Phase 3)

`amr/scripts/slam_validation.py` — ROS2-Knoten, berechnet den Absolute Trajectory Error (ATE) zwischen SLAM-korrigierter Pose und reiner Odometrie.

```bash
./run.sh bash -c "cd /amr_scripts && python3 slam_validation.py --live --duration 180 --output /ros2_ws/build/my_bot/my_bot/"
```

Akzeptanzkriterien:
- ATE (RMSE) < 0.20 m
- TF-Rate map->odom >= 1.5 Hz
- TF-Rate odom->base_link >= 15 Hz

Testanleitung: `planung/testanleitung_phase3.md`, Messprotokoll: `planung/messprotokoll_phase3.md`.

## Navigationstest (Phase 4)

Test 4.1 trennt die Vektorfahrt, das Speichern der Karte und die anschließende Nav2-Zielanfahrt. Für beide Fahrverfahren gilt FA-03 je Ziel. Alle vier Ziele müssen in der geplanten Reihenfolge vorliegen. Position und Betrag der kürzesten Gierabweichung müssen gleichzeitig höchstens 0,03 m und 0,05 rad betragen.

### IT-06 · Quadratfahrt (Test 4.1, Schritt 1)

`amr/scripts/nav_square_test.py` fährt ein Quadrat von 1 m × 1 m über `/dashboard_cmd_vel`. Die Sicherheitslogik entscheidet über die Ausgabe auf `/cmd_vel`. Die Bewertung nutzt die Pose in `odom` nach der Fahrt zum Ziel und vor der folgenden Drehung. Karte und IMU unterstützen die Regelung.

```bash
./run.sh ros2 run my_bot nav_square_test
```

`nav_square_results.json` enthält die Messpunkte jedes Abschnitts und das Urteil.

### IT-05 · Nav2-Zielanfahrt (Test 4.1, Schritt 3)

`amr/scripts/nav_test.py` sendet die Ziele über die Nav2-Aktion `NavigateToPose`. Nav2 muss jedes Ziel als erreicht bestätigen. Je Ziel gehen drei gültige TF-Abfragen in `map` in die Auswertung ein. Der Winkelmittelwert berücksichtigt den Übergang bei ±π.

```bash
./run.sh ros2 run my_bot nav_test
```

`nav_results.json` und `nav_test_report.md` enthalten dasselbe Urteil. Die Messungen in P4, Test 4.1, Schritt 3 vom 15.03.2026 gehören zu IT-05. Für IT-06 fehlen die Einzelwerte aus Schritt 1.

## IT-07 · Andocken (Phase 4, Test 4.2)

`amr/scripts/docking_test.py` plant standardmäßig zehn interaktive Versuche oder drei im Automatikmodus. Eine Kurzserie belegt nur ihren eigenen Umfang.

```bash
./run.sh ros2 run my_bot docking_test
```

Parameter:

| Parameter | Wert |
|---|---|
| Docking-Distanz | 0,30 m (Ultraschall-basiert) |
| Approach-Geschwindigkeit | 0,08 m/s |
| Marker | ArUco DICT_4X4_50, ID 0, 10 cm |
| Dreifach-Bedingung | Ultraschall <= 0,30 m UND Marker sichtbar UND Versatz <= 5 cm |
| Fehlausrichtungs-Recovery | 1,5 s Rueckwaertsfahrt + Neuausrichtung per Markersuche |
| Timeout pro Versuch | 60 s |

Die 5 cm gehören zur Erkennung des Zustands `DOCKED`. Für FA-16 gelten mindestens 80 % Erfolg bezogen auf alle geplanten Versuche und **unter 2 cm absoluter Versatz je erfolgreicher Fahrt**. Ein einziger Betrag ab 2 cm verhindert das Bestehen. Ein Timeout zählt als Fehlschlag. Fehlende Versuche oder fehlende Versatzwerte bei Erfolg machen die Serie unvollständig. `docking_results.json` enthält die Einzelwerte, den größten Betrag und den Mittelwert der Beträge zur Diagnose.

Testanleitung: `planung/testanleitung_phase4.md`, Messprotokoll: `planung/messprotokoll_phase4.md`.

## IT-09 · Befehlslatenz (Phase 5, Test 5.1)

`dashboard_latency_test` misst vom WebSocket-Versand bis zum Empfang auf `/cmd_vel`. Im isolierten Lauf mit genau einer Steuerquelle kennzeichnet ein eindeutiger Geschwindigkeitswert jeden der standardmäßig 100 Befehle. Für FA-13 verlangt OP-12 seit dem 28.12.2026 die eindeutige Zuordnung aller 100 Befehle und ein ungerundetes Maximum **unter 300 ms**. Mittelwert und p95 dienen der Diagnose.

Ab 500 ms zählt eine Antwort als verspätet. Fehlende und verspätete Antworten zählen als Zeitüberschreitungen. Doppelte und fremde Bewegungsbefehle werden gesondert ausgewiesen. Nur alle fünf bestandenen Teiltests ergeben ein positives Gesamturteil in `dashboard_results.json`. Eine lokale Messung ersetzt weder WLAN- noch Lastversuche.

## Testanleitungen (Uebersicht)

| Phase | Funktionsbereich | Testanleitung | Messprotokoll |
|---|---|---|---|
| 1+2 | Fahrkern + Sensor- und Sicherheitsbasis | `planung/testanleitung_phase1_phase2.md` | `planung/messprotokoll_phase1_phase2.md` |
| 3 | Lokalisierung und Kartierung | `planung/testanleitung_phase3.md` | `planung/messprotokoll_phase3.md` |
| 4 | Navigation | `planung/testanleitung_phase4.md` | `planung/messprotokoll_phase4.md` |
| 5 | Bedien- und Leitstandsebene | `planung/testanleitung_phase5.md` | `planung/messprotokoll_phase5.md` |

## Regel

Messkriterien vor Bewertung nennen: Messgroesse -> Kriterium -> Schluss -> Konsequenz.
