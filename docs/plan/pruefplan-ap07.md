# AP07 · IT-10 und passive CAN-Diagnose

**[Arbeitsauftrag B6](arbeitsplan-korrekturen.md#ap07) · vor der Implementierung festgelegt**

## Versuchsregel für die lokale Auswertung

Zwei getrennte JSONL-Spuren mit gemeinsamem Lauf, Knotenstart, CAN-ID und Sequenz oder Erfassungszeit desselben Quellwerts. Identische Empfangszeiten oder Werte allein liefern keine Zuordnung. Empfangszeiten beider Pfade in µs auf derselben monotonen Uhr am Pi. Die Zeit bezieht sich auf den jeweiligen Eingang vor der Auswertung. Keine Zuordnung über Neustarts. Quellen ohne Schlüssel, mehrfache Schlüssel und unvollständige Pflichtfelder bleiben offen.

| Fall | Sollurteil |
|---|---|
| Konstanter Wert, 20-ms-Takt, CAN um einen Takt verspätet | Versatz 20 ms statt 0 ms |
| Veränderte Werte und Reihenfolge, 25 gegen 20 Hz, Lücken und Duplikate | Nur gemeinsame eindeutige Schlüssel zählen. Fehlende Gegenstücke je Richtung und verworfene Zeilen sind sichtbar. |
| Direkt kopierte Gleitkommazahl oder Zustand | Nur identische Werte bestehen. |
| Ganzzahl mit 0, 1, 2 Stufen Differenz | PASS, PASS, FAIL, auch bei negativen Werten |
| Orientierung als Quaternion | Winkel mit Umlauf berücksichtigen. Keine Behauptung über die Bitgleichheit eines rekonstruierten Winkels. |
| Median 25 ms und p95 60 ms sowie jeweils 1 µs darüber | Grenze eingeschlossen. Alle eindeutigen Paare zählen zur Zeit. Über 60 ms separat aus dem Wertevergleich ausschließen. |
| Batterie 2 Hz, Abschaltung 1 Hz plus Ereignis, fehlender Leistungsgegenwert | Eigene Messpunkte. Nur bestätigte gleiche Quellzyklen. Bei fehlender Pflichtreferenz INCOMPLETE. |
| Passive Brücke bei gleichzeitigem Sensor-Agenten | Separate CAN-Topics. Kein Servo-Abonnement und kein 0x150, auch bei direktem Aufruf. |
| Kein, ein oder beide Heartbeats, Ausfall und Wiederkehr, Fehlerframe | Je ECU getrennt. Alter aller periodischen IDs und Busfehler auf `/can/health` alle 500 ms. Fehlerframes erneuern keinen Datenzeitstempel. |

**Lokale Vorschläge.** Mindestens 20 eindeutige, zeitlich verwendbare Paare je Pflichtsignal, damit die empirische p95-Stufe höchstens 5 Prozentpunkte beträgt. Unterschiedliche Raten können fehlende Gegenstücke erklären. Lücken werden ausgewiesen und lassen die lokale Bestehensentscheidung offen. Zeitgrenzen auch bei langsamen Signalen separat prüfen. Für SIA-18 vorläufig drei Perioden ab Start oder letztem gültigem Heartbeat. Die Tests sichern die Grenzfälle ab. Auswahl und Umfang der Fahrzeugmessung sowie die Frist bleiben vor der Abnahme zu bestätigen.

Die Prüfung nutzt lokale Replay-Daten. Ein vorhandener Bag ohne gemeinsamen Schlüssel reicht nicht zur Abnahme. AP08 und der wirksame Fahrpfad gehören nicht zur Umsetzung.

[Ergebnisse der lokalen Prüfung](bericht-ap07.md)
