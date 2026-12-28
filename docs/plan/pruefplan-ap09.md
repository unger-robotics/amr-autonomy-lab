# AP09 · Prüfplan für den CAN-Schattenbetrieb

**Lokal vor der Implementierung · 27.12.2026 · [Arbeitsauftrag](arbeitsplan-korrekturen.md#ap09)**

Der Mac prüft ausschließlich gespeicherte Beobachtungen und künstliche Daten. Die serielle Referenz bleibt im Modus `CAN_SHADOW` die einzige wirksame Quelle. Ein unbekannter Messpunkt bleibt offen. Der Prüfstand sendet keine Befehle. Es entsteht keine Fahrfreigabe.

| Prüfung | Erwartung | Gegenprobe |
|---|---|---|
| Herkunft | Aktuelle DBC, 0x400, 8 Byte, Modus 1. Gleicher Lauf, Start, Messzyklus und gemeinsame Zeitbasis | Andere Kennung, Länge oder Modus verhindern Bestehen. Ein 4-Bit-Zähler allein ist kein Zuordnungsschlüssel. |
| IT-10 · NFA-16 | Beide Sollwerte in Schritten zu 0,001 m/s bzw. rad/s vergleichen. Höchstens eine Stufe, mindestens 99,9 % der Solltakte exakt. | 999/1 000 exakt und ein Schritt bestehen. Zwei Schritte oder nur 998/1 000 exakt scheitern. |
| IT-10 · Verlust und NFA-20 | Empfangsverlust unter 0,1 %. Median ≤ 25 ms, p95 ≤ 60 ms nach AP07. | 1/1 000 fehlt und verfehlt die Grenze, 1/1 001 unterschreitet sie. Verspätete Werte bleiben in der Zeitstatistik und zählen nicht als exakt. |
| T-11 · Vorschlag für G2 | Zyklisch 50 Hz ± 10 % bei wechselnden, konstanten und ausbleibenden Eingaben. Pi-Ausgabe bis berechnete Stellgröße p95 ≤ 40 ms. | 10-Hz-Vergleich und 50-Hz-Bus getrennt ausweisen. Fremder Lauf, Boot, Uhr, Fenster, Zyklus oder Rahmen lässt den gemeinsamen Nachweis offen. Taktfehler, Längendefekt und 40 001 µs erkennen. Weder PWM noch Stillstand aus einer Berechnung ableiten. |
| T-14 · SIA-19 | 100 von 100 einzeln identifizierten Fehlern erkannt. CRC, Zählersprung und Wiederholung vertreten. Gültige Gegenprobe für jeden Fall. | Ein übersehener Fehler, pauschale Ablehnung oder jede CAN-Wirkung scheitert. Übergang 15 auf 0 gültig. |
| T-14 · SIA-20 | 5 s blockierte Dashboard-Bridge. Gateway erzeugt Zähler und CRC ohne Lücke. | Zählerlücke, falscher Erzeuger, unvollständiges Intervall oder Watchdog-Auslösung verhindern Bestehen. |
| T-15 · D-11 | Null vor dem ersten Eingang. Ab 300 ms ohne frischen ROS-Eingang zyklisch null, spätestens nach 350 ms auf dem Bus. Neuer Eingang erneuert den Sollwert. | Einen verfrühten oder ausbleibenden Nullbefehl erkennen. Keine Verriegelung allein wegen der Ersatznull. |
| T-15 · D-05 und SIA-17 | CAN-Ausfall ab 300 ms nur diagnostizieren. Ausfall der seriellen Quelle ab 500 ms verriegeln. | 1 µs vor und auf der Grenze prüfen. Frische Daten allein dürfen FAILSAFE nicht aufheben. Ursache beseitigen und explizit entriegeln. |
| G2 | K3, G1, IT-18 und Belege am Fahrzeug bleiben gesondert offen. | Weder ein vollständiger Testdatensatz noch ein leerer Lauf schließt G2. |

Die lokalen Prüfregeln und die späteren Messpunkte stehen im [P-CAN3-Ablauf](../../validation/P-CAN3/README.md). [Ergebnisse](bericht-ap09.md).
