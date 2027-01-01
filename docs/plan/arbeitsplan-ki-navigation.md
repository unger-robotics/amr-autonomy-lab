# AMR · Arbeitsplan für KI-gestützte Navigation und Erfolgskontrolle

**Entwurf V0.5 · 31.12.2026 · Git-Basis `8cf69c5` · ROS 2 Jazzy**

[KI-Planung für Roboterarm, Mars-Rover und AMR · Kurzfassung V0.2](Gesamtuebersicht-KI-Robotik-V0.2.md)

**Ziel.** Am Mac prüfen, ob der Planer ein geeignetes Ziel auswählt oder zum Warten oder Abbrechen rät. Die tatsächliche Ankunft des autonomen mobilen Roboters (AMR) ist eine eigene Prüfaufgabe.

**Nächster offener Schritt am Fahrzeug bleibt AP08, Schritt 4.** Die Zeitlücken der Vorprobe sind vor der Standprüfung BA-04 zu klären. Am Mac wäre der erste getrennte Auftrag, die erwarteten Urteile für einen Testlauf mit vier Wegpunkten vorab festzulegen. Dieser Entwurf gibt keine Umsetzung, Wiederaufnahme eines Ausbaupakets, Messung, Fahrt oder Änderung am Pi frei.

## 1. Ausgangslage und Zuständigkeiten

- Die [Anforderungsliste L1 v1.18](../anforderungsliste-L1.md) vom 30.12.2026 weist **32 von 91** Anforderungen als erfüllt aus, darunter **27 von 70 MUSS-Anforderungen**. Für FA-14 (SOLL) fehlt der Validierungstab im Dashboard. Deshalb gilt diese Anforderung jetzt als „nicht umgesetzt“.
- Der [Phasenplan v2.11](phasenplan-v2.md) führt K0–K2 als abgeschlossen und G0 als bestanden. K3–K10 sind zurückgestellt oder durch Vorbedingungen blockiert. G1–G4 sind offen. Die Neubewertung von FA-14 ändert keine Freigabe.
- Die [Bestandsaufnahme](bericht-ap08.md) nennt Drive 4.3.0 und Sensor 3.4.1 als zuletzt belegten Flashstand vom 27.12.2026. Der lokale Git-Stand beschreibt den Mac. Vor späteren Versuchen sind Pi, Image, Firmwarepaar und Messwerkzeuge für den jeweiligen Lauf zuzuordnen.
- Der Pi 5 übernimmt Navigation und Überwachung. Die ESP32-S3-Knoten verarbeiten Antrieb und Sensorik. Die [Radregelung](../../README.md) hat einen Solltakt von 50 Hz. Der serielle micro-ROS-Pfad ist die Fahrreferenz. Der direkte CAN-Stopp und ein künftiger CAN-Fahrbefehl haben verschiedene Aufgaben.
- Die [Dashboard-Anbindung](../../amr/scripts/dashboard_bridge.py) kennt `NavigateToPose`, Rückmeldung und Abbruch. [AP11](bericht-ap11.md) enthält Modellversuche mit Querverkehr. Die drei vorhandenen Probeaufnahmen ersetzen keine der Referenzszenen a, b und c aus K7-V.
- Der [Bericht AP04](bericht-ap04.md) dokumentiert für den 15.03.2026 unter ROS 2 Humble vier erfolgreiche Nav2-Zielwerte. Die einzelnen Abfragen der Koordinatentransformation (TF) sind nicht archiviert. IT-06 blieb unvollständig. Eine aktuelle Abnahme unter Jazzy oder über CAN steht weiter aus.

**Grenze der Dashboard-Anzeige.** Die Anbindung setzt `navigating` schon vor der Annahme durch Nav2. `cancelled` kann bereits direkt nach der Abbruchanfrage erscheinen, selbst wenn noch kein Zielverweis vorliegt. Der gemeinsame Anzeigestatus kann durch ein verspätetes Ergebnis eines älteren Ziels überschrieben werden. Diese Aussage betrifft die Anzeige. Der Sicherheitsknoten prüft Rückmeldungen separat anhand von Aktion und Ziel-ID. Für die Prüfung daher das Ergebnis der passenden Nav2-Aktion und den beobachteten Stillstand getrennt belegen.

## 2. Architektur · vom Zielvorschlag zur geprüften Ankunft

**Grundprinzip.** Der Mensch bestimmt Ziel und Prüfkriterien. Der Planer schlägt den nächsten Schritt vor. Über Bewegungen entscheidet die lokale Steuerung. Eine getrennte Prüfung vergleicht das Ergebnis mit dem Ziel. Ein Stopp muss auch ohne Antwort des Planers möglich sein.

### Zwei getrennte Fälle beim AMR

**Oben in der Grafik** erhält der Planer am Mac eine aufgezeichnete oder künstliche Szene. Er schlägt den ersten Wegpunkt (WP1) vor. Der Vorschlag bleibt im Protokoll und kann mit einer vorab festgelegten Referenz verglichen werden. Dabei bleibt der AMR ausgeschaltet.

**Unten** ist eine gesondert freizugebende Fahrt als Beispiel dargestellt. Der Fahrer setzt das Ziel. Das Navigationssystem Nav2 plant den Weg. Die lokale Sicherheitslogik prüft die Fahrbefehle und die Radregelung bleibt auf dem Fahrzeug. Die KI aus dem oberen Beispiel erteilt keinen Auftrag an Nav2.

[![Zwei getrennte Beispiele. Am Mac bleibt WP1 ein Vorschlag. Bei einer unabhängig davon betrachteten Fahrt meldet Nav2 Erfolg. Ohne Außenmessung bleibt die tatsächliche Position unbestätigt.](../assets/ki-architektur-navigation.svg)](../assets/ki-architektur-navigation.svg)

### Die fünf Schnittstellen

Die fünf Namen orientieren sich an [Tencents Beschreibung von Hypa](https://hy.tencent.com/research/hypa?langVersion=zh). Dort kann `act` Bewegungsziele an die Steuerung übergeben. Hier bedeutet `act` für den Planer am Mac nur einen protokollierten Vorschlag. Für den Vergleich genügt ein Fallblatt pro Auftrag.

| Schnittstelle | Daten im Offline-Vergleich | Prüfregel |
|---|---|---|
| `spec` · Was ist festgelegt? | Kartenstand, Kartenrahmen `map`, Zielkatalog, Einheiten, Fahrzeugabmessungen und Zeitgrenzen. | Andere Karte, unbekanntes Ziel oder ungeprüfte Betriebsart schließen einen Zielvorschlag aus. |
| `status` · Welcher Auftrag ist aktiv? | Lauf-, Auftrags- und Zielkennung, Befehlsquelle, Freigabe und Zeitpunkt der letzten Rückmeldung aus dem Fallblatt. | „Angenommen“, „Abbruch angefragt“, „beendet“ und „Stillstand belegt“ getrennt führen. |
| `observe` · Was war zu diesem Zeitpunkt bekannt? | Position und Ausrichtung, Laserscan, Frontabstand, Kante und je nach Aufbau Bild oder Objekte. Quelle, Zeit und Bezugsrahmen mitführen. | Keine späteren Messwerte oder Außenreferenzen zeigen. Bei fehlenden oder veralteten Pflichtdaten keinen Fahrvorschlag zulassen. |
| `act` · Welchen Schritt empfiehlt der Planer? | Ein zulässiges Ziel, Warten oder Abbruch ins Protokoll schreiben. | Keine ROS-Nachricht und kein Zugriff auf den Antrieb. Doppelte, abgelaufene oder fremde Aufträge verwerfen. |
| `finish` · Wann ist die Planung beendet? | Kennung, Grund, Zeitpunkt und verwendete Daten des Vorschlags festhalten. | Das Ende des Offline-Falls sagt nichts über eine Zielankunft aus. Verspätete Ergebnisse eines früheren Ziels bleiben diesem Ziel zugeordnet. |

**Fahrbetrieb nach SIA-15.** Nur die [Sicherheitslogik](../../amr/scripts/cliff_safety_node.py) darf auf `/cmd_vel` veröffentlichen. Schutzfunktionen haben Vorrang. Nach der [lokalen Regel D-10](bericht-ap02.md#d10) übernimmt der Joystick schon mit einem Nullbefehl. Für die ausdrückliche Rückgabe an Nav2 müssen ein manueller Nullbefehl, aktuelle Sensordaten ohne Sperrgrund und ein gültiges Ziel mit höchstens 0,5 s alter Rückmeldung vorliegen. Erst neue Befehle nach der Rückgabe dürfen wieder wirken. Die Prüfung am Fahrzeug in K3 steht aus.

### Nutzen für die Navigation

**Warten oder umfahren?** Regelwerk und KI erhalten dieselbe Szene mit einem querenden Wagen. Beide müssen vom selben Haltepunkt aus entscheiden, ob ein Umweg zulässig und schneller wäre. Die tatsächliche spätere Wartezeit bleibt ihnen verborgen.

**Ist der AMR angekommen?** Ein Nav2-Erfolg und ein gemessener Fehler von 4 cm können gleichzeitig vorliegen. Bei sonst vollständigen Daten fällt IT-05 damit durch, denn zulässig sind höchstens 3 cm. Auch ein bestandenes IT-05 bestätigt die Position nur innerhalb des eigenen Ortungssystems. Eine unabhängige Messung kann einen gemeinsamen Karten- oder Ortungsfehler aufdecken.

## 3. Beurteilung am Mac · ohne Roboter

Der Vergleich kann unabhängig von der Diagnose am Fahrzeug vorbereitet werden. Er nimmt weder K3 noch K7 bis K10 wieder auf. Die [Aufzeichnungen](../../README.md) können Fahrbefehle enthalten. Nur die zum Entscheidungszeitpunkt verfügbaren Daten im isolierten Offline-Fall berücksichtigen. Keine Aufzeichnung in einen verbundenen Fahrzeugbetrieb einspielen.

| Schritt | Aufgabe | Erwarteter Beleg |
|---|---|---|
| 1 · Referenz festlegen | Die vier lokalen Wegpunkte aus [IT-05](../../amr/scripts/nav_test.py) mit der Startpose nach `map` drehen und verschieben. Auch die Gier umrechnen. Die KI sieht jeweils nur einen Auftrag und die bis dahin verfügbaren Daten. | Sollwerte in m und rad, Reihenfolge, Kennungen, Zeitfenster und Urteile vor der Auswertung fixieren. Eine gedrehte Startpose als Gegenprobe verwenden. |
| 2 · Identität und Abschluss prüfen | Fälle aus Abschnitt 4 mit künstlichen Daten beurteilen. Zusätzlich gleichzeitige Anfragen, manuelle Übernahme und das verspätete Ergebnis nach Abbruch einplanen. | Für jeden Vorschlag Annahme oder Ablehnung begründen. Ein Einzelziel schließt den vierteiligen Test nicht ab. Kein zweiter Auftrag oder falsches Erfolgsurteil bei doppelter ID. |
| 3 · Warten oder ausweichen | Im [AP11-Modell](../../validation/P-AD2/ap11.md) vom selben Haltepunkt aus prognostizierte Restwartezeit plus Weiterfahrt mit einem zulässigen Umweg vergleichen. Die tatsächliche spätere Wartezeit bleibt verborgen. | Bei blockierter Strecke gemäß [Entscheidungsregel](../../scripts/ap11_lab.py) den Umweg nur wählen, wenn er schneller ist. Bei Gleichstand warten, ohne gültige Prognose im Modell anhalten. |
| 4 · Vorschläge vergleichen | Regel und KI auf denselben zuvor zurückgehaltenen Fällen vergleichen. Entscheidung und Verlauf getrennt prüfen. | Je Verfahren korrekte Ziele, unzulässige Vorschläge, richtige Stopps, falsche Erfolgsmeldungen und Entscheidungsdauer mit Fallzahlen berichten. Ein sicherer Abbruch ist kein erreichtes Ziel. |

**Umfang des Modellnachweises.** Der [Prüfplan AP11](pruefplan-ap11.md) unterscheidet K9b und K9c. IT-13 bewertet die Wahl bei mindestens fünf Zuständen und Wechseln in höchstens 200 ms mit 100 definierten Fällen und 100 zusätzlichen Vorrangfällen. IT-14 verlangt zehn verschiedene Querungen mit zehn kollisionsfreien Zielankünften, Planung ab 2 Hz und höchstens 200 ms vom Sensor bis zur Solltrajektorie im 95. Perzentil. Auch zwischen zwei berechneten Positionen auf Kontakt prüfen. Kopien ersetzen keine fehlende Szene. Diese Modellfälle zählen nicht für IT-18 am Fahrzeug.

## 4. Zielmeldung, interne Messung und unabhängige Erfolgskontrolle

1. **Nav2-Ausgang.** Den Aktionsstatus genau einer Zielkennung zuordnen. Annahme, laufenden Auftrag, Zeitüberschreitung, Abbruchanfrage, bestätigten Abbruch und Erfolg unterscheiden. Für tatsächlichen Stillstand zusätzlich Messwerte und Beobachtung verlangen.
2. **IT-05 in `map`.** Der Navigationstest ermittelt für jedes Ziel dreimal die Lage von `base_link` (Fahrzeug) im Kartenrahmen `map`. Die drei gültigen Positionswerte arithmetisch und die Gierwinkel zirkulär mitteln. Die [Auswertung](../../amr/scripts/validation_results.py) verlangt die vollständige Folge WP1 bis WP4 mit je `ERREICHT`, Positionsfehler ≤ 0,03 m und absolutem Gierfehler ≤ 0,05 rad. Vor dem Vergleich nicht runden.
3. **Zusätzliche Datenprüfung als Vorschlag.** Der Test fragt jeweils die letzte verfügbare Transformation ab. Im Ergebnis fehlen die einzelnen Zeitstempel der drei Abfragen. Mehrere Abfragen können dieselbe Beobachtung liefern. Vor einer neuen Reihe festlegen, wie drei unterschiedliche, gültige und frische Beobachtungen im richtigen Zeitfenster belegt werden. Eine fehlende oder doppelte Zeitmarke lässt diesen Zusatznachweis offen.
4. **Externe Kontrolle als Vorschlag.** Nav2 und TF können denselben Lokalisierungsfehler teilen. Fahrzeugbezugspunkt und Ausrichtung an vermessenen Bodenmarken oder mit einer extern kalibrierten Kamera vergleichen. Zuordnung zur Karte, Zeitfenster, Toleranzen und Unsicherheit vorab festlegen. Einen belegten Widerspruch als Abweichung ausweisen und die Ursache klären. Fehlt die Referenz oder umfasst das Unsicherheitsintervall sowohl zulässige als auch unzulässige Werte, bleibt das Außenurteil offen. Das IT-05-Ergebnis separat erhalten.

| Vorab definierter Prüffall | Erwartetes Urteil |
|---|---|
| Vollständige Folge mit allen vier Erfolgen, WP1 genau 0,03 m und 0,05 rad, übrige Ziele innerhalb der Grenzen | IT-05 `PASS`. Die externe Bestätigung bleibt eine eigene Aussage. |
| Gleiches Szenario, WP1 bei 0,04 m | IT-05 `FAIL` trotz Erfolgsmeldung. |
| Ein Wegpunkt fehlt, ist vertauscht oder hat nur zwei gültige TF-Abfragen | IT-05 `UNVOLLSTÄNDIG`. Fehlende Messwerte offenlassen. |
| Nur für WP1 liegt eine Nav2-Erfolgsmeldung vor, die Außenmessung fehlt | Einzelmeldung dokumentieren. Die Viererfolge für IT-05 ist unvollständig. Die externe Bestätigung bleibt offen. |
| Dashboard zeigt `cancelled`, das zugehörige Aktionsergebnis fehlt | Abbruch unbestätigt. Ein Stillstand ist getrennt nachzuweisen. |
| Altes Ziel meldet Erfolg, während ein neues läuft | Altes Ergebnis getrennt ablegen. Das neue Ziel bleibt offen. |
| Hindernis löst einen korrekten Halt vor dem Ziel aus | Schutzreaktion getrennt bewerten. Der Halt belegt keine Zielankunft. |

## 5. Nachweisweg am Fahrzeug

Maßgeblich bleibt der [Arbeitsplan nach AP00–AP11](naechste-schritte.md). Die Ergebnisse vom Mac ersetzen keinen Prüfpunkt. Die Freigabe für die frühere Vorprobe auf dem Bock ist ausgeschöpft. Schritt 5 hat noch nicht begonnen.

### Schritt 4 · Zeitlücken vor dem Bodenlauf klären

1. **Stand abgleichen.** Vor einem neuen Lauf Pi, Mac, CAN-Signaldatenbank (DBC), Jazzy-Image, Flashbelege, Versorgung, Messmittel und Uhren zuordnen. Bei der Bestandsaufnahme wichen die DBC-Stände auf Mac und Pi voneinander ab. Vor einem Neubau den Rückweg einschließlich Image und Bauoptionen belegen. Ein Firmwarewechsel wäre eine eigene Entscheidung.
2. **Lücken lokalisieren.** In [Fenster A](bericht-ap08.md#zeitluecken) fehlen zwei Odometriewerte, die der zweite Beobachter empfangen hat. Die Ursache ist offen. Auch mit nur einem Beobachter traten Empfangspausen über 100 ms auf. Nach gesonderter Freigabe kurz im gesicherten Stand je Kanal mit einem Beobachter Eingang in der Middleware, verfügbare Sequenznummer und Callback-Zeit vergleichen. Fehlen Werte bereits beim Eingang, die Agentenprotokolle prüfen. Bei regelmäßigem Eingang die Verarbeitung im Beobachter untersuchen. Keine Interpolation oder Ergänzung aus anderen Spuren. Bei ungeklärter Abdeckung bleibt der Bodenlauf zurückgestellt.
3. **BA-04, OP-11 und T-05.** Erst nach Klärung und gesonderter Freigabe 600 s mit Bodenkontakt bewerten. Eine neue Lauf-ID und die Aufbauangabe `ground` vorsehen. Untergrund, Montage und Licht festhalten. Durchgehend `/cliff = false`, keine Bewegungsvorgabe auf `/cmd_vel`, Längsgeschwindigkeit und Gierrate aus `/odom` exakt null sowie beobachteter Stillstand sind gemeinsam erforderlich. Ein Nullbefehl zählt nicht als Bewegungsvorgabe. Nullbefehle allein belegen keinen Stillstand. Kontaktverlust und Rückkehr getrennt am gesicherten Aufbau prüfen.

Für `/cliff` und `/odom` dürfen die Empfangslücken einschließlich der Fensterränder höchstens 100 ms betragen. Dieselbe Grenze für die Zeitabstände aufeinanderfolgender Odometriewerte auf der Quelluhr prüfen. Null Fehlalarme bei einer Lücke ergeben `INCOMPLETE`. Belegter Fehlalarm, Bewegungsvorgabe oder Bewegung ergeben `FAIL`. Die weiße Karte der Vorprobe belegt den Signalwechsel, keinen Stillstand auf dem Boden.

### Schritt 5 · nur nach Wiederaufnahme von K3

Die [Prüfkriterien AP08](pruefplan-ap08.md) gelten am gesicherten Prüfstand. Vor den Hauptläufen aus einer eigenen CAN-Vorprobe die zulässige Zeitdifferenz beim Senderwechsel begründen. Die Meldefrist für SIA-18 vor dem Versuch bestätigen. Die drei Sekunden für SIA-18 sind ein Vorschlag. Demowerte begründen keine Freigabe.

| Prüfung | Erforderlicher Nachweis |
|---|---|
| Sensorpfad und Vorrang in K3 | IT-10, SA-15, SIA-18 einschließlich Ausfall und Rückkehr beider Steuergeräte prüfen. IT-18 verlangt genau einen Herausgeber auf `/cmd_vel` und 100 von 100 belegte Vorrangfälle, je 50 mit Nav2 oder Joystick zuerst. Falsche Quelle ergibt `FAIL`, fehlender Fall `INCOMPLETE`. |
| Lastprofile und T-10 | Vor einem Sensor-Flash am vorhandenen MCP2515 dasselbe Firmwarepaar und dieselbe Konfiguration verwenden. A1 ohne und A2 mit Objekterkennung jeweils 600 s. Der frühere A1-Lauf mit 4.3.0/3.3.0 deckt das Paar 4.3.0/3.4.1 nicht ab. NFA-19 verlangt je periodischer ID höchstens 1 % Verlust je 120 s. Für G1 gelten je Profil und ID weniger als 0,1 % in 600 s sowie kein Zuwachs von `rx_over_errors` und `bus_error`. |
| IT-09 und NFA-21 in A2 | Volllast mit Bildübertragung, Overlay, Gemini und Bedienung gleichzeitig nachweisen. Maximum aller 100 eindeutig zugeordneten Latenzen unter 300 ms. Heartbeat mindestens 5 Hz, größte Lücke höchstens 500 ms, Totmann jeweils unter 500 ms. 6 000 Servoempfänge am zweiten XIAO gesondert belegen. |
| Stoppwege | [AP03](pruefplan-ap03.md) und AP08 nach Messpunkt trennen. T-07 vom Empfang des Kantensignals bis zum Nullbefehl unter 50 ms. IT-08 vom Ende des ersten positiven CAN-Frames `0x120` bis zur Sperre beider Antriebe unter 20 ms. Bremsweg am Boden bleibt J5 vorbehalten. |

**Entscheidung vor K4.** K3 einschließlich BA-04, BA-05 und IT-18 sowie G1 mit T-10 und IT-09 getrennt bewerten. Erst nach positivem Abschluss beider Prüfgruppen und Klärung von D-07 und D-10 folgt K4. Im Schattenbetrieb wirkt allein die serielle Referenz. Ein technisches `PASS` entscheidet weder über die Hardwarewahl D-01 noch über eine Fahrt.

### Schritt 6 · J5 und nachfolgende Nachweise

Jan gibt den konkreten Versuch und die Fläche gesondert frei. Vorher Prüfstandsergebnisse, Abbruchmöglichkeit und Messaufbau dokumentieren. Bei unklarer Befehlsquelle, ausgefallener Schutzfunktion oder ungeklärtem Kantensignal die Reihe unterbrechen. Durch Kabelzug beeinflusste Läufe kennzeichnen und wiederholen.

1. Zuerst Kantenstopp, Bremsweg und offene Fahranteile aus AP08 beurteilen. Dann IT-02 mit weniger als 5° Fehler nach 360° und IT-03 über 1 m mit weniger als 5 cm Drift und weniger als 5° Richtungsfehler.
2. IT-05 nach Abschnitt 4 und dem [Prüfplan AP04](pruefplan-ap04.md) auswerten. Für [IT-06](../../amr/scripts/nav_square_test.py) die vier Ziele einer eigenen Quadratfahrt in `odom` jeweils vor der Folgedrehung gegen dieselben Fehlergrenzen prüfen. FA-10 verlangt zusätzlich zehn einzeln belegte kollisionsfreie Anfahrten.
3. Bei [K7-V](../../planung/testanleitung_k7v.md) bleiben a und c Standaufnahmen. Nur für `b_nav2` nach eigener J5-Freigabe 60 s mit Referenzweg vorsehen. Der Fahrer setzt das Ziel. Alle drei Originalaufnahmen vor der Zuordnung zum Tag prüfen. KI-Vorschläge erst im Nachgang vergleichen.
4. IT-07 zum Andocken erst nach Analyse von Fahrt 9 als eigene Reihe planen. Mindestens acht Erfolge in zehn Versuchen und für jeden Erfolg ein ungerundeter absoluter Versatz unter 2 cm.

**Z1 und Z2 getrennt fortführen.** J5 auf der seriellen Referenz ersetzt keine CAN-Fahrt. Vor K5 verlangt G2 IT-10, T-14 und T-15 sowie den Vorrangnachweis aus K3. Vor CAN-Fahrten stehen IT-11 am Prüfstand und eine eigene Bodenfreigabe. G3 erfordert IT-02, IT-03 und IT-06 über CAN vor K6. Für K6 und den Abschluss von Z1 bleiben SV-04 und die dokumentierte Systemabnahme erforderlich. Für Z2 kann die Modellarbeit nach G0 getrennt erfolgen. FA-31 und FA-32 bleiben Vorschläge. G4 verlangt T-13 sowie abgeschlossene K8a und K6. Die reale Sensorfusion benötigt zusätzlich K8b und den realen Nachweis FA-23. SV-05 mit realen Daten bleibt gesondert nachzuweisen.

## 6. Protokoll je Lauf

Das [gemeinsame Prüfprotokoll](Gesamtuebersicht-KI-Robotik-V0.2.md#pruefprotokoll) führt je Prüfebene eine eigene Laufkennung. Offline-Auswertung, Modell, Prüfstand, Standprobe am Boden und Fahrt getrennt ausweisen. Jede Freigabe mit Umfang dokumentieren. Ein KI-Zugriff auf die Fahrzeugsteuerung wäre ein eigener Auftrag.

- **Softwareversion und Datenquelle.** Git-Stand der Auswertung, Kartenstand, gegebenenfalls Pi-Image und eingesetztes Firmwarepaar festhalten. Pro Ziel die Aktionskennung, Rohdatenpfade und Prüfsummen sichern. Künstliche Eingaben kennzeichnen.
- **Zeitstempel.** Für Nav2, jede verfügbare TF-Beobachtung und die Außenmessung jeweils Uhr und Zeitfenster angeben. Bei BA-04 die Quellzeit der Odometrie und die Empfangszeit je Beobachter getrennt führen.
- **Messunsicherheit und Urteil.** Soll, Ist, Einheit und Ermittlung der Unsicherheit für Position, Gier und Zeit dokumentieren. Unbekannte Unsicherheit kenntlich machen. Nav2-Ergebnis, IT-05 und Außenmessung getrennt beurteilen. Bei 4 cm internem Fehler und sonst vollständiger Viererfolge bleibt IT-05 auch ohne Außenmessung `FAIL`. Nur die externe Bestätigung bleibt in diesem Beispiel offen.
