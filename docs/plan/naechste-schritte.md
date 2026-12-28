# Arbeitsplan nach AP00 bis AP11

**28.12.2026 · Schritte [1](bericht-ap08.md#schritt-1), [2](bericht-ap08.md#schritt-2) und [3](gesamtpruefung-ap00-ap11.md#schritt-3) am Mac abgeschlossen · [Schritt 4](bericht-ap08.md#schritt-4) teilweise durchgeführt · 600 s am Boden offen**

| Frage | Maßgebliche Unterlage |
|---|---|
| Was soll der AMR leisten und wie wird es gemessen? | [Anforderungsliste L1](../anforderungsliste-L1.md) mit Projektziel, Grenzwerten, Tests und Nachweisstand |
| Wann darf ein Ausbaupaket beginnen? | [Phasenplan](phasenplan-v2.md#paketstand) mit Voraussetzungen und [Gates](phasenplan-v2.md#gates) |
| Was ist als Nächstes zu tun? | Dieser Arbeitsplan. Der [Korrekturauftrag AP00–AP11](arbeitsplan-korrekturen.md) enthält die Details und die [Gesamtprüfung](gesamtpruefung-ap00-ap11.md#gegenproben) die fünf Gegenproben. |

**Reihenfolge.** Die lokalen Gegenproben sind abgeschlossen. In Schritt 4 war nur die Vorprobe auf dem Bock freigegeben. Die Standprüfung am Boden braucht einen gesonderten Termin. Für Schritt 5 muss K3 wieder aufgenommen werden. Schritt 6 erfordert Jans gesonderte Fahrfreigabe. K3 bis K10 sind zurückgestellt. Zeitangaben sind Schätzungen pro Durchgang.

**Beispiel für Schritt 3.** Ein Transportwagen quert den Weg. [FA-20 bis FA-22](../anforderungsliste-L1.md) führen über K9a–c zu [AP11](arbeitsplan-korrekturen.md#ap11). Für die Gegenprobe müssen zehn unterschiedliche Modellfälle nachweisbar sein. [Bezug zu den Abbildungen im Handbuch](verzahnung-leitbuch-winner.md#abbildungen)

## Ohne Roboter

### 1 · AP08 · Stillstand und Befehlsvorrang

- [x] Beide falschen PASS aus den [Gegenproben 1 und 2](gesamtpruefung-ap00-ap11.md#gegenproben) reproduziert und mit [Regressionstests](../../tests/test_ap08.py) abgesichert.
- [x] [Aufnahme](../../scripts/ap08_record.py), [Auswertung](../../scripts/ap08_checks.py), [Testdaten](../../scripts/ap08_demo.py) und [Protokoll](../../validation/AP08/pruefprotokoll.md) abgeglichen.

| Prüfziel | Ergebnis am Mac |
|---|---|
| OP-11 → BA-04 → T-05 | 0 Fehlalarme ohne Stillstandsbeleg ergeben INCOMPLETE. Bewegung, Bewegungsvorgabe oder Fehlalarm ergeben FAIL. |
| SIA-15 → K3 → IT-18 | Beide Eingangsreihenfolgen geprüft. Ein einziger unbelegter oder falscher Vorrangfall unter 100 verhindert PASS. |

Die [Prüfergebnisse und Grenzen](bericht-ap08.md#schritt-1) gelten für die Messwerkzeuge. K3, G1 und die Freigabe am Fahrzeug bleiben offen.

### 2 · AP08 · Messbarkeit und Versionsstand

- [x] [Messstellen und Rollen](../../validation/AP08/pruefprotokoll.md) je Kanal mit Uhr, Zeitraster, Unsicherheit, Datei und offenen Belegen erfasst.
- [x] Sechs kurze synthetische Dateien exportiert und importiert. [Fortlaufende Aufnahme](../../validation/AP08/README.md) für AP07 entworfen. Der zweite XIAO braucht eine eigene Spur für alle 6 000 Servoempfänge.
- [x] [Installationsstand und lokale Kandidaten](bericht-ap08.md#schritt-2) getrennt, Mac-Dateien gesichert und Rücklesen geprüft. Jeder Versionswechsel erhält eine neue Laufkennung.
- [x] OP-12 ist entschieden. Das Maximum der 100 zugeordneten Befehlslatenzen muss unter 300 ms liegen. Für die CAN-Sender ist eine unabhängige Messung erforderlich. Drei Sekunden bleiben ein Vorschlag für SIA-18.

**Offen am Fahrzeug.** Schritt 4 sichert beide Flashbelege. Vor einem Neubau den Rückweg einschließlich Jazzy-Image und Buildoptionen vervollständigen. Reale Messkanäle und Uhren prüfen. Nach kurzer CAN-Vorprobe den Grenzwert vor A1/A2 festlegen. Meldefrist für SIA-18 vor dem Nachweis bestätigen. Fehlende Belege sperren die jeweilige Abnahme.

### 3 · Gegenproben für AP09 bis AP11 und GitHub

| Arbeit | Ergebnis am Mac |
|---|---|
| [AP09](../../validation/P-CAN3/README.md) · Gegenprobe 3 | 50 Hz am Bus und 10 Hz im Vergleich bleiben getrennt auswertbar. T-11 gemeinsam INCOMPLETE. Die vollständige Reihe mit 300 zugeordneten Zyklen besteht. |
| [AP10](../../validation/P-CAN3/ap10.md) · Gegenprobe 4 | Bereits ein doppelter Wirkmarker links oder rechts führt zu INCOMPLETE ohne p95. Zeitgleiche Reaktionen beider Motoren sind zulässig. |
| [AP11](../../validation/P-AD2/ap11.md) · Gegenprobe 5 | Neun Kopien ergeben 1/10 passende Modellfälle und INCOMPLETE. Eine Kollision zwischen Stützstellen ergibt FAIL. |
| [GitHub Actions](../../.github/workflows/can-dbc-check.yml) | Beide Pfadfilter für `scripts/ap*.py` geprüft. Der [reine Skript-Push](https://github.com/unger-robotics/amr-autonomy-lab/actions/runs/52368755360) hat die Hosttests ausgelöst. |

[Prüfergebnisse und Grenzen](gesamtpruefung-ap00-ap11.md#schritt-3) · Die lokalen Tests ändern keine Freigabe.

```sh
.venv/bin/python -Bm pytest -q tests/test_ap09.py tests/test_ap10.py tests/test_ap11.py tests/test_workflow_paths.py
make test-cpp FALL=Ap10Mode
.venv/bin/python -B scripts/check_traceability.py
make check konventionen
make test
```

## Mit Roboter, ohne Fahrt

### 4 · Bestandsaufnahme und Standprüfung BA-04

**28.12.2026 · teilweise erledigt.** [Bestand und aufgebockte Vorprobe](bericht-ap08.md#schritt-4) sind dokumentiert. Der Kartenwechsel ergab `false → true → false`. Die [Offline-Diagnose](bericht-ap08.md#zeitluecken) belegt zwei fehlende Odometriewerte in A. Auch mit einem Beobachter bleiben Pausen über 100 ms. Als Nächstes bei gesonderter Freigabe kurz im Stand den Eingang in der Middleware mit dem Callback vergleichen und die Agentenprotokolle prüfen. Bei ungeklärten Lücken den Bodenlauf zurückstellen. Für den Bodenlauf eine neue Kennung und `ground` verwenden. Das Fahrzeug blieb aufgebockt. Schritt 5 hat nicht begonnen.

| Reihenfolge | Handlung | Abschluss oder Abbruch |
|---|---|---|
| 1 · Bestand sichern | Pi, Jazzy-Image, Startargumente, beide tatsächlich verwendeten Firmwarestände und vorhandene Rücksicherung erfassen. MCP2515, `can0`, Treiber und Bitzeit bei 1 Mbit/s dokumentieren. | Abweichungen zur [Hardwareübersicht](../reference/hardware-software.md) kennzeichnen. Beim ersten Termin keinen Versionswechsel voraussetzen. |
| 2 · Versorgung dokumentieren | Labornetzteil, Akku abgeklemmt, Kabellänge, Spannungen an beiden Enden unter Last und INA260-Strom mit Vorzeichen festhalten. | Bei fehlendem Messpunkt keine Aussage über den Spannungsabfall. Die Ladezustandsanzeige gilt nur beim Akku. |
| 3 · Standprüfung BA-04 (T-05) | Montage, Untergrund und Beleuchtung festhalten. 600 s ohne Bewegungsvorgabe mit Bodenkontakt beobachten. Zustand ohne Kontakt und Rückkehr am gesicherten Aufbau gesondert prüfen. | 0 Fehlalarme, Zeitreihe vollständig und Stillstand belegt. Bei positivem Signal, Bewegung oder ungeklärter Lücke Ursache untersuchen. Keine Weiterfahrt aus dem Standtest ableiten. |
| 4 · Daten prüfen | Rohspuren und Laufblatt sichern, am Mac auswerten. Ungeklärte Abweichungen je Messkanal markieren. | [Protokoll AP08](../../validation/AP08/pruefprotokoll.md) mit Stand und Befund ablegen. Roboter kann danach ausgeschaltet werden. |

**Energieversorgung.** Das fehlende BMS blockiert die Arbeit am Labornetzteil mit abgeklemmtem Akku nicht. Für den Akku bleiben AP03d, OP-13 und der Schutznachweis separat offen. INA260 und Dashboard liefern Mess- bzw. Schätzwerte. Bei Versorgungswechsel einen neuen Lauf beginnen.

### 5 · Prüfstand und CAN-Lastvergleich · ein bis zwei eigene Termine

Nach Wiederaufnahme von K3 den Roboter aufbocken. Den [K3-Auftrag](../../transfer/auftrag-k3.md) und die [Prüfkriterien AP08](arbeitsplan-korrekturen.md#ap08) verwenden. Eine Änderung der Firmware erfordert eine eigene Entscheidung und die Wiederholung der betroffenen Messungen.

| Prüfen | Beleg und Entscheidung |
|---|---|
| CAN-Empfang am vorhandenen MCP2515 vor einem Sensor-Flash | [P-CAN2-B](../../validation/P-CAN2/P-CAN2-B.md) mit demselben Firmwarepaar, zuletzt 4.3.0/3.4.1. A1 ohne und A2 mit Objekterkennung jeweils 600 s. NFA-19 und die strengere G1-Grenze separat auswerten. |
| Bedienung unter gleichzeitiger Last | IT-09 in A2 mit MJPEG/Overlay, Gemini und Bedienung. 100 Befehle und 6 000 Servoempfänge zuordnen. Heartbeat und Ausfälle prüfen. WLAN und Pi-lokal trennen. |
| Sensorpfad und Befehlsvorrang | IT-10, SA-15, SIA-18 und IT-18 am konkreten Stand belegen. Genau ein Publisher auf `/cmd_vel`, 100/100 Vorrangfälle. Kein CAN-Fahrbefehl. |
| Stoppfunktionen | [AP03](pruefplan-ap03.md) und [AP08](../../validation/AP08/README.md) nach Messpunkt trennen. T-01 nach geändertem Build wiederholen. T-07 und IT-08 am Prüfstand nur im freigegebenen Umfang. Bremsweg und Fahranteile gehören zu J5. |

**Vor K4** den Abschluss von K3 und das Ergebnis von G1 getrennt dokumentieren. D-07 zur Aufteilung der Kommandos und D-10 zur manuellen Rückgabe klären. Fehlende Fahranteile bleiben bis Schritt 6 offen.

## Mit Roboter und Fahrfreigabe

### 6 · Fahrversuche J5 unter Jazzy

Jan gibt den konkreten Fahrversuch und die Fläche frei. Den [Jazzy-Stand](arbeitspaket-jazzy-migration.md), die vorherigen Prüfstandsergebnisse, die Abbruchmöglichkeit und den vorgesehenen Messaufbau festhalten. Kabelbetrieb ist vorgesehen. Zug oder Kontakt des Kabels markieren und den beeinflussten Lauf wiederholen. Bei unklarer Befehlsquelle, ausgefallener Schutzfunktion oder ungeklärtem Kantensignal die Reihe unterbrechen.

| Reihenfolge | Auswertung | Kriterium |
|---|---|---|
| 1 | Kantenstopp und Bremsweg, dazu offene Fahranteile von AP08 | Zeit und Strecke getrennt erfassen. Vergleich nur mit demselben Messpunkt. |
| 2 | IT-02, IT-03 | 360° mit Fehler < 5°. Über 1 m Drift < 5 cm und Richtungsfehler < 5°. |
| 3 | IT-05 und IT-06 | Vier Ziele jeweils ≤ 0,03 m und ≤ 0,05 rad. Nav2 in `map` und Quadratfahrt in `odom` getrennt. Für FA-10 zehn kollisionsfreie Ziele separat belegen. |
| 4 | K7-V, Szene `b_nav2` | Nach eigener Freigabe 60 s mit dokumentiertem Ziel und Referenzweg. Der Fahrer setzt das Ziel. |
| 5 | IT-07 als eigene Versuchsreihe | Nach Analyse von Fahrt 9 zehn geplante Versuche. Mindestens acht Erfolge und **jeder Erfolg mit ungerundetem absolutem Versatz < 2 cm**. Ein Ausreißer verhindert das Bestehen. |

Die Fahrten des Referenzstands liefern Vergleichswerte. G3 erfordert die geforderte Wiederholung **über CAN**. Das Andocken ist eine eigene Untersuchung an einer Station ohne Ladefunktion.

## Parallel und anschließend

| Arbeitszweig | Nächster Übergang |
|---|---|
| [AP11 · autonomes Fahren](bericht-ap11.md#lernweg) | Am Mac mit Schaffranek, ACDC und Winner (2024) zulässige Wege ab demselben Wartepunkt vergleichen. Bei fehlender Prognose im Modell anhalten. Nach Wiederaufnahme [K7-V](../../planung/testanleitung_k7v.md) mit a und c im Stand und b unter J5 aufnehmen. Alle drei Aufnahmen vor Zuordnung zum Tag prüfen. D-03, D-04, VZ-8 und die Vorschläge FA-31/32 in K7 klären. |
| [AP09 · K4 und G2](arbeitsplan-korrekturen.md#ap09) | Nach K3 und G1 den CAN-Schattenpfad prüfen. Allein die serielle Referenz wirkt. T-11 als Zusatz zu G2 bleibt ein Vorschlag. |
| [AP10 · K5 bis K6](arbeitsplan-korrekturen.md#ap10) | Nach G2 alle fünf Modi mit IT-11 am Prüfstand prüfen. CAN-Fahrten separat freigeben. Erst nach G3 mit SV-04 und dokumentierter Systemabnahme Z1 abschließen. |
| [AP11 · K8a bis K10](pruefplan-ap11.md) | Wahrnehmung, Umfeldmodell, Prognose, Manöver und Trajektorie einzeln prüfen. Vor Beschaffung VZ-3 entscheiden. G4 und die reale Fusion getrennt bewerten. Für Z2 den realen SV-05 gesondert dokumentieren. |

**Je Versuch** die Laufkennung, Freigabe, Versionen, Rohdatenpfade, Prüfsummen, Soll/Ist und Entscheidung im jeweiligen Formular festhalten. Rohdaten außerhalb von Git ablegen. Bei Abweichung die Ursache eingrenzen und denselben Test wiederholen. Nur geprüfte Belege in L1 übernehmen.
