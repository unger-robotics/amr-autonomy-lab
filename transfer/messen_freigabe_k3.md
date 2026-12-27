# Messvorbereitung K3

## J3 · P-CAN2 Teil B am SBC-CAN01

Der MCP2515 bleibt im Einsatz. [D-01](../docs/plan/phasenplan-v2.md#d01) ersetzt den früheren Umbauauftrag. K2b ist der Vergleichslauf mit 4.3.0/3.3.0 in A1. Für den aktuellen Aufbau 4.3.0/3.4.1 sowohl A1 als auch A2 mit unverändertem Controller und gleicher Bitzeit aufnehmen.

1. [Aufbau und Messpunkte dokumentieren](../validation/AP08/pruefprotokoll.md). Prüfstand am Labornetzteil mit abgeklemmtem Akku. Keine Fahrt im CAN-Lastvergleich.
2. [Ablauf AP08](../validation/AP08/README.md) für A1 und A2 je 600 s anwenden. Messwerkzeuge bleiben passiv.
3. [P-CAN2-B](../validation/P-CAN2/P-CAN2-B.md) ausfüllen. Je periodischer Kennung < 0,1 % Verlust und keine Zunahme von `rx_over_errors` oder `bus_error` in beiden Profilen. NFA-19 je 120 s zusätzlich ausweisen. G1 braucht auch IT-09 unter Volllast.

Die folgenden Kurzprüfungen grenzen Ursachen ein. Die Topic-Rate am Pi allein belegt den Empfang von 6 000 Sollwerten am zweiten XIAO nicht.

## J4 — BA-05 Diagnoseleiter

Ziel: die Stelle finden, an der der Steuerpfad unter Objekterkennung stirbt. Drei Terminals: zwei im ROS-2-Container (`docker exec -it <container> bash`, `source /opt/ros/$ROS_DISTRO/setup.bash`; nach WP-J ist das `jazzy`, Containername mit `docker ps` nachsehen), eines auf dem Host.

**Vorbereitung:** Topic-Namen einmal nachsehen:

```bash
ros2 topic list | grep -iE 'servo|heart|dead|alive|imu'
```

**Jeder der drei Schritte wird zweimal gemacht**: erst Objekterkennung AUS (Referenz, 2 min), dann AN (3 min). Waehrend jeder Messung den Pan-Slider im Dashboard staendig bewegen, damit `/servo_cmd` durchgehend fliesst.

**Messung 1 — Kommt das Kommando aus der Bridge?**

```bash
ros2 topic hz /servo_cmd --window 20
```

Referenz ≈ 10 Hz. Unter Detektion weiter ≈ 10 Hz → Ursache liegt *hinter* der Bridge (Agent, Seriell, MCU). Rate bricht ein oder stoppt → *vor* der Bridge (Bridge, WebSocket, Browser).
Gegenprobe, wenn es stoppt: `/servo_cmd` mit `ros2 topic pub -r 10 /servo_cmd <Typ> "{...}"` direkt aus dem Container senden. Bewegt sich der Servo jetzt trotz Detektion, ist die Bridge/Browser-Seite schuldig, nicht der Pfad zur MCU.

**Messung 2 — Lebt die micro-ROS-Session, lebt die MCU?**

```bash
ros2 topic hz /imu --window 50 --qos-reliability best_effort     # Container
candump -td can0,130:7FF,1F0:7FF                                 # Host
```

Referenz `/imu` ≈ 30–50 Hz, CAN 0x130 alle 20 ms, 0x1F0 alle 1000 ms. Bricht `/imu` ein, waehrend 0x130 sauber weiterlaeuft → Session gestoert, MCU lebt. Springt der Uptime-Wert in 0x1F0 zurueck → MCU bootet (dann doch Strom oder Watchdog). Dazu die Agent-Ausgabe pruefen: Die micro-ROS-Agents laufen als Launch-Prozesse im ROS-2-Container, nicht als eigener Container; `docker logs` zeigt sie nicht. Den Launch deshalb mit Mitschnitt starten (`./run.sh ros2 launch my_bot full_stack.launch.py ... 2>&1 | tee ~/k3-launch.log`) und danach `grep -aiE 'micro_ros_agent.*(session|timeout|ping)' ~/k3-launch.log` (Zeilen tragen Zeitstempel).

**Messung 3 — Wer frisst die CPU, haelt der Deadman?**

```bash
top -H -d 1            # Host; Taste P sortiert nach CPU; die obersten fuenf Threads notieren
ros2 topic hz /<deadman-topic> --window 20                       # Container, parallel
```

Notieren: Gesamtauslastung (Zeile `%Cpu(s)`, Wert `id`), Threads von `python3` (dashboard_bridge), `micro_ros_agent`, `host_hailo_runner`. Deadman: Soll ≥ 5 Hz; entscheidend ist `max` im hz-Ausgang — ueber 0,5 s heisst SIA-04 hat ausgeloest, dann ist nicht der Servo tot, sondern das Fahrzeug.

**Was du mir schickst — eine Tabelle, zwei Zeilen (Detektion aus / an):**

| /servo_cmd Hz | /imu Hz | 0x130 dt | 0x1F0 Uptime stetig? | Deadman Hz / max-Intervall | %Cpu idle | Top-3-Threads | Agent-Log | Servo reagiert |
|---------------|---------|----------|----------------------|----------------------------|-----------|---------------|-----------|----------------|

Daraus folgt der Fall fuer D-09: (a) `/servo_cmd` bricht ein und der Bridge-Thread steht bei 100 % oder wartet → blockierender Callback; (b) CPU idle nahe 0, `/imu` faellt, `/servo_cmd` wird noch publiziert, Agent-Log meldet Timeouts → Scheduling; (c) `/servo_cmd` fehlt, Bridge-CPU niedrig, Gegenprobe funktioniert → Browser/WebSocket. Danach weiss Claude Code in Phase 4, was es fixt — und nicht vorher.
