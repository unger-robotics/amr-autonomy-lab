# AP01 · Totmann der steuernden Dashboard-Sitzung

**27.12.2026 · Lokaler Nachweis zu FA-13 · [Arbeitsplan](arbeitsplan-korrekturen.md#ap01)**

## Entscheidung vor dem ersten Änderungstest

Der erste gültige WebSocket-Fahrbefehl übernimmt die Steuerung und aktiviert die Überwachung sofort. Ein vorheriger Heartbeat und eine neue Anmeldung entfallen. Nur ein angenommener Fahrbefehl oder ein Heartbeat derselben Verbindung erneuert die Frist. Die erste Stoppanforderung der Bridge muss bei gleicher Timerphase mit und ohne Zuschauer zum selben Zeitpunkt erfolgen.

Die Frist bleibt bei mehr als 300 ms Stille mit einem Prüfraster von 50 ms. FA-13 fordert weniger als 500 ms bis zum Nullbefehl auf `/cmd_vel`. Der lokale Test belegt den Ausgang der Bridge. Die integrierte Messung gehört zu IT-09 in AP08. AP02 bleibt offen.

## Lokale Abnahme

**AP01 ist auf dem Mac bestanden.** Im reproduzierten Fehlerfall blieb die Bridge vor der Korrektur über die gesamte Beobachtungszeit von 1 000 ms ohne Stopp. Jetzt erfolgt der erste Nullbefehl nach 350 ms bei gleicher Timerphase. Der Zuschauer verlängert die Frist um **0 ms**. Acht zusätzliche Messungen mit zwei echten WebSockets und dem ROS-2-Timer ergaben **302,05 bis 350,62 ms** bis zur lokalen Testausgabe.

Grundlage war `main` auf `86cebc81fe613c2ecda03ffcf2b67021431beaa2` mit den bereits lokal vorhandenen [AP00-Änderungen](bericht-ap00.md). Die Abnahme gilt für die [Dashboard-Bridge](../../amr/scripts/dashboard_bridge.py). Für FA-13 bleibt der integrierte IT-09 in AP08 offen. Keine Fahrfreigabe. AP02 wurde nicht begonnen.

## Fehlerbild und Korrektur

Vorher führte die Bridge je einen globalen Zeitstempel für Fahrbefehle und Heartbeats. Erst ein Heartbeat aktivierte die Überwachung. Damit konnte ein zweiter Browser den Ausfall des steuernden Browsers verdecken. Ohne ersten Heartbeat blieb ein bereits angenommener Fahrbefehl unüberwacht.

1. **Gegenprobe.** `test_observer_heartbeat_does_not_extend_controller_timeout` scheiterte am alten Stand in beiden Varianten mit Zuschauer. Acht bestehende Vergleichsfälle bestanden. Damit war der Fehler unabhängig von der gewählten Startreihenfolge reproduzierbar.
2. **Korrektur.** Der erste erfolgreich ausgegebene WebSocket-Fahrbefehl legt die steuernde Verbindung fest. Nur deren gültiger Fahrbefehl oder Heartbeat erneuert `_last_controller_activity_ns`. Ein Heartbeat allein vergibt keine Steuerung. Interne Bewegungsbefehle, fremde Nachrichten und Stoppwiederholungen verlängern die Frist nicht.
3. **Abbruch.** Bei Verbindungsverlust oder Sendefehler stoppt die Bridge sofort, entfernt die Sitzung und löscht deren Zeitstempel. Ein zweites Aufräumen derselben Sitzung bleibt wirkungslos. Nach einer reinen Zeitüberschreitung behält die noch offene Verbindung die Steuerung. Erst nach ihrer Trennung kann ein anderer Client übernehmen.
4. **Überarbeitung.** Die WebSocket-Verarbeitung prüft Sitzung und Eingangswerte. Der ROS-Timer verwendet `STEADY_TIME`, die Frist `time.monotonic_ns()`. Der Zeitwert null ist gültig. Eine gemeinsame Sperre schützt Ausgabe und Zeitprüfung vor einem inzwischen überholten Stopp. Die vier Vergleichsläufe und 50 Timerphasen ergaben vor und nach der Überarbeitung identische Zeitspuren und Ausgaben.
5. **Erweiterte Gegenproben.** Eine sehr große Ganzzahl (`10**400`) löste zunächst einen Überlauf bei der Umwandlung aus. Die Bridge verwirft auch diesen Befehl. Weitere Tests decken unter anderem fehlgeschlagene Ausgabe, Zeitumstellungen, reguläres Schließen, Abbruch bei verbundenem Zuschauer und verspätete Nachrichten ab.

### Schnittstelle und Konventionen

Das [Dashboard-Format](../../dashboard/src/types/ros.ts) behält `cmd_vel`, `linear_x` in m/s und `angular_z` in rad/s. **Beide Werte müssen als endliche JSON-Zahlen vorliegen.** Zuvor ergänzte die Bridge fehlende Komponenten mit null und wandelte auch Zahlen in Zeichenketten um. Solche Nachrichten werden jetzt ohne Ausgabe, Übernahme oder Fristverlängerung verworfen. Dashboard und bestehender IT-09-Client senden beide Komponenten. Für weitere Clients gilt dieselbe Vorgabe. Die Begrenzung auf ±0,4 m/s und ±1,0 rad/s bleibt erhalten.

Die [vier Leitfäden](konventionen/) wurden auf die geänderten Python-Pfade angewandt. Die Namen `velocity_x_mps`, `yaw_rate_radps` und `_last_deadman_stop_ns` nennen Größe und Einheit. Deutsche Docstrings erläutern unter anderem Richtung, Annahme und Fehlerreaktion. `do_GET` bleibt als vorgegebener HTTP-Callback mit lokaler Begründung erhalten. `FREMDMODULE` wird vom Streamtest importiert. C und C++ blieben unverändert, daher gab es keine neuen Doxygen-Verträge.

Die separate Typprüfung der Bridge zeigte vorab 24 Fehler. Typangaben für Messwertpuffer, Prüfungen auf noch fehlende Objekte und die gemeinsame Übergabe von Aufgaben an den Eventloop beheben diese Befunde. Die allgemeine mypy-Suche überspringt Dashboard-Pfade. Darum wurden alle drei Python-Dateien zusätzlich einzeln geprüft.

## Messprotokoll

### Virtuelle Uhr und offener WebSocket

Der [Regressionstest](../../tests/test_dashboard_deadman.py) prüft zuerst die angenommene Fahrt von A mit 0,1 m/s und −0,2 rad/s bei 0 ms. Danach schweigt A bei weiterhin offener Verbindung. B sendet je nach Zeile bei 200, 400, 600 und 800 ms einen Heartbeat oder bleibt stumm. Alle Zeiten sind relativ zum Fahrbefehl von A. Der Beobachtungszeitraum endet bei 1 000 ms.

| A sendet vor Fahrt einen Heartbeat bei 0 ms | B sendet Heartbeats | Erster Stopp vorher | Letzte gültige Aktivität nach Korrektur bei allen vier Prüfzeitpunkten | Nullbefehle nach Korrektur |
|---|---|---|---|---|
| Ja | Nein | 350 ms | A bei 0 ms | 350, 650, 950 ms |
| Ja | Ja | ausgeblieben | A bei 0 ms | 350, 650, 950 ms |
| Nein | Nein | ausgeblieben | A bei 0 ms | 350, 650, 950 ms |
| Nein | Ja | ausgeblieben | A bei 0 ms | 350, 650, 950 ms |

| Abnahmekriterium | Ergebnis |
|---|---|
| Zeitgrenze und Timerphase | Bei genau 300 ms noch kein Stopp. Für alle ganzzahligen Phasen von 0 bis 49 ms erster Stopp bei 301 bis 350 ms. Wiederholungen frühestens nach 300 ms. |
| A bleibt aktiv, B fordert Fahrt an | Keine Ausgabe durch B. Letzte Aktivität von A bei 1 000 ms, erster Stopp bei 1 350 ms. Gilt für Heartbeat und Fahrbefehl. |
| Abbruch und Übernahme | A getrennt und gestoppt bei 200 ms. B übernimmt bei 700 ms. Verspätete Nachrichten von A bleiben wirkungslos. B wird bei 1 050 ms gestoppt. |
| Grenzoperator im vorhandenen IT-09-Auswerter | Je ein vorgegebener Vergleichslauf mit 350 ms. Bei 499 ms bestanden, bei 500 und 501 ms durchgefallen. Der Auswerter blieb unverändert. |

### Zwei WebSockets und ROS 2 Jazzy

Die [separate Probe](../../tests/dashboard_deadman_loopback.py) verwendet einen lokalen Docker-Container ohne externes Netzwerk. Zwei Clients verbinden sich über `127.0.0.1`. A sendet 0,1 m/s und 0 rad/s. Die Messung beginnt unmittelbar vor dem Senden und endet, wenn die Bridge den ersten Nullbefehl an den aufzeichnenden Test-Publisher übergibt. Die Ausgabe verbleibt in einer Warteschlange im Prozess. Der reguläre Server und der Kameraserver bleiben aus.

| Start-Heartbeat A | Zuschauer-Heartbeat B | Lauf 1 | Lauf 2 |
|---|---|---:|---:|
| Nein | Nein | 339,62 ms | 337,61 ms |
| Nein | Ja | 343,98 ms | 302,05 ms |
| Ja | Nein | 347,60 ms | 305,86 ms |
| Ja | Ja | 339,51 ms | 350,62 ms |

Das reale Prüfraster ist gegenüber dem Senden verschoben. Die Messung enthält zusätzlich Übertragung und Betriebssystemlaufzeit. Deshalb ist 350 ms nur ein Vergleichswert des idealen Rasters. Alle acht lokalen Messungen lagen unter 500 ms. Ein einzelner Messlauf liefert keine garantierte Obergrenze.

## Gesamtprüfung

| Prüfung | Ergebnis |
|---|---|
| Python auf dem Mac mit lokalem Bibliotheksindex | 265 bestanden, 19 systembedingt übersprungen. Darin enthalten sind 84 Tests aus `test_dashboard_deadman.py`. |
| Linux und ROS 2 im lokalen Jazzy-Container | 9/9 Launch-Guard und 10/10 Lifecycle. Zusammen mit macOS sind alle 284 gesammelten Python-Fälle abgedeckt. |
| C17 und C23 | Je 6/6 bestanden |
| C++17 und C++20 | Je 27/27 bestanden |
| `make check` | Bestanden, einschließlich Ruff und Formatierung für 76 Dateien, mypy für 66, clang-format für 36 sowie Builds, clang-tidy und CAN-Generatorvergleich |
| `make konventionen` | 25/25 Selbsttests bestanden. Beide Einzelziele für alle drei Python-Dateien bestanden. |
| Dokumentation | [Dashboard](../dashboard.md) und [Systemdokumentation](../systemdokumentation.md) aktualisiert. Strenger MkDocs-Build und `git diff --check` bestanden. Alle lokalen Linkziele und internen Anker in Plan und Bericht sind vorhanden. |

Die Messung mit `coverage --branch` erfasste in elf ausgewählten Methoden **85 von 85 Anweisungen und 36 von 36 Zweigausgängen**. Ausgewertet wurden `handler`, `_disconnect_client`, `_velocity_component`, `_handle_drive_command`, `_schedule`, `broadcast`, `_deadman_cb`, `publish_cmd_vel`, `publish_stop`, `record_heartbeat` und `stop_controller`. Diese Werte betreffen ausschließlich die genannten Methoden. Die fünf Streamtests benötigten Zugriff auf den lokalen Loopback-Server.

## Wiederholung im Repository-Stamm

```bash
.venv/bin/python -B -m pytest -q tests/test_dashboard_deadman.py
for src in amr/scripts/dashboard_bridge.py tests/test_dashboard_deadman.py tests/dashboard_deadman_loopback.py
do
    make check SRC="$src" && make konventionen SRC="$src" || exit 1
done
make konventionen
make check
AMR_FACHBIBLIOTHEK="$HOME/daten/Fachbibliothek" make test
image=sha256:4bd9b49ac82f9498c00d04542122c9207bfe90841a5677954ca541173fb6680a
make test-linux IMAGE="$image"
```

Die separate Probe nutzt das oben angegebene lokale Image und kopiert nur die beiden benötigten Dateien in den flüchtigen Container.

```bash
COPYFILE_DISABLE=1 tar --no-xattrs -cf - \
    amr/scripts/dashboard_bridge.py tests/dashboard_deadman_loopback.py |
docker --context desktop-linux run --pull=never --rm --network none -i \
    --entrypoint bash "$image" -c '
    set -e
    mkdir /tmp/ap01
    cd /tmp/ap01
    tar xf -
    source /opt/ros/jazzy/setup.bash
    export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
    export PYTHONPATH="/tmp/ap01/amr/scripts:$PYTHONPATH"
    timeout 25s /opt/amr_venv/bin/python -B tests/dashboard_deadman_loopback.py'
```

**Erkenntnis für weitere Änderungen.** Ein einzelner aktiver Browser verdeckte den Fehler. Erst der kontrollierte Vergleich mit einem zweiten Absender zeigte, wessen Nachricht die Frist tatsächlich verlängerte. Für die spätere Abnahme zählt die Zeit vom letzten gültigen Lebenszeichen der steuernden Sitzung bis zum ersten Nullbefehl auf `/cmd_vel` hinter der Sicherheitslogik. Diese Messung, die Befehlspriorisierung und jede Arbeit am Fahrzeug bleiben offen.
