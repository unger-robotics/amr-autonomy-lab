# Herkunft und Drittlizenzen · amr-autonomy-lab

[Geltungsbereiche und Ausnahmen](LIZENZ.md) · [Nutzungsrechte](docs/nutzungsrechte.md) · Stand 01.01.2027

## Sprachsteuerung und Bilderkennung

- [openWakeWord 0.6.0](https://github.com/dscripka/openWakeWord/tree/v0.6.0#license), David Scripka, Programmcode unter [Apache 2.0](LICENSES/Dritte/Apache-2.0.txt). Die [Docker-Anleitung](amr/docker/README.md) trennt die Basisinstallation von den optionalen ONNX-Dateien aus Release v0.5.1. Die vortrainierten Weckwortmodelle haben die eigene Beschränkung [CC BY-NC-SA 4.0](LICENSES/Dritte/CC-BY-NC-SA-4.0.txt). Auch die beiden Vorstufen bleiben außerhalb des Images.
- `hardware/models/yolov8s.hef` liegt außerhalb des Git-Bestands. Die geprüfte lokale Datei stimmt mit dem [Hailo Model Zoo v2.11.0 für Hailo-8L](https://hailo-model-zoo.s3.eu-west-2.amazonaws.com/ModelZoo/Compiled/v2.11.0/hailo8l/yolov8s.hef) überein. SHA-256 `8845ed8f14b11b8c17f2c9038304f24fe553d52172d4b3d90c29149598c66896`. Die [Netzbeschreibung von Hailo](https://github.com/hailo-ai/hailo_model_zoo/blob/v2.11/hailo_model_zoo/cfg/networks/yolov8s.yaml) nennt GPL-3.0. Beim verlinkten [Ultralytics-Projekt](https://github.com/ultralytics/ultralytics/blob/main/LICENSE) steht AGPL-3.0. Aus dieser Quellenkette lässt sich die Weitergabe des kompilierten Gewichts nicht eindeutig ableiten. Ausgeschlossen lassen, bis für diese Fassung die Bedingungen samt Quellangebot geklärt sind. Der eigene [Host-Runner](amr/scripts/host_hailo_runner.py) ist getrennt davon nutzbar.
- Dieser Bestand liefert Quellcode, kein vorinstalliertes ROS-System, Containerabbild, Whisper-Modell oder fertiges Firmwarepaket. Für selbst bezogene externe Pakete und Dienste gelten deren Bedingungen.

## Weboberfläche und Dokumentation

Das [npm-Verzeichnis](LICENSES/npm.tsv) erfasst 272 Einträge des Lockfiles einschließlich Entwicklungswerkzeugen. Im JavaScript der geprüften Vite-Ausgabe stecken React und React DOM 19.3.1, Scheduler 0.28.0, Zustand 5.1.0 und nipplejs 0.10.2. Tailwind CSS 4.3.5 erzeugt Styles. Die [MIT-Hinweise mit Copyright](dashboard/public/DRITTLIZENZEN.txt) beim Kopieren der Ausgabe beibehalten. Das Dashboard ruft [JetBrains Mono](https://github.com/JetBrains/JetBrainsMono/blob/master/OFL.txt) über Google Fonts ab. Die Schriftdatei ist kein Teil dieses Bundles.

Für Theme, Suche, Icons und lokal gespeicherte Schriften der Dokumentation gilt die [gesonderte Komponentenliste](docs/drittlizenzen.md).

### Aus der Suchausgabe entfernte Module

Von 34 mit Material gelieferten Sprachdateien aus lunr-languages 1.14.0 bleiben nur `lunr.de.min.js` und `lunr.stemmer.support.min.js`. Quelltexte und MPL 1.1 stehen in [docs/assets/lizenzen](docs/assets/lizenzen/). Auch TinySegmenter und Wordcut sind aus der Ausgabe entfernt. Für TinySegmenter liegt der [BSD-Text von Taku Kudo](docs/assets/lizenzen/TinySegmenter-BSD.txt) vor.

`wordcut.js` enthält unter anderem Thai- und Latin-Regeln, Wörterbuchzugriff, Underscore, glob, minimatch, brace-expansion, balanced-match, concat-map und Browserfassungen von Node-Hilfsmodulen wie path, process und util. Der Code verweist auf `data/tdict-*.txt`. Aus der Paketlizenz ergibt sich kein lückenloser Beleg für die Wörterbuchdaten und alle eingebetteten Teile. Vor einer späteren Aktivierung einzeln prüfen. Das Modul und die Wörterbuchdateien werden nicht veröffentlicht.

## ESP32-Firmware

Die beiden `platformio.ini` unter `amr/mcu_firmware` verwenden Espressif32 6.13.0 und Arduino-ESP32 2.0.17. Die [Lizenzdateien aus den Paketen](LICENSES/PlatformIO/) beziehen sich auf den geprüften Stand. Vor einer Binärweitergabe den tatsächlichen Linkumfang und eventuell geänderte Paketstände erneut abgleichen.

| Paket | Lizenz und Weitergabe |
|---|---|
| [Arduino-ESP32](https://github.com/espressif/arduino-esp32/tree/2.0.17) | LGPL 2.1 oder später für den Core, weitere enthaltene Komponenten separat prüfen |
| Adafruit BusIO 1.17.4 | MIT, Copyright und Erlaubnis erhalten |
| Adafruit GFX 1.12.5, INA260 1.5.3, MPU6050 2.2.9, PWM Servo Driver 3.0.3 und SSD1306 2.5.16 | BSD-Bedingungen des jeweiligen Pakets einschließlich Haftungsausschluss bei Quellen und Binärausgaben mitgeben |
| Adafruit Unified Sensor 1.1.15 | Apache 2.0, Lizenz, vorhandene Hinweise und Änderungsvermerke mitgeben |
| Adafruit NeoPixel 1.15.4 | LGPL 3 oder später, [LGPL](LICENSES/Dritte/LGPL-3.0-only.txt) und [GPL](LICENSES/Dritte/GPL-3.0-only.txt) |
| [micro_ros_platformio](https://github.com/micro-ROS/micro_ros_platformio/tree/cfee17faffaa532363b7151dd13af6a85c69d3c1) | Apache 2.0, [NOTICE](LICENSES/PlatformIO/micro-ROS-NOTICE.txt) und [weitere Komponenten](LICENSES/PlatformIO/micro-ROS-3rd-party-licenses.txt) beachten |

Für statisch gelinkte LGPL-Bestandteile bei Weitergabe insbesondere die verwendeten Bibliotheksquellen samt Änderungen, Hinweise, Texte und eine Möglichkeit zum Austausch und erneuten Linken vorsehen, etwa Objektdateien mit Bauanleitung. Die jeweilige Lizenzfassung entscheidet über die konkrete Form.

## Entstehung der Medien und Konstruktion

- Der [Generator](amr/scripts/generate_alert.py) erzeugt `alert.wav` als 880-Hz-Signal von 0,5 Sekunden. `startup.wav`, `nav_start.wav` und `nav_reached.wav` sind in `a325a74` als generierte Signale dokumentiert. Eigene Töne unter CC BY 4.0, frühere Rechte bleiben erhalten.
- `planung/Karte.png` wurde mit `2ef3e4f` aufgenommen. Der Screenshot zeigt das AMR-Dashboard mit SLAM-Karte und Browserrahmen. Eine zugehörige Karten-Rohdatei und die vollständige Herkunft der sichtbaren Oberflächenelemente sind nicht belegt. Der Screenshot ist aus dem aktuellen Projektstand entfernt. Frühere Git-Revisionen können ihn enthalten. Für eine erneute Weitergabe fehlen die Nachweise.
- `planung/ArUco-marker.pdf` ist eine Browser-PDF-Ausgabe des [Online ArUco Markers Generator](https://chev.me/arucogen/) vom 13.03.2026 (Chrome 146, Skia). [Versuchsanleitung](planung/testanleitung_phase4.md), DICT_4X4_50, ID 0, 10 cm. Das technische Muster lässt sich dort reproduzieren. Keine eigene Lizenz für den Generator oder dessen Gestaltung beansprucht.
- [AMR-FreeCAD](hardware/konstruktion/AMR-FreeCAD/README.md) beschreibt Maßannahmen, Skripte und abgeleitete Blender-Ausgaben. [Three.js 0.186.0](hardware/konstruktion/AMR-FreeCAD/scripts/three-0.186.0/LICENSE) einschließlich der verwendeten Add-ons bleibt MIT.

## Historische Kopien

`hardware/datasheet/IRLZ24N.PDF` und zehn Dateien aus `suche/` wurden mit `c5bd08e` bzw. `35ac098` entfernt. Keine pauschale Weitergabeerlaubnis. Bei Ausgaben aus `origin/fix/esp32-i2c-100hz`, `baseline-k0`, `k0-complete`, `k2-dbc-v1`, `v1.0.0`, `v1.1.0`, `v1.1.1` und `v2.0.0` den Altbestand gesondert ausnehmen. Das Entfernen aus dem Hauptzweig oder aus einem Archiv ändert die Git-Historie nicht.

## KI-Mitwirkung

Im Projektverlauf nennt der Commit [`86cebc8`](https://github.com/unger-robotics/amr-autonomy-lab/commit/86cebc8) Claude in seiner Mitwirkungszeile. Dieser Nachweis gilt für den betreffenden Beitrag. Am 31.12.2026 unterstützte OpenAI Codex die Arbeiten im Bereich Modelltrennung, Tests, Signalton und Webdokumentation. Am 01.01.2027 unterstützte OpenAI Codex die Kurzfassung der KI-Gesamtübersicht, die Korrektur der Verweise und die Trennung der Lizenztexte. Die Zuordnung fremder Inhalte richtet sich weiterhin nach ihrer Quelle.
