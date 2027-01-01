---
description: >-
  Schritt-fuer-Schritt-Anleitung fuer Firmware-Kompilation,
  Docker-Build und Dashboard-Deployment.
---

# Build und Deployment

Das [Benutzerhandbuch](benutzerhandbuch.md) führt durch die Inbetriebnahme. Die [Entwicklerinfo](projekt/Entwicklerinfo.md) zeigt, wie du Änderungen zuerst ohne Fahrzeug prüfst.

## Entwicklerinfo zur Projektarbeit

**[AMR-Projektarbeit nach VDI 2206 im Messlabor herunterladen (PDF, 46 Seiten)](https://www.messlabor.cloud/amr-projektarbeit.pdf)**

Die [XeLaTeX-Quellen](https://github.com/unger-robotics/amr-autonomy-lab/tree/main/projektarbeit/latex) liegen in `projektarbeit/latex/`. Diese Befehle setzen die PDF vom Projektstamm aus neu und melden unter anderem fehlende Verweise.

```bash
make -C projektarbeit/latex -B
make -C projektarbeit/latex check
```

Die lokale Ausgabe liegt in `projektarbeit/latex/main.pdf`. Erst `make -C projektarbeit/latex druckfassung` ersetzt die [PDF im Repository](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/projektarbeit/AMR-Projektarbeit.pdf). Nach einem Push die Druckfassung im Messlabor separat aktualisieren.

## Firmware (PlatformIO, zwei getrennte Projekte)

Die MCU-Firmware besteht aus zwei getrennten PlatformIO-Projekten mit identischem Dual-Core-Pattern (Core 0: micro-ROS Executor, Core 1: Echtzeit-Datenerfassung + CAN).

Vor dem Upload die [einmalige Einrichtung](#einmalige-einrichtung) abschließen und [die Zuordnung beider Geräte prüfen](serial_port_management.md#einrichtung). Beide Befehle einzeln vom Projektstamm aus ausführen. Vor dem Upload die seriellen Ports freigeben. Jeden Monitor (921600 Baud) mit `Ctrl+C` schließen, bevor der nächste Schritt oder ein micro-ROS-Agent startet.

### Betriebsfirmware

```bash
(cd amr/mcu_firmware/drive_node && pio run -e drive_node -t upload -t monitor)
(cd amr/mcu_firmware/sensor_node && pio run -e sensor_node -t upload -t monitor)
```

Zum Kompilieren ohne Upload jeweils `-t upload -t monitor` weglassen.

### Separate LED-Diagnose

`led_test` ersetzt die Betriebsfirmware des Drive-Knotens. Nur für die Diagnose des MOSFET-Ausgangs D10/GPIO 9 verwenden. Vor dem Betrieb wieder `drive_node` flashen. Die interne Status-LED liegt an GPIO 21.

```bash
(cd amr/mcu_firmware/drive_node && pio run -e led_test -t upload -t monitor)
```

Erster Build pro Knoten: ~15 Min (micro-ROS aus Source). Folgebuilds gecached.

### Firmware-Pruefung des Drive-Knoten

Falls unklar ist, ob die korrekte Firmware laeuft:

```bash
timeout 3 cat /dev/amr_drive | od -A x -t x1z | head -3
```

Kriterium:

* Binäre XRCE-DDS-Daten mit `0x7e`-Header zeigen Protokollverkehr. Den Firmwarestand separat prüfen.
* Text wie `duty= 255/1023`: falsches Environment (`led_test`)

Falls die falsche Firmware aktiv ist:

```bash
cd amr/mcu_firmware/drive_node
pio run -e drive_node -t upload
```

## ROS2 und Docker

ROS 2 Jazzy laeuft auf dem Pi 5 im Docker-Container (`amr_ros2`, Image `amr-ros2-jazzy:latest`). Das Docker-Image wird aus `amr/docker/Dockerfile` gebaut.

### Einmalige Einrichtung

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

Vor dem ersten Start mit geänderter Compose-Datei [alte Karten sichern](ros2/slam.md#karte-speichern). Dann aus dem Projektstamm das Image bauen.

```bash
(cd amr/docker && docker compose build)
```

### Container-Wrapper `run.sh`

Der Convenience-Wrapper `amr/docker/run.sh` verwaltet den Container-Lebenszyklus:

```bash
cd amr/docker/
./run.sh                                          # Interaktive Shell
./run.sh bash                                     # Interaktive Shell (explizit)
./run.sh ros2 topic list                          # Einzelbefehl ausfuehren
./run.sh ros2 launch my_bot full_stack.launch.py  # Full-Stack starten
./run.sh colcon build --packages-select my_bot --symlink-install  # Build
./run.sh exec bash                                # Zweites Terminal im laufenden Container
```

`run.sh` erledigt automatisch:

* Container via `docker compose up -d` starten (falls nicht laufend)
* udev-Symlinks (`/dev/amr_drive`, `/dev/amr_sensor`) im Container anlegen
* Kamera-Bridge-Pruefung bei `use_camera:=True`

### Colcon Build

```bash
./run.sh colcon build --packages-select my_bot --symlink-install
```

### Verifikation

```bash
./verify.sh    # Image, Gerätezugriff, Pakete und Build
```

Bei `Verifikation BESTANDEN` ist `FAIL` null. Auch die `WARN`-Einträge prüfen. Fehlende Geräte können als Warnung erscheinen.

## Full-Stack Launch

**J5 ist noch nicht freigegeben.** Die Standprüfung BA-04 über 600 Sekunden mit Bodenkontakt steht aus. Keine Fahrbefehle oder Navigationsziele senden.

### Launch-Argumente

| Argument | Default | Beschreibung |
|---|---|---|
| `use_slam` | `True` | SLAM Toolbox (async Modus) |
| `use_nav` | `True` | Nav2 Navigation Stack |
| `use_rviz` | `False` | RViz2 Visualisierung |
| `use_sensors` | `True` | Serieller Sensor-Agent. Bei `False` und `use_can:=True` publiziert die CAN-Brücke auf den Standard-Topics |
| `use_dashboard` | `False` | Dashboard-Bridge (WebSocket :9090, MJPEG :8082) |
| `use_camera` | `False` | Kamera-Knoten (v4l2_camera_node) |
| `use_vision` | `False` | Vision-Pipeline (Hailo UDP + Gemini) |
| `use_cliff_safety` | `True` | Cliff-Safety cmd_vel-Multiplexer |
| `use_audio` | `False` | Audio-Feedback (MAX98357A I2S, Docker-Volume `asound.conf` fuer softvol) |
| `use_can` | `False` | CAN-to-ROS2 Bridge (SocketCAN) |
| `use_tts` | `False` | TTS-Sprachausgabe (Gemini-Semantik via gTTS) |
| `use_respeaker` | `False` | ReSpeaker Mic Array DoA/VAD |
| `use_voice` | `False` | Spracherkennung mit `use_respeaker:=True`. Die Verarbeitung von `/voice/command` benötigt `use_dashboard:=True` |
| `drive_serial_port` | `/dev/amr_drive` | Serieller Port Drive-Knoten |
| `sensor_serial_port` | `/dev/amr_sensor` | Serieller Port Sensor-Knoten |
| `camera_device` | `/dev/video10` | Video-Device (v4l2loopback-Bridge) |
| `params_file` | `nav2_params.yaml` | Nav2 Parameter-Datei |
| `slam_params_file` | `mapper_params_online_async.yaml` | SLAM Toolbox Parameter-Datei |

### Haeufige Startkombinationen

```bash
cd amr/docker/

# Nur SLAM (ohne Navigation)
./run.sh ros2 launch my_bot full_stack.launch.py use_nav:=False

# SLAM + Navigation + Dashboard (ohne RViz)
./run.sh ros2 launch my_bot full_stack.launch.py use_dashboard:=True use_rviz:=False

# Vollsystem mit Kamera und Vision
./run.sh ros2 launch my_bot full_stack.launch.py \
    use_dashboard:=True use_camera:=True use_vision:=True use_rviz:=False
```

## ESP32-Reset

Die ESP32-S3-Knoten besitzen keine eigenstaendige Reconnection-Logik fuer den micro-ROS-Agent. Ein Reset vor dem Containerstart stellt sicher, dass die Knoten beim Agent-Start in den Wartezustand eintreten.

```bash
python3 -c "
import serial, time
for name, port in [('Drive', '/dev/amr_drive'), ('Sensor', '/dev/amr_sensor')]:
    try:
        s = serial.Serial(port, 921600)
        s.dtr = False
        s.rts = True
        time.sleep(0.1)
        s.dtr = False
        s.rts = False
        time.sleep(0.1)
        s.close()
        print(f'{name} ({port}) reset OK')
    except Exception as e:
        print(f'{name} ({port}) reset FEHLER: {e}')
time.sleep(2)
print('Warte 2s auf Boot...')
"
```

## Gemini API-Schluessel

Ein Gemini API-Schluessel wird fuer die Gemini-Szenenanalyse (`gemini_semantic_node` in `use_vision`) benoetigt und optional fuer Gemini Audio-STT in der Sprachsteuerung (ohne Schluessel faellt sie auf lokales faster-whisper zurueck). Hailo-Runner und TTS-Sprachausgabe (gTTS) kommen ohne Schluessel aus.

```bash
# Schluessel erstellen unter https://aistudio.google.com/apikey
# Ablage nur in amr/docker/.env (per .gitignore ausgeschlossen), Rechte 600:
#   GEMINI_API_KEY=<schluessel>
chmod 600 amr/docker/.env

# Pruefen, ohne den Schluessel auszugeben (nur die letzten vier Zeichen)
echo "...${GEMINI_API_KEY: -4}"

# docker-compose.yml reicht GEMINI_API_KEY in den Container durch.
# Modell: Default gemini-2.5-flash, aenderbar ueber GEMINI_VISION_MODEL bzw. GEMINI_VOICE_MODEL
```

Den Schluessel nie im Klartext ausgeben, in Dateien des Repositorys schreiben oder als URL-Parameter in Logs gelangen lassen.

## Vollstart (alle Subsysteme, vier Terminals)

Dieser Ablauf startet das Gesamtsystem fuer den Live-Betrieb mit SLAM, Kamera, Dashboard, Hailo-basierter Objekterkennung, CAN-Bus, Sprachsteuerung und semantischer Auswertung.

### Voraussetzungen

- Für echte Detektionen das HEF-Modell separat unter `hardware/models/yolov8s.hef` ablegen. Die Datei ist von Git ausgeschlossen.
- Für `npm run dev` müssen vor dem Start von Bridge und Vite `amr.local+5.pem` und `amr.local+5-key.pem` in `dashboard/` liegen. [Zertifikate lokal einrichten](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/planung/https-setup-amr-dashboard.md) und den privaten Schlüssel weder weitergeben noch einchecken. Der HTTP-Fallback der Bridge gilt für Vite nicht. `npm run build` benötigt keine PEM-Dateien.
- `GEMINI_API_KEY` ist in `amr/docker/.env` oder der Host-Umgebung gesetzt (siehe oben), sonst laeuft die Szenenanalyse nicht.
- Das Docker-Image ist aktuell (`docker compose build`).
- Kein anderer Prozess blockiert die seriellen Ports.
- Auf dem Drive-Knoten laeuft die korrekte Firmware, nicht `led_test`.

### Startsequenz

Der Live-Betrieb benoetigt vier Terminals. T1 ist einmalig (Reset + Pruefung), T2-T4 sind langlebige Prozesse.

### T1: Reset beider ESP32-S3 via DTR/RTS (einmalig)

```bash
lsusb
ls /dev/ttyACM* /dev/ttyUSB* /dev/amr_*
cd ~/amr-autonomy-lab
python3 -c "import serial,time;[exec('s=serial.Serial(p,921600);s.dtr=False;s.rts=True;time.sleep(0.1);s.dtr=True;s.rts=False;time.sleep(0.05);s.dtr=False;s.close()') for p in ['/dev/amr_drive','/dev/amr_sensor']]"
```

### T2: Full-Stack Launch mit allen Subsystemen

```bash
cd ~/amr-autonomy-lab/amr/docker
./run.sh ros2 launch my_bot full_stack.launch.py \
    use_dashboard:=True use_camera:=True use_vision:=True \
    use_audio:=True use_respeaker:=True use_tts:=True \
    use_voice:=True use_can:=True
```

Erfolgsindikatoren:

* `micro_ros_agent_drive`: `session established`
* `micro_ros_agent_sensor`: `session established`
* `slam_toolbox`: `Registering sensor`
* `dashboard_bridge`: WebSocket- und MJPEG-Server gestartet
* `gemini_semantic_node`: Modell konfiguriert
* `hailo_udp_receiver`: wartet auf den Host-Runner
* `can_bridge_node`: CAN-Bus verbunden

### T3: Hailo-8L Vision auf dem Host (Python 3.13)

```bash
cd ~/amr-autonomy-lab
python3 amr/scripts/host_hailo_runner.py
```

Zum Testen ohne Hailo sendet der folgende alternative Start **synthetische** Objekte per UDP. Mit aktivem Empfänger erscheinen diese auf `/vision/detections`.

```bash
cd ~/amr-autonomy-lab
PYTHONUNBUFFERED=1 python3 amr/scripts/host_hailo_runner.py --fallback
```

Im Hardwarebetrieb muss der Runner den MJPEG-Stream der Dashboard-Bridge erreichen. Der Fallback benötigt diesen Stream nicht und belegt keine Erkennung am Fahrzeug.

### T4: Vite-Dev-Server Dashboard

```bash
cd ~/amr-autonomy-lab/dashboard
npm run dev
```

Die Benutzeroberflaeche ist danach erreichbar unter `https://amr.local:5173/`.

### Verifikation

Im laufenden System ueber ein zweites Terminal pruefen:

```bash
cd ~/amr-autonomy-lab/amr/docker
./run.sh exec bash
```

Dann im Container:

```bash
ros2 topic list --no-daemon
timeout 5 ros2 topic hz /odom
timeout 5 ros2 topic hz /scan
ros2 topic echo /odom --once --no-daemon
ros2 topic echo /vision/detections --once --no-daemon
```

Erwartete Kerndaten:

* `/odom` aktiv (~20 Hz)
* `/scan` aktiv (~7-8 Hz)
* `/map` aktiv
* `/camera/image_raw` aktiv
* `/vision/detections` aktiv nach Start des Hailo-Runners

### System herunterfahren

1. Fahrzeug zum Stillstand bringen, Stillstand prüfen und benötigte [Karten sichern](ros2/slam.md#karte-speichern).
2. Im Vier-Terminal-Ablauf den Host-Runner in T3 und Vite in T4 mit `Ctrl+C` beenden.
3. ROS 2 in **T2** mit `Ctrl+C` beenden. Warten, bis die Eingabeaufforderung wieder erscheint.
4. In `amr/docker` nur den AMR-Dienst stoppen und den Zustand prüfen.

```bash
docker compose stop amr
docker compose ps -a amr
```

Der Container bleibt erhalten. Der Wächter im Container leitet bei `docker stop` ein geordnetes Ende ein.

`docker stop` ist kein Notstopp. Erzwungenes Beenden mit `docker kill` oder `docker rm -f` umgeht den Wächter. Die [historische Messung](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/planung/testanleitung_pr1_100hz.md) vom 25.12.2026 ergab aufgebockt ohne SLAM und Nav2 einmal 80 ms bis zur Nullmeldung. Die Zeit bis zum mechanischen Stillstand ist gesondert zu messen.

## CAN-Bus (SocketCAN)

`host_setup.sh` Sektion 7 installiert `can-utils` und den `can0.service` (systemd, 1 Mbit/s, txqueuelen=1000). Nach Aenderungen an `/boot/firmware/config.txt` ist ein Reboot noetig.

```bash
# CAN-Status pruefen
ip -details link show can0

# CAN-Bridge Diagnostik-Knoten (im Docker)
ros2 launch my_bot full_stack.launch.py use_can:=True

# ReSpeaker DoA/VAD-Knoten (im Docker)
ros2 launch my_bot full_stack.launch.py use_respeaker:=True

# Standalone CAN-Validierung (ohne Docker)
python3 amr/scripts/can_validation_test.py --duration 30
```

## Dashboard (React + Vite + TypeScript + Tailwind)

```bash
cd dashboard/
npm ci
npm run build                                   # Produktion (tsc + vite build)
npm run lint                                    # ESLint
npx tsc -b                                      # Beide TypeScript-Teilprojekte
npm run dev                                     # HTTPS mit lokalen Zertifikaten
```

Die Benutzeroberflaeche verbindet sich automatisch per WebSocket (`wss://amr.local:9090`) mit der `dashboard_bridge` im Container. SLAM-Kartenklick sendet ein Nav2 NavigateToPose Goal.

## Wartungsskripte

```bash
# Projekt-Abhaengigkeiten aktualisieren (npm, pip, PlatformIO, Docker, ROS2-Image)
./scripts/update_dependencies.sh
```

Ein Wartungs- und Diagnoseskript fuer das Host-System gibt es nicht mehr (`rover_wartung.sh` wurde entfernt). `update_dependencies.sh` fragt vor jedem Schritt nach, veraendert aber Pakete und ist kein Diagnosewerkzeug. Host-Updates per `apt` nur ausserhalb von Messkampagnen einspielen und vorher pruefen, ob Hailo-Treiber und Kamera-Bridge zum neuen Kernel passen (siehe [Update-Strategie](update_strategy.md)).

## Typische Fehlerbilder

### micro-ROS-Agent laeuft, aber keine Session

Ursachen:

* Falsche Drive-Knoten-Firmware (`led_test` statt `drive_node`)
* ESP32 nach Neustart nicht resettet

Massnahmen:

* `drive_node` explizit flashen: `cd amr/mcu_firmware/drive_node && pio run -e drive_node -t upload`
* DTR/RTS-Reset vor dem Containerstart erneut ausfuehren (siehe Abschnitt ESP32-Reset)

### SLAM meldet `Message Filter dropping message`

Ursache:

* `odom -> base_link` TF fehlt, meist wegen fehlender Verbindung zum Drive-Knoten

Massnahme:

```bash
ros2 topic echo /odom --once --no-daemon
```

Falls keine Daten: Drive-Knoten Reset und micro-ROS-Agent-Verbindung pruefen.

### Hailo meldet `HAILO_OUT_OF_PHYSICAL_DEVICES`

Mit `pgrep -af host_hailo_runner` die laufenden Prozesse prüfen. Nur die eigene alte Instanz in ihrem Terminal mit `Ctrl+C` beenden.

### Port-Konflikte bei Neustart

In `amr/docker` zuerst den Dienst und die Prozesse identifizieren.

```bash
docker compose ps -a amr
sudo fuser -v 8082/tcp 9090/tcp 5173/tcp 5174/tcp
```

Nur den eindeutig zugeordneten AMR-Prozess im zugehörigen Terminal beenden. Einen laufenden AMR-Stack geordnet herunterfahren. Andere Dienste unverändert lassen.

## Regel

Lange Kommandoablaeufe bleiben hier und nicht in `CLAUDE.md`.
