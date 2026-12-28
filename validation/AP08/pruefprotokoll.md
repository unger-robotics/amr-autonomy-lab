# AP08 · Prüfprotokoll für einen Messlauf

[Messablauf und Datenformate](README.md) · [P-CAN2 Teil B](../P-CAN2/P-CAN2-B.md) · [Grenzfälle](../../docs/plan/pruefplan-ap08.md)

**Leervorlage · keine Freigabe.** Je Softwarestand, Betriebsart und Energiequelle eine eigene Kopie ausfüllen. Zusammengehörige A1- und A2-Ordner unter derselben Laufkennung halten. Bei Änderung der Konfiguration eine neue Kennung vergeben. Messwerte vor der Rundung bewerten.

## 1. Identifikation und Freigabe

| Angabe | Eintrag |
|---|---|
| Laufkennung, Datum, Uhrzeit mit Zeitzone, Prüfer | |
| Herkunft und Versuchsziel | ☐ Testdaten ☐ Prüfstand ☐ Boden im Stand ☐ gesondert freigegebene Fahrt |
| Freigabe für den Prüfstand bzw. die Standprüfung mit Datum und Verantwortlichem | |
| Nur bei Fahrversuchen J5, gesonderte Freigabe mit Datum und Verantwortlichem | |
| Mac · `software.commit`, `dirty`, `diff_sha256`, `untracked`, Werkzeugprüfsummen | |
| Pi · `installation.pi_commit`, `pi_diff_sha256`, `dbc_sha256`, Abgleich mit Mac | |
| Drive · Build-Commit, `trace_enabled`, SHA-256 von `drive.bin` und `drive.flash.log` | |
| Sensor · Build-Commit, `trace_enabled`, SHA-256 von `sensor.bin` und `sensor.flash.log` | |
| Referenzarchiv, Prüfsummenliste und geprüfter Rückweg vor einem Neubau | |
| Pi, Kernel, `image_ref`, vollständige `image_sha256`, `start_arguments` | |
| CAN-Controller, Treiber, Overlay, Bitrate, Abtastpunkt, Zeitquanten, Abschluss | |
| Messgerät, Kanäle, Uhren, Synchronisation, Auflösung und Unsicherheit in µs | |
| IT-10-Pflichtumfang, Stichprobe und Meldefrist für SIA-18 vorab bestätigt durch | |
| Unabhängige Vorprobe · Kennung, Zeitraum, `overlap_probe_sha256`, SOF-Abstände, U | |
| Danach vor A1/A2 · `overlap_us`, Begründung, bestätigt durch, Zeitpunkt | |
| Abbruchgrund, letzte gültige Marke, betroffene Prüfungen | |

### Messstellen und Zuständigkeit

Die Prüfleitung verantwortet Laufkennung, Freigaben und Zusammenführung. Namen je Rolle vor dem Lauf eintragen. Eine Person kann mehrere Rollen übernehmen.

| Prüfleitung | ROS und Stack | Firmware | Messtechnik | Bedienung |
|---|---|---|---|---|
| | | | | |

In jeder Zeile bezeichnet **R** das Zeitraster des Exports oder die geforderte Geräteauflösung. **U** ist die Gesamtunsicherheit der Differenz einschließlich Abtastung, Dekodierung, Markerverzug und Uhrabgleich. Beide Werte in µs je Zeile am Aufbau bestätigen. Ein Zeitformat mit Mikrosekunden belegt keine entsprechende Genauigkeit. Bis zur Messung sind die Felder offen. Dateinamen ohne Endung stehen für JSONL gemäß [Messablauf](README.md).

| Kanal und verantwortliche Rolle | Messpunkt → Datei | Uhr und R | U in µs | Stand am Mac und offener Beleg |
|---|---|---|---|---|
| T-05 · Bedienung | Bodenkontakt, Lage, Stillstand → Abschnitt 2 und Beobachtungslog | Beginn und Ende zur Pi-Uhr, R offen | offen | Sichtbeleg am Fahrzeug fehlt |
| T-05/T-07 · ROS | Empfang `/cliff`, `/cmd_vel` → `ground`, `edge` | Pi monoton, 1 µs | offen | Beobachter vorhanden, reale Flanke fehlt |
| T-05 · ROS | `/odom` am Pi, Encoderquelle → `ground` | Pi monoton 1 µs, ROS-Quellstempel 1 ns separat | offen | Herkunft und Lücken prüfen |
| IT-08 · Messtechnik | MH-B/YL-63 am Eingang des Sensor-XIAO → `direct.sensor_us` | Analysator ≤ 1 000 µs | offen | Polarität und Flanke prüfen |
| IT-08 · Messtechnik | Ende des ersten positiven `0x120` → `direct.frame_end_us` | gleicher Analysator ≤ 1 000 µs | offen | Busdekodierung fehlt |
| IT-08 · Firmware | Sperre beider Antriebe → `direct.inhibit_us` | gleicher Analysator ≤ 1 000 µs | offen | Externer Entscheidungsmarker fehlt |
| IT-08 · Messtechnik | MDD3A links D0/D1 → `direct.pwm_left_zero_us` | gleicher Analysator ≤ 1 000 µs | offen | Beide PWM-Leitungen aufzeichnen |
| IT-08 · Messtechnik | MDD3A rechts D2/D3 → `direct.pwm_right_zero_us` | gleicher Analysator ≤ 1 000 µs | offen | Beide PWM-Leitungen aufzeichnen |
| IT-10 · Firmware | Quellzyklus je Signal vor beiden Sendepfaden → AP07-Rohtrace | ECU-Zyklus, Index ohne Zeitmaß | offen | Bootkennung und laufender Export fehlen |
| IT-10 · ROS | Eingang micro-ROS und dekodierter CAN-Wert → `reference`, `can` | Pi monoton, beide 1 µs | offen | Quellschlüssel auf beiden Wegen belegen |
| IT-10 · Messtechnik | Zeitgleiche unabhängige Leistung → `reference` und Rohbeleg | Referenzgerät auf Pi, R offen | offen | Referenz für `battery_power` fehlt |
| SA-15/SIA-18 · ROS | Empfang `/can/health` → `health` | Pi monoton, 1 µs | offen | Zwölf Alter und Zustand prüfen |
| SIA-18 · Messtechnik | Letzte gültige Heartbeats, Ausfall und Rückkehr je ECU → `markers` und Buslog | Analysator auf Pi, R offen | offen | Externe Marker und Frist offen |
| IT-18 · ROS | `/dashboard_cmd_vel`, `/nav_cmd_vel`, `/cliff`, `/cmd_vel` und Publisher → `priority` | Pi monoton, 1 µs | offen | Endpunkt und Sendenummer prüfen |
| T-10 · ROS | `can0`, Ereignisse, Zähler davor/danach → je Profil `candump.log`, `events.log`, `stats_*`, `meta.txt` | Pi Systemzeit, Log 1 µs, Zähler je Grenze | offen | Vollständigkeit und Bitzeit prüfen |
| T-10 · Messtechnik | Rahmenanfänge beider Sender direkt am Bus → `bus_probe`, `A1/bus`, `A2/bus` | Analysator, R offen | offen | Unabhängige Vorprobe und Grenze fehlen |
| A1/A2 · Stack | Aktive Last je Dienst → `load` und Dienstlogs | Pi Systemzeit, 1 s je Intervall | offen | Gemeinsames Zeitfenster belegen |
| IT-09 · Bedienung | WebSocket-Versand, Heartbeat und Sollwerte → `A2/controls` | Client auf Pi monoton, 1 µs | offen | Ereignisschlüssel und Abgleich fehlen |
| IT-09 · ROS | Empfang `/cmd_vel` → `A2/controls` | Pi monoton, 1 µs | offen | 100 Zuordnungen belegen |
| IT-09 · Firmware | Eintritt `servo_cmd_callback` XIAO Nr. 2 → `A2/servo_rx` | ECU auf Pi monoton, 1 µs | offen | Eigene Spur für 6 000 Empfänge fehlt |
| NFA-21 · Bedienung | Sitzung, letzter gültiger Eingang und erster Nullbefehl → `deadman` | Client auf Pi monoton, 1 µs | offen | Drei Ausfallsituationen getrennt belegen |
| Versorgung · Messtechnik | Optional `/battery` und Kabelenden → `battery`, `power` | Pi monoton 1 µs, Messgerät R offen | offen | INA260-Pfad und Zeitpaarung prüfen |

Für jedes externe Gerät Identifikation, Kanalbelegung sowie gemeinsame Zeitmarken zu Beginn und Ende beilegen. Offset und Drift je Gerät dokumentieren. Unklare Zeitfolge oder fehlende Pflichtspur lässt den zugehörigen Nachweis offen.

## 2. Versorgung und Aufbau

| Angabe | Eintrag |
|---|---|
| Quelle während des ganzen Versuchs | ☐ Labornetzteil, Akku abgeklemmt ☐ Akku ☐ simuliert |
| Vorheriger Lauf bei Wechsel, neue Startzeit, unveränderte Komponenten | |
| Leitungsweg und Länge einfach in m, Querschnitt in mm², freie Bewegungsfläche | |
| Netzteil, Sollspannung in V, Strombegrenzung in A, Begrenzung beobachtet | |
| Messort am Fahrzeug, INA260 im aktiven Strompfad, unabhängige Referenz | |
| Minimum am Fahrzeugeingang in V, maximale zeitgleiche Differenz in V | |
| INA260 Strombereich in A, Spannung in V, größte Datenlücke, Lastzustand | |
| Nur am Akku · Dashboard-Schätzung zu Beginn und Ende in %, Zeit und Beobachter | |
| Bei Fahrt · Zug, Kontakt, Störung der Bahn, Versuch für Fahrgenauigkeit verwertbar | |
| Untergrund, Licht, Sensorlage, Räder frei oder Bodenkontakt, Stillstand belegt | |

**Einordnung.** OP-13 bleibt für den Akku offen. Ein fehlendes BMS blockiert keine Entwicklung oder freigegebenen Versuche am Labornetzteil mit abgeklemmtem Akku. Ladezustandsschätzung und Packstrom dokumentieren die Beobachtung. Sie belegen weder Einzelzellschutz noch Lasttrennung. Bei Versuchsabbruch, unerwarteter Bewegung, Versorgungsunterbrechung oder verfälschender Kabelführung die betroffenen Daten kennzeichnen und die Ursache vor Wiederholung klären.

## 3. K3 · Sensorpfad und Sicherheitsreaktion

| Prüfung | Soll | Ist und Rohdatenpfad | Urteil |
|---|---|---|---|
| Aufgebockte Vorprobe (`raised`) | Reflexionsfläche, Hintergrund und Wechsel mit Zeitmarken festhalten. `/cliff`, `/odom`, `/cmd_vel` und Lücken je Spur getrennt ausweisen. Kein Bodenurteil | | offen |
| Zeitlücken · Diagnose bei Bedarf | Beobachter je Kanal, Pi-Boot, Quellstempel, Sequenznummer und Empfangszeit der Middleware soweit verfügbar, Callback-Zeit, Agentenprotokoll und ungeklärte Pausen über 100 ms | | offen |
| Standprüfung BA-04 (T-05) | Bodenkontakt und Stillstand 600 s beobachtet, Untergrund dokumentiert. Ohne Kontakt definierter Wechsel und Rückkehr separat | | offen |
| T-05 · Kantenmeldungen und Befehle | Anzahl Meldungen, größte Lücke in ms, 0 Fehlalarme. Anzahl Befehle, davon 0 Bewegungsvorgaben | | offen |
| T-05 · Radodometrie | Quelle und Anzahl, Längsgeschwindigkeit und Gierrate null, größte Empfangs- und Quellzeitlücke in ms, Zeitmarken streng steigend | | offen |
| T-07, SIA-01 | Erstes positives `/cliff` bis erster Nullbefehl auf `/cmd_vel` < 50 ms mit Unsicherheit | | offen |
| IT-08, SIA-03 | Ohne ROS von Ende `0x120` bis Sperrentscheidung beider Antriebe < 20 ms mit Unsicherheit | | offen |
| IT-10 | Quellzyklen und unabhängige Referenzen vollständig. Je Signal Werte, Median ≤ 25 ms und p95 ≤ 60 ms | | offen |
| SA-15 | Zwölf Frame-Alter und Buszustand, mindestens 1 Hz unter Last | | offen |
| SIA-18 | Beide Einzelausfälle, gemeinsamer Ausfall und Rückkehr innerhalb der vorab vereinbarten Prüfbedingungen | | offen |
| IT-18 · Quellen | Pro Betriebsart genau ein Publisher. Fallzahlen Nav2 zuerst / Joystick zuerst. Beide Eingänge auch bei Sperre, nur Nullausgaben während der Sperre | | offen |
| IT-18 · Entscheidung | Direkte Antworten nach beiden Eingängen und belegte Unterdrückungen getrennt zählen. Bei Unterdrückung gleiche Publisher-ID und aufeinanderfolgende Sendenummern. Bestanden / fehlerhaft / unbelegt = 100 / 0 / 0 | | offen |
| Passiver Betrieb | Aufnahmen ohne `0x400`, `0x150`, `0x410`. Wirksame Befehlsquelle und Startkonfiguration geprüft | | offen |

### Zeitmarken je direktem Kantenversuch

Auf derselben Analysatoruhr alle fünf Zeitmarken in µs je Versuch eintragen. Die Frist gilt von Busende bis Sperre. Vorlauf und Reaktion jedes Antriebs separat ausweisen.

| Versuch | Sensor | Ende 0x120 | Sperre | PWM links null | PWM rechts null | Sperre − Bus | U | Beide gesperrt | Urteil |
|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| | | | | | | | | | offen |

## 4. G1 · CAN und Bedienung unter Last

| Prüfung | A1 ohne Objekterkennung | A2 mit Objekterkennung |
|---|---|---|
| Beginn, Ende, 600 s, Lastprotokoll | | |
| Firmware, Bitzeit und Konfiguration identisch | | |
| Verlust je ID < 0,1 %, schlechteste ID und Anhang | | |
| Δrx_over_errors und Δbus_error jeweils 0 | | |
| Kleinster SOF-Abstand beim Senderwechsel + U ≤ vereinbarte Grenze, Spur und Prüfer | | |
| Ereignisse, Logfehler und Pi-Empfangsabstand getrennt geprüft | | |
| NFA-19 je 120 s und NFA-15 getrennt ausgewiesen | | |
| T-10 Teilurteil | offen | offen |

| IT-09 und NFA-21 | Istwert, Zeitfenster und Beleg | Urteil |
|---|---|---|
| Hailo-8L, MJPEG mit Overlay, Gemini und Bedienung zeitgleich in A2 | | offen |
| Client, Verbindung, WLAN separat, steuernde Sitzung, 100/100 Zuordnungen | | offen |
| OP-12 · Maximum aller 100 Latenzen WebSocket bis `/cmd_vel` < 300 ms, U ausweisen | | offen |
| Heartbeats ≥ 5 Hz, größte Lücke ≤ 500 ms | | offen |
| 6 000 Sollwerte und 6 000 Empfangsmarken am Sensor-XIAO, 10 Hz über 600 s | | offen |
| Schweigen der steuernden Sitzung bis erster Nullbefehl < 500 ms | | offen |
| Zuschauer bleibt aktiv, Frist des Inhabers < 500 ms | | offen |
| Verbindungsabbruch, Frist des Inhabers < 500 ms | | offen |

## 5. Auswertung und Entscheidung

| Ergebnis | Befund, Beleg, Name und Datum |
|---|---|
| Ordner, separat gesicherte Prüfsummen, Markdown- und JSON-Bericht | |
| K3 technisch und fachlich getrennt | offen |
| G1 aus T-10 beider Profile und IT-09 unter Volllast | offen |
| D-01 · MCP2515 bleibt im Einsatz. Gibt es einen belegten Anlass zur Neubewertung? | |
| Fehlende Belege, Abweichungen und nächste Wiederholung | |
| Unabhängige Prüfung und Entscheidung über weiteren Projektfortschritt | offen |

Das Formular erteilt keine Fahrfreigabe. Ein synthetischer Lauf kann nur die Messwerkzeuge bestätigen.
