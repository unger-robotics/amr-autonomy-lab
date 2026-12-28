# P-CAN3 · Protokoll AP10a bis AP10c

**Leervorlage · keine Messwerte · keine Freigabe**

[Ablauf und Datenvertrag](ap10.md) · [Prüfkriterien](../../docs/plan/pruefplan-ap10.md) · [Betriebsarten und Zeitketten](../../docs/anforderungsliste-L1.md)

Diese Vorlage je Versuchsreihe in den Messordner kopieren. Pro Phase, Wiederholung, Fahrtrichtung und Aufbau eigene Zeitmarken und Rohbelege führen. Die Zeilen unten fassen die Einzelversuche zusammen. Fehlende Messungen, abgebrochene Versuche und Grenzüberlappungen bleiben offen.

## Versuchsrahmen

| Angabe | Eintrag |
|---|---|
| Datum, Prüfer, Gegenprüfung, Versuchsort, Lauf-ID, künstlich oder aufgenommen | — |
| G2 und Freigabe des Prüfstands mit Belegen | offen |
| IT-11 auf dem Prüfstand, Freigabe für die Fahrversuche J5 und für den geprüften CAN-Betrieb | offen |
| G3 vor K6 mit Freigabe und dokumentiertem Umfang | offen |
| Pi-Image, Git, Gateway, DBC, Drive- und Sensor-Build, Boot-IDs und Prüfsummen | — |
| Pi 5 mit MCP2515, SPI, CAN-Bitrate, Treiber, beide XIAO, Busfehler vor und nach Lauf | — |
| Netzteil, Akku abgeklemmt, Leitungslänge in m, Spannung an Quelle und Fahrzeug in V, Kabelzug | — |
| Alternativ Akku, OP-13, INA260 in V und A, Dashboard-Schätzung in % | — |
| Uhr und Taktursprung je Versuch, Auflösung, Drift, Abgleich und konservatives U in µs | — |
| Pinbelegung, Zeitmarker, Messmittel, Kalibrierung, Nulltoleranzen für v und ω, Haltezeit | — |
| Rohbeleg je Teilversuch, Export, SHA-256, Abbruchbedingung, Ereignisse | — |

## AP10a · IT-11 im Stand

Je Moduspaar Ausgang, Anforderung, Bestätigung, Stillstand, Störung, erreichten Modus und Quelle am Regler aufzeichnen. Zulässige Wege laut L1 § 13.2. Die Tabelle ergibt keinen Ersatz für die 25 Einzelpaare.

| Modus | Erwartung | Beleg und Befund |
|---|---|---|
| SERIAL_REFERENCE | Nur seriell, 500 ms. Vor erstem 0x120 übrige Sperren aktiv | offen |
| CAN_SHADOW | Nur seriell, frischer CAN-Befehl überbrückt keinen Ausfall | offen |
| CAN_PRIMARY | Nur CAN, 300 ms, keine Fahrt vor frischer Kantenfreimeldung | offen |
| SERVICE | Antrieb gesperrt, Ein- und Austritt über Referenz im Stillstand | offen |
| FAILSAFE | Ereignis statt Anforderung, keine automatische Rückkehr. Ursache beseitigt, bestätigt entriegelt, neuer Befehl | offen |

| Fall | Start und Prüfpunkt | Termin | Messwert ± U, Beleg, Urteil |
|---|---|---|---|
| SIA-17 seriell | Versand bis beide PWM null, je Referenz und Schatten, jeweils mit und ohne Odometriebestätigung | ≤ 700 ms | offen |
| SIA-17 CAN | Letzter gültiger 0x400 bis beide PWM null | ≤ 350 ms | offen |
| SIA-21 | Letzter ROS-Versand, gültiger Empfang, Null auf Bus und beide PWM null | 300 ms ab Empfang, ≤ 350/400 ms ab Versand | offen |
| SIA-12 | Letzter 0x120 bis beide PWM null, vorwärts, rückwärts, links und rechts drehen | ≤ 250 ms | offen |
| SIA-13 | Ende 0x160 ohne Pi-Anwendung und Agent bis beide Motorpins null | ≤ 50 ms | offen |
| SIA-13 | Gleiches Ereignis bis Aktorsperre XIAO #2 | ≤ 50 ms | offen |
| SIA-14 | 0x141 ohne Agent, Buskennung, Datenbyte und Zeit festhalten | Abschaltcode 1 sichtbar | offen |

**Einzelnachweis** je Versuch mit unveränderter Rohspur. Auslöser, Empfang, Entscheidung, gegebenenfalls Ersatznull, linker und rechter Pin sowie Sensoraktor jeweils mit Zeitpunkt in µs protokollieren. Die gemeinsame Zeitgrenze und das eigene Abschaltbudget ≤ 50 ms getrennt prüfen. Den schlechtesten Messwert einschließlich U und die Zahl fehlender Wiederholungen berichten.

## AP10b · Boden und G3

| Fall | Kriterium | Messwert, Beleg und Urteil |
|---|---|---|
| IT-11, NFA-18 | Aus 0,2 m/s bis v = 0 und ω = 0, beide Räder. Seriell ≤ 900 ms, CAN ≤ 550 ms, ab PWM null ≤ 200 ms | offen |
| NFA-14 · Paarung | Je Befehl genau ein Wirkmarker pro Motor. Anzahl der Mehrfachzuordnungen links und rechts jeweils 0 | offen |
| NFA-14 | Pi-Ausgabe bis späterer wirksamer Pinwechsel, Anzahl Paare, Rang, p95 ≤ 40 ms mit U | offen |
| IT-02 | Durchgehende Drehung um 360°, Fehlerbetrag < 5° | offen |
| IT-03 | 1 m, Driftbetrag < 50 mm, Richtungsfehlerbetrag < 5° | offen |
| IT-06 | WP1 bis WP4 in odom vor Weiterdrehen je ≤ 0,03 m und ≤ 0,05 rad | offen |
| Je Fahrt | Transport CAN, aktive Sicherheitslogik, Modi, Ausfälle, Eingriffe und Abbruchstatus | offen |
| G3 | Bisherige Kriterien IT-02/03/06. Ergänzungsvorschlag getrennt entscheiden | offen |

| IT-06 | Sollpose x, y, ψ in m, m, rad | Istpose vor Drehung in odom | xy-Fehler in m | Gierfehler in rad | Beleg und Urteil |
|---|---|---|---|---|---|
| WP1 | — | — | — | — | offen |
| WP2 | — | — | — | — | offen |
| WP3 | — | — | — | — | offen |
| WP4 | — | — | — | — | offen |

## AP10c · K6, SV-04 und FA-29

| Fall | Beobachtung | Messwert, Beleg und Urteil |
|---|---|---|
| Betrieb | Genau ein Gateway, beide ECUs exklusiv CAN, keine USB-Betriebsdaten, Versorgung beider XIAO belegt | offen |
| SERVICE | micro-ROS aktiv, Antrieb gesperrt | offen |
| Rückkehr | Zwei bestätigte Schritte über CAN_SHADOW zur seriellen Referenz, kein Flashen und kein Neubau | offen |
| FA-10 | Zehn festgelegte Ziele mit je eigener Fahrt-ID, Rohspur, erreicht und kollisionsfrei | offen |
| SA-21 | 0x410, Pan und Tilt in 0,1°, Geschwindigkeit als Rohwert, Zählerverlauf, CRC, Annahme durch Sensor-ECU | offen |
| FA-29 | Endpunkt vor dem Versuch festgelegt und dokumentiert. Vorschlag < 300 ms vom Bedienbefehl zum ersten wirksamen Stellimpuls | offen |
| Pan allein, Tilt allein, beide | Je Achse Befehl, Bus, erster Impuls, Bewegung und Ziel in µs. Reihenfolge prüfen | offen |

| Fahrt | Ziel-ID laut Plan | Spur und Fahrt-ID | CAN und Sicherheitslogik | Ziel erreicht | Kollision | Urteil |
|---|---|---|---|---|---|---|
| 01 | — | — | — | — | — | offen |
| 02 | — | — | — | — | — | offen |
| 03 | — | — | — | — | — | offen |
| 04 | — | — | — | — | — | offen |
| 05 | — | — | — | — | — | offen |
| 06 | — | — | — | — | — | offen |
| 07 | — | — | — | — | — | offen |
| 08 | — | — | — | — | — | offen |
| 09 | — | — | — | — | — | offen |
| 10 | — | — | — | — | — | offen |

| Versuch | Kommando in µs | Bus in µs | Impuls in µs | Bewegung in µs | Ziel in µs | U in µs | Befund |
|---|---|---|---|---|---|---|---|
| Pan | — | — | — | — | — | — | offen |
| Tilt | — | — | — | — | — | — | offen |
| Doppelbefehl, Pan | — | — | — | — | — | — | offen |
| Derselbe Befehl, Tilt | — | — | — | — | — | — | offen |

**Auswertung und Entscheidung.** Werkzeugurteil, offene Messlücken, Abweichungen, Wiederholungsbedarf und Gegenprüfung getrennt festhalten. G2, IT-11, J5, G3, SV-04, Z1 und Fahrfreigabe bleiben bis zur jeweiligen dokumentierten Entscheidung offen.
