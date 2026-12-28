# AP11 · Prüfprotokoll für einen Lauf

**Leervorlage · Alle Nachweise offen.** Für jeden Lauf und jede Datenherkunft eine eigene Kopie verwenden. Eine synthetische Reihe, eine aufgezeichnete Referenz, ein Prüfstand und ein Fahrversuch haben getrennte Ergebnisse.

[Prüfplan](../../docs/plan/pruefplan-ap11.md) · [Testablauf](ap11.md) · [Lokaler Bericht](../../docs/plan/bericht-ap11.md) · [Hardwarestand](../../docs/reference/hardware-software.md)

## Herkunft und Voraussetzungen

| Feld | Eintrag |
|---|---|
| Laufkennung, Datum, Prüfer, Zweitprüfung | offen |
| Herkunft, K-Paket, Test-ID, freigegebene Prüfplanfassung | offen |
| Git-Commit, lokale Änderungen, Firmware, ROS-Version und Startparameter | offen |
| Eingangsdateien, SHA-256, Rohdatenpfad, Ergebnisdatei | offen |
| Sensoren, Betriebsart, Quelle, Transformationen, Kalibrierung | offen |
| Uhr je Quelle, Abgleich, Drift, Unsicherheit, Sequenzlücken | offen |
| Fahrweg, Bezugsrahmen, unabhängige Referenz, zeitliche Zuordnung | offen |
| Versuchsart und Abbruchbedingungen, Freigabe des Prüfstands bzw. der Fahrversuche J5 | offen |
| Versorgung, INA260, Spannung unter Last, Strom, Leitungsführung, ggf. OP-13 | offen |

## P-AD1 und T-16

| Nachweis | Einzutragende Beobachtung | Befund und Beleg |
|---|---|---|
| K7-V a_stand | 60 s Soll, stehender AMR, Ziel frontal bei ca. 1 m, Szene ohne Person, Ist-Dauer und Pflicht-Topics | offen |
| K7-V b_nav2 | Nur nach Freigabe der Fahrversuche J5. 60 s Soll, dokumentierter Weg ca. 2 m, Plan, Ziel, Bewegung und Stillstand, Ist-Dauer und Pflicht-Topics | offen |
| K7-V c_person | 60 s Soll, stehender AMR, drei Querungen bei ca. 1,5 m, Kamera- und Detektionszeit, Ist-Dauer und Pflicht-Topics | offen |
| K7-V Zuordnung | Je Szene eindeutige Rohdateien, Metadaten, Bericht, Manifest und Commit des Tags `k7v-refbags-v1`. Proben separat. | offen |
| K7 T-12 · SA-13/18 | Ein- und Ausschaltung, `base_link` nach `radar_link`, `/radar/targets`, ≥ 10 Hz, 0 Rohdatenframes auf CAN | offen |
| K7 T-16 · SA-22/FA-31 | Je Stufe Eingang, Ausgang, Quelle, Zyklus, Sensor- und Abschlusszeit. Maximum bis automatisierte Vorgabe < 100 ms als Vorschlag | offen |
| K8a IT-19 · FA-18/32 | Spanne ≤ 50 ms, Ziel ab 100 mm in 2 m, Treffer und Fehlalarme je 100 Bilder. ≥ 95 und ≤ 1 als Vorschlag | offen |
| K8b IT-12 · FA-18/19/23 | Spanne ≤ 50 ms, Objektliste ≥ 5 Hz, Kennung statisch ≥ 90 % über 5 s. Bewegtes Ziel separat. Je Ziel gemeinsame Radar-/LiDAR-Kennung und Herkunft | offen |

**Zeitspur T-16** je Zyklus wiederholen. Die Dauer der ersten Stufe beginnt an der Sensorzeit, danach am Abschluss der Vorstufe. Bei Uhrenwechsel den Abgleich beilegen.

| Stufe | Eingang und Ausgang | Quelle und Zyklus | Sensorzeit in µs | Abschluss in µs | Dauer in µs |
|---|---|---|---|---|---|
| Vorverarbeitung | | | | | |
| Wahrnehmung | | | | | |
| Lokalisierung | | | | | |
| Umfeldmodell | | | | | |
| Prognose | | | | | |
| Manöverwahl | | | | | |
| Trajektorienplanung | | | | | |
| Bewegungsregelung | | | | | |

## P-AD2

| Nachweis | Einzutragende Beobachtung | Befund und Beleg |
|---|---|---|
| K9a IT-15 · FA-20 | ≥ 30 Zeitpunkte, Horizont ≥ 2 s, Referenzquelle, Fehler nach 1 s als Mittel und p95 je ≤ 250 mm | offen |
| K9b IT-13 · FA-21 | ≥ 5 Zustände, maximale Wechselzeit ≤ 200 ms, Soll/Ist je Fall, 100/100 richtig. Ausfall und Wiederkehr der Prognose prüfen | offen |
| K9b IT-13 · SIA-15 | Für 100/100 Sperrproben identischen wirksamen Fahrwunsch einmal frei und einmal gesperrt zeigen. Translation und Drehung getrennt | offen |
| K9c IT-14 · Modellfälle | Fall 1 bis 10 je einmal, 21 Punkte der jeweiligen Wagenbahn geprüft, fehlende Varianten benennen | offen |
| K9c IT-14 · FA-22 | 10/10 Ziele, 0 Kollisionen einschließlich Zwischenzeiten, ≥ 2 Hz, Vorrang der Sicherheitslogik | offen |
| K9c IT-14 · NFA-17 | Anzahl Paare, Rang, p95 ≤ 200 ms von Sensorzeit bis Solltrajektorie | offen |
| K9c IT-04 · NFA-11 | Aktive Kette, zeitgleiche Soll-/Ist-Paare, mittlerer Fehler < 200 mm, RMSE separat | offen |
| K9c IT-06 · FA-03 | Vier Einzelposen vor Folgedrehung in `odom`, je ≤ 0,03 m und ≤ 0,05 rad, aktive Kette und Sicherheitslogik | offen |
| K9c SV-05 | Simulationsumfang, verwendete Ersatzdaten und fehlende reale Stufen für jeden Lauf benennen | offen |

**Einzelnachweis** für jede Fahrt und relevante Gegenprobe wiederholen. Rohspuren beilegen.

| Lauf / Fall | Objektkennung und Referenzzeit | Prognose vorhanden | Zulässige Wege und Restzeiten in ms | Soll / Ist | Veto und Wirkung | Min. Abstand in mm | Ziel und Fehler | Ergebnis |
|---|---|---|---|---|---|---|---|---|
| | | | | | | | | offen |

## P-AD3 und Freigabegrenzen

| Entscheidung oder Nachweis | Bedingung | Datum, Verantwortlicher und Beleg |
|---|---|---|
| D-03 / D-04 / VZ-8 | Ebene und Projektfrage beschließen, Primärquelle von lokaler Gliederung trennen | offen |
| FA-31 / FA-32 | Vor Abnahme in K7 Messpunkte und Schwellwerte beschließen | offen |
| VZ-3 | Vor Beschaffung D-02 gegen SA-17/18 klären, FA-28/IT-17 reserviert lassen | offen |
| K10 T-13 | Echtes Radar, ≥ 10 Hz, absoluter Entfernungsfehler < 50 mm im Bereich 0,5–2,0 m, 0 CAN-Rohdatenframes. Je Distanz Soll, Ist, Unsicherheit und Ausreißer erfassen | offen |
| G4 | T-13 bestanden, K8a und K6 abgeschlossen, Nachweise einzeln verlinken | offen |
| K10 reale Fusion | Zusätzlich K8b und wiederholte FA-23 mit realem Radar. Buslast im Betriebsmodus bei 1 Mbit/s ≤ 30 % nach NFA-13 | offen |
| K10 SV-05 / Z2 | Reale Ende-zu-Ende-Kette, Fahrten, Sicherheitsvorrang, Ergebnisse und unabhängige Abnahme dokumentieren | offen |

**Abschluss des Laufs.** Abweichung, erste fehlerhafte Stelle, verworfene Daten, Wiederholung, zuständige Person und Entscheidung eintragen. Bei fehlendem Beleg bleibt der betroffene Nachweis offen. Aus dem Werkzeugergebnis folgt keine Fahrfreigabe.
