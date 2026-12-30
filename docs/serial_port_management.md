---
description: >-
  udev-Symlink-Verwaltung und stabile serielle Schnittstellenkonfiguration
  fuer beide ESP32-S3-Knoten.
---

# Serial-Port-Management

## Zweck

Stabile und konfliktarme Nutzung der seriellen Schnittstellen fuer Drive-Knoten, Sensor-Knoten und weitere Tools.

## udev-Symlinks

Beide ESP32-S3 (Seeed Studio XIAO) haben identische USB VID/PID. Die Linux-Enumeration (`/dev/ttyACM0` vs `/dev/ttyACM1`) ist nicht-deterministisch. Loesung: udev-Regeln basierend auf der Hardware-Seriennummer (`ATTRS{serial}`), die stabile Symlinks erzeugen.

| Symlink | ESP32-S3 | Funktion |
|---|---|---|
| `/dev/amr_drive` | #1 | Antrieb, PID, Odometrie, LED |
| `/dev/amr_sensor` | #2 | Ultraschall, Cliff, IMU, Batterie, Servo |

Die Seriennummern sind geraetespezifisch (beim ESP32-S3 aus der MAC-Adresse abgeleitet) und stehen deshalb nicht im Repository. `amr/scripts/udev_setup.sh` liest sie beim Einrichten selbst aus und schreibt sie nach `/etc/udev/rules.d/99-amr-mcu.rules`. Pruefen auf dem Pi:

```bash
udevadm info -a -n /dev/ttyACM0 | grep '{serial}' | head -n1
cat /etc/udev/rules.d/99-amr-mcu.rules
```

## Einrichtung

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

Bei fehlenden Links die Geräte neu anstecken und die Zuordnung erneut prüfen. Nach einem Tausch der Controller die Regeln mit `sudo bash ../scripts/udev_setup.sh` aus `amr/docker` neu erstellen. Bei unklarer Zuordnung den Upload auslassen.

Die `platformio.ini` beider Knoten verwenden diese Symlinks als `upload_port` und `monitor_port`.

## DTR/RTS-Reset-Sequenz

Nach einem Agent-Kill oder bei haengendem micro-ROS-Zustand muss der ESP32 per DTR/RTS zurueckgesetzt werden. Die Firmware hat keine Reconnection-Logik.

```python
setDTR(False)
setRTS(True)
time.sleep(0.1)
setDTR(True)
setRTS(False)
time.sleep(0.05)
setDTR(False)
```

## Konfliktvermeidung

- **Kein paralleler Zugriff:** Nur ein Prozess darf einen seriellen Port gleichzeitig oeffnen. PlatformIO-Monitor, micro-ROS Agent und `docker compose run` konkurrieren um denselben Port.
- Für den Hardwarebetrieb `./run.sh` verwenden. Bei Konflikten den Portinhaber mit `sudo fuser -v /dev/amr_drive /dev/amr_sensor` ermitteln.
- **Pruefschritte vor Agent-Start:**
  1. `ls -la /dev/amr_*` — Symlinks vorhanden?
  2. `lsof /dev/amr_drive /dev/amr_sensor` — kein anderer Prozess aktiv?
  3. `docker ps` — keine alten `run`-Container?

## Docker-Integration

### docker-compose.yml Device-Mapping

Die `docker-compose.yml` mappt die udev-Symlinks explizit in den Container:

```yaml
devices:
  - "/dev/amr_drive:/dev/amr_drive"     # ESP32-S3 #1 (Antrieb)
  - "/dev/amr_sensor:/dev/amr_sensor"   # ESP32-S3 #2 (Sensorik)
  - "/dev/ttyUSB0:/dev/ttyUSB0"         # RPLIDAR A1
  - "/dev/video10:/dev/video10"         # IMX296 Kamera (v4l2loopback-Bridge, dynamisch via cgroup)
  - "/dev/snd:/dev/snd"                 # I2S Audio-Ausgabe
```

Zusaetzlich sind Cgroup-Regeln fuer dynamisch eingesteckte USB-Geraete definiert (`c 166:* rmw` fuer ttyACM, `c 188:* rmw` fuer ttyUSB).

### Container-Symlinks via run.sh

Da Host-udev-Regeln im Container nicht greifen, erstellt `run.sh` nach dem Start des Containers die Symlinks manuell. Die Funktion `_setup_serial_symlinks` liest fuer jeden Symlink (`/dev/amr_drive`, `/dev/amr_sensor`) das Host-Ziel (z.B. `/dev/ttyACM0`) und erstellt per `docker exec ln -sf` den entsprechenden Symlink im Container.

**Wichtig:** `run.sh` verwendet `docker compose up -d` statt `docker compose run`, da `run` die `devices:`-Mappings aus der Compose-Datei ignoriert.

## micro-ROS Agent

Zwei separate Agents laufen im Docker-Container, jeweils auf einem eigenen seriellen Pfad. Die Standard-Ports werden im Launch-File (`full_stack.launch.py`) definiert:

```
drive_serial_port:=/dev/amr_drive    (Default)
sensor_serial_port:=/dev/amr_sensor  (Default)
```

Aufruf der Agents:

```
micro_ros_agent serial --dev /dev/amr_drive -b 921600
micro_ros_agent serial --dev /dev/amr_sensor -b 921600
```

Agent-Workspace: `source /opt/microros_ws/install/setup.bash` (nicht `/opt/ros/jazzy/`).
