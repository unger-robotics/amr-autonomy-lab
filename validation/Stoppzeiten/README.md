# Stoppzeiten bei Kante und Ausfall des Sensor-Knotens (Firmware 4.3.0 und 3.3.0)

Seit dem CAN-Sendeplan senden beide Knoten zu anderen Zeitpunkten, und der Sensor-Knoten bearbeitet Kante und CAN alle 5 ms statt alle 10 ms. Deshalb sind zwei Stoppfaelle vom 25.12.2026 (Firmware 4.2.0 und 3.2.0) wiederholt.

**Ergebnis:** Beide Faelle bestanden, je drei gueltige Laeufe. Die Motor-PWM stand bei einer Kante nach hoechstens 73 ms auf 0, beim Ausfall des Sensor-Knotens nach 242 ms.

## 1 Aufbau

| Feld | Inhalt |
| --- | --- |
| Datum | 27.12.2026, 16:40 bis 17:09 |
| Aufbau | aufgebockt, Raeder frei, Labornetzteil |
| Firmware | Drive-Knoten 4.3.0 (`3502628`, `707be75b…`), Sensor-Knoten 3.3.0 (`f03aa97`, `7376d53d…`) |
| Stack | `full_stack.launch.py` mit den beiden micro-ROS-Agenten; ohne SLAM, Nav2, Sicherheitslogik, Benutzeroberflaeche und CAN-Bridge. So stoppt nur der CAN-Direktpfad |
| Fahrbefehl | `/cmd_vel` alle 50 ms, Raeder bei 2,7 bis 3,0 rad/s. Die Befehle laufen nach dem Ausloeser weiter |
| Ausloeser Kante | Karton unter dem Kantensensor von Hand weggezogen; Zeit ab dem ersten Frame 0x120 mit Kante |
| Ausloeser Ausfall | Sensor-Knoten per Reset angehalten; Zeit ab dem letzten Frame 0x120 |
| Messgroesse | erste Motor-PWM 0 in 0x220, mitgelesen am Pi 5 |
| Grenze im Test | vor der Messung festgelegt: Zeit der Firmware + 80 ms Melderaster von 0x220 + Regelzyklus und Reserve. Kante 110 ms, Ausfall 310 ms |
| Rohdaten | `20261227/laeufe.json` |

Ein Lauf zaehlt nur, wenn die Raeder vorher drehen, kein CAN-Frame fehlt und die PWM danach auf 0 bleibt, solange der Ausloeser anliegt.

## 2 Ergebnis

| Lauf | Ausloeser | Motor-PWM 0 nach | Letzte PWM ungleich 0 | Bewertung |
| --- | --- | --- | --- | --- |
| `f43c_1` | Ausfall | 242,4 ms | 162,4 ms | bestanden |
| `f43c_2` | Ausfall | 242,4 ms | 162,5 ms | bestanden |
| `f43c_3` | Ausfall | 242,4 ms | 162,5 ms | bestanden |
| `f43b_1` | Kante | 0,4 ms | vor der Kantenmeldung | bestanden |
| `f43b_4` | Kante | 17,4 ms | vor der Kantenmeldung | bestanden |
| `f43b_5` | Kante | 72,5 ms | vor der Kantenmeldung | bestanden |
| `f43b_2` | Kante | 22,5 ms | vor der Kantenmeldung | abgebrochen, zaehlt nicht |
| `f43b_3` | Kante | 27,5 ms | vor der Kantenmeldung | abgebrochen, zaehlt nicht |

- **Die Werte sind obere Schranken.** 0x220 kommt nur alle 80 ms. Die Streuung bei der Kante zeigt vor allem, wann nach dem Stopp die naechste Meldung faellig war.
- **Gleiche Werte beim Ausfall:** Alle drei Laeufe hatten dieselbe Taktlage zwischen 0x120 und 0x220. Bei anderer Taktlage kann die Meldung spaeter kommen, ohne dass der Stopp spaeter ist.
- In den gueltigen Laeufen blieb die PWM mindestens 14 s auf 0, die Raeder drehten nicht wieder an. Kein CAN-Frame fehlte, kein Empfangsueberlauf, kein Neustart eines Knotens.
- **Abgebrochene Laeufe:** Der Karton lag nach 1,8 s beziehungsweise 1,3 s wieder unter dem Sensor. Damit war die Sperre aufgehoben, und die Raeder liefen mit den weiterlaufenden Fahrbefehlen wieder an. Das ist so vorgesehen. Das Messprogramm brach ab, weil es Stillstand erwartete.

## 3 Vergleich

| Fall | 25.12.2026, Firmware 4.2.0 und 3.2.0, Raster 100 ms | 27.12.2026, Firmware 4.3.0 und 3.3.0, Raster 80 ms |
| --- | --- | --- |
| Kante | 48 / 48 / 38 ms | 0,4 / 17 / 73 ms |
| Ausfall des Sensor-Knotens | 275 / 278 / 278 ms | 242 / 242 / 242 ms |

Wegen des Rasters laesst sich daraus nicht ablesen, ob der Stopp selbst schneller oder langsamer geworden ist.

## 4 Grenzen

- Aufgebockt gemessen. Ein Bremsweg am Boden ist nicht gemessen.
- Die Zeit vom Sensor bis zum Frame 0x120 ist nicht erfasst, die Messung beginnt erst mit dem Frame. Die Anforderung SIA-03 (unter 20 ms) ist damit nicht einzeln nachgewiesen.
- **Offene Auffaelligkeit:** Eine Kante sendet der Sensor-Knoten sofort, unabhaengig vom 50-ms-Takt. In drei von fuenf Laeufen kam die Kantenmeldung trotzdem genau 50 ms nach der letzten Freimeldung, also auf dem Takt; in den beiden anderen nach 15 ms. Zu erwarten waere etwa jeder zehnte Lauf. Die Ursache ist nicht geklaert.
- Batteriesperre, Ende des Fahrbefehls und `docker stop` sind mit dieser Firmware nicht wiederholt.
- Auf dem Sensor-Knoten laeuft seit 27.12.2026, 17:14 Uhr, Version 3.4.1. Sie aendert nur die Servoansteuerung (`validation/Servo/README.md`); die Stoppzeiten sind damit nicht wiederholt.
