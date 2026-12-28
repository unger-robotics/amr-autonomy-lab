# P-CAN3 · Prüfprotokoll AP09

**Leervorlage · keine Messung · G2 offen · keine Fahrfreigabe**

[Ablauf und Datenvertrag](README.md) · [Prüfplan](../../docs/plan/pruefplan-ap09.md) · [Hardware](../../docs/reference/hardware-software.md)

Für einen späteren Versuch diese Vorlage in den Messordner kopieren. Pro Versorgungsart, Aufbau und Firmwarestand einen neuen Lauf anlegen. Jeden Befund mit Rohdatei und Zeitbereich belegen. Unbeobachtetes bleibt offen.

## Herkunft und Voraussetzungen

| Eintrag | Angabe oder Beleg |
|---|---|
| Datum, Prüfer, Zweitprüfung, Versuchsart (synthetisch oder aufgezeichnet) | — |
| K3 abgeschlossen, G1 bestanden und IT-18 am Zielsystem mit 100/100 | offen |
| Messaufbau freigegeben, Abbruchkriterien, beobachtete Quellenwahl | offen |
| Lauf, Boot, Zeitbasis, Uhrabgleich, Auflösung, Drift und Unsicherheit in µs | — |
| Git, DBC-SHA-256, Pi-Image, Gateway, Drive- und Sensor-Firmware | — |
| Pi 5, SBC-CAN01/MCP2515, SPI-Takt, Treiber, `can0`, 1 Mbit/s, Busbeobachter | — |
| XIAO #1 und #2, TWAI, SN65HVD230, Busfehler vor und nach dem Lauf | — |
| Labornetzteil, Akku abgeklemmt, Kabellänge in m, Spannung an Quelle und Fahrzeug in V | — |
| Alternativ Akku, OP-13, INA260 in V und A, Dashboard-Schätzwert in % | — |
| Rohbelege, Zuordnung der Teilversuche, Export, Prüfsummen, Auswertebefehl | — |

## Ergebnisse je Teilversuch

| Prüfung | Anforderung oder abzugrenzender Messpunkt | Istwert und Rohbeleg | Urteil |
|---|---|---|---|
| IT-10 Zuordnung | Sollzahl vorab, Start, Quellzyklus, Ausgabe, beide Empfänge, fehlende und doppelte Schlüssel | — | offen |
| IT-10 Werte | Sollgeschwindigkeit und Sollgierrate mit beiden Vorzeichen, max. 1 Stufe, ≥ 99,9 % exakt, Verlust < 0,1 % | — | offen |
| IT-10 Zeit | Anzahl Paare und verspätete Werte, Median ≤ 25 ms, p95 ≤ 60 ms | — | offen |
| T-11 Vorschlag | 0x400, 8 Byte, 45–55 Hz bei Wechsel, Halten und Pause. Kleinster und größter Abstand in µs | — | offen |
| Berechnung separat | Lauf, Boot, Uhr, Anzahl und p95 von Pi-Ausgabe bis Rechenende ohne Taktbezug | — | offen |
| T-11 Zuordnung | Gleicher Start und gleiche Dauer, Takt beider Reihen, jeder Quellzyklus mit Pi-Ausgabe, Rahmeninhalt und Buszeit belegt | — | offen |
| T-11 Vorprüfung | Nur bei eindeutiger Zuordnung gemeinsame Aussage für 45–55 Hz, p95 ≤ 40 ms | — | offen |
| T-14 Fehler | CRC, Zählersprung, Wiederholung einzeln zählen. 100/100 verworfen und 100/100 Kontrollen angenommen | — | offen |
| T-14 Wirkung | Serielle Referenz, ausgewählte Werte, PWM und Bewegung unabhängigen Spuren zuordnen. Keine CAN-Wirkung | — | offen |
| T-14 Blockade | 5 s belegt, Rahmenzahl, Gateway als Erzeuger, keine Zählerlücke, korrekte CRC, kein Watchdog | — | offen |
| T-15 Eingang | Null am Start, Halten, ungültiger Eingang, Null ab 300 ms nach Empfang, erster Bus-Nullwert ≤ 350 ms nach Versand, Wiederkehr | — | offen |
| T-15 CAN | Letzter gültiger CAN-Empfang, Prüftakte vor und ab 300 ms, nur Diagnose, seriell weiter aktiv | — | offen |
| T-15 seriell | Letzter serieller Empfang, Prüftakte vor und ab 500 ms, Sperre trotz frischem CAN | — | offen |
| T-15 Entriegelung | Versuch bei bestehender Ursache, frische Daten allein, anschließend bestätigte Entriegelung | — | offen |

## Befund und Entscheidung

- **Abweichung oder Abbruch** mit Zeit, betroffener Quelle, Folgen und Wiederholungsbedarf – offen
- **Werkzeugurteil** mit Rückgabewert und Pfad des Markdown-Berichts – offen
- **Unabhängige Prüfung** von Uhrabgleich, Rohbelegen, Rahmenherkunft und tatsächlicher Stellwirkung – offen
- **G2** mit IT-10, T-14, T-15 und dem IT-18-Eingangsnachweis – offen
- **T-11** als vorgeschlagene Ergänzung getrennt bewerten – offen

Ein berechneter Sollwert belegt weder die am Treiber ausgegebene PWM noch den Stillstand. Bei jeder ungewollten Stellwirkung des CAN-Pfads bleibt G2 gesperrt. Dieses Formular erteilt keine Fahrfreigabe.
