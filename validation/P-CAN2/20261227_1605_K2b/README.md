# K2b: CAN-Frameverlust mit Sendeplan in beiden Knoten (27.12.2026)

Frage: Verliert der MCP2515 am Pi 5 noch Frames, wenn beide Knoten den Sendeplan der CAN-Signaldatenbank einhalten?

**Ergebnis:** Nein. In 600 s mit Gesamtstack kamen alle 126 002 Frames an. Kein Empfangsueberlauf, kein Busfehler.

## Aufbau

| Groesse | Wert |
| --- | --- |
| Zeit | 27.12.2026, 16:05 bis 16:15, 600 s |
| Firmware | Drive-Knoten 4.3.0 (`3502628`, `707be75b…`), Sensor-Knoten 3.3.0 (`f03aa97`, `7376d53d…`) |
| Pi 5 | Kernel 6.18.65, Image `4d362f8bcb0a` (Jazzy), MCP2515 mit Treiber `mcp251x` |
| Last | Profil A1: SLAM, Nav2 und Dashboard-Bridge ohne Browser, ohne Objekterkennung; 1-min-Last 0,35 bis 3,66, nicht gedrosselt |
| Roboter | aufgebockt, Raeder frei, Labornetzteil; beide ESP32-S3 vor dem Lauf zurueckgesetzt |
| Fahrbefehl | keiner, Motor-PWM durchgehend 0; kein CAN-Senden durch die Messwerkzeuge |

Gemessen mit `s_a_vorher.sh`, ausgewertet mit `s_a_analyse.py`. In `meta.txt` stehen Commit und Firmware als "unbekannt", weil das Skript ausserhalb der Arbeitskopie lief; es gelten die Angaben oben.

## Vergleich

Gleicher Tag, gleicher Controller, gleiches Lastprofil. Geaendert ist nur die Firmware.

| Lauf | Firmware Drive / Sensor | Dauer | Verlust 0x200 | Verlust der uebrigen IDs | rx_over_errors | bus_error |
| --- | --- | --- | --- | --- | --- | --- |
| K1 | 4.2.0 / 3.2.0 | 120 s | 29,75 % | 0 % | 1697 | 0 |
| K2 | 4.3.0 / 3.2.0 | 120 s | 0 % | 0 % | 260 | 0 |
| **K2b** | **4.3.0 / 3.3.0** | **600 s** | **0 %** (15 000 von 15 000) | **0 %** | **0** | **0** |

K1 und K2 liegen nur lokal vor. Je ID stehen die Werte von K2b in `auswertung.md`.

## Bewertung

- **NFA-19** (hoechstens 1 % je ID ueber 120 s): eingehalten, in jedem der fuenf 120-s-Fenster 0 %.
- **SA-20** (hoechstens 2 Frames direkt hintereinander je Sender): eingehalten. Der Drive-Knoten sendet hoechstens 2 Frames in 5 ms. Beim Sensor-Knoten liegen immer mindestens 4,78 ms zwischen zwei Frames.
- **Gate G1** (unter 0,1 % je ID ueber 10 min, keine Ueberlaeufe, kein Busfehler): CAN-Teil in Profil A1 eingehalten. Offen sind Profil A2 mit Objekterkennung und NFA-21.

## Grenzen

- Die Takte beider Knoten sind nicht synchronisiert. Ihr Abstand wanderte in 600 s nur um 2,6 ms (0x200 kam 16,4 bis 19,1 ms nach 0x130). Dass 0x200 und 0x201 direkt mit einem Frame des Sensor-Knotens zusammentreffen, kam deshalb in K2b nicht vor.
- In einem Ruhelauf ohne Gesamtstack (60 s, gleiche Firmware) trafen sie 90-mal zusammen, ohne Verlust und ohne Ueberlauf. Unter Last ist dieser Fall nicht gemessen. Alle Lagen zu durchlaufen dauert bei gleicher Drift rund 75 min.
- Kante und Batteriesperre haben sich waehrend des Laufs nicht geaendert. Die zusaetzlichen Sofortmeldungen auf 0x120 und 0x141 sind deshalb nicht enthalten.

## Dateien

| Datei | Inhalt |
| --- | --- |
| `auswertung.md` | Ausgabe von `s_a_analyse.py` |
| `meta.txt` | Schnittstelle, Kernel, Treiber, Bit-Timing, Zeiten |
| `stats_before.*`, `stats_after.*` | Zaehler von `can0` vor und nach dem Lauf |

Die Aufzeichnung `candump.log` (5,2 MB, sha256 `fcb7333508adbdd6…`) liegt nur lokal, wie bei A1 und A2.
