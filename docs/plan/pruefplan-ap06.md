# AP06 · Sollurteile für den lokalen CAN-Test

**27.12.2026 · [Arbeitsauftrag B3 und B8](arbeitsplan-korrekturen.md#ap06) · vor der Korrektur**

## Eingaben und Auswertung

- T-09 vergleicht `k2-dbc-v1` mit 116 und `86cebc8` mit 118 Signalen. Die 28 Nachrichten bleiben erhalten. Die zwei zusätzlichen Resetgründe belegen jeweils Bit 6 und 7 des ersten Heartbeat-Bytes. Alle Signale mit dem C-Generat, dem Firmwarepfad und den Pi-Verbrauchern abgleichen.
- IT-08 prüft Empfang, Länge, Dekodierung und grobe Rate. Keine Abnahme von G1 durch IT-08. Für 0x130 die vorzeichenbehafteten Rohwerte −32768, −1000, 0, 1000 und 32767 mit 0,001 m/s² je Schritt vergleichen. Die Gierrate hat 0,01 rad/s je Schritt.
- T-10 verwendet die Perioden, Längen und Startversätze der DBC für das gewählte Firmwarepaar. Die 600 s beginnen beim ersten Datenzeitstempel der Aufnahme. Fünf aufeinanderfolgende Fenster zu 120 s sind links geschlossen und rechts offen. Sollzahlen bleiben fest, auch wenn am Anfang oder Ende Frames fehlen. Eine isolierte 120-s-Messung liefert nur ein NFA-19-Urteil. Für G1 fehlen dann 480 s.
- Lokale Auswerteregel für den getakteten Stand ab 4.3.0 und 3.3.0. Beide Sender haben unabhängige Uhren. Ersten und letzten Heartbeat je Sender zur linearen Taktkorrektur nutzen. Höchstens 100 ppm Abweichung zulassen. Empfangszeitpunkte mit höchstens ±2 ms Abstand zum nächsten Sollplatz akzeptieren. Das ist weniger als ein halber 5-ms-Sensortakt. Den Grenzfall am Fensteranfang innerhalb der Empfangstoleranz der Startphase zuordnen. Mehrfach belegte Plätze nie gegen freie Plätze aufrechnen. Die Zuordnung zu den Teilfenstern richtet sich nach dem Sollplatz.
- Zeitstempel stammen aus `candump -L` am Pi in µs. Eine Messung braucht eine belegte Dauer und Zählerstände. Den Abstand des letzten Datenframes zum Ende mit höchstens einer Periode der schnellsten ID plus 2 ms zulassen. Die Populationsstandardabweichung der realen Empfangsabstände je periodischer ID gegen ≤ 20 % ihrer Nominalperiode prüfen. Keine Aussagen über den PID-Takt ableiten.
- Bei 0x120 und 0x141 zusätzliche Sofortmeldungen vom periodischen Anteil trennen. Nur ausdrücklich dokumentierte Ereignisfreiheit oder eine unabhängige Liste identifizierter Ereignisse erlaubt ein positives Urteil. Unklare Zuordnung ergibt INCOMPLETE. Zustandswechsel widersprechen einer ereignisfreien Aufnahme. 0x150 ist rein ereignisgesteuert.

## Gegenproben mit sonst gültigen Daten

| Eingabe | Soll |
|---|---|
| 0x200 mit 15 000, 14 986, 14 985 und 13 680 Zyklen in 600 s | G1-Verlust PASS, PASS, FAIL, FAIL. Strikt unter 0,1 %. |
| 0x141 mit 600, 599 und 0 periodischen Meldungen | PASS, FAIL, FAIL für den Verlust. Zusätzliche Ereignisse einzeln ausweisen. |
| Fehlender Zyklus und Duplikat an anderer Stelle | Verlust bleibt sichtbar. Eine gleichzeitig fehlende ID erscheint mit 100 % Verlust. |
| 0x200 in 120 s mit 30 oder 31 Verlusten | NFA-19 PASS bei genau 1 %, FAIL darüber. Jedes Fenster einzeln auswerten. |
| Zeitabweichung an und über ±2 ms, Jitter an und über 20 % | Grenzwerte eingeschlossen. Außerhalb des Zeitfensters bleibt der Sollplatz frei. |
| Zuwachs von `rx_over_errors` oder `bus_error` um eins | G1-CAN FAIL. Fehlende oder rückläufige Zähler, abgeschnittene Zeit oder unklare Ereignisse verhindern PASS. |
| K2b, A1, 4.3.0 / 3.3.0, dokumentiert ohne Ereignisse | 126 002 Frames, zwölf IDs und fünf vollständige Fenster ohne Fehlbestand. Log und Schnittstellenzähler getrennt betrachten. |

**Abschluss.** Alle Softwareprüfungen lokal, keine Messfahrt, kein Flash und keine Freigabe. SA-10 bleibt teilweise umgesetzt. A2, NFA-21 und AP07 sind außerhalb dieses Auftrags.

[Ergebnisse der lokalen Prüfung](bericht-ap06.md)
