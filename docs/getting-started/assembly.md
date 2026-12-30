---
title: Aufbau und Ersteinrichtung
description: Schritt-fuer-Schritt Ersteinrichtung der AMR-Plattform.
---

# Aufbau und Ersteinrichtung

## Voraussetzungen

### Software

- Docker ab Version 20.x
- Docker Compose ab Version 2.x
- PlatformIO CLI (`pip install platformio`)
- Node.js für das [Dashboard](../dashboard.md#10-build-und-entwicklung), lokal geprüft mit 24.24.0
- mkcert (HTTPS-Zertifikate)
- Optional `GEMINI_API_KEY` in `amr/docker/.env` (Gemini-Szenenanalyse in `use_vision`, Gemini Audio-STT in `use_voice`; Hailo-Runner und TTS brauchen keinen Schluessel)

### Gruppenzugehoerigkeit

Das Benutzerkonto muss Mitglied der Gruppen `docker`, `dialout`, `video` und `audio` sein:

```bash
id -nG   # Ausgabe muss docker, dialout, video, audio enthalten
```

## 1. Host-Setup

Aus dem Projektstamm auf dem Pi ausführen. `host_setup.sh` prüft die vier Gruppen des aufrufenden Kontos und das Vorhandensein der MCU-Regeln. Fehlen die Regeln, ordnet das interaktive `udev_setup.sh` die Seriennummern zu.

```bash
cd amr/docker
sudo bash host_setup.sh
if [ ! -f /etc/udev/rules.d/99-amr-mcu.rules ]; then
    sudo bash ../scripts/udev_setup.sh
fi
```

Nach Gruppenänderungen vollständig ab- und wieder anmelden. Als regulärer Benutzer vor dem Upload prüfen, ob `docker`, `dialout`, `video` und `audio` aktiv sind und beide Links auf die richtigen Geräte zeigen.

```bash
id -nG
ls -l /dev/amr_drive /dev/amr_sensor
mkdir -p "$HOME/amr_bags" "$HOME/amr_maps"
```

Für getauschte Controller siehe [Serielle Ports](../serial_port_management.md#einrichtung). Bestehende [Karten sichern](../ros2/slam.md#karte-speichern), bevor Compose den Container neu erstellt. Alle weiteren Blöcke mit `cd amr/…` beginnen im Projektstamm.

## 2. Docker-Image bauen

```bash
cd amr/docker/
docker compose build    # ~15–20 Min auf Pi 5
```

## 3. Setup verifizieren

```bash
cd amr/docker/
./verify.sh
```

Bei `Verifikation BESTANDEN` ist `FAIL` null. Auch die `WARN`-Einträge prüfen. Fehlende Geräte können als Warnung erscheinen.

## 4. Firmware flashen

!!! warning "Immer `-e` angeben"
    `pio run -t upload` ohne `-e` flasht ALLE Environments.

Beide Befehle einzeln vom Projektstamm aus ausführen. Vor dem Upload die seriellen Ports freigeben. Jeden Monitor (921600 Baud) mit `Ctrl+C` schließen, bevor der nächste Schritt oder ein micro-ROS-Agent startet.

### Drive-Knoten

```bash
(cd amr/mcu_firmware/drive_node && pio run -e drive_node -t upload -t monitor)
```

### Sensor-Knoten

```bash
(cd amr/mcu_firmware/sensor_node && pio run -e sensor_node -t upload -t monitor)
```

Erster Build pro Knoten: ~15 Min (micro-ROS aus Source). Die interne Status-LED am Drive-Knoten (GPIO 21) zeigt den Betriebszustand. D10/GPIO 9 steuert den externen LED-Streifen über den MOSFET.

- **Langsames Blinken:** Suche nach micro-ROS-Agent (normal vor Container-Start)
- **Schnelles Blinken:** Initialisierungsfehler, Neustart nach 4 s
- **Heartbeat:** Betriebsbereit

## 5. ROS2-Workspace bauen

```bash
cd amr/docker/
./run.sh colcon build --packages-select my_bot --symlink-install
```

## 6. Inbetriebnahme

### Serielle Schnittstellen freigeben

```bash
sudo fuser -v /dev/amr_drive /dev/amr_sensor    # Keine aktiven Prozesse
```

### Roboter einschalten

1. Vor dem Anschluss des Akkus die 10-A-Hauptsicherung am Akku prüfen (SIA-10)
2. USB-C-Verbindungen beider ESP32-S3 pruefen
3. RPLIDAR A1 per USB anschliessen
4. Warten bis Status-LED langsam blinkt

### ROS2-Stack starten

**J5 ist noch nicht freigegeben.** Die Standprüfung BA-04 über 600 Sekunden mit Bodenkontakt steht aus. Keine Fahrbefehle oder Navigationsziele senden.

```bash
cd amr/docker/
./run.sh ros2 launch my_bot full_stack.launch.py
```

### Verbindung pruefen

```bash
./run.sh exec ros2 topic hz /odom    # ~18–22 Hz
./run.sh exec ros2 topic hz /cliff   # ~20 Hz
./run.sh exec ros2 topic hz /scan    # ~7–8 Hz
```
