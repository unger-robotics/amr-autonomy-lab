# Servos: engere Grenzen, sanfte Rampe, eine Achse nach der anderen (Sensor-Knoten 3.4.1)

Der Kamerakopf fuhr abrupt an und durfte weiter schwenken und nach unten schauen als noetig. Ausserdem bewegten sich beide Servos gleichzeitig.

**Ergebnis:** Bestanden. Alle vier Grenzen halten, und Bewegungen mit beiden Achsen dauern rund doppelt so lange wie mit einer. Die Bewegung ist nach Augenschein nicht mehr abrupt.

## 1 Aenderung

| Merkmal | 3.3.0 | 3.4.1 |
| --- | --- | --- |
| Pan (60 rechts, 120 links) | 45 bis 135° | 60 bis 120° |
| Tilt (90 waagerecht, groesser = oben) | 80 bis 135° | 85 bis 120° |
| Rampe | sofort 100°/s | hoechstens 100°/s, Anfahren und Bremsen mit 500°/s² |
| Beide Achsen in einem Befehl | gleichzeitig | nacheinander, Pan zuerst; eine begonnene Fahrt laeuft zu Ende |

Die Firmware begrenzt jeden Befehl, gleich ob er ueber `/servo_cmd` oder CAN 0x150 kommt. Die Schieberegler der Benutzeroberflaeche haben dieselben Grenzen (`tests/test_firmware.py` vergleicht sie). Dass je Takt hoechstens eine Achse faehrt, prueft `tests/firmware/sensor_node.cpp`.

## 2 Aufbau

| Feld | Inhalt |
| --- | --- |
| Datum | 27.12.2026, 17:15 |
| Aufbau | aufgebockt, Labornetzteil; Motor-Limit 0 %, kein Sender auf `/cmd_vel` |
| Firmware | Drive-Knoten 4.3.0, Sensor-Knoten 3.4.1 (`3d31ac4`, `firmware.bin` 405 440 B, sha256 `487fd569…`, auf dem Mac gebaut, `Hash of data verified`) |
| Stack | `full_stack.launch.py` mit den beiden micro-ROS-Agenten, ohne SLAM, Nav2, Sicherheitslogik und Benutzeroberflaeche |
| Messmittel | Kamera auf dem Schwenkkopf, 15 Bilder/s. Aehnlichkeit der Bilder vor und nach dem Befehl (1 = gleich) |
| Ablauf | je Richtung erst die neue Grenze, dann der fruehere, groessere Winkel; zum Schluss zwei Befehle mit beiden Achsen. Servogeschwindigkeit `y: 4.0` |
| Bestanden, wenn | Fahrt: Aehnlichkeit unter 0,9. Stillstand: ueber 0,97 und waehrend der ganzen Zeit ueber 0,95. Beide Achsen: mehr als das 1,4-Fache der laengsten Einzelfahrt |
| Rohdaten | `20261227_1715/g1.json` |

## 3 Ergebnis

| Befehl (Pan, Tilt) | Erwartet | Aehnlichkeit | Fahrzeit |
| --- | --- | --- | --- |
| 60, 90 | faehrt | 0,326 | 0,33 s |
| 45, 90 | steht | 1,000 | – |
| 120, 90 | faehrt | 0,324 | 0,60 s |
| 135, 90 | steht | 1,000 | – |
| 90, 90 | faehrt | 0,152 | 0,33 s |
| 90, 120 | faehrt | 0,305 | 0,47 s |
| 90, 135 | steht | 0,999 | – |
| 90, 85 | faehrt | 0,219 | 0,40 s |
| 90, 80 | steht | 1,000 | – |
| 120, 120 | beide Achsen | 0,192 | 1,00 s |
| 90, 90 | beide Achsen | 0,299 | 0,93 s |

- Raeder standen, kein Neustart, kein I2C- und kein Servofehler nach dem Flashen.
- Versorgung: 5 V am Pi 5 mindestens 4,93 V, keine Unterspannungsmeldung. Hoechster Gesamtstrom 1,05 A am INA260 (Messung mit 2 Hz, kuerzere Spitzen sind nicht erfasst).

## 4 Grenzen

- Ein Lauf, nur mit der Vorgabe `y: 4.0`. Andere Servogeschwindigkeiten sind mit 3.4.1 nicht gemessen.
- Die Kamera zeigt, ob der Kopf steht oder faehrt, aber nicht den Winkel in Grad.
- Die Fahrzeit ist auf ein Bild genau (67 ms).
- Bei Neustart, Batteriesperre oder Servofehler sind die Servos kraftlos. Dagegen helfen Grenzen und Rampe nicht.
