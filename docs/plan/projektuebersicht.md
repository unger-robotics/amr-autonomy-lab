# AMR-Projektübersicht · Autonomes Fahren im Raum

**Planungsstand 30.12.2026** · Der mobile Roboter soll im Innenraum selbstständig sein Ziel erreichen und auf Hindernisse reagieren.

## 1. Anforderungsliste L1

Die [Anforderungsliste L1 v1.18](../anforderungsliste-L1.md) weist **32 von 91 Anforderungen** als erfüllt aus, darunter **27 von 70 MUSS-Anforderungen**.

| Bereich | Erfüllt | Beispiel für ein Prüfkriterium |
|---|---:|---|
| Funktionen | 8 von 27 | **FA-10** · Zehn von zehn Zielanfahrten ohne Kollision. |
| Leistung und Qualität | 10 von 21 | **NFA-05** · Bei autonomer Fahrt höchstens 0,15 m/s. |
| Schnittstellen | 10 von 22 | **SA-11** · Fahrbefehle über CAN mit 50 Hz (±10 %). |
| Sicherheit | 4 von 21 | **SIA-01** · Der Pi sendet nach einer Kantenmeldung in weniger als 50 ms einen Nullbefehl. |

**Dashboard (FA-14)** · Die fünf geforderten Phase-5-Ergebnisse fehlen im aktuellen Dashboard. Der Nachweis ist wieder offen.

**Andocken (FA-16)** · In Versuch 9 betrug der seitliche Versatz 3,18 cm. Erlaubt sind weniger als 2 cm.

## 2. Phasenplan

Im [Phasenplan v2.11](phasenplan-v2.md#paketstand) sind **3 von 14 Ausbaupaketen abgeschlossen**. Referenzwerte (K0), Zielarchitektur (K1) und CAN-Signalkatalog (K2) liegen vor. Der [Prüfpunkt G0](phasenplan-v2.md#gates) ist bestanden. K3 bis K10 sind zurückgestellt, G1 bis G4 bleiben offen. Die Simulation für Z2 kann parallel zu Z1 laufen.

| Z1 · Fahrzeugbasis (AP08 bis AP10) | Z2 · Autonomes Fahren (AP11) |
|---|---|
| **K3** · Sensorpfad und Befehlsvorrang prüfen. | **K7** · Schnittstellen und Simulation aufbauen. |
| **K4** · CAN-Befehle ohne Motorwirkung vergleichen. | **K8a/b** · Objekte erkennen und Umfeld modellieren. |
| **K5** · Nach G2 über CAN fahren und stoppen. | **K9a–c** · Bewegungen vorhersagen, Manöver wählen und die Trajektorie planen. |
| **K6** · Nach G3 CAN im Betrieb und USB nur für den Service nutzen. | **K10** · Nach G4 den Radarsensor einbinden. |
| **SV-04** · Zehn Ziele kollisionsfrei über CAN anfahren. | **SV-05** · Gesamtkette mit realem Radar prüfen. |

## 3. Arbeitsplan

Im [Korrekturauftrag](arbeitsplan-korrekturen.md) betreffen AP00 bis AP03 die Steuerung und Sicherheit, AP04 bis AP07 die Prüfverfahren. Die lokalen Tests sind abgeschlossen. Der Akkuschutz (AP03d) und die Abnahme am Fahrzeug bleiben offen.

Im [Arbeitsplan](naechste-schritte.md) ist **Schritt 4 von 6** für [AP08](arbeitsplan-korrekturen.md#ap08) teilweise erledigt. Die Standprüfung am Boden steht noch aus.

| Schritt | Schwerpunkt | Stand und nächste Aufgabe |
|---|---|---|
| 1 bis 3 | Am Mac erledigt | Stillstand und Befehlsvorrang an Testdaten geprüft, Messpunkte und Versionen abgeglichen und Gegenproben für AP09 bis AP11 abgeschlossen. |
| **4** | **Standprüfung BA-04 (T-05)** | Bei der [Vorprobe auf dem Bock](bericht-ap08.md#schritt-4) fehlten Messwerte. Nach gesonderter Freigabe zuerst die Ursache klären. Erst dann den AMR **600 s im Stand mit Bodenkontakt** prüfen. Der Kantensensor darf keinen Fehlalarm auslösen. Die Daten lückenlos aufzeichnen und den Stillstand unabhängig belegen. |
| 5 | Prüfstand | Nach Wiederaufnahme von K3 den CAN-Empfang je 600 s ohne und mit Objekterkennung messen. Vor K4 den Abschluss von K3 samt Befehlsvorrang (IT-18) und die bestandene Lastprüfung G1 für CAN und Bedienung getrennt belegen. |
| 6 | Fahrversuche J5 | Erst nach gesonderter Fahrfreigabe unter ROS 2 Jazzy den Kantenstopp, den Bremsweg und die Navigation prüfen. Das Andocken separat testen. |
