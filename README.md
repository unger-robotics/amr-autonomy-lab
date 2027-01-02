# AMR — Autonomes Fahrzeug im Kleinformat

[![Release](https://img.shields.io/github/v/release/unger-robotics/amr-autonomy-lab)](https://github.com/unger-robotics/amr-autonomy-lab/releases/latest)
[![Docs](https://img.shields.io/badge/docs-online-00E5FF)](https://unger-robotics.github.io/amr-autonomy-lab/)
[![Code unter MIT](https://img.shields.io/badge/Code-MIT-green)](LICENSE-MIT)
[![Eigene Lehrinhalte unter CC BY 4.0](https://img.shields.io/badge/Lehrinhalte-CC%20BY%204.0-blue)](LICENSE-CC-BY-4.0)
[![ROS 2](https://img.shields.io/badge/ROS_2-Jazzy-blue)](https://docs.ros.org/en/jazzy/)
[![Platform](https://img.shields.io/badge/platform-Raspberry_Pi_5-c51a4a)](https://www.raspberrypi.com/products/raspberry-pi-5/)

**[Benutzerhandbuch](docs/benutzerhandbuch.md) · [Entwicklerinfo](docs/projekt/Entwicklerinfo.md) · [Entwicklerinfo im Messlabor herunterladen (PDF, 5 Seiten)](https://www.messlabor.cloud/amr-entwicklerinfo.pdf) · [Build und Deployment](docs/build_and_deploy.md)**

<p align="center">
  <a href="https://www.messlabor.cloud/#amr"><img src="docs/assets/amr-schema.svg" width="600" alt="AMR mit LiDAR, Schwenkkamera und Antrieb. Zum Drehen im Messlabor öffnen."></a><br>
  <strong><a href="https://www.messlabor.cloud/#amr">AMR im Messlabor drehen</a></strong> ·
  <a href="https://unger-robotics.github.io/amr-autonomy-lab/#amr">Auf GitHub Pages ausprobieren</a> ·
  <a href="https://www.messlabor.cloud/">messlabor.cloud</a>
</p>

Auf GitHub Pages und im Messlabor kannst du am Chassis, am LiDAR oder direkt am Objektiv ziehen. Das Steuerkreuz bewegt die Kamera aus Sicht des Roboters. Wähle 5° oder 1° pro Schritt. Mit Fokus auf dem Steuerkreuz funktionieren auch die Pfeiltasten. **Zentrieren** stellt beide Achsen auf 90°. Die Bedienung bewegt nur das Modell.

**[Projektarbeit nach VDI 2206 im Messlabor herunterladen (PDF, 46 Seiten)](https://www.messlabor.cloud/amr-projektarbeit.pdf)** · [Vorschau auf GitHub](projektarbeit/AMR-Projektarbeit.pdf) · [XeLaTeX-Quellen](projektarbeit/latex/)

Ein Autonomer Mobiler Roboter (AMR / Autonomous Mobile Robot) mit Differentialantrieb als skaliertes Modell eines autonomen Fahrzeugs (Kfz). Zwei ESP32-S3 Mikrocontroller steuern unter FreeRTOS die Echtzeit-Regelung und kommunizieren via micro-ROS mit einem Raspberry Pi 5, der ROS 2 Jazzy fuer Navigation, SLAM und Sensorfusion ausfuehrt. Die Dreischicht-Architektur bildet die Subsysteme eines modernen Kfz nach — vom Motorsteuergeraet ueber Sensorfusion bis zur ADAS-Objekterkennung.

<a name="werkstattfotos"></a>

## Projektfotos

| Rechts | Links |
|:---:|:---:|
| [![Rechte Seite des AMR mit blauem Antriebsrad, Kamerabügel und grün leuchtendem Kantensensor](hardware/media/amr-seitenansicht_web.png)](hardware/media/amr-seitenansicht_web.png) | [![Linke Seite des AMR mit Schwenkservo, drei Chassisebenen und Stromanschluss](hardware/media/amr-links_web.png)](hardware/media/amr-links_web.png) |

| Front | Heck | Draufsicht |
|:---:|:---:|:---:|
| [![Kamera über den beiden Ultraschallkapseln und grüner Lichtschein auf dem Boden](hardware/media/amr-frontansicht_web.png)](hardware/media/amr-frontansicht_web.png) | [![Heck mit beiden Antriebsrädern, Motoren und den Leitungen unter dem LiDAR](hardware/media/amr-heckansicht_web.png)](hardware/media/amr-heckansicht_web.png) | [![Draufsicht mit LiDAR und dem Verlauf des Flachbandkabels bis zum Objektiv](hardware/media/amr-draufsicht_web.png)](hardware/media/amr-draufsicht_web.png) |

Die fünf Aufnahmen vom 30.12.2026 zeigen den AMR auf dem Boden. Rechts und links gelten in Fahrtrichtung. In der Frontansicht sind die beiden Ultraschallkapseln und der grüne Lichtschein des Kantensensors zu sehen. In der Draufsicht lässt sich das Kamerakabel bis zum Objektiv verfolgen. Ein Klick öffnet das jeweilige Foto in voller Größe.

<details>
<summary>Drehansicht aktualisieren</summary>

Die [Sensor-Firmware](amr/mcu_firmware/sensor_node/include/config_sensors.h) begrenzt das Schwenken auf 60° rechts bis 120° links und die Neigung auf 85° unten bis 120° oben. Die [Servos](amr/mcu_firmware/sensor_node/include/sensor_bus.hpp) fahren nacheinander. Der LiDAR braucht in der Darstellung vier Sekunden pro Umlauf. Der Leuchtbogen zeigt die Drehrichtung. [Messwerte und Versuchsaufbau der Kameraservos](validation/Servo/README.md)

Die [Zeichenfunktionen](docs/assets/amr.js) verwenden die Proportionen der A3-Zeichnung und Details des Aufbaus. Nach einer Aenderung im Projektordner mit `node scripts/amr-zeichnung.cjs` die [SVG-Ansicht](docs/assets/amr-schema.svg) neu erzeugen. Mit `node scripts/amr-zeichnung.cjs --check` den Stand und alle Drehwinkel pruefen. Die Vektorgrafik erscheint auch ohne JavaScript. Das Messlabor uebernimmt dieselben Dateien bei der separaten Veroeffentlichung auf dem Server.

</details>

**Projektziel.** Im Mittelpunkt steht das autonome Fahren im Raum nach Winner (2024). Der AMR soll seine Position bestimmen, das Umfeld erfassen und seine Fahrt planen und ausfuehren. Ein Kleinladungstraeger (KLT) veranschaulicht einen moeglichen Einsatz in der industriellen Intralogistik, etwa in einem Amazon-Lager. Die Dockingstation dient ausschliesslich zur Untersuchung des Andockens nach dem Vorbild von Saugrobotern. Sie hat keine Ladefunktion.

## Technische Schaubilder

Die Links öffnen die SVG-Dateien mit editierbaren Beschriftungen. Die Übersichten 13 und 14 haben DIN-A4-Querformat, die übrigen Schaubilder das Format 16:9.

| Nr. | Bereich | Schaubild (SVG) |
| --- | --- | --- |
| 01 | Architektur | [Aufgaben der drei Systemebenen](docs/assets/diagramme/system.svg) |
| 02 | Architektur | [Raspberry Pi und Docker-Container](docs/assets/diagramme/docker.svg) |
| 03 | ROS 2 | [TF-Baum von der Karte bis zu den Sensoren](docs/assets/diagramme/tf-baum.svg) |
| 04 | Sicherheit | [Kantenerkennung über CAN und micro-ROS](docs/assets/diagramme/kantenerkennung.svg) |
| 05 | Navigation | [Fahrbefehle von Nav2 und Joystick bis zum Antrieb](docs/assets/diagramme/fahrbefehle.svg) |
| 06 | Fahrkern | [Drehzahlregelung eines Antriebsrads](docs/assets/diagramme/regelkreis.svg) |
| 07 | Sicherheit | [Kanten- und Batteriesperre über CAN](docs/assets/diagramme/can-sperren.svg) |
| 08 | Bildverarbeitung | [Vom Kamerabild zur Sprachausgabe](docs/assets/diagramme/vision.svg) |
| 09 | Dashboard | [Datenwege zwischen Browser und ROS 2](docs/assets/diagramme/dashboard-daten.svg) |
| 10 | Dashboard | [Steuerungsseite auf dem Desktop](docs/assets/diagramme/dashboard-ansicht.svg) |
| 11 | Anforderungen | [Wechsel der Betriebsart (Entwurf)](docs/assets/diagramme/betriebsmodi.svg) |
| 12 | Repository | [Verzeichnisse und Aufgaben im Projekt](docs/assets/diagramme/projektstruktur.svg) |
| 13 | Dashboard | [Zuordnung der Dateien zu den Ansichten](docs/assets/diagramme/dashboard-struktur.svg) |
| 14 | Projektarbeit | [Von der Literaturquelle zum Kapitel](docs/assets/diagramme/literatur.svg) |
| 15 | Architektur | [Verbindungen zwischen Raspberry Pi und ESP32-S3](docs/assets/diagramme/knotenverbindungen.svg) |
| 16 | Entwicklung | [Quellcode und Dateien zwischen Pi und Mac](docs/assets/diagramme/entwicklungs-workflow.svg) |

## Konstruktion

![Der AMR setzt sich aus den Baugruppen zusammen, faehrt eine Kurve und dreht auf der Stelle.](hardware/media/konstruktion/amr-fahrt.gif)

**[Fahrsimulation starten](https://www.messlabor.cloud/amr-simulation.html)** · [Film ansehen (10 s)](https://www.messlabor.cloud/assets/amr-fahrt.mp4) · [FreeCAD-Modell und Blender-Szene](hardware/konstruktion/AMR-FreeCAD/) · [Drei A3-Zeichnungen](hardware/konstruktion/AMR-FreeCAD/ableitung/zeichnung/AMR_Zeichnung_A3.pdf)

Wie schnell dreht sich das rechte Rad in einer Linkskurve? Die Simulation zeigt beide Raddrehzahlen, den Momentanpol und die Fahrspur. Im Fahrfall **Ein Rad steht** dreht sich der AMR um das linke Rad. Alle sechs Fahrfaelle laufen im Browser ohne Verbindung zum Fahrzeug.

[![Zusammenbau des AMR mit Seitenansicht, Vorderansicht, Draufsicht und raeumlicher Ansicht](hardware/media/konstruktion/amr-zusammenbau.png)](hardware/konstruktion/AMR-FreeCAD/ableitung/zeichnung/AMR_Zeichnung_A3.pdf)

**Testmodell** mit einer 228 × 148 × 2 mm grossen Aluminiumplatte und zwei gekuerzten Platten. Lochpositionen und Zuschnitt sind vorlaeufig. Die [Montagepruefung](hardware/konstruktion/AMR-FreeCAD/Montagevergleich.svg) zeigt, welche Befestigungen am Fahrzeug zu messen sind. Eine Fertigungsfreigabe und ein Festigkeitsnachweis stehen aus.

## Kfz-Analogie

Das AMR operiert in einer strukturierten Indoor-Umgebung (Operational Design Domain, ODD). Die SAE-Level gelten nur fuer einzelne Fahrfunktionen und hier als Analogie: Die Fahrt mit Nav2 ist fuer Level 4 ausgelegt, aber nicht nachgewiesen; die Fernsteuerung entspricht Level 0 (Einordnung in `docs/anforderungsliste-L1.md`, Einsatzszenario). Die Dreischicht-Architektur bildet die Steuergeraete-Topologie eines modernen Kfz ab: Fahrkern (Antriebsstrang), Bedien- und Leitstandsebene (Kombiinstrument) und intelligente Interaktion (ADAS). Jede Anforderung benennt eine Funktion, einen messbaren Schwellwert und einen Nachweis — wie ein Kfz-Sicherheitsziel mit Fehlertoleranzzeit und Pruefvorschrift nach ISO 26262.

## Systemarchitektur

[![Die beiden ESP32-S3 übernehmen Antrieb und Sensorik. Der Pi 5 koordiniert Navigation und Bedienung. Bildanalyse und Sprache sind optional.](docs/assets/diagramme/system.svg)](docs/assets/diagramme/system.svg)

| Ebene | Aufgabe am AMR | Vergleich im Fahrzeug |
|---|---|---|
| A · Fahrzeug | Der Fahrkern regelt die Räder. Der Sensor-Knoten überwacht Kante, Abstand und Akku. | Motorsteuergerät und Sensorsteuergerät |
| B · Leitstand | Der Pi 5 berechnet Karte und Fahrweg. Das Dashboard empfängt Messwerte per WebSocket und Kamerabilder als MJPEG. Der Joystick erlaubt bis zu 0,40 m/s. | Zentralrechner, Kombiinstrument und manuelle Bedienung |
| C · Interaktion | Hailo-8L erkennt Objekte, Gemini wertet die Szene aus. Für Sprache stehen Gemini Audio-STT und Whisper zur Verfügung. | Frontkamera, Assistenzsysteme und Sprachbedienung |

Das Andocken an einer ArUco-Marke ähnelt dem automatischen Einparken. Die Messwerte für Inferenz und Andocken stehen unter [Validierungsergebnisse](#validierungsergebnisse-kfz-pruefstandergebnisse).

### Verbindungen zwischen den Steuergeräten

[![Der Pi 5 kommuniziert über /dev/amr_drive und /dev/amr_sensor mit den beiden ESP32-S3. Alle drei Rechner sind zusätzlich über CAN verbunden.](docs/assets/diagramme/knotenverbindungen.svg)](docs/assets/diagramme/knotenverbindungen.svg)

Der Pi 5 erreicht den Fahrkern über `/dev/amr_drive` und den Sensor-Knoten über `/dev/amr_sensor`. Pro Verbindung läuft ein micro-ROS-Agent mit 921600 Baud. Der MCP2515 verbindet den Pi mit dem gemeinsamen CAN-Bus (1 Mbit/s).

## Stopp-Pfade und CAN-Bus (Kfz: Redundante Bussysteme)

Fahrbefehle erreichen den Fahrkern ausschließlich über micro-ROS. Die drei Stopp-Pfade beschreiben den lokalen Entwurf nach AP03. Die Fahrzeugabnahme für die Änderungen am Fahrkern steht noch aus.

[![Bei einer Kante sperrt der Fahrkern direkt über CAN. Parallel löst die Meldung über micro-ROS einen Nullbefehl auf dem Pi aus.](docs/assets/diagramme/kantenerkennung.svg)](docs/assets/diagramme/kantenerkennung.svg)

### 1. Sicherheitslogik auf dem Pi 5

[![Der Sicherheitsknoten wählt zwischen Nav2 und Joystick, prüft die Sensordaten und übergibt den Sollwert an den Fahrkern.](docs/assets/diagramme/fahrbefehle.svg)](docs/assets/diagramme/fahrbefehle.svg)

Bei einer Kante oder einem Not-Halt sperrt `cliff_safety_node` alle Richtungen und sendet einen Nullbefehl auf `/cmd_vel`. Nur die Vorwärtsfahrt ist gesperrt, wenn der Abstand unter 100 mm liegt oder wenn Messwerte auf `/cliff` oder `/range/front` fehlen oder älter als 0,5 s sind. Für Nav2 müssen ein aktives Ziel und aktuelle Rückmeldungen des Navigators vorliegen. Die [Navigationsdokumentation](docs/ros2/navigation.md) beschreibt den Vorrang des Joysticks und die Rückgabe an Nav2.

### 2. Direkter CAN-Pfad zum Fahrkern

[![Der Sensor-Knoten meldet die Kante auf CAN-ID 0x120 und die Batteriesperre auf 0x141 direkt an den Fahrkern.](docs/assets/diagramme/can-sperren.svg)](docs/assets/diagramme/can-sperren.svg)

Der Fahrkern setzt bei Kante (`0x120`) oder Batteriesperre (`0x141`) beide Sollwerte auf null. Nach dem ersten Empfang von `0x120` sperrt er auch dann, wenn seit der letzten Meldung mindestens 200 ms vergangen sind. Der Pi 5 ist für diese Prüfung nicht erforderlich.

### 3. Zeitüberwachung im Fahrkern

Bleibt im seriellen Betrieb ein neuer Fahrbefehl auf `/cmd_vel` für 500 ms aus, setzt die Firmware `tv` und `tw` auf null. Die [Messprotokolle](validation/Stoppzeiten/README.md) unterscheiden zwischen dem gemeldeten Stellwert und dem mechanischen Stillstand.

### Betriebsarten der CAN-Brücke

Mit `use_can:=True use_sensors:=True` arbeitet die CAN-Brücke passiv. Die fünf Sensorausgänge liegen unter `/can/imu`, `/can/range/front`, `/can/cliff`, `/can/battery` und `/can/battery_shutdown`. Die Standard-Topics gehören dem Sensor-Agenten. Die Brücke abonniert in diesem Modus kein `/servo_cmd` und sendet kein 0x150. Mit `use_can:=True use_sensors:=False` publiziert die aktive Brücke auf den Standard-Topics. Die Vorwärtssperre hängt von den Sensordaten und ihrem Alter ab. Beide Modi melden `/can/health`. [IT-10 und Messgrenzen](docs/validation.md#it-10).

## Dual-Core-Architektur (Kfz: ECU-Partitionierung)

Beide ESP32-S3 verwenden auf Core 1 einen **Grundtakt von 100 Hz (10 ms)**.
Kante und CAN bearbeitet der Sensor-Knoten seit Firmware 3.3.0 alle 5 ms.
Auf Core 0 laeuft micro-ROS unabhaengig davon. Die Angaben sind Sollwerte.

| Aufgabe | Drive-Knoten | Sensor-Knoten |
|---|---|---|
| 200 Hz | – | Kante, CAN |
| 100 Hz | CAN-Empfang, Fahrfreigabe, Stopp | MPU6050 |
| 50 Hz | Encoderfenster, PID, Rampe, Odometrie-Berechnung | Servo-Rampe und PCA9685 mit Ruecklesen, IMU-Ausgabe |
| 25 Hz | Odometrie ueber CAN | – |
| 20 Hz | Odometrie-Ausgabe `/odom` | INA260, Kantenausgabe |
| 12,5 Hz | Encoder- und Motor-Telemetrie ueber CAN | – |
| 10 Hz | – | Ultraschall |
| 2 Hz | Empfang des Batteriestatus ueber ROS | Batterieausgabe |
| 1 Hz | Heartbeat | Heartbeat und CAN 0x141 |

Aenderungen an Kante und Batteriesperre gehen zusaetzlich sofort auf den CAN-Bus.
Die [FreeRTOS-Dokumentation](docs/firmware/freertos.md) beschreibt den einzelnen
I²C-Task, die Start- und Abschaltbedingungen und die Pruefungen ohne Hardware.

## Hardware

| Komponente       | Typ                      | Kfz-Pendant                    |
|------------------|--------------------------|--------------------------------|
| Recheneinheit    | Raspberry Pi 5, 8 GB     | ADAS-Zentralrechner            |
| MCU Drive        | XIAO ESP32-S3            | Motorsteuergeraet (ECM)        |
| MCU Sensor       | XIAO ESP32-S3            | Sensorsteuergeraet (ESC)       |
| Motoren          | JGA25-370 (1:34)         | Elektroantrieb + Drehzahlgeber |
| Motortreiber     | Cytron MDD3A             | Leistungselektronik (Inverter) |
| LiDAR            | RPLIDAR A1 (12 m)        | Lidar-Umfeldmodell             |
| IMU              | MPU6050 (ca. 49 Hz)      | Beschleunigungssensor ESP      |
| Batterie         | Samsung 3S 11,1 V        | HV-Batterie (skaliert)         |
| Batteriemonitor  | INA260                   | BMS (Batterie-Management)      |
| KI-Beschleuniger | Hailo-8L (13 TOPS)       | Edge-KI-Chip (Mobileye)        |
| Kamera           | IMX296 Global Shutter    | ADAS-Frontkamera               |
| Servos           | MG996R via PCA9685       | Lenkstellmotor                 |
| Audio            | MAX98357A + Lautsprecher | Lautsprecher (HMI)             |
| Mikrofon         | ReSpeaker Mic Array v2.0 | Mikrofon (Sprachsteuerung)     |
| CAN-Bus          | MCP2515, SN65HVD230      | Kfz-CAN-Bus (ISO 11898)        |

Raddurchmesser: 65,67 mm · Spurbreite: 178,0 mm · PID: Kp=0,4 Ki=0,1 Kd=0,0

## Validierungsergebnisse (Kfz: Pruefstandergebnisse)

Fahrversuche und Phasentests vom Maerz 2026, CAN-Baseline vom 02.09.2026, jeweils mit ROS 2 Humble und Firmware 4.0.0/3.0.0. Unter Jazzy mit Firmware 4.3.0/3.3.0 ist davon nur der CAN-Frameverlust neu gemessen (siehe unten):

| Messung                  | Ergebnis                                 | Kfz-Pendant            | Status |
|--------------------------|------------------------------------------|------------------------|--------|
| PID-Regelfrequenz        | 50 Hz, Jitter < 2 ms                     | ECU-Zykluszeit         | PASS   |
| Geradeausfahrt mit IMU   | 2,1 cm Drift, 0,06° Heading              | Spurhaltung (LKA)      | PASS   |
| Rotation 360°            | 1,88° Fehler                             | Lenkwinkelkalibrierung | PASS   |
| Cliff-Bremsweg           | 1,0 cm                                   | Bremsweg bei 0,2 m/s     | PASS   |
| LiDAR-Scanrate           | 7,7 Hz                                   | Lidar-Scanrate         | PASS   |
| Datenverlust micro-ROS   | < 0,1 %                                  | Botschaftsverlust      | PASS   |
| Hailo-8L Inferenz        | 34 ms                                    | ADAS-Latenz            | PASS   |
| ArUco-Docking | 10/10, mittlerer Betrag 0,726 cm, Maximum 3,18 cm | FA-16, ≥ 80 % und je Erfolg < 2 cm | FAIL nach AP04 |
| Pfadfolgefehler (ATE)    | MAE 0,16 m / RMSE 0,19 m (T3.1)          | Fahrdynamik-Pruefstand | PASS   |
| CAN-Bus (K0-Baseline)    | 193 Frames/s, 11/12 IDs, 0,46 % Verlust  | CAN-Frameverlust       | PASS   |

Messprotokolle: `planung/messprotokoll_phase*.md`, Regressionsschwellen: `planung/baseline_k0_referenzwerte.md`.

Stoppfaelle unter ROS 2 Jazzy, aufgebockt mit drehenden Raedern, historische Zeit bis zur Nullmeldung. Die damaligen Pruefgrenzen und PASS-Urteile gelten nur fuer das jeweilige Protokoll. Die Sperrentscheidung, die PWM am Pin und der physische Stillstand sind getrennt nachzuweisen. Kante und Ausfall des Sensor-Knotens sind mit Firmware 4.3.0/3.3.0 gemessen (27.12.2026), die uebrigen mit 4.2.0/3.2.0 (25.12.2026):

| Ausloeser                               | Gemessen (hoechster Wert) | Grenze im Test | Status |
|-----------------------------------------|---------------------------|----------------|--------|
| Kante ueber CAN                         | 72,5 ms                   | 110 ms         | PASS   |
| Sensor-Knoten faellt aus                | 242,4 ms                  | 310 ms         | PASS   |
| Batteriesperre unter 9,5 V              | 98 ms                     | 130 ms         | PASS   |
| Fahrbefehl endet (Firmware-Stopp)       | 521 ms                    | 700 ms         | PASS   |
| `docker stop` waehrend der Fahrt        | 80 ms                     | 150 ms         | PASS   |

Protokolle: `validation/Stoppzeiten/README.md` (Kante, Ausfall des Sensor-Knotens) und `planung/testanleitung_pr1_100hz.md`.

- Cliff-Latenz des Sicherheitsknotens (26.12.2026, aufgebockt, 3 Laeufe): hoechstens 1,9 ms, Grenze 50 ms. Gemessen auf dem Pi 5 vom Empfang von `/cliff` bis zum Null-Sollwert auf `/cmd_vel`, nicht bis zum Motorstillstand (`planung/messprotokoll_phase1_phase2.md`).
- Ausfall des Navigators (26.12.2026, aufgebockt, 4 Versuche): Null-Sollwert auf `/cmd_vel` nach hoechstens 545 ms (`validation/VZ-21/`). Ohne Navigationsziel kam in 3 von 3 Versuchen kein Nav2-Fahrbefehl durch (`validation/VZ-20/`).
- Die Nullmeldung `0x220` erfolgt im 80-ms-Raster (bis 4.2.0 alle 100 ms). Bei Kante vergingen 0,4 / 17,4 / 72,5 ms, bei Sensorausfall dreimal 242,4 ms in gleicher Taktlage. SIA-03 und SIA-12 bleiben offen. Der Wert fuer das Ende des Fahrbefehls entstand mit dem Stand `6b39d14`. Fahrversuche auf dem Boden stehen mit Jazzy-Firmware aus.
- CAN-Frameverlust am Pi 5 (27.12.2026, Firmware 4.3.0/3.3.0, aufgebockt, Gesamtstack ohne Objekterkennung, 600 s): 0 % auf allen 12 Kennungen, kein Empfangsueberlauf. Vorher gingen auf 0x200 bis zu 30 % verloren, weil die Knoten bis zu vier Frames direkt hintereinander sendeten und der MCP2515 nur zwei Empfangspuffer hat. Beide Knoten halten jetzt den Sendeplan der Signaldatenbank ein (`validation/P-CAN2/20261227_1605_K2b/README.md`).

## Architekturvergleich AMR vs. Kfz

| Architekturprinzip        | AMR (Option C)                             | Kfz mit Funktionen ab SAE Level 3    |
|---------------------------|--------------------------------------------|--------------------------------------|
| Redundante Kommunikation  | UART (micro-ROS) + CAN (Telemetrie, Stopp) | CAN + CAN FD + Ethernet + FlexRay    |
| Gestaffelte Sicherheit    | 6 Ebenen, CAN-Notstopp ohne Pi 5           | ASIL A–D (ISO 26262), Safety-MCU     |
| Compute-Schichttrennung   | MCU (Echtzeit) + Pi 5 (KI/Nav)             | Zone-ECU + Central Compute + GPU/NPU |
| Deterministische Regelung | FreeRTOS Dual-Core, 50 Hz PID              | AUTOSAR Classic (OSEK/VDX), 1–10 ms  |

**Systematische Luecken zum Kfz:** Kein ASIL-Nachweis (ISO 26262), kein Fail-operational (nur Fail-safe), kein CAN-Fahrbefehlspfad, keine Zugangskontrolle fuer Benutzeroberflaeche und ROS-2-Kommunikation, keine Radar-Fusion (nur Ultraschall+LiDAR+Kamera), kein AUTOSAR-konformes BSW, keine HW-Diversitaet (2x gleiche MCU), keine V2X-Kommunikation.

## Projektstand

**[Projektübersicht zu Anforderungen, Phasen und Arbeitsplan](docs/plan/projektuebersicht.md)**

**[Arbeitsplan zur KI-gestützten Navigation und Erfolgskontrolle](docs/plan/arbeitsplan-ki-navigation.md) (Entwurf).** Der Plan trennt den Vergleich von Zielvorschlägen am Mac von der Fahrt mit Nav2 und der unabhängigen Prüfung der erreichten Position.

[KI-Planung für Roboterarm, Mars-Rover und AMR · Kurzfassung V0.2](docs/plan/Gesamtuebersicht-KI-Robotik-V0.2.md)

**28.12.2026 · [Gesamtprüfung AP00–AP11](docs/plan/gesamtpruefung-ap00-ap11.md) · [Nächste Schritte mit und ohne Roboter](docs/plan/naechste-schritte.md)**

**Stand 30.12.2026** · K0 bis K2 sind abgeschlossen. [L1 1.18](docs/anforderungsliste-L1.md) weist **32 von 91 Anforderungen** als erfüllt aus, darunter **27 von 70 MUSS**. FA-14 (SOLL) ist wieder offen. Im [Dashboard](docs/dashboard.md) fehlt der Validierungstab mit fünf Phase-5-Ergebnissen.

Die [Korrekturen AP00–AP07](docs/plan/arbeitsplan-korrekturen.md) sind lokal geprüft, der Akkuschutz AP03d bleibt offen. AP08–AP11 sind lokal vorbereitet. Für die Abnahme gelten der [Phasenplan](docs/plan/phasenplan-v2.md) und der [jeweilige Messstand](docs/reference/hardware-software.md).

**[AP08, Schritt 1](docs/plan/bericht-ap08.md#schritt-1) ist am Mac geprüft.** Die Auswertung trennt Fehlalarme vom Stillstandsbeleg und prüft den Befehlsvorrang nach beiden Eingängen. [Schritt 2](docs/plan/bericht-ap08.md#schritt-2) klärt Messpunkte und Versionsstände am Mac. Die lokale Drive-Datei weicht in der Größe vom dokumentierten Pi-Build ab. Im Wartungsarchiv des Pi liegt die zum Flashprotokoll passende Drive-Datei.

**[Schritt 3](docs/plan/gesamtpruefung-ap00-ap11.md#schritt-3) ist am Mac geprüft.** AP09 verbindet Takt und Latenz je Quellzyklus. AP10 erkennt mehrfach verwendete Wirkzeiten je Motor. AP11 prüft alle zehn Querungen des Transportwagens. Der GitHub-Workflow erfasst auch reine Änderungen an AP-Skripten.

**[Schritt 4](docs/plan/bericht-ap08.md#schritt-4) ist teilweise durchgeführt.** Am aufgebockten AMR zeigte der Kantensensor beim Kartenwechsel `false → true → false`. Die Aufnahmen zeigen Zeitlücken. Im [Arbeitsplan](docs/plan/naechste-schritte.md) bleibt die **Standprüfung BA-04 (T-05)** mit 600 s Bodenkontakt offen. Schritt 5 hat nicht begonnen. Für Fahrversuche unter Jazzy (J5) fehlt die gesonderte Freigabe.

[AP06](docs/plan/bericht-ap06.md) bestätigt im historischen K2b-Log alle 126 000 Sollzyklen. [AP07](docs/plan/bericht-ap07.md) prüft den passiven Vergleich lokal. Für [AP08](docs/plan/bericht-ap08.md) fehlen A1 und A2 auf dem aktuellen Aufbau mit MCP2515 und die vollständige Lastmessung.

[AP09](docs/plan/bericht-ap09.md) ist lokal vorbereitet. [P-CAN3](validation/P-CAN3/README.md) prüft den CAN-Schattenpfad anhand von Dateien. Die serielle Steuerung bleibt allein wirksam. K4 wartet auf K3, G1 und IT-18. G2 ist offen.

[AP10](docs/plan/bericht-ap10.md) ergänzt ein C++-Prüfmodell für die fünf Betriebsarten und einen [lokalen Testablauf für K5 und K6](validation/P-CAN3/ap10.md). Die Ergebnisse stammen aus künstlichen Daten. Die Firmware und der tatsächliche Betriebspfad bleiben unverändert. G3 und Z1 sind offen.

[AP11](docs/plan/bericht-ap11.md) bereitet die Funktionskette für das autonome Fahren im Raum vor. Der [Testablauf auf dem Mac](validation/P-AD2/ap11.md) zeigt an einem querenden Transportwagen, wie sich Prognose und Wartezeit auf die Manöverwahl auswirken. Die drei lokalen Proben decken keine der Referenzszenen ab. G4, reale Sensorfusion und Z2 bleiben offen.

- **Hardware:** verbaut wie in der Tabelle oben, ohne BMS.
- **ROS 2:** Jazzy im Container seit 20.12.2026 (Nav2 1.3.14, SLAM Toolbox 2.8.5).
- **Firmware:** Drive-Knoten 4.3.0 und Sensor-Knoten 3.4.1, geflasht am 27.12.2026. Neu sind der CAN-Sendeplan und im Sensor-Knoten engere Servogrenzen mit sanfter Rampe, die Servos fahren nacheinander (`validation/Servo/README.md`). 100-Hz-Grundtakt, gepruefte I2C-Zugriffe und Unterspannungssperre (`docs/firmware/freertos.md`) sind mit der Vorversion 4.2.0/3.2.0 aufgebockt abgenommen.
- **Sicherheitslogik:** Nav2-Fahrbefehle nur mit Navigationsziel und laufendem Navigator (seit 26.12.2026). Faellt `ros2 launch` weg, beendet `launch_guard` den Stack geordnet (`amr/docker/README.md`).
- **CAN:** Telemetrie und Stopp ueber CAN laufen, K2b am Pi 5 mit 4.3.0/3.3.0 am 27.12.2026 ohne Frameverlust in 600 s im Profil A1. A2 mit Objekterkennung und NFA-21 sind offen. Die Signaldatenbank `hardware/can-bus/amr_vehicle.dbc` wird per CI geprueft.
- **Referenzaufnahmen:** Entwicklungsumgebung ohne Roboter und `bag_check` liegen vor (`docs/ros2/referenz-bags.md`).
- **Nicht wiederholt mit dem aktuellen Stand:** Stoppzeiten bei Batteriesperre, Ende des Fahrbefehls und `docker stop`, Fahrversuche auf dem Boden, Navigation, Docking.

## Sicherheitshinweise

Der AMR ist eine Lernplattform und kein sicherheitsbewertetes Produkt.

- **Aktorik-Tests:** `motor_test`, `pid_tuning` und `encoder_test` nur aufgebockt mit freien Raedern ausfuehren. Fahrversuche erst nach J5 und nur auf einer definierten Flaeche mit Auffangsicherung an Kanten.
- **Netz:** Benutzeroberflaeche (WebSocket, MJPEG) und ROS-2-Kommunikation (DDS) haben keine Anmeldung. Jeder Teilnehmer im selben Netz kann Fahrbefehle senden. Den Roboter nur in einem vertrauenswuerdigen, abgeschotteten Netz betreiben.
- **Sicherheitslogik** · Ohne `use_cliff_safety` kann der einzelne aktive Sender direkt auf `/cmd_vel` schreiben. Der Launch lehnt Nav2 und Dashboard gemeinsam ohne Sicherheitslogik ab (SIA-15).
- **STOP** fordert über eine offene WebSocket-Verbindung einen Softwarestopp an. E-STOP ist die Rückmeldung der Bridge. Den mechanischen Stillstand separat prüfen. [STOP und Freigabe](docs/benutzerhandbuch.md#54-softwarestopp-und-freigabe)
- **Referenzaufnahmen:** Bags enthalten Fahrbefehle. Abspielen nur im isolierten dev-Container (siehe [Entwicklung ohne Roboter](#entwicklung-ohne-roboter)).
- **API-Schluessel:** Nur in `amr/docker/.env` (per `.gitignore` ausgeschlossen) oder in der Shell-Umgebung ablegen, nie im Repository.

## Schnellstart

Für die [Prüfung ohne Roboter](docs/plan/naechste-schritte.md) genügen die lokale Entwicklungsumgebung und die Testdaten. Die folgenden Schritte betreffen die Inbetriebnahme am Fahrzeug. Das Aktualisieren des Repositorys allein erfordert keinen Flash.


### Voraussetzungen

- Raspberry Pi 5 (Debian Trixie) mit Docker und docker-compose
- PlatformIO CLI (MCU-Firmware)
- Node.js für das Dashboard, getestet mit 24.24.0. Abhängigkeiten siehe [Lockdatei](dashboard/package-lock.json).
- mkcert (HTTPS-Zertifikate fuer Dashboard)
- Optional `GEMINI_API_KEY`: fuer die Gemini-Szenenanalyse (`use_vision`) und Gemini Audio-STT (`use_voice`). Hailo-Runner, Sprachausgabe (gTTS) und Whisper-Fallback kommen ohne Schluessel aus.

Alle Befehle gelten relativ zum Wurzelverzeichnis des Repositorys.

### 1. Host und serielle Ports vorbereiten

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

Vor dem Anschluss des Akkus die **10-A-Hauptsicherung** am Akku prüfen (SIA-10). Im [Pre-Flight-Check](docs/benutzerhandbuch.md#61-pre-flight-checkliste) ergibt eine verneinte Sicherungsfrage `FAIL`. Bei Abbruch oder fehlender Bestätigung ohne bekannten Fehler lautet das Ergebnis `INCOMPLETE`. Ein `PASS` erteilt keine Fahrfreigabe. **J5 ist noch nicht freigegeben.** Die Standprüfung BA-04 über 600 Sekunden mit Bodenkontakt steht aus. Keine Fahrbefehle oder Navigationsziele senden.

### 2. MCU-Firmware flashen

Beide Befehle einzeln vom Projektstamm aus ausführen. Vor dem Upload die seriellen Ports freigeben. Jeden Monitor (921600 Baud) mit `Ctrl+C` schließen, bevor der nächste Schritt oder ein micro-ROS-Agent startet.

```bash
# Drive-Knoten (Kfz: Motorsteuergeraet)
(cd amr/mcu_firmware/drive_node && pio run -e drive_node -t upload -t monitor)

# Sensor-Knoten (Kfz: Sensorsteuergeraet)
(cd amr/mcu_firmware/sensor_node && pio run -e sensor_node -t upload -t monitor)
```

> **Wichtig:** Immer `-e <environment>` angeben! Ohne `-e` werden alle Environments geflasht.
> Erster Build: ~15 Min (micro-ROS aus Source). Folgebuilds gecached.

### 3. ROS 2-Container bauen und starten

Vor dem Wechsel der Compose-Konfiguration [bestehende Karten aus dem Container exportieren](docs/ros2/slam.md#karte-speichern). Für neue Karten bindet der Dienst `~/amr_maps` als `/amr_maps` ein.

```bash
cd amr/docker/
docker compose build              # Image bauen (~15-20 Min)
./run.sh colcon build --packages-select my_bot --symlink-install
./run.sh ros2 launch my_bot full_stack.launch.py
```

`run.sh` startet den Container bei Bedarf, aktualisiert die seriellen Symlinks `/dev/amr_drive` und `/dev/amr_sensor` und weist beim Start auf sichtbare Portbelegungen hin. SLAM, Nav2, Sensor-Knoten und Cliff-Safety sind per Default aktiv. Der Start aktiviert den LiDAR-Motor und die micro-ROS-Agents; ab dann nimmt der Fahrkern Fahrbefehle an.

### 4. Vollstart mit allen Teilsystemen (vier Terminals)

Alternative zum Standardstart. Einen laufenden Stack vorher geordnet beenden. Für `npm run dev` müssen vor dem Start von Bridge und Vite `amr.local+5.pem` und `amr.local+5-key.pem` in `dashboard/` liegen. [Zertifikate lokal einrichten](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/planung/https-setup-amr-dashboard.md) und den privaten Schlüssel weder weitergeben noch einchecken. Der HTTP-Fallback der Bridge gilt für Vite nicht. `npm run build` benötigt keine PEM-Dateien.

```bash
# T1: Beide ESP32-S3 per DTR/RTS zuruecksetzen (vor dem Stackstart)
ls /dev/amr_*
python3 -c "import serial,time; [exec('s=serial.Serial(p,921600);s.dtr=False;s.rts=True;time.sleep(0.1);s.dtr=True;s.rts=False;time.sleep(0.05);s.dtr=False;s.close()') for p in ['/dev/amr_drive','/dev/amr_sensor']]"

# T2: Gesamtstack im Container
cd amr/docker
./run.sh ros2 launch my_bot full_stack.launch.py \
    use_dashboard:=True use_camera:=True use_vision:=True \
    use_audio:=True use_respeaker:=True use_tts:=True use_voice:=True use_can:=True

# T3: Hailo-8L Vision auf dem Host (Python 3.13, nicht im Container)
python3 amr/scripts/host_hailo_runner.py

# T4: Dashboard (Vite-Dev-Server, https://amr.local:5173)
cd dashboard
npm ci && npm run dev
```

- **T1** ist noetig, weil die ESP32-S3 nach Verlust der Agent-Verbindung nicht selbst neu verbinden. Bleibt ein Knoten nach dem Start stumm, den Reset wiederholen.
- **T3** benötigt das separat bereitzustellende Modell `hardware/models/yolov8s.hef`. Mit `--fallback` sendet der Runner synthetische Objekte. Auch diese können auf `/vision/detections` erscheinen.

**Beenden** · Stillstand prüfen, T3 und T4 mit `Ctrl+C` beenden, dann ROS in T2 mit `Ctrl+C` beenden. Nach Rückkehr zur Eingabeaufforderung in `amr/docker` nur `docker compose stop amr` ausführen.

Nur Dashboard ohne Vision und Sprache: T2 mit `use_dashboard:=True`, dazu T4.

Nuetzliche Varianten (in `amr/docker/`):

```bash
# Nur SLAM, ohne Navigation
./run.sh ros2 launch my_bot full_stack.launch.py use_nav:=False

# Sprachsteuerung offline (faster-whisper statt Gemini Audio-STT)
./run.sh ros2 run my_bot voice_command_node --ros-args -p use_gemini_stt:=false

# Zweites Terminal im laufenden Container
./run.sh exec bash
```

`use_gemini_stt` ist ein Knotenparameter (Default `True`), kein Launch-Argument. Im Gesamtstack laeuft die Sprachsteuerung also mit Gemini Audio-STT und faellt ohne API-Schluessel automatisch auf Whisper zurueck.

### 5. System verifizieren

```bash
cd amr/docker/
./verify.sh
```

Bei `Verifikation BESTANDEN` ist `FAIL` null. Auch die `WARN`-Einträge prüfen. Fehlende Geräte können als Warnung erscheinen.

Für die [Dashboard-Prüfung](docs/dashboard.md) nach `npm ci` im Ordner `dashboard` zuerst `npm run lint` und dann `npm run build` ausführen. Der Build prüft mit `tsc -b` beide TypeScript-Teilprojekte. Für den separaten Typcheck genügt `npx tsc -b`.

### Entwicklung ohne Roboter

`amr/docker/docker-compose.dev.yml` startet dasselbe Image ohne Geraete und ohne API-Schluessel, im Bridge-Netz mit `ROS_DOMAIN_ID=42` und `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST`. Der Container dient dem Paketbau und der Wiedergabe von Referenzaufnahmen auf einem Entwicklungsrechner (arm64 oder x86_64). Auf dem Pi wird er nur mit `up -d --no-build` gestartet. Die Aufnahmen liegen in `~/amr_bags`; einen anderen Ordner nennt `AMR_BAGS` in `amr/docker/.env`. Bedienung: `amr/docker/README.md`, Abschnitt "Entwicklung ohne Roboter".

## Launch-Argumente

```bash
./run.sh ros2 launch my_bot full_stack.launch.py [use_<name>:=True/False]
```

| Argument           | Default | Kfz-Pendant                          |
|--------------------|---------|--------------------------------------|
| `use_slam`         | True    | HD-Karte (Kartierung)                |
| `use_nav`          | True    | Routenplanung (Navigation)           |
| `use_rviz`         | False   | Diagnose-Display                     |
| `use_sensors`      | True    | Sensorsteuergeraet                   |
| `use_cliff_safety` | True    | Notbremssystem (AEB)                 |
| `use_camera`       | False   | Frontkamera                          |
| `use_dashboard`    | False   | Kombiinstrument                      |
| `use_vision`       | False   | ADAS-Objekterkennung                 |
| `use_audio`        | False   | Audio-Feedback (HMI)                 |
| `use_can`          | False   | Mit Sensor-Agent passiv auf `/can/*`            |
| `use_tts`          | False   | Sprachausgabe (TTS)                  |
| `use_respeaker`    | False   | Richtungsmikrofon (DoA)              |
| `use_voice`        | False   | Sprachsteuerung (Gemini/Whisper STT) |

## Projektstruktur

[![Firmware, ROS-Paket, Container und Skripte liegen unter amr. Dashboard, Hardware, Tests und Dokumentation haben eigene Verzeichnisse.](docs/assets/diagramme/projektstruktur.svg)](docs/assets/diagramme/projektstruktur.svg)

| Einstieg | Inhalt |
|---|---|
| [Fahrkern](amr/mcu_firmware/drive_node/) und [Sensor-Knoten](amr/mcu_firmware/sensor_node/) | Firmware für die beiden ESP32-S3 |
| [ROS-Paket my_bot](amr/pi5/ros2_ws/src/my_bot/) · [Docker](amr/docker/) · [Programme auf dem Pi](amr/scripts/) | Startdateien, Konfiguration, ROS-Knoten und Prüfprogramme |
| [Dashboard](dashboard/) · [Hardware](hardware/) | Benutzeroberfläche, Aufbau und CAN-Signaldatenbank |
| [Tests](tests/) · [Validierung](validation/) | Host-Tests, Messdaten und Auswertungen |
| [Dokumentation](docs/) · [Projektplanung](docs/plan/) · [Versuchsplanung](planung/) | MkDocs-Quellen, interne Arbeitspläne und Messprotokolle |
| [Projektarbeit](projektarbeit/) · [Quellen](sources/) | [PDF](projektarbeit/AMR-Projektarbeit.pdf), Markdown, LaTeX und Kernaussagen der Literatur |
| [Werkzeuge](scripts/) · [Arbeitsaufträge](transfer/) | Wartung, CAN-Codegenerator, Synchronisation und Auftragseingang |

[Entwicklerinfo](docs/projekt/Entwicklerinfo.md) · [PDF-Vorschau auf GitHub](docs/projekt/Entwicklerinfo.pdf) · [Projektarbeit mit XeLaTeX bauen](docs/build_and_deploy.md#entwicklerinfo-zur-projektarbeit) · [LaTeX-Befehle](CLAUDE.md#latex-dokumente)

Mit `make entwicklerinfo` erstellst du die PDF neben der Markdown-Datei. Den Pfad zur Vorlage `schreiben_md_pdf` kannst du über `VORLAGE` angeben. Die [Bauanleitung](docs/projekt/Entwicklerinfo.md#wie-baue-ich-diese-anleitung-als-pdf) nennt alle Werkzeuge.

Detaillierte Entwicklerdokumentation in `CLAUDE.md` (Root), `amr/CLAUDE.md`, `amr/mcu_firmware/CLAUDE.md` und `dashboard/CLAUDE.md`.

## Linting, Tests und CI

```bash
# Python, C und C++ lokal pruefen und testen (Uebersicht: make)
make all

# Python
ruff check amr/                    # Lint (Zeilenlaenge 100, Python 3.12)
ruff format --check amr/           # Format
mypy --config-file mypy.ini        # Type-Check

# C++ (Firmware)
clang-format --dry-run --Werror amr/mcu_firmware/common/*.hpp \
  amr/mcu_firmware/drive_node/src/*.cpp \
  amr/mcu_firmware/drive_node/include/*.hpp \
  amr/mcu_firmware/sensor_node/src/*.cpp \
  amr/mcu_firmware/sensor_node/include/*.hpp

# Dashboard
(cd dashboard && npm run lint)

# Host-Tests ohne Hardware (CAN-DBC, bag_check, Sicherheitslogik, Firmware)
.venv/bin/python -m pytest tests/

# Alles
pre-commit run --all-files
```

Einmalig: `python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt && .venv/bin/pre-commit install`

GitHub Actions: `can-dbc-check.yml` (Host-Tests) fuehrt pytest, GoogleTest, ASan/UBSan und clang-tidy bei Aenderungen an DBC, Generator, Tests, Firmware, den geprueften Skripten in `amr/scripts/`, Anforderungsliste L1, Phasenplan oder Verzahnungsdokument aus; `deploy-docs.yml` baut die Online-Dokumentation bei Aenderungen in `docs/` oder `mkdocs.yml`.

Die uebrige Validierung erfolgt experimentell ueber ROS-2-Testknoten auf dem Pi 5 (`planung/testanleitung_phase*.md`).

## Dokumentation

| Dokument                                | Inhalt                                          |
|-----------------------------------------|-------------------------------------------------|
| `docs/architecture.md`                  | Systemarchitektur, Dreischicht-Modell           |
| `docs/reference/hardware-software.md`   | Ist-Stand: Hardware, Versionen, Testnachweise   |
| `docs/anforderungsliste-L1.md`          | Anforderungen nach VDI 2206 mit Kfz-Analogie    |
| `docs/ros2_system.md`                   | Topics, TF-Baum, QoS-Konfiguration              |
| `docs/ros2/referenz-bags.md`            | Referenzaufnahmen (rosbag2) und `bag_check`     |
| `docs/firmware.md`                      | MCU-Firmware, Dual-Core, micro-ROS              |
| `docs/robot_parameters.md`              | Kinematik, PID, PWM, Timing                     |
| `docs/dashboard.md`                     | WebSocket-Protokoll, MJPEG-Server               |
| `docs/vision_pipeline.md`               | Hailo/Gemini Vision-Pipeline                    |
| `docs/serial_port_management.md`        | udev-Regeln fuer die ESP32-S3-Zuordnung         |
| `docs/build_and_deploy.md`              | Build- und Deployment-Prozesse                  |
| `docs/validation.md`                    | Validierungskonzept (V-Modell)                  |
| [Projektarbeit (PDF)](projektarbeit/AMR-Projektarbeit.pdf) · [LaTeX](projektarbeit/latex/main.tex) | [Kapitel 6](projektarbeit/kapitel_06_validierung.md) behandelt die Schritte 1 bis 3 und die aufgebockte Vorprobe aus Schritt 4. [PDF im Stil von schreiben_md_pdf](projektarbeit/kapitel_06_validierung.md#pdf-im-stil-von-schreiben_md_pdf) lokal mit `make -C projektarbeit/latex -B` erzeugen. |
| `hardware/can-bus/amr_vehicle.dbc`      | CAN-Signaldatenbank                             |
| `planung/baseline_k0_referenzwerte.md`  | Referenzwerte und Regressionsschwellen (K0)     |
| `planung/testanleitung_pr1_100hz.md`    | Abnahme der 100-Hz-Firmware, Stoppzeiten        |
| `planung/benutzerhandbuch.md`           | Einrichtung und Betrieb                         |

## Entwicklungs-Workflow

[![Der Pi überträgt Quellcode über GitHub zum Mac. Die Sync-Skripte kopieren Dateien per rsync zum Mac oder bei Bedarf zurück zum Pi.](docs/assets/diagramme/entwicklungs-workflow.svg)](docs/assets/diagramme/entwicklungs-workflow.svg)

Auf dem Pi laufen die folgenden Skripte. Der Mac holt den Quellcode mit `git pull`. Die beiden Sync-Skripte übertragen Binärdateien separat per `rsync`.

```bash
./scripts/sync/push-to-github.sh "feat: Beschreibung"   # Code → GitHub
./scripts/sync/sync_to_mac.sh all                        # Binaerdateien → Mac(s)
./scripts/sync/sync_from_mac.sh mac                      # Binaerdateien ← Mac
```

Hardwareunterlagen und Medien liegen auf dem Mac neben dem Repository in `amr-fahrzeuglabor/`. `sync_to_mac.sh` legt neue Aufnahmen aus `hardware/media/` dort in `amr-medien/` ab; die uebrigen Unterlagen nehmen die Sync-Skripte aus. Referenzaufnahmen holt der Mac getrennt per `rsync` (`amr/docker/README.md`).

`push-to-github.sh` nimmt mit `git add -A` alle Aenderungen auf. Weil das Repository oeffentlich ist, vorher `git status` pruefen: Schluessel, Zugangsdaten und lokale Berichte duerfen nicht in den Commit.

## Online-Dokumentation

Die vollstaendige Projektdokumentation ist unter
**[unger-robotics.github.io/amr-autonomy-lab](https://unger-robotics.github.io/amr-autonomy-lab/)**
verfuegbar.

MkDocs erzeugt die [Sitemap](https://unger-robotics.github.io/amr-autonomy-lab/sitemap.xml)
aus den Seiten, die fuer die Suche vorgesehen sind. Die
[Vorlage](docs/overrides/sitemap.xml) laesst Seiten mit `robots: noindex, nofollow`
aus. Diese bleiben ueber ihre direkte Adresse erreichbar. Am 26.12.2026
umfasst die Dokumentation 35 Seiten, davon 30 in der Sitemap.

[Veroeffentlichung und Search Console pruefen](docs/seo-setup-checklist.md) ·
[Weiterleitungen fuer alte Lesezeichen](https://github.com/unger-robotics/unger-robotics.github.io)

## Lizenz

Copyright (c) 2025-2026 Jan Unger

Eigener Programmcode steht unter [MIT](LICENSE-MIT). Für eigene Lehrtexte und Abbildungen gilt zusätzlich [CC BY 4.0](LICENSE-CC-BY-4.0). Bisherige MIT-Freigaben bleiben erhalten. Fremdmodelle und persönliche Kennzeichen sind ausgenommen.

Die Schriften [Roboto](docs/assets/vendor/roboto/LICENSE.txt) und
[Roboto Mono](docs/assets/vendor/roboto-mono/LICENSE.txt) stehen unter der
SIL Open Font License 1.1.

[Geltungsbereiche und Ausnahmen](LIZENZ.md) · [Nutzungsrechte](docs/nutzungsrechte.md) · [Drittlizenzen und KI-Mitwirkung](DRITTLIZENZEN.md)
