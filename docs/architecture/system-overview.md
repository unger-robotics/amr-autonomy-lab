---
title: Systemuebersicht
description: Drei-Ebenen-Architektur der AMR-Plattform mit Systemdiagramm und Datenfluss.
---

# Systemuebersicht

Der AMR besteht aus einem Raspberry Pi 5 als zentralem ROS2-Rechner und zwei ESP32-S3-Knoten fuer echtzeitnahe I/O- und Regelaufgaben.

## Drei-Ebenen-Modell

| Ebene | Bezeichnung | Komponenten | Aufgabe |
|-------|-------------|-------------|---------|
| A | Fahrkern sowie Sensor- und Sicherheitsbasis | Drive-Knoten, Sensor-Knoten (ESP32-S3) | Echtzeit-Regelung, Sensorerfassung, Sicherheits-Basisfunktionen |
| B | Bedien- und Leitstandsebene | Pi 5 (ROS2, Nav2, SLAM), Benutzeroberflaeche (React) | Koordination, Kartierung, Navigation, Fernsteuerung |
| C | Intelligente Interaktion | Hailo-8L, Gemini Cloud, gTTS, ReSpeaker | Objekterkennung, Sprachausgabe, semantische Beschreibung |

Ebene A arbeitet autonom — der CAN-Notstopp funktioniert ohne Pi 5. Ebene B setzt auf micro-ROS-Kommunikation mit A auf. Ebene C ist vollstaendig optional und ueber Launch-Argumente zuschaltbar.

## Hauptkomponenten

- **Pi 5:** ROS2, SLAM, Navigation, Dashboard-Bridge, optionale Vision, Audio-Feedback und TTS-Sprachausgabe (MAX98357A I2S)
- **Drive-Knoten:** Motoransteuerung, Encoder, PID, Odometrie, LED
- **Sensor-Knoten:** Ultraschall, Cliff, IMU, Batterie, Servo (PCA9685 PWM)
- **Peripherie:** LiDAR, Kamera, optionale Hailo-/Gemini-Pipeline

## Systemdiagramm

[![Fahrkern und Sensorik auf zwei ESP32-S3, Leitstand auf dem Pi 5 und optionale Bild- und Sprachverarbeitung.](../assets/diagramme/system.svg)](../assets/diagramme/system.svg "SVG in voller Größe öffnen")

## Docker-Container-Grenzen

[![Der Pi stellt ROS 2 im Container Geräte und Daten bereit. Karten liegen in ~/amr_maps auf dem Host.](../assets/diagramme/docker.svg)](../assets/diagramme/docker.svg "SVG in voller Größe öffnen")

Der Pi behält [Karten](../ros2/slam.md#karte-speichern) in `~/amr_maps` und [Referenzaufnahmen](../ros2/referenz-bags.md) in `~/amr_bags`, wenn der Container neu angelegt wird. Vorher alle Karten sichern, die nur im Container liegen.

## TF-Baum

[![Von map über odom zu base_link. Laser, Kamera und Ultraschall sind feste Kindrahmen von base_link.](../assets/diagramme/tf-baum.svg)](../assets/diagramme/tf-baum.svg "SVG in voller Größe öffnen")

Der LiDAR ist 180 Grad gedreht montiert — die TF-Transformation (`yaw=pi`) kompensiert dies.
