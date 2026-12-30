---
title: Ueberblick
description: Einfuehrung in die AMR-Plattform und Schnellstart-Anleitung.
---

# Ueberblick

Die **AMR-Plattform** (Autonomous Mobile Robot) ist ein offenes Robotik-Projekt, das im Rahmen einer Projektarbeit entsteht. Die Plattform dient als Lernplattform fuer autonomes Fahren (Kfz) und die Entwicklung folgt dem VDI-2206-V-Modell fuer mechatronische Systeme.

## Kerndaten

| Eigenschaft | Wert |
|-------------|------|
| **Antrieb** | Differentialantrieb, JGA25-370-Motoren (1:34) |
| **Sensorik** | RPLIDAR A1 (360 Grad LiDAR), MPU-6050 (IMU), IR-Cliff, HC-SR04 |
| **KI-Beschleuniger** | Hailo-8L (13 TOPS) |
| **Kamera** | Pan/Tilt mit TowerPro MG996R Servos |
| **Akku** | 3S Li-Ion (Samsung INR18650-35E, 11.1 V, 3.35 Ah) |
| **Rechner** | Raspberry Pi 5 (8 GB), ROS 2 Jazzy im Docker |
| **MCU** | 2x Seeed XIAO ESP32-S3 (FreeRTOS + micro-ROS) |

## Schnellstart

### 1. Repository klonen

```bash
git clone https://github.com/unger-robotics/amr-autonomy-lab.git
cd amr-autonomy-lab
```

### 2. Host-Setup und Docker-Image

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

Die folgenden Blöcke beginnen im Projektstamm. [Alte Karten sichern](../ros2/slam.md#karte-speichern), bevor Compose den Container neu erstellt.

```bash
cd amr/docker
docker compose build
./run.sh colcon build --packages-select my_bot --symlink-install
```

### 3. Firmware flashen

Beide Befehle einzeln vom Projektstamm aus ausführen. Vor dem Upload die seriellen Ports freigeben. Jeden Monitor (921600 Baud) mit `Ctrl+C` schließen, bevor der nächste Schritt oder ein micro-ROS-Agent startet.

```bash
(cd amr/mcu_firmware/drive_node && pio run -e drive_node -t upload -t monitor)
(cd amr/mcu_firmware/sensor_node && pio run -e sensor_node -t upload -t monitor)
```

### 4. ROS2-Stack starten

Vor dem Anschluss des Akkus die **10-A-Hauptsicherung** prüfen. **J5 ist noch nicht freigegeben.** Die Standprüfung BA-04 über 600 Sekunden mit Bodenkontakt steht aus. Keine Fahrbefehle oder Navigationsziele senden.

```bash
cd amr/docker/
./run.sh ros2 launch my_bot full_stack.launch.py
```

### 5. Verbindung pruefen

In einem zweiten Terminal in `amr/docker` prüfen.

```bash
./run.sh exec ros2 topic list
./run.sh exec ros2 topic hz /odom     # Erwartet: ~20 Hz
./run.sh exec ros2 topic hz /cliff    # Erwartet: ~20 Hz
```

## Naechste Schritte

- [Hardware-Stueckliste](bom.md) — Verbaute Komponenten mit Spezifikationen
- [Aufbau](assembly.md) — Ersteinrichtung und Inbetriebnahme
- [Systemuebersicht](../architecture/system-overview.md) — Architekturdiagramm
