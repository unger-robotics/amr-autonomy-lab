# AP03 · Betriebsarten, Stoppzeiten und Akkuschutz

**Prüfbericht 1.0 vom 27.12.2026 · AP03a–c lokal geprüft · AP03d und OP-13 offen**

[Arbeitsauftrag B7](arbeitsplan-korrekturen.md#ap03) · [Prüfplan mit Messpunkten](pruefplan-ap03.md) · [L1 1.16](../anforderungsliste-L1.md) · [Phasenplan 2.9](phasenplan-v2.md) · [Verzahnung 1.21](verzahnung-leitbuch-winner.md)

## Ergebnis und Grenzen

| Teil | Lokales Ergebnis | Offene Abnahme |
|---|---|---|
| AP03a | Quellen und Übergänge der fünf Modi als Testmodell geprüft. Die serielle Firmware sperrt ab 500 ms. Nach Ausfall des zuvor empfangenen Kantensignals sperrt sie alle Richtungen. | K4/K5, IT-11 am Zielsystem einschließlich Notstopp und Wiederanlauf |
| AP03b | Beide internen Watchdogs reagieren ab Vergleich 50. Die Warn-LED bleibt bei Stillstand von Core 1 an. SIA-07 begrenzt die Stellgröße pro Rad. | Wirkung an den Pins, reale Zeitdauer, Verhalten beider Kerne unter Last |
| AP03c | Messstrecken und Entscheidungsregeln festgelegt. Taktversatz und acht historische Datensätze geprüft. | Synchronisierte Messungen, PWM-Ausgänge, mechanischer Stillstand und aktueller Bremsweg |
| AP03d | Packmessung, Einzelzellüberwachung, geordnetes Herunterfahren und Lasttrennung getrennt bewertet. Fehlerfälle synthetisch geprüft. | **OP-13 bleibt offen.** Fachprüfung, Schutzschaltung und Nachweise fehlen. |

Die Änderungen liegen im lokalen Arbeitsverzeichnis des Mac. Es gab keinen Firmware-Upload, keinen Zugriff auf Pi oder Fahrzeug und keine reale Fahrt. Betriebsarten und CAN-Fahrbefehle bleiben in der laufenden Firmware unverändert. Kein Commit, kein Push. AP04 wurde nicht begonnen.

**Keine Freigabe für Akku- oder Fahrbetrieb.** Bei abgeklemmtem Akku am Labornetzteil entfällt nur die Bedingung OP-13. Prüfstand und Fahrversuche brauchen weiterhin die vorgesehene Freigabe. Die Ergänzung von G3 um IT-11 bleibt ein Vorschlag.

## Änderungen und Gegenproben

Der [Prüfplan](pruefplan-ap03.md) entstand vor dem ersten Eingriff in die Firmware. Ausgangsprüfung auf dem Mac mit 27/27 C++17-Tests und 19/19 Python-Tests zu Zeitkette und Firmware.

| Schritt und Beleg | Vor der Korrektur | Lokales Ergebnis |
|---|---|---|
| SIA-04 · [Fahrkern](../../amr/mcu_firmware/drive_node/include/drive_safety.hpp) | Der Vergleich `> 500` ließ einen Befehl im Alter von genau 500 ms noch zu. Ein Bestandstest schrieb das alte Verhalten fest. | 499 ms frei, 500 und 501 ms gesperrt. Wiederanlauf erst nach neuer Befehlsfolge. Auch beim Überlauf der Millisekundenuhr geprüft. |
| SIA-05 · [gemeinsamer Watchdog](../../amr/mcu_firmware/common/core_watchdog.hpp) | Das ursprüngliche Zählverfahren löste in beiden Knoten erst bei 51 aus. Zusammen mit SIA-04 scheiterten drei der ersten 32 C++17-Tests. | 49 frei, 50 und 51 Alarm. Der Zähler bleibt am Grenzwert stehen. Jede Änderung einschließlich Überlauf setzt die Folge zurück. Danach 32/32. |
| SIA-07 · [PWM-Umrechnung](../../amr/mcu_firmware/drive_node/include/motor_pwm.hpp) und [Endstufe](../../amr/mcu_firmware/drive_node/include/robot_hal.hpp) | Ein temporärer Test mit simulierten Ausgängen und Float-Cast-Sanitizer meldete bei `1e30` eine unzulässige Umwandlung von `2.55e32` in `int16_t`. | Zuerst endliche Werte prüfen und begrenzen, dann umwandeln. ±0,079 ergibt 0, ±0,08 ergibt ±35, ±0,5 ergibt ±127 und ab Betrag 1 maximal ±255. NaN und Unendlich ergeben 0 am betroffenen Rad. Beide Richtungen geprüft. 34/34 nach Überarbeitung. |
| SIA-04/12 · [Fahrkerntests](../../tests/gtest/drive_test.cpp) | Die bisherigen Einzelwerte deckten den Versatz zum Grundtakt unvollständig ab. | Für alle zehn ganzzahligen Taktlagen reagiert der erste fällige 10-ms-Grundtakt. Im Modell nach 200–209 ms beim Kantenverlust und 500–509 ms beim Befehlsverlust. Danach 35/35. |
| SIA-05 · [Warn-LED](../../amr/mcu_firmware/sensor_node/include/sensor_status_led.hpp) und [Sensortests](../../tests/gtest/sensor_test.cpp) | Bei stehendem Core 1 überschrieb das reguläre Blinken die Warnung beim 84. Vergleich. Die Gegenprobe verwendete die beiden ursprünglichen Schleifenabschnitte mit simuliertem Ausgang. | Der Alarm hat Vorrang. Vergleich 49 noch aus, 50 bis 140 lückenlos an. Bei wiederkehrendem Fortschritt zwei normale Pegelwechsel in 42 Durchläufen. Abschließend 36/36. |

Der [Fahrknoten](../../amr/mcu_firmware/drive_node/src/main.cpp) schreibt bei internem Alarm beide Motoren auf null. Der [Sensorknoten](../../amr/mcu_firmware/sensor_node/src/main.cpp) zeigt den Alarm an. Die 50 Vergleiche zählen Aufrufe auf Core 0. Die Dauer hängt unter anderem von der Kommunikation ab. Die Prüfung deckt weder einen blockierten Core 0 noch eine unabhängige Lasttrennung ab. CAN-Heartbeats 0x1F0 und 0x2F0 bleiben eigene Signale.

SIA-07 ist im lokalen Entwurf als PWM-Begrenzung gefasst. Eine garantierte Begrenzung von Fahrgeschwindigkeit oder Gierrate würde eigene Grenzwerte und Messungen erfordern. Die Nachricht 0x220 behält den PID-Wert vor der Totzone. Bei einem Stellwert von 0,08 meldet sie 20, die Endstufe erhält 35. Ein Messgerät am PWM-Ausgang bleibt erforderlich.

## AP03a · Betriebsarten

Das [Python-Testmodell](../../tests/test_safety_contract.py) prüft 25 Moduspaare, jeweils in Fahrt und im Stillstand sowie mit und ohne Bestätigung. Es hat keine Verbindung zu Aktoren. Folgende Regeln sind der lokale Entwurf für K5.

| Modus | Wirksame Befehle | Verhalten |
|---|---|---|
| SERIAL_REFERENCE | nur seriell | Frist 500 ms |
| CAN_SHADOW | nur seriell | Frist 500 ms. Ausfall der CAN-Befehle nur diagnostizieren. |
| CAN_PRIMARY | nur CAN | Frist 300 ms. Vor der ersten Fahrt frische Kantenfreimeldung verlangen. |
| SERVICE | keine | Antrieb gesperrt. Wechsel nur über SERIAL_REFERENCE im Stillstand. |
| FAILSAFE | keine | Nach Wegfall der Ursache ausdrücklich einen Fahrmodus bestätigen und einen frischen Befehl verlangen. |

Fremde Befehle verlängern keine Frist. Bei Timeout, Notstopp oder Kantenverlust bleibt FAILSAFE auch bei frischen Eingangsdaten erhalten. Ein zyklischer Nullbefehl nach D-11 bleibt ein gültiger CAN-Befehl. Die Gegenprobe umfasst 20 Sendephasen und zehn Prüfphasen. Sie simuliert ausschließlich die zeitliche Zuordnung. Tatsächliche Übertragungszeiten stehen aus.

Im seriellen Bestand bleibt die CAN-Ausfallüberwachung vor dem ersten 0x120 inaktiv. Eine fehlende Batteriefreigabe sperrt trotzdem. Nach Aktivierung sperren ungültige Länge, ein positiver Code und ein Alter ab 200 ms. Vorwärts, rückwärts und beide Drehrichtungen sind geprüft. Nach Freimeldung bleibt die zuletzt gesperrte Befehlsfolge gesperrt. Der im Zielmodell geforderte explizite Moduswechsel ist noch nicht implementiert.

## AP03c · Bewertung der Messdaten

| Nachweis | Befund | Entscheidung |
|---|---|---|
| SIA-01 · T-07 | 1,9 / 1,8 / 1,1 ms vom Eingang `/cliff` bis zum Nullbefehl auf dem Pi | Historischer ROS-Teil unter 50 ms. Der Bremsweg von 1,0 cm stammt aus März 2026 mit älterer Firmware. Aktueller Bodenversuch offen. |
| SIA-03 · IT-08 | `f43b_1`, `f43b_4`, `f43b_5` meldeten 0x220 null nach 0,4 / 17,4 / 72,5 ms | Das 80-ms-Raster und der andere Endpunkt erlauben kein Urteil zur direkten Sperrentscheidung unter 20 ms. |
| Abbrüche | `f43b_2` und `f43b_3` zeigten nach erneut freier Kante und fortlaufenden Befehlen wieder Bewegung. | Beide separat gezählt, kein bestandener Wiederanlauftest. |
| SIA-12 · IT-11 | `f43c_1` bis `f43c_3` jeweils 242,4 ms bis zur Nullmeldung in gleicher Taktlage | Teilbeleg. Das damalige Prüfskript verwendete 310 ms. Die L1-Grenze von 250 ms bis PWM null bleibt offen. |
| SIA-17, NFA-18 | 521 ms bis zur Nullmeldung in einem älteren Lauf mit 100-ms-Raster | Offen sind insbesondere die Messung mit und ohne ausbleibende `/odom`-Bestätigung, die Phasenvariation und der mechanische Stillstand. |

[Originalprotokoll](../../validation/Stoppzeiten/README.md) · [Acht Rohdatensätze](../../validation/Stoppzeiten/20261227/laeufe.json) · [Hardware und frühere Messungen](../reference/hardware-software.md) · [Zeitkettentests](../../tests/test_zeitkette.py)

Für die Abnahme sind ein gemeinsamer Zeitbezug, höchstens 10 ms Auflösung und eine bezifferte Messunsicherheit nötig. Der Prüfplan enthält zusätzlich die strengeren Messziele, die beiden Endpunkte des Notstopps SIA-13 und alle Abschalt- und Auslaufgrenzen. Synthetische Messintervalle direkt an strikten und inklusiven Grenzen, unzulässige Werte und fehlende Unsicherheit sind geprüft. Es wurde keine Zeit am realen Fahrzeug neu gemessen.

## AP03d · Verbleibende Sperre für den Akkubetrieb

Die [Messlogik](../../amr/mcu_firmware/sensor_node/include/sensor_bus.hpp) sperrt bei weniger als 9,5 V, einem Messfehler oder einem Alter ab 150 ms. Genau 9,5 V löst allein keinen neuen Stopp aus. Genau 9,8 V unterbricht die Erholungsfolge. Drei frische Werte über 9,8 V sind nötig. [Bestandstests](../../tests/firmware/sensor_node.cpp) und neue Tests decken Ausfall, Erholung und die Altersgrenze 149/150 ms ab. Die Wirkung bei blockiertem I²C am Servoausgang bleibt offen.

Das Datenblatt nennt 2,65 V als Entladeschlussspannung der einzelnen Zelle. Die Sicherheitshinweise fordern eine Abschaltung oberhalb dieses Wertes. [Samsung SDI, INR18650-35E, Version 1.1, § 3.9 und „Electrical misusage“](https://www.rotorama.com/assets/docs/ba29a66a1bcc15fbb46af8996fa3399d/30765-1/en-datasheet-18650-35e-2_690086b5cc535.pdf#page=3)

Die [Akkudokumentation](../../hardware/docs/samsung-inr18650-35e-3s-dokumentation.md) enthielt abweichende Empfehlungen. 7,5 V als Nullpunkt der Ladezustandsanzeige, 7,95 V als Rechensumme und 9,0 V als früherer Shutdown-Planwert erhalten keine Abschaltfreigabe. Die Firmware enthält keine neue Schwelle. Die synthetischen Zellsätze 3400/3400/3400 mV und 2600/3800/3800 mV zeigen beide 10 200 mV am Pack. Eine Summenmessung kann die schwache Zelle hier nicht erkennen.

Die Modelltests werten fehlende Zellwerte, fehlende Packspannung, ausbleibende Pi-Bestätigung und fehlenden Trennnachweis getrennt aus. Es fehlt eine fachlich bestätigte Schutzkette mit Toleranzen, Fristen, unabhängiger Einzelzellüberwachung, Lasttrennung bei ausgefallenem Pi, Reststrommessung und Wiederanlaufsperre. SIA-09 bleibt **nicht umgesetzt**.

## Stand der Anforderungen

L1 1.15 führte 41 von 91 Anforderungen als erfüllt. Der lokale Entwurf 1.16 führt SIA-01 als teilweise erfüllt und SIA-04, SIA-07 und SIA-08 als umgesetzt mit offenem Nachweis. Die Zählung aller 91 Einzelzeilen ergibt 37 erfüllt, 5 teilweise erfüllt, 9 umgesetzt mit offenem Nachweis, 6 teilweise umgesetzt, 5 nicht nachgewiesen, 0 nicht erfüllt und 29 nicht umgesetzt. 31 von 70 MUSS-Anforderungen sind als erfüllt ausgewiesen. Die Änderung betrifft die Nachweislage. Die alten Messprotokolle sind unverändert.

## Prüfprotokoll und Reproduktion

Codex, 27.12.2026, macOS 27.3.1 arm64, Python 3.14.11, Apple Clang 21.0.0, LLVM 23.1.8, Doxygen 1.18.0 und PlatformIO 6.2.0 mit Espressif32 6.13.0. Basis ist `main` bei `86cebc81fe613c2ecda03ffcf2b67021431beaa2` einschließlich der lokalen Vorarbeiten AP00 bis AP02.

| Prüfung | Abschluss |
|---|---|
| Python-Schwerpunkt | 23 Modell- und Messdatentests, 10 Zeitkettentests, 9 Firmwaretests und 12 Verzahnungstests. 54/54 bestanden. |
| Python-Gesamtlauf | 447 bestanden auf macOS. 19 dort plattformbedingt ausgelassen. Im lokalen Jazzy-Container mit Python 3.12.3 und ohne Netzwerk 9/9 Launch-Guard und 10/10 Lifecycle bestanden. Insgesamt 466 verschiedene Fälle, die 54 sind enthalten. |
| C und C++ | C17 und C23 je 6/6. C++17 und C++20 je 36/36. Mit AddressSanitizer und UndefinedBehaviorSanitizer dieselben Ergebnisse. |
| Qualität | `make check` bestanden. Ruff und Formatierung 78 Dateien, mypy 68, clang-format 39. clang-tidy und CAN-Generatorvergleich ohne Fehler. 25/25 Konventions-Selbsttests. |
| Dokumentation | Strenger MkDocs-Build, lokale Planverweise, Zählung der L1-Status und `git diff --check` geprüft. |
| Firmware | Beide ESP32-S3-Builds erfolgreich in einem eigenen temporären Bauverzeichnis. Basisversionen 4.3.0 und 3.4.1 unverändert. Die Prüfsummen identifizieren die lokalen Builds. |

Die [vier Konventionen](konventionen/) wurden auf die bearbeiteten Stellen angewandt. Interne Namen wie `received_at_ms`, `velocity_x_mps`, `yaw_rate_radps` und `motor_limit_pct` benennen Messgröße und Einheit. Die internen C++-Aufrufer wurden gemeinsam umgestellt. Bestehende HAL-Einstiege `setMotors` und `readEncoders`, ROS-Namen, CAN-IDs und Datenformate blieben erhalten. Neue Python-Funktionen haben deutsche Google-Docstrings. Die Header erklären Einheiten und Fehlerverhalten mit Doxygen.

Die Einzelprüfungen `make check SRC=…` und `make konventionen SRC=…` bestanden für die vier isoliert übersetzbaren C++-Header und die geänderten Testdateien. Für GoogleTest wurden die Homebrew- und CAN-Include-Verzeichnisse ergänzt, für `sensor_test.cpp` zusätzlich `knoten=sensor_node`. Bei den beiden Arduino-Einstiegen wurde das Format geprüft und mit dem Zielcompiler gebaut. Für `robot_hal.hpp` wurde Doxygen separat mit leer definiertem `IRAM_ATTR` geprüft. Der erste Aufruf über pipx fand PyYAML nicht. Die vorhandene PlatformIO-Umgebung unter `$HOME/.platformio/penv` enthielt die Abhängigkeiten.

```sh
AMR_FACHBIBLIOTHEK="$HOME/daten/Fachbibliothek" .venv/bin/python -Bm pytest -q -rs \
  tests/test_safety_contract.py tests/test_zeitkette.py tests/test_firmware.py tests/test_verzahnung.py
make check
make konventionen
make asan
AMR_FACHBIBLIOTHEK="$HOME/daten/Fachbibliothek" make test
make test-linux IMAGE=sha256:4bd9b49ac82f9498c00d04542122c9207bfe90841a5677954ca541173fb6680a

work_dir="$(mktemp -d)"
.venv/bin/mkdocs build --strict --site-dir "$work_dir/site"
export PATH="$HOME/.platformio/penv/bin:$PATH"
export PLATFORMIO_SETTING_ENABLE_TELEMETRY=no PIP_NO_INDEX=1
for node in drive_node sensor_node; do
  PLATFORMIO_BUILD_DIR="$work_dir/build-$node" pio run -d "amr/mcu_firmware/$node" -e "$node"
  shasum -a 256 "$work_dir/build-$node/$node/firmware.bin"
done
git diff --check
```

| Artefakt | SHA-256 dieses Laufs |
|---|---|
| Drive, firmware.bin | `fcafb7a1f88fca3d93dbfe75fdd4f06c5044c7108c7015b49fd0619b34eb5420` |
| Sensor, firmware.bin | `09cf664eff613c1656f9868480a56bddc5a99537b3e55017a9fd8b686d4fd662` |
| Elf Code- und Testdateien, sortierte Prüfsummenliste | `f1e10ec618437a0b93b79ba68f46a1d8648ca79ed23e71abc73a0a38fc0a68ac` |

Die Prüfsumme über die Quellen lässt sich in zsh aus dem Projektstamm bilden.

```sh
shasum -a 256 amr/mcu_firmware/{common/core_watchdog.hpp,drive_node/include/{drive_safety,robot_hal,motor_pwm}.hpp,sensor_node/include/sensor_status_led.hpp,{drive,sensor}_node/src/main.cpp} tests/firmware/drive_node.cpp tests/gtest/{drive,sensor}_test.cpp tests/test_safety_contract.py | LC_ALL=C sort -k 2 | shasum -a 256
```

**Rückblick.** Die ursprünglichen Vergleiche verschoben beide Reaktionen um einen Schritt. Ein Test unmittelbar vor, auf und nach der Grenze macht die Entscheidung sichtbar. Der LED-Fehler zeigte außerdem, dass ein korrektes Alarmflag allein die Ausgabe noch nicht sichert. Der Test beobachtet deshalb den letzten geschriebenen Pegel über mehrere Blinkperioden.
