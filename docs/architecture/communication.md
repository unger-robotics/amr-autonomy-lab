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

Der Drive-Knoten empfaengt Cliff- (0x120) und Battery-Shutdown-Signale (0x141) vom Sensor-Knoten ueber CAN-Bus und stoppt die Motoren direkt — unabhaengig von Pi 5 und micro-ROS.

``` mermaid
graph TD
  SENSOR["Sensor-Knoten<br>Core 1, sensorTask"] -->|"CAN 0x120<br>Cliff, 20 Hz + Aenderung"| DRIVE["Drive-Knoten<br>Core 1, controlTask"]
  SENSOR -->|"CAN 0x141<br>Battery Shutdown, 1 Hz + Aenderung"| DRIVE
  DRIVE --> STOP["tv=0, tw=0<br>Motoren stoppen"]

  style SENSOR fill:#111D2B,stroke:#00E5FF,color:#cdd9e5
  style DRIVE fill:#111D2B,stroke:#00E5FF,color:#cdd9e5
  style STOP fill:#111D2B,stroke:#FF2A40,color:#FF2A40
```

| Eigenschaft | Wert |
|-------------|------|
| Kante | 0,4 / 17,4 / 72,5 ms bis zur Nullmeldung von `0x220`. Sperrzeit nach SIA-03 offen. |
| Ausfall von 0x120 | Ab dem ersten Empfang überwacht der Fahrkern das Alter und sperrt ab 200 ms. Dreimal 242,4 ms bis zur Nullmeldung. Pinmessung für SIA-12 offen. |
| Weiterfahrt | erst mit einem neuen Fahrbefehl |
| Unabhaengigkeit | Funktioniert ohne Pi 5, Docker oder micro-ROS |
| Non-blocking | `twai_receive()` mit `pdMS_TO_TICKS(0)` |

## Dashboard-Anbindung

``` mermaid
graph LR
  subgraph S2C ["Server to Client"]
    TOPICS["ROS2 Topics"] --> BRIDGE["dashboard_bridge<br>WSS:9090"]
    BRIDGE --> WS["useWebSocket"]
    WS --> STORE["Zustand Store"]
    STORE --> REACT["React UI"]
  end

  subgraph C2S ["Client to Server"]
    JOY["Joystick"] --> RATE["Rate-Limiting<br>10 Hz"]
    RATE --> BRIDGE2["dashboard_bridge"]
    BRIDGE2 --> ROS["ROS2 Publish"]
  end

  MJPEG["/camera/image_raw"] --> STREAM["MJPEG :8082"]
  STREAM --> IMG["Browser img-Tag"]

  style BRIDGE fill:#111D2B,stroke:#00E5FF,color:#cdd9e5
  style BRIDGE2 fill:#111D2B,stroke:#00E5FF,color:#cdd9e5
```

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

``` mermaid
graph TD
  IR["IR-Sensor<br>cliff_detected = true"] --> SHARED["Kopie im RAM<br>Spinlock"]
  IR --> CAN["CAN 0x120"]

  subgraph ROS2_Pfad ["ROS2-Pfad ueber den Pi 5"]
    SHARED --> CORE0["Core 0<br>micro-ROS /cliff"]
    CORE0 --> AGENT["micro-ROS Agent<br>UART 921600"]
    AGENT --> SAFETY["cliff_safety_node"]
    SAFETY --> CMDVEL["/cmd_vel = Zero-Twist"]
    SAFETY --> ALARM["/audio/play = cliff_alarm"]
    SAFETY --> DASH["dashboard_bridge<br>→ WSS → Browser"]
  end

  subgraph CAN_Pfad ["CAN-Pfad direkt zum Fahrkern"]
    CAN --> DRIVE_CAN["Drive-Knoten<br>Freigabepruefung sperrt"]
    DRIVE_CAN --> MOTOR_STOP["tv=0, tw=0"]
  end

  style IR fill:#111D2B,stroke:#FF2A40,color:#FF2A40
  style MOTOR_STOP fill:#111D2B,stroke:#FF2A40,color:#FF2A40
  style CMDVEL fill:#111D2B,stroke:#FF2A40,color:#FF2A40
  style ROS2_Pfad fill:#0B131E,stroke:#517C96,color:#cdd9e5
  style CAN_Pfad fill:#0B131E,stroke:#00FF66,color:#cdd9e5
```

Der Pi 5 benötigte vom Empfang von `/cliff` bis zum Nullbefehl auf `/cmd_vel` höchstens 1,9 ms. Den Bremsweg separat erfassen (SIA-01).

Am 27.12.2026 auf dem Bock (Drive 4.3.0, Sensor 3.3.0) meldete `0x220` bei Kante nach 0,4 / 17,4 / 72,5 ms null. Beim Ausfall von `0x120` vergingen dreimal 242,4 ms ab dem letzten Frame, jeweils in gleicher Taktlage. Das 80-ms-Raster der [Telemetrie](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/validation/Stoppzeiten/README.md) lässt die tatsächliche Sperrentscheidung (SIA-03), die PWM an beiden Pins (SIA-12) und den mechanischen Stillstand offen.
