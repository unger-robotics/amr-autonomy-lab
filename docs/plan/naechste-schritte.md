# Arbeitsplan nach AP00 bis AP11

**28.12.2026 · Jetzt Schritt 1 am Mac. Der Roboter kann ausgeschaltet bleiben.**

| Frage | Maßgebliche Unterlage |
|---|---|
| Was soll der AMR leisten und wie wird es gemessen? | [Anforderungsliste L1](../anforderungsliste-L1.md) mit Projektziel, Grenzwerten, Tests und Nachweisstand |
| Wann darf ein Ausbaupaket beginnen? | [Phasenplan](phasenplan-v2.md#paketstand) mit Voraussetzungen und [Gates](phasenplan-v2.md#gates) |
| Was ist als Nächstes zu tun? | Dieser Arbeitsplan. Der [Korrekturauftrag AP00–AP11](arbeitsplan-korrekturen.md) enthält die Details und die [Gesamtprüfung](gesamtpruefung-ap00-ap11.md#gegenproben) die fünf Gegenproben. |

**Reihenfolge.** Zuerst 1 und 2 am Mac, dann 4 am Fahrzeug nach Freigabe der Standprüfung. Schritt 3 kann parallel laufen. Für Schritt 5 muss K3 wieder aufgenommen werden. Schritt 6 erfordert Jans gesonderte Fahrfreigabe. K3 bis K10 sind zurückgestellt. Zeitangaben sind Schätzungen pro Durchgang.

**Beispiel für Schritt 3.** Ein Transportwagen quert den Weg. [FA-20 bis FA-22](../anforderungsliste-L1.md) führen über K9a–c zu [AP11](arbeitsplan-korrekturen.md#ap11). Für die Gegenprobe müssen zehn unterschiedliche Modellfälle nachweisbar sein. [Bezug zu den Abbildungen im Handbuch](verzahnung-leitbuch-winner.md#abbildungen)

## Ohne Roboter

### 1 · AP08 gegen unvollständige Spuren absichern · 2–3 Stunden

- [ ] Die [Gegenproben 1 und 2](gesamtpruefung-ap00-ap11.md#gegenproben) in [test_ap08.py](../../tests/test_ap08.py) übernehmen. Zuerst beide fehlerhaften PASS reproduzieren.
- [ ] [Aufnahme](../../scripts/ap08_record.py), [Auswertung](../../scripts/ap08_checks.py) und [Protokoll](../../validation/AP08/pruefprotokoll.md) gemeinsam korrigieren.

| Prüfziel | Negativtest | Erwartetes Urteil für die Korrektur |
|---|---|---|
| OP-11 → BA-04 → T-05 | Keine Kantenmeldung mit Wert `true`, aber kein unabhängiger Stillstandsbeleg | Fehlalarmzahl separat ausweisen. Standprüfung INCOMPLETE bei fehlendem Beleg, FAIL bei beobachteter Bewegung oder Fehlalarm. |
| SIA-15 → K3 → IT-18 | Beide Eingangsreihenfolgen prüfen. Eine Ausgabe vor dem zweiten Eingang beweist noch keinen Vorrang. | Nach dem Konflikt die Entscheidung oder die [beabsichtigte Unterdrückung](bericht-ap02.md#d10) im vollständigen Beobachtungsfenster belegen. Lücke ergibt INCOMPLETE, falsche Quelle FAIL. |

**Fertig**, wenn beide vollständigen Positivfälle bestehen, ein einzelner Fehler unter 100 Konflikten das Bestehen verhindert und die bisherigen Tests grün bleiben. Die vier [Konventionen](konventionen/) prüfen, [AP08-Bericht](bericht-ap08.md) ergänzen und die Korrektur separat committen.

```sh
.venv/bin/python -Bm pytest -q tests/test_ap08.py tests/test_cliff_safety_node.py tests/test_dashboard_deadman.py
make check konventionen SRC=scripts/ap08_checks.py
```

### 2 · Messbarkeit und Versionsstand klären · 1–2 Stunden

- [ ] Für jeden Kanal einen Verantwortlichen, Messpunkt, Uhr, Auflösung, Unsicherheit und das Exportformat im [AP08-Protokoll](../../validation/AP08/pruefprotokoll.md) eintragen. Besonders wichtig sind das Ende von `0x120`, die Sperrentscheidung, PWM links und rechts, der Servoempfang am zweiten XIAO und der Quellzyklus beider Transportwege.
- [ ] Vorab einen kurzen Musterexport prüfen. Bei 256 Einträgen je AP07-Puffer den fortlaufenden Export oder eine unabhängige Messung entwerfen. Erst bei verlässlicher Zuordnung die lange Aufnahme planen. Die 6 000 Servoempfänge benötigen eine eigene Spur.
- [ ] Die Kandidaten für Firmware und Stack von der letzten dokumentierten Installation unterscheiden. Git-Commit, lokale Änderungen, DBC, Docker-Image, beide Binärdateien und SHA-256 im Laufblatt vorsehen. Bei Versionswechsel neue Laufkennung. Vor neuem Build klären, wie die Referenz wiederhergestellt werden kann.
- [ ] Mit Jan vor der Messung OP-12 zur maximalen Latenz, die zulässige Zeitüberlagerung der CAN-Sender und den Ausfallnachweis für SIA-18 festlegen. Dazu den [Prüfplan AP08](pruefplan-ap08.md) verwenden. Die drei Perioden für SIA-18 sind ein Vorschlag.

**Fertig**, wenn für jeden Pflichtkanal die Gewinnung der Rohdaten beschrieben oder die Lücke ausdrücklich als offen markiert ist. Die Bestandsaufnahme ist auch bei offenen Messkanälen sinnvoll. Ein fehlender Kanal sperrt die zugehörige Abnahme.

### 3 · Gegenproben für AP09 bis AP11 und GitHub · 2–4 Stunden

| Arbeit | Abnahme vor dem jeweiligen Nachweis |
|---|---|
| [AP09](../../validation/P-CAN3/README.md) · Gegenprobe 3 | Takt und Latenz einer gemeinsamen Versuchsreihe anhand von Lauf, Boot, Zyklus und Zeitfenster verbinden. Eine 10-Hz-Vergleichsreihe darf keine Latenzaussage für 50 Hz liefern. Getrennte Reihen bleiben separat auswertbar. |
| [AP10](../../validation/P-CAN3/ap10.md) · Gegenprobe 4 | Doppelte Wirkmarker vor der p95-Bildung erkennen. Eindeutige Paarung beider Motoren mit jedem Befehl nachweisen. Nur eine vollständige Serie erreicht ein positives Urteil. |
| [AP11](../../validation/P-AD2/ap11.md) · Gegenprobe 5 | Im Modell jede vorgegebene Querung genau einmal belegen. Neun Kopien eines Laufs ergeben keine vollständige Serie. Die Kollision zwischen Stützstellen muss weiterhin erkannt werden. |
| [GitHub Actions](../../.github/workflows/can-dbc-check.yml) | Pfadfilter für reine Änderungen an `scripts/ap*.py` für Push und Pull Request ergänzen und mit einem gezielten Skript-Diff prüfen. Lokale Rohdaten bleiben außerhalb von Git. |

**Fertig**, wenn jede Gegenprobe ein eigenes Testurteil hat. Die Korrekturen lassen sich unabhängig vom ersten Robotertermin planen.

```sh
.venv/bin/python -Bm pytest -q tests/test_ap09.py tests/test_ap10.py tests/test_ap11.py
make test-cpp FALL=Ap10Mode
.venv/bin/python -B scripts/check_traceability.py
make check konventionen
make test
```

## Mit Roboter, ohne Fahrt

### 4 · Erste Sitzung mit Jan · etwa 45–60 Minuten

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
