# Arbeitsplan nach AP00 bis AP11

**28.12.2026 · Vorschlag für die nächsten Arbeitssitzungen · keine Betriebsfreigabe**

[Gesamtprüfung und Gegenproben](gesamtpruefung-ap00-ap11.md#gegenproben) · [AP00 bis AP11](arbeitsplan-korrekturen.md) · [Verbindliche Gates](phasenplan-v2.md) · [Anforderungen](../anforderungsliste-L1.md) · [Aufbau](../reference/hardware-software.md)

**Jetzt am Mac mit Schritt 1 beginnen.** Der Roboter kann bis Schritt 4 ausgeschaltet bleiben. Für den ersten Termin am Fahrzeug sind Bestandsaufnahme und Standprüfung vorgesehen. Erst für die Fahrversuche J5 braucht der AMR eine freigegebene Fahrfläche. K3 bis K10 bleiben bis zur jeweiligen Wiederaufnahme zurückgestellt.

| Begriff | Was der Roboter dabei macht | Ergebnis |
|---|---|---|
| Prüfstand | Aufgebockt, Räder frei. Messungen nach Freigabe des jeweiligen Versuchs. | Zeitspuren und Funktionsnachweise |
| **Standprüfung BA-04 (T-05)** | 10 Minuten mit Bodenkontakt, ohne Bewegungsvorgabe | Befund zu OP-11 und Fehlalarmen |
| **Fahrversuche J5** | Der AMR fährt unter Jazzy auf einer definierten Fläche. Eigene Freigabe durch Jan. | Fahr-, Brems- und Navigationsmessungen |
| **Referenzaufnahmen K7-V** | a und c im Stand, b als freigegebene Nav2-Fahrt | Drei getrennte Aufnahmen für die spätere Offline-Entwicklung |

Die Priorität gilt innerhalb des jeweiligen Zweigs. Die Schätzungen geben aktive Arbeitszeit für den ersten Durchgang an. Fehlerbehebung, Umbau und Wiederholung kommen bei Bedarf hinzu.

## Ohne Roboter

### 1 · P0 · AP08 gegen unvollständige Spuren absichern · 2–3 Stunden

- [ ] Die Gegenproben 1 und 2 aus der [Gesamtprüfung](gesamtpruefung-ap00-ap11.md#gegenproben) zuerst in [`tests/test_ap08.py`](../../tests/test_ap08.py) übernehmen. Vor der Korrektur das unerwartete PASS reproduzieren.
- [ ] Für T-05 Fehlalarme und Stillstandsbeleg in [Auswertung](../../scripts/ap08_checks.py), [Aufnahme](../../scripts/ap08_record.py) und [Protokoll](../../validation/AP08/pruefprotokoll.md) getrennt erfassen. Ein ausbleibender Befehl, eine gemessene Nullvorgabe und ein tatsächlich stehendes Fahrzeug sind verschiedene Beobachtungen.
- [ ] Für IT-18 die Reihenfolgen Joystick vor Nav2 und Nav2 vor Joystick testen. Das erwartete Verhalten bei unterdrückter Ausgabe aus [AP02](bericht-ap02.md) übernehmen. Eine Antwort vor dem zweiten Eingang belegt den Vorrang nach Eingang beider Quellen nicht.
- [ ] Die Auswertung erst nach den Negativtests korrigieren. Vollständiger Fall PASS, fehlender Beleg INCOMPLETE, beobachtete Bewegung im Stand oder falsche Quelle FAIL. Ein einziger Fehler unter 100 Fällen verhindert das Bestehen.

**Fertig**, wenn die neuen Fälle und der Bestand bestehen, die vier Konventionen geprüft sind und der AP08-Bericht die Aussagegrenzen benennt. Ein separater Commit hält diese Korrektur nachvollziehbar.

```sh
.venv/bin/python -Bm pytest -q tests/test_ap08.py tests/test_cliff_safety_node.py tests/test_dashboard_deadman.py
make check konventionen SRC=scripts/ap08_checks.py
```

### 2 · P0 · Messbarkeit und Versionsstand klären · 1–2 Stunden

- [ ] Für jeden Kanal einen Verantwortlichen, Messpunkt, Uhr, Auflösung, Unsicherheit und das Exportformat im [AP08-Protokoll](../../validation/AP08/pruefprotokoll.md) eintragen. Besonders wichtig sind das Ende von `0x120`, die Sperrentscheidung, PWM links und rechts, der Servoempfang am zweiten XIAO und der Quellzyklus beider Transportwege.
- [ ] Vorab einen kurzen Musterexport prüfen. Bei 256 Einträgen je AP07-Puffer den fortlaufenden Export oder eine unabhängige Messung entwerfen. Erst bei verlässlicher Zuordnung die lange Aufnahme planen. Die 6 000 Servoempfänge benötigen eine eigene Spur.
- [ ] Die Kandidaten für Firmware und Stack von der letzten dokumentierten Installation unterscheiden. Git-Commit, lokale Änderungen, DBC, Docker-Image, beide Binärdateien und SHA-256 im Laufblatt vorsehen. Bei Versionswechsel neue Laufkennung. Vor neuem Build klären, wie die Referenz wiederhergestellt werden kann.
- [ ] Mit Jan vor der Messung OP-12 zur maximalen Latenz, die zulässige Zeitüberlagerung der CAN-Sender und den Ausfallnachweis für SIA-18 festlegen. Dazu den [Prüfplan AP08](pruefplan-ap08.md) verwenden. Die drei Perioden für SIA-18 sind ein Vorschlag.

**Fertig**, wenn für jeden Pflichtkanal die Gewinnung der Rohdaten beschrieben oder die Lücke ausdrücklich als offen markiert ist. Die Bestandsaufnahme ist auch bei offenen Messkanälen sinnvoll. Ein fehlender Kanal sperrt die zugehörige Abnahme.

### 3 · P1 · Gegenproben für AP09 bis AP11 und GitHub · 2–4 Stunden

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

### 4 · P0 · Erste Sitzung mit Jan · etwa 45–60 Minuten

| Reihenfolge | Handlung | Abschluss oder Abbruch |
|---|---|---|
| 1 · Bestand sichern | Pi, Jazzy-Image, Startargumente, beide tatsächlich verwendeten Firmwarestände und vorhandene Rücksicherung erfassen. MCP2515, `can0`, Treiber und Bitzeit bei 1 Mbit/s dokumentieren. | Abweichungen zur [Hardwareübersicht](../reference/hardware-software.md) kennzeichnen. Beim ersten Termin keinen Versionswechsel voraussetzen. |
| 2 · Versorgung dokumentieren | Labornetzteil, Akku abgeklemmt, Kabellänge, Spannungen an beiden Enden unter Last und INA260-Strom mit Vorzeichen festhalten. | Bei fehlendem Messpunkt keine Aussage über den Spannungsabfall. Die Ladezustandsanzeige gilt nur beim Akku. |
| 3 · Standprüfung BA-04 (T-05) | Montage, Untergrund und Beleuchtung festhalten. 600 s ohne Bewegungsvorgabe mit Bodenkontakt beobachten. Zustand ohne Kontakt und Rückkehr am gesicherten Aufbau gesondert prüfen. | 0 Fehlalarme, Zeitreihe vollständig und Stillstand belegt. Bei positivem Signal, Bewegung oder ungeklärter Lücke Ursache untersuchen. Keine Weiterfahrt aus dem Standtest ableiten. |
| 4 · Daten prüfen | Rohspuren und Laufblatt sichern, am Mac auswerten. Ungeklärte Abweichungen je Messkanal markieren. | [Protokoll AP08](../../validation/AP08/pruefprotokoll.md) mit Stand und Befund ablegen. Roboter kann danach ausgeschaltet werden. |

**Energieversorgung.** Das fehlende BMS blockiert die Arbeit am Labornetzteil mit abgeklemmtem Akku nicht. Für den Akku bleiben AP03d, OP-13 und der Schutznachweis separat offen. INA260 und Dashboard liefern Mess- bzw. Schätzwerte. Bei Versorgungswechsel einen neuen Lauf beginnen.

### 5 · P1 · Prüfstand und CAN-Lastvergleich · ein bis zwei eigene Termine

- [ ] Nach Wiederaufnahme von K3 die [Reihenfolge im K3-Auftrag](../../transfer/auftrag-k3.md) beachten. Vor einem Sensor-Flash den Vergleich mit dem dokumentierten Ausgangspaar 4.3.0/3.4.1 sichern. Ein Flash oder eine Änderung des Sendeplans ist separat zu entscheiden. Nach Änderungen die betroffenen Nachweise mit dem neuen Stand wiederholen.
- [ ] **G1, T-10** mit unverändertem MCP2515 aufgebockt, A1 ohne und A2 mit Objekterkennung jeweils 600 s, getrennte Messfenster. Je periodischer Kennung < 0,1 % Verlust, Zuwachs von `rx_over_errors` und `bus_error` jeweils 0. Die fünf 120-s-Fenster nach NFA-19 mit ≤ 1 % je ID separat ausweisen. [P-CAN2-B](../../validation/P-CAN2/P-CAN2-B.md)
- [ ] **G1, IT-09 und NFA-21** in A2 mit Objekterkennung, MJPEG mit Overlay, Gemini und Bedienung gleichzeitig. 100 Befehle vollständig zuordnen, nach lokaler Arbeitsregel Maximum < 300 ms. Heartbeat ≥ 5 Hz, keine Lücke > 500 ms. 6 000 zugeordnete Servoempfänge in 600 s. Ausfallfälle unter gleicher Last getrennt prüfen, Totmann jeweils < 500 ms. WLAN und Pi-lokal getrennt kennzeichnen.
- [ ] **K3** im passenden Stand den Sensorpfad mit IT-10, die Diagnose mit SA-15/SIA-18 und den Befehlsvorrang mit IT-18 belegen. Bei aktivierter Sicherheitslogik genau ein Publisher auf `/cmd_vel`, 100/100 wirksame Vorrangfälle. Kein CAN-Fahrbefehl. Die passive Brücke aus AP07 deckt nur einen Teil des geplanten Gateways ab.
- [ ] **Stoppmessungen** gemäß [AP03](pruefplan-ap03.md) und [AP08](../../validation/AP08/README.md) trennen. T-01 nach geändertem Build wiederholen. T-07 vom Empfang des Kantensignals bis zur Nullvorgabe < 50 ms. IT-08 vom Ende des positiven `0x120` bis zur Sperrentscheidung beider Antriebe < 20 ms. Für die Standversuche nur die dafür freigegebenen Messanteile verwenden. Bremsweg und Fahranteile bleiben J5 zugeordnet.

**Ausgang.** K3 und G1 getrennt entscheiden. Fehlende Fahrzeuganteile, IT-18, BA-04 oder BA-05 offen lassen. Erst nach vollständigem K3 und bestandenem G1 mit K4 beginnen. Eine Messung auf dem Serienstand ist kein Beleg für einen späteren Kandidaten.

## Mit Roboter und Fahrfreigabe

### 6 · P1 · Fahrversuche J5 unter Jazzy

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

- **Autonomes Fahren im Raum, AP11.** Am Mac [Schaffraneks Wegvergleich, ACDC und Winner (2024)](bericht-ap11.md#lernweg) an derselben Querung verbinden. Zulässige Wege ab demselben Wartepunkt vergleichen, bei fehlender Prognose im Modell anhalten. Der KLT ist ein Anwendungsbeispiel. K7-V kann nach Wiederaufnahme die Szenen a und c im Stand getrennt von b sammeln. Erst nach Prüfung aller drei [Referenzaufnahmen](../../planung/testanleitung_k7v.md) die Zuordnung zum Tag entscheiden. K7 benötigt D-03/D-04, VZ-8 und die Festlegung von FA-31/32. Für K8a/b und K9a–c gelten die [Einzelkriterien](pruefplan-ap11.md).
- **K4 und G2, AP09.** Nach Schritt 5 und erforderlichen Fahranteilen von Schritt 6 den Schattenpfad am Prüfstand prüfen. Die serielle Quelle bleibt wirksam. IT-10, T-14, T-15 und IT-18 belegen. T-11 als Gate-Erweiterung bleibt ein Vorschlag.
- **K5, G3, K6 und Z1, AP10.** Nach G2 die fünf Betriebsarten am Prüfstand mit IT-11 prüfen. Bodenversuche gesondert freigeben. G3 verlangt IT-02, IT-03 und IT-06 über CAN. Erst danach SV-04 für K6 mit zehn kollisionsfreien Anfahrten und bestätigtem Rückweg ohne Flash belegen.
- **K10 und Z2, AP11.** Vor Beschaffung VZ-3 entscheiden. G4 verlangt T-13 mit echter Hardware, K8a und K6. Die reale Fusion braucht zusätzlich K8b und die Wiederholung von FA-23. SV-05 getrennt vom Simulator dokumentieren. FA-28/IT-17 bleiben reserviert.

**Ablage je Termin.** Laufkennung, Stand, Freigabe, Rohdatenpfad, Prüfsummen, Soll/Ist, Abweichungen und nächste Entscheidung im jeweiligen Formular speichern. Rohdaten außerhalb von Git aufbewahren. In den Gesamtstand nur geprüfte Nachweise mit belegter Herkunft übernehmen.
