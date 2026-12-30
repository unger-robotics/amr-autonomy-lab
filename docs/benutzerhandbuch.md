---
description: >-
  Bedienungsanleitung fuer Hardware-Inbetriebnahme, Systemstart,
  Betrieb und Fehlerdiagnose.
---

# Benutzerhandbuch: Autonomer mobiler Roboter (AMR)

## 1. Voraussetzungen

### 1.1 Hardware

Fuer den Betrieb werden die folgenden Hardware-Komponenten benoetigt:

* Raspberry Pi 5 mit 8 GB RAM und Debian Trixie.
* Zwei XIAO ESP32-S3 als Drive-Knoten (Fahrkern) und Sensor-Knoten (Sensor- und Sicherheitsbasis), jeweils per USB-C mit dem Raspberry Pi verbunden.
* Cytron MDD3A Motortreiber mit zwei JGA25-370-Gleichstrommotoren inklusive Hall-Encoder.
* RPLIDAR A1, per USB mit dem Raspberry Pi verbunden.
* 3S1P-Li-Ion-Akkupack mit 10,8 bis 12,6 V und 10-A-Hauptsicherung.
* Raspberry Pi Global Shutter Camera IMX296 mit CSI-Adapter von 22-polig Mini auf 15-polig.
* MPU6050-IMU, per I2C an D4 und D5 des Sensor-Knotens angebunden.
* Hailo-8L PCIe-KI-Beschleuniger ueber M.2-Anbindung am Raspberry Pi 5.
* MAX98357A-I2S-Verstaerker mit Lautsprecher an den I2S-Pins des Raspberry Pi 5.
* Infrarot-Kanten-Sensor MH-B an den GPIOs des Sensor-Knotens.

### 1.2 Software

Fuer den Betrieb werden die folgenden Software-Komponenten benoetigt:

* Docker ab Version 20.x.
* Docker Compose ab Version 2.x.
* PlatformIO CLI, installiert ueber `pip install platformio`.
* Zwei Firmware-Verzeichnisse unter `amr/mcu_firmware/drive_node/` und `amr/mcu_firmware/sensor_node/`.
* Für die Cloud-Funktionen optional ein Gemini-API-Schlüssel als Umgebungsvariable `GEMINI_API_KEY` in `amr/docker/.env`.

Das Benutzerkonto muss Mitglied der Gruppen `docker`, `dialout`, `video` und `audio` sein. Gruppenzugehoerigkeit pruefen:

```bash
id -nG
```

Die Ausgabe muss `docker`, `dialout`, `video` und `audio` enthalten.

---

## 2. Ersteinrichtung

Die Ersteinrichtung ist nur einmal erforderlich. Danach genuegt der Schnellstart aus Abschnitt 3. Fuer erweiterte Deployment-Optionen, den Live-Betrieb mit Vision und ESP32-Reset-Prozeduren siehe [build_and_deploy.md](build_and_deploy.md).

### 2.1 Host-Setup ausfuehren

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

Bei getauschten Geräten die [Regeln neu erstellen](serial_port_management.md#einrichtung). Bestehende [Karten vor der Umstellung sichern](ros2/slam.md#karte-speichern). Alle weiteren Blöcke mit `cd amr/…` beginnen im Projektstamm.

### 2.2 Docker-Image bauen

```bash
cd amr/docker/
docker compose build
```

Der erste Build benoetigt etwa 15 bis 20 Minuten auf dem Raspberry Pi 5. Folgebuilds nutzen den Docker-Cache und sind deutlich schneller.

### 2.3 Setup verifizieren

```bash
cd amr/docker/
./verify.sh
```

Bei `Verifikation BESTANDEN` ist `FAIL` null. Auch die `WARN`-Einträge prüfen. Fehlende Geräte können als Warnung erscheinen.

### 2.4 Firmware der ESP32-S3 flashen

Die Firmware muss auf beiden Knoten vorhanden sein. Updates werden getrennt fuer den Fahrkern und die Sensor- und Sicherheitsbasis eingespielt. Beim Upload immer `-e <environment>` angeben, da `pio run -t upload` ohne `-e` alle Environments flasht und das letzte die vorherigen ueberschreibt.

Beide Befehle einzeln vom Projektstamm aus ausführen. Vor dem Upload die seriellen Ports freigeben. Jeden Monitor (921600 Baud) mit `Ctrl+C` schließen, bevor der nächste Schritt oder ein micro-ROS-Agent startet.

Drive-Knoten flashen:

```bash
(cd amr/mcu_firmware/drive_node && pio run -e drive_node -t upload -t monitor)
```

Sensor-Knoten flashen:

```bash
(cd amr/mcu_firmware/sensor_node && pio run -e sensor_node -t upload -t monitor)
```

Upload und Monitor verwenden 921600 Baud. Der erste Build pro Knoten dauert etwa 15 Minuten, da micro-ROS aus den Quellen kompiliert wird. Folgebuilds sind durch den Cache deutlich schneller.

Am Drive-Knoten steuert D10/GPIO 9 den externen LED-Streifen über einen MOSFET. Die interne LED an GPIO 21 zeigt den Betriebszustand.

* Langsames Blinken: Suche nach dem micro-ROS-Agenten, normal vor dem Container-Start.
* Schnelles Blinken: Initialisierungsfehler, der Knoten startet nach 4 s neu. Wiederholt sich das, Agent-Konfiguration pruefen.
* Heartbeat im Automatikbetrieb: Betriebsbereitschaft.

### 2.5 ROS2-Workspace bauen

```bash
cd amr/docker/
./run.sh colcon build --packages-select my_bot --symlink-install
```

---

## 3. Inbetriebnahme (Schnellstart)

### 3.1 Serielle Schnittstellen freigeben

Vor dem Start muessen die seriellen Schnittstellen frei sein. Kein anderer Dienst darf die Geraete `/dev/amr_drive` und `/dev/amr_sensor` belegen.

```bash
sudo fuser -v /dev/amr_drive /dev/amr_sensor
```

Die Ausgabe von `fuser` darf keine aktiven Prozesse fuer beide Geraete zeigen. Zusaetzlich sicherstellen, dass keine alten Docker-Container die Ports blockieren:

```bash
docker ps
```

### 3.2 Roboter einschalten

Die Inbetriebnahme erfolgt in vier Schritten:

1. Vor dem Anschluss des Akkupacks die **10-A-Hauptsicherung** nahe am Akku prüfen (SIA-10).
2. USB-C-Verbindungen zwischen beiden ESP32-S3-Knoten und dem Raspberry Pi pruefen.
3. RPLIDAR A1 per USB anschliessen.
4. Warten, bis die Status-LED des Drive-Knotens langsam blinkt.

### 3.3 ROS2-Stack starten

**J5 ist noch nicht freigegeben.** Die Standprüfung BA-04 über 600 Sekunden mit Bodenkontakt steht aus. Keine Fahrbefehle oder Navigationsziele senden.

Für Kamerabild, Vision und Dashboard die zusätzlichen Prozesse und Voraussetzungen in [Abschnitt 4.3](#43-bedien-und-leitstandsebene-mit-vision) beachten. Die folgende Variante aktiviert auch RViz2 und benötigt X11.

Vollstaendigen Stack mit Lokalisierung und Kartierung (SLAM), Navigation, Bedien- und Leitstandsebene, Vision und Audio starten:

```bash
cd amr/docker/
./run.sh ros2 launch my_bot full_stack.launch.py \
    use_rviz:=True use_sensors:=True use_dashboard:=True use_camera:=True use_vision:=True use_audio:=True
```

Headless-Betrieb ohne RViz2 starten:

```bash
cd amr/docker/
./run.sh ros2 launch my_bot full_stack.launch.py \
    use_rviz:=False use_sensors:=True use_dashboard:=True use_camera:=True use_vision:=True use_audio:=True
```

Der Host-Prozess `host_hailo_runner` muss separat auf dem Host-System laufen, damit die hardwarebeschleunigte Bildverarbeitung verfuegbar ist (siehe Abschnitt 4.3).

### 3.4 Verbindung pruefen

In einem zweiten Terminal die verfuegbaren Topics und Frequenzen pruefen:

```bash
cd amr/docker/
./run.sh exec ros2 topic list
./run.sh exec ros2 topic hz /odom
./run.sh exec ros2 topic hz /cliff
```

Erwartete Werte:

* `/odom`: etwa 18 bis 22 Hz.
* `/cliff`: etwa 20 Hz.
* `/scan`: etwa 7 bis 8 Hz.

---

## 4. Betriebsmodi

Fuer die vollstaendige Tabelle aller Launch-Parameter siehe [ros2_system.md](ros2_system.md), Abschnitt 4.

### 4.1 Modus fuer Lokalisierung und Kartierung (SLAM)

**J5 ist noch nicht freigegeben.** Die Standprüfung BA-04 über 600 Sekunden mit Bodenkontakt steht aus. Keine Fahrbefehle oder Navigationsziele senden.

Für die spätere Kartierung per Joystick die Dashboard-Bridge einschalten und Vite wie in Abschnitt 4.3 separat starten.

```bash
cd amr/docker
./run.sh ros2 launch my_bot full_stack.launch.py use_nav:=False use_dashboard:=True
```

Die [Karte in einem zweiten Terminal sichern](ros2/slam.md#karte-speichern). Zuerst den Mount `~/amr_maps` prüfen. Nach dem Speichern müssen YAML und Bild auf dem Host vorhanden sein.

```bash
cd amr/docker
./run.sh exec ros2 run nav2_map_server map_saver_cli -f /amr_maps/my_map
```

### 4.2 Navigationsmodus

Die Standardkonfiguration aktiviert SLAM und Nav2. Dashboard und RViz2 sind standardmäßig aus. Für die spätere Bedienung per Kartenklick die Bridge mitstarten und Vite in einem zweiten Terminal öffnen. Navigationsziele erst nach Freigabe J5 senden.

```bash
cd amr/docker
./run.sh ros2 launch my_bot full_stack.launch.py use_dashboard:=True
```

Für ein Ziel über RViz2 mit eingerichtetem X11 `use_rviz:=True` wählen. Bei `use_slam:=False` fehlen in diesem Aufbau Karte und Position. Die Geschwindigkeitsgrenzen sind 0,15 m/s für Nav2 und 0,4 m/s für den Dashboard-Joystick.

### 4.3 Bedien- und Leitstandsebene mit Vision

Dieser Modus stellt die Benutzeroberflaeche, das Kamerabild und die Vision-Pipeline bereit. Fuer Komponentendetails, WebSocket-Protokoll und State Management siehe [dashboard.md](dashboard.md). Der Betrieb erfordert drei Terminals. Für `npm run dev` müssen vor dem Start von Bridge und Vite `amr.local+5.pem` und `amr.local+5-key.pem` in `dashboard/` liegen. [Zertifikate lokal einrichten](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/planung/https-setup-amr-dashboard.md) und den privaten Schlüssel weder weitergeben noch einchecken. Der HTTP-Fallback der Bridge gilt für Vite nicht. `npm run build` benötigt keine PEM-Dateien.

Für echte Detektionen die von Git ausgeschlossene Datei `hardware/models/yolov8s.hef` separat auf dem Pi bereitstellen.

**Terminal 1 — ROS2-Stack:**

```bash
cd amr/docker/
./run.sh ros2 launch my_bot full_stack.launch.py \
    use_dashboard:=True use_camera:=True use_vision:=True use_rviz:=False
```

**Terminal 2 — Hailo-Runner auf dem Host:**

```bash
cd ~/amr-autonomy-lab
PYTHONUNBUFFERED=1 python3 amr/scripts/host_hailo_runner.py \
    --model hardware/models/yolov8s.hef --threshold 0.35
```

Alternativ für einen Test ohne Hailo im Projektstamm starten. Der Fallback sendet synthetische Objekte per UDP. Mit aktivem Empfänger erscheinen auch diese auf `/vision/detections`.

```bash
PYTHONUNBUFFERED=1 python3 amr/scripts/host_hailo_runner.py --fallback
```

**Terminal 3 — Benutzeroberflaeche:**

```bash
cd ~/amr-autonomy-lab/dashboard
npm run dev
```

Die Benutzeroberflaeche ist danach erreichbar unter `https://amr.local:5173/`. Das Kamerabild wird als MJPEG-Stream ueber Port 8082 eingebunden. Erkennungen des Hailo-8L erscheinen als farbige Bounding-Boxen im Kamerabild. Navigationsziele koennen per Klick auf die SLAM-Karte gesetzt werden.

### 4.4 Manuelles Fahren

Fahrversuche erst nach J5. Im integrierten Betrieb den Dashboard-Joystick verwenden. Nach Loslassen oder Totmannstopp bleibt Nav2 gesperrt. Fuer die [Rueckgabe an Nav2](ros2/navigation.md#vorrang-und-rueckgabe-an-nav2) ist ein eigener ROS-Dienst vorgesehen.

**Nur als getrennter, aufgebockter Prüfstandsversuch mit freien Rädern.** Der direkte Befehl auf `/cmd_vel` umgeht die Sicherheitslogik. Keine anderen Sender auf diesem Topic zulassen. Der Versuch ist von der integrierten Abnahme ausgeschlossen.

```bash
./run.sh exec ros2 topic pub /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.1}, angular: {z: 0.0}}" --rate 10
```

Das Beenden mit `Ctrl+C` stoppt die Kommandouebertragung. Ab 500 ms ohne neuen Fahrbefehl sperrt die Firmware den Antrieb. Den mechanischen Stillstand separat prüfen.

### 4.5 CAN-Bus-Redundanz aktivieren

Der regulaere Datenfluss zwischen Sensorik und dem Host-Rechner erfolgt ueber micro-ROS via UART. Beide Knoten senden ihre Daten parallel auf dem CAN-Bus. Die CAN-to-ROS2-Bridge macht sie auf dem Pi 5 verfuegbar:

```bash
cd amr/docker/
./run.sh ros2 launch my_bot full_stack.launch.py use_can:=True
```

Mit `use_can:=True use_sensors:=True` arbeitet die CAN-Brücke passiv. Die fünf Sensorausgänge liegen unter `/can/imu`, `/can/range/front`, `/can/cliff`, `/can/battery` und `/can/battery_shutdown`. Die Standard-Topics gehören dem Sensor-Agenten. Die Brücke abonniert in diesem Modus kein `/servo_cmd` und sendet kein 0x150. Mit `use_sensors:=False` bleibt die bisherige aktive Brücke verfügbar. Beide Modi melden `/can/health`. [Messanleitung](validation.md#it-10).

CAN-Status pruefen:

```bash
ip -details link show can0
```

### 4.6 Sprachschnittstelle (ReSpeaker)

`use_respeaker:=True` aktiviert die Richtungserkennung (`/sound_direction`) und die Erkennung von Sprachaktivität (`/is_voice`). Für die Spracherkennung kommt `use_voice:=True` hinzu. Die Dashboard-Bridge verarbeitet `/voice/command`.

```bash
cd amr/docker
./run.sh ros2 launch my_bot full_stack.launch.py use_respeaker:=True use_voice:=True use_dashboard:=True
```

Der Parser erwartet für Navigation Koordinaten im Format `nav <x> <y>`. Die Dockingstation hat keine Ladefunktion. Vor der Freigabe J5 keine Fahrziele auslösen. Ein erkanntes „Stopp“ kann einen Softwarestopp anfordern. Spracherkennung und Übertragung garantieren keinen Halt.

---

## 5. Benutzeroberflaeche (Dashboard)

Die Benutzeroberflaeche ist unter `https://amr.local:5173/` erreichbar und bietet fünf Tabs (Steuerung, Aufgaben, Details, Sprache, Referenz), zwischen denen ueber die obere Tab-Leiste gewechselt wird. Technische Details zu Architektur, State Management und WebSocket-Protokoll stehen in [dashboard.md](dashboard.md).

„Aufgaben“ bietet einzelne Aufträge. Der frühere Validierungstab mit fünf Phase-5-Ergebnissen fehlt (FA-14 offen). „Referenz“ erklärt Bedienung und Sicherheit.

### 5.1 Steuerungsseite

Die Standardansicht zeigt vier Bereiche nebeneinander (Desktop) bzw. untereinander (Mobil):

* **Sidebar (links):** Verbindungsstatus, Latenz, Odometrie (x, y, Yaw), IMU-Heading, CPU-Temperatur, RAM/Disk-Auslastung, Batterie-SOC und ein Freitext-Kommandofeld (z.B. "fahre 1 m vorwaerts", "drehe 90 grad links", "nav 1.0 0.5", "help").
* **Kamerabild:** MJPEG-Livestream (Port 8082). Bei aktivierter Vision-Pipeline erscheinen farbige Bounding-Boxen der Hailo-8L-Objekterkennung und die semantische Beschreibung. Der AI-Schalter aktiviert/deaktiviert die Vision-Pipeline.
* **SLAM-Karte:** Belegungskarte mit Roboter-Position (Dreieck mit Glow-Effekt), Fahrpfad-Trail und Massstabsbalken. Ein Klick auf die Karte setzt ein Navigationsziel (siehe 5.3).
* **LiDAR:** 360-Grad-Polardarstellung der Laserscandaten mit farbkodierten Entfernungswerten.

Unterhalb dieser vier Bereiche befinden sich:

* **Joystick:** Virtuelle 2D-Steuerung (nipplejs). Begrenzt auf 0,4 m/s linear und 1,0 rad/s angular.
* **Servo-Steuerung:** Pan- und Tilt-Regler fuer die Kamera-Plattform (PCA9685).
* **Hardware-Steuerung:** Motor-Limit (0-100%), Servo-Geschwindigkeit (1-10), LED-PWM (0-255).

### 5.2 Detailseite

Die Detailseite zeigt erweiterte System- und Sensorinformationen:

* **Aktive Geraete:** Status und Frequenz von sechs Geraeten (ESP32 Drive, ESP32 Sensor, RPLidar, IMX296-Kamera, Hailo-8L, INA260).
* **Sensordetails:** Ultraschall-Distanz als Balkendiagramm (0-4 m), Cliff-Erkennung (KANTE/SICHER), LiDAR-Status.
* **Audio:** ReSpeaker-Richtungsanzeige (Kompass), Sprachaktivitaetsindikator, Lautstaerkeregler und vier Sound-Buttons (Startup, Nav-Start, Nav-Erreicht, Cliff-Alarm).
* **Roboter-Info:** Netzwerk-IP, Seitenansicht-SVG mit Abmessungen und Sensorpositionen.

### 5.3 Navigationsziel per Kartenklick

Erst nach Freigabe J5 Ziele senden. In der Steuerungsseite kann ein Navigationsziel durch Klick auf die SLAM-Karte gesetzt werden. Der Klick erzeugt ein `nav_goal`-Kommando mit den Kartenkoordinaten. Waehrend der Navigation zeigt ein Overlay den Status (NAV + verbleibende Distanz) und bietet eine Abbrechen-Schaltflaeche. Nach Erreichen des Ziels oder bei Fehler wechselt die Statusanzeige entsprechend (ZIEL ERREICHT / NAV FEHLER / ABGEBROCHEN).

### 5.4 Softwarestopp und Freigabe

Bei offener WebSocket-Verbindung sendet **STOP** einmal `estop`. Die Bridge sendet im Standardaufbau einen Nullbefehl auf `/dashboard_cmd_vel`, fordert den Abbruch der Navigation an und setzt `/emergency_stop`. Nach Empfang sperrt `cliff_safety_node` beide Eingänge und sendet während der Sperre wiederholt Null auf `/cmd_vel`.

**E-STOP** zeigt die von der Bridge gemeldete Sperre. Bei Verbindungsverlust kann die Anforderung ausbleiben. Den mechanischen Stillstand unabhängig prüfen. **Freigabe** sendet `estop_release` und hebt nur diese Sperre auf. Andere Sperren und die Bedingungen für die [Rückgabe an Nav2](ros2/navigation.md#vorrang-und-rueckgabe-an-nav2) bleiben wirksam. Für Bewegung ist ein frischer Befehl erforderlich.

---

## 6. Validierung und Diagnose

Fuer Akzeptanzkriterien, JSON-Ergebnisformat und phasenweise Testanleitungen siehe [validation.md](validation.md).

### 6.1 Pre-Flight-Checkliste

Die Checkliste führt durch USB-Erkennung, Spannungsversorgung, Pin-Belegung, Firmware und Sensorik. Der optionale micro-ROS-Schritt benötigt einen gestarteten Agenten. Ohne Agenten diesen Schritt überspringen.

```bash
python3 amr/scripts/pre_flight_check.py
```

Für SIA-10 den Nennwert **10 A** nahe am Akku ablesen. Das ist eine Sichtprüfung. Das Skript prüft das Auslösen der Sicherung nicht.

| Ergebnis | Rückgabecode | Bedeutung |
|---|---:|---|
| `FAIL` | 1 | Mindestens ein Fehler, auch bei späterem Abbruch. |
| `INCOMPLETE` | 2 | Kein bekannter Fehler, aber Abbruch oder fehlende Bestätigung der 10-A-Hauptsicherung. |
| `PASS` | 0 | Kein Fehler, kein Abbruch und Hauptsicherung bestätigt. Andere übersprungene Punkte bleiben als `SKIP` offen. |

Das Markdown-Protokoll festhalten. Kein Ergebnis ersetzt die Fahrfreigabe.

### 6.2 Validierungsskripte im ROS2-Betrieb

Fuer alle Befehle in diesem Abschnitt muessen die micro-ROS-Agenten laufen.

| Befehl | Zweck |
|---|---|
| `./run.sh exec ros2 run my_bot encoder_test` | Encoder-Kalibrierung mit 10-Umdrehungen-Test |
| `./run.sh exec ros2 run my_bot motor_test` | Pruefung von Motor-Deadzone, Drehrichtung und Failsafe |
| `./run.sh exec ros2 run my_bot pid_tuning` | Analyse der PID-Sprungantwort |
| `./run.sh exec ros2 run my_bot kinematic_test` | Pruefung von Geradeausfahrt, Drehfahrt und Kreisfahrt |
| `./run.sh exec ros2 run my_bot imu_test` | Gyro-Drift und Beschleunigungs-Bias bei 60 s Stillstand |
| `./run.sh exec ros2 run my_bot sensor_test` | Ultraschall- und Cliff-Validierung |
| `./run.sh exec ros2 run my_bot rplidar_test` | LiDAR-Rate, Aufloesung und Scan-Qualitaet |
| `./run.sh exec ros2 run my_bot slam_validation` | Absolute Trajectory Error und TF-Ketten-Pruefung |
| `./run.sh exec ros2 run my_bot nav_test` | Navigationstest mit vier Wegpunkten und Fehlermessung |
| `./run.sh exec ros2 run my_bot nav_square_test` | Quadrat-Navigationstest (1 m x 1 m) via Vektornavigation |
| `./run.sh exec ros2 run my_bot docking_test` | ArUco-Docking-Test mit 10 Versuchen |
| `./run.sh exec ros2 run my_bot cliff_latency_test` | Pruefung des Kanten-Notstopps ueber die Sicherheitslogik |

Gesamt-Report aus allen JSON-Ergebnissen erzeugen:

```bash
python3 amr/scripts/validation_report.py
```

### 6.3 Diagnosebefehle

Topics und Frequenzen pruefen:

```bash
./run.sh exec ros2 topic list
./run.sh exec ros2 topic hz /scan
./run.sh exec ros2 topic hz /odom
./run.sh exec ros2 topic hz /cliff
```

TF-Kette pruefen:

```bash
./run.sh exec ros2 run tf2_ros tf2_echo odom base_link
./run.sh exec ros2 run tf2_ros tf2_echo base_link ultrasonic_link
./run.sh exec ros2 run tf2_ros tf2_echo map odom
```

Firmware-Pruefung des Drive-Knotens (ausserhalb von Docker):

```bash
timeout 3 cat /dev/amr_drive | od -A x -t x1z | head -3
```

Binäre XRCE-DDS-Daten mit `0x7e`-Header zeigen Protokollverkehr. Den Firmwarestand separat prüfen. Text wie `duty= 255/1023` weist auf das falsche Environment (`led_test`) hin.

---

## 7. Betriebslogik und Sicherheitslogik

### 7.1 Rollen der Knoten

Der Drive-Knoten bildet den Fahrkern (Ebene A). Er verarbeitet Geschwindigkeitskommandos, regelt die Motoren per PID und publiziert Odometrie.

Der Sensor-Knoten bildet die Sensor- und Sicherheitsbasis. Er verarbeitet IMU-Daten, Batterieueberwachung, Kanten-Sensor, Ultraschall und weitere hardwarenahe Signale.

Der Raspberry Pi 5 uebernimmt Lokalisierung und Kartierung (SLAM), Navigation, die Bedien- und Leitstandsebene (Ebene B) sowie Vision und Audio. Alle ROS2-Knoten laufen im Docker-Container.

### 7.2 Prioritaet der Sicherheitslogik

Die Sicherheitslogik hat stets Vorrang vor Navigation und manueller Bedienung. Der Knoten `cliff_safety_node` waehlt zwischen `/nav_cmd_vel` und `/dashboard_cmd_vel` und sendet nur den geprueften Sollwert an `/cmd_vel`. Die Blockierung erfolgt in fuenf Faellen:

* Der Kanten-Sensor meldet eine kritische Situation (`/cliff` = true).
* Der Ultraschall-Sensor misst weniger als 100 mm (`/range/front`). Die Freigabe erfolgt erst bei mehr als 140 mm (Hysterese). Gesperrt ist nur die Vorwaertsfahrt.
* Der letzte Wert von `/cliff` oder `/range/front` ist aelter als 0,5 s, oder es kam noch keiner. Gesperrt ist nur die Vorwaertsfahrt; Rueckwaertsfahrt und Drehung bleiben moeglich.
* In Nav2 ist kein Navigationsziel aktiv. Gesperrt sind nur Fahrbefehle aus Nav2; der Joystick bleibt frei.
* Der Navigator in Nav2 meldet sich waehrend der Fahrt laenger als 0,5 s nicht. Auch hier sind nur Fahrbefehle aus Nav2 gesperrt.

Bei Blockierung wird ein Stop-Kommando mit Nullgeschwindigkeit erzeugt, bei einer Kante zusaetzlich einmalig ein akustischer Alarm (`cliff_alarm`) ausgeloest.

### 7.3 Freigabelogik

Eine Sprachschnittstelle darf keine direkte Motoransteuerung ausloesen. Zulaessig ist nur die Kette aus Sprachbefehl, Intent, Freigabelogik und freigegebenem Missionskommando. Die Benutzeroberflaeche sendet Fahrbefehle ausschliesslich ueber die `dashboard_bridge`, die ihrerseits die Geschwindigkeitsbegrenzung (0,4 m/s linear, 1,0 rad/s angular) hart durchsetzt. Der Deadman-Timer der Bridge sendet nach mehr als 300 ms ohne Heartbeat oder Fahrbefehl der steuernden Verbindung einen Nullbefehl. Das Pruefraster betraegt 50 ms.

---

## 8. Batteriemanagement und Stromversorgung

Die Stromversorgung basiert auf einem 3S1P-Li-Ion-Akkupack. Der Sensor-Knoten ueberwacht die Packspannung (nicht die einzelnen Zellen) kontinuierlich ueber den INA260-Sensor.

* **Betriebsgrenzen:** Die maximale Ladespannung betraegt 12,60 V.
* **Sicherheitsabschaltung (Motor-Shutdown):** Faellt die Spannung unter den Schwellenwert von 9,5 V, schaltet der Sensor-Knoten die Servos ab und meldet die Sperre ueber `/battery_shutdown` und CAN 0x141. Der Drive-Knoten setzt daraufhin die Motor-PWM auf 0. Beides trennt keine Versorgung. Frei wird der Antrieb erst nach drei Messungen ueber 9,8 V und mit einem neuen Fahrbefehl.
* **Kein BMS und kein automatischer System-Shutdown:** Unterhalb der Motorabschaltung trennt nichts den Akku; Pi 5, Wandler und Motortreiber entladen die Zellen weiter bis zur Tiefentladung. Der Wandler des Pi 5 schaltet erst unter 8 V ab, ohne den Pi 5 herunterzufahren. Nach der Motorabschaltung den Pi 5 daher von Hand herunterfahren, den Hauptschalter ausschalten und den Akku laden; auch nach jedem Betrieb den Hauptschalter ausschalten. Die Benutzeroberflaeche zeigt die Packspannung unter 10,5 V gelb und unter 9,5 V rot.
* **Ueberwachung:** Die aktuelle Akkuspannung wird mit 2 Hz auf dem Topic `/battery` publiziert.

Zur manuellen Abfrage der Batteriespannung waehrend des Betriebs:

```bash
./run.sh exec ros2 topic echo /battery
```

---

## 9. Wartung

### 9.1 Firmware-Update

Den Stack zuvor nach Abschnitt 9.5 beenden. Beide Befehle einzeln vom Projektstamm aus ausführen. Vor dem Upload die seriellen Ports freigeben. Jeden Monitor (921600 Baud) mit `Ctrl+C` schließen, bevor der nächste Schritt oder ein micro-ROS-Agent startet.

```bash
(cd amr/mcu_firmware/drive_node && pio run -e drive_node -t upload -t monitor)
(cd amr/mcu_firmware/sensor_node && pio run -e sensor_node -t upload -t monitor)
```

Danach den Stack neu starten. Falls der Agent keine Session etabliert, den [DTR/RTS-Reset](build_and_deploy.md#esp32-reset) prüfen.

### 9.2 Docker-Image aktualisieren

```bash
cd amr/docker/
docker compose build
./run.sh colcon build --packages-select my_bot --symlink-install
```

### 9.3 Abhaengigkeiten aktualisieren

Das Skript `update_dependencies.sh` aktualisiert npm, pip, PlatformIO, Docker und das ROS2-Base-Image:

```bash
./scripts/update_dependencies.sh
```

### 9.4 Systemwartung

Ein Wartungs- und Diagnoseskript fuer das Host-System gibt es nicht mehr (`rover_wartung.sh` wurde entfernt). `update_dependencies.sh` fragt vor jedem Schritt nach, veraendert aber Pakete und ist kein Diagnosewerkzeug. Host-Updates per `apt` nur ausserhalb von Messkampagnen einspielen und vorher pruefen, ob Hailo-Treiber und Kamera-Bridge zum neuen Kernel passen (siehe [Update-Strategie](update_strategy.md)).

### 9.5 System herunterfahren

1. Fahrzeug zum Stillstand bringen, Stillstand prüfen und benötigte [Karten sichern](ros2/slam.md#karte-speichern).
2. Im Vier-Terminal-Ablauf den Host-Runner in T3 und Vite in T4 mit `Ctrl+C` beenden.
3. ROS 2 in **T2** mit `Ctrl+C` beenden. Warten, bis die Eingabeaufforderung wieder erscheint.
4. In `amr/docker` nur den AMR-Dienst stoppen und den Zustand prüfen.

```bash
docker compose stop amr
docker compose ps -a amr
```

Der Container bleibt erhalten. Der Wächter im Container leitet bei `docker stop` ein geordnetes Ende ein. Im Drei-Terminal-Beispiel aus Abschnitt 4.3 läuft ROS in Terminal 1.

`docker stop` ist kein Notstopp. Erzwungenes Beenden mit `docker kill` oder `docker rm -f` umgeht den Wächter. Die [historische Messung](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/planung/testanleitung_pr1_100hz.md) vom 25.12.2026 ergab aufgebockt ohne SLAM und Nav2 einmal 80 ms bis zur Nullmeldung. Die Zeit bis zum mechanischen Stillstand ist gesondert zu messen.

---

## 10. Haeufige Fehlerbilder

### 10.1 `/odom` erscheint nicht

Moegliche Ursachen: micro-ROS-Agent laeuft nicht, serielle Schnittstelle ist belegt, Drive-Knoten traegt die falsche Firmware (`led_test`).

```bash
sudo fuser -v /dev/amr_drive
./run.sh exec ros2 topic list
```

Falls die falsche Firmware aktiv ist:

```bash
(cd amr/mcu_firmware/drive_node && pio run -e drive_node -t upload)
```

### 10.2 Kanten-Sensor stoppt nicht

Moegliche Ursachen: Sensor-Knoten laeuft nicht, `/cliff` publiziert nicht, Sicherheitslogik ist deaktiviert (`use_cliff_safety:=False`).

```bash
./run.sh exec ros2 topic echo /cliff --qos-reliability best_effort
./run.sh exec ros2 topic hz /cliff
```

Hinweis: Der Cliff-Sensor (MH-B) erkennt dunkle und matte Oberflaechen schlecht. Fuer Tests auf dem Tisch weisses Papier als Boden-Ersatz verwenden.

### 10.3 Benutzeroberflaeche zeigt kein Kamerabild

Moegliche Ursachen: Kamera-Bridge laeuft nicht, MJPEG-Stream an Port 8082 ist nicht erreichbar, `host_hailo_runner` oder Kamerazugriff auf dem Host fehlen.

```bash
sudo systemctl is-active camera-v4l2-bridge.service
curl -s -o /dev/null -w "%{http_code}" https://amr.local:8082/stream
```

Falls die Kamera-Bridge nicht laeuft:

```bash
sudo modprobe v4l2loopback video_nr=10 card_label=AMR_Camera exclusive_caps=1
sudo systemctl restart camera-v4l2-bridge.service
```

### 10.4 Navigation startet nicht

Moegliche Ursachen: keine gueltige Karte vorhanden, TF-Kette unvollstaendig, Laserscan oder Odometrie fehlen.

```bash
./run.sh exec ros2 topic hz /scan
./run.sh exec ros2 topic hz /odom
./run.sh exec ros2 run tf2_ros tf2_echo map odom
```

### 10.5 Odometrie / micro-ROS bricht ab

Moegliche Ursachen: Die serialisierte Odometrie-Nachricht (ca. 725 Bytes) ueberschreitet die XRCE-DDS MTU von 512 Bytes bei Best-Effort-Transport. ESP32 nach Neustart nicht zurueckgesetzt.

Pruefschritte:

* QoS-Profil im Subscriber pruefen — Odometrie erfordert Reliable (`rclc_publisher_init_default()`).
* DTR/RTS-Reset vor dem Containerstart ausfuehren (siehe ESP32-Reset in [build_and_deploy.md](build_and_deploy.md)).

### 10.6 IMU-Rate faellt unter 50 Hz

Der Sensor-Knoten publiziert `/imu` mit 50 Hz; gemessen sind 48,9 Hz (25.12.2026, Firmware 3.2.0). Mit Firmware 3.0.0 waren es 30 bis 40 Hz.

```bash
./run.sh exec ros2 topic hz /imu
```

Liegt die Rate dauerhaft unter 45 Hz, zuerst die Firmware-Version pruefen, dann die I2C-Fehlerzaehler im CAN-Heartbeat 0x1F0 (`candump can0,1F0:7FF`) und die I2C-Verkabelung. Setzt das Topic ganz aus, den Sensor-Knoten zuruecksetzen (`docs/serial_port_management.md`).

### 10.7 Port-Konflikte bei Neustart

In `amr/docker` zuerst den Dienst und die Prozesse identifizieren.

```bash
docker compose ps -a amr
sudo fuser -v 8082/tcp 9090/tcp 5173/tcp 5174/tcp
```

Nur den eindeutig zugeordneten AMR-Prozess im zugehörigen Terminal beenden. Einen laufenden AMR-Stack geordnet herunterfahren. Andere Dienste unverändert lassen.

### 10.8 SLAM meldet Message Filter dropping message

Moegliche Ursache: Die TF-Transformation `odom -> base_link` fehlt (Drive-Knoten nicht verbunden).

```bash
./run.sh exec ros2 topic echo /odom --once --no-daemon
```

Erfolgsindikatoren im Launch-Log: `micro_ros_agent_drive: session established` und `slam_toolbox: Registering sensor`.

### 10.9 Roboter faehrt nicht vorwaerts, aber rueckwaerts

Der Sicherheitsknoten sperrt die Vorwaertsfahrt: Hindernis unter 100 mm oder keine aktuellen Sensorwerte (Meldung `Kein aktueller Wert von ...` im Launch-Terminal). Beide Topics muessen laufend eintreffen, `/cliff` mit etwa 20 Hz, `/range/front` mit etwa 10 Hz:

```bash
./run.sh exec ros2 topic hz /cliff
./run.sh exec ros2 topic hz /range/front
```

`use_sensors:=False` deaktiviert den seriellen Sensor-Agenten. Bei `use_can:=True` liefert die aktive CAN-Brücke die Standard-Topics. Alter und Inhalt der Werte entscheiden über die Sperre. Bei fehlenden Werten je nach Quelle die [seriellen Ports](serial_port_management.md) oder `can0` prüfen. Eine erkannte Kante sperrt alle Richtungen.

---

## 11. Kurzreferenz

`./run.sh` und Compose in `amr/docker` ausführen. Für Vision und Vite gilt Abschnitt 4.3. Für Fahrten fehlt die Freigabe J5.

| Aktion | Befehl |
|---|---|
| Vollstaendigen Stack starten | `./run.sh ros2 launch my_bot full_stack.launch.py use_rviz:=True use_sensors:=True use_dashboard:=True use_camera:=True use_vision:=True use_audio:=True` |
| Headless starten | `./run.sh ros2 launch my_bot full_stack.launch.py use_rviz:=False use_sensors:=True use_dashboard:=True use_camera:=True use_vision:=True use_audio:=True` |
| Nur Lokalisierung und Kartierung | `./run.sh ros2 launch my_bot full_stack.launch.py use_nav:=False` |
| Navigation (mit SLAM, ohne RViz2) | `./run.sh ros2 launch my_bot full_stack.launch.py` |
| CAN-Bus aktivieren | `./run.sh ros2 launch my_bot full_stack.launch.py use_can:=True` |
| Sprachschnittstelle aktivieren | `./run.sh ros2 launch my_bot full_stack.launch.py use_respeaker:=True use_voice:=True use_dashboard:=True` |
| Karte speichern | `./run.sh exec ros2 run nav2_map_server map_saver_cli -f /amr_maps/my_map` |
| Frequenzen pruefen | `./run.sh exec ros2 topic hz /odom` |
| TF pruefen | `./run.sh exec ros2 run tf2_ros tf2_echo odom base_link` |
| Batteriespannung abfragen | `./run.sh exec ros2 topic echo /battery` |
| ROS2-Workspace bauen | `./run.sh colcon build --packages-select my_bot --symlink-install` |
| Benutzeroberflaeche starten | `cd dashboard && npm run dev` |
| Portbelegung prüfen | `sudo fuser -v 8082/tcp 9090/tcp 5173/tcp 5174/tcp` |
| Gesamt-Verifikation | `./verify.sh` |
| Firmware Drive flashen | `cd amr/mcu_firmware/drive_node && pio run -e drive_node -t upload` |
| Firmware Sensor flashen | `cd amr/mcu_firmware/sensor_node && pio run -e sensor_node -t upload` |
| System herunterfahren | ROS2-Launch mit `Ctrl+C` beenden, dann `docker compose stop amr` |
