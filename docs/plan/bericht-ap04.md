# AP04 · Prüfprogramme für Navigation, Andocken und Befehlslatenz

**Prüfbericht 1.0 vom 27.12.2026 · B4 · AP04a–c lokal geprüft · Keine Fahrfreigabe**

[Arbeitsauftrag](arbeitsplan-korrekturen.md#ap04) · [Sollurteile und ergänzende Gegenproben](pruefplan-ap04.md) · [Automatisierte Tests](../../tests/test_validation_outcomes.py) · [Bedienung der Prüfprogramme](../validation.md)

## Ergebnis

Die lokalen Prüfprogramme erkennen die bekannten Fehlurteile. Für FA-16 gilt die Entscheidung des Auftraggebers vom 27.12.2026. **Jede erfolgreiche Andockfahrt muss unter 2 cm absolutem Versatz bleiben.** In der bisherigen Zehnerserie verfehlt Versuch 9 diese Bedingung. Für FA-13 war das Maximum unter 300 ms in AP04c zunächst eine Arbeitsregel. [Am 28.12.2026 bestätigt](bericht-ap08.md#schritt-2) für alle 100 eindeutig zugeordneten Befehle.

| Paket | Lokal geprüft | Am Fahrzeug noch offen |
|---|---|---|
| AP04a · FA-03 | IT-05 mit Nav2 in `map` und IT-06 mit eigener Vektorfahrt in `odom` getrennt ausgewertet. Für jedes der vier Ziele gelten gleichzeitig ≤ 0,03 m und ≤ 0,05 rad. | Aktuelle vollständige Messungen beider Fahrverfahren. FA-30 braucht zusätzlich die CAN-Fahrt. |
| AP04b · FA-16 | IT-07 verlangt mindestens 80 % Erfolg bezogen auf alle geplanten Versuche und bei jedem Erfolg einen Versatzbetrag < 2 cm. | Neue Zehnerserie mit den korrigierten Prüfmitteln und den tatsächlichen Einzelwerten. |
| AP04c · FA-13 | IT-09, Teil 5.1 mit vollständiger Zuordnung, Maximum < 300 ms und negativen Gegenproben. Alle fünf Teilurteile gehen in das Gesamtergebnis ein. | Vollständiger IT-09 am Zielsystem, Funkstrecke und Lastprofil aus NFA-21. |

**Abgrenzung.** Der Auftrag betrifft die lokalen Prüfmittel. AP05 wurde nicht begonnen. [L1 1.16](../anforderungsliste-L1.md) führt FA-03, FA-13 und FA-16 weiterhin als erfüllt. Die Zuordnung von P4 und die dortige Bewertung von FA-16 sind nach dieser Prüfung fachlich überholt. Die katalogweiten Statuszahlen, der Phasenplan und die Gates wurden nicht geändert. OP-12 war zum Zeitpunkt dieser Prüfung offen. AP03d und OP-13 bleiben ebenfalls offen. Kein Zugriff auf Pi, Roboter oder Mikrocontroller, kein Flashen, keine reale Fahrt. Kein Commit und kein Push.

## Wiederbewertung vorhandener Messungen

Die Originalbelege bleiben unverändert. Die [Testdatei](../../tests/test_validation_outcomes.py) liest die Einzelwerte der Phase 4 direkt aus dem Protokoll und führt sie durch die neuen Auswertungen. Für Phase 5 sind nur die dokumentierten Kennzahlen verfügbar. Es wurden keine Einzelantworten rekonstruiert.

| Beleg | Werte und bisherige Bewertung | Urteil nach AP04 |
|---|---|---|
| [P4 vom 15.03.2026](../../planung/messprotokoll_phase4.md), 4.1 Schritt 3 | `nav_test.py`, viermal ERREICHT. Maximal 0,0217 m an WP2 und 0,0366 rad an WP4. Bisher PASS. | **IT-05 PASS** für die protokollierten Zielwerte. Die einzelnen TF-Abfragen sind nicht archiviert. |
| P4, 4.1 Schritt 1 | Leere Messfelder zur Vektorfahrt. | **IT-06 unvollständig.** Die Mittelwerte 0,0101 m und 0,0339 rad aus Schritt 3 stammen von Nav2. |
| P4, 4.2 | 10/10 Erfolge, mittlerer Betrag 0,726 cm, gerundet 0,73 cm. Bisher PASS. | **IT-07 FAIL.** Fahrt 9 mit −3,18 cm überschreitet die Grenze um 1,18 cm. Neun Fahrten lagen darunter. |
| [P5 vom 15.03.2026](../../planung/messprotokoll_phase5.md), 5.1 | 100 Messungen, Mittel 5,9 ms, p95 2,7 ms, Maximum 435,0 ms. Bisher PASS. | **Maximum verfehlt.** Schon der dokumentierte Spitzenwert verhindert ein positives Urteil. |
| [P5 vom 26.12.2026](../../validation/IT-09/20261226_1054/ergebnis.json), 5.1 | 100 Messungen auf dem Pi, Mittel 7,0 ms, p95 4,4 ms, Maximum 251,6 ms. Bisher PASS. | **Grenze eingehalten, Zuordnung offen.** Ohne Einzelpaare kein rückwirkendes PASS nach AP04. WLAN und Lastprofil fehlen. |

Die 348,2 ms aus P5 vom 26.12. betreffen den höchsten Stoppwert in zehn Totmannläufen von Test 5.3. Für diese Zeit gilt eine eigene Grenze von 500 ms.

## Korrekturen und Überarbeitung

1. **Ausgangsprüfung.** Alle vier ersten Gegenproben scheiterten am bisherigen Code. Er akzeptierte ein einzelnes Nav2-Ziel, 0,04 m und 0,08 rad bei IT-06, zehn Erfolge mit je 3 cm Versatz sowie 99 × 5 ms und 1 × 400 ms. Die alten Vergleiche im separaten Sammelbericht akzeptierten ebenfalls 0,04 m, 0,08 rad, 0,726 cm im Mittel trotz 3,18 cm Spitze sowie p95 von 5 ms trotz 400 ms Spitze.
2. **Navigation.** [nav_test.py](../../amr/scripts/nav_test.py) verlangt je Ziel den erfolgreichen Aktionsstatus und drei gültige TF-Abfragen. Die Gier wird zirkulär gemittelt. [nav_square_test.py](../../amr/scripts/nav_square_test.py) verwendet die Odometrie vor der Folgedrehung. [validation_results.py](../../amr/scripts/validation_results.py) prüft Reihenfolge und Vollständigkeit sowie jede Abweichung vor dem Runden. Ungültige Zahlen werden im JSON zu `null`. Der [ROS-Paketverweis](../../amr/pi5/ros2_ws/src/my_bot/my_bot/validation_results.py) nutzt dieselbe Quelle.
3. **Andocken.** [docking_test.py](../../amr/scripts/docking_test.py) übernimmt den vorzeichenbehafteten Messwert der Andockentscheidung direkt. Die 5 cm zur Erkennung von `DOCKED` bleiben vom 2-cm-Abnahmekriterium getrennt. Es zählt der größte Betrag. Ein Timeout zählt im Nenner als Fehlschlag. Ein fehlender Versuch oder ein fehlender Versatz bei Erfolg macht die Serie unvollständig. Standard bleiben zehn interaktive beziehungsweise drei automatische Versuche. Eine Kurzserie belegt nur ihren eigenen Umfang.
4. **Latenz.** [dashboard_latency_test.py](../../amr/scripts/dashboard_latency_test.py) ordnet Antworten über einen je Lauf eindeutigen geraden Geschwindigkeitssollwert zu. Bei 100 Befehlen mit 10 Hz liegen die Sollwerte zwischen 0,0400 und 0,0499 m/s. Die monotone Zeit läuft vom WebSocket-Versand bis zum Empfang des zugehörigen Twist auf `/cmd_vel`. Ein Nullbefehl zählt nie als Antwort auf die Testfahrt. Die erste passende Antwort bestimmt die Dauer. Doppelte und fremde Befehle verhindern PASS. Ab 500 ms ist die Antwort verspätet. `timeouts` zählt fehlende plus verspätete Antworten. Nach dem Stopp bleibt das Empfangsfenster noch 500 ms offen. Mittel und p95 sind Diagnosewerte.
5. **Ausgabe.** Die [Dashboard-Bridge](../../amr/scripts/dashboard_bridge.py) wertet den Rückgabecode aus. Die Tests ersetzen den gestarteten Prozess durch dessen mit simulierten Eingängen ermittelten Code und Text. Der [Sammelbericht](../../amr/scripts/validation_report.py) übernimmt die neuen Urteile und kennzeichnet fehlende Belege als ausstehend. Die eigenständige CLI speichert im Ergebnisordner, da der Skriptordner im Container schreibgeschützt ist. Bei offenen oder nicht bestandenen Kriterien liefert sie Code 1. Die Aufrufe stehen in den Anleitungen für [Phase 4](../../planung/testanleitung_phase4.md) und [Phase 5](../../planung/testanleitung_phase5.md).

**Iterationen.** Nach der ersten Korrektur bestanden 66 Fälle. Die Prüfung des Sammelberichts deckte fehlende Zuordnungen auf. Mit den historischen Daten und den nächsten darstellbaren Werten jenseits der Grenze bestanden 69 Fälle auch nach der Namensüberarbeitung. Zwei zusätzliche Gegenproben zeigten, dass ein Marker bei 60,00 und 60,01 s noch den achten Erfolg liefern konnte. Ab 60 s hat nun der Timeout Vorrang. Bei 59,99 s zählt der Erfolg. Damit bestanden 72 Fälle. Zwei echte CLI-Aufrufe des Sammelberichts lieferten zunächst fälschlich Code 0. Die Korrektur und die Prüfung auf gekürzte Daten ergaben 75 bestandene Fälle. Verbindungsabbruch, fehlende TF-Abfrage und Positivkontrolle des Sammelberichts mit begrenztem Prüfkatalog erweiterten den Stand auf 78.

**Vier [Projektleitfäden](konventionen/).** Englische Bezeichner in `snake_case` tragen die Einheit, etwa `position_error_m`, `yaw_error_rad`, `lateral_offset_cm`, `started_at_s` und `max_latency_ms`. Deutsche Docstrings und Kommentare erklären Messpunkt und Fehlerreaktion. Bestehende JSON-Schlüssel wie `xy_error` und `lat_versatz_cm` bleiben lesbar. Das neue Gesamturteil nutzt `complete`, `all_passed` und `result`. Der globale Typcheck fand zunächst Konflikte zwischen direktem Skriptimport und ROS-Paketimport. Beide Einstiege sind jetzt getrennt und getestet. C- und C++-Quellen wurden nicht geändert. Neue Doxygen-Kommentare waren daher nicht erforderlich.

<a id="loopback"></a>

## Lokale Integration mit ROS 2 Jazzy

[validation_latency_loopback.py](../../tests/validation_latency_loopback.py) startet im netzlosen Docker-Container den WebSocket-Handler auf Loopback, die Dashboard-Bridge, die Sicherheitslogik und den tatsächlichen Empfänger. Nur die Sicherheitslogik veröffentlicht auf `/cmd_vel`. Kante und Abstand sind simuliert. Der Test endet beim ROS-Empfänger. Es existiert keine Anbindung an einen Antrieb.

| Eingang | Erwartung | Letzter Lauf |
|---|---|---|
| Freier Weg, 100 Befehle | Alle zugeordnet und Maximum < 300 ms | 100/100, Maximum 5,017209 ms, keine doppelten, fremden, verspäteten oder fehlenden Antworten |
| Simulierte Kante, drei Befehle | Alle gesperrt, kein PASS | 0/3, drei fehlend, drei Zeitüberschreitungen, unvollständig |

Die Maxima der beiden vorherigen lokalen Läufe lagen bei 6,354083 und 4,376750 ms. Die Werte beschreiben ausschließlich den Testaufbau. Twist hat keine Sequenznummer. Die Zuordnung setzt eine einzelne Steuerquelle und unveränderte Sollwerte voraus. Es gibt keinen Beleg für parallel sendende Quellen oder eine unveränderte Ende-zu-Ende-Latenz am Fahrzeug. Das Messprogramm verwendet monotone Sendezeitstempel in ns und den monotonen Empfangszeitpunkt des Callbacks in Sekunden. Die Nachkommastellen der berechneten Differenz sind keine Angabe zur Messgenauigkeit. IT-05, IT-06 und IT-07 wurden im Container zusätzlich als ROS-Knoten initialisiert und ohne Messfahrt geschlossen.

## Prüfstand und Wiederholung

**Prüfer** Codex am 27.12.2026 auf dem lokalen Mac, macOS 27.3.1 arm64, Python 3.14.11, pytest 9.1.1, Ruff 0.9.10, mypy 2.4.1. ROS-Container mit Python 3.12.3 und OpenCV 4.6.0. Git `main` auf `86cebc81fe613c2ecda03ffcf2b67021431beaa2` zuzüglich der lokalen Arbeiten AP00–04. Die Eingangsstände von AP00–03 wurden beibehalten. Es gab keinen Firmwarebuild für AP04.

| Letzter Prüflauf | Ergebnis |
|---|---|
| Gezielte Tests | 78/78 bestanden, keine ausgelassen. In der Gesamtzahl für Python enthalten. |
| `make check` | Ruff einschließlich Formatprüfung, mypy, CAN-Codevergleich, clang-format, clang-tidy und vier Host-Builds bestanden |
| `make konventionen` und Einzelprüfungen | 25/25 Selbsttests und beide Dateiprüfungen für alle neun bearbeiteten Python-Dateien bestanden |
| `make test` auf dem Mac | Python 525 bestanden, 0 fehlgeschlagen. Neun Tests für `/proc` und zehn ROS-Tests plattformbedingt ausgelassen. |
| `make test-linux` | Alle 19 ausgelassenen Fälle im Container bestanden, davon neun `launch_guard` und zehn `lifecycle_start` |
| C und C++ im selben Gesamtlauf | C17 und C23 jeweils 6/6, C++17 und C++20 jeweils 36/36 |
| Dokumentation | MkDocs mit `--strict` bestanden. Lokale Planverweise und Tabellen zusätzlich geprüft. |

Die Befehle laufen aus dem Projektstamm in zsh. Die abschließende Prüfsumme über die neun Quell- und Testdateien lautet `22b9cbdca083d397ef7b3c34ab0f019794026a4bac77b59d755a9556ff547df2`.

```sh
.venv/bin/python -Bm pytest -q --tb=short tests/test_validation_outcomes.py
make check
make konventionen
for file in amr/scripts/{nav_test,nav_square_test,docking_test,dashboard_latency_test,dashboard_bridge,validation_results,validation_report}.py tests/test_validation_outcomes.py tests/validation_latency_loopback.py; do echo "$file"; make check konventionen SRC="$file"; done
AMR_FACHBIBLIOTHEK="$HOME/daten/Fachbibliothek" make test
image=sha256:4bd9b49ac82f9498c00d04542122c9207bfe90841a5677954ca541173fb6680a
make test-linux IMAGE="$image"
.venv/bin/mkdocs build --strict --site-dir "$(mktemp -d)"
git diff --check
shasum -a 256 amr/scripts/{nav_test,nav_square_test,docking_test,dashboard_latency_test,dashboard_bridge,validation_results,validation_report}.py tests/test_validation_outcomes.py tests/validation_latency_loopback.py | LC_ALL=C sort -k 2 | shasum -a 256
```

Separater Lauf für 5.1 mit dem oben angegebenen lokalen Image. Der Container erhält nur die aufgeführten Dateien, keine Geräte und keine Netzverbindung nach außen.

```sh
COPYFILE_DISABLE=1 tar --no-xattrs -chf - \
  amr/pi5/ros2_ws/src/my_bot/my_bot/{__init__,amr_utils,cliff_safety_node,dashboard_bridge,dashboard_latency_test,docking_test,nav_square_test,nav_test,validation_results}.py \
  tests/validation_latency_loopback.py |
docker --context desktop-linux run --pull=never --rm --network none -i --entrypoint bash "$image" -c '
  mkdir /tmp/ap04 && cd /tmp/ap04 && tar xf - && source /opt/ros/jazzy/setup.bash || exit 1
  export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
  export PYTHONPATH="/tmp/ap04/amr/pi5/ros2_ws/src/my_bot:$PYTHONPATH"
  /opt/amr_venv/bin/python -B -c "from my_bot import docking_test, nav_test, nav_square_test" || exit 1
  timeout 35s /opt/amr_venv/bin/python -B tests/validation_latency_loopback.py'
```

**Rückblick.** Die bisherigen Mittelwerte verdeckten einzelne Grenzverletzungen. Unabhängige Vergleiche im Sammelbericht konnten ein Fehlurteil erneut erzeugen. Je Prüfprogramm entscheidet jetzt eine Auswertung über die vollständige Messreihe. Ein Grenztest und eine absichtlich fehlende Messung müssen bis zur letzten Ausgabe nachprüfbar bleiben.
