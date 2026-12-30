---
description: >-
  Komponentenuebersicht der Drei-Ebenen-Architektur mit Hauptmodulen
  und Systemlogik.
---

# Architektur

## Aufbau

Der AMR besteht aus einem Raspberry Pi 5 als zentralem ROS2-Rechner und zwei ESP32-S3-Knoten fuer echtzeitnahe I/O- und Regelaufgaben. Die Architektur gliedert sich in drei Ebenen mit klarer Verantwortungstrennung.

Detaillierte Beschreibungen der einzelnen Architekturaspekte:

- [Systemuebersicht](architecture/system-overview.md) — Drei-Ebenen-Modell, Hauptkomponenten, Datenflussdiagramm
- [Zwei-Ebenen-Architektur](architecture/two-tier.md) — Sicherheitsarchitektur (6 Ebenen), Dual-Core-Pattern, Watchdog
- [Kommunikation](architecture/communication.md) — Dual-Path (micro-ROS/UART + CAN-Bus), CAN-Notstopp-Redundanzpfad

Versionen und Testnachweise: [Hardware und Software](reference/hardware-software.md)

## Vollstaendiges Systemdiagramm

[![Fahrkern und Sensorik auf zwei ESP32-S3, Leitstand auf dem Pi 5 und optionale Bild- und Sprachverarbeitung.](assets/diagramme/system.svg)](assets/diagramme/system.svg "SVG in voller Größe öffnen")

Die Grafik ordnet die Komponenten nach ihrer Aufgabe. Die [Knotenübersicht](ros2/nodes.md) und die [Topics und Startparameter](ros2_system.md) nennen die Programme und Schnittstellen. [Kamerabilder und Sprache](vision_pipeline.md) gehören zur optionalen Ebene C.

## Docker-Container-Grenzen

[![Der Pi stellt ROS 2 im Container Geräte und Daten bereit. Karten liegen in ~/amr_maps auf dem Host.](assets/diagramme/docker.svg)](assets/diagramme/docker.svg "SVG in voller Größe öffnen")

Der Container laeuft mit `network_mode: host` und `privileged: true`, um Zugriff auf serielle Geraete, Audio-Hardware und SocketCAN zu ermoeglichen. Host-only-Prozesse (Hailo-Runner, Dashboard-Dev-Server) kommunizieren ueber localhost-Ports.

## Datenfluss Ende-zu-Ende

Wie reagieren Fahrkern und Dashboard auf eine Kante?

[![Bei einer Kante sperrt der Fahrkern über CAN. Parallel veranlasst /cliff den Nullbefehl auf dem Pi und informiert das Dashboard.](assets/diagramme/kantenerkennung.svg)](assets/diagramme/kantenerkennung.svg "SVG in voller Größe öffnen")

Der Sensor-Knoten meldet die Kante über CAN direkt an den Fahrkern. Parallel veröffentlicht er `/cliff` über micro-ROS. Auf dem Pi lesen `cliff_safety_node` und `dashboard_bridge` dieses Topic unabhängig voneinander.

Der Pi 5 benötigte vom Empfang von `/cliff` bis zum Nullbefehl auf `/cmd_vel` höchstens 1,9 ms. Den Bremsweg separat erfassen (SIA-01).

Am 27.12.2026 auf dem Bock (Drive 4.3.0, Sensor 3.3.0) meldete `0x220` bei Kante nach 0,4 / 17,4 / 72,5 ms null. Beim Ausfall von `0x120` vergingen dreimal 242,4 ms ab dem letzten Frame, jeweils in gleicher Taktlage. Das 80-ms-Raster der [Telemetrie](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/validation/Stoppzeiten/README.md) lässt die tatsächliche Sperrentscheidung (SIA-03), die PWM an beiden Pins (SIA-12) und den mechanischen Stillstand offen.

## Architekturregel

Zeitkritische Low-Level-Funktionen bleiben auf den MCU-Knoten. Koordination, Kartierung und Navigation bleiben auf dem Pi 5.

## TF-Baum

[![Von map über odom zu base_link. Laser, Kamera und Ultraschall sind feste Kindrahmen von base_link.](assets/diagramme/tf-baum.svg)](assets/diagramme/tf-baum.svg "SVG in voller Größe öffnen")

Der LiDAR ist 180° gedreht montiert — die TF-Transformation (`yaw=pi`) kompensiert dies.

## Weitergehende Details

| Bereich | Dokument |
|---------|----------|
| Firmware (Drive-Knoten, Sensor-Knoten) | `amr/mcu_firmware/CLAUDE.md` |
| ROS2-System (Topics, Launch, Nodes) | [Topics und TF-Baum](ros2_system.md) |
| Dashboard (Komponenten, API) | [Dashboard](dashboard.md) |
| Vision-Pipeline | [Vision-Pipeline](vision_pipeline.md) |
| Hardware und Schaltplan | `hardware/docs/hardware-setup.md` |
| CAN-Bus Spezifikation | `hardware/can-bus/CAN-Bus.md` |
| Referenzwerte der Baseline | `planung/baseline_k0_referenzwerte.md` |
| Serielle Ports und udev | [Serielle Schnittstellen](serial_port_management.md) |
| Roboter-Parameter | [Roboter-Parameter](robot_parameters.md) |
| Build und Deployment | [Build und Deployment](build_and_deploy.md) |
| Systemdokumentation | [Systemdokumentation](systemdokumentation.md) |
| Benutzerhandbuch | [Benutzerhandbuch](benutzerhandbuch.md) |
