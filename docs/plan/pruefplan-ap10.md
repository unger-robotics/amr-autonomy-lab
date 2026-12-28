# AP10 · Prüfplan für K5, G3 und K6

**Soll vor Implementierung · 27.12.2026 · rein lokal**

[Arbeitsauftrag](arbeitsplan-korrekturen.md#ap10) · [AP03 und Messunsicherheit](pruefplan-ap03.md) · [AP09](bericht-ap09.md) · [Ablauf](../../validation/P-CAN3/ap10.md) · [Ergebnisse](bericht-ap10.md)

Der Mac prüft ein isoliertes C++-Modell und künstliche Dateien. Die Zielsoftware, beide Steuergeräte und das Fahrzeug bleiben unverändert. Eintritt in K5 erst nach G2. Prüfstand und Boden benötigen getrennte Freigaben. Der Auswerter darf keine davon erteilen.

| Stufe | Soll | Wirksame Gegenprobe |
|---|---|---|
| AP10a · IT-11, SIA-11 | Alle 25 Moduspaare einschließlich verweigerter Wechsel prüfen. Nur bestätigte Nachbarn. SERVICE nur im Stillstand über SERIAL_REFERENCE. Nur nach Wegfall der Ursache aus FAILSAFE in einen bestätigten Fahrmodus und erst mit frischem Befehl wieder anfahren. | Unbestätigte Wahl, weiterhin aktive Ursache, alte und fremde Befehle, beide Quellen frisch oder keine. |
| AP10a · SIA-04/12/17 | Seriell in Referenz und Schatten 500 ms, CAN in PRIMARY 300 ms, Kante 200 ms. Alter ab gültigem Empfang beim ersten fälligen 10-ms-Takt auswerten. Kein automatischer Rückfall. | Vor, auf und nach der Grenze, Überlauf der Millisekundenuhr, nie empfangener, defekter oder ausgefallener Kantenframe. In PRIMARY vor erster frischer Freimeldung sperren. |
| AP10a · SIA-17/21 | Beide Motor-PWM am Pin bis 700 ms seriell mit und ohne Bestätigung, 350 ms bei CAN-Ausfall, 250 ms bei Kantenverlust. Bei ROS-Ausfall ab 300 ms am Gateway Null senden, bis 350 ms am Bus und bis 400 ms beide PWM null. | Langsameres Rad entscheidet. Meldung 0x220 reicht nicht. Eine gültige Ersatznull löst keinen Quelltimeout aus. |
| AP10a · SIA-13/14 | 0x160 ohne Pi-Anwendung und Agent bis beide Motoren und Sensoraktoren gesperrt sind, je ≤ 50 ms. 0x141 separat ohne Agent am Bus. | Zweite ECU verspätet, falscher Frame, ungültige CRC, verbundener Agent oder fehlende Sperrwirkung. |
| AP10b · NFA-18/14 | Ab 0,2 m/s mechanisch v und ω null, seriell ≤ 900 ms, CAN ≤ 550 ms, Auslauf ≤ 200 ms. Je Befehl und Motor eindeutiger Wirkmarker, p95 bis wirksamer Stellgröße ≤ 40 ms. | Mehrfach verwendete Zeitmarke auf nur einem Motor sperrt das p95. Restdrehung, fehlende Kalibrierung, falscher Zeitursprung, Schattenberechnung und 40 001 µs am p95-Rang. Die 600 ms für den Gateway-Fall sind ein Rechenwert. |
| AP10b · G3 | IT-02 genau eine volle Drehung mit Fehler < 5°. IT-03 über 1 m mit Drift < 50 mm und Richtungsfehler < 5°. IT-06 alle vier AP04-Ziele in odom vor der Folgedrehung ≤ 0,03 m und ≤ 0,05 rad. Pro Fahrt CAN und Sicherheitslogik belegen. | Gleichheit bei strikten Grenzen, Null statt 360°, falscher Bezugsrahmen, vorgefertigtes PASS, fehlendes Ziel, inaktive Sperrlogik. |
| AP10c · SV-04 | Ein Gateway, CAN exklusiv an beiden ECUs, keine USB-Betriebsdaten, SERVICE getrennt, 10/10 definierte Ziele erreicht und kollisionsfrei. Expliziter Rückweg über CAN_SHADOW ohne Flashen. | Zweites Gateway, USB-Daten, Kollision, doppelte Fahrt, unbestätigter oder direkter Rückfall. |
| AP10c · SA-21, IT-09 | 0x410 mit Winkel, Geschwindigkeit, Zähler und CRC. Vorschlag FA-29 unter 300 ms zum ersten wirksamen Stellimpuls. Bewegung, Ziel und zweite Achse separat. | 0x150, Sprung, beschädigte CRC, unzulässiger mechanischer Sollwert, Gleichheit bei 300 ms, fehlende zweite Achse. |

Für Zeitgrenzen gilt die Unsicherheitsregel aus AP03. Überlappt das Messintervall die Grenze, bleibt der Befund offen. Fehlende Belege dürfen kein positives Urteil erzeugen. Jede Stufe einzeln berichten. IT-11 als Zusatz zu G3 sowie der Endpunkt für FA-29 bleiben Vorschläge. AP11 gehört nicht zur Prüfung.
