# AP06 · CAN-Empfang nach Sollzyklen

**27.12.2026 · [Auftrag](arbeitsplan-korrekturen.md#ap06) · [Prüfplan](pruefplan-ap06.md) · [Signalprüfung](can-signale-ap06.md) · [Bedienung](../validation.md#can-bus-validierung)**

Die lokalen Kriterien für B3 und B8 sind erfüllt. Alle Sollurteile der gezielten Verlustversuche stimmen. Für K2b sind 126 000 von 126 000 Sollplätzen belegt. Ein zusätzlicher Randframe auf 0x120 und einer auf 0x130 erklären die 126 002 empfangenen Datenframes. Kein fehlender Zyklus in den fünf Fenstern. **G1 bleibt offen** bis zur Prüfung beider Lastprofile mit dem Zielstand und dem Nachweis von NFA-21. Keine Messfahrt, kein Flash und keine neue Fahrzeugfreigabe.

## T-09 und SA-10

Die historischen DBC-Dateien wurden aus den beiden Git-Ständen geladen. `k2-dbc-v1` enthält 28 Nachrichten mit 116 Signalen, `86cebc8` und der lokale Stand 28 mit 118. Hinzu kamen `sensor_reset_cause` auf 0x1F0 und `drive_reset_cause` auf 0x2F0, jeweils Bits 6 und 7 im ersten Byte. 0 steht für NORMAL, 1 für PANIC, 2 für WATCHDOG und 3 für BROWNOUT. Alte Nullbits sind kein unabhängiger Resetnachweis.

Die Firmware sendet auch bei Änderung der Kante. Deshalb beschreibt die DBC 0x120 nun wie 0x141 als `cyclicAndEvent`. Das Layout bleibt unverändert. Der Generator erzeugt zusätzlich das Python-Profil. Der C-Header änderte sich nur im Kommentar. Der Test vergleicht alle Signale mit der Deklaration und Definition des C-Dekoders sowie der Verwendungstabelle. Der Abgleich der Quellpfade ist eine Inspektion. D-07 trennt das existierende Motorlimit von der offenen LED-Frage. SA-10 bleibt wegen der separat gepflegten Konstanten, Kodierungen und Verwendungsunterschiede teilweise umgesetzt. SA-20 bleibt für den bisherigen Stand belegt.

## IT-08 und Konventionen

1. Die alte Prüfung lieferte trotz 8,8 % Verlust oder fehlender 0x141 ein positives Urteil. Neun neue IT-08-Prüfungen scheiterten zunächst. Für T-10 fehlte die zyklusbezogene Auswertung.
2. Empfangsfunktion und Verlustprüfung sind getrennt. IT-08 warnt bei 13 680 statt 15 000 und meldet FAIL für die fehlende 0x141, auch im kombinierten Fehlerfall. Falsche Längen und nicht endliche Stichproben verhindern PASS. Alle Stichprobenfelder wurden mit einzeln ausgelenkten DBC-Signalen verglichen.
3. Das IMU-Format verwendet vier vorzeichenbehaftete 16-Bit-Werte. Die gemessenen Rohschritte −1000, 0 und +1000 entsprechen −1, 0 und +1 m/s². Der volle Wertebereich und 0,01 rad/s je Gierratenschritt sind in Python und mit dem C-Dekoder geprüft. Die C++-Sendeseite hat einen Doxygen-Vertrag und einen separaten Test. IT-08 und ROS nutzen dieselbe Skalierung.
4. Die einzigen historischen Ergebnisdateien im Projekt mit den alten Feldern sind `planung/baseline_k0_can_validation.json` und `planung/messprotokoll_can_validation.json`. Beide blieben unverändert und dienen als Migrationstest für JSON-Version 2. Interne Sendemethoden der Sensorbasis und sämtliche Aufrufer wurden auf englisches `snake_case` umgestellt. Bestehende externe ROS- und CAN-Schnittstellen bleiben erhalten.

## Auswertungsregeln und Gegenproben

| Firmware Fahrkern / Sensor | Periodische Erwartung |
|---|---|
| 4.0.0 / 3.0.0 | 11 IDs, 0x141 nur Ereignis, 0x200/201 alle 50 ms, 0x210/220 alle 100 ms |
| 4.2.0 / 3.2.0 | 12 IDs inklusive 0x141, alte Fahrertakte |
| 4.3.0 / 3.2.0 | 12 IDs mit 40 bzw. 80 ms am Fahrkern, frühere Sensorbasis |
| 4.3.0 / 3.3.0 und 4.3.0 / 3.4.1 | 12 getaktete IDs gemäß DBC, 0x120 und 0x141 auch bei Änderung |

Die ersten drei Profile liefern keine belastbare gemeinsame DBC-Taktlage für G1. Der [Prüfplan](pruefplan-ap06.md) definiert die lokale Toleranz von ±2 ms, maximal 100 ppm je Sender und die Fenster vor der Auswertung. Der letzte Datenframe muss bei 20 ms schnellster Periode innerhalb der letzten 22 ms liegen. Die Grenze kann ein sehr kurzes Abschneiden nicht sicher erkennen. Deshalb werden zusätzlich Anfang, Ende, Messdauer und die Fehlerzähler verlangt. Jitter verwendet alle gültigen periodischen Empfangsabstände inklusive Randframes, ohne identifizierte Sofortmeldungen. Unbelegte Ereignisfreiheit ist kein positives Ergebnis.

| Test | Beobachtet |
|---|---|
| 0x200 mit 15 000, 14 986, 14 985, 13 680 Sollplatztreffern | PASS, PASS, FAIL, FAIL bei strikt unter 0,1 % |
| 0x141 mit 600, 599, 0 | PASS, FAIL, FAIL |
| 15 Lücken und 15 Duplikate plus fehlende 0x141 | Beide IDs separat FAIL |
| 30 bzw. 31 Verluste in 3 000 Zyklen | NFA-19 PASS bzw. FAIL. G1 separat FAIL über 600 s. |
| ±2 000 und ±2 001 µs, Jitter 3 999/4 000/4 001 µs bei 20 ms | Innen und Grenze akzeptiert, außerhalb verworfen bzw. FAIL |
| Zuwachs je Fehlerzähler, fehlende oder rückläufige Zähler, abgeschnittenes Log | FAIL bei Zuwachs, sonst INCOMPLETE |
| Sofortmeldung anstelle eines Pflichtzyklus | Ohne Herkunft INCOMPLETE, mit belegtem Ereignis bleibt die Lücke bestehen |

## K2b · Wiederholung am Mac

Quelle ist [P-CAN2, K2b](../../validation/P-CAN2/20261227_1605_K2b/README.md), A1 aufgebockt ohne Objekterkennung, 4.3.0 / 3.3.0 laut Versuchsbericht. Die Versionsfelder in `meta.txt` sind unbekannt. Die dort dokumentierte Dauer beträgt 600 s, der Abstand von erstem bis letztem Datenframe 599,993956 s. Empfangszeitstempel am Pi nach SPI-Auslesung. Die Kante und die Batteriesperre waren laut Versuchsbericht konstant. Deshalb gilt hier `--no-events`. Der Schnittstellenzähler steigt um 126 008, das Log enthält 126 002. Beide Fehlerzähler haben Delta 0. Die Differenz der Erfassungsgrenzen wird nicht als zusätzlicher Datenempfang gewertet.

SHA-256 von `candump.log` ist `fcb7333508adbdd67bcab259c2f8ef4e51b1dfb4cde34c0fa02de7811a7dfc1c`. Die Originaldaten bleiben außerhalb von Git.

## T-10 · Empfang am Pi mit candump -L

Je Sollplatz ±2 ms. Doppelte, zusätzliche und verspätete Frames ersetzen keinen Verlust.

- sensor · Phase 199950.6 µs, Drift -18.09 ppm
- drive · Phase -23517.2 µs, Drift -13.82 ppm

| ID | Soll | Belegt | Fehlend je 120 s | Verlust [%] | G1-Verlust | NFA-19 | σ [µs] | σ [%] | NFA-15 | Doppelt | Außer Takt | Rand | Ereignisse | DLC-Fehler |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0x110 | 6000 | 6000 | 0 / 0 / 0 / 0 / 0 | 0.00000 | PASS | PASS | 41.555 | 0.0416 | PASS | 0 | 0 | 0 | 0 | 0 |
| 0x120 | 12000 | 12000 | 0 / 0 / 0 / 0 / 0 | 0.00000 | PASS | PASS | 40.412 | 0.0808 | PASS | 0 | 0 | 1 | 0 | 0 |
| 0x130 | 30000 | 30000 | 0 / 0 / 0 / 0 / 0 | 0.00000 | PASS | PASS | 47.988 | 0.2399 | PASS | 0 | 0 | 1 | 0 | 0 |
| 0x131 | 30000 | 30000 | 0 / 0 / 0 / 0 / 0 | 0.00000 | PASS | PASS | 51.321 | 0.2566 | PASS | 0 | 0 | 0 | 0 | 0 |
| 0x140 | 1200 | 1200 | 0 / 0 / 0 / 0 / 0 | 0.00000 | PASS | PASS | 42.191 | 0.0084 | PASS | 0 | 0 | 0 | 0 | 0 |
| 0x141 | 600 | 600 | 0 / 0 / 0 / 0 / 0 | 0.00000 | PASS | PASS | 31.824 | 0.0032 | PASS | 0 | 0 | 0 | 0 | 0 |
| 0x1F0 | 600 | 600 | 0 / 0 / 0 / 0 / 0 | 0.00000 | PASS | PASS | 42.547 | 0.0043 | PASS | 0 | 0 | 0 | 0 | 0 |
| 0x200 | 15000 | 15000 | 0 / 0 / 0 / 0 / 0 | 0.00000 | PASS | PASS | 69.036 | 0.1726 | PASS | 0 | 0 | 0 | 0 | 0 |
| 0x201 | 15000 | 15000 | 0 / 0 / 0 / 0 / 0 | 0.00000 | PASS | PASS | 76.710 | 0.1918 | PASS | 0 | 0 | 0 | 0 | 0 |
| 0x210 | 7500 | 7500 | 0 / 0 / 0 / 0 / 0 | 0.00000 | PASS | PASS | 87.132 | 0.1089 | PASS | 0 | 0 | 0 | 0 | 0 |
| 0x220 | 7500 | 7500 | 0 / 0 / 0 / 0 / 0 | 0.00000 | PASS | PASS | 87.893 | 0.1099 | PASS | 0 | 0 | 0 | 0 | 0 |
| 0x2F0 | 600 | 600 | 0 / 0 / 0 / 0 / 0 | 0.00000 | PASS | PASS | 63.793 | 0.0064 | PASS | 0 | 0 | 0 | 0 | 0 |

**G1-CAN für diesen Lauf · PASS**. Das Gesamtgate bleibt separat zu prüfen.

## Prüfung und Rückblick

Mac arm64, Basis `86cebc8` mit AP00–05. Python 3.14.11, cantools 43.0.2. Mit `AMR_K2B` bestanden 140 Schwerpunktprüfungen einschließlich des Originals. `make check`, `make konventionen`, der Generatorvergleich und ASan/UBSan bestanden. Je 8 Tests in C17/C23 und 37 in C++17/C++20. Der lokale PlatformIO-Build `sensor_node` war erfolgreich. Prüfsumme des AP06-Builds vor der Erweiterung für AP07 ist `93b901a8bf4a8ffdf389d546dc00ce2acdf8d1de192aa99398bb3ca58c865044`. Die gemeinsame Abschlussprüfung steht im [Bericht AP07](bericht-ap07.md).

Eine plausible Gesamtrate kann eine fehlende ID oder einen doppelt belegten Platz verdecken. Der kombinierte Fehlerfall erzwingt deshalb für jede erwartete ID eine eigene Entscheidung.
