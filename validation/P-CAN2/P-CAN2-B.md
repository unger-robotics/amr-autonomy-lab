# P-CAN2 Teil B · Lastvergleich am vorhandenen MCP2515

**Vorlage vom 27.12.2026 · A1 und A2 am aktuellen Stand offen.** [Phasenplan 2.11, D-01](../../docs/plan/phasenplan-v2.md#d01) ersetzt den früher vorgesehenen Controllerwechsel. Der Pi 5 behält den SBC-CAN01. Die Eingaben entstehen nach dem [Ablauf AP08](../AP08/README.md). [Das gemeinsame Prüfprotokoll](../AP08/pruefprotokoll.md) führt K3 und G1 zusammen. Hier die Befunde zum CAN-Empfang eintragen.

## Historische Vergleichsstände

Die Tabelle dokumentiert die Änderungen zwischen [Teil A](P-CAN2-A.md) und dem Zwischenstand vom 20.12.2026. Die Unterschiede lassen sich keinem einzelnen Bauteil zuschreiben.

| Groesse | Teil A (2026-09-03) | Stand 2026-12-20 | Quelle |
| --- | --- | --- | --- |
| CAN-Controller am Pi | MCP2515 (`mcp251x`) | MCP2515 (`mcp251x`) | `config.txt`, `ip -details link show can0` |
| Overlay-Zeile | `dtoverlay=mcp2515-can0,oscillator=16000000,interrupt=25,spimaxfrequency=1000000` | unveraendert | `/boot/firmware/config.txt` |
| Bit-Timing | 1000000, sample-point 0.750, tq 125, prop-seg 2, phase-seg1/2 3/2, sjw 1 | bitrate 1000000 (uebrige Werte bei der Messung bestaetigen) | `ip -details link show can0` |
| Kernel | `6.12.62+rpt-rpi-2712` | `6.18.65+rpt-rpi-2712` (Update 19.12.2026) | `uname -r`, `docs/update_strategy.md` Schicht 1 |
| ROS-Image | `amr-ros2-humble:latest` vom 03.04.2026 (`3a18a09abc72`, zuletzt als `backup-20261219` getaggt, am 20.12.2026 geloescht) | `amr-ros2-jazzy:latest` = `4d362f8bcb0a` (Neubau 20.12.2026 15:07, Basis `ros:jazzy-ros-base@sha256:72ddfbf0…`); Humble-Images seit 20.12.2026 abends geloescht | `docker image inspect` |
| Firmware Quelltext | `config_drive.h` 4.0.0, `config_sensors.h` 3.0.0 | 4.1.0 / 3.1.0: seit Teil A Zeitabgleich alle 10 s (`d33818d`) und ungenutzte Batterieschwellen entfernt (`e318324`) | `@version` in `config_*.h` |
| Firmware-Build auf den Knoten | Build vom 03.04.2026 (Gleichheit mit dem Geflashten nicht belegt) | Jazzy-Firmware mit Zeitabgleich (Quelltext `d33818d`, `board_microros_distro = jazzy`, `espressif32@6.13.0`, `micro_ros_platformio#cfee17f`), auf dem Pi gebaut und am 20.12.2026 um 18:37 geflasht (aufgebockt, Hash-Pruefung; Drive `e2993fc8…`, Sensor `a616b528…`; Sensor nach `servo_test` um 19:43 mit demselben Build zurueckgeflasht). `e318324` und `8a2e516` aendern kein Verhalten und sind nicht geflasht | `sha256sum firmware.bin`, Flash-Protokoll |
| Plattform ROS 2 | Humble | Jazzy seit 20.12.2026 (E-J6), Humble entfernt; Rueckweg nur per Neubau ab `b45ada5` | `docs/plan/arbeitspaket-jazzy-migration.md`, E-J2 |

Für K2b am 27.12.2026 lief auf den Knoten Firmware 4.3.0 (Drive, `707be75b…`) und 3.3.0 (Sensor,
`7376d53d…`), beide am 27.12.2026 geflasht. Sie halten den Sendeplan der Signaldatenbank ein. Controller,
Overlay-Zeile, Kernel und ROS-Image sind gegenueber dem 2026-12-20 unveraendert.

## Brueckenmessungen (Profil A1 auf dem MCP2515)

Gleicher Ablauf wie Teil A, Profil A1 (`full_stack.launch.py use_dashboard:=True
use_rviz:=False`, aufgebockt, kein `/cmd_vel`), 600 s.

| Lauf | Zeitpunkt | Systemstand | Ergebnisordner | rx_packets / rx_over_errors / bus_error (Delta) | Verlust 0x200 [%] | Bewertung gegen Teil A1 |
| --- | --- | --- | --- | --- | --- | --- |
| A1-B1 | nach dem Flashen der Firmware vom 19.12.2026 | entfaellt: Humble-Firmware und Image `0cac5ef5bf59` seit 20.12.2026 ersetzt bzw. geloescht (E-J6) | | | | entfaellt |
| A1-B2 | nach Abschluss WP-J | Kernel 6.18.65, Image `4d362f8bcb0a` (Jazzy), Jazzy-Firmware vom 20.12.2026 (Drive `e2993fc8…`, Sensor `a616b528…`) | | | | entfaellt: Firmware am 25.12.2026 ersetzt, an ihre Stelle tritt K2b |
| K2b | 2026-12-27 16:05 | Kernel 6.18.65, Image `4d362f8bcb0a` (Jazzy), Firmware 4.3.0 und 3.3.0 mit Sendeplan | `20261227_1605_K2b` | 126008 / 0 / 0 | 0,00 (alle IDs 0,00) | Verlust und Ueberlauf verschwunden (Teil A1: 21,51 %, 6674) |

## Messauftrag K3

K2b belegt A1 mit 4.3.0/3.3.0. Für Teil B den dokumentierten Stand 4.3.0/3.4.1 am MCP2515 mit beiden Profilen je 600 s prüfen. Bitzeit einschließlich Abtastpunkt messen und zwischen den Läufen beibehalten. A2 umfasst IMX296, Hailo-8L, MJPEG mit Overlay, Gemini und Bedienung gleichzeitig. Unter Last die Leitung zum Labornetzteil und die Spannung am Fahrzeug dokumentieren. K2b ist keine Ersatzmessung für eines der neuen Profile.

Nur den Empfang beobachten. Für jede der zwölf periodischen IDs die fünf 120-s-Fenster und die Gesamtrate aus dem AP08-Bericht übernehmen. Bei Überläufen oder Fehlern die Ursache bestimmen. Der Befund allein ist kein Beschaffungsauftrag.

## Protokoll Teil B

| Feld | Wert |
| --- | --- |
| Datum / Uhrzeit | |
| Pruefer | |
| Firmware-Build Drive / Sensor (sha256 `firmware.bin`, Flashdatum) | |
| Versionsstrings im Repo (`@version`), Commit | |
| Kernel / ROS-Image (Id) / ROS-Distribution | |
| SBC-CAN01, Treiber mcp251x, Overlay-Zeile config.txt | |
| Bit-Timing (`ip -details`): bitrate, sample-point, tq, prop-seg, phase-seg1/2, sjw | |
| Widerstand CAN_H-CAN_L stromlos [Ohm] (Soll 60) | |
| Profil A1: Launch-Argumente, Aufbau, Host-Last | |
| Profil A1: rx_packets, rx_errors, rx_over_errors, bus_error, restarts (Delta) | |
| Profil A1: Verlust je ID [%] | |
| Profil A1: Burst-Fenster (>= 3 Frames / 1000 us) und IDs als 3. Frame | |
| Profil A1: Ueberlauf-Error-Frames im Log | |
| Profil A2: Launch-Argumente, Aufbau, Host-Last | |
| Profil A2: rx_packets, rx_errors, rx_over_errors, bus_error, restarts (Delta) | |
| Profil A2: Verlust je ID [%] | |
| Profil A2: Burst-Fenster und IDs als 3. Frame | |
| Profil A2: Ueberlauf-Error-Frames im Log | |
| Bewertung fuer G1, NFA-19 (< 0,1 % je ID ueber 10 min; rx_over_errors und Bus-Error Delta = 0) | |
| Pfad zu Rohdaten, sha256.json, AP08-Bericht und IT-09-Nachweis | |
| Unterschrift / Freigabe | offen |
