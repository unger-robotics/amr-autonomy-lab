---
title: Hardware und Software
description: >-
  Verbaute Hardware, umgesetzte Software mit Versionen, Testnachweise
  und Normen des AMR.
---

# AMR – Hardware, Software, Versionen, Tests und Normen

Stand 27.12.2026

Diese Seite nennt nur verbaute Hardware und umgesetzte Software mit ihrer Version. Was geprueft ist und mit welchem Stand, zeigt Abschnitt 3.

**Prüfstand vom 28.12.2026.** Für AP08 bis AP11 bleibt der SBC-CAN01 mit MCP2515 die Grundlage. D-01 behält den MCP2515 bei. Der MCP2518FD bleibt eine Option bei nachgewiesenem Bedarf. Zuletzt dokumentiert sind Drive 4.3.0 (`3502628`) und Sensor 3.4.1 (`3d31ac4`). K2b lief mit 4.3.0 und 3.3.0 (`f03aa97`) ohne Objekterkennung. Die späteren Quelländerungen aus AP03 und AP07 sind durch diese Versionsnummern allein nicht am Fahrzeug nachgewiesen. [Gesamtprüfung](../validation.md#gesamtpruefung) · [L1](../anforderungsliste-L1.md)

## 1 Verbaute Hardware

| Baugruppe | Komponente | Daten / Rolle |
|---|---|---|
| Zentralrechner | Raspberry Pi 5 Model B Rev 1.1, 8 GB | BCM2712 mit 4 × 2,4 GHz, 128 GB microSD, Active Cooler |
| Fahrkern (Ebene A) | Seeed XIAO ESP32-S3 #1, Drive-Knoten | Grundtakt 100 Hz, PID mit 50 Hz, Encoder, Odometrie mit 20 Hz, LED, CAN (TWAI) |
| Sensor- und Sicherheitsbasis | Seeed XIAO ESP32-S3 #2, Sensor-Knoten | IMU 50 Hz, Cliff 20 Hz, Ultraschall 10 Hz, Batterie 2 Hz, Servo |
| Antrieb | 2 × JGA25-370 mit Quadratur-Encoder, Cytron MDD3A (Dual-PWM) | Differentialantrieb |
| Sensorik | HC-SR04 (Ultraschall), MH-B/YL-63 (Cliff), MPU6050/GY-521 (IMU), INA260 (Leistung) | I2C nur am Sensor-Knoten |
| Aktorik | PCA9685 mit 2 × MG996R (Pan/Tilt), LED-Streifen 12 V ueber IRLZ24N | Servo an eigener 6-V-Schiene |
| Umfeld | RPLIDAR A1 (360°, 12 m, Laserklasse 1) | Grundlage fuer SLAM und Nav2 |
| Vision | Raspberry Pi Global Shutter Camera IMX296 mit 6-mm-CS-Objektiv, Hailo-8L (AI Kit, PCIe) | YOLOv8 mit 5 Hz auf dem Host |
| Audio | ReSpeaker Mic Array v2 (DoA, VAD), MAX98357A (I2S-Verstaerker) | Sprachsteuerung und TTS |
| CAN | SBC-CAN01 (MCP2515) am Pi 5, je ein SN65HVD230 an beiden ESP32-S3 | 1 Mbit/s |
| Energie | Labornetzteil mit langen Leitungen oder Samsung INR18650-35E 3S1P, 11,1 V Nennspannung, 3,35 Ah | Hauptsicherung 10 A, Hauptschalter, **kein BMS** |
| DC/DC-Wandler | F23J5V5A1S-C (5 V/5 A fuer den Pi), Pololu D36V50F6 (6 V/5,5 A fuer die Servos) | |

**Aktueller Versuchsaufbau laut Betreiber.** Die Energiequelle kann zwischen Versuchen gewechselt werden. Der AMR kann am Akku oder am Labornetzteil mit langen Leitungen betrieben werden. Das Netzteil ermöglicht Prüfstand und kabelgebundene Fahrversuche. Bei abgeklemmtem Akku blockiert OP-13 diese Arbeiten nicht. Für Fahrten gilt die gesonderte Freigabe J5. Leitungslänge, Spannung am Fahrzeug unter Last und möglicher Kabelzug gehören zum Messprotokoll. Die Angaben zum Akku beschreiben den separaten Akkubetrieb.

**Strom und Ladezustand.** Der INA260 am zweiten XIAO misst Spannung und Strom. Der Sensor-Knoten sendet beide Größen mit 2 Hz über `/battery`. Die Dashboard-Bridge berechnet die Leistung aus Spannung und Strom. Für die Anzeige schätzt sie den Ladezustand aus der Packspannung mit `ocv_to_soc` und die Restlaufzeit mit dem geglätteten Strombetrag. Diese Anzeige unterstützt die manuelle Kontrolle im Akkubetrieb. Bei Netzteilversorgung hat die Prozentangabe keine Aussage über den abgeklemmten Akku. Die Packmessung enthält keine Einzelzellspannungen.

Die Motorsperre greift unter 9,5 V. Erst drei gueltige Messungen in Folge ueber 9,8 V erlauben die Freigabe. Die rechnerischen 7,95 V sind keine freigegebene Abschaltschwelle. Einzelzellschutz und Lasttrennung bleiben offen (OP-13). Das Material kostet insgesamt rund 694 EUR.

## 2 Software und Versionen

Umgesetzter Stand auf dem Roboter, am 25.12.2026 auf dem Pi 5 ausgelesen. Die Firmware ist auf dem Stand vom 27.12.2026.

| Ebene | Stand |
|---|---|
| Host | Debian 13.8 Trixie, Kernel 6.18.65, Python 3.13.5, Docker 29.10.2, Compose 5.8.1, Node.js 20.19.2 |
| ROS 2 | Jazzy Jalisco im Image `amr-ros2-jazzy` (gebaut 20.12.2026, Basis `ros:jazzy-ros-base` per Digest festgelegt), Ubuntu 24.04, Python 3.12.3, rclpy 7.1.13, Fast DDS (rmw_fastrtps 8.4.5) |
| ROS-Pakete | Nav2 1.3.14, SLAM Toolbox 2.8.5, rplidar_ros 2.1.0, v4l2_camera 0.7.3, cv_bridge 4.1.0, RViz2 14.1.24 |
| Eigenes ROS-Paket | `my_bot` 0.1.0 mit 33 registrierten Programmen in `setup.py`. L1 § 8.1 behandelt 38 Testfaelle. |
| Firmware | Drive-Knoten 4.3.0 (Commit `3502628`), Sensor-Knoten 3.4.1 (Commit `3d31ac4`), beide geflasht am 27.12.2026 |
| Firmware-Werkzeuge | PlatformIO Core 6.2.0, `espressif32@6.13.0`, Arduino-Core 2.0.17, C++17, `micro_ros_platformio` Commit `cfee17f` |
| micro-ROS | Agent und Firmware aus dem Zweig `jazzy`, seriell mit 921600 Baud |
| Python im Container | NumPy 1.26.4, OpenCV 4.6.0, python-can 4.7.0, websockets 17.4, pyusb 1.3.1, google-genai 3.12.0, gTTS 2.5.4, faster-whisper 1.2.1, openwakeword 0.6.0 |
| Objekterkennung (Host) | HailoRT 4.23.0, YOLOv8 |
| Szenenanalyse (Cloud) | Gemini `gemini-2.5-flash` (Standard) |
| Benutzeroberflaeche | React 19.3.1, TypeScript 5.9.3, Vite 7.3.8, Tailwind CSS 4.3.5, Zustand 5.1.0, ESLint 9.39.5 |
| Pruefwerkzeuge (Entwicklungsrechner) | ruff 0.9.10, mypy 2.4.1, clang-format 23.1.8, pytest 9.1.1, pre-commit 4.7.0, cantools 43.0.2, mkdocs-material 9.8.1 |

## 3 Tests und Nachweise

### 3.1 Aktueller Stand

**[Versionsabgleich am Mac](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/docs/plan/bericht-ap08.md#schritt-2) vom 28.12.2026.** Die lokale Drive-Datei hat 366 864 Byte. Der auf dem Pi gebaute Stand war mit 366 688 Byte dokumentiert. Bei Sensor stimmen 405 440 Byte und das bekannte SHA-256-Präfix überein. Beide Dateien bleiben lokale Kandidaten, bis die vollständigen Flashbelege vorliegen.

**Bestandsaufnahme am 28.12.2026.** Pi 5 mit Kernel `6.18.65+rpt-rpi-2712`, Git `86cebc8`, Jazzy-Image `4d362f8bcb0a`. Der MCP2515 lief mit `mcp251x` bei 1 Mbit/s, Abtastpunkt 75 %, acht Zeitquanten zu 125 ns. Das Overlay nennt 16 MHz Quarz und 1 MHz SPI. Der Treiber meldet 8 MHz CAN-Takt. Die archivierten App-Dateien zu Drive 4.3.0 und Sensor 3.4.1 umfassen 366 688 und 405 440 Byte. Die Zuordnung beruht auf den Flashprotokollen vom 27.12. und den USB-Geräten. Ein aktueller Flash-Auslesevergleich fehlt.

**AP08 ist teilweise am Gerät geprüft.** Die aufgebockte Vorprobe ist in der [Validierung](../validation.md#ap08) beschrieben. Aufnahmen mit der Kombination 4.3.0/3.4.1 in A1 und A2, der Messpunkt für die Sperrentscheidung beider Antriebe und die Zuordnung aller 6 000 Servoempfänge am Sensor-Knoten sind offen. Die folgenden Werte stammen aus früheren Versuchen.

ROS 2 Jazzy, Roboter aufgebockt am Labornetzteil. Am 27.12.2026 gemessen sind mit Firmware 4.3.0 und 3.3.0 die CAN-Uebertragung (Protokoll: `validation/P-CAN2/20261227_1605_K2b/README.md`) und die Stoppzeiten bei Kante und Ausfall des Sensor-Knotens (Protokoll: `validation/Stoppzeiten/README.md`), mit Sensor-Knoten 3.4.1 die Servos (Protokoll: `validation/Servo/README.md`). Version 3.4.1 aendert gegenueber 3.3.0 nur die Servoansteuerung. Die uebrigen Messungen am Roboter entstanden mit Firmware 4.2.0 und 3.2.0 und sind nicht wiederholt. Seitdem neu sind die Sendezeitpunkte auf dem CAN-Bus und der 5-ms-Takt fuer Kante und CAN im Sensor-Knoten.

Wo die Tabelle nichts anderes nennt, stammen die Messungen vom 25.12.2026, Protokoll: `planung/testanleitung_pr1_100hz.md`. Die Zeilen zur Benutzeroberflaeche und zur Audio-Ausgabe stammen vom 26.12.2026 (Protokoll: `planung/messprotokoll_phase5.md`), die Zeile zum Sicherheitsknoten vom selben Tag (Protokoll: `planung/messprotokoll_phase1_phase2.md`); diese Zeiten zaehlen bis zum Fahr- oder Nullbefehl auf `/cmd_vel`. Die uebrigen Stoppzeiten zaehlen bis Motor-PWM 0 und sind obere Schranken, weil der Drive-Knoten die PWM nur alle 80 ms meldet (bis 4.2.0 alle 100 ms).

| Pruefung | Ergebnis |
|---|---|
| CAN-Empfang am Pi 5, 600 s mit Gesamtstack ohne Objekterkennung (Firmware 4.3.0 und 3.3.0) | 0 % Verlust auf allen 12 Kennungen, kein Empfangsueberlauf, kein Busfehler |
| Dauerlauf 600 s mit SLAM und Nav2, ohne Fahrbefehl | `/imu` 48,9 Hz, `/odom` 19,7 Hz, `/cliff` 20,0 Hz, `/range/front` 10,0 Hz; kein Neustart, kein I2C-Fehler |
| Kante ueber CAN bis Nullmeldung 0x220 (27.12.2026) | 0,4 / 17,4 / 72,5 ms im 80-ms-Raster. SIA-03 offen |
| Sicherheitsknoten: `/cliff` bis Nullbefehl auf `/cmd_vel` | 1,9 / 1,8 / 1,1 ms auf dem Pi 5 |
| Letzter Kantenframe bis Nullmeldung 0x220 (27.12.2026) | dreimal 242,4 ms in gleicher Taktlage. SIA-12 offen |
| Stopp bei Batteriesperre | hoechstens 98 ms (3 Laeufe); Sperre unter 9,5 V, drei Werte in Folge ueber 9,8 V zur Freigabe |
| Letzter Fahrbefehl bis Nullmeldung | 521 ms in einem Lauf mit 100-ms-Raster. SIA-17 offen |
| Stopp bei `docker stop` | 80 ms |
| Benutzeroberflaeche: Deadman | hoechstens 348,2 ms ab dem letzten Lebenszeichen (10 Laeufe, Client auf dem Pi 5, ohne WLAN) |
| Benutzeroberflaeche: Fahrbefehl, Not-Halt | Fahrbefehl im Mittel 7,0 ms, hoechstens 251,6 ms; Not-Halt 1,5 ms |
| Audio-Ausgabe | 4 von 4 Kennungen auf `/audio/play` empfangen, Ton nicht protokolliert |
| Servos Pan/Tilt (27.12.2026, Sensor-Knoten 3.4.1) | alle vier Grenzen halten, 30 bis 35° mit einer Achse in 0,33 bis 0,47 s, beide Achsen nacheinander in 0,93 bis 1,00 s |
| micro-ROS-Agent endet beim Verbindungsaufbau | 10 von 10 Faellen ohne Watchdog-Neustart, danach wieder verbunden |
| Softwaretest ohne Fahrzeug (`tests/`) | Gesamtprüfung vom 28.12.2026. 859 Python-Fälle auf dem Mac und weitere 19 im isolierten Linux-Container bestanden. C17 und C23 jeweils 8, C++17 und C++20 jeweils 47 bestanden. |
| Spätere [AP08-Prüfung der Zeitlücken](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/docs/plan/bericht-ap08.md#zeitluecken) | 971 Python-Tests auf dem Mac bestanden, einschließlich der 20 Diagnosetests. Die dort ausgelassenen 19 Tests bestanden separat im netzlosen Linux-Container. Die beiden Mac-Gesamtläufe überlappen sich. |

FA-13 ist teilweise belegt. Bei den 100 Messwerten aus P5 fehlt die Einzelzuordnung von Befehl und Antwort. IT-09 mit Sitzungspruefung und WLAN steht aus. Die Servozeiten messen Bewegungsdauer und belegen keine Befehlslatenz nach FA-29.

Der Stopp nach dem letzten Fahrbefehl entstand mit dem Firmware-Stand `6b39d14`.

### 3.2 Frueherer Stand

Diese Pruefungen liefen mit ROS 2 Humble, Firmware 4.0.0 und 3.0.0. Mit dem aktuellen Stand sind sie nicht wiederholt, das gilt fuer alle Fahrten auf dem Boden.

| Pruefung | Datum | Ergebnis | Nachweis |
|---|---|---|---|
| Geradeausfahrt 1 m mit IMU-Korrektur | 09.03.2026 | 2,1 cm Drift, 0,06° Richtungsfehler | `planung/messprotokoll_phase1_phase2.md` |
| Drehung 360° | 09.03.2026 | 1,88° Fehler | ebenda |
| Bremsweg an der Tischkante aus 0,2 m/s | 09.03.2026 | 1,0 cm ab der Kantenmeldung, aus `/odom` | ebenda |
| SLAM, Pfadfehler (ATE, RMSE) | 10.03.2026 | 0,19 m | `planung/messprotokoll_phase3.md` |
| Navigation, 4 Wegpunkte im Quadrat 1 m x 1 m | 15.03.2026 | IT-05 mit 4 von 4 Zielen, maximal 0,0217 m und 0,0366 rad. IT-06 ohne Einzelwerte. FA-03 und FA-10 teilweise belegt | `planung/messprotokoll_phase4.md` |
| ArUco-Docking | 15.03.2026 | 10 von 10, mittlerer Betrag 0,726 cm. Versuch 9 mit -3,18 cm verletzt die Einzelgrenze von FA-16 | ebenda |
| CAN-Bridge | 31.03.2026 | alle periodischen Nachrichten empfangen | `planung/messprotokoll_can.md` |
| Objekterkennung mit Hailo-8L | 08.10.2026 | 5 Hz, Inferenz etwa 35 ms | `docs/plan/bericht-k7v-phase1-4.md` |

### 3.3 Umgesetzt, ohne Testprotokoll

Fuer Sprachsteuerung (`voice_command_node`), Sprachausgabe (`tts_speak_node`) und Richtungserkennung (`respeaker_doa_node`) liegt im Repository kein Testprotokoll. Die Szenenanalyse mit Gemini ist unter Jazzy nicht geprueft.

## 4 Normen und Standards im Projekt

Entwickelt wird nach VDI 2206 mit V-Modell. Jede Anforderung in `docs/anforderungsliste-L1.md` hat einen Schwellwert und einen Nachweis.

| Norm | Verwendung | Verbindlichkeit |
|---|---|---|
| VDI 2206:2021 | Entwicklungsmethodik | angewendet |
| ISO 11898-1/-2 | CAN-Rahmenformat, 1 Mbit/s | angewendet |
| ISO 26262 | Struktur der Anforderungen (Gefaehrdung, Schwellwert, Nachweis) | nur Analogie, **keine ASIL-Einstufung** |
| ISO 3691-4 | Abgrenzung im Abschlussbericht | **nicht erfuellt** (keine redundante Sicherheitssensorik) |
| REP 103, REP 105 | Einheiten und Koordinatenrahmen (`map → odom → base_link`) | angewendet |
| REP 2000 | Zielplattformen von Jazzy | Grundlage der Migration |
| IEC 60825-1 | Laserklasse 1 des RPLIDAR | Herstellerangabe |
| IEC 62133 | Sicherheit der Li-Ion-Zellen | Herstellerangabe |
| IPC-2221, DIN VDE 0298-4, IEC 60228 | Leiterbahnen und Leitungsquerschnitte | Richtwerte |
| EN 61558 | SELV-Netzteil fuer den LED-Streifen | Hinweis |
| IEEE 754 | Gleitkommadarstellung | implizit |

## Quellen im Repository

Die Angaben stammen aus diesen Dateien; bei Abweichungen gelten sie.

`hardware/docs/hardware-setup.md`, `amr/docker/Dockerfile`, `amr/mcu_firmware/*/platformio.ini`, `dashboard/package.json`, `requirements-dev.txt`, `.pre-commit-config.yaml`, `planung/testanleitung_pr1_100hz.md`, `planung/messprotokoll_*.md`, `docs/anforderungsliste-L1.md` und `planung/kosten.md`.
