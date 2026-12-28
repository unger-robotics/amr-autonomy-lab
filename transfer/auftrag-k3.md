# Auftrag K3 – Sensor-ECU ueber CAN, Lastvergleich am MCP2515, Arbiter, BA-05

| Feld | Inhalt |
| --- | --- |
| Dokumenttyp | Claude-Code-Auftrag und Ablauf fuer Ausbaupaket K3 (Phasenplan v2.11, Abschnitt 4) |
| Version | 1.4 (Standprüfung und Fahrversuche getrennt. K3 bleibt zurückgestellt.) |
| Datum | 2026-12-28 |
| Eingangsbedingung | G0 erfuellt: Tag k2-dbc-v1, T-09 65/65, P-CAN2 Teil A (Fall 1). Nachtraege aus der K2-Abnahme (0x131-Offset, C-Compile-Test, NFA-Abgleich) erledigt oder in Phase 0 enthalten |
| Ausgangsbedingung | IT-10, IT-18, IT-09 (erweitert) bestanden; P-CAN2 Teil B mit dem G1-Kriterium zu NFA-19 erfuellt; BA-04 geklaert; BA-05 Ursache benannt und behoben; Tag k3-sensor-can-v1 |

## 1 Reihenfolge — wer macht was

[D-01](../docs/plan/phasenplan-v2.md#d01) bestätigt den MCP2515. Nach Wiederaufnahme von K3 den [AP08-Ablauf](../validation/AP08/README.md) verwenden. Der Messvergleich erfordert A1 und A2 am selben Stand. Der unten dokumentierte Entwicklungsauftrag für die spätere Integration ist keine Freigabe zum Start, zum Flashen oder zur Fahrt.

**Standprüfung BA-04 (T-05)** bedeutet zehn Minuten mit Bodenkontakt ohne Fahrt. **J5** bezeichnet ausschließlich die [Fahrversuche unter Jazzy](../docs/plan/arbeitspaket-jazzy-migration.md). Die Standprüfung gibt keine Fahrt frei.

## 2 Jans Schritte im Detail

| Prüfung | Schritt | Nachweis |
| --- | --- | --- |
| CAN-Aufbau | SBC-CAN01 mit MCP2515, Treiber, Overlay, 1 Mbit/s, Abtastpunkt und übrige Bitzeit am Pi dokumentieren. Konfiguration beibehalten. | P-CAN2-B |
| Versorgung | V4 und Aufbau einschließlich Versorgung und Leitungen dokumentieren | P-CAN2-A, P-CAN2-B |
| Lastvergleich | [Lastvergleich](messen_freigabe_k3.md) A1 und A2 je 600 s, 4.3.0/3.4.1 am MCP2515. Alle periodischen Kennungen auswerten. | P-CAN2-B, AP08 |
| BA-05 | BA-05 Diagnoseleiter mit aktiver Objekterkennung: (1) `ros2 topic hz /servo_cmd`; (2) `ros2 topic hz /imu` parallel zu `candump can0,1F0:7FF`; (3) `top -H` je Thread fuer hailo_runner, micro_ros_agent, dashboard_bridge + Rate des Deadman-Topics | Drei Messwerte an Claude Code (Phase 4) |
| BA-04 (T-05) | Standprüfung mit Bodenkontakt, 600 s ohne Bewegungsvorgabe und ohne positiven `/cliff`-Wert. Zustandswechsel ohne Kontakt getrennt prüfen. | [Standprotokoll](../validation/AP08/pruefprotokoll.md) |
| Freigabe | Freigabe Sensor-Flash erst nach dem Lastvergleich (Teil B liegt vor) | — |
| Wiederholung | Nach dem Flash: T-01 (Failsafe, SIA-04), T-07 (Kantenstopp auf dem Pi 5, SIA-01 < 50 ms) und IT-08 (CAN-Direktpfad, SIA-03 < 20 ms) wiederholen — das ist ein geaenderter Sicherheitspfad, kein Doku-Update | Testprotokolle |
| Sendeplan | Nur bei späterer Änderung des Sendeplans beide Profile mit dem neuen Stand wiederholen. K2b enthält bereits die Offsets. | P-CAN2-C |

## 3 Entwicklungsauftrag K3

Vor der Wiederaufnahme die [Sitzungsüberwachung aus AP01](../docs/plan/bericht-ap01.md), die [Vorrangregel D-10 aus AP02](../docs/plan/bericht-ap02.md#d10) und die [passive CAN-Brücke aus AP07](../docs/plan/bericht-ap07.md) am tatsächlichen Stand prüfen. Die folgenden Phasen beschreiben den geplanten Ausbau.

```
Implementiere ausschliesslich Ausbaupaket K3 gemaess Phasenplan v2.11 (Abschnitt 4,
Paket K3, G1) und Auftrag K3 (transfer/auftrag-k3.md). K1 (signalbedarf.md,
Anforderungsliste L1 Abschnitt 13) hat Vorrang vor Vorschlaegen dieses Auftrags;
jede Abweichung im Bericht markieren.

Ziel:
Die Sensor- und Sicherheitsbasis (SENSOR_ECU) erreicht den Pi 5 parallel zum
micro-ROS-Pfad ueber CAN, dekodiert ueber amr_vehicle.dbc; genau eine wirksame
Kommandoquelle fuer den Fahrkern (Arbiter); Heartbeat-Ueberwachung am Pi;
Sensor-Firmware nutzt die generierten Pack-Funktionen und die Sendeoffsets der
DBC; BA-05 behoben; Testfaelle IT-10, IT-18, IT-09 (erweitert) und die
Protokollvorlagen P-CAN2 Teil B/C.

Arbeite in fuenf Phasen. Phase 0 ist read-only und endet mit einem Bericht
und STOPP — keine Aenderung vor meiner Freigabe.

Phase 0 – Bestandsaufnahme (nur lesen, nichts aendern):
 a) Fahrkern-Firmware: Handler fuer 0x120 und 0x141 in twai_can.hpp / control-
    Task lesen. Frage: Reagiert der Fahrkern auf die ANWESENHEIT von 0x141
    oder auf den WERT (shutdown == 1)? Was passiert bei 0x141 mit Wert 0?
    -> Entscheidet, ob S-02 (0x141 zyklisch 1000 ms) in K3 umsetzbar ist
       oder nach K4 (Fahrkern-Firmware) verschoben wird.
 b) Sensor-Firmware: Welcher Task sendet welchen CAN-Frame, mit welcher
    Zeitbasis (Timer, vTaskDelayUntil, Core)? Wo laesst sich
    GenMsgStartDelayTime je Frame umsetzen, ohne die Messtakte (IMU 50 Hz,
    Cliff 20 Hz) zu aendern? Sendelogik 0x141 heute.
 c) Pi: can_bridge_node.py — was liest und sendet er heute (Frames, Topics,
    Rate), sendet der Pi bereits 0x150? Docker: Netzmodus (host?), Zugriff
    auf can0, Capabilities (CAP_SYS_NICE fuer nice/chrt?). Vorschlag: Gateway
    im Container mit cap_add SYS_NICE, oder auf dem Host wie
    host_hailo_runner — mit Begruendung.
 d) Bedien- und Leitstandsebene: Name und Erzeugungsort des Deadman-/
    Heartbeat-Topics (Browser oder dashboard_bridge?), Rate, Executor-Typ
    der Bridge (Single/MultiThreaded), synchrone Aufrufe (Gemini, MJPEG) im
    selben Callback-Pfad wie /servo_cmd und Heartbeat?
 e) twist_mux: im Image vorhanden (ros-jazzy-twist-mux)? Tatsaechliche Publisher
    auf /cmd_vel mit Knotennamen erfassen (IT-18).
 f) Semantik der Pi-Frames aus L1 13.1/13.3 und der DBC: 0x160
    VCU_EMERGENCY_STOP (rastend? Freigabe wie?), 0x170 VCU_HEARTBEAT,
    alive_counter in 0x400. Formuliere eine Vorrangregel als Vorschlag
    (siehe Wichtig, Punkt 4) — nur Text, keine Firmware.
 g) Generierten C-Code amr_vehicle.c einmal mit Host-gcc uebersetzen und
    die pack()-Funktionen der 13 Bestandsframes gegen die Bytefolgen aus
    der K2-Auswertung 3.1 pruefen (falls in K2-Nachtrag nicht schon
    geschehen). Ergebnis berichten.
 -> Bericht a–g, dann STOPP.

Phase 1 – vehicle_can_gateway (Pi, ROS 2 Jazzy, Python):
 - can_bridge_node.py zu vehicle_can_gateway weiterentwickeln: DBC ueber
   cantools laden (cantools ins Docker-Image), alle SENSOR_ECU-Frames
   (0x110, 0x120, 0x130, 0x131, 0x140, 0x141, 0x1F0) dekodieren und auf
   den vorhandenen Topics unter /can/ veroeffentlichen — PARALLEL zu den micro-ROS-
   Topics, nichts ersetzen, nichts umbenennen.
 - Heartbeat-Ueberwachung 0x1F0 und 0x2F0: Zustand ECU_OK / ECU_LOST nach
   <= 3 ausgebliebenen Zyklen (SIA-18), als Topic /can/ecu_state und im
   Diagnose-Topic /can/health (SA-15, mindestens 1 Hz, Busfehlerzustand
   und Frame-Alter je ID). Quelle der Fehlerzaehler am Pi belegen.
 - Eigener Prozess mit erhoehter Prioritaet (nice -10; SCHED_FIFO nur wenn
   Phase 0c es erlaubt). RX-Zeitstempel am Pi mit Zeitbasis und Unsicherheit ausweisen.
   Der SPI-Empfang belegt keinen Sendezeitpunkt auf dem Bus.
 - Der Gateway SENDET in K3 nichts Neues. 0x150 nur, wenn der Bestand es
   heute schon sendet (Phase 0c). 0x160/0x170/0x400/0x410 bleiben aus (K4).
 - IT-10 can_shadow_test: je Signal Wert CAN vs. micro-ROS und
   Zeitversatz; Abnahme NFA-16 (float32 gleich, sonst <= 1 Quantisierungs-
   stufe) und NFA-20 (Median <= 25 ms, 95-Prozent-Quantil <= 60 ms);
   10-min-Lauf, Markdown-Bericht.

Phase 2 – Sensor-Firmware (einziger Flash in K3; erst nach meiner Freigabe,
          wenn P-CAN2 Teil B vorliegt):
 - Frames mit den generierten Pack-Funktionen aus amr_vehicle.h bauen,
   memcpy-Layouts ersetzen. Bytegleichheit gegen die 13 Vektoren als
   Host-Test (Phase 0g) — ohne diesen Test kein Flash.
 - Sendeoffsets nach DBC (GenMsgStartDelayTime) umsetzen, Messtakte
   unveraendert. 0x130/0x131 im selben Tick (Offset 0/0), falls die DBC das
   nach dem K2-Nachtrag so fuehrt.
 - S-02 (0x141 zyklisch 1000 ms) NUR, wenn Phase 0a ergibt: Fahrkern prueft
   den Wert. Sonst S-02 -> K4, im Bericht markieren, DBC-Attribut bleibt.
 - Kein Empfang neuer Frames (0x160, 0x170, 0x410) — K4/K5.
 - Versionsstring config_sensors.h hochziehen, CHANGELOG.
 - Testskripte fuer T-01, T-07 und IT-08 (Failsafe, Kantenstopp,
   CAN-Direktpfad) unveraendert lauffaehig; ich messe nach dem Flash.

Phase 3 – Vorrang der Kommandoquellen (BA-03, SIA-15):
 - Prioritaeten: Sicherheitslogik (Cliff/LiDAR-Stop) > Joystick > Nav2 >
   automatisiert (Platzhalter-Topic fuer K7). Einziger Publisher auf dem
   Topic Richtung Fahrkern bleibt die Sicherheitslogik (SIA-15); ein
   Arbiter fuer die uebrigen Quellen, zum Beispiel twist_mux, sitzt vor
   ihrem Eingang. Launch und Doku anpassen. Sicherheitslogik darf nie
   ueberstimmt werden.
 - IT-18 cmd_source_test: Anzahl Publisher == 1; Vorrangtest 100/100
   (Sicherheitslogik gegen Joystick und Nav2); Markdown-Bericht.

Phase 4 – BA-05 (erst nach meinen drei Messwerten aus der Diagnoseleiter):
 - Fix je Befund: blockierender Callback -> eigener Thread/Async,
   MultiThreadedExecutor; Scheduling -> nice/chrt fuer Agents und Bridge,
   taskset fuer hailo_runner, MJPEG-Drossel bei aktiver Detektion.
 - FA-13 nur durch Lebenszeichen oder Fahrbefehle der steuernden Sitzung
   erneuern. Ein Gateway-Heartbeat gemaess SIA-20 darf einen abgebrochenen
   Client-Kontakt weder ersetzen noch verdecken.
 - IT-09 um Lastprofil A2 erweitern (NFA-21): Latenz < 300 ms, Deadman
   >= 5 Hz ohne Luecke > 500 ms, /servo_cmd 10/10 Hz ueber 10 min bei
   aktiver Objekterkennung.

Phase 5 – Protokolle, Doku, Abgleich:
 - P-CAN2 Teil B auf dem MCP2515. A1 und A2 je ID auswerten.
   Frühere Messungen und später geänderte Firmware getrennt ausweisen.
 - Phasenplan: D-10 mit IT-18 pruefen. Phase 0f getrennt dokumentieren. D-05
   (v2.5) und der Abgleich der Kennungen mit L1 (D-06, v2.6) sind erledigt.
 - Signalkatalog: Einleitungssatz "Bereiche sind Prioritaetsklassen, nicht
   Sender" (0x150/0x160/0x170 sind PI_VCU-Frames im 0x1xx-Bereich).
 - communication.md nicht umschreiben (K6) — nur Hinweis "K3: Sensorpfad
   parallel ueber CAN".
 - Build/Lint/Tests: pytest, pre-commit, mkdocs --strict, pio run fuer die
   Sensor-Firmware; bei Fehlern stoppen.

Wichtig:
 - Fahrkern-Firmware NICHT aendern (K4). Keine Fahrbefehle ueber CAN.
   micro-ROS/USB unveraendert. Keine Fahrbewegung durch Claude Code.
 - Reihenfolge: P-CAN2 Teil B laeuft mit Baseline-Firmware; Phase 2 erst
   nach meiner Freigabe.
 - Punkt 4 (drei Lebenszeichen vom Pi): alive_counter in 0x400 (50 Hz),
   0x170 (10 Hz), 0x160 (10 Hz). In K3 nur die Vorrangregel als Text
   vorschlagen. Leitgedanke: im Modus CAN_PRIMARY ist der alive_counter
   in 0x400 die Wahrheit fuer den Fahrkern; 0x170 fuer die Sensor-ECU;
   0x160 rastend, Freigabe ueber operating_mode. Alle drei werden im
   Gateway-Prozess erzeugt, nie in der Bedien- und Leitstandsebene (SIA-20).
 - Punkt 5 (S-02, 0x141 zyklisch): aendert den Notstopppfad. Nur mit
   Wertpruefung im Fahrkern; danach T-01, T-07 und IT-08 pflichtig
   (SIA-04, SIA-01 < 50 ms, SIA-03 < 20 ms). Im Zweifel nach K4 verschieben.
 - Punkt 6 (t_timeout 300 ms, L1 13.3): in K3 nicht anfassen. Der Shadow
   Mode in K4 liefert die Ankunftsluecken von 0x400; erst dann D-05 mit
   Daten nachschaerfen.
 - Keine Anforderungs-IDs erfinden; bei Konflikt Phasenplan vs. L1 gilt L1,
   Konflikt im Bericht nennen.
 - Generierte Dateien nicht handeditieren. Stilregeln: keine UTF-8-Umlaute
   in Markdown, Terminologie-Norm.

Zeige vor jedem Commit:
 1. Phase-0-Bericht a–g (vor allem anderen),
 2. Aenderungen je Datei mit Bezug auf Phase und Anforderung,
 3. Ergebnisse IT-10, IT-18, IT-09 (erweitert), T-09 (unveraendert gruen),
 4. Firmware-Diff der Sensorbasis mit Bytegleichheitstest,
 5. Liste der Abweichungen von diesem Auftrag und von K1,
 6. geplanten Commit und Tag k3-sensor-can-v1.
Noch nicht committen. Nicht flashen ohne Freigabe.
```

## 4 Abnahme K3 (Ausgang G1-Teil)

| Nachweis | Kriterium | Quelle |
| --- | --- | --- |
| P-CAN2 Teil B | je periodischer ID < 0,1 % in A1 und A2 sowie jeweils Δrx_over_errors = Δbus_error = 0 | G1 (NFA-19) |
| IT-10 | float32 gleich, sonst <= 1 Quantisierungsstufe; Zeitversatz Median <= 25 ms, 95-Prozent-Quantil <= 60 ms; alle sieben Sensorframes | NFA-16, NFA-20 |
| IT-18 | 1 Publisher; Vorrang 100/100 | SIA-15 |
| IT-09 erweitert | FA-13-Schwellwerte unter Lastprofil A2 | NFA-21 |
| T-05 | 0 Cliff-Fehlalarme in 10 min mit Bodenkontakt | BA-04 |
| T-01, T-07, IT-08 | Failsafe, Kantenstopp und CAN-Direktpfad nach Sensor-Flash unveraendert | SIA-04, SIA-01, SIA-03 |
| Bericht | S-02-Entscheidung, D-10 aus AP02 und CAN-Regel aus Phase 0f getrennt bewerten, NFA-Abgleich | D-06, Punkt 4/5 |

G1 ist bestanden, wenn NFA-19 mit < 0,1 % ueber 10 min und NFA-21 erfuellt sind. Für K4 muss zusätzlich K3 abgeschlossen sein.

---

Ohne Zwiebel-/Bloch-/Nguyen-Kim-Modul erstellt (Minimal-Set: Ehrlichkeit + Quellen-Traceability).
