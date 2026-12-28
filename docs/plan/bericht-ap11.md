# AP11 · Funktionskette für das autonome Fahren im Raum

**28.12.2026 · Mac · Gegenprobe 5 geprüft · ursprüngliche Basis `7d15d57` · Fahrzeugabnahme offen**

[Korrekturauftrag](arbeitsplan-korrekturen.md#ap11) · [Prüfplan](pruefplan-ap11.md) · [Ablauf auf dem Mac](../../validation/P-AD2/ap11.md) · [Leeres Protokoll](../../validation/P-AD2/pruefprotokoll-ap11.md)

## Nachtrag vom 28.12.2026 · Gegenprobe 5

[Schritt 3](gesamtpruefung-ap00-ap11.md#schritt-3) vergleicht alle 21 Stützstellen des querenden Wagens mit dem jeweiligen Modellfall. Neun Kopien der ersten Bahn lassen 1/10 Varianten belegt. Die Serie bleibt INCOMPLETE. Verschobene Startzeiten und eine andere Reihenfolge vollständiger Fälle sind zulässig. Die [Tests](../../tests/test_ap11.py) erkennen weiterhin eine Kollision zwischen freien Stützstellen. Für reale Wiederholungen sind getrennte Laufbelege nötig.

## Ergebnis und nächste Entscheidung

**Neun synthetische Prüfungen bestanden. K7-V bleibt unvollständig.** Der [Dateiprüfer](../../scripts/ap11.py) trennt die vorhandenen ROS-Aufnahmen von künstlichen Versuchen. Der Querverkehr im Modell erzeugt einen nachvollziehbaren Wechsel zwischen Weiterfahrt und Warten. Die zwölf Prüfsummen der drei lokalen Probeaufnahmen sind erfasst. Keine der Proben ist eine Referenzszene a, b oder c. Das lokale Tag `k7v-refbags-v1` fehlt.

Der Roboter konnte ausgeschaltet bleiben. Es gab keine Verbindung zum Pi oder Fahrzeug, keine Änderung an Firmware, DBC, ROS-Knoten oder Hardware und keine Fahrt. Die lokale Arbeit bereitet K7 bis K10 vor. Sie schließt kein K-Paket. G4, der reale Systemnachweis SV-05 und Z2 bleiben offen. [L1](../anforderungsliste-L1.md) bleibt bei 33 von 91 erfüllten Anforderungen, davon 27 von 70 MUSS.

**Als Nächstes** lassen sich ohne Roboter die Messpunkte und Vorschläge für FA-31/32 sowie D-03, D-04 und VZ-8 entscheiden. Für K7-V fehlen geeignete Originalaufnahmen. Die Entscheidung VZ-3 ist vor Beschaffung erforderlich. Die Simulation kann bis dahin eigenständig geprüft werden.

## K7-V · Vorhandene Aufnahmen

Der [Inventarcheck](../../scripts/ap11_bags.py) las `../amr-messdaten/amr_bags` mit SQLite im Nur-Lese-Modus. Er verglich die realen Nachrichtenzahlen und Zeitspannen mit den Angaben in `metadata.yaml` und die Startparameter mit [Katalogversion 1](../../amr/pi5/ros2_ws/src/my_bot/config/reference_bags.yaml). Rückgabe 2, INCOMPLETE. Das Inventar ist keine inhaltliche Wiederholung der Fahrversuche.

| Probe | Aufnahmestand | Nachrichten | Ist / angefordert | Befund |
|---|---|---:|---|---|
| `20261008_2334_probe` | `73b0198`, lokale Änderungen | 9 502 | 59,489 / 60 s | Pflicht-Topics vorhanden. Der Katalog sieht für eine Probe 10 s vor. |
| `20261008_2335_probe` | `73b0198`, lokale Änderungen | 1 399 | 9,272 / 10 s | Die geprüften Katalogfelder der Probe passen. |
| `20261221_1909_probe` | `b00b247` | 7 577 | 58,197 / 60 s | Kamera, Dashboard und Vision waren deaktiviert. `/cmd_vel` hat 0 Nachrichten. `/vision/detections` wurde nicht aufgezeichnet. Auch hier weicht die Sollzeit vom Probenkatalog ab. |

Unter [P-AD1](../../validation/P-AD1/README.md) stimmen die beiden Oktoberberichte und die zugehörigen AMR-Metadaten bytegenau mit den lokalen Dateien überein. Für Dezember liegt dort keine Kopie. `shasum -a 256` bestätigte alle zwölf neu ermittelten Werte. Sie dokumentieren den heutigen Dateistand. Ein historisches, freigegebenes Manifest fehlt.

<details>
<summary>SHA-256 der unveränderten lokalen Dateien</summary>

| Aufnahme | Datei | SHA-256 |
|---|---|---|
| `20261008_2334_probe` | `20261008_2334_probe_0.db3` | `87ab4320af350a73cc05b50a2d8f4732e2ecb4745e3ae78040cb263040de1fc5` |
| `20261008_2334_probe` | `metadata.yaml` | `0c1e3d8634f497705c3270416c8af8ed636ac8e3a982e6cde5177b74df1cc717` |
| `20261008_2334_probe` | `metadata_amr.yaml` | `11dd868de8463b24ac118d861a2a3d7fcf38e86b49ff7bd0fdfb9701b9d6b9b9` |
| `20261008_2334_probe` | `bag_check.md` | `527b4da599342ed2baeb6dd6f28111db84062017685e73710ddbf07dc27842df` |
| `20261008_2335_probe` | `20261008_2335_probe_0.db3` | `5216dde8b17f8bb5b4288615daeaee8233f1781b29bb561db667d8be3851841d` |
| `20261008_2335_probe` | `metadata.yaml` | `e5519d4fa43ebb10097961295e6f9801b70a356b4b7fed08f429d2e0eb3bd303` |
| `20261008_2335_probe` | `metadata_amr.yaml` | `f137bebfe9d0b9c8a6383f18291030cc7c325bf05e7f44ec14ab4a68fb386078` |
| `20261008_2335_probe` | `bag_check.md` | `9ef586a5ee8e79daa0ed0a2579b7b87d2c458ba385f696e1612cb4574e55e726` |
| `20261221_1909_probe` | `20261221_1909_probe_0.db3` | `ffd979f9de36c9b9bd0d9241e4de6fe53eb52a34a598a07d5efa8ef468d18469` |
| `20261221_1909_probe` | `metadata.yaml` | `ef291360b7f1c6fda337a7da40976493c2b3adbd83042fa9534eeb95a699b134` |
| `20261221_1909_probe` | `metadata_amr.yaml` | `daac5aa865c2e305b3c312ec1e76746aee0c43009d0ecc3265e832f9b446f0ea` |
| `20261221_1909_probe` | `bag_check.md` | `968199099ce2ef263129fd2314126015f61ac89fc39adb11df90a7b71f9cc16b` |

</details>

Die fehlenden Szenen sind `a_stand` mit statischem Ziel, `b_nav2` mit protokollierter Navigation und `c_person` mit drei Querungen bei stehendem AMR. Der [Ablauf](../../validation/P-AD2/ap11.md) beschreibt den Vorschlag für die Zuordnung zum Tag. Das Git-Tag wurde nur in Tests im Arbeitsspeicher nachgebildet. Die Rohdateien verbleiben außerhalb des Repositorys.

## K7 bis K9c · Synthetische Versuche

Alle Zeiten sind **vorgegebene Werte einer virtuellen Uhr**. T-12 und T-16 verwenden dieselben Beobachtungen. Die weiteren Reihen prüfen einzelne Auswertungen mit eigenen Szenen. Sie bilden keinen laufenden ROS-Graphen und keinen geschlossenen Fahrzeugregelkreis ab.

| Paket und Test | Ergebnis im Beispiel | Aussagegrenze |
|---|---|---|
| K7 T-12 | 100 Objektlisten bei 10 Hz, je ein Regal und ein Wagen, abgeschaltet 0 Ausgaben, Rohdatenzähler 0 | Namen von Topic und Rahmen geprüft. TF-Geometrie und tatsächlicher CAN-Verkehr offen |
| K7 T-16 | 100 Ereignisse, 21 Wartezyklen, maximal 60 ms von der Sensorzeit zur automatisierten Vorgabe | FA-31 < 100 ms ist ein Vorschlag. Die spätere wirksame Stellgröße gehört zur getrennten Messung in AP10 |
| K8a IT-19 | 100/100 statische Treffer, 0 Falschalarme, maximale Quellspanne 30 ms | FA-32 ≥ 95 Treffer und ≤ 1 Falschalarm je 100 Bilder ist ein Vorschlag. Der Test verwendet fertige Objektdaten |
| K8b IT-12 | 26 Zeitpunkte in 5 s bei 5 Hz. Beide Kennungen je 26/26 stabil, 52 Radar-/LiDAR-Paare, maximal 30 ms Versatz | SA-14 als versionierter Datensatz. Kamera und Ultraschall liefern hier Zeitmarken. Die reale Mehrsensorfusion nach FA-19 und die Wiederholung von FA-23 fehlen |
| K9a IT-15 | 30 Prognosen bei konstanter Geschwindigkeit, Horizont 2 s, nach 1 s Mittel und p95 je 20 mm | Vorgegebene Vergleichsbahn mit kontrolliertem Messversatz. Eine vermessene Referenz fehlt |
| K9b IT-13 | Fünf Zustände, 100/100 erwartete Entscheidungen, 100/100 Sperrproben, maximal 40 ms | Das Modell setzt bei einer Vollsperre Translation und Drehung auf null. Der reale Vorrang nach SIA-15 bleibt zu messen |
| K9c IT-14 | 10/10 Ziele ohne Modellkollision, 2 Hz, 210 Zeitpaare, Rang 200 bei 120 ms | NFA-17 endet an der Solltrajektorie. Die 120 ms gehören zu einem anderen Versuch als die 60 ms aus T-16 |
| K9c IT-04 | 20 Paare in `map`, mittlerer Positionsfehler und RMSE je 20 mm | NFA-11 bewertet den Mittelwert < 200 mm. Gegenprobe mit einem Ausreißer trennt beide Kennzahlen |
| K9c IT-06 | 4/4 Ziele in `odom` vor der Folgedrehung | Dieselbe [Geometrieprüfung wie in AP10](../../scripts/ap10_routes.py). Die aktive Kette ist nur im Versuch modelliert |

Die acht Zeitanteile von T-16 betragen in der Reihenfolge des [Protokolls](../../validation/P-AD2/pruefprotokoll-ap11.md) 3, 12, 5, 8, 6, 4, 16 und 6 ms. Beim Standardwagen mit 300 mm/s blockiert die Einsekundenprognose den Korridor in den Zyklen 30–50. Bei 200 mm/s verschiebt sich das Warten auf 50–80. Das prüft, ob die Vorgabe tatsächlich auf die Radarobjektliste reagiert.

Die [Auswertung](../../scripts/ap11_checks.py) ordnet Beobachtungen im Beispiel mit 50 mm Toleranz zu. Sie prüft bei der Querung den Abstand auch zwischen zwei Stützstellen. Der halbe Korridor und die Summe der beiden Modellradien betragen jeweils 300 mm. Diese frei gewählten Parameter dienen den Gegenproben. Sie beschreiben keine gemessenen Fahrzeugmaße oder freigegebenen Schutzabstände.

<a id="lernweg"></a>

## Schaffranek, ACDC und Winner (2024)

Das Lernziel ist autonomes Fahren im Raum. Der Kleinladungsträger veranschaulicht einen Transportauftrag in der Intralogistik. Die Station dient ausschließlich der Untersuchung des Andockens und hat keine Ladefunktion.

| Lokal geprüfte Grundlage | Übertragung auf die Aufgabe |
|---|---|
| Schaffranek, `daten/entwicklung/Schaffranek/docs/navigation-interaktiv.html`, Funktionen `compareTrips`, `expectedStopLeft` und `trajectoryFor` | Beide Wege am selben Haltepunkt vergleichen. Nur verbleibende Wartezeit und Weiterfahrt zählen. AP11 gibt die Restzeit vor. Ein zulässiger Umweg gewinnt nur bei kürzerer Dauer. Bei Gleichstand wartet der AMR. |
| ACDC, `daten/projekts/acdc_github/transkripte/notizen_de/`, 04.02.01 Prognose, 04.05.01 Zuordnung, 04.08.01 Fusion und 05.09.01 Regelung | Identität und Lage gemeinsam prüfen, zwei Beobachtungen bei konstanter Geschwindigkeit fortschreiben, Referenz und Stellvorgabe getrennt auswerten. Kovarianzbasierte Fusion, Kalman-Filter und Regler laufen hier nicht. |
| Dietmayer et al., in Winner et al. (Hrsg.), *Handbuch Assistiertes und Automatisiertes Fahren*, 4. Auflage 2024, Abb. 20.1 S. 478 und § 20.2.5 S. 492 | Wahrnehmung und Umfeldmodell trennen. Aufnahmezeit, Zuordnung und Verarbeitungszeit einzeln prüfen. Die lokale LiDAR-Marke ist der zeitliche Bezug. |
| Spieker, Fischer und Stiller, ebenda, § 42.4.5 S. 1174–1175 | Kosten zulässiger Manöver vergleichen. Die fünf lokalen Zustände sind Weiterfahren, Folgen, Halt, Warten und Umweg. Halt bei fehlender Prognose ist eine lokale Prüfregel. Die separate Sperrprobe enthält auch dann einen Fahrwunsch. |

Die Kapitel 20 und 42 wurden in der lokalen Fachbibliothek unter `winner-handbuch` nachgelesen. [AP05](bericht-ap05.md#winner) dokumentiert die Ausgabe. [AP08](bericht-ap08.md#lernweg) ordnet Botsch und Utschick (2020) für bewegliche Hindernisse ein. Die gewählten Schwellwerte und die zwölf englischen Stufennamen gehören zum AMR-Projekt.

## Hardware und offene Entscheidungen

- **Bestand laut [Hardwareübersicht](../reference/hardware-software.md).** Pi 5 mit SBC-CAN01/MCP2515 bei 1 Mbit/s, zwei XIAO ESP32-S3 mit TWAI/SN65HVD230. Letzter dokumentierter Flashstand Drive 4.3.0 und Sensor 3.4.1. K2b verwendete 4.3.0 und 3.3.0. Der MCP2518FD bleibt eine Option. Radar ist nicht verbaut.
- **Zeitbezug.** RPLIDAR A1, HC-SR04, MPU6050 und IMX296 mit 6-mm-Objektiv und Hailo-8L liefern Daten mit verschiedenen Raten. Die Kameraerkennung mit 5 Hz garantiert keine Quellspanne ≤ 50 ms. `capture_time`, `seq`, Beginn des Laserscans, MCU-Publikationszeit und Empfang getrennt erfassen. Der periodische MCU-Abgleich alle 10 s braucht einen eigenen Nachweis. Ohne gemeinsame Zeitbasis ist FA-18 offen.
- **Versorgung.** Bei abgeklemmtem Akku sind spätere kabelgebundene Fahrversuche am Labornetzteil nach Freigabe für J5 vorgesehen. Spannung unter Last, Strom am INA260 und Kabelzug protokollieren. Beim Wechsel auf Akku die Ladezustandsschätzung im Dashboard getrennt erfassen. BMS fehlt, OP-13 bleibt für Akkubetrieb offen.
- **D-03 und D-04.** Vorschlag für K7 sind D-03b mit Erweiterung der Ebenen A und C und D-04a mit PF1–PF3 wie in L1. PF2 umfasst die Kette, PF3 die Radarschnittstelle und FA-23, PF1 die Busabgrenzung SA-18. VZ-8 bleibt für den exakten Ursprung der englischen Folge offen.
- **VZ-3.** SA-17 sieht SPI3 am Pi 5 vor. D-02 beschreibt einen dritten XIAO mit BGT60TR13C an SPI und einer Objektliste über CAN. Die [DBC](../../hardware/can-bus/amr_vehicle.dbc) enthält `0x300` bis `0x308` und `0x3F0`. Vor Beschaffung die Variante und den Wortlaut von SA-18 abstimmen. FA-28/IT-17 bleiben reserviert.
- **G4 und K10.** Für G4 sind T-13 mit echter Hardware, K8a und K6 erforderlich. Für reale Fusion zusätzlich K8b und FA-23 mit realer Objektliste wiederholen. Die Kriterien für Entfernungsfehler, Rate, Rohdaten, Buslast und SV-05 stehen im [Prüfprotokoll](../../validation/P-AD2/pruefprotokoll-ap11.md).

## Prüfungen und Konventionen

[Software und Standards](konventionen/Fahrzeugtechnik-Robotik-Software-und-Standards.md), [Namen](konventionen/namenskonventionen_fahrzeugtechnik_robotik.md), [Kommentare](konventionen/kommentar_konventionen_fahrzeugtechnik_robotik.md) und [lokale Tests mit Git](konventionen/Python-C-Cpp-lokal-testen-mit-Git.md) liegen im Arbeitsordner. Die neuen Module verwenden englische Bezeichner in `snake_case`, Einheiten wie `speed_mmps` und `decision_us`, deutsche Docstrings und Kommentare. C/C++ und Doxygen-Schnittstellen blieben unverändert.

Der erste Testlauf vor der Implementierung meldete das fehlende Modul `ap11`. Die [Gegenproben](../../tests/test_ap11.py) deckten unter anderem alte Sensorpakete, unpassende Endzeitpunkte, gemeinsame Kennungen am falschen Ort sowie doppelte oder als Referenz umdeklarierte Rohdateien auf. Diese Fälle sind jetzt abgesichert.

| Prüflauf | Ergebnis |
|---|---|
| AP11 mit Python 3.14.11 auf dem Mac | 57/57 bestanden. Anweisungsabdeckung der vier AP11-Module 434/437, gerundet 99 % |
| `make check konventionen` je betroffener Python-Datei und für das Projekt | Bestanden, einschließlich Typprüfung von 103 Dateien |
| `make test` mit lokalem K2b-Messordner und Fachbibliothek | 859 Python-Tests bestanden, einschließlich AP11. 9 Linux- und 10 ROS-Fälle auf dem Mac übersprungen |
| `make test-linux` im lokalen Container ohne Netzwerk mit Python 3.12.3 | 19/19 bestanden |
| C17, C23, C++17 und C++20 | 8, 8, 47 und 47 bestanden. Auch `make asan` erfolgreich |
| `scripts/check_traceability.py` mit externer To-do-Liste, `mkdocs build --strict` | 43 Ausbau-IDs mit 62 Zuordnungen, 38 Testfälle, 33 registrierte Programme. Dokumentation erfolgreich gebaut |
| Abschlussprüfung mit lokaler Fachbibliothek | 169/169 Tests zu AP10, AP11, Verzahnung und Rückverfolgbarkeit bestanden. 71 lokale Verweise geprüft. Diese 169 Tests sind bereits im Gesamtlauf enthalten |

Zwei Durchläufe des [Generators](../../scripts/ap11_lab.py) lieferten dieselben Bytes mit SHA-256 `793fc2a1763921d909d8f5c3ce53e71947bbe6b90aa6ec4507c54499e9006d03`. Die Befehle der Anleitung wurden ausgeführt. Die Wiederholungsprüfung lieferte denselben Bericht. Falsche Manöverwahl ergab Rückgabe 1. Leervorlage, abweichende Prüfsumme und fehlende Referenzen ergaben jeweils 2.

**Rückblick.** Die erste Zuordnungsprüfung akzeptierte übereinstimmende Kennungen am falschen Ort. `test_target_identity_requires_correct_location` verschiebt beide Beobachtungen des Wagens auf das Regal. Deshalb prüft der Auswerter jede Beobachtung zusätzlich gegen die eigenständige Referenzposition.
