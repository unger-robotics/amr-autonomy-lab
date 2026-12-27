# AP07 · IT-10 und passive CAN-Diagnose

**27.12.2026 · [Arbeitsauftrag B6](arbeitsplan-korrekturen.md#ap07) · [Prüfplan](pruefplan-ap07.md) · [Datenformat und Messpunkte](../validation.md#it-10) · [AP06](bericht-ap06.md)**

**Lokal geprüft.** IT-10 vergleicht zwei getrennte Datenspuren über den gemeinsamen Quellzyklus. Die passive Brücke publiziert auf eigenen Topics und sendet keine Servokommandos. Die Empfangsdiagnose wurde mit einer virtuellen Uhr und anschließend über ROS 2 geprüft. Die neuen Builds wurden nicht geflasht. **AP08 wurde nicht begonnen.** G1, K3 und die Fahrfreigabe bleiben offen.

## Ergebnis für die Anforderungen

| ID | Befund | Ausstehender Beleg |
|---|---|---|
| NFA-16 | Direkte Werte, Zustände, Quantisierung und Orientierung mit Testdaten geprüft | Zwei getrennte, eindeutig zugeordnete Originalspuren. Bei fehlender Referenz bleibt das Signal offen. |
| NFA-20 | Je Signal Median ≤ 25 ms und p95 ≤ 60 ms an den Grenzwerten getestet | Eingang auf derselben Pi-Uhr, Bestätigung der Kriterien für langsame Signale und realer Messumfang |
| SA-15 | `/can/health` über ROS 2 mit 2 Hz Sollrate und zwölf Empfangsaltern geprüft | CAN-Controller, Fehlerfilter und Veröffentlichungsrate am Pi unter Last |
| SIA-18 | Beide ECUs getrennt, Ausfall, gemeinsamer Ausfall und Wiederkehr geprüft | Drei Perioden bleiben Vorschlag. Die Zeit bis zur tatsächlichen Meldung einschließlich Timer und Last messen. |

NFA-16 und NFA-20 bleiben **nicht nachgewiesen**. SA-15 und SIA-18 stehen auf **umgesetzt, Nachweis offen**. NFA-15 erhält aus AP06 einen Teilnachweis für A1. Die Anforderungsliste weist weiter 33 von 91 als erfüllt aus, darunter 27 von 70 MUSS. Die Korrekturen ergänzen den gemeinsamen Arbeitsentwurf L1 1.17 und Phasenplan 2.10. Die K-Pakete behalten ihren bisherigen Status.

## Überarbeitung in Schritten

1. **Ausgangsfehler.** Für einen konstanten Wert mit 20 ms Periode und einer Verzögerung von 20 ms fällt die Ankunft auf den Nachbarzyklus. Ein Vergleich allein nach der Ankunft könnte 0 ms melden. Zuerst fehlte das Auswertemodul. Auch die Gegenproben für passive Brücke und Fehlerframes schlugen am alten Stand fehl.
2. **Messpunkt.** [Quellmarken](../../amr/mcu_firmware/common/source_trace.hpp) im optionalen Messbuild verbinden IMU- und Batteriezeitstempel, Entfernung, Kantenprobe und Odometrie mit beiden Sendeversuchen. Die Quelle der Entfernung wird beim Abschluss der Messung markiert. Der Odometrieschlüssel gehört zum geschützten Zustandsabbild. Ein nachgeholter Stopp mit abweichendem Zustand darf nicht den aktuellen Messschlüssel tragen. Die normale Firmware fügt keine Frames hinzu.
3. **Auswertung.** [can_shadow_test.py](../../amr/scripts/can_shadow_test.py) gruppiert nach Lauf, Signal, ECU-Start und Quellzyklus. Jede Spur hat eine feste Rolle. Die DBC-Signalnamen identifizieren die zugehörigen Kennungen. Zeitstatistik und Werteprüfung sind getrennt. Direktwerte werden exakt und Stufen mit Dezimalarithmetik verglichen. Die Orientierung wird zusätzlich per Quaternion und Winkelumlauf geprüft.
4. **ROS.** Im gemeinsamen Launch mit Sensor-Agent setzt `use_can:=True` den Parameter `passive`. Die Ausgänge liegen unter `/can/`. Das Servo-Abonnement entfällt, die Rückruffunktion sperrt 0x150 zusätzlich. Der aktive Einzelbetrieb bleibt kompatibel. Ein Regressionstest zeigte, dass auch ungültige Längen im Empfangszähler bleiben müssen. Nur zulässige Datenframes erneuern das Empfangsalter. Fehler-, RTR- und erweiterte Frames werden separat behandelt.
5. **Konventionen.** Englische Bezeichner mit Einheiten wie `received_at_us`, `source_rad` und `last_seen_ns`. Deutsche Docstrings und Doxygen-Verträge. Die vier [Leitfäden](konventionen/) und der [Ablauf ab AP00](arbeitsplan-korrekturen.md#ap00) gelten weiterhin. Die ROS- und DBC-Namen bleiben bestehen.

## Gezielte Tests

| Probe | Beobachtet |
|---|---|
| 20 konstante Werte, Verzögerung ein Takt | 20 eindeutige Paare. Median und p95 jeweils 20 000 µs |
| 25 gegenüber 20 Hz mit veränderlichen Werten, vertauschter Reihenfolge und einem Duplikat | 4 eindeutige Paare, 15 fehlende CAN- und 20 fehlende Referenzgegenstücke. 1 doppelter CAN-Eintrag, 3 verworfene Zeilen einschließlich der Gegenstelle. INCOMPLETE |
| Falsche Quelle, falsche Uhr, anderer Start, negativer Zeitpunkt, fehlender Schlüssel, nicht endlicher Wert | Kein PASS |
| Direkte Floatwerte und Zustände | Abweichung erkannt, auch bei 0,50000001 gegenüber 0,5 |
| Quantisierte Werte | 0 und 1 Stufe bestehen. 2 Stufen scheitern, auch bei negativen Werten |
| Orientierung an ±π | Umlauf korrekt, fehlender direkter Winkel offen, widersprüchliche Orientierung FAIL |
| 25 000 und 25 001 µs Median, 60 000 und 60 001 µs p95 | Jeweils PASS an der Grenze, FAIL darüber |
| Ein verspätetes Paar unter 21 | 21 in der Zeitstatistik, 20 im Wertevergleich, 1 separat ausgeschlossen |
| Batterie 2 Hz, Abschaltung 1 Hz mit Zusatzereignis | 40 und 21 zugeordnete Werte. Fehlende Leistung ergibt keinen Nullfehler. |
| 19 eindeutige Paare | INCOMPLETE nach der vorläufigen Mindestzahl 20 |
| Heartbeats erstmals fehlend, vor und auf der Frist, Wiederkehr | WAITING, OK bzw. ECU_LOST je Knoten. Bus-Off bleibt bis zur Neustartmeldung sichtbar. |
| Passiver Betrieb | Keine Ausgabe auf den fünf Referenz-Topics, kein Servo-Abonnement, kein Versand bei direktem Aufruf |

**ROS-2-Gegenprobe.** Im lokal vorhandenen Container ohne externes Netzwerk wurden nur SocketCAN und die beiden Steuergeräte durch ein lokales Datagrammpaar und Testdaten ersetzt. Der eigentliche Knoten und ein separater ROS-Empfänger liefen mit Python 3.12.3. [Der Test](../../tests/can_health_loopback.py) empfing in 5,5 s elf Diagnosen, größte Lücke 0,500 s. Der Sensorknoten fiel aus und kehrte zurück. Der Fahrkern blieb erreichbar. Die Warn- und Fehlerpfade des physischen Buscontrollers sind dadurch nicht belegt.

## Gemeinsame Schlussprüfung AP06 und AP07

Mac arm64 auf Basis von `86cebc8` mit AP00 bis AP07. Die Zahlen der Teilprüfungen überschneiden sich mit dem Gesamtlauf.

| Prüfung | Resultat |
|---|---|
| `make test` mit lokalem `AMR_K2B` und Fachbibliothek | 649 Python-Tests bestanden. 9 für `launch_guard` und 10 für `lifecycle_start` auf dem Mac ausgelassen. |
| `make test-linux` im isolierten Container | Alle 19 ausgelassenen Tests bestanden. |
| `make check`, `make konventionen`, `make asan` | Ruff, mypy, clang-format, clang-tidy, Generatvergleich und 25 Selbsttests bestanden. Je 8 Tests in C17/C23 und 38 in C++17/C++20 erfolgreich, auch mit ASan/UBSan. |
| Gezielte Wiederholung nach der letzten Korrektur | 214 Python-Tests für CAN, Firmware und Rückverfolgbarkeit bestanden. 19 unterschiedliche Python-Dateien im expliziten Typcheck ohne Fehler. |
| `scripts/check_traceability.py --todo …` | 91 Anforderungen, 70 MUSS, 43 Ausbau-IDs, 62 Zuordnungen, 38 Testfälle, 33 ROS-Einstiege. IT-10 ist ein eigenständiges Offline-Werkzeug. |
| `mkdocs build --strict` und `git diff --check` | Bestanden. |

```bash
.venv/bin/python -Bm pytest -q tests/test_can_{shadow,health,bridge}.py
# Im ROS-2-Container mit initialisierter ROS-Umgebung und lokaler Discovery
PYTHONPATH="amr/scripts:$PYTHONPATH" python3 tests/can_health_loopback.py
```

### Lokale Firmware-Builds

PlatformIO hat Fahrkern und Sensorbasis je einmal regulär und einmal mit `PLATFORMIO_BUILD_FLAGS=-DAMR_IT10_TRACE` übersetzt. Die Prüfsummen identifizieren die lokalen Binärdateien des jeweiligen Laufs. Alle vier Builds blieben auf dem Mac.

| Knoten | Variante | SHA-256 von `firmware.bin` |
|---|---|---|
| drive_node | normal | `ad72468aad3fdd0e4df1f73cf29277b1c9791cc03dc8f2c27ef1edf12f2ef868` |
| drive_node | Messbuild | `8a8a9a7b32efe6727509c0d4869b3285f149ecbad7cbb923f69d3d434777cb0b` |
| sensor_node | normal | `f44a27ef2147d5b18a91eef4f86ee34b9b317548d71ab325afee426d09832db2` |
| sensor_node | Messbuild | `ad6205dad2834bc6e67c911738ab258f763e5ddcd9b810555355286d44295034` |

## Grenzen des Nachweises

Der Trace speichert je Pfad nur die letzten 256 Sendeversuche. Er ändert das Transportformat nicht. Die unabhängige Zuordnung der Sendeversuche zu den wirklichen Eingängen am Pi ist am Fahrzeug noch zu belegen. Das Werkzeug akzeptiert dafür getrennte, markierte JSONL-Dateien. Es rekonstruiert keine fehlenden Schlüssel aus alten Bags. Zur Abnahme fehlen außerdem der vereinbarte Pflichtumfang, die Bestätigung der drei Heartbeat-Perioden und die Messungen unter Zielbedingungen. Die hier gewählten 20 Paare, die Orientierungstoleranz und die Behandlung unvollständiger Spuren sind lokale Arbeitsregeln.

**Erkenntnis.** Der Test mit konstantem Signal zeigt, weshalb die Herkunft eines Messwerts vor der Übertragung feststehen muss. Erst dann lässt sich seine Laufzeit unabhängig vom Zahlenwert beurteilen.
