---
description: >-
  Open-Source AMR-Plattform mit ESP32-S3 (FreeRTOS + micro-ROS) und
  Raspberry Pi 5 (ROS 2 Jazzy). Projektarbeit nach VDI 2206.
  Lernplattform fuer autonomes Fahren (Kfz).
---

# AMR-Plattform – Autonomer Mobiler Roboter

Die **AMR-Plattform** (Autonomous Mobile Robot) ist ein offenes Robotik-Projekt,
das im Rahmen einer Projektarbeit entsteht.
Die Plattform dient als **Lernplattform fuer autonomes Fahren (Kfz)** und
die Entwicklung folgt dem **VDI-2206-V-Modell** fuer mechatronische Systeme.

<figure id="amr">
  <div class="amr-model">
    <img src="assets/amr-schema.svg" width="700" height="566" alt="AMR mit drei Chassisebenen, LiDAR, Schwenkkamera und Sensoren an der Front">
    <canvas hidden width="700" height="566" tabindex="0" role="slider" aria-label="Ansicht des mobilen Roboters drehen" aria-valuemin="0" aria-valuemax="359" aria-valuenow="0" aria-describedby="amr-hilfe"></canvas>
  </div>
  <div class="amr-controls" hidden>
    <span id="amr-hilfe">Zum Drehen ziehen<span class="sr"> oder die Pfeiltasten verwenden. Pos1 zeigt die Ausgangsansicht.</span></span>
    <div class="amr-buttons">
      <button type="button" data-turn="-15" aria-label="15 Grad nach links drehen" title="Nach links drehen"><svg viewBox="0 0 20 20" aria-hidden="true"><path d="M12 4 6 10l6 6"/></svg></button>
      <button type="button" data-turn="0" title="Ansicht zurücksetzen"><svg viewBox="0 0 20 20" aria-hidden="true"><path d="M3 3v5h5M3 8a7 7 0 1 1 1 6"/></svg><span>0°</span><span class="sr"> · Ausgangsansicht wiederherstellen</span></button>
      <button type="button" data-turn="15" aria-label="15 Grad nach rechts drehen" title="Nach rechts drehen"><svg viewBox="0 0 20 20" aria-hidden="true"><path d="m8 4 6 6-6 6"/></svg></button>
    </div>
  </div>
  <template id="amr-bedienfeld">
    <div class="kamera-kopf">
      <span><strong>Kamera</strong> <span>aus Sicht des Roboters</span></span>
      <button type="button" class="kamera-hilfe" aria-expanded="false" aria-controls="kamera-tipps" aria-label="Hilfe zur Kamerasteuerung">Hilfe</button>
    </div>
    <p id="kamera-tipps" hidden>Tippe auf eine Richtung oder ziehe am Objektiv. Wähle 1° für kleine Schritte. Am Steuerkreuz funktionieren auch die Pfeiltasten. Mit Umschalt bewegst du die Kamera um 1°, mit Pos1 zentrierst du sie. Überspringt Tab die Tasten am Mac, drücke die Wahltaste und Tab zusammen. Nur das Modell bewegt sich.</p>
    <div class="kamera-kreuz" role="group" aria-label="Kamera bewegen" aria-describedby="kamera-tasten"></div>
    <div class="kamera-werte">
      <span class="kamera-wert">Schwenken </span>
      <span class="kamera-wert">Neigen </span>
      <div class="kamera-schritt" role="radiogroup" aria-labelledby="kamera-schritt-label">
        <span id="kamera-schritt-label">Schrittweite</span>
        <label><input type="radio" name="kamera-schritt" value="5" checked><span>5°</span></label>
        <label><input type="radio" name="kamera-schritt" value="1"><span>1°</span></label>
      </div>
    </div>
    <span id="kamera-tasten" class="sr">Pfeiltasten bewegen die Kamera. Umschalt und Pfeiltaste für ein Grad. Pos1 zentriert beide Achsen.</span>
    <span class="sr kamera-status" role="status" aria-atomic="true"></span>
  </template>
  <figcaption><a href="https://www.messlabor.cloud/">Zum Messlabor ↗</a></figcaption>
</figure>

Ziehe am Chassis, um den AMR zu drehen. Mit **LiDAR** startest oder pausierst du die Zeitlupe.
Du kannst den Sensorkopf auch selbst drehen.

**Kamera** · Ziehe am Objektiv oder wähle am Steuerkreuz eine Richtung aus Sicht des Roboters.
Die Schrittweite beträgt wahlweise 5° oder 1°. **Zentrieren** stellt beide Achsen auf 90°.
Mit Fokus auf dem Steuerkreuz funktionieren auch die Pfeiltasten. Halte die Umschalttaste für 1° gedrückt.
Du bewegst nur das Modell.

Die [Firmware](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/amr/mcu_firmware/sensor_node/include/config_sensors.h)
erlaubt 60° rechts bis 120° links und 85° unten bis 120° oben. Kabel und Halterungen sind im Modell vereinfacht.

<div id="werkstattfotos"></div>

## Projektfotos

Der AMR am 30.12.2026. Rechts und links beziehen sich auf die Fahrtrichtung. Wähle ein Bild für die große Ansicht.

<div class="amr-werkstatt">
  <a href="assets/werkstatt/seitenansicht.png"><img src="assets/werkstatt/seitenansicht.png" width="1280" height="960" loading="lazy" decoding="async" alt="Rechte Seite des AMR mit blauem Antriebsrad, Kamerabügel und grün leuchtendem Kantensensor">Rechts</a>
  <a href="assets/werkstatt/links.png"><img src="assets/werkstatt/links.png" width="1280" height="960" loading="lazy" decoding="async" alt="Linke Seite des AMR mit Schwenkservo, drei Chassisebenen und Stromanschluss">Links</a>
  <a href="assets/werkstatt/frontansicht.png"><img src="assets/werkstatt/frontansicht.png" width="1280" height="960" loading="lazy" decoding="async" alt="Kamera über den beiden Ultraschallkapseln und grüner Lichtschein auf dem Boden">Front</a>
  <a href="assets/werkstatt/heckansicht.png"><img src="assets/werkstatt/heckansicht.png" width="1280" height="960" loading="lazy" decoding="async" alt="Heck mit beiden Antriebsrädern, Motoren und den Leitungen unter dem LiDAR">Heck</a>
  <a href="assets/werkstatt/draufsicht.png"><img src="assets/werkstatt/draufsicht.png" width="1280" height="960" loading="lazy" decoding="async" alt="Draufsicht mit LiDAR und dem Verlauf des Flachbandkabels bis zum Objektiv">Draufsicht</a>
</div>

[Projektfotos auf GitHub](https://github.com/unger-robotics/amr-autonomy-lab#projektfotos) ·
[AMR im Messlabor drehen](https://www.messlabor.cloud/#amr)

## Vom Foto zum Schaubild

- **Front** · Unter der Kamera sitzen die Ultraschallkapseln. Der Sensor-Knoten meldet eine [erkannte Kante](architecture/communication.md#datenfluss-ende-zu-ende-cliff-erkennung) über CAN und micro-ROS.
- **Seiten und Heck** · Die Antriebsräder gehören zum [Regelkreis des Fahrkerns](firmware/sensors-actuators.md#pid-regelung-50-hz-core-1).
- **Draufsicht** · Der [TF-Baum](architecture/system-overview.md#tf-baum) zeigt, wo LiDAR und Kamera relativ zum Fahrzeug sitzen.

Ein Klick auf ein Schaubild öffnet die SVG-Datei. [Alle Schaubilder auf GitHub](https://github.com/unger-robotics/amr-autonomy-lab/tree/main/docs/assets/diagramme) lassen sich mit einem Vektoreditor bearbeiten. Die Beschriftungen sind als Text gespeichert.

## Projektziel

Das Projekt untersucht das **autonome Fahren im Raum** nach Winner (2024).
Ein Kleinladungstraeger
(KLT) dient als Beispiel aus der industriellen Intralogistik. Mit einer
Station ohne Ladefunktion wird das Andocken wie bei einem Saugroboter
untersucht. Die [Anforderungsliste](anforderungsliste-L1.md) beschreibt
die Messgroessen und den jeweiligen Nachweisstand.

## Konstruktion und Planung

- [FreeCAD-Testmodell und Blender-Szene](https://github.com/unger-robotics/amr-autonomy-lab/tree/main/hardware/konstruktion/AMR-FreeCAD) und [drei A3-Zeichnungen (PDF)](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/hardware/konstruktion/AMR-FreeCAD/ableitung/zeichnung/AMR_Zeichnung_A3.pdf). Lochpositionen und Zuschnitt sind vorläufig. Die [Konstruktion](https://github.com/unger-robotics/amr-autonomy-lab#konstruktion) hat noch keine Fertigungsfreigabe.
- [Fahrsimulation im Browser](https://www.messlabor.cloud/amr-simulation.html) mit sechs Fahrfällen ohne Verbindung zum Fahrzeug.
- [Projektübersicht auf GitHub](https://github.com/unger-robotics/amr-autonomy-lab/blob/main/docs/plan/projektuebersicht.md) mit Anforderungen, Phasen und nächsten Schritten.

## Zwei-Ebenen-Architektur

Das System besteht aus zwei Rechenebenen, die ueber micro-ROS kommunizieren:

| Ebene | Hardware | Aufgabe | Software |
|-------|----------|---------|----------|
| **Echtzeit** | Zwei Seeed XIAO ESP32-S3 | Motorsteuerung, Sensorik, Cliff-Detection | FreeRTOS + micro-ROS (C/C++) |
| **High-Level** | Raspberry Pi 5 (8 GB) | Navigation, SLAM, Planung | ROS 2 Jazzy (Python/C++) |

## Kerndaten

[![AMR von vorn, von der Seite und von oben. Vorn sitzen Kamera, Ultraschall und Kantensensor. Der LiDAR sitzt ueber den Elektronikplatinen.](assets/og-image.png)](https://github.com/unger-robotics/amr-autonomy-lab#projektfotos)

- **Antrieb:** Differentialantrieb mit JGA25-370-Motoren (Uebersetzung 1:34)
- **Sensorik:** RPLIDAR A1 (360 Grad LiDAR), MPU-6050 (IMU), HC-SR04 (Ultraschall), IR-Cliff-Sensor
- **KI-Beschleuniger:** Hailo-8L (13 TOPS)
- **Kamera:** Pan/Tilt mit TowerPro MG996R Servos (11 kg cm @ 6 V)
- **Versorgung im Labor** über Labornetzteil mit langen Leitungen oder wechselweise 3S-Akku. Die Hauptsicherung am Akku hat **10 A** (SIA-10). Der INA260 misst Strom und Spannung. [Aufbau und Grenzen der Anzeige](reference/hardware-software.md)

## Stand der Validierung

**Stand 30.12.2026** · K0 bis K2 sind abgeschlossen. Laut [L1 1.18](anforderungsliste-L1.md) sind **32 von 91 Anforderungen** erfüllt, darunter **27 von 70 MUSS**. FA-14 ist wieder offen. Im [Dashboard](dashboard.md) fehlt der Validierungstab mit fünf Phase-5-Ergebnissen.

[AP00 bis AP11](validation.md#gesamtpruefung) wurden zusammen geprüft. Für [AP08](validation.md#ap08) sind Stillstand, Befehlsvorrang, Messdatenformate und Versionsabgleich am Mac geprüft. Für [AP09](validation.md#ap09) bis [AP11](validation.md#ap11) sind die drei weiteren Gegenproben lokal abgesichert. Der MCP2515 bleibt verbaut.

In [Schritt 4](validation.md#ap08) wurden der Bestand erfasst und der Kantensensor auf dem Bock beobachtet. Die **Standprüfung BA-04 (T-05)** über zehn Minuten mit Bodenkontakt steht aus. **J5** bezeichnet die Fahrversuche unter Jazzy. Ihre Freigabe steht aus.

## Schnellstart

```bash
# Repository klonen
git clone https://github.com/unger-robotics/amr-autonomy-lab.git
cd amr-autonomy-lab

# Dokumentation lokal bauen (erfordert Python 3.10+)
pip install mkdocs-material mkdocs-minify-plugin pymdown-extensions
mkdocs serve
```

Die Dokumentation ist dann unter `http://127.0.0.1:8000` erreichbar.

## Projektstruktur

[![Unter amr liegen Firmware, ROS-Workspace, Docker und Skripte. Dashboard, Hardware, Tests und Dokumentation sind eigene Ordner.](assets/diagramme/projektstruktur.svg)](assets/diagramme/projektstruktur.svg "SVG in voller Größe öffnen")

Die Grafik zeigt die wichtigsten Verzeichnisse. Im [Repository](https://github.com/unger-robotics/amr-autonomy-lab) lassen sich die Dateien direkt öffnen.

## Weiterfuehrende Seiten

- [Systemuebersicht](architecture/system-overview.md) – Drei-Ebenen-Architektur und Systemdiagramm
- [FreeRTOS-Architektur](firmware/freertos.md) – Dual-Core Task-Verteilung
- [ROS 2 Knoten](ros2/nodes.md) – Topics, TF-Baum und Launch-Parameter
- [Hardware-Stueckliste](getting-started/bom.md) – Alle Komponenten mit Spezifikationen
- [Glossar](reference/glossary.md) – Zentrale Begriffe und Abkuerzungen

## Kontakt

Dieses Projekt ist Teil einer Projektarbeit.

[:fontawesome-brands-github: Repository auf GitHub](https://github.com/unger-robotics/amr-autonomy-lab){ .md-button .md-button--primary }
