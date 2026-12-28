# 3. Anforderungsanalyse

**Einordnung für den AMR, 28.12.2026.** Dieses Kapitel erklärt die Herleitung. Die [Anforderungsliste L1](../docs/anforderungsliste-L1.md) führt die verbindlichen Prüfkriterien und den jeweiligen Nachweisstand. Die ursprünglichen Kürzel F01–F07 und N01–N05 sind Kapitelverweise. Abschnitt 3.5 ordnet sie L1 zu. Die [LaTeX-Fassung](latex/kap3.tex) verwendet dieselben Zuordnungen.

## 3.1 Leitfrage, Einsatzszenario und Systemgrenze

Die Leitfrage dieses Kapitels lautet: Welche Anforderungen muss ein kostenguenstiges autonomes mobiles Robotersystem erfuellen, damit Fahrkern, Sensor- und Sicherheitsbasis, Lokalisierung und Kartierung, Navigation sowie Bedien- und Leitstandsebene in einem Innenraum belastbar zusammenarbeiten?

Der AMR soll in einem strukturierten Innenraum zwischen definierten Zielen fahren und auf wechselnde Hindernisse reagieren. Der Kleinladungsträger (KLT) veranschaulicht einen Auftrag aus der Intralogistik. Eine beladene Fahrt ist für Z1 und Z2 nicht gefordert. Das Andocken ist eine gesonderte Untersuchung an einer Station ohne Ladefunktion.

Der Anwendungsfall gliedert sich in fuenf aufeinanderfolgende Schritte. Zunaechst erzeugt das System eine Karte oder nutzt eine vorhandene Karte zur Re-Lokalisierung. Anschliessend nimmt die Bedien- und Leitstandsebene ein Missionskommando entgegen, etwa eine Zielanfahrt zu einem definierten Punkt. Danach plant die Navigation einen globalen Pfad und uebergibt Sollgroessen an den Fahrkern. Waehrend der Fahrt ueberwacht die Sensor- und Sicherheitsbasis den Nahbereich, den Energiezustand und sicherheitsnahe Ereignisse. Nach Erreichen des Zielpunkts meldet die Benutzeroberflaeche das Ergebnis und erlaubt einen Folgeauftrag oder einen sicheren Halt.

Fuer die Anforderungsableitung ist die Systemgrenze entscheidend. Bestandteil der Kernarchitektur sind Fahrkern, Sensor- und Sicherheitsbasis, Lokalisierung und Kartierung, Navigation, Sicherheitslogik, Freigabelogik sowie die Bedien- und Leitstandsebene. Eine Sprachschnittstelle gehoert zur geplanten Ausbauarchitektur. Sie darf nur freigegebene Missionskommandos erzeugen und keine rohe Motoransteuerung ausloesen. Nicht Gegenstand der Kernvalidierung sind Aussenbetrieb, Treppenfahrt, freies semantisches Weltmodell oder vollautomatisches Greifen.

---

## 3.2 Technische Randbedingungen und Restriktionen

### 3.2.1 Hardware- und Plattformrandbedingungen

Die Systemarchitektur folgt einer verteilten Aufteilung zwischen Host-Ebene und Mikrocontroller-Ebene. Der Raspberry Pi 5 uebernimmt hostseitige Funktionen wie Lokalisierung und Kartierung, Navigation, Benutzeroberflaeche, Telemetrie, Audio-Rueckmeldung und spaetere Sprachverarbeitung. Zwei XIAO-ESP32-S3-Mikrocontroller uebernehmen hardwarenahe Aufgaben. Der Drive-Knoten bildet den Fahrkern mit Motoransteuerung, Encoder-Auswertung und Odometrie. Der Sensor-Knoten bildet die Sensor- und Sicherheitsbasis mit IMU, Ultraschall, Kanten-Erkennung und Batterieueberwachung. Diese Rollenverteilung entspricht der Roadmap-Terminologie und trennt zeitkritische Regelung von blockierenden Sensorzugriffen.

Als Sensorik dienen ein LiDAR fuer die 2D-Umgebungserfassung, eine inertiale Messeinheit fuer Drehraten- und Beschleunigungsdaten, ein Ultraschallsensor fuer den Nahbereich, ein Cliff-Sensor fuer Kanten und eine Batterieueberwachung fuer den Energiezustand. Die Referenz-Roadmap ordnet diese Komponenten explizit den Phasen Fahrkern, Sensor- und Sicherheitsbasis sowie Lokalisierung und Kartierung zu.

### 3.2.2 Software- und Kommunikationsrandbedingungen

Auf dem Raspberry Pi 5 läuft ROS 2 Jazzy im Container. Der Fahrkern und die Sensorbasis sind über micro-ROS seriell angebunden. CAN über den MCP2515 überträgt bereits Telemetrie und das Kantensignal. Die Übernahme des Fahrbefehls durch CAN erfolgt stufenweise gemäß [Phasenplan](../docs/plan/phasenplan-v2.md#paketstand).

Ein freigegebener Missionsauftrag führt über die Navigation zur Quellenauswahl. Joystick und Navigation wirken über die Sicherheitslogik. Nur diese darf auf `/cmd_vel` publizieren (SIA-15). Der direkte Kantenstopp über CAN reagiert unabhängig davon im Fahrkern (SIA-03).

### 3.2.3 Umgebungs- und Sicherheitsrandbedingungen

Die Arbeit betrachtet einen ebenen Innenraum mit bekannten oder kartierbaren Strukturen. Zulaessig sind Waende, Moebel, Tueren, Engstellen und bewegliche Hindernisse wie Personen. Nicht zulaessig sind Aussenflaechen, nasse Untergruende, starke Steigungen oder ungesicherte Treppenfahrten. Eine erkannte Kante ist kein zu passierendes Hindernis, sondern ein Abbruchkriterium fuer die Bewegung.

Die Grenzwerte hängen von der Betriebsart ab. NFA-05 begrenzt die autonome Fahrt auf 0,15 m/s, NFA-06 die manuelle auf 0,40 m/s. Für die Zielgenauigkeit nach FA-03 gelten je Ziel höchstens 0,03 m Positionsfehler und 0,05 rad absoluter Gierfehler. IT-05 wertet Nav2 in `map` aus, IT-06 die Quadratfahrt in `odom`. Für das Andocken gilt FA-16 mit IT-07.

---

## 3.3 Funktionale Anforderungen

### F01 — Fahrkern mit reproduzierbarer Grundbewegung

Der Fahrkern muss lineare und rotatorische Bewegung reproduzierbar ausfuehren. Dazu gehoeren Motoransteuerung, Encoder-Auswertung, Odometrie und die Umsetzung von Geschwindigkeitskommandos. Der Fahrkern muss eine Geradeausfahrt ueber $1\,\mathrm{m}$ mit kleinem Seitenfehler, eine Rotation um $360^\circ$ mit reproduzierbarem Winkelfehler und einen sicheren Stopp ohne ungewolltes Nachlaufen unterstuetzen. Diese Forderung leitet sich direkt aus Phase 1 der Roadmap ab.

### F02 — Sensor- und Sicherheitsbasis mit priorisierten Schutzfunktionen

Die Sensor- und Sicherheitsbasis muss IMU-Daten, Nahbereichsdaten, Batteriedaten und Kanteninformationen in definierter Form bereitstellen. Sicherheitsnahe Signale muessen gegenueber Komfort- oder Diagnosefunktionen priorisiert werden. Eine erkannte Kante muss die Bewegungsfreigabe sperren und einen sicheren Halt ausloesen. Die Batterieueberwachung muss einen kritischen Energiezustand melden, bevor die Fahrfunktion unkontrolliert ausfaellt. Diese Forderung leitet sich aus Phase 2 der Roadmap ab.

### F03 — Lokalisierung und Kartierung fuer den Innenraum

Das System muss aus LiDAR-Daten, Odometrie und Transformationsbeziehungen eine konsistente Karte erzeugen und sich nach einem Neustart in dieser Karte wieder lokalisieren koennen. Der TF-Baum muss widerspruchsfrei bleiben. Die Kartenaufloesung betraegt als Zielwert $5\,\mathrm{cm}$. Wiederholte Kartierungen desselben Raums duerfen keine ausgepraegten Doppelkonturen erzeugen. Diese Forderung leitet sich aus Phase 3 der Roadmap ab.

### F04 — Navigation mit Missionslogik und Recovery-Verhalten

Die Navigation muss definierte Zielpunkte sicher anfahren. Dazu gehoeren globale Pfadplanung, lokale Bahnverfolgung, Hindernisberuecksichtigung und nachvollziehbares Recovery-Verhalten. Die Navigation darf nur freigegebene Missionskommandos ausfuehren. Einzelne Benutzereingaben oder experimentelle Zusatzmodule duerfen keine direkte Umgehung der Sicherheitslogik erzeugen. Fuer die Kernvalidierung gilt als Zielwert die erfolgreiche Durchfuehrung von $10$ definierten Zielanfahrten ohne Kollision. Diese Forderung leitet sich aus Phase 4 der Roadmap ab.

### F05 — Bedien- und Leitstandsebene als Betriebswerkzeug

Die Bedienoberfläche zeigt Telemetrie, Kamerabild und Betriebszustand. Mit aktiver Sicherheitslogik leitet [full_stack.launch.py](../amr/pi5/ros2_ws/src/my_bot/launch/full_stack.launch.py) die manuellen Fahrwünsche auf `/dashboard_cmd_vel` und die Navigation auf `/nav_cmd_vel`. Den gemeinsamen Ausgang `/cmd_vel` prüft IT-18 am tatsächlich gestarteten System. Servo, Hardwarekommandos und Audio haben eigene Schnittstellen.

### F06 — Freigabelogik mit sicheren Zustandsuebergaengen

Die Freigabelogik muss festlegen, welche Kommandos im jeweiligen Betriebszustand zulaessig sind. Sie muss Kommandos freigeben, blockieren oder in sichere Reaktionen umsetzen. Ein Stopp-Kommando hat Vorrang vor allen Fahr- und Missionskommandos. Bedienkommandos duerfen Navigation und Fahrkern beeinflussen, aber nicht die Schutzmechanismen umgehen. Diese Forderung ergibt sich aus der Terminologie-Norm der Roadmap mit den Begriffen Sicherheitslogik, Freigabelogik und Missionskommando.

### F07 — Sprachschnittstelle als anschlussfaehige Erweiterung

Die Sprachschnittstelle soll Sprachsignale in definierte Intents ueberfuehren und daraus freigegebene Missionskommandos ableiten. Die Sprachschnittstelle darf keine rohen Geschwindigkeitsbefehle direkt an den Fahrkern senden. Sichere Sofortkommandos wie „Stopp“ duerfen ausschliesslich einen sicheren Halt anfordern. Diese Forderung gehoert nicht zur Kernvalidierung, aber zur thematischen Erweiterung der Projektarbeit. Die Roadmap ordnet das ReSpeaker Mic Array v2.0, Sprach-zu-Text-Verarbeitung, Intent-Erkennung und Text-zu-Sprache der Ebene der intelligenten Interaktion zu.

---

## 3.4 Nichtfunktionale Anforderungen

### N01 — Deterministische Verarbeitung im Fahrkern

Der Fahrkern arbeitet laut [Hardwareübersicht](../docs/reference/hardware-software.md) mit einem Grundtakt von 100 Hz. Die PID-Regelung läuft mit 50 Hz. NFA-01 bewertet Regelrate und Jitter. Blockierende Zugriffe auf andere Sensoren dürfen den Regler nicht unterbrechen.

### N02 — Modulare und wartbare Systemstruktur

Die Architektur muss Funktionen in getrennten ROS-2-Knoten, Topics und Launch-Dateien abbilden. Fahrkern, Sensor- und Sicherheitsbasis, Lokalisierung und Kartierung, Navigation sowie Bedien- und Leitstandsebene muessen fachlich getrennt bleiben. Diese Modularitaet erleichtert Fehlersuche, Erweiterung und Wiederverwendung.

### N03 — Robuste Kommunikation und Fehlerbehandlung

Die serielle micro-ROS-Kommunikation muss Verbindungsabbrueche erkennen und einen definierten Wiederanlauf unterstuetzen. Kommunikationsfehler duerfen nicht zu unkontrollierter Weiterfahrt fuehren. Stattdessen muss das System in einen sicheren Zustand wechseln oder auf einen sicheren Halt zurueckfallen. Die Ausgangsfassung von Kapitel 3 nennt den automatischen Wiederanlauf der UART-Kommunikation ausdruecklich als nichtfunktionale Anforderung.

### N04 — Beobachtbarkeit und Nachvollziehbarkeit

Zustaende, Sensordaten, Betriebsarten und Fehlerereignisse muessen so bereitgestellt werden, dass Versuche reproduzierbar ausgewertet werden koennen. Dazu gehoeren Telemetrie, Protokollierung und eine klar strukturierte Benutzeroberflaeche. Eine Bewertung ohne sichtbare Mess- und Zustandsbasis ist nicht belastbar.

### N05 — Erweiterbarkeit der Interaktionsschicht

Die Architektur muss spaetere Erweiterungen wie Sprachschnittstelle, Audio-Rueckmeldung oder zusaetzliche semantische Module aufnehmen koennen, ohne die Kernlogik des Fahrkerns zu veraendern. Erweiterbarkeit bedeutet in diesem Kontext nicht beliebige Offenheit, sondern kontrollierte Kopplung ueber Freigabelogik und Missionskommandos.

---

## 3.5 Zuordnung zur Anforderungsliste L1

Die Kapitelkürzel bündeln mehrere Anforderungen. Priorität und Abnahme richten sich je Einzelanforderung nach L1. Die Beispiele zeigen, wo die Prüfung beginnt.

| Kapitel | Gegenstand | Bezug in L1 |
|---|---|---|
| F01 | Grundbewegung | FA-06, FA-07 |
| F02 | Sensorik und Schutz | SA-06, SIA-01 bis SIA-03, SIA-08 |
| F03 | Karte und Lokalisierung | FA-01, FA-02, FA-09, SA-05 |
| F04 | Navigation und Recovery | FA-03 bis FA-05, FA-10, FA-11 |
| F05 | Bedienung und Anzeige | FA-12 bis FA-15 |
| F06 | Vorrang und Freigabe | SIA-15, FA-13 |
| F07 | Sprachauftrag | FA-17 |
| N01 | Regeltakt | NFA-01 |
| N02 | Aufteilung und Schnittstellen | SA-01, SA-02, SA-04 |
| N03 | Kommunikation und Ausfall | NFA-10, SIA-04, SIA-17 |
| N04 | Beobachtbarkeit | FA-12, SA-15 |
| N05 | Erweiterbare Interaktion | FA-17 als Anwendungsfall |

Für die Standprüfung verknüpft der Test T-05 in K3 den offenen Punkt OP-11 mit dem Befund BA-04. Der Zähler für Fehlalarme und der Stillstandsbeleg beantworten unterschiedliche Fragen. Entsprechend prüft IT-18 für SIA-15 sowohl die Quelle des Fahrbefehls als auch die wirksame Ausgabe im Konfliktfall. [Abschnitt 6.6](kapitel_06_validierung.md) stellt die Gegenproben vor.

Der Ausbau für das autonome Fahren ergänzt die Navigation um Wahrnehmung, Umfeldmodell, Prognose, Manöverwahl und Trajektorie (FA-18 bis FA-22). Der [Arbeitsplan](../docs/plan/naechste-schritte.md) zeigt die nächsten Prüfungen mit und ohne Roboter.
