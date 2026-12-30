---
title: SLAM
description: SLAM Toolbox Konfiguration fuer Lokalisierung und Kartierung.
---

# SLAM (Lokalisierung und Kartierung)

## SLAM Toolbox

Der AMR nutzt SLAM Toolbox im asynchronen Online-Modus (`use_slam:=True`):

- **Solver:** Ceres (SPARSE_NORMAL_CHOLESKY, Preconditioner: SCHUR_JACOBI; Projektwert, slam_toolbox-Default: JACOBI)
- **Trust-Strategie:** Levenberg-Marquardt
- **Aufloesung:** 0.05 m (Raster)
- **LiDAR-Reichweite:** 0.2–12.0 m (RPLidar A1)
- **Konfiguration:** `config/mapper_params_online_async.yaml`

### Konfigurationsparameter

| Parameter | Wert | Beschreibung |
|-----------|------|-------------|
| `resolution` | 0.05 m | Rasteraufloesung der Karte |
| `max_laser_range` | 12.0 m | Maximale LiDAR-Reichweite |
| `min_laser_range` | 0.2 m | Minimale LiDAR-Reichweite |
| `minimum_travel_distance` | 0.3 m | Mindestfahrstrecke vor neuem Scan-Matching |
| `do_loop_closing` | true | Automatische Schleifenerkennung |
| `loop_search_maximum_distance` | 8.0 m | Suchradius fuer Loop Closure |
| `loop_match_minimum_chain_size` | 10 | Mindestanzahl Scans fuer Loop-Match |
| `map_update_interval` | 0.5 s | Kartenaktualisierungsintervall |

## Kartierungsmodus

**J5 ist noch nicht freigegeben.** Die Standprüfung BA-04 über 600 Sekunden mit Bodenkontakt steht aus. Keine Fahrbefehle oder Navigationsziele senden.

Für die spätere Kartierung mit Joystick in `amr/docker` SLAM und Dashboard-Bridge ohne Nav2 starten. Das [Dashboard](../dashboard.md) braucht zusätzlich den Vite-Server in einem eigenen Terminal. Für RViz2 bei eingerichtetem X11 `use_rviz:=True` ergänzen. Beide Oberflächen sind im Standardstart deaktiviert.

```bash
./run.sh ros2 launch my_bot full_stack.launch.py use_nav:=False use_dashboard:=True
```

### Karte speichern

**Beim Umstieg zuerst vorhandene Karten sichern.** Im alten Container liegt `/ros2_ws/my_map` außerhalb der persistenten Verzeichnisse. Noch vor einem Neuerstellen des Containers die YAML-Datei und die unter `image` genannte Bilddatei in einen neuen Host-Ordner kopieren. Für die übliche PGM-Datei gilt folgendes Beispiel. Bei abweichendem Namen den zweiten Kopierbefehl und gegebenenfalls den Bildpfad in der Kopie anpassen.

```bash
mkdir -p "$HOME/amr_maps"
backup=$(mktemp -d "$HOME/amr_maps/alt.XXXXXX") || exit 1
docker cp amr_ros2:/ros2_ws/my_map.yaml "$backup/"
grep '^image:' "$backup/my_map.yaml"
docker cp amr_ros2:/ros2_ws/my_map.pgm "$backup/"
ls -lh "$backup"
```

Beide Dateien prüfen. Der neue Compose-Dienst bindet `~/amr_maps` als `/amr_maps` ein. Den Ordner auf dem Pi als Benutzer anlegen und den Stack nach dem geordneten Stoppen über `./run.sh` neu starten. Vor dem Speichern in einem zweiten Terminal unter `amr/docker` prüfen, dass der Mount vorhanden ist. Bei fehlendem Mount zuerst die Containerkonfiguration aktualisieren.

```bash
docker inspect amr_ros2 --format '{{range .Mounts}}{{println .Source .Destination}}{{end}}'
```

Bei laufendem SLAM einen freien Kartennamen wählen. YAML und Bild müssen anschließend gemeinsam auf dem Host liegen.

```bash
./run.sh exec ros2 run nav2_map_server map_saver_cli -f /amr_maps/my_map
ls -lh "$HOME"/amr_maps/my_map.*
```

## Datenquellen

| Quelle | Topic | Rate | Beschreibung |
|--------|-------|------|-------------|
| RPLidar A1 | `/scan` | ~7,5 Hz (gemessen 7,4 bis 7,7 Hz) | 360-Grad-Laserscan |
| Radodometrie | `/odom` | 20 Hz | Drive-Knoten Encoder |
| TF | `odom` → `base_link` | 20 Hz | `odom_to_tf` Knoten |
| TF | `base_link` → `laser` | statisch | 180 Grad Yaw-Kompensation |

## Loop Closure

Die SLAM Toolbox erkennt bereits besuchte Bereiche automatisch (`do_loop_closing: true`) und korrigiert die Karte. Voraussetzungen fuer zuverlaessigen Loop Closure:

- Ausreichend geometrische Features in der Umgebung (Waende, Moebel)
- Langsame Fahrt, damit genug Scans pro Bereich erfasst werden
- `loop_match_minimum_chain_size: 10` — mindestens 10 aufeinanderfolgende Scans muessen uebereinstimmen

## Haeufige Fehlerquellen

- **Zu schnelle Fahrt:** Bei > 0,20 m/s koennen Scan-Matching-Fehler auftreten (insbesondere in engen Raeumen)
- **Featurearme Umgebung:** Lange, glatte Waende ohne Ecken oder Moebel fuehren zu Drift
- **Odometrie-Drift:** Bei laengeren Kartierungsfahrten akkumuliert die Radodometrie Fehler — Loop Closure kompensiert dies

## Validierung

SLAM-Validierung (Phase 3):

```bash
./run.sh ros2 run my_bot slam_validation
```

Akzeptanzkriterium: Absolute Trajectory Error (ATE) < 0.20 m.

Gemessene Werte (Messprotokoll Phase 3, 10.03.2026):

| Testfall | ATE (RMSE) | /scan Rate | Ergebnis |
|----------|------------|------------|----------|
| 3.1 Loop-Closure-Kartenqualitaet | 0.190 m | 7.7 Hz | PASS |
| 3.2 ATE-Wiederholung | 0.030 m | 7.8 Hz | PASS |

## Aufloesung und Speicher

Die SLAM- und Costmap-Aufloesung betraegt 0.05 m. Feinere Aufloesung erhoeht den RAM-Bedarf auf dem Pi 5, groebere Aufloesung verringert die Navigationsgenauigkeit.
