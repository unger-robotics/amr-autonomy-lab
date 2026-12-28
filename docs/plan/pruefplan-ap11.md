# AP11 · Prüfplan für die simulierte Funktionskette

**Soll vor Implementierung · 28.12.2026 · lokaler Mac**

[Arbeitsauftrag](arbeitsplan-korrekturen.md#ap11) · [Ablauf](../../validation/P-AD2/ap11.md) · [Prüfprotokoll](../../validation/P-AD2/pruefprotokoll-ap11.md) · [Ergebnisse](bericht-ap11.md)

Die lokale Prüfung untersucht die Auswertung mit künstlichen Daten. Sie veröffentlicht keine ROS-Nachricht. Zeitabstände stammen aus einer virtuellen Uhr. Eingang, erwartetes Verhalten, Grenzoperator und Fehlerreaktion werden vor der Prüfung festgelegt. Fehlende Pflichtdaten bleiben offen. Ein Werkzeugergebnis schließt kein K-Paket.

| Teil und Bezug | Prüfvertrag | Gegenprobe |
|---|---|---|
| K7-V | Genau eine Referenz je Katalogszene a, b und c. Metadaten, Rohdaten, Bericht, SHA-256 und Zuordnung zum geplanten Tag prüfen. | Probe bleibt Probe. Doppelte Szene, fehlender Bericht, vertauschte Aufnahme oder abweichende Prüfsumme verhindern den Nachweis. |
| K7 · T-12 | Radar ein- und abschaltbar, Objektliste auf `/radar/targets`, Transformation `base_link` nach `radar_link`, ≥ 10 Hz. Keine Sensorrohdaten auf CAN. | Eine Lücke oder Ausgabe bei abgeschaltetem Simulator erkennen. Kein Hardwareurteil aus T-12. |
| K7 · T-16 | Je Stufe genau ein Eingang und Ausgang. Sensorzeit, Quelle und Zyklus bleiben erhalten. Stufenzeiten und Ereignis bis zur automatisierten Vorgabe getrennt. FA-31 < 100 ms als Vorschlag. | Stempeltausch, Lücke, rückläufige Uhr, fehlende Stufe und genau 100 ms. |
| K8a · IT-19 | FA-18 ≤ 50 ms für die Spanne aller Quellen. FA-32 als Vorschlag bei einem statischen Ziel von 0,1 m in 2 m Entfernung über 100 Bilder ≥ 95 Treffer und ≤ 1 Falschalarm. | Zukunftswert, falsche Klasse, Doppeltreffer, 94 Treffer und zweiter Falschalarm. |
| K8b · IT-12 | Versionierte Objektliste auf `/environment/objects` mit ≥ 5 Hz. Über 5 s ≥ 90 % konstante Kennung für stationäres und zusätzlich bewegtes Objekt. FA-23 separat für dasselbe Radar- und LiDAR-Ziel. | Fehlende Beobachtungen mindern die Quote. Zwei verschiedene Objekte dürfen keine Kennung teilen. |
| K9a · IT-15 | Mindestens 30 unterschiedliche Vorhersagen mit Horizont ≥ 2 s. Fehler bei +1 s gegen separate Referenz, Mittel und empirischer p95 jeweils ≤ 0,25 m. | 29 Vorhersagen, zu kurzer Horizont, kopierte Prognose als Referenz, einzelne Rangüberschreitung. |
| K9b · IT-13 | Mindestens fünf Zustände, Wechsel ≤ 200 ms. 100 definierte Fälle mit erwarteter Wahl und 100 zusätzliche Sicherheitsvorrangfälle. Fehlende Prognose führt lokal zum Halt. | Abkürzung trotz Sperre, erneute Freigabe mit fehlender Prognose, ein falscher Zustand oder ein nicht unterdrückter Fahrwunsch. |
| K9c · IT-14 | Zehn vorgegebene Querungen je einmal, zehn kollisionsfreie Ziele, Planung ≥ 2 Hz. Zeitmarke des Sensors bis zur Solltrajektorie p95 ≤ 200 ms. | Neun Kopien lassen den Modellnachweis offen. Kollision zwischen Stützstellen, eine ausgelassene Planung, 200 001 µs am maßgeblichen Rang. |
| K9c · IT-04/06 | Bei aktiver Kette mittlerer Positionsfehler < 0,20 m. Vier Odometrieziele vor der Folgedrehung jeweils ≤ 0,03 m und ≤ 0,05 rad. | Mittelwert und RMSE getrennt ausweisen. Falscher Bezugsrahmen, inaktive Kette, unerreichtes Einzelziel. |
| K10 · T-13, G4, SV-05 | T-13, K8a und K6 am Zielsystem erforderlich. Für reale Fusion zusätzlich K8b und reale FA-23-Wiederholung. | Simulationsdaten und Prüfsummen allein geben weder reale Fusion noch Z2 frei. FA-28/IT-17 bleiben reserviert. |

Die Vorschläge für FA-31 und FA-32 dienen nur den Gegenproben. Vor einer Projektabnahme sind die Schwellen in K7 zu beschließen. Für VZ-3 ist vor Beschaffung eine eigene Entscheidung erforderlich.
