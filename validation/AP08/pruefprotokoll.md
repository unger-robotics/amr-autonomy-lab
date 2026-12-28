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
| Git auf Mac und Pi, Abweichungen, DBC, Werkzeugstände und SHA-256 | |
| Drive und Sensor, Build-Hashes, tatsächlicher Flashbeleg, Messmarker aktiv | |
| Pi, Kernel, Jazzy-Image und Digest, Startargumente | |
| CAN-Controller, Treiber, Overlay, Bitrate, Abtastpunkt, Zeitquanten, Abschluss | |
| Messgerät, Kanäle, Uhren, Synchronisation, Auflösung und Unsicherheit in µs | |
| IT-10-Pflichtumfang, Stichprobe und Meldefrist für SIA-18 vorab bestätigt durch | |
| Erwartete Taktüberlagerung, begründete Grenze in µs, unabhängiger Nachweis | |
| Abbruchgrund, letzte gültige Marke, betroffene Prüfungen | |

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

Je Versuch mit eigener Zeile die vier Marken auf derselben Analysatoruhr in µs eintragen. Das Ergebnis bezieht sich auf die Differenz zwischen Bus und Sperre. Vorlauf und PWM-Reaktion gesondert ausweisen.

| Versuch | Sensor | Ende 0x120 | Sperre | PWM null | Sperre − Bus | U | Beide gesperrt | Urteil |
|---|---:|---:|---:|---:|---:|---:|---|---|
| | | | | | | | | offen |

## 4. G1 · CAN und Bedienung unter Last

| Prüfung | A1 ohne Objekterkennung | A2 mit Objekterkennung |
|---|---|---|
| Beginn, Ende, 600 s, Lastprotokoll | | |
| Firmware, Bitzeit und Konfiguration identisch | | |
| Verlust je ID < 0,1 %, schlechteste ID und Anhang | | |
| Δrx_over_errors und Δbus_error jeweils 0 | | |
| Senderüberlagerung, Ereignisse und Logfehler geprüft | | |
| NFA-19 je 120 s und NFA-15 getrennt ausgewiesen | | |
| T-10 Teilurteil | offen | offen |

| IT-09 und NFA-21 | Istwert, Zeitfenster und Beleg | Urteil |
|---|---|---|
| Hailo-8L, MJPEG mit Overlay, Gemini und Bedienung zeitgleich in A2 | | offen |
| Client, Verbindung, WLAN separat, steuernde Sitzung, 100/100 Zuordnungen | | offen |
| Maximum WebSocket bis `/cmd_vel` < 300 ms | | offen |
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
