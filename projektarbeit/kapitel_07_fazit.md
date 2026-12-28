# 7. Fazit und Ausblick

## 7.1 Beantwortung der Leitfrage und der Projektfragen

Wie weit lässt sich das autonome Fahren im Raum mit dem Versuchsfahrzeug bereits belegen? Die bisherigen Versuche zeigen reproduzierbare Grundbewegungen und vier erfolgreiche Zielanfahrten. Die Versuche stammen aus unterschiedlichen Ausbauständen. Die Gesamtbewertung erfordert weitere Messungen am aktuellen Fahrzeug.

Die Arbeit zielt damit nicht auf den vollstaendigen Nachweis industrieller Serienreife, sondern auf den belastbaren Nachweis einer tragfaehigen Systemarchitektur fuer einen kostenguenstigen Innenraum-AMR. Diese Einordnung entspricht auch der Roadmap: Zuerst muessen Fahrkern, Sensor- und Sicherheitsbasis, Lokalisierung und Kartierung, Navigation sowie Bedien- und Leitstandsebene belastbar arbeiten. Erst danach folgen Erweiterungen wie Vision oder Sprachschnittstelle.

### PF1 — Fahrkern und verteilte Echtzeitarchitektur

Die erste Projektfrage untersucht, ob sich ein Fahrkern auf Basis einer verteilten ESP32-S3-Architektur so realisieren laesst, dass Motorregelung, Odometrie und die Verarbeitung von Geschwindigkeitskommandos deterministisch arbeiten. Die Validierung zeigt fuer die PID-Regelschleife einen Regeltakt von $50\,\mathrm{Hz}$ bei einem Jitter von unter $2\,\mathrm{ms}$. Der Datenverlust der micro-ROS-Kommunikation blieb unter $0{,}1\,\%$. Diese Messwerte belegen, dass die Trennung von Drive-Knoten und Sensor-Knoten blockierende Peripheriezugriffe vom Fahrkern fernhaelt und damit die zentrale Architekturabsicht erfuellt.

PF1 ist damit positiv beantwortet. Eine verteilte Echtzeitarchitektur mit UART-basierter micro-ROS-Anbindung kann den Fahrkern fuer einen kostenguenstigen Innenraum-AMR deterministisch stabil betreiben, sofern die Aufgabenteilung zwischen Motorregelung und Sensorverarbeitung physisch getrennt bleibt.

### PF2 — Sensor- und Sicherheitsbasis sowie Lokalisierung und Kartierung

Die zweite Projektfrage betrifft die Verbindung von Eigenbewegung, Umgebungserfassung und Schutzreaktionen. Bei der Referenzfahrt über einen Meter sank mit IMU-Korrektur der seitliche Fehler von 3,6 auf 2,1 cm. Die Odometrie unterstützt auch die Standprüfung. Sie zeigt die vom Encoder erfasste Radbewegung. Ein Verschieben des Fahrzeugs ohne Raddrehung bleibt dabei unerkannt.

Bei einer Kante sind die Ausgabe des Nullbefehls, die Sperrentscheidung im Fahrkern und der mechanische Stillstand drei unterschiedliche Messpunkte. Für BA-04 steht die zehnminütige Prüfung mit Bodenkontakt aus.

### PF3 — Navigation und Bedien- und Leitstandsebene

Die dritte Projektfrage verbindet Navigation und Bedienung. Für IT-05 liegen vier Zielposen mit eingehaltenen Toleranzen vor. Beim Andocken verletzte eine Fahrt die Einzelgrenze von FA-16. Für die Bedienung fehlt der integrierte Vorrangnachweis mit 100 von 100 Konfliktfällen je Betriebsart.

Fuer die Bedien- und Leitstandsebene belegen die Testfaelle T5.1-T5.5 (Messprotokoll Phase 5) die cmd\_vel-Latenz, Telemetrie-Vollstaendigkeit, Deadman-Timer, Audio-Feedback und Notaus. Alle fuenf Testfaelle wurden bestanden. PF3 ist damit positiv beantwortet. Die Freigabelogik ist architektonisch richtig eingeordnet, aber noch nicht ueber alle Kommandoklassen systematisch vermessen.

### Kernaussage der Arbeit

Für das autonome Fahren muss vom wahrgenommenen Hindernis über die Entscheidung bis zur Fahrzeugreaktion nachvollziehbar sein, welche Information wann vorlag. Der KLT liefert dafür einen Anwendungsfall. Eine gute mittlere Zielgenauigkeit allein beantwortet die Frage nach dem Verhalten im Einzelversuch nicht.

## 7.2 Kritische Wuerdigung und Limitationen

### Vollstaendigkeit des Nachweises

AP08 prüft Stillstand und Befehlsvorrang mit künstlichen Zeitreihen. AP09 bis AP11 zeigen, wie vermischte Messreihen, doppelt verwendete Motorreaktionen oder kopierte Querungen ein positives Ergebnis vortäuschen können. Für den Fahrkern konnte die zum Flashprotokoll passende Datei auf dem Pi gesichert werden. Die lokale Datei ist 176 Byte größer. Die Messung auf dem Bock zeigte Lücken im Empfang und in den Zeitstempeln der Odometrie. Die Bewertung der Busübertragung und Bedienung unter Last in G1 erfolgt getrennt vom K3-Abschluss.

### Technische Grenzen des Prototyps

Die Kalibrierung reduziert systematische Odometriefehler deutlich, kompensiert aber keinen Schlupf auf wechselnden oder unebenen Untergruenden. Das Recovery-Verhalten erhoeht die Robustheit der Navigation, beseitigt jedoch nicht alle Blockadesituationen. Die Vision-Pipeline erreicht mit dem Hailo-8L eine mittlere Inferenzzeit von rund $34\,\mathrm{ms}$ pro Bild und ist damit technisch leistungsfaehig, bleibt jedoch ausserhalb des sicherheitskritischen Kerns. Das Docking erreichte nach Optimierung der Dreifach-Bedingung eine Erfolgsquote von $100\,\%$ ($10/10$) und zeigte damit technische Machbarkeit als Erweiterungsfunktion. Beleuchtungsartefakte und unguenstige Ankunftsposen wirken sich weiterhin deutlich auf die monokulare Bildauswertung aus.

### Methodische Grenzen

Das Vorgehen nach VDI 2206 strukturiert die Entwicklung des mechatronischen Gesamtsystems klar. Fuer die Softwareentwicklung mit wiederholten Anpassungen an ROS-2-Konfiguration, Recovery-Verhalten und Knotenstruktur entsteht jedoch ein iterativer Arbeitsmodus, der im linearen Bild des V-Modells nur eingeschraenkt sichtbar wird. Die UMBmark-Kalibrierung fuehrte beispielsweise zu einer Korrektur der Kinematikparameter in der Drive-Firmware, was einem Iterationszyklus zwischen Eigenschaftsabsicherung und domaenenspezifischem Entwurf entspricht. Die Arbeit bestaetigt damit die Eignung des V-Modells als Ordnungsrahmen, nicht jedoch als vollstaendige Beschreibung realer Softwareiteration.

### Uebertragbarkeit und wirtschaftliche Einordnung

Die Ergebnisse gelten fuer strukturierte Innenraeume mit kontrollierbaren Randbedingungen. Eine direkte Uebertragung auf industrielle Daueranwendung, Mischverkehr mit Personen oder zertifizierungspflichtige Flurfoerderzeuge ist nicht zulaessig. Dafuer fehlen unter anderem redundante Sicherheitssensorik, formale Sicherheitsnachweise und eine robuste Hardwareintegration. Wirtschaftlich zeigt der Prototyp dennoch einen relevanten Punkt: Mit Consumer-Hardware und Open-Source-Software laesst sich ein funktional ueberzeugender Innenraum-AMR zu deutlich geringeren Kosten aufbauen als ein industrielles Serienprodukt. Die Differenz in Preis und Reifegrad markiert zugleich die Grenze zwischen Laborprototyp und industrieller Loesung.

## 7.3 Ausblick und Weiterentwicklung

### Kernpfad der Roadmap vervollstaendigen

Der Arbeitsplan trennt die lokale Vorbereitung von den Messungen am Fahrzeug. Die Bestandsaufnahme und die Vorprobe auf dem Bock sind dokumentiert. Vor dem Bodenversuch soll eine kurze Kontrollaufnahme zeigen, ob die Pausen bereits beim Empfang in der Middleware auftreten oder erst bei der Verarbeitung im Beobachter. Dazu sind die Empfangszeiten mit den Callback-Zeiten und den Protokollen der micro-ROS-Agenten abzugleichen. Die Freigabe für Fahrversuche unter Jazzy (J5) bleibt eine eigene Entscheidung.

### Bedien- und Leitstandsebene systematisch ausbauen

Die Bedien- und Leitstandsebene ist technisch vorhanden, sollte aber als Betriebswerkzeug systematischer bewertet werden. Dafuer sind Messgroessen fuer Telemetrie-Verzoegerung, Zustandstransparenz, Eingriffszeit, Audio-Rueckmeldungen und Fehlerdiagnose festzulegen. Ziel ist eine Benutzeroberflaeche, die nicht nur funktioniert, sondern Betriebszustaende eindeutig und belastbar vermittelt. Die Trennung zwischen Bedienung und Fahrlogik bleibt dabei unveraendert, weil genau diese Trennung die Stabilitaet des Gesamtsystems absichert.

### Sprachschnittstelle als sichere Erweiterung integrieren

Die Roadmap beschreibt die Sprachschnittstelle ausdruecklich als Erweiterung oberhalb des fahrkritischen Kerns. Diese Einordnung ist technisch zwingend. Sprachbefehle duerfen nicht direkt in rohe Geschwindigkeitsbefehle uebergehen, sondern muessen ueber Intent-Erkennung, Freigabelogik und Missionskommando auf Navigation, Leitstand oder Audio wirken. Fuer die naechste Ausbaustufe bietet sich daher eine Architektur mit ReSpeaker Mic Array v2.0, `voice_input_node`, `speech_to_text_node`, `voice_intent_node`, `voice_command_mux` und `text_to_speech_node` an. Der erste validierbare Funktionsumfang sollte auf einen kleinen Wortschatz mit priorisiertem „Stopp“, Moduswechseln und wenigen freigegebenen Missionskommandos begrenzt bleiben.

### Hardware- und Sicherheitsreife erhoehen

Fuer einen robusteren Dauerbetrieb sind eine eigene Leiterplatine, definierte Steckverbinder, verbesserte elektromagnetische Vertraeglichkeit und eine mechanisch stabilere Sensorintegration naheliegende naechste Schritte. Zusaetzlich sollte die Sicherheitskette um weitere Schutzpfade wie Bumper oder ueberwachte Not-Halt-Funktionen ergaenzt werden. Fuer jeden Schritt in Richtung realer Betriebsumgebung steigt die Bedeutung normativer Anforderungen, insbesondere im Hinblick auf CE-Konformitaet und auf sicherheitsgerichtete Sensorik.

## 7.4 Schluss

Der Prüfstand erleichtert es, die Ursachen eines Fehlurteils einzugrenzen. Bei einer fehlenden Messspur bleibt die Aussage offen. Ein tatsächlich beobachteter Fehler bleibt auch bei vielen erfolgreichen Wiederholungen sichtbar. Für den AMR sind diese Unterscheidungen die Grundlage der weiteren Versuche zur autonomen Fahrt im Raum.
