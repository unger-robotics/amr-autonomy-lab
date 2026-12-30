# AMR Dashboard

Benutzeroberflaeche (Bedien- und Leitstandsebene) fuer den Autonomen Mobilen Roboter. Sci-Fi-HUD-Design mit Echtzeit-Telemetrie ueber WebSocket.

## Tech-Stack

React 19.3.1, TypeScript 5.9.3, Vite 7.3.8, Tailwind CSS 4.3.5, Zustand 5.1.0 und nipplejs 0.10.2. Siehe [Softwarereferenz](../docs/reference/hardware-software.md#2-software-und-versionen) und [Lockdatei](package-lock.json).

## Build und Entwicklung

Die folgenden Befehle im Verzeichnis `dashboard` ausführen. Der Build wurde mit Node.js 24.24.0 geprüft. Die genauen Anforderungen stehen in der Lockdatei.

```bash
npm ci
npm run lint
npx tsc -b
npm run build
```

Der Build enthält die Typprüfung beider Teilprojekte. Für `npm run dev` müssen vor dem Start von Bridge und Vite `amr.local+5.pem` und `amr.local+5-key.pem` in `dashboard/` liegen. [Zertifikate lokal einrichten](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/planung/https-setup-amr-dashboard.md) und den privaten Schlüssel weder weitergeben noch einchecken. Der HTTP-Fallback der Bridge gilt für Vite nicht. `npm run build` benötigt keine PEM-Dateien.

Für den Livebetrieb in einem zweiten Terminal ab dem Projektstamm die Bridge starten. Für das Kamerabild zusätzlich `use_camera:=True` setzen.

```bash
cd amr/docker
./run.sh ros2 launch my_bot full_stack.launch.py use_dashboard:=True use_rviz:=False
```

Im Dashboard-Verzeichnis `npm run dev` ausführen und [die Oberfläche](https://amr.local:5173/) öffnen. **J5 ist noch nicht freigegeben.** Die Standprüfung BA-04 über 600 Sekunden mit Bodenkontakt steht aus. Keine Fahrbefehle oder Navigationsziele senden.

## Seiten (5 Tabs)

### Steuerung (Standardansicht)

```
[Sidebar 320px]  [Kamera]      [SLAM-Karte]  [LiDAR]
  Status           MJPEG +       Klick-Nav     360-Grad
  System           AI-Overlay    + Pfad-Trail  Polar-Scan
  Kommandofeld   [Joystick]    [Servo + Hardware-Steuerung]
```

- **Kamera:** MJPEG-Livestream (Port 8082) mit Hailo-8L-Bounding-Boxen, AI-Toggle und FUSION-Badge bei aktiver Sensorfusion
- **SLAM-Karte:** Canvas-basiert, Heading-Up-Rotation, Roboter-Position, Fahrpfad-Trail, Ultraschall-Kegel (farbkodiert), Navigationsziel per Klick
- **LiDAR:** Farbkodierte Entfernungswerte im Polardiagramm
- **Joystick:** 0,4 m/s linear, 1,0 rad/s angular, Deadman-Timer (300 ms)
- **Kommandofeld:** Freitext-REPL ("fahre 1 m vorwaerts", "drehe 90 grad links", "nav 1.0 0.5")

### Aufgaben

Einzelne Aufträge ersetzen den früheren Validierungstab nicht. Fünf Phase-5-Ergebnisse sind derzeit nicht sichtbar (FA-14 offen).

- **Navigation:** Waypoint-Ziele, Kartenklick-Navigation, Abbruch
- **SLAM:** Status und Kartenabmessungen. [Karte im Terminal sichern](../docs/ros2/slam.md#karte-speichern)
- **Cliff-Safety:** Status, Sicherheitsmechanismen
- **Docking:** ArUco-Marker-Docking
- **Vision/Semantik:** AI-Toggle, Gemini-Analyse mit Sensorfusion (Ultraschall + LiDAR), Sensorwerte-Anzeige
- **TTS:** Sprachausgabe-Test
- **Schnellstart-Missionen:** Vorkonfigurierte Ablaeufe

### Details

- **Aktive Geraete:** Status und Hz-Raten (ESP32 Drive/Sensor, RPLidar, Kamera, Hailo, INA260)
- **Sensordetails:** Ultraschall-Distanz, Cliff-Erkennung, IMU-Rate
- **Audio:** ReSpeaker-Richtungskompass, Lautstaerke, Sound-Buttons
- **Roboter-Info:** Netzwerk-IP, Seitenansicht-SVG, Spezifikationen

### Sprache

- **Transkription:** Live-Anzeige der erkannten Sprachbefehle (via `voice_transcript`), Anzeige der STT-Engine (Gemini/Whisper)
- **Mikrofon-Toggle:** Schaltet zwischen Wake-Word-Modus (stumm) und VAD-Modus (aktiv) (via `voice_mute`/`voice_mute_status`)
- **Kommandoverlauf:** Chronologische Liste aller erkannten Sprachbefehle

### Referenz

- **Steuerungskette:** Datenflusspfade cmd_vel → Motor
- **Parameter:** Kinematik, PID, Timing
- **Sicherheitsmechanismen:** Cliff-Safety, Failsafe, STOP und Freigabe

## Kommunikation

| Kanal | Port | Protokoll | Richtung |
|---|---|---|---|
| Telemetrie/Steuerung | 9090 | WebSocket (wss) | bidirektional |
| Kamerastream | 8082 | HTTPS MJPEG | Server → Client |

### WebSocket-Nachrichten (Server → Client)

| `op` | Rate | Inhalt |
|---|---|---|
| `telemetry` | 10 Hz | Odometrie, IMU, Batterie, Servo, Hardware |
| `scan` | 2 Hz | LiDAR-Ranges |
| `system` | 1 Hz | CPU, RAM, Disk, Geraete-Status |
| `map` | 0,5 Hz | SLAM-Karte (PNG base64) + Roboter-Pose |
| `vision_detections` | 5 Hz | Hailo-Objekterkennung |
| `nav_status` | 1 Hz | Navigationsstatus |
| `sensor_status` | 2 Hz | Ultraschall, Cliff, IMU |
| `audio_status` | 2 Hz | Audio-Geraetestatus, Lautstaerke |
| `command_response` | Event | Antwort auf Freitext-Kommando |
| `vision_semantics` | Event | Gemini Cloud Semantik-Beschreibung (inkl. sensor_fusion: sources, ultrasonic_m, lidar_sectors) |
| `vision_status` | Event | AI-Toggle-Bestaetigung |
| `test_list` | Event | Verfuegbare Tests (nach Phasen) |
| `voice_transcript` | Event | Erkannter Sprachbefehl (Text + Intent) |
| `voice_mute_status` | Event | Mikrofon-Mute-Status |
| `estop_status` | Event | Sperrstatus der Bridge |

### WebSocket-Nachrichten (Client → Server)

| `op` | Throttle | Inhalt |
|---|---|---|
| `cmd_vel` | 10 Hz | Geschwindigkeitskommando (linear_x, angular_z) |
| `heartbeat` | 5 Hz | Deadman-Switch |
| `servo_cmd` | 10 Hz | Pan/Tilt-Winkel |
| `hardware_cmd` | 10 Hz | Motor-Limit, Servo-Speed, LED-PWM |
| `nav_goal` | — | Kartenkoordinaten (x, y, yaw) |
| `nav_cancel` | — | Laufende Navigation abbrechen |
| `tts_test` | — | Text-to-Speech Testausgabe |
| `command` | — | Freitext-Kommando |
| `audio_play` | — | WAV-Datei abspielen |
| `audio_volume` | 5 Hz | Lautstaerke setzen |
| `vision_control` | — | AI-Toggle (Vision ein/aus) |
| `test_run` | — | Validierungstest starten |
| `test_stop` | — | Laufenden Test abbrechen |
| `test_list` | — | Testliste anfordern |
| `voice_mute` | — | Mikrofon stumm/aktiv schalten |
| `estop` | — | Softwarestopp anfordern |
| `estop_release` | — | Software-Sperre aufheben |

Vollstaendige Typdefinitionen: `src/types/ros.ts`

## Verzeichnisstruktur

```
src/
├── components/       # 19 React-Komponenten (eine Datei pro Komponente)
├── hooks/            # useWebSocket, useJoystick, useImageFit
├── store/            # telemetryStore (Zustand, flacher State, 72 Properties)
├── types/            # ros.ts (WebSocket-Protokoll-Interfaces)
├── App.tsx           # Root (Tab-Navigation: Steuerung/Aufgaben/Details/Sprache/Referenz)
└── index.css         # Tailwind + HUD-Theme (--color-hud-*)
```

## Sicherheitsmechanismen

Bei offener WebSocket-Verbindung sendet **STOP** einmal `estop`. Die Bridge sendet im Standardaufbau einen Nullbefehl auf `/dashboard_cmd_vel`, fordert den Abbruch der Navigation an und setzt `/emergency_stop`. Nach Empfang sperrt `cliff_safety_node` beide Eingänge und sendet während der Sperre wiederholt Null auf `/cmd_vel`.

**E-STOP** zeigt die von der Bridge gemeldete Sperre. Bei Verbindungsverlust kann die Anforderung ausbleiben. Den mechanischen Stillstand unabhängig prüfen. **Freigabe** sendet `estop_release` und hebt nur diese Sperre auf. Andere Sperren und die Bedingungen für die [Rückgabe an Nav2](../docs/ros2/navigation.md#vorrang-und-rueckgabe-an-nav2) bleiben wirksam. Für Bewegung ist ein frischer Befehl erforderlich.

- **Deadman-Timer** · Nach mehr als 300 ms ohne Heartbeat oder Fahrbefehl der steuernden Verbindung sendet die Bridge einen Nullbefehl.
- **Geschwindigkeitsbegrenzung:** 0,4 m/s / 1,0 rad/s (Benutzeroberflaeche + Backend)
- **Cliff-Safety:** Backend-seitiger Multiplexer blockiert Fahrbefehle bei Kantenerkennung
