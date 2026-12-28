# AP08 · Messablauf für K3 und G1

[Arbeitsauftrag](../../docs/plan/arbeitsplan-korrekturen.md#ap08) · [Prüfplan](../../docs/plan/pruefplan-ap08.md) · [Protokoll zum Ausfüllen](pruefprotokoll.md) · [Lokaler Bericht](../../docs/plan/bericht-ap08.md)

**Stand 28.12.2026 · lokal vorbereitet.** Die Werkzeuge senden keine Fahr- oder Stellbefehle. Der Versuch prüft die Übertragung und Reaktion auf dem Weg vom Sensor zur Fahrfunktion. Im Mittelpunkt steht autonomes Fahren im Raum nach Winner (2024). Die KLT-Aufgabe ist das Intralogistikbeispiel, die Station ohne Ladefunktion dient ausschließlich der Andockuntersuchung. Beides wird für AP08 nicht benötigt.

## 1. Probelauf auf dem Mac

Im Stammverzeichnis des Repositorys mit der vorhandenen Python-Umgebung ausführen. Die folgenden Befehle brauchen weder ROS noch Fahrzeug. Die erzeugten Dateien bleiben außerhalb des Repositorys.

```bash
work_dir="$(mktemp -d)"
.venv/bin/python -Bm pytest -q tests/test_ap08.py
.venv/bin/python -B scripts/ap08.py sample "$work_dir/kurz"
.venv/bin/python -B scripts/ap08_record.py import "$work_dir/kopie.jsonl" < "$work_dir/kurz/direct.jsonl"
.venv/bin/python -B scripts/ap08.py demo "$work_dir/demo" > "$work_dir/demo.md"
.venv/bin/python -B scripts/ap08.py check "$work_dir/demo" --json > "$work_dir/demo.json"
cat "$work_dir/demo.md"
```

`sample` schreibt sechs kurze Spuren mit 39 JSON-Zeilen. Damit lassen sich Feldnamen, Import und Zuordnung prüfen. Ein eigener Sekundenabschnitt mit zehn Servoempfängen und drei Quellzyklen reicht für keinen Abnahmelauf. Das Muster hat kein Laufblatt.

Der [Generator](../../scripts/ap08_demo.py) erzeugt das vollständige Format mit künstlichen Werten, leeren CAN-Nutzdaten und Binärplatzhaltern. Die Prüfungen der Nutzwerte verwenden eigene IT-10-Spuren. `demo` ist ein Werkzeugtest. Für echte Daten mit `init` beginnen. Nie Demodaten umetikettieren.

## 2. Aufbau und Messbereitschaft

Die folgenden Versuche gehören zur Wiederaufnahme von K3. Beim passiven CAN-Vergleich bleiben die Räder frei. Für die **Standprüfung BA-04 (T-05)** bleibt der Roboter zehn Minuten mit Bodenkontakt stehen. Die **Fahrversuche J5** brauchen eine eigene Freigabe. Die [Gesamtprüfung](../../docs/plan/gesamtpruefung-ap00-ap11.md) nennt die noch fehlenden Messbelege.

| Messstelle | [Vorhandener Aufbau](../../docs/reference/hardware-software.md) | Was vor dem Lauf geklärt sein muss |
|---|---|---|
| Pi 5, 8 GB | SBC-CAN01, MCP2515, `can0`, `mcp251x`, klassisches CAN mit 1 Mbit/s | Tatsächliche Bitzeit, Treiber, Kernel, Image und Sendeplan ablesen. [D-01](../../docs/plan/phasenplan-v2.md#d01) behält diesen Controller bei. |
| XIAO ESP32-S3 Nr. 1 | Drive 4.3.0, TWAI, SN65HVD230, Cytron MDD3A, zwei Antriebe | Messpunkt der Sperrentscheidung beider Antriebe, PWM und gemeinsame Zeitbasis für IT-08 am Prüfstand verfügbar? |
| XIAO ESP32-S3 Nr. 2 | Sensor 3.4.1, TWAI, SN65HVD230, MH-B/YL-63, HC-SR04, MPU6050, INA260 | Montage, Untergrund, Quellmarken und unabhängige Referenz der Leistung erfassen. |
| Servos | PCA9685 mit zwei MG996R an eigener 6-V-Versorgung | Zeit und Sollwerte beim Eintritt in `servo_cmd_callback` am zweiten XIAO erfassen. Die spätere Bewegung ist ein anderer Messpunkt. |
| Umfeld und Rechenlast | RPLIDAR A1, IMX296, Hailo-8L, YOLOv8 | Stack und Lastquellen je Profil zeitgleich protokollieren. Aktive Verarbeitung belegen, etwa mit Framezählern und Zeitmarken. |

**Messlücken vorab erkennen.** Der vorhandene Stand belegt keinen extern sichtbaren Sperrmarker. Die [Servo-Rückruffunktion](../../amr/mcu_firmware/sensor_node/src/main.cpp) stellt keine lückenlose Liste der Empfangszeiten bereit. Der optionale Trace aus [AP07](../../docs/plan/bericht-ap07.md) hält nur die letzten 256 Sendeversuche je Pfad. Vor der Abnahme sind passende unabhängige Messpunkte und ein nachvollziehbarer Export nötig. Fehlt ein Kanal, bleiben die betroffenen Prüfungen offen. Ein unvollständiger Lauf kann trotzdem ausgewertet werden.

### Energieversorgung je Lauf

Der Betreiber kann den AMR zwischen Versuchen vom Labornetzteil auf den Akku umstellen und umgekehrt. Bei Quellenwechsel neuen Lauf anlegen. Ein Umschalten unter Last wurde nicht untersucht.

- **Labornetzteil mit langen Leitungen** für Entwicklung, Prüfstand und nach Freigabe für J5 auch kabelgebundene Fahrversuche. `power_source=bench_supply`, bei abgeklemmtem Akku `battery_disconnected=true`, einfache Leitungslänge in `cable_length_m`. OP-13 gilt hier nur für den separaten Akkubetrieb. Kabelführung, Spannungsverlauf und eventuelle Strombegrenzung festhalten. Beeinflusst die Leitung die Fahrt durch Zug oder Berührung, Versuch markieren und für die Fahrgenauigkeit wiederholen.
- **Akku** mit `power_source=battery` und `battery_disconnected=false` kennzeichnen. Spannung und Strom liefert der INA260. Die [Dashboard-Bridge](../../amr/scripts/dashboard_bridge.py) schätzt den Ladezustand über `ocv_to_soc`. Restlaufzeit und Ladezustand sind Schätzungen. Am Netzteil ist die Prozentanzeige für den abgetrennten Akku bedeutungslos. Es ist kein BMS verbaut. [OP-13](../../docs/anforderungsliste-L1.md#op-13-system-shutdown-und-lasttrennung-bei-unterspannung-fehlen) und SIA-09 bleiben beim Akku unabhängig von der Anzeige offen.
- **Optionale Diagnose** über `battery.jsonl` mit den unveränderten ROS-Werten in V und A. Für den Spannungsabfall eine zusätzliche `power.jsonl` aus zeitgleichen Messpaaren führen. Pro Zeile `t_us`, `supply_voltage_v`, `vehicle_voltage_v`, `supply_current_a`. Messorte angeben und feststellen, ob der INA260 im versorgten Strompfad liegt. Ein einzelner Sensor liefert keine Differenz zwischen Kabelanfang und Kabelende. Die Auswertung nennt Minimum, maximale paarweise Differenz und Spitzenstrom ohne neue Abnahmeschwelle.

## 3. Einen neuen Lauf anlegen

```bash
work_dir="$(mktemp -d)"
run_dir="$work_dir/messung"
.venv/bin/python -B scripts/ap08.py init "$run_dir"
cp validation/AP08/pruefprotokoll.md "$work_dir/protokoll.md"
```

Das [Hauptskript](../../scripts/ap08.py) erfasst Git, lokale Differenz, Betriebssystem, Python, DBC und Werkzeugprüfsummen. Der Mac-Stand allein identifiziert das Fahrzeug nicht. Für die spätere Messung die Stände auf Pi und Mac abgleichen und das Feld `software` unverändert lassen. `init` vergibt eine neue `run_id`. Vor jedem Versionswechsel die [Rückkehr zur Referenz](../../docs/plan/bericht-ap08.md#schritt-2) klären und danach neu initialisieren. Bei `dirty=true` die Ausgabe von `git diff --binary HEAD` als `local.patch` beilegen. Unversionierte Quellen unter `amr`, `hardware/can-bus` oder `scripts` vor dem Lauf klären und den Stand neu erfassen. Private Rohdaten und Binärdateien geschützt und außerhalb von Git ablegen. Keine Schlüssel oder Sitzungstoken in den Aufnahmen speichern.

In `run.json` ergänzen und mit den Originalbelegen abgleichen.

| Felder | Inhalt |
|---|---|
| `run_id`, `operator`, `date`, `platform` | Eindeutige Kennung, Prüfer, Datum `JJJJ-MM-TT`, Systemstand und Aufbau |
| `hardware`, `hardware_verified`, `controller`, `driver`, `bit_timing` | Vorgabe mit dem Bestand vergleichen. Erst danach bestätigen. Vollständigen Wert aus `meta.txt` übernehmen. |
| `installation.pi_commit`, `pi_diff_sha256`, `dbc_sha256` | Alle drei unter `installation` am Ziel ablesen und mit `software.commit`, `diff_sha256` und dem DBC-Hash der Werkzeuge abgleichen. Auch bei leerem Patch den SHA-256 der leeren Datei verwenden. |
| `installation.image_ref`, `installation.start_arguments`, `image_sha256` | Tatsächliche Image-Referenz, Startargumente und volle Image-ID als 64 kleine Hexziffern ohne Präfix. Die ID steht auf der obersten Ebene. |
| `firmware_profile`, `installation.drive`, `installation.sensor` | Ziel `4.3.0/3.4.1`. Je Knoten `commit` (40 Hexziffern), `trace_enabled` (boolesch), `sha256` und `flash_log_sha256`. Originale `drive.bin`, `sensor.bin`, `drive.flash.log`, `sensor.flash.log` beilegen. Inhalt der Flashprotokolle gegen Hardware und Builds prüfen. |
| `clock_alignment`, `ground_surface`, `stationary`, `owner` | Uhrabgleich und Unsicherheit, Oberfläche, Stillstand, pseudonymisierte steuernde Sitzung |
| `scope_confirmed`, `deadline_us` | Erst nach Bestätigung von Signalumfang und Meldefrist eintragen. 3 000 000 µs sind der bisherige Vorschlag. |
| `overlap_probe_sha256`, `overlap_us` | Unabhängige Vorprobe archivieren und hashen. Anschließend Grenze begründen und vor den Hauptläufen festlegen. Bis dahin bleibt sie leer. |
| `events.A1`, `events.A2` | `none` nur bei belegter Ereignisfreiheit, `marked` mit separater `events.log` je Profil. Sonst offen lassen. |

## 4. Passive Aufnahme und Datenformat

[ap08_record.py](../../scripts/ap08_record.py) benötigt nur im Modus `ros` ein bereits vorhandenes ROS-2-System. Die folgenden Beispiele sind für eine spätere Aufnahme im vorbereiteten Jazzy-System. `run_dir` ist dort der lokale Aufnahmeordner. `uncertainty_us` ist die vorher bestimmte Gesamtunsicherheit der Zeitdifferenz. Der Beobachter wartet zwei Sekunden auf die Knotensuche. Pro Aufruf eine neue Datei wählen.

```bash
python3 scripts/ap08_record.py ros "$run_dir/ground.jsonl" --condition ground --duration-s 600 --uncertainty-us "$uncertainty_us"
python3 scripts/ap08_record.py ros "$run_dir/battery.jsonl" --condition battery --duration-s 600 --uncertainty-us "$uncertainty_us"
```

**Getrennte Vorprobe auf dem Bock.** Für eine Reflexionsprobe am vorderen IR-Sensor eine eigene Datei mit `--condition raised` wählen. Im gesicherten Stand die Lage der Reflexionsfläche, jeden Wechsel und die Rückkehr mit Zeitbezug festhalten. `raised` erfasst wie `ground` die Topics `/cliff`, `/odom` und `/cmd_vel`. Ein aufgebockter AMR kann bei einer nahen Karte `false` melden. Ein erwartetes `true` setzt eine geeignete freie Sicht ohne reflektierenden Hintergrund voraus. Die Vorprobe bleibt auch nach 600 s vom Bodenlauf T-05 und vom aktiven Stoppversuch T-07 getrennt.

Die Aufrufe zeigen **einzelne** Beobachter. Für zeitgleiche Spuren getrennte Prozesse im selben Zeitfenster vorsehen. `edge`, `priority` und `health` entsprechend mit eigener Beobachtungsdauer erfassen. Der Beobachter gibt keine Befehle aus und verursacht keine Ausfälle. Ein vollständiges Zeitfenster ohne eingegangene Daten belegt keine Funktion.

JSONL bedeutet ein JSON-Objekt pro Zeile. `start` markiert `t_us=0` mit monotoner Uhr und `start_ns`. Jede weitere Zeile trägt eine Empfangszeit `t_us` relativ zu diesem Start. `end` trägt die Dauer und `complete`. Abbruch und Rücksprung der Uhr sind unzulässig. Zeitmarken anderer Geräte vorher mit belegtem Abgleich auf dieselbe Achse übertragen. Für externe Spuren das Original samt Zuordnung behalten. Beispiel für eine bereits aufbereitete Analysatorspur auf dem Mac aus einem unabhängigen Exportordner `export_dir`.

```bash
.venv/bin/python -B scripts/ap08_record.py import "$run_dir/direct.jsonl" < "$export_dir/direct.jsonl"
```

`import` prüft die JSON-Zeilen und legt die Zieldatei exklusiv an. Die fachliche Prüfung folgt mit `check`.

<a id="zeitluecken"></a>

### Zeitlücken am Mac untersuchen

[ap08_gaps.py](../../scripts/ap08_gaps.py) liest eine vollständige `raised`- oder `ground`-Datei ohne ROS. `run_dir` bezeichnet den privaten Ordner der gesicherten Originale. Für die [Vorprobe aus Schritt 4](../../docs/plan/bericht-ap08.md#zeitluecken) je Fenster einen eigenen Bericht außerhalb der Sicherung erzeugen.

```bash
out_dir="$(mktemp -d)"
for name in card return switch; do
    .venv/bin/python -B scripts/ap08_gaps.py "$run_dir/$name.jsonl" > "$out_dir/$name.json"
done
.venv/bin/python -B scripts/ap08_gaps.py "$run_dir/card.jsonl" \
    --same-clock-peer "$run_dir/return.jsonl" > "$out_dir/overlap.json"
.venv/bin/python -Bm pytest -q tests/test_ap08_gaps.py
```

- `sha256` bezieht sich auf die gelesenen Bytes. `cliff` und `odom` zählen Empfangsabstände über 100 ms einschließlich der Ränder. `odom_inside` zählt Odometriewerte strikt innerhalb einer Kantenlücke. `both_silent` zählt entsprechend lange Pausen ohne einen der beiden Kanäle.
- `odometry` vergleicht Differenzen der Quellstempel in ns mit Empfangsabständen in µs. `same_pair` und `next_pair` prüfen das gleiche bzw. direkt folgende Paar unabhängig. `events` erfasst lange Empfangsabstände mit höchstens 100 ms Quellabstand und vorhandenem Folgepaar. `median_delta_ns` ist der Median von Empfangs- minus Quellabstand im ersten Paar. `max_abs_two_pair_delta_ns` gibt die größte absolute Abweichung über beide Paare an.
- `--same-clock-peer` setzt dieselbe Quelle und dieselbe monotone Uhr im selben Pi-Boot voraus. Vorher anhand des Laufprotokolls bestätigen. `comparison.pairs` enthält nur identische Quellstempel innerhalb der Überlappung. `delta_ns` ist die erste Empfangszeit minus die zweite. `first_only` und `second_only` zeigen einseitige Stempel zwischen dem ersten und letzten gemeinsamen Stempel. A und B sind vergleichbar. C bleibt separat.

Ein erfolgreicher Aufruf liefert eine Diagnose. Für T-05 gilt weiter die unveränderte Prüfung des Bodenlaufs.

## 5. K3 getrennt prüfen

| Reihenfolge | Durchführung und Eingabe | Urteil |
|---|---|---|
| 1 · Standprüfung BA-04 (T-05) | `ground.jsonl` mit Bodenkontakt im Stand 600 s. Sensorlage, Oberfläche, Beleuchtung und beobachteten Stillstand protokollieren. | 0 Fehlalarme, keine Bewegungsvorgabe und durchgehend ruhende Radodometrie. Zustand ohne Kontakt und Rückkehr getrennt prüfen. |
| 2 · T-07 | `edge.jsonl` mit freiem Zustand, wirksamer Vorgabe, genau einer positiven Flanke und Rückkehr. Zustand ohne Bodenkontakt separat am gesicherten Aufbau prüfen. | Erster vollständiger Nullbefehl auf `/cmd_vel` nach `/cliff` unter 50 ms. Kein erneuter Fahrtbefehl bei anstehender Kante. Bremsweg separat nach Freigabe für J5. |
| 3 · IT-08 | `direct.jsonl` je Versuch eine Zeile nach dem Format unten. Analysatordaten beilegen. | Ende des ersten positiven `0x120` bis zur Sperrentscheidung beider Antriebe unter 20 ms ohne ROS. |
| 4 · IT-10 | `reference.jsonl` und `can.jsonl` nach [AP07](../../docs/validation.md#it-10) mit derselben Laufkennung, Bootkennung und Quellzyklus je Signal. | Elf Sensorwerte einschließlich INA260-Leistung. Lokal mindestens 20 Paare je Signal. Median ≤ 25 ms und p95 ≤ 60 ms, Werte nach AP07. Keine Zuordnung allein nach Ankunft oder Wert. |
| 5 · SA-15, SIA-18 | `health.jsonl` über `/can/health` und getrennte `markers.jsonl` aus unabhängiger Beobachtung. Nach stabiler Initialisierung alle Ausfälle und Rückkehr dokumentieren. | Zwölf Empfangsalter, Buszustand, mindestens 1 Hz, Frist ab externer Markierung. |
| 6 · IT-18 | `priority.jsonl` je Betriebsart. Beide Eingangsreihenfolgen prüfen. Vor jeder der 100 Flanken frische unterschiedliche Vorgaben von Joystick und Nav2 sowie wirksame manuelle Ausgabe. Beide Quellen auch während der Sperre beobachten. Danach Kante zurücknehmen. | Nur `cliff_safety_node` auf `/cmd_vel`, 100/100 manuell vor Nav2 und sicherer Nullausgang bei Kante. Graphabfragen alle 0,5 s sind Stichproben. Startkonfiguration und Publisher zusätzlich durchsehen. |

**T-05.** Im Zeitfenster von 0 bis unter 600 s erfasst der Beobachter `/cliff`, `/cmd_vel` und die encoderbasierte `/odom` des Fahrkerns. Die lokale Regel verlangt bei `kind=odom` jeweils null für `velocity_x_mps` und `yaw_rate_radps`. Für Kantenmeldungen und Odometrie sind beim Empfang höchstens 100 ms Abstand einschließlich der Fensterränder zulässig. Die positiven Quellzeiten `stamp_ns` der Odometrie müssen separat streng steigen, ebenfalls mit höchstens 100 ms Abstand. Eine fehlende oder ausschließlich null meldende Befehlsspur allein lässt den Stillstand offen. Boden und Stillstand im Laufblatt bestätigen.

**IT-18.** Joystick und Nav2 müssen verschiedene wirksame Vorgaben liefern. Vor der Kante muss nach beiden Eingängen die manuelle Vorgabe am Ausgang erscheinen oder die [Unterdrückung von Nav2](../../docs/plan/bericht-ap02.md#d10) beobachtbar sein. Bei einer früheren manuellen Ausgabe prüft der Beobachter die Folge bis zum ersten Nullbefehl nach der Kante. Beide Ausgaben müssen vom selben sichtbaren Endpunkt stammen (`publisher_gid`, 16 Byte als Hexwert) und unmittelbar aufeinanderfolgende positive Sendenummern (`publication_seq`) tragen. Der Beobachter erfasst dazu `publisher_names` je Ausgabe. Bei fehlendem Zähler, einer Lücke oder zeitlicher Mehrdeutigkeit innerhalb von `uncertainty_us` bleibt dieser Fall offen. Eine falsche Ausgabe führt zu FAIL.

Der Beobachter verwendet das ROS-Sensordatenprofil. Ausbleibende Nachrichten allein belegen keine Unterdrückung. Für die spätere Abnahme die Startkonfiguration und die Zuordnung der Odometrie zum Fahrkern prüfen. [Lokale Gegenproben und Grenzen](../../docs/plan/bericht-ap08.md#schritt-1)

Für `direct.jsonl` die Werte `trigger=first_positive_0x120_end`, `endpoint=drive_inhibit`, `clock=analyzer`, `ros_active=false`, `enabled_before=true` und `both_inhibited` aus dem Versuch belegen. `sensor_us`, `frame_end_us`, `inhibit_us`, `pwm_left_zero_us` und `pwm_right_zero_us` liegen auf derselben Analysatoruhr. Je Antrieb die Nullstellung beider [PWM-Leitungen](../../amr/mcu_firmware/drive_node/include/config_drive.h) nach der Sperre nachweisen und die Kurven beilegen. Ein gemeinsamer Ersatzwert genügt nicht. Auflösung `resolution_us` höchstens 1 000 µs. `uncertainty_us` berücksichtigt Auflösung, Marker und Dekodierung. Für T-07 und IT-08 muss die obere Schranke unter der Grenze liegen. Ab der Grenze mit der unteren Schranke gilt FAIL. Bei Überschneidung bleibt die Messung offen. `0x220` im 80-ms-Raster ist für IT-08 ungeeignet.

Für `markers.jsonl` je Ereignis `kind=marker`, `t_us` relativ zum Start der Diagnosespur und `lost` als Liste angeben. Reihenfolge `[]`, `["sensor"]`, `[]`, `["drive"]`, `[]`, `["drive","sensor"]`, `[]`. Nach jeder Marke mindestens die bestätigte Frist und eine weitere Diagnose abwarten. Die Marke eines Ausfalls orientiert sich am letzten gültigen Lebenszeichen. Dieselbe Diagnose darf nie Auslöser und Ergebnis sein.

### IT-10 und Servoempfang über längere Zeit erfassen

**Entwurf für den Prüfstand.** Der [AP07-Ring](../../amr/mcu_firmware/common/source_trace.hpp) überschreibt je Pfad ab dem 257. Eintrag den ältesten Wert. Schon die beiden 50-Hz-Frames `0x130` und `0x131` füllen 256 Plätze in 2,56 s. Der vorhandene Puffer darf nur bei gestoppter Aufzeichnung gelesen werden.

1. Je ECU und Pfad zwei getrennte Puffer vorsehen. Der schreibende Task übergibt spätestens nach 128 Einträgen einen abgeschlossenen Block und wechselt auf den freien Puffer. Ein nachrangiger Export liest nur abgeschlossene Blöcke. Bei Rückstau Verlust zählen und den Nachweis offen lassen. Die Regelung darf nicht auf den Export warten.
2. Pro Block Lauf, ECU, Bootkennung, Pfad, erste und letzte Sequenz, Anzahl und Verluste sichern. Unter Last die maximale Belegung und die Exportzeit prüfen. Wiederanlauf, Lücke, Überlauf oder doppelte Zuordnung vor der Zeitstatistik erkennen. Ein solcher Export ist in der aktuellen Firmware noch offen.
3. Je Signal den gemeinsamen Quellzyklus **vor** der Aufteilung markieren. Den Schlüssel `run_id`, `boot_id`, `signal`, `source_cycle` bis zu beiden Empfangsstellen mitführen oder unabhängig eindeutig nachweisen. In `reference.jsonl` und `can.jsonl` zusätzlich `path`, `t_source`, `value`, `clock_id=pi-monotonic` und `received_at_us` speichern. Sendeversuche allein belegen keinen Empfang. Für `heading` die Quellrichtung in rad sichern und für `battery_power` die unabhängige Referenz beilegen. Auch bei 1 Hz müssen mindestens 20 verwendbare Paare vorliegen.
4. Servoempfang separat instrumentieren. Am Eintritt in `servo_cmd_callback` Zeit, Bootkennung, Auftragsschlüssel und beide Winkel erfassen. Der bisherige Callback erhält die Sollwerte ohne eindeutige Auftragsnummer. Den Schlüssel vom Versand bis zum Eingang belegen, bevor 600 s aufgenommen werden. Selbst ein eigener 256er-Ring bei 10 Hz würde nur 25,6 s halten. Zuerst eine kurze Aufnahme mit wiederholten Sollwerten und absichtlich fehlendem Empfang auswerten.

### SA-15 und SIA-18

Auf der gemeinsamen Zeitachse in `markers.jsonl` die extern beobachteten Zustände mit `kind=marker`, `t_us` und `lost` führen. Die Folge für `lost` ist `[]`, `["sensor"]`, `[]`, `["drive"]`, `[]`, `["drive", "sensor"]`, `[]`. Beide ECUs erst einzeln und dann gemeinsam ausfallen lassen, jeweils mit vollständiger Rückkehr. Letzten gültigen Heartbeat und erste Meldung am Pi zusätzlich im Rohlog belegen. [can_health.py](../../amr/scripts/can_health.py) prüft drei ausgebliebene Perioden und publiziert alle 0,5 s. Das ergibt keine zugesicherte Meldefrist von drei Sekunden. `deadline_us` bleibt bis zur Entscheidung leer.

## 6. G1 unter kombinierter Last prüfen

1. **A1** mit Gesamtstack ohne Objekterkennung aufnehmen. **A2** mit demselben Stand und zusätzlicher Objekterkennung, MJPEG mit Overlay, Gemini und Bedienung gleichzeitig. Je 600 s getrennt, ohne Überlappung. Das vorhandene [passive CAN-Skript](../P-CAN2/s_a_vorher.sh) verwendet die Argumente `A1 600 can0` bzw. `A2 600 can0` und schreibt in einen minutenbasierten Ordner neben dem Skript. Vorher sicherstellen, dass dieser Ordner neu ist. Vollständigkeit des Logs kontrollieren, auch wenn der Shell-Aufruf erfolgreich war.
2. Unter `A1/` und `A2/` jeweils `candump.log`, `meta.txt`, `stats_before.txt`, `stats_after.txt` und die zugehörigen JSON-Zähler ablegen. Bei markierten Sofortmeldungen die tatsächlichen Logzeilen in `events.log` übernehmen. In `load.jsonl` für jede Sekunde `second` 0 bis 599 und `epoch_s` ab `meta.start` eintragen. `stack`, `detection`, `mjpeg`, `overlay`, `gemini`, `operator` sind belegte Wahrheitswerte der jeweils aktiven Last. Quellprotokolle der Dienste beilegen.
3. **T-10** je periodischer Kennung < 0,1 % Verlust je Lauf, keine Zunahme von `rx_over_errors` oder `bus_error`. NFA-19 mit ≤ 1 % je 120 s und NFA-15 mit σ ≤ 20 % der Periode getrennt ausweisen. Der kleinste Empfangsabstand am Pi beschreibt die SPI-Empfangsfolge. Für die zeitliche Nähe beider Sender gilt die unabhängige Busmessung unten.
4. **IT-09** während A2 mit `A2/controls.jsonl` und `A2/servo_rx.jsonl`. Die Steuerdatei enthält Heartbeats, `cmd_tx`, `cmd_rx` und `servo_tx`. Nur die zweite Datei enthält `servo_rx`. Beide Köpfe führen `clock_id=pi-monotonic`, `resolution_us` und `uncertainty_us`, die Empfangsspur zusätzlich `boot_id` und `point=servo_cmd_callback`. Rohspuren von WebSocket-Versand, ROS-Empfang und Sensor-ECU samt Zuordnung sichern. Den lokalen Client und WLAN getrennt dokumentieren.
5. **Ausfallversuche** mit derselben Last separat fahren. In `deadman.jsonl` die Fälle `silent`, `viewer` und `disconnect` unter `case` festhalten. `moving_before`, `load_active`, `heartbeat_us` und `command_us` der steuernden Sitzung, bei `viewer` zusätzlich `viewer_us` der Fremdsitzung, erster Nullbefehl `zero_us` und `zero_topic=/cmd_vel`. Vom späteren gültigen Lebenszeichen oder Fahrbefehl des Inhabers bis null jeweils < 500 ms. Fremde Sitzung verlängert die Zeit nicht.

**Gemeinsamer Kopf je Hauptspur.** Für beide A2-Dateien und `A1/bus.jsonl`, `A2/bus.jsonl` beginnt die Datei mit `kind=origin`, `run_id`, `profile` (A1 oder A2), `epoch_s` aus `meta.start` mit Zeitzone und `duration_us=600000000`. Alle Ereignisse liegen bei `0 ≤ t_us < 600000000`. Die Startsekunde ordnet das Fenster zu. Den genauen Uhrabgleich separat belegen.

**CAN-Vorprobe und Hauptmessung.** Zuerst `bus_probe.jsonl` mit eigener Kennung und kürzerem, vorgelagertem Zeitfenster erfassen. Für alle drei Busdateien zusätzlich im Kopf `clock=analyzer`, `point=sof`, `resolution_us` und `uncertainty_us` angeben. Je Rahmen fortlaufende `seq` ab 0, DBC-Kennung `frame_id` als Ganzzahl und streng steigendes `t_us` des Rahmenbeginns exportieren. Nur direkt benachbarte Rahmen unterschiedlicher Sender zählen. Das Original sichert Belegung und Lückenfreiheit. Nach der Vorprobe den maximal zulässigen Abstand begründen. Je Hauptlauf muss der kleinste Abstand plus U diese Grenze einhalten. Fehlende Abdeckung ergibt INCOMPLETE. **500 µs sind nur ein Demonstrationswert.**

| `kind` in der A2-Spur | Weitere Felder | Auswertung |
|---|---|---|
| `heartbeat` | `session` | Inhaber ≥ 5 Hz über 600 s, keine Lücke > 500 ms einschließlich der Ränder |
| `cmd_tx`, `cmd_rx` | `seq` 0–99, `velocity_x_mps`, `yaw_rate_radps`, beim Versand `session`, beim Empfang `endpoint=/cmd_vel` | 100 vollständige Paare mit übereinstimmenden Sollwerten. OP-12 verlangt Maximum < 300 ms. Ab 300 ms FAIL, bei kleinerem Maximum mit oberer Unsicherheitsgrenze ≥ 300 ms INCOMPLETE. |
| `servo_tx`, `servo_rx` | `seq` 0–5999, `pan_deg`, `tilt_deg`, beim Versand `session`, beim Empfang `endpoint=sensor_ecu` | 6 000 eindeutige Paare in Reihenfolge bei 10 Hz. Ein Versand je 100 ms. Bei Abweichung von zehn Empfängen je Sekunde den Takt gesondert prüfen. |

Die Sequenz stammt aus belegter Zuordnung beider Enden. Ein nachträgliches Durchnummerieren getrennter Listen ist unzulässig. Die passiven CAN-Spuren werden zusätzlich auf `0x400`, `0x150` und `0x410` geprüft. Die Abwesenheit solcher Frames in den Aufnahmen belegt allein keine Sperre in allen Betriebsarten.

## 7. Prüfsummen und Auswertung

```bash
.venv/bin/python -B scripts/ap08.py seal "$run_dir"
.venv/bin/python -B scripts/ap08.py check "$run_dir" > "$work_dir/ergebnis.md"
.venv/bin/python -B scripts/ap08.py check "$run_dir" --json > "$work_dir/ergebnis.json"
```

`seal` schreibt einmalig `sha256.json` für alle Eingaben. Prüfsummen separat sichern. Sie erkennen Änderungen gegenüber diesem Verzeichnis und bestätigen keine physische Herkunft. Berichte und ausgefülltes Formular außerhalb des versiegelten Ordners ablegen. Für eine Wiederholung einen neuen Ordner verwenden. Bei Abbruch Ursache, letzte gültige Marke und fehlende Kanäle dokumentieren.

`check` liefert 0 für bestandene technische Prüfungen, 1 bei einem belegten Fehler und 2 bei unvollständiger oder veränderter Evidenz ohne festgestellten Fehler. Fehler der Dateiintegrität stoppen die Auswertung vor den Teilurteilen. K3 und G1 getrennt ins [Protokoll](pruefprotokoll.md) übernehmen. Die Software belässt die Freigabe auf `OPEN`.
