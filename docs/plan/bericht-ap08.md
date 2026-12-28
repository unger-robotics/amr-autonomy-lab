# AP08 · Messvorbereitung und Vorprobe am Fahrzeug

**28.12.2026 · Schritte 1 und 2 am Mac abgeschlossen · Schritt 4 teilweise durchgeführt · K3 und G1 offen**

[Korrekturauftrag](arbeitsplan-korrekturen.md#ap08) · [Prüfplan](pruefplan-ap08.md) · [Testabläufe](../../validation/AP08/README.md) · [Prüfprotokoll](../../validation/AP08/pruefprotokoll.md) · [Phasenplan 2.11](phasenplan-v2.md#d01)

<a id="schritt-4"></a>

## Schritt 4 · Bestand und aufgebockte Vorprobe zu BA-04

**28.12.2026 · Teilprüfung am Roboter.** Freigegeben war die getrennte Vorprobe auf dem Bock. Die 600 s mit Bodenkontakt, die Fehlalarmzahl auf Vinyl und der lückenlose Stillstandsbeleg bleiben offen. OP-11, T-05, K3 und G1 bleiben offen. Keine Fahrt, kein Fahrbefehl, kein Flash und kein Beginn von Schritt 5.

### Bestand und Rücksicherung

| Gegenstand | Am Aufbau festgestellt |
|---|---|
| Raspberry Pi 5 Rev. 1.1 | Kernel `6.18.65+rpt-rpi-2712`, Git `86cebc8` sauber. Auf dem Mac vor der Messung `657bc71` sauber. Die DBC auf dem Pi stimmt mit der in [Schritt 2](#schritt-2) zu `86cebc8` genannten Datei überein und weicht vom Mac ab. |
| ROS 2 Jazzy | `amr-ros2-jazzy:latest`, Image-ID `sha256:4d362f8bcb0ae67de9c62f15c8328795cc6ec582003eacab29b06740f2fc72c7`. Der reguläre Container `amr_ros2` mit `/entrypoint.sh bash` blieb beendet. |
| Messung | Separater Container aus diesem Image mit `--network none`, schreibgeschütztem Root-Dateisystem und ROS-Domäne 0. Nur die beiden seriellen micro-ROS-Agenten an `/dev/amr_drive` und `/dev/amr_sensor` mit je 921 600 Baud sowie passive Beobachter. Kein Gesamtstack und kein CAN-Socket des Messwerkzeugs. |
| CAN | `can0` UP, ERROR-ACTIVE, MCP2515, Treiber `mcp251x`, 1 Mbit/s, Abtastpunkt 75 %. Acht Zeitquanten zu 125 ns mit Sync/Prop/Phase1/Phase2 = 1/2/3/2, SJW 1, BRP 1. Overlay 16 MHz, IRQ 25, SPI maximal 1 MHz. Abschlusswiderstand nicht gemessen. |
| Zähler | Bei der Bestandsaufnahme stieg `rx_errors` von 271 auf 374. Um 20:41:49 Uhr stand auch `rx_over_errors` bei 374, TX bei 0. Der reguläre Stack war aus. Kein Lastprofil und kein Urteil zu G1 oder zum Controllerwechsel. |

**Letzter belegter Flash vom 27.12.2026.** USB-Zuordnung, Größe und Erfolgsvermerk der beiden Schreibprotokolle stimmen mit den archivierten App-Dateien überein. Die Zuordnung der Build-Commits folgt dem [Updateverlauf](../update_strategy.md). Ein neuer Auslesevergleich des Flashspeichers und ein unabhängiger Nachweis der Buildoptionen fehlen.

| Knoten | App in Byte | SHA-256 der gesicherten App |
|---|---:|---|
| Drive 4.3.0 · `3502628` | 366 688 | `707be75b8fad3322ebe89a334388931d16e9518162cbceb101e379e189bcd478` |
| Sensor 3.4.1 · `3d31ac4` | 405 440 | `487fd569e0704d722d1f0ffdb77f97b97156396bba40c40c49de7f39ae60d6a8` |

Die Drive-Datei im Pi-Archiv entspricht dem Pi-Build. Die Mac-Datei ist 176 Byte größer. Die Sensor-Datei im Wartungsarchiv stimmt byteweise mit der Mac-Sicherung überein. Im Buildverzeichnis des Pi liegt dagegen eine ältere Datei mit 404 832 Byte. Für die Sicherung zählen die Dateien aus `nachher`. Das `verify.log` des Sensors bezieht sich auf die Vorgängerversion. Die gleichnamige Datei im Messordner des Fahrkerns ist eine historische CAN-Aufzeichnung.

Beide Apps, ELF-Dateien und Protokolle wurden privat am Mac gesichert und alle neun kopierten Dateien gegen die Pi-Prüfsummen geprüft. Das Root-Dateisystem-Archiv vom 19.12. bestand die SHA-256- und gzip-Prüfung. Es ist älter als das Image vom 20.12. und die Firmware vom 27.12. Ein vollständiger Rückweg einschließlich Image-Archiv und Wiederherstellungstest bleibt vor einem Umbau zu belegen.

### Aufbau und Zeitreihen

AMR auf einem Holzblock, IR-Sensor vorn nach unten, weiße Karte als Reflexionsfläche, kaltweiße LED-Beleuchtung. Der angegebene Vinylboden war außerhalb des Prüfaufbaus. Labornetzteil auf 12 V mit 5 A Begrenzung eingestellt, etwa 3 m Kabel, Akku abgeklemmt, Leerlaufanzeige ca. 0,8 A. Die INA260-Werte stammen aus `/battery`. Ohne zeitgleiche Messung an beiden Kabelenden bleibt der Spannungsabfall offen.

Die erste Aufnahme enthielt nur Anfang und Ende. Nach dem Wechsel zur Benutzerkennung der Agenten und einem eigenen ROS-Logverzeichnis waren die Quellen sichtbar. `esp32_sensors` lieferte `/cliff` und `/battery`, `esp32_bot` die Radodometrie. Bei den Graphabfragen gab es keine Quelle auf `/cmd_vel`. Ein kurzer Empfangstest von 5 s diente der Diagnose.

Die Fenster A und B mit unveränderter Karte überlappten sich um 1,291 s und werden getrennt ausgewertet. Der erste manuelle Wechsel erfolgte laut Rückmeldung erst nach dem Ende von B. Bei der Wiederholung meldeten sich die Controller nach dem Agentenstart zunächst nicht an. Nach dem [USB-Reset über DTR/RTS](../serial_port_management.md) waren beide wieder erreichbar. Fenster C gehört zu dieser neuen Sitzung.

| Fenster (MEZ) | Dauer | `/cliff` gesamt / positiv | `/odom` | `/cmd_vel` | INA260 über `/battery` |
|---|---:|---:|---:|---:|---|
| A · `card` ab ca. 20:47:56 | 150 s | 2 989 / 0 | 2 921 | 0 | 296 Werte, 11,408–11,569 V und +0,759 bis +1,043 A |
| B · `return` ab ca. 20:50:24 | 180 s | 3 589 / 0 | 3 548 | 0 | 356 Werte, 11,435–11,579 V und +0,746 bis +0,929 A |
| C · `switch` ab ca. 20:58:19 | 229,145646 s | 4 568 / 210 | 4 508 | 0 | 452 Werte, 11,406–11,566 V und +0,762 bis +1,051 A |

**Signalwechsel erfasst.** In C kam nach 3 724 Meldungen `false` die erste Meldung `true` bei 186,886733 s ab Messbeginn. Nach 210 positiven Meldungen kehrte das Signal bei 197,453233 s zu `false` zurück. Das ergibt 10,566500 s zwischen den beiden empfangenen Flanken. Es folgten 634 Meldungen `false`. Jan bestätigte rund zehn Sekunden ohne Karte und stillstehende Räder. Die Karte simulierte eine nahe Reflexionsfläche. Ihr Entzug liefert einen Funktionsbeleg für diesen Aufbau. Ein physischer Schaltzeitpunkt und eine Reaktionszeit sind daraus nicht abzulesen.

| Größte Lücke in ms (Anzahl > 100 ms) | A | B | C |
|---|---:|---:|---:|
| `/cliff` am Pi | 314,765 (4) | 160,225 (7) | 166,606 (12) |
| `/odom` am Pi | 359,440 (58) | 155,931 (39) | 155,806 (55) |
| `/odom` Quellstempel | 153,998 (53) | 123,021 (35) | 123,002 (49) |

In C gab es auch zwischen zwei positiven Kantenmeldungen eine Lücke von 117,955 ms. Die registrierte Folge belegt den Wechsel und die Rückkehr. Für eine durchgängige Aussage über den Zustand zwischen den Messwerten reicht sie nicht.

**Datenabdeckung.** Alle empfangenen Geschwindigkeiten und Gierraten waren null. Kein Beobachter erfasste eine Nachricht auf `/cmd_vel`. Für die Standprüfung zählt jede Lücke über 100 ms. Bei `/odom` werden auch die Zeitstempel des Fahrkerns geprüft. Die Lücken im Empfang und in der Quellzeit sind verschiedene Befunde. Im Fenster B lagen beispielsweise zwischen zwei empfangenen Werten 155,931 ms, zwischen ihren Quellstempeln nur 54,995 ms. Die Ursache bleibt offen.

Die [Offline-Diagnose](#zeitluecken) trennt fehlende Zwischenwerte in A von den kurzen Folgeabständen in allen drei Fenstern.

### Nachvollziehbarkeit und Grenzen

- Der [Rekorder](../../scripts/ap08_record.py) kennt jetzt `raised`. Die erste Messvariante verwendete dafür eine Kopie mit geänderter Versuchskennung. Fenster C nutzte einen passiven Beobachter mit gemeinsamer Startzeit für beide Dateien. Die Messung endete nach Rückmeldung. Die Rohdateien und die eingesetzten Skripte wurden privat mit SHA-256 gesichert.
- Die monotone Pi-Uhr liefert das Empfangsraster in µs. Die 1 µs in A und B stehen allein für die Quantisierung. Die Gesamtunsicherheit bleibt unbekannt. Für C ist sie als `null` vermerkt. Aus den Abständen der Meldungen folgt keine physische Reaktionszeit.
- Zwei neue [Regressionstests](../../tests/test_ap08.py) prüfen die Übergabe der Kennung und den Ausschluss einer vollständigen aufgebockten Spur aus T-05 und T-07. Im isolierten Mac-Container kamen 30 künstliche Kantenmeldungen, 30 Odometriewerte und keine Befehle an.
- `make check`, `make konventionen` und `make test` am Mac bestanden. 951 Python-Tests einschließlich 100 zu AP08, je 8 Tests mit C17 und C23 sowie je 47 mit C++17 und C++20. Die 19 auf dem Mac ausgelassenen Fälle bestanden separat unter `make test-linux`.
- Die Rückverfolgung und 382 gezielte Tests bestanden. `mkdocs build --strict` erzeugte die Dokumentation. Der Messcontainer wurde entfernt, der Pi blieb auf `86cebc8`. Die DBC blieb unverändert.
- SHA-256 von `switch.jsonl` für den späteren Vergleich mit dem privaten Original ist `f2c5bdee9675a15be642462b78074d029c88845998678c0cec846f6a8c1493d6`. Die zugehörige Datei `switch_battery.jsonl` hat `2bc5c47ae5ffb5232996a84d26b7321dea3f82773b682a1056ea3f5f7e57472a`.
- **Rest von Schritt 4.** Nach Klärung der Zeitlücken einen gesondert freigegebenen 600-s-Lauf mit Bodenkontakt, Sichtbeobachtung und null Fehlalarmen durchführen. Sensorhöhe und Untergrund festhalten. Für eine Aussage zum Spannungsabfall gleichzeitig an beiden Kabelenden messen. Kein Übergang zu Schritt 5.

<a id="zeitluecken"></a>

### Zeitlücken über 100 ms · Offline-Diagnose vom 28.12.2026

**Ergebnis für BA-04.** Bei der längsten Pause fehlen in A zwei Odometriewerte, die B empfangen hat. Die übrigen 151 langen Empfangsabstände von `/odom` zeigen ein anderes Muster. Auf jede Pause folgt schon nach 15,898 bis 22,641 ms der nächste Wert. Auch C mit nur einem Beobachter ist betroffen. Die Aufnahmen reichen nicht für einen lückenlosen Stillstandsbeleg. Die 100-ms-Grenze bleibt bestehen.

#### Wo die Zeit gemessen wurde

Die [Auswertung](../../scripts/ap08_gaps.py) liest die unveränderten Standaufnahmen. `t_us` misst am Pi die Zeit bis zur Verarbeitung im ROS-Callback, vor dem Schreiben der Zeile. Der frühere Eingang beim ROS-Transport ist unbekannt. Der [Fahrkern](https://github.com/unger-robotics/amr-autonomy-lab/blob/3502628e361ce680e6d7ad0fb03ee28cba1316a5/amr/mcu_firmware/drive_node/src/main.cpp#L432-L466) setzt `stamp_ns` beim Erstellen der Odometrienachricht vor `rcl_publish`. Der Zeitpunkt der Encoderabtastung bleibt offen. Der [Sensorknoten](https://github.com/unger-robotics/amr-autonomy-lab/blob/3d31ac41c6e3d7d2cf4b3b2b7373f6c3c0deb3a5/amr/mcu_firmware/sensor_node/src/main.cpp#L445-L458) sendet `/cliff` als Wahrheitswert ohne Quellzeit und Sequenznummer.

Je Kanal zählen nur Abstände **über** 100 ms. Beim Empfang zählen auch die Fensterränder. Dort gab es in A bis C keine Überschreitung. Für die Quellzeit zählen nur Paare empfangener Nachrichten. Verglichen werden Zeitdifferenzen innerhalb jeder Uhr. Eine absolute Laufzeit zwischen Fahrkern und Pi ist daraus nicht bestimmbar.

| Fenster | `/cliff` mit `/odom` dazwischen | Beide Kanäle länger als 100 ms still (Maximum) | Lange `/odom`-Abstände am Pi | Quellabstand > 100 ms im selben Paar | Im direkt folgenden Paar |
|---|---:|---:|---:|---:|---:|
| A | 3 von 4 | 2 (314,765 ms) | 58 | 1 | 52 |
| B | 7 von 7 | 1 (130,777 ms) | 39 | 0 | 35 |
| C | 12 von 12 | 4 (152,200 ms) | 55 | 0 | 49 |
| **Summe je Fenster** | **22 von 23** | **7** | **152** | **1** | **136** |

Die Summen zählen Beobachtungen. Wegen der Überlappung von A und B lassen sie sich nicht als Zahl unabhängiger Ausfälle lesen. Der separate Empfangstest über 5 s enthält zwei weitere lange `/odom`-Abstände und keine lange `/cliff`-Pause. Die erste leere Aufnahme erlaubt keine Auswertung.

#### Warum die längste Pause in A auffällt

A und B haben in 1,291 s auf derselben monotonen Pi-Uhr 23 exakt gleiche Quellstempel. Zwei davon begrenzen die 359,440 ms lange Pause in A. In B liegen **zwei weitere Quellstempel dazwischen**.

| Empfang relativ zum ersten gemeinsamen Wert des Ausschnitts, je Beobachter | Anfang | Zwischenwert 1 | Zwischenwert 2 | Ende |
|---|---:|---:|---:|---:|
| Quellzeit in ms | 0 | 52,999 | 101,017 | 153,998 |
| A in ms | 0 | fehlt | fehlt | 359,440 |
| B in ms | 0 | 52,969 | 100,997 | 154,084 |

Der längste der drei Empfangsabstände in B beträgt 53,087 ms. A braucht für dieselben Endpunkte 205,356 ms länger. Auch die 153,998 ms zwischen den in A sichtbaren Quellstempeln belegen hier keine Sendepause. B empfing während der längsten `/cliff`-Lücke von A ebenfalls Kantenmeldungen. Ohne Quellkennung bleibt deren genaue Zuordnung offen.

Am Ende der Pause verarbeitet A fünf Odometriewerte innerhalb von 1,679 ms. Der Rekorder verwendet `qos_profile_sensor_data`. Im netzlosen Jazzy-Container auf dem Mac (`rmw_fastrtps_cpp`, `KEEP_LAST`, Tiefe 5, `BEST_EFFORT`) sendete ein lokaler Test sieben nummerierte Werte im Abstand von 50 ms. Erst danach wurde der Callback bedient. Es kamen die Werte 3 bis 7 an. Ein voller Empfangspuffer kann das Muster erklären. Ob Prozessplanung, Transport oder ein blockierter Callback die Pause auf dem Pi auslöste, ist offen.

#### Was bei den übrigen 151 Odometriepausen passiert

Beim ersten Wertepaar liegen die Quellabstände zwischen 18,994 und 57,997 ms. Der Empfangsabstand ist im Median je Fenster um 100,747 / 100,831 / 100,722 ms länger (A / B / C). Beim nächsten Paar überschreitet der Quellabstand in 136 Fällen die Grenze. In den übrigen 15 Fällen liegt er bei 67,005 bis 98,007 ms. Über beide Paare zusammen weichen die Zeitspannen von Empfang und Quelle um höchstens 4,154 ms voneinander ab. Der spätere Ausgleich schließt keine einzelne Lücke. Von den 137 großen Abständen zwischen Quellstempeln entfallen damit 136 auf Folgepaare und einer auf die zwei fehlenden Zwischenwerte in A.

**Beispiel aus C.** Zwischen zwei positiven Kantenmeldungen bei 192,529142 und 192,647097 s liegen 117,955 ms. Dazwischen kam bei 192,644639 s ein Odometriewert an. Bis dahin blieben beide Kanäle 115,497 ms still. So kann dieselbe Pause in beiden linken Spalten der Tabelle erscheinen.

| `/odom` in C | Erstes Paar | Folgepaar | Zeit über beide Paare |
|---|---:|---:|---:|
| Empfang am Pi | 146,761 ms | 22,074 ms | 168,835 ms |
| Quellstempel | 54,994 ms | 114,005 ms | 168,999 ms |

**Arbeitshypothese.** Der Abstand von rund 100 ms passt zur [Rückfrage des micro-ROS-Clients](../../amr/mcu_firmware/common/xrce_heartbeat.hpp) bei fehlender Bestätigung. Für die [Bestätigung](../../amr/mcu_firmware/common/ros_topics.hpp) sind 150 ms eingestellt. Die SHA-256-Werte beider gesicherten ELF-Dateien stimmen mit den Einträgen in den App-Dateien überein. In beiden ELF-Dateien zeigen `nm` und `objdump` die umgeleitete Rückfrage, das 100-ms-Intervall und den Aufruf mit 150 ms. Das belegt die Einstellungen der Sicherungen. Es fehlen Laufzeitdaten zu Bestätigungen, Wiederholungen, Dauer von `rcl_publish` und Uhrabgleich. Für `/cliff` lassen sich Sensorabtastung, Veröffentlichung und Empfang nicht auseinanderhalten. Ein Sensorausfall oder ein Fehler auf dem CAN-Bus ist damit nicht belegt.

#### Nächste Gegenprobe innerhalb von Schritt 4

1. Erst bei gesonderter Freigabe kurz im gesicherten Stand aufzeichnen. Nur einen Beobachter je Kanal verwenden. Empfangszeit der Middleware und Sequenznummer, soweit verfügbar, mit Uhrbezug neben der Callback-Zeit festhalten. Fehlende Angaben als unbekannt markieren.
2. Prüfen, ob Werte bereits vor dem Callback fehlen. Bei regelmäßigen Middleware-Zeiten die Ausführung des Beobachters prüfen. Bei früheren Lücken die Agentenprotokolle auf Rückfragen und Wiederholungen prüfen. Für eine eindeutige Zuordnung fehlen zusätzlich Quellzyklus, Beginn, Ende und Rückgabewert der Veröffentlichung sowie Marken für den Uhrabgleich.
3. Erst bei geklärter Datenabdeckung den gesonderten 600-s-Bodenlauf planen. Keine Werte interpolieren oder zwischen Beobachtern ersetzen. BA-04, OP-11 und T-05 bleiben offen. Schritt 5 hat nicht begonnen.

**Prüfung auf dem Mac.** Alle 58 Prüfsummen der Sicherung stimmen. Ein zweiter Rechenweg über die Originalzeilen bestätigte Pausen, Überschneidungen und Zwischenwerte. Die [20 Diagnosetests](../../tests/test_ap08_gaps.py) decken unter anderem die exakte Grenze, fehlende Folgewerte, Fensterränder und ungleiche Beobachter ab. `make check`, `make konventionen` und `make test` bestanden mit 971 Python-Tests, je 8 Tests unter C17 und C23 sowie je 47 unter C++17 und C++20. Die 19 auf dem Mac ausgelassenen Tests bestanden separat im netzlosen Linux-Container. Rückverfolgung, 402 gezielte Tests und `mkdocs build --strict` bestanden ebenfalls. [Aufruf und Ausgabe](../../validation/AP08/README.md#zeitluecken) sind dokumentiert. Die Rohdaten bleiben privat.

<a id="schritt-2"></a>

## Schritt 2 · Messbarkeit und Versionsstand

**Ergebnis vom 28.12.2026.** Die [Messstellen](../../validation/AP08/pruefprotokoll.md) sind je Kanal mit Rolle, Uhr, Zeitraster, Unsicherheit und Export beschrieben. Physische Auflösung und Unsicherheit bleiben bis zur Messung offen. Der [Arbeitsplan](naechste-schritte.md) ist damit bis einschließlich Schritt 2 lokal bearbeitet. Kein Zugriff auf Pi oder Roboter, kein Firmwarebau, kein Flash und keine Fahrt. K3 und G1 bleiben offen.

### Was für die Abnahme zählt

| Prüfung | Festlegung und offene Messstelle |
|---|---|
| FA-13 · IT-09 · OP-12 | Jan hat am 28.12.2026 das Maximum bestätigt. Alle 100 Befehle müssen vom WebSocket-Versand bis zum zugeordneten Empfang auf `/cmd_vel` unter 300 ms bleiben. Die historische Messung mit 251,6 ms Maximum hat keine Einzelzuordnung. Der L1-Nachweisstand bleibt unverändert. |
| T-10 · A1 und A2 | Den Abstand der Rahmenanfänge von Drive und Sensor unabhängig am Bus messen. Erst nach kurzer Vorprobe die zulässige Grenze dokumentieren, dann beide Profile prüfen. Der Empfangsabstand am Pi enthält den SPI-Einfluss. Die Busspur zeigt die übertragenen Rahmen. Sie zeigt keine gleichzeitigen Sendeabsichten vor der Arbitrierung. 500 µs gelten nur in der Demo. |
| SIA-18 | Drei Sekunden bleiben ein Vorschlag. Die beiden Heartbeats `0x1F0` und `0x2F0` haben je eine Sekunde Periode. Die [Diagnose](../../amr/scripts/can_health.py) prüft drei fehlende Perioden und publiziert alle 0,5 s. Vor dem Versuch Bezugspunkt und Frist bis zur beobachteten Meldung bestätigen. |
| SIA-03 · IT-08 | Der Messwert reicht vom Ende des ersten positiven `0x120` bis zur Sperre beider Antriebe. Den externen Sperrmarker und die Nullstellung links und rechts am MDD3A noch belegen. Die beiden Reaktionszeiten bleiben getrennt von der 20-ms-Frist. |
| IT-10 und IT-09 | Der [Exportentwurf](../../validation/AP08/README.md) beschreibt die Übergabe der AP07-Puffer ohne gleichzeitigen Lesezugriff und die eigenständige Empfangsspur am Sensor-XIAO. Der fortlaufende Export, die Ende-zu-Ende-Zuordnung und die unabhängige Leistungsreferenz fehlen am Aufbau. |

### Installation und lokale Dateien auseinanderhalten

Ausgangspunkt war der saubere Mac-Stand `f6f24f41622f643d0f41265ab8e549912bfc3f04`. Die letzte Änderung unter `amr/` kam aus `334a0e2`. Der [Flashverlauf](../update_strategy.md), die [K2b-Aufnahme](../../validation/P-CAN2/P-CAN2-B.md) und die [AP07-Builds](bericht-ap07.md#lokale-firmware-builds) betreffen unterschiedliche Stände.

| Bestandteil | Letzter dokumentierter Beleg | Vergleich am Mac |
|---|---|---|
| Drive 4.3.0 | `3502628`, Pi-Build vom 27.12., 366 688 Byte | 366 864 Byte, also 176 Byte größer. Als Rücksicherung dieses Pi-Builds ungeeignet. |
| Sensor 3.4.1 | `3d31ac4`, Mac-Build vom 27.12., 405 440 Byte, Präfix `487fd569` | Länge und Präfix stimmen. Der vollständige Hash im damaligen Flashbeleg fehlt. |
| DBC | Git-Stand `3d31ac4` und `86cebc8` mit SHA-256 `259d4c353bee5b7a73978b4a6f32525597d4ac791e75cbff135e33e07a274d53` | Andere Datei im aktuellen Stand. Die DBC des gestarteten Pi-Stacks ist separat zu prüfen. |
| Pi 5 und Stack | K2b mit Kernel `6.18.65+rpt-rpi-2712`, `amr-ros2-jazzy:latest`, Kurz-ID `4d362f8bcb0a`, MCP2515 und 4.3.0/3.3.0 | Für 4.3.0/3.4.1 fehlen der aktuelle Pi-Commit samt Änderungen, volle Image-ID und tatsächliche Startargumente. Der Mac-Testcontainer dient nur den Hosttests. |

**SHA-256 der gesicherten Mac-Dateien**

| Datei | SHA-256 |
|---|---|
| Drive `firmware.bin` | `68fe7a910efa9e8e165644f6914eccdcaba2a00aa20463d2f086c0199b0de0c8` |
| Sensor `firmware.bin` | `487fd569e0704d722d1f0ffdb77f97b97156396bba40c40c49de7f39ae60d6a8` |
| `amr_vehicle.dbc` | `beceae32efc9383dcf71b0b98877b9d451d6e17440a453fdb425af720f13ab17` |

**Rückweg vor einem neuen Build**

1. Lokal wurden beide Sätze aus Binärdatei, ELF, Bootloader und Partitionen sowie DBC, Dockerfile, Compose und Launchdatei außerhalb von Git im Ordner `AP08/20261228-mac-f6f24f4` gesichert. Nach Kopie in einen zweiten Ordner bestanden alle zwölf Einträge von `shasum -a 256 -c sha256.txt`. Dies prüft das Rücklesen der Mac-Dateien.
2. Vor dem Überschreiben des Pi-Bestands die tatsächlich geflashten Dateien samt Flashprotokollen, Zuordnung zu den beiden Geräten, Buildoptionen und Toolchain sichern. Pi-Commit, Patch, DBC, vollständige Image-ID, Image-Archiv, Konfiguration und Startargumente gesondert sichern. Falls die Originale fehlen, bleibt eine identische Rückkehr unbelegt.
3. Rücklesen in einen separaten Ordner und alle Hashes prüfen. Bei einer später freigegebenen Rückkehr die zugeordneten Originale und den passenden Stack verwenden, danach IDs, Startprotokolle und passive Ausgabe erneut vergleichen. Jede Änderung beginnt mit `init` und neuer Laufkennung. Ein Hash belegt Dateigleichheit, der reale Flash erfordert zusätzlich die fachliche Prüfung der Protokolle.

### Prüfung am Mac

| Prüfschritt | Ergebnis |
|---|---|
| Sechs Gegenproben auf `f6f24f4` | Fehlende PWM links oder rechts mit gemeinsamem Ersatzwert, fehlende eigene Servospur, fehlender Busbeleg in A1 oder A2 und vor der Versiegelung vertauschte Binärdatei ergaben zunächst fälschlich PASS. Jetzt jeweils INCOMPLETE. |
| `sample` und `ap08_record.py import` | Sechs Dateien mit 39 JSON-Zeilen einzeln importiert und als JSON verglichen. Alle Inhalte identisch. Drei Paare für `cliff_detected` mit den Zyklen 1002, 1012, 1022 und je 1 200 µs Differenz, zehn Servoempfänge in einer Sekunde. Das ist eine Formatprobe. |
| Direkte Sperre und Bus | Synthetisch 5 300 ± 50 µs bis zur Sperre, danach links 500 µs, rechts 700 µs. Busabstand 150 ± 2 µs. Ohne Grenzwert bleibt die Abdeckung offen. Eine Vorprobe aus dem Hauptfenster wird abgewiesen. |
| OP-12 | 99 schnelle Befehle und einmal 400 ms ergeben FAIL. Genau 300 000 µs ergeben FAIL. Bei 299 999 µs mit 1 µs Unsicherheit bleibt der Nachweis offen. |
| `demo`, `init`, `seal`, `check` | Vollständiger künstlicher Lauf mit 26 Eingaben ergibt zweimal PASS und Freigabe OPEN. Leerer versiegelter Lauf ergibt zweimal INCOMPLETE und Rückgabecode 2. |
| [Konventionen](konventionen/) und [Regression](../../tests/test_ap08.py) | Alle vier geänderten Python-Dateien einzeln sowie `make check` und `make konventionen` bestanden. Englische Namen mit Einheiten, deutsche Docstrings und Kommentare. 25 Konventionstests und 98 AP08-Tests bestanden. |
| `make test`, `make test-linux` | 923 Python-Tests auf dem Mac bestanden. Alle 19 dort ausgelassenen Fälle im netzlosen Jazzy-Container bestanden. C17 und C23 je 8, C++17 und C++20 je 47 bestanden. Keine Änderung der Fahrzeugsoftware. |

<a id="schritt-1"></a>

## Schritt 1 · Stillstand und Befehlsvorrang

Am 28.12.2026 wurden auf Basis von `d549c0f` beide [Gegenproben](gesamtpruefung-ap00-ap11.md#gegenproben) zuerst mit dem alten Auswerter reproduziert. Er gab beide Male PASS aus. Nach der Korrektur ergeben beide unvollständigen Spuren INCOMPLETE. Fahrzeugsoftware und L1 blieben in Schritt 1 unverändert.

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
- K3 und G1 getrennt prüfen. Aus Schritt 4 liegt eine aufgebockte Vorprobe vor. K4 bleibt blockiert.
