---
description: >-
  AMR-Benutzeroberflaeche mit React, WebSocket-Protokoll,
  State Management und Entwicklungsprozess.
---

# Dashboard

## Zweck

Referenz fuer die AMR-Benutzeroberflaeche (Bedien- und Leitstandsebene, Ebene B). Beschreibt Tech-Stack, Architektur, Komponenten, State Management, Kommunikation und Entwicklungsprozess.

## Regel

Dashboard-spezifische Details (Komponenten, Hooks, Store, Theme) gehoeren in diese Datei. WebSocket-Protokoll und ROS2-Anbindung werden hier beschrieben, Topic-Definitionen stehen in `docs/ros2_system.md`.

---

## 1. Tech-Stack

Die aufgelösten Versionen stehen in der [Softwarereferenz](reference/hardware-software.md#2-software-und-versionen) und in der [npm-Lockdatei](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/dashboard/package-lock.json).

| Bereich | Technologie | Version |
|---|---|---|
| Framework | React | 19.3.1 |
| Sprache | TypeScript | 5.9.3 |
| Build-Tool | Vite | 7.3.8 |
| CSS-Framework | Tailwind CSS | 4.3.5 |
| State Management | Zustand | 5.1.0 |
| Joystick | nipplejs | 0.10.2 |
| Linting | ESLint (Flat Config) | 9.39.5 |
| Type-Check | TypeScript strict mode | — |

---

## 2. Verzeichnisstruktur

[![Das Dashboard startet über main.tsx und App.tsx. Unter src liegen Komponenten, Hooks, Store und Typen.](assets/diagramme/dashboard-struktur.svg)](assets/diagramme/dashboard-struktur.svg "SVG in voller Größe öffnen")

??? info "Alle Dateien der Übersicht mit Pfad und Aufgabe"

    | Datei im Ordner `dashboard/` | Aufgabe |
    |---|---|
    | `src/components/Dashboard.tsx` | Hauptseite Steuerung (4-Spalten-Grid) |
    | `src/components/DetailPage.tsx` | Detailseite (4er-Grid) |
    | `src/components/AufgabenPage.tsx` | Einzelaufträge und Missionen |
    | `src/components/VoicePage.tsx` | Sprache (ReSpeaker, Transkription, Mute) |
    | `src/components/ControlReferencePage.tsx` | Bedienung und Sicherheit |
    | `src/components/StatusPanel.tsx` | Verbindung, Odometrie, IMU, Latenz |
    | `src/components/SystemMetrics.tsx` | CPU, RAM, Disk, Batterie, Netzwerk |
    | `src/components/CameraView.tsx` | MJPEG-Stream + Vision-BBox-Overlay |
    | `src/components/MapView.tsx` | SLAM-Karte (Canvas, Pfad-Trail, Ziel-Marker) |
    | `src/components/LidarView.tsx` | Polar-LiDAR-Visualisierung (360 Grad) |
    | `src/components/Joystick.tsx` | nipplejs-basiert (2D-Steuerung) |
    | `src/components/ServoControl.tsx` | Pan/Tilt-Regler (PCA9685) |
    | `src/components/HardwareControl.tsx` | Motor-Limit, Servo-Speed, LED-PWM |
    | `src/components/CommandInput.tsx` | Texteingabe und Verlauf auf der Sprachseite |
    | `src/components/ActiveDevicesPanel.tsx` | 6 Geraete-Status mit Hz-Raten |
    | `src/components/SensorDetailPanel.tsx` | IMU, Ultraschall, Cliff |
    | `src/components/AudioPanel.tsx` | ReSpeaker DoA, Voice Activity, Sounds |
    | `src/components/RobotInfoPanel.tsx` | Roboter-Metadaten |
    | `src/components/EmergencyStop.tsx` | STOP und Freigabe |
    | `src/hooks/useWebSocket.ts` | WebSocket-Verbindung, Wiederverbindung und Heartbeat |
    | `src/hooks/useJoystick.ts` | Joystick, Begrenzung auf 10 Hz und sofortiger Nullbefehl |
    | `src/hooks/useImageFit.ts` | Bild in die Ansicht einpassen |
    | `src/store/telemetryStore.ts` | Gemeinsamer Zustand der Anzeigen |
    | `src/types/ros.ts` | Type-Definitionen fuer WebSocket-Messages |
    | `src/App.tsx` | Navigation zwischen Steuerung, Aufgaben, Details, Sprache und Referenz |
    | `src/main.tsx` | React-Einstiegspunkt |
    | `src/index.css` | Tailwind + HUD-Theme |
    | `vite.config.ts` | HTTPS via mkcert |
    | `eslint.config.js` | ESLint Flat Config |
    | `tsconfig.json` | TypeScript-Konfiguration |
    | `package.json` | Abhaengigkeiten und Scripts |

---

## 3. Seiten und Layout

### Steuerung (Standardansicht, `Dashboard.tsx`)

Auf dem Desktop hat die Steuerungsseite vier Spalten. Auf schmalen Bildschirmen stehen die Ansichten untereinander.

[![Links stehen die Statuswerte, rechts Kamera, Karte und LiDAR. Darunter liegen Joystick sowie Servo- und Hardwarebedienung.](assets/diagramme/dashboard-ansicht.svg)](assets/diagramme/dashboard-ansicht.svg "SVG in voller Größe öffnen")

- **Seitenleiste** mit `StatusPanel` und `SystemMetrics`. Das Eingabefeld `CommandInput` steht auf der Seite Sprache.
- **Kamera:** MJPEG-Stream (`https://amr.local:8082/stream`) + Detection-BBox-Overlay (farbig nach Confidence)
- **SLAM-Karte:** Canvas-basiert, Roboter-Position (Dreieck + Glow), Pfad-Trail (max 500 Punkte, dedupliziert < 2 cm), Klick-Navigation (sendet `nav_goal`)
- **LiDAR:** Polar-Scan-Visualisierung (360 Grad)
- **Joystick:** nipplejs (statisch, 140px kompakt), Linear + Angular Velocity
- **Servo:** Pan/Tilt-Slider (Pan: 60–120 Grad, Tilt: 85–120 Grad), Center-Button, 10 Hz throttled
- **Hardware:** Motor-Limit (0–100%), Servo-Speed (1–10), LED-PWM (0–255)

### Aufgaben (`AufgabenPage.tsx`)

Hier stehen einzelne Aufträge wie Docking und die Quadratfahrt zur Verfügung. Ein Auftrag kann eine Bewegung auslösen. **J5 ist noch nicht freigegeben.** Die Standprüfung BA-04 über 600 Sekunden mit Bodenkontakt steht aus. Keine Fahrbefehle oder Navigationsziele senden.

Der frühere Validierungstab entfiel mit [Commit 45630bf](https://github.com/unger-robotics/amr-autonomy-lab/commit/45630bf). Die Seite zeigt keine fünf Phase-5-Ergebnisse. Der Nachweis [FA-14](anforderungsliste-L1.md) ist offen.

### Details (Detailansicht, `DetailPage.tsx`)

2-Spalten-Grid (Desktop, 1 Spalte Mobile):

- **ActiveDevicesPanel:** 6 Geraete-Status (Drive, Sensor, LiDAR, Kamera, Hailo, INA260) mit Hz-Raten
- **SensorDetailPanel:** IMU-Hz, Ultraschall-Range, Cliff-Detection, Sensor-Node-Status
- **AudioPanel:** ReSpeaker DoA (Azimut), Voice Activity, Sound-Wiedergabe, Lautstaerke-Slider
- **RobotInfoPanel:** Position, Yaw, Servo-Position, Hardware-Grenzen

### Sprache (`VoicePage.tsx`)

- **ReSpeaker DoA:** Azimut-Richtungsanzeige (4 Quadranten)
- **Sprach-Transkription:** Live-Text aus `voice_transcript`
- **Voice Mute:** Mikrofon stummschalten per `voice_mute`
- **E-Stop:** Notstopp-Button (identisch mit EmergencyStop)

---

### Referenz (`ControlReferencePage.tsx`)

Die Referenz beschreibt die Steuerungskette, die Grenzen des Joysticks, die Sicherheitslogik und [STOP und Freigabe](#softwarestopp-und-freigabe).

---

## 4. State Management (Zustand)

Zentraler Store in `src/store/telemetryStore.ts` mit 60+ Properties:

| Gruppe | Properties (Auswahl) | Quelle |
|---|---|---|
| Odometrie | x, y, yawDeg, velLinear, velAngular | `telemetry` (10 Hz) |
| IMU | headingDeg, gzDegS | `telemetry` (10 Hz) |
| LiDAR | scanRanges[], scanAngleMin/Max/Increment | `scan` (2 Hz) |
| System | cpuTempC, cpuLoad, ramUsedMb, diskUsagePct, hostIp | `system` (1 Hz) |
| SLAM-Karte | mapPngB64, mapWidth/Height, mapResolution, robotMapX/Y/Yaw | `map` (~0.5 Hz) |
| Vision | visionDetections[], inferenceMs, semanticAnalysis | `vision_detections` (5 Hz), `vision_semantics` (~0.5 Hz) |
| Batterie | batteryVoltage, batteryCurrent, batteryPower, batteryPercentage | `telemetry` (10 Hz) |
| Navigation | navStatus, navGoalX/Y/Yaw, navRemainingM | `nav_status` (1 Hz) |
| Sensoren | imuHz, ultrasonicHz, cliffHz, ultrasonicRange, cliffDetected | `sensor_status` (2 Hz) |
| Audio | soundDirection, isVoiceActive, audioVolume, voiceTranscript | `audio_status` (2 Hz), `voice_transcript` (event) |
| Tests | availableTests, runningTest, testResults | `test_list` (einmalig), `command_response` |
| Geraete | esp32Active, lidarActive, cameraActive, hailoDetected, ina260Active | `system` (1 Hz) |

**Pattern:** Inkrementelle Updates pro Message-Typ, Shallow Merging, Selectors pro Komponente.

---

## 5. Kommunikation

### WebSocket (Port 9090)

- **URL:** `wss://amr.local:9090` (HTTPS) oder `ws://<host>:9090` bei einer über HTTP geladenen Seite. Der Browser verwendet jeweils den Hostnamen der Seite.
- **Auto-Reconnect:** Exponentiell (1s, 2s, 4s, 8s)
- **Latenz-Tracking:** `Date.now() - msg.ts * 1000`

#### Vom Server empfangene Nachrichten

| Operation | Rate | Beschreibung |
|---|---|---|
| `telemetry` | 10 Hz | Odometrie, IMU, Batterie, Servo, Hardware-Status |
| `scan` | 2 Hz | LiDAR-Ranges (komprimiert) |
| `system` | 1 Hz | CPU, RAM, Disk, Geraete-Status, Netzwerk |
| `map` | ~0.5 Hz | SLAM-Karte (PNG Base64), Roboter-Position |
| `vision_detections` | 5 Hz | Hailo-8L Erkennungen (BBox, Label, Confidence) |
| `vision_semantics` | ~0.5 Hz | Gemini-Szenenbeschreibung |
| `nav_status` | 1 Hz | Navigationsstatus + Ziel + Restdistanz |
| `sensor_status` | 2 Hz | Ultraschall, Cliff, IMU-Hz |
| `audio_status` | 2 Hz | ReSpeaker DoA, Voice Activity |
| `voice_transcript` | event | Sprach-Transkription (Text + Zeitstempel) |
| `command_response` | — | Antwort auf Freitext-Kommando |
| `test_list` | einmalig | Verfuegbare Tests (Key + Entry-Point) |
| `vision_status` | event | Vision-Pipeline ein/aus Status |
| `voice_mute_status` | event | Mikrofon-Stummschaltung Status |
| `estop_status` | event | E-Stop aktiv/inaktiv Status |

#### Vom Client gesendete Nachrichten

| Operation | Rate | Beschreibung |
|---|---|---|
| `cmd_vel` | 10 Hz | Fahrbefehl (linear_x, angular_z) |
| `heartbeat` | 5 Hz | Erneuert die Totmannfrist nur fuer die steuernde Verbindung |
| `servo_cmd` | 10 Hz | Pan, Tilt (throttled) |
| `hardware_cmd` | 10 Hz | Motor-Limit, Servo-Speed, LED-PWM (throttled) |
| `nav_goal` | — | Navigationsziel (x, y, yaw) |
| `nav_cancel` | — | Navigationsziel abbrechen |
| `audio_play` | — | Sound-Wiedergabe (sound_key) |
| `audio_volume` | 5 Hz | Lautstaerke (0–100%, throttled) |
| `vision_control` | — | Vision ein/aus |
| `command` | — | Freitext-Kommando |
| `test_list` | einmalig | Verfuegbare Tests anfordern |
| `test_run` | — | Einzelnen Test starten (test_key) |
| `voice_mute` | — | Mikrofon stummschalten (true/false) |
| `estop` | — | Softwarestopp anfordern |
| `estop_release` | — | Software-Sperre aufheben |

### MJPEG-Stream (Port 8082)

- **URL:** `https://amr.local:8082/stream`
- Direkt in `<img src=...>` Tag eingebunden
- Jeder Client erhaelt jedes Kamerabild einmal. Kommt 1 s lang kein neues, wiederholt der Server das letzte
- HTTPS via mkcert-Zertifikate (selbe wie WebSocket)

### Sicherheitsmechanismen

- **Geschwindigkeitsbegrenzung:** 0.4 m/s linear, 1.0 rad/s angular (hart im Bridge-Node)
- **Deadman-Timer:** Die Bridge prueft alle 50 ms mit monotoner Uhr. Nach mehr als 300 ms ohne Heartbeat oder Fahrbefehl der steuernden Verbindung sendet sie einen Nullbefehl.
- **Single-Controller:** Der erste gueltige `cmd_vel` aktiviert die Ueberwachung auch ohne vorherigen Heartbeat. `linear_x` in m/s und `angular_z` in rad/s muessen beide als endliche JSON-Zahlen vorliegen. Andere Clients koennen bis zur Trennung weder die Steuerung uebernehmen noch die Frist verlaengern.
- **Verbindungsabbruch** · Erkennt die Bridge die Trennung des steuernden Clients, fordert sie einen Stopp an. Die Erkennungszeit hängt vom Verbindungszustand ab.

### Softwarestopp und Freigabe

Bei offener WebSocket-Verbindung sendet **STOP** einmal `estop`. Die Bridge sendet im Standardaufbau einen Nullbefehl auf `/dashboard_cmd_vel`, fordert den Abbruch der Navigation an und setzt `/emergency_stop`. Nach Empfang sperrt `cliff_safety_node` beide Eingänge und sendet während der Sperre wiederholt Null auf `/cmd_vel`.

**E-STOP** zeigt die von der Bridge gemeldete Sperre. Bei Verbindungsverlust kann die Anforderung ausbleiben. Den mechanischen Stillstand unabhängig prüfen. **Freigabe** sendet `estop_release` und hebt nur diese Sperre auf. Andere Sperren und die Bedingungen für die [Rückgabe an Nav2](ros2/navigation.md#vorrang-und-rueckgabe-an-nav2) bleiben wirksam. Für Bewegung ist ein frischer Befehl erforderlich.

---

## 6. Datenfluss

[![Die Bridge sendet Messwerte und empfängt Befehle über WebSocket. Das Kamerabild kommt separat über MJPEG.](assets/diagramme/dashboard-daten.svg)](assets/diagramme/dashboard-daten.svg "SVG in voller Größe öffnen")

`useWebSocket` liest die Nachrichten mit `JSON.parse`. `onMessage` in `App.tsx` verteilt die Daten an den Store. Bei einer Joystickbewegung sendet `useJoystick` die Sollwerte mit 10 Hz. Beim Loslassen sendet der Hook sofort null.

### Rate-Limiting

| Nachricht | Max-Rate | Intervall |
|---|---|---|
| `cmd_vel` | 10 Hz | 100 ms |
| `heartbeat` | 5 Hz | 200 ms |
| `servo_cmd` | 10 Hz | 100 ms |
| `hardware_cmd` | 10 Hz | 100 ms |
| `audio_volume` | 5 Hz | 200 ms |

### Joystick-Parameter (`useJoystick.ts`)

```
MAX_LINEAR  = 0.4 m/s   (aus nav2_params.yaml)
MAX_ANGULAR = 1.0 rad/s
SEND_INTERVAL_MS = 100   (10 Hz cmd_vel)
HEARTBEAT_INTERVAL_MS = 200  (5 Hz heartbeat)
```

---

## 7. HUD-Theme

SciFi-Look mit dunklem Hintergrund, definiert in `src/index.css`:

| Variable | Wert | Verwendung |
|---|---|---|
| `--color-hud-bg` | `#0a0e17` | Hintergrund |
| `--color-hud-panel` | `#0d1321` | Panel-Hintergrund |
| `--color-hud-border` | `rgba(0, 229, 255, 0.2)` | Rahmen (Cyan, durchsichtig) |
| `--color-hud-cyan` | `#00e5ff` | Hauptfarbe |
| `--color-hud-amber` | `#ffab00` | Warnung |
| `--color-hud-red` | `#ff1744` | Fehler |
| `--color-hud-green` | `#00e676` | OK |
| `--color-hud-text` | `#e0f7fa` | Text |
| `--font-mono` | JetBrains Mono | Schriftart |

Custom Utilities: `.hud-glow` (Box-Shadow Glow), `.hud-scanline` (CRT-Effekt).

---

## 8. cmd_vel-Routing und Cliff-Safety

[![Die Sicherheitslogik prüft Nav2, Joystick und Sensordaten. Nur der ausgewählte und geprüfte Befehl gelangt auf /cmd_vel.](assets/diagramme/fahrbefehle.svg)](assets/diagramme/fahrbefehle.svg "SVG in voller Größe öffnen")

- Bei `use_cliff_safety:=True` (Standard): `dashboard_bridge` wird per Launch-Remapping von `/cmd_vel` auf `/dashboard_cmd_vel` umgeleitet
- Bei `use_cliff_safety:=False` ist das Dashboard nur als getrennter Einzelversuch ohne Nav2 moeglich. Der gemeinsame Start wird abgewiesen.
- Der Joystick hat bis zur [ausdruecklichen Rueckgabe an Nav2](ros2/navigation.md#vorrang-und-rueckgabe-an-nav2) Vorrang. Loslassen, ein Totmannstopp oder ein neuer Zielpunkt heben die Sperre nicht auf.
- Cliff-Safety blockiert alle Fahrbefehle bei Cliff (`/cliff` = true) oder Not-Halt
- Nur die Vorwaertsfahrt blockiert sie bei Ultraschall < 100 mm (Freigabe > 140 mm, Hysterese) oder wenn `/cliff` bzw. `/range/front` aelter als 0,5 s ist
- Fahrbefehle aus Nav2 gelten nur bei aktivem Navigationsziel und laufender Rueckmeldung des Navigators (hoechstens 0,5 s alt), der Joystick ist davon nicht betroffen

---

## 9. Navigationsziel via Dashboard

Klick auf SLAM-Karte → `nav_goal` per WebSocket → `dashboard_bridge` → Nav2 `NavigateToPose` ActionClient → Status-Rueckmeldung per `nav_status` (1 Hz).

Laufendes Ziel per `nav_cancel` abbrechbar.

---

## 10. Build und Entwicklung

Im Projektstamm beginnen. `tsconfig.json` verweist auf die beiden Teilprojekte für App und Node. `tsc -b` prüft beide. Der Produktionsbuild enthält diese Prüfung bereits.

```bash
cd dashboard
npm ci
npm run lint
npx tsc -b
npm run build
```

### HTTPS-Zertifikate (mkcert)

Für `npm run dev` müssen vor dem Start von Bridge und Vite `amr.local+5.pem` und `amr.local+5-key.pem` in `dashboard/` liegen. [Zertifikate lokal einrichten](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/planung/https-setup-amr-dashboard.md) und den privaten Schlüssel weder weitergeben noch einchecken. Der HTTP-Fallback der Bridge gilt für Vite nicht. `npm run build` benötigt keine PEM-Dateien.

### Entwicklungsmodus (zwei Prozesse noetig)

Beide Befehle in getrennten Terminals ab dem Projektstamm starten.

1. `cd amr/docker && ./run.sh ros2 launch my_bot full_stack.launch.py use_dashboard:=True use_rviz:=False`
2. `cd dashboard && npm run dev`

Anschließend [das Dashboard](https://amr.local:5173/) öffnen. Für das Kamerabild zusätzlich `use_camera:=True` setzen.

### TypeScript-Konfiguration

- `strict: true`, `noUnusedLocals`, `noUnusedParameters`, `noFallthroughCasesInSwitch`
- Target: ES2022, Module: ESNext, JSX: react-jsx

---

## 11. Responsive Design

- **Desktop (lg, >= 1024px):** 4er-Grid, Sidebar + 3 Haupt-Panels + 2 Kontroll-Panels
- **Mobile/Tablet:** Vertikaler Stack, Sidebar versteckt (Toggle-Button), Touch-freundlich

---

## 12. Abgrenzung

- ROS2-Topics, QoS, TF-Baum: `docs/ros2_system.md`
- Vision-Pipeline (Hailo, Gemini): `docs/vision_pipeline.md`
- HTTPS-Setup: `planung/https-setup-amr-dashboard.md`
- Backend-Node (`dashboard_bridge`): `amr/scripts/dashboard_bridge.py`
