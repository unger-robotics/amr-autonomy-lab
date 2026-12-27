# AP02 · Vorrang von Joystick und Sicherheitslogik

**27.12.2026 · [Arbeitsplan](arbeitsplan-korrekturen.md#ap02) · B2 · SIA-15 · IT-18**

<a id="d10"></a>

## D-10 · Arbeitsentscheidung für die lokale Umsetzung vor der Gegenprobe

Der Vorrang in K3 lautet Sicherheit vor Joystick vor Nav2 vor der späteren automatisierten Kette. AP02 behandelt die zwei vorhandenen Eingänge. Diese Festlegung gilt für die lokale Umsetzung. Die Freigabe am Fahrzeug und IT-18 bleiben offen.

| Ereignis | Entscheidung |
|---|---|
| Start | Nav2 darf mit aktivem Ziel und passender frischer Rückmeldung fahren, sofern die Sicherheitslogik den Befehl zulässt. |
| Erster Dashboard-Befehl, auch null | Die manuelle Führung beginnt mit dem Empfang. Ab diesem Callback bleibt Nav2 einschließlich seiner Nullbefehle gesperrt. Bei gleicher Zeit zählt die Übernahme ab Verarbeitung des Joystick-Befehls. Eine davor bereits gesendete Ausgabe kann nicht zurückgenommen werden. |
| Aktives Ziel | Das Ziel darf im Navigator bestehen bleiben. Der Sicherheitsknoten speichert keinen Sollwert zur späteren Wiedergabe. Die Übernahme löst keinen stillen Zielwechsel aus. |
| Loslassen, Trennung oder Zeitüberschreitung | Null bleibt manuell. Die Bridge aus AP01 stoppt bei Trennung sofort und bei mehr als 300 ms Stille im 50-ms-Raster. Auch ein längerer Ausfall gibt die Navigation nie automatisch frei. |
| Rückgabe | Expliziter ROS-Dienst `/cliff_safety_node/release_to_nav` vom Typ `std_srvs/srv/Trigger`. Voraussetzung sind ein manueller Nullbefehl, freie und aktuelle Sensorik sowie ein angenommenes oder laufendes Ziel mit eigener Rückmeldung von höchstens 0,5 s Alter. Ein abgelehnter Aufruf wird nicht vorgemerkt. |
| Wiederanfahrt | Die Rückgabe erzeugt keine Fahrt. Erst ein nach der Rückgabe erzeugter Reglerbefehl auf `/cmd_vel_nav` und eine nachfolgende neue Ausgabe des Glätters auf `/nav_cmd_vel` erlauben Bewegung. Ein neuer Dashboard-Befehl übernimmt sofort. |
| Notstopp und Kante | Beide Richtungen und Drehung sofort sperren. Aufheben spielt keinen Sollwert ab und beendet keine manuelle Führung. |
| Zielabbruch und Ausfall | Ab Beginn des Abbruchs ist das betroffene Ziel ungültig. Rückmeldungen gelten nur für dieselbe Aktion und Ziel-ID. Läuft die letzte gültige Rückmeldung ab, endet eine Nav2-Fahrt ohne Eingriff in die manuelle Führung. |
| Abstand | `distance_m` stammt in Metern aus `Range.range`. Unter 0,10 m wird vorwärts gesperrt, über 0,14 m freigegeben. Bei Gleichheit bleibt der bisherige Zustand bestehen. Andere Sperren bleiben unabhängig wirksam. |

## Ergebnis der lokalen Abnahme

**AP02 lokal bestanden.** In der Gegenprobe B2 lautete die Ausgabe bisher −0,1 → +0,1 → 0 → +0,1 m/s. Jetzt bleiben **−0,1 → 0 m/s**. Die manuelle Führung hält auch bei einem länger weiter sendenden Navigator. Die 100 simulierten Vorrangfälle bestanden. Im isolierten ROS-Aufbau gab es einen Publisher auf `/cmd_vel`. Alle sechs Nullbefehle der abschließenden Totmannmessung kamen nach **320,71 bis 346,18 ms** am Abonnenten an.

**Abnahmegrenze.** Die lokalen Ergebnisse ersetzen weder den IT-09-Nachweis noch die 100 Fahrversuche von IT-18 in den integrierten Betriebsarten. SIA-15 und K3 bleiben am Zielsystem offen. Keine Fahrfreigabe. AP03 wurde nicht begonnen.

## Fehlerbild und schrittweise Korrektur

| Schritt | Beobachtung und Ergebnis |
|---|---|
| Ausgangsstand | 125 Tests bestanden. Beide Callbacks konnten den letzten Fahrbefehl überschreiben. Der Navigator wurde nur je Aktion überwacht. |
| Erste Gegenprobe | B2, eine alte Rückmeldung beim Zielwechsel und ein Abbruchauftrag scheiterten wie erwartet. 34 bestehende Fälle bestanden. |
| Erste Korrektur | Manuelle Übernahme und Rückmeldung je Aktion und Ziel-ID. 36 Fälle bestanden. Der alte Fall `CANCELING` erwartete Weiterfahrt. Er wurde durch eine gezielte Stoppprüfung ab Abbruchauftrag ersetzt. `ACCEPTED` und `EXECUTING` benötigen jeweils eine passende Rückmeldung. |
| Dienst und Sensorgrenzen | Von 66 Fällen scheiterten zunächst zehn. Darunter waren die bisher fehlende Rückgabe, die Übernahme bei gesperrter Fahrtrichtung und zweimal die Freigabe bei genau 140 mm. Anschließend bestanden alle 66. |
| Verzögerte Nachrichten | Zwei weitere Fälle scheiterten nach 174 erfolgreichen Prüfungen. Die Zeitgrenze bleibt jetzt nach der ersten gültigen Ausgabe bestehen. Eine Kante oder ein Notstopp verwirft auch die bereits eingetroffene Glättereingabe. Danach 176 bestanden. |
| Ungültige Messwerte | Ein `NaN` galt zunächst als aktuelle Messung und ließ die Rückgabe zu. Nicht endliche Werte sperren die Vorwärtsfahrt und die Rückgabe. Drei Varianten einschließlich beider Unendlichkeiten bestehen. |
| Richtungswechsel | Vier Gegenproben zeigten einen unnötigen Stopp beim Übergang auf 99 mm während Rückwärtsfahrt oder Drehung. Die Sperre gilt nun gezielt für die Vorwärtsfahrt. Ersetzt ein gesperrter Befehl eine bisherige Bewegung, beendet ein Nullbefehl die alte Bewegung. Abschließend 187 Tests des Sicherheitsknotens bestanden. |

Die [Sicherheitslogik](../../amr/scripts/cliff_safety_node.py) trennt `_active_source`, `_navigation_ready` und `_apply_selected_command`. Die letzte tatsächliche Bewegung wird nur für die Stoppentscheidung erfasst. Eine verworfene Nachricht überschreibt diesen Zustand nicht. Die [Bridge aus AP01](bericht-ap01.md) blieb unverändert.

### Lokale Abnahmematrix

| Fall | Geprüftes Verhalten |
|---|---|
| Ziel aktiv, Sensoren frei | Nav2 fährt vor der Übernahme. Bei gleichem Zeitstempel gewinnt der Joystick ab seinem Callback in beiden Reihenfolgen. Auch eine nachrangige Null unterbricht ihn nicht. |
| Controller stumm, Nav2 aktiv | Die originale Bridge und der Sicherheitsknoten wurden mit virtueller Uhr verbunden. Beim Timerphasenversatz 0, 1, 25 und 49 ms kam der erste Stopp nach 350, 301, 325 und 349 ms. In den vier Vergleichsläufen mit Zuschauer identische Werte. Bis 1 000 ms kein selbsttätiger Wiederanlauf. |
| Sicherheitsvorrang | Zwei Sperren × zwei Reihenfolgen × fünf manuelle × fünf Nav2-Befehle ergeben 100 lokale Kombinationen. Jeweils sofortiger und zyklischer Nullbefehl, keine Wiederholung einer Fahrt nach Aufhebung. Zusätzlich kombinierte Sperren geprüft. |
| Ziel und Rückmeldung | Erfolg, Abbruch, Löschung und fehlende oder fremde Rückmeldung sperren das betroffene Ziel. 499 und 500 ms Rückmeldungsalter bleiben gültig, 501 ms sperren. Das Ende eines Ziels unterbricht keine manuelle Führung. |
| Rückgabe | Vor einem manuellen Nullbefehl, bei fehlendem Ziel, veralteter Rückmeldung, Hindernis, Kante, Notstopp oder fehlender Sensorik abgelehnt. Nach erfolgreicher Übergabe bleiben alte, fehlende und zu früh erzeugte Glätterausgaben gesperrt. |
| Ultraschall | Beide Eingänge und beide Vorzustände ergeben 16 Fälle. 99 mm sperren vorwärts, 100 und 140 mm erhalten den Zustand, 141 mm lösen nur die Abstandssperre. Der ROS-Wert 0,14 m ist in `float32` etwa 0,140000000596 m. Die Vergleichsgrenzen verwenden deshalb ebenfalls `float32`. |
| Positivkontrolle | Vorwärtsfahrt bei gültigen Werten, manuelle Rückwärtsfahrt und neue Navigation nach Übergabe sind nachgewiesen. Ein dauerhaft auf null gesetzter Ausgang würde die Prüfung verfehlen. |

Für die Fristen gelten monotone Empfangszeiten. Die Reihenfolge vor und nach einer Freigabe wird gesondert mit dem DDS-Sendezeitstempel in Nanosekunden auf demselben Rechner geprüft. Fehlende, alte oder in der Zukunft liegende Bewegungsstempel gelten nach der Freigabe nicht. Die Zeitstempel belegen eine zeitliche Reihenfolge. `Twist` selbst enthält weder Ziel-ID noch eine eindeutige Zuordnung zwischen Regler- und Glätterausgabe. Die Rückmeldung lässt sich dagegen über die Ziel-ID zuordnen.

## Lokale ROS-Messung

Die [Testprobe](../../tests/command_priority_loopback.py) verbindet zwei WebSockets, `DashboardBridge`, `CliffSafetyNode` und einen ROS-Abonnenten im netzlosen Container. Das Remapping entspricht dem geschützten Dashboard-Start. Die Sensoren, der Zielstatus, die Rückmeldung und die beiden Nav2-Topics sind synthetisch. Es liefen weder der vollständige Nav2-Stack noch der echte Glätter.

A sendet −0,1 m/s und schweigt bei offener Verbindung. B bleibt stumm oder sendet ungefähr alle 200 ms einen Heartbeat. Die Navigationsquelle sendet weiter +0,1 m/s. `time.monotonic_ns()` misst ab dem Senden durch A bis zum Empfang der ersten Null nach bestätigter Rückwärtsfahrt. Die Ausgabe ist auf 0,01 ms gerundet. Die gemeinsame Ereignisschleife und Docker beeinflussen die Laufzeit. Es handelt sich um Einzelwerte ohne garantierte Obergrenze.

| Vergleichspaar | B stumm | B mit Heartbeat |
|---|---:|---:|
| 1 | 320,71 ms | 346,18 ms |
| 2 | 321,07 ms | 341,10 ms |
| 3 | 321,46 ms | 344,28 ms |

Jedes Paar bestätigte den einzigen Publisher `cliff_safety_node` auf `/cmd_vel`, die Sperre bei alleiniger Glätterausgabe und die anschließende positive Fahrt nach neuem Reglerbefehl. Die acht Kombinationen der drei Launch-Schalter für Sicherheitsknoten, Dashboard und Nav2 wurden ohne Prozessstart ausgewertet. Das [Launchfile](../../amr/pi5/ros2_ws/src/my_bot/launch/full_stack.launch.py) lehnt Dashboard und Nav2 zusammen ohne Sicherheitslogik ab. Die Prüfung deckt die dokumentierten Schalterwerte `True` und `False` ab.

## Publisher und Betrieb

| Quelle | Ausgang und Abgrenzung |
|---|---|
| [Sicherheitsknoten](../../amr/scripts/cliff_safety_node.py) | Einziger zulässiger Publisher auf `/cmd_vel` im integrierten Aufbau. |
| [Dashboard](../../amr/scripts/dashboard_bridge.py) und [Nav2](../../amr/pi5/ros2_ws/src/my_bot/launch/nav2_navigation.launch.py) | Im geschützten Launch getrennte Eingänge `/dashboard_cmd_vel` und `/nav_cmd_vel`. Der zusätzliche Eingang `/cmd_vel_nav` vor dem Glätter dient nur zur Prüfung auf neue Befehle. |
| [IT-02](../../amr/scripts/rotation_test.py), [IT-03](../../amr/scripts/straight_drive_test.py), [IT-06](../../amr/scripts/nav_square_test.py) | Bisher direkt am Fahrkern. Standardausgang jetzt `/dashboard_cmd_vel`. |
| [Docking-Test](../../amr/scripts/docking_test.py) und [ArUco-Docking](../../amr/scripts/aruco_docking.py) | Bisher direkt am Fahrkern. Standardausgang jetzt ebenfalls `/dashboard_cmd_vel`. |
| [Motortest](../../amr/scripts/motor_test.py), [Kinematik](../../amr/scripts/kinematic_test.py), [PID-Live-Aufnahme](../../amr/scripts/pid_tuning.py) | Direkte Einzelversuche. Vom integrierten IT-18-Aufbau ausgeschlossen. |
| [T-07](../../amr/scripts/cliff_latency_test.py) | Testfahrt über den manuellen Eingang, eigener zusätzlicher Direktpublisher für den Notfall. Dieser Aufbau ist kein Ein-Publisher-Nachweis. |

Die fünf umgestellten Werkzeuge wurden zusätzlich einzeln als ROS-Knoten im isolierten Container instanziiert. In jedem Fall war `/dashboard_cmd_vel` der einzige Fahrbefehlsausgang. Die Fahrprogramme selbst wurden nicht ausgeführt. Pro Versuch genau ein Werkzeug einsetzen. **Joystick und Werkzeug teilen denselben manuellen Eingang.** Der Sicherheitsknoten kann gleichzeitig sendende Teilnehmer auf diesem Eingang nicht unterscheiden. Eine direkte Umleitung auf `/cmd_vel` zählt nur als gesonderter Einzelversuch.

Die [Bedienfolge](../ros2/navigation.md#vorrang-und-rueckgabe-an-nav2) beschreibt den neuen [ROS-Dienst](../../amr/pi5/ros2_ws/src/my_bot/package.xml). Er besitzt keinen eigenen Dashboard-Schalter. Ein angenommener Nullbefehl ist kein Nachweis mechanischen Stillstands. Vor der Rückgabe das aktive Ziel prüfen. Eine spätere erneute Totmann-Null beansprucht die manuelle Führung wieder. Die Sperre liegt im Arbeitsspeicher des Knotens. Ein Neustart ist kein geprüfter Übergabefall.

## Prüfung und Konventionen

| Prüfung | Abschluss |
|---|---|
| [Sicherheitsknoten](../../tests/test_cliff_safety_node.py), [Reglerpfad](../../tests/test_nav_cmd_gap.py) und [Totmann](../../tests/test_dashboard_deadman.py) | 187 + 13 + 84 = 284 bestanden |
| Gesamtlauf macOS | 424 bestanden und 19 plattformbedingt ausgelassen. Die 284 Schwerpunktfälle sind enthalten. |
| Linux und ROS 2 Jazzy | 9/9 Launch-Guard, 10/10 Lifecycle. Insgesamt 443 verschiedene Python-Fälle bestanden. |
| GoogleTest | C17 und C23 jeweils 6/6, C++17 und C++20 jeweils 27/27 |
| `make check` | Ruff und Formatierung 77, mypy 67, clang-format 36 Dateien. Builds, clang-tidy und CAN-Artefaktvergleich bestanden. |
| AP00-Stilprüfung | 25/25 Selbsttests. `make check SRC=…` und `make konventionen SRC=…` für alle zehn bearbeiteten Python-Dateien bestanden. |
| Abdeckung des Sicherheitsknotens | 219/244 Anweisungen und 73/78 Zweigausgänge im Schwerpunktlauf. Lücken betreffen den finalen Stopp beim Prozessende, Signalbehandlung und Einstiegspunkt. |
| Dokumentation | Strenger MkDocs-Build, lokale Planverweise und `git diff --check` bestanden. |

Die [vier Leitfäden](konventionen/) wurden auf die bearbeiteten Pfade angewandt. Die Quellenwahl hat einen eigenen Typ `CommandSource`. Englische Bezeichner in `snake_case` tragen die Einheit, etwa `distance_m`, `velocity_x_mps`, `yaw_rate_radps` und `_cleared_at_ns`. Deutsche Docstrings erläutern Eingabe, Nebenwirkung und Rückgabe. ROS-Namen und die bestehenden Messformate blieben erhalten. Die Prüfgrenzen der Fahrprogramme blieben unverändert. C- und C++-Quellen sowie Doxygen-Verträge wurden nicht geändert.

## Reproduktion und Stand

Lokale Prüfung durch Codex am 27.12.2026 auf macOS 27.3.1, arm64, Python 3.14.11. Ausgangspunkt war `main` bei `86cebc81fe613c2ecda03ffcf2b67021431beaa2` einschließlich der lokalen Änderungen aus AP00 und AP01. Das vorhandene Jazzy-Image verwendet Python 3.12.3. Die [Hardwareübersicht](../reference/hardware-software.md) nennt Drive 4.3.0 und Sensor 3.4.1. In AP02 wurde keine Firmware eingesetzt, gebaut oder geflasht. Die Prüfsummen unten kennzeichnen den lokalen Quellstand und das verwendete Image.

Im Repository-Stamm mit der vorhandenen Umgebung wiederholen. Loopback und Docker Desktop müssen lokal verfügbar sein.

```bash
.venv/bin/python -B -m pytest -q -rs tests/test_cliff_safety_node.py tests/test_nav_cmd_gap.py tests/test_dashboard_deadman.py
make konventionen
make check
AMR_FACHBIBLIOTHEK="$HOME/daten/Fachbibliothek" make test
image=sha256:4bd9b49ac82f9498c00d04542122c9207bfe90841a5677954ca541173fb6680a
make test-linux IMAGE="$image"
```

Separate Probe im isolierten Container. Sie prüft die ROS-Themen und erzeugt keine Verbindung zum Fahrzeug.

```bash
COPYFILE_DISABLE=1 tar --no-xattrs -chf - \
  amr/scripts/{cliff_safety_node,dashboard_bridge}.py tests/command_priority_loopback.py \
  amr/pi5/ros2_ws/src/my_bot/{launch/full_stack.launch.py,my_bot/{__init__,lifecycle_start}.py} |
docker --context desktop-linux run --pull=never --rm --network none -i --entrypoint bash "$image" -c '
  mkdir /tmp/ap02 && cd /tmp/ap02 && tar xf - && source /opt/ros/jazzy/setup.bash || exit 1
  export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
  export PYTHONPATH="/tmp/ap02/amr/scripts:/tmp/ap02/amr/pi5/ros2_ws/src/my_bot:$PYTHONPATH"
  for run in 1 2 3
  do
    timeout 25s /opt/amr_venv/bin/python -B tests/command_priority_loopback.py || exit 1
  done'
```

**Rückblick.** Die Anzahl der Publisher allein zeigte den Fehler nicht. Erst die wechselnde Befehlsfolge mit weiter aktivem Ziel machte ihn sichtbar. Künftig bei jeder Übergabe prüfen, welcher Sender die Berechtigung besitzt, wie lange sie gilt und welche alten Nachrichten noch eintreffen können.

### Messausgabe und SHA-256 der Quelldateien

<details>
<summary>Quellstand und Rohwerte des Abschlusslaufs anzeigen</summary>

```text
378abd98515f2479d0df7fb47acbfb48017139097753730ad696d67703eed4fa  amr/scripts/cliff_safety_node.py
75c8062099ae585989954f7d32b1bdc6b544f8146918e7a0bf7e292cd698528e  amr/scripts/rotation_test.py
916a4ced8cd3815c17a9ecf5fc4aef97ff1ec9e210a351a56be1d18828457ee0  amr/scripts/straight_drive_test.py
4bd6e03922bf6a66fac3405a55c6093113ab0bf692bdadd09c0d0f633fa77309  amr/scripts/nav_square_test.py
f7d2be92c4c5cd744d251ceb5fb9d153d649f03c564339fbe62bbf516745592d  amr/scripts/aruco_docking.py
c2ca565d8924fd8d97824202678f2eeca303e2afaece0bf862fdc1dd8ad3b5c3  amr/scripts/docking_test.py
d786982fca296533e24f3085cb826d7e325c94b76795f96bff04123163c1195c  amr/pi5/ros2_ws/src/my_bot/launch/full_stack.launch.py
938a75c3534c53504d18aaf3e66c169b66605f0e3c416aca0cddf8e1b9433916  tests/command_priority_loopback.py
471b17cdb09e0724dd45b41f82bd4c4c97fb75c6761f63dd103686e6454f7172  tests/test_cliff_safety_node.py
bb5fccd0f13727115ca8c3534167d4523175d379936ab1fb3735e9d498a19ac3  tests/test_nav_cmd_gap.py
c58c8bdc4f99131a671eab5a5a4904b0f986222635a788068add892b84b3bc4f  amr/scripts/dashboard_bridge.py
ea843895678021aad55fd91331bcfcdb7a496065a62be56ff087d10ed29eecc0  amr/pi5/ros2_ws/src/my_bot/package.xml
0afbdb541ba4c5ed52a67999f608f79dac7236bc2627c89114c2a06720e721f3  amr/pi5/ros2_ws/src/my_bot/launch/nav2_navigation.launch.py
6c3e6047b85e5cb76d5fe91cda5819392ac1008d742d7b48a767bdf07960e0c0  tests/test_dashboard_deadman.py

Python 3.12.3
Launch-Kombinationen 8/8
Zuschauer-HB False, Stopp nach 320.71 ms
Zuschauer-HB True, Stopp nach 346.18 ms
Ein Publisher, Glätter allein gesperrt, neue Eingabe nach Rückgabe wirksam
Launch-Kombinationen 8/8
Zuschauer-HB False, Stopp nach 321.07 ms
Zuschauer-HB True, Stopp nach 341.10 ms
Ein Publisher, Glätter allein gesperrt, neue Eingabe nach Rückgabe wirksam
Launch-Kombinationen 8/8
Zuschauer-HB False, Stopp nach 321.46 ms
Zuschauer-HB True, Stopp nach 344.28 ms
Ein Publisher, Glätter allein gesperrt, neue Eingabe nach Rückgabe wirksam
RotationController ['/dashboard_cmd_vel']
StraightDriveTest ['/dashboard_cmd_vel']
NavSquareTestNode ['/dashboard_cmd_vel']
DockingTestNode ['/dashboard_cmd_vel']
DockingNode ['/dashboard_cmd_vel']
....................................................................     [100%]
284 passed in 13.53s
test_can_bridge              16 passed in 0.02s
test_bag_check               18 passed in 0.03s
test_cliff_safety_node       187 passed in 0.20s
test_can_dbc_check           65 passed in 0.48s
build-c17 ok
build-c23 ok
test_launch_guard            9 skipped in 0.01s · launch_guard liest /proc
test_lifecycle_start         10 skipped in 0.01s · braucht ROS 2 (make test-linux)
test_nav_cmd_gap             13 passed in 0.02s
test_verzahnung              12 passed in 0.12s
test_zeitkette               10 passed in 0.02s
test-c17                     100% tests passed out of 6
build-cpp17 ok
test-c23                     100% tests passed out of 6
build-cpp20 ok
test_firmware                9 passed in 1.35s
test-cpp17                   100% tests passed out of 27
test-cpp20                   100% tests passed out of 27
test_dashboard_stream        5 passed in 2.55s
test_hailo_runner            5 passed in 2.90s
test_dashboard_deadman       84 passed in 13.42s
ok tests/test_launch_guard.py::test_launch_faellt_weg_agent_endet_zuletzt[15]
ok tests/test_launch_guard.py::test_launch_faellt_weg_agent_endet_zuletzt[9]
ok tests/test_launch_guard.py::test_launch_faellt_waehrend_strg_c_weg
ok tests/test_launch_guard.py::test_ignoriertes_sigint_wird_zu_sigterm
ok tests/test_launch_guard.py::test_agent_wartet_auf_aufraeumenden_knoten
ok tests/test_launch_guard.py::test_haengendes_aufraeumen_ist_begrenzt
ok tests/test_launch_guard.py::test_waechter_bleibt_bei_strg_c_bis_zuletzt
ok tests/test_launch_guard.py::test_fremder_start_laeuft_weiter
ok tests/test_lifecycle_start.py::test_knoten_wird_aktiv[normal-aufrufe0]
ok tests/test_lifecycle_start.py::test_knoten_wird_aktiv[ereignis-aufrufe1]
ok tests/test_launch_guard.py::test_haengender_knoten_wird_hart_beendet
ok tests/test_lifecycle_start.py::test_knoten_wird_aktiv[zweimal-aufrufe4]
ok tests/test_lifecycle_start.py::test_knoten_wird_aktiv[antworten-aufrufe2]
ok tests/test_lifecycle_start.py::test_absturz_des_knotens_beendet_launch
ok tests/test_lifecycle_start.py::test_gegenprobe_altes_muster_bleibt_inactive
ok tests/test_lifecycle_start.py::test_knoten_wird_aktiv[langsam-aufrufe3]
ok tests/test_lifecycle_start.py::test_strg_c_ohne_dienste
ok tests/test_lifecycle_start.py::test_deaktivieren_von_aussen_bleibt_bestehen
ok tests/test_lifecycle_start.py::test_nach_drei_ablehnungen_schluss
```

</details>
