---
title: Navigation (Nav2)
description: Nav2-Stack, Cliff-Safety-Multiplexer und Betriebsmodi.
---

# Navigation (Nav2)

## Nav2-Stack

Der Nav2-Stack (`use_nav:=True`) stellt autonome Zielnavigation bereit:

- **Controller:** Regulated Pure Pursuit (RPP), 20 Hz, desired_linear_vel: 0.15 m/s (Projektwert; Nav2-Default: 0.5 m/s)
- **Planer:** NavFn (Dijkstra), 10 Hz
- **Costmap:** 2D, 0.05 m Aufloesung
- **Haltezeit:** Faellt der Controller aus, wiederholt der `velocity_smoother` den letzten Fahrbefehl hoechstens 0,4 s lang und bremst dann (`velocity_timeout`, Projektwert; Nav2-Default: 1,0 s)
- **Wartezeit des Navigators:** 1000 ms auf die Bestaetigung eines Auftrags (`default_server_timeout`, Projektwert; Nav2-Default: 20 ms)
- **Konfiguration:** `config/nav2_params.yaml`

Zielpunkte koennen ueber RViz2 (`2D Nav Goal`), per Kartenklick in der Benutzeroberflaeche oder programmatisch gesetzt werden.

## Cliff-Safety-Multiplexer

Der `cliff_safety_node` (`use_cliff_safety:=True`) multiplext alle Fahrbefehle:

```
Nav2 velocity_smoother ──→ /nav_cmd_vel ──→ cliff_safety_node ──→ /cmd_vel
Dashboard Joystick ──→ /dashboard_cmd_vel ──→ cliff_safety_node ──→ /cmd_vel
Sensor-Knoten ──→ /cliff ──→ cliff_safety_node (blockiert bei true)
Sensor-Knoten ──→ /range/front ──→ cliff_safety_node (Stopp < 100 mm)
```

### Blockierungslogik

- **Cliff** (`/cliff` = true): Blockiert alle Fahrbefehle, sendet Null-Twist (20 Hz)
- **Ultraschall** (< 100 mm): Blockiert Vorwaertsfahrt, Freigabe erst > 140 mm (Hysterese)
- **Veraltete Sensorwerte** (`/cliff` oder `/range/front` aelter als 0,5 s oder nie empfangen): Blockiert Vorwaertsfahrt, Rueckwaerts und Drehung bleiben frei
- **Kein aktives Navigationsziel:** Sperrt Fahrbefehle aus Nav2. Sie gelten nur, solange `navigate_to_pose` oder `navigate_through_poses` ein Ziel verfolgt. Endet das Ziel waehrend der Fahrt, folgt sofort ein Null-Twist. `/dashboard_cmd_vel` ist nicht betroffen
- **Navigator ausgefallen:** Sperrt Fahrbefehle aus Nav2 und sendet einen Null-Twist, wenn die laufende Rueckmeldung zum Ziel laenger als 0,5 s ausbleibt. `/dashboard_cmd_vel` ist nicht betroffen
- **Not-Halt** (`/emergency_stop` = true): Blockiert alle Fahrbefehle, sendet Null-Twist (20 Hz)
- **Audio-Alarm:** `cliff_alarm` einmalig je Kante

### Vorrang und Rueckgabe an Nav2

Ab dem ersten manuellen Befehl auf `/dashboard_cmd_vel` ist die Navigation gesperrt. Das gilt auch bei Loslassen, Totmannstopp und Verbindungsabbruch. Ein bestehendes Ziel kann aktiv bleiben. Ein neuer Kartenklick allein gibt die Steuerung nicht zurueck.

1. Joystick loslassen und den manuellen Nullbefehl abwarten. Vor der Rueckgabe das aktive Ziel kontrollieren. Die Freigabe prueft den Sollwert. Sie misst keinen mechanischen Stillstand.
2. Beide Sensoren muessen aktuell und die Sperren aufgehoben sein. Das Ziel muss angenommen oder in Ausfuehrung sein. Die Rueckmeldung muss zur Aktion und Ziel-ID passen und darf hoechstens 0,5 s alt sein. Ein Ziel im Abbruch ist gesperrt.
3. Die ausdrueckliche Rueckgabe erfolgt ueber den ROS-Dienst `/cliff_safety_node/release_to_nav` vom Typ `std_srvs/srv/Trigger`. Bei `success=false` bleibt die Sperre bestehen. Der Dienst speichert keine spaetere Freigabe.
4. Bei `success=true` kann Nav2 mit dem naechsten neuen Reglerbefehl auf `/cmd_vel_nav` und einer danach erzeugten Ausgabe auf `/nav_cmd_vel` wieder anfahren. Das gilt auch bei einem bereits bestehenden Ziel. Alte Nachrichten und eine alleinige Wiederholung des Glaetters reichen nicht.

Nach Aufhebung von Kante oder Notstopp sind ebenfalls neue Befehle erforderlich. Der naechste manuelle Befehl einschliesslich einer erneuten Totmann-Null uebernimmt wieder. Der Dienst ist eine ROS-Schnittstelle. Im Dashboard gibt es dafuer keinen eigenen Schalter.

### Remapping

- `dashboard_bridge`: `/cmd_vel` → `/dashboard_cmd_vel` (bei `use_cliff_safety:=True`)
- Nav2: publiziert auf `/nav_cmd_vel`
- Ohne Cliff-Safety ist nur ein getrennter Einzelversuch mit Dashboard oder Nav2 moeglich. Der gemeinsame Start wird abgewiesen.

## Betriebsmodi

**J5 ist noch nicht freigegeben.** Die Standprüfung BA-04 über 600 Sekunden mit Bodenkontakt steht aus. Keine Fahrbefehle oder Navigationsziele senden.

### Navigation braucht SLAM

Die Karte (`/map`) und die Transformation `map` → `odom` liefert nur `slam_toolbox`. Fuer Zielanfahrten muss `use_slam` deshalb eingeschaltet bleiben (Standard).

### Mit Benutzeroberflaeche

Für Ziele per Kartenklick die Bridge einschalten und [Vite](../dashboard.md#10-build-und-entwicklung) separat starten. Für RViz2 bei eingerichtetem X11 `use_rviz:=True` setzen. Waehrend der Navigation zeigt ein Overlay den Status und die verbleibende Distanz:

```bash
./run.sh ros2 launch my_bot full_stack.launch.py use_dashboard:=True
```

### Direkter Einzelversuch ohne Sicherheitslogik

Im integrierten Betrieb den Joystick verwenden. Den Direktaufruf nur als getrennten Prüfstandsversuch aufgebockt mit freien Rädern und ohne andere Sender auf `/cmd_vel` ausführen. Er ist vom integrierten Nachweis ausgeschlossen.

```bash
./run.sh exec ros2 topic pub /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.1}, angular: {z: 0.0}}" --rate 10
```

Dieser Befehl geht direkt an den Drive-Knoten und umgeht den `cliff_safety_node`. Nur die Stopps in der Firmware wirken noch, der Ultraschall-Stopp nicht. Die Firmware sperrt ab 500 ms ohne neuen Fahrbefehl. Den Stillstand separat prüfen.
