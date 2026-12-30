---
title: Kommunikation
description: Dual-Path-Kommunikation (micro-ROS/UART + CAN-Bus) und CAN-Notstopp-Redundanzpfad.
---

# Kommunikation

## Dual-Path-Architektur

Die MCU-Knoten kommunizieren ueber zwei parallele Kanaele mit dem Pi 5:

- **micro-ROS/UART** (primaer): ROS2-Topics via Serial Transport, 921600 Baud
- **CAN-Bus** (sekundaer): 1 Mbit/s, MCP2515/SocketCAN auf Pi 5, TWAI auf ESP32-S3

CAN-Sends laufen in den Core-1-Tasks (`controlTask`/`sensorTask`), damit sie unabhaengig vom micro-ROS Agent funktionieren. Jede Nachricht hat einen festen Sendeplatz aus der CAN-Signaldatenbank, damit der MCP2515 mit seinen zwei Empfangspuffern keine Frames verliert (0 % Verlust in 600 s, 27.12.2026, Firmware 4.3.0 und 3.3.0, aufgebockt, ohne Objekterkennung).

## CAN-Notstopp-Redundanzpfad

Der Fahrkern empfängt Kantenstatus (`0x120`) und Batteriesperre (`0x141`) vom Sensor-Knoten über CAN. Er prüft die Freigabe auf Core 1 unabhängig von Pi 5 und micro-ROS.

[![Der Sensor-Knoten sendet den Kantenstatus auf 0x120 und die Batteriesperre auf 0x141 direkt zum Fahrkern.](../assets/diagramme/can-sperren.svg)](../assets/diagramme/can-sperren.svg "SVG in voller Größe öffnen")

| Eigenschaft | Wert |
|-------------|------|
| Kante | 0,4 / 17,4 / 72,5 ms bis zur Nullmeldung von `0x220`. Sperrzeit nach SIA-03 offen. |
| Ausfall von 0x120 | Ab dem ersten Empfang überwacht der Fahrkern das Alter und sperrt ab 200 ms. Dreimal 242,4 ms bis zur Nullmeldung. Pinmessung für SIA-12 offen. |
| Weiterfahrt | erst mit einem neuen Fahrbefehl |
| Unabhaengigkeit | Funktioniert ohne Pi 5, Docker oder micro-ROS |
| Non-blocking | `twai_receive()` mit `pdMS_TO_TICKS(0)` |

## Dashboard-Anbindung

[![Die Bridge sendet Messwerte und empfängt Befehle über WebSocket. Das Kamerabild kommt separat über MJPEG.](../assets/diagramme/dashboard-daten.svg)](../assets/diagramme/dashboard-daten.svg "SVG in voller Größe öffnen")

### Server → Client

| Nachricht | Rate | Inhalt |
|-----------|------|--------|
| telemetry | 10 Hz | Odometrie, Geschwindigkeit |
| scan | 2 Hz | LiDAR-Daten |
| system | 1 Hz | CPU, RAM, Temperatur |
| map | 0.5 Hz | SLAM-Kartendaten |
| sensor_status | 2 Hz | Cliff, Ultraschall, IMU |

### Client → Server

| Nachricht | Rate | Inhalt |
|-----------|------|--------|
| cmd_vel | 10 Hz | Joystick-Steuerung |
| heartbeat | 5 Hz | Deadman-Signal |
| servo_cmd | 10 Hz | Servo-Position |
| nav_goal | Einmalig | Navigationsziel (Kartenklick) |

## Datenfluss Ende-zu-Ende (Cliff-Erkennung)

[![Bei einer Kante sperrt der Fahrkern über CAN. Parallel veranlasst /cliff den Nullbefehl auf dem Pi und informiert das Dashboard.](../assets/diagramme/kantenerkennung.svg)](../assets/diagramme/kantenerkennung.svg "SVG in voller Größe öffnen")

Der Sensor-Knoten meldet die Kante über CAN direkt an den Fahrkern. Parallel veröffentlicht er `/cliff` über micro-ROS. Auf dem Pi lesen `cliff_safety_node` und `dashboard_bridge` dieses Topic unabhängig voneinander.

Der Pi 5 benötigte vom Empfang von `/cliff` bis zum Nullbefehl auf `/cmd_vel` höchstens 1,9 ms. Den Bremsweg separat erfassen (SIA-01).

Am 27.12.2026 auf dem Bock (Drive 4.3.0, Sensor 3.3.0) meldete `0x220` bei Kante nach 0,4 / 17,4 / 72,5 ms null. Beim Ausfall von `0x120` vergingen dreimal 242,4 ms ab dem letzten Frame, jeweils in gleicher Taktlage. Das 80-ms-Raster der [Telemetrie](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/validation/Stoppzeiten/README.md) lässt die tatsächliche Sperrentscheidung (SIA-03), die PWM an beiden Pins (SIA-12) und den mechanischen Stillstand offen.
