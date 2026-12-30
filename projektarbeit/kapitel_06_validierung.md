# 6. Validierung und Bewertung der Ergebnisse

## 6.1 Leitfrage, Pruefumfang und Datengrundlage

Wie gut erfüllen die vorliegenden Versuche die Kriterien der Anforderungsliste L1? Die Abschnitte 6.2 bis 6.5 ordnen frühere Messungen ein. Die Abschnitte 6.6 bis 6.8 behandeln die lokalen Prüfungen vom 28.12.2026 ohne Roboter. Abschnitt 6.9 dokumentiert die Vorprobe auf dem Bock.

Die Validierung stuetzt sich auf projektinterne Messdaten aus einem Testareal von $10\,\mathrm{m} \times 10\,\mathrm{m}$ Gesamtflaeche (mehrere Raeume) mit statischen und dynamischen Hindernissen. Die Referenzpositionen wurden mit einem Laserdistanzmessgeraet erfasst. Fuer die Offline-Analyse zeichnete `rosbag2` die Topics `/odom`, `/scan`, `/cmd_vel` und `/tf` auf. Die Datengrundlage verbindet damit Bewegungsdaten des Fahrkerns mit Zustandsdaten aus Lokalisierung und Kartierung sowie der Navigation.

Der Pruefumfang gliedert sich in drei Ebenen. Die erste Ebene verifiziert den Fahrkern sowie die Sensor- und Sicherheitsbasis. Die zweite Ebene validiert Lokalisierung und Kartierung, Navigation und Sicherheitslogik im Gesamtsystem. Die dritte Ebene betrachtet erweiterte Funktionen wie Vision und Docking. Diese dritte Ebene gehoert nicht zum zwingenden Kern der Roadmap, ist fuer die technische Einordnung des Prototyps jedoch relevant.

Tabelle 6.1 ordnet die Messgroessen den Kernzielen der Arbeit zu.

| Pruefbereich                  | Messgroesse                                          | Kriterium                                                       |
|------------------------------|----------------------------------------------------|-----------------------------------------------------------------|
| Fahrkern                     | Regeltakt, Jitter, Odometriefehler                 | reproduzierbare Grundbewegung und deterministische Verarbeitung |
| Sensor- und Sicherheitsbasis | Kantenreaktionszeit, Sensorkette                   | sicherer Halt bei erkannter Gefahr                              |
| Lokalisierung und Kartierung | Absolute Trajectory Error, Kartenqualitaet          | belastbare Karte und Re-Lokalisierungsfaehigkeit                 |
| Navigation                   | Zielabweichung, Recovery-Verhalten, Passierabstand | sichere Zielanfahrt auf Kartenbasis                             |
| Sicherheitslogik             | Uebersteuerung konkurrierender Kommandos            | Vorrang des sicheren Zustands                                   |
| Erweiterungsfunktionen       | Inferenzzeit, Docking-Toleranz, Erfolgsquote       | Einordnung von Vision und Docking ausserhalb des Kernpfads       |

## 6.2 Verifikation von Fahrkern sowie Sensor- und Sicherheitsbasis

### 6.2.1 Deterministische Verarbeitung des Fahrkerns

Der Fahrkern muss Bewegungsbefehle mit konstantem Zeitverhalten umsetzen. Gemessen wurde deshalb der Regelzyklus der PID-Schleife auf dem Drive-Knoten (Messprotokoll Phase 1, T1.1/T1.2). Die Schleife hielt einen Takt von $50\,\mathrm{Hz}$ bei einem Jitter von unter $2\,\mathrm{ms}$ ein. Der Datenverlust der micro-ROS-Kommunikation lag unter $0{,}1\,\%$.

Das Ergebnis belegt eine hinreichend deterministische Verarbeitung fuer den Fahrkern. Die Trennung zwischen Drive-Knoten und Sensor-Knoten erfuellt damit die zentrale Architekturabsicht, blockierende Sensorzugriffe von der Motorregelung fernzuhalten. Das Ergebnis stuetzt insbesondere die nichtfunktionale Anforderung N01.

### 6.2.2 Odometrie und Kalibrierung

Die Grundbewegung des Fahrkerns wurde ueber das UMBmark-Verfahren und eine distanzbasierte Referenzfahrt geprueft. Zehn bidirektionale Testlaeufe zeigten vor der Kalibrierung deutliche Drift-Cluster. Nach der Kalibrierung mit einem effektiven Raddurchmesser von $65{,}67\,\mathrm{mm}$ und angepasster Spurbreite sank der systematische Fehler um den Faktor $10$ bis $20$.

Eine Geradeausfahrt ueber $1{,}0\,\mathrm{m}$ wurde jeweils ohne und mit aktivierter IMU-Heading-Korrektur durchgefuehrt. Ohne IMU-Korrektur betrug die Odometrie-Strecke $1{,}005\,\mathrm{m}$ (Fehler $0{,}5\,\%$), die Lateraldrift $3{,}6\,\mathrm{cm}$ und der Gyro-Heading $+5{,}57^\circ$. Der Heading-Grenzwert von $5^\circ$ wurde damit knapp ueberschritten. Mit aktivierter IMU-Korrektur sank die Lateraldrift auf $2{,}1\,\mathrm{cm}$ und der Gyro-Heading auf $+0{,}06^\circ$. Die Odometrie-Strecke betrug $1{,}003\,\mathrm{m}$ (Fehler $0{,}3\,\%$). Der verbleibende Gyro-Bias lag bei $-0{,}004\,\mathrm{deg/s}$ gegenueber $+0{,}040\,\mathrm{deg/s}$ ohne Korrektur.

Ergaenzend wurde eine geschlossene $360^\circ$-Rotation geprueft. Der Roboter erreichte $358{,}1^\circ$, was einem Winkelfehler von $1{,}88^\circ$ entspricht. Das Akzeptanzkriterium von $5^\circ$ wurde damit deutlich unterschritten. Der Gyro-Bias waehrend der Rotation betrug $-0{,}012\,\mathrm{deg/s}$.

Das Ergebnis belegt zwei Punkte. Erstens ist die IMU-Heading-Korrektur fuer eine reproduzierbare Geradeausfahrt notwendig, nicht optional: Ohne sie ueberschreitet der Heading-Fehler den Grenzwert. Zweitens erreicht der Fahrkern nach Kalibrierung sowohl bei linearer Fahrt als auch bei Rotation die geforderten Akzeptanzkriterien (Lateraldrift $<5\,\mathrm{cm}$, Heading-Fehler $<5^\circ$, Winkelfehler Rotation $<5^\circ$). Fuer die Zielgroesse einer belastbaren Innenraum-Navigation ist die Kalibrierung einschliesslich IMU-Korrektur damit Voraussetzung.

### 6.2.3 Reaktionszeit der Sicherheitskette

T-07 misst auf dem Raspberry Pi vom Empfang von `/cliff` bis zum ersten Nullbefehl auf `/cmd_vel`. Am 26.12.2026 dauerte dies bei drei Versuchen auf dem aufgebockten Fahrzeug höchstens 1,9 ms. Der Grenzwert beträgt weniger als 50 ms.

Der Bremsweg von 1,0 cm aus 0,2 m/s stammt aus der Messung vom 09.03.2026 unter ROS 2 Humble mit Fahrfirmware 4.0.0. Für die Wiederholung am Boden unter Jazzy ist eine eigene Fahrfreigabe (J5) erforderlich. Der direkte CAN-Pfad wird in IT-08 gesondert beurteilt.

### 6.2.4 Einzelbewertung der Sensorik

Die Sensor- und Sicherheitsbasis umfasst vier Sensorgruppen: Ultraschall, Cliff-Sensor, IMU und Batteriemonitoring. Jede Gruppe wurde einzeln gegen ihre Akzeptanzkriterien geprueft. Die Messungen erfolgten am 09.03.2026 mit den Validierungsskripten `sensor_test.py` (Ultraschall und Cliff-Sensor, 7 Testfaelle) und `imu_test.py` (IMU-Drift, Beschleunigungsmesser-Bias, Heading-Vergleich, 4 Testfaelle).

**Ultraschall (HC-SR04).** Der Ultraschallsensor erreichte eine Rate von $9{,}2\,\mathrm{Hz}$ (Soll $\geq 7{,}0\,\mathrm{Hz}$). Bei einer Referenzdistanz von $0{,}230\,\mathrm{m}$ betrug der gemessene Wert $0{,}232\,\mathrm{m}$, was einem Fehler von $0{,}8\,\%$ entspricht (Soll $< 5\,\%$). Die Wiederholbarkeit lag bei einer Standardabweichung von $1{,}6\,\mathrm{mm}$ (Soll $< 15\,\mathrm{mm}$). Der Messbereich erstreckt sich von $0{,}020\,\mathrm{m}$ bis $4{,}000\,\mathrm{m}$ bei einem Oeffnungswinkel von $0{,}260\,\mathrm{rad}$. Alle vier Ultraschall-Kriterien sind erfuellt.

**Cliff-Sensor (MH-B IR).** Die frühere Messreihe ergab 16,8 Hz und null Fehlalarme bei 60 Bodenproben. Für die Standprüfung BA-04 fehlen die durchgehende Zeitreihe über 600 s mit Bodenkontakt sowie der unabhängige Stillstandsbeleg.

**IMU (MPU-6050).** Die IMU-Rate lag zwischen $30{,}4\,\mathrm{Hz}$ und $35{,}2\,\mathrm{Hz}$ (Soll $\geq 15\,\mathrm{Hz}$). Die Gyro-Drift betrug $0{,}463\,\mathrm{deg/min}$ (Soll $< 1{,}0\,\mathrm{deg/min}$). Der Beschleunigungsmesser-Bias lag bei $0{,}43\,\mathrm{m/s^2}$ (Soll $< 0{,}6\,\mathrm{m/s^2}$). Eine motorgetriebene $90^\circ$-Rotation erreichte $88{,}5^\circ$ bei einem Fehler von $1{,}45^\circ$ (Soll $< 5^\circ$) und einem Gyro-Bias von $+0{,}037\,\mathrm{deg/s}$ ueber $4{,}4\,\mathrm{s}$ Dauer. Der Heading-Vergleich zwischen Odometrie und Gyroskop zeigte eine Differenz von $0{,}01^\circ$ (Soll $< 5^\circ$). Alle vier IMU-Kriterien sind erfuellt.

**Batteriemonitoring (INA260).** Der INA260 erfasst Spannung, Strom und Leistung. Die Telemetrie erlaubt die Beobachtung der Versorgung. Für den Akkubetrieb stehen Einzelzellüberwachung und der Nachweis einer unabhängigen Lasttrennung aus (SIA-09, OP-13).

## 6.3 Validierung von Lokalisierung, Kartierung und Navigation

### 6.3.1 Lokalisierung und Kartierung im Innenraum

Lokalisierung und Kartierung wurden ueber den Absolute Trajectory Error, kurz ATE, und die Wiederholbarkeit der erzeugten Karte bewertet. In Testfall T3.1 (Loop-Closure-Kartenqualitaet) betrug der ATE als RMSE $0{,}190\,\mathrm{m}$ und als MAE $0{,}161\,\mathrm{m}$. In Testfall T3.2 (dedizierte ATE-Messung mit bestehender Karte) sank der ATE (RMSE) auf $0{,}030\,\mathrm{m}$ (Messprotokoll Phase 3). Das Akzeptanzkriterium lag bei $0{,}20\,\mathrm{m}$.

Beide Testfaelle unterschreiten das Akzeptanzkriterium. Die Differenz zwischen T3.1 und T3.2 erklaert sich aus der gleichzeitigen Kartenerstellung und Lokalisierung in T3.1 gegenueber der reinen Lokalisierung auf bestehender Karte in T3.2. Fuer einen kostenguenstigen Innenraum-Prototyp ist das Ergebnis ausreichend, um Ziele auf Kartenbasis anzufahren und nach einem Neustart wieder zu lokalisieren. Die Kernanforderung an Lokalisierung und Kartierung gilt damit auf Basis der vorliegenden Messdaten als erfuellt.

### 6.3.2 Zielanfahrt und Bahnverfolgung

Am 15.03.2026 erfüllten in IT-05 alle vier Nav2-Zielposen im Kartenrahmen `map` beide Grenzen der FA-03. Der größte Positionsfehler betrug 0,0217 m bei zulässigen 0,03 m. Der größte absolute Gierfehler betrug 0,0366 rad bei zulässigen 0,05 rad. Für die Quadratfahrt IT-06 im Rahmen `odom` fehlen die Einzelwerte. FA-03 bleibt teilweise erfüllt.

### 6.3.3 Hindernisvermeidung und Recovery-Verhalten

Die Navigation musste nicht nur Zielpunkte erreichen, sondern auf Stoerungen geordnet reagieren. Der Nav2-Stack umfuhr statische Hindernisse mit einem minimalen Passierabstand von $12\,\mathrm{cm}$. In Situationen ohne gueltigen Pfad loesten die Recovery-Verfahren `Spin`, `BackUp` und `Wait` insgesamt $80\,\%$ der Blockaden eigenstaendig auf.

Das Ergebnis zeigt zwei Punkte. Erstens arbeitet die lokale Bahnverfolgung auch in Engstellen noch kontrolliert. Zweitens beseitigt das Recovery-Verhalten einen grossen Teil typischer Sackgassen, jedoch nicht alle. Die Navigation erreicht damit ein belastbares, aber noch nicht vollstaendiges Robustheitsniveau.

### 6.3.4 Vorrang des sicheren Zustands

Die Sicherheitslogik wurde in einer gezielt erzeugten Konfliktsituation geprueft. Die Navigation plante einen formal gueltigen Pfad ueber eine geoeffnete Bodenluke. Sobald der Kanten-Sensor am Sensor-Knoten ausloeste, ueberstimmte der `cliff_safety_node` die anliegenden Navigationskommandos. Das Fahrzeug kam $3\,\mathrm{cm}$ vor der Absturzkante zum Stillstand.

Der einzelne Konfliktversuch veranschaulicht die Reaktion an einer Kante. IT-18 verlangt zusätzlich genau einen Publisher und 100 vollständig beobachtete Vorrangfälle pro geprüfter Betriebsart.

## 6.4 Einordnung der Bedien- und Leitstandsebene sowie der Systemlast

Die Bedien- und Leitstandsebene bildet das Betriebswerkzeug des Systems. Fuer die Validierung relevant sind Beobachtbarkeit, Zustandsdarstellung und die Trennung zwischen fahrkritischem Kern und benutzerseitiger Interaktion. Die Datengrundlage dieses Kapitels enthaelt dafuer keine eigenstaendige Usability-Messreihe, wohl aber Last- und Betriebsdaten.

Der Raspberry Pi 5 blieb im regulaeren Betrieb unter $80\,\%$ CPU-Last. Der Docker-Container fuer ROS-2-Integration und MJPEG-Stream lag im Mittel bei etwa $35\,\%$ Auslastung. Der hardwarebeschleunigte Vision-Prozess `host_hailo_runner.py` lief nativ auf dem Host und band den PCIe-Beschleuniger ohne erhebliche Zusatzlast fuer die CPU ein. Auf Mikrocontroller-Ebene beanspruchte die Firmware des Drive-Knotens auf Core 1 weniger als $40\,\%$ der verfuegbaren Rechenkapazitaet. Der Regulated Pure Pursuit Controller auf dem Raspberry Pi erreichte Rechenraten von mehr als $2{.}000\,\mathrm{Hz}$ bei einem geforderten Minimum von $20\,\mathrm{Hz}$ (`controller_frequency` in `nav2_params.yaml`).

Diese Messdaten belegen keine Benutzerqualitaet im engeren Sinn, sie belegen jedoch die technische Tragfaehigkeit der Ebenentrennung. Telemetrie, Video und erweiterte Vision belasten den Fahrkern nicht in kritischem Mass. Fuer die Bedien- und Leitstandsebene bedeutet das: Die Beobachtung des Systems bleibt moeglich, ohne die fahrkritische Kette strukturell zu destabilisieren.

## 6.5 Explorative Bewertung von Vision und Docking

### 6.5.1 Vision-Pipeline

Die Vision-Pipeline gehoert zur erweiterten Interaktions- und Wahrnehmungsebene oberhalb des Fahrkerns. Die gemessene Inferenzzeit des Hailo-8L mit dem Modell `yolov8s` betrug im Mittel rund $34\,\mathrm{ms}$ pro Bild. Das Projektkriterium lag bei weniger als $50\,\mathrm{ms}$ pro Bild.

Damit erfuellt die lokale Bildverarbeitung das vorgegebene Zeitkriterium. Das Ergebnis rechtfertigt die Einordnung der Vision-Pipeline als echtzeitnahe Erweiterung. Gleichwohl bleibt die Funktion ausserhalb des zwingenden Sicherheits- und Navigationskerns, da aus der Objekterkennung keine direkte, unueberwachte Motoransteuerung folgt.

### 6.5.2 Andocken an der Station ohne Ladefunktion

FA-16 verlangt mindestens 80 % erfolgreiche Versuche. Bei jeder erfolgreichen Anfahrt muss der ungerundete Betrag des seitlichen Versatzes unter 2 cm bleiben. Am 15.03.2026 gelangen zehn von zehn Anfahrten. Der Mittelwert der Beträge lag bei 0,726 cm. Versuch 9 erreichte jedoch einen Versatz von −3,18 cm. Damit ist IT-07 trotz der hohen Erfolgsquote durchgefallen.

## 6.6 AP08, Schritt 1. Stillstand und Befehlsvorrang

Die Tests am Mac verwenden künstliche Daten. Beide Gegenproben ergaben zunächst fälschlich PASS. Nach der Korrektur ergeben sie INCOMPLETE. Ein beobachteter Fehler führt zu FAIL. Der [Prüfbericht](../docs/plan/bericht-ap08.md#schritt-1) enthält die Testfälle und die Grenzen der Messung. Beim ersten Schritt bestanden alle 64 damaligen AP08-Tests. Zusammen mit den Tests für Sicherheitsknoten und Totmann waren es 335.

**Standprüfung.** Bei T-05 werden Fehlalarme, Bewegungsvorgaben und Radodometrie über 600 s getrennt geprüft. Im vollständigen Beispiel ergaben 12 000 Kantenmeldungen null Fehlalarme. 12 000 Odometriewerte zeigten weder Fahrt noch Drehung. Ohne die Odometrie bleibt der Stillstand offen, auch wenn keine Fahrbefehle vorliegen. Zusätzlich muss der beobachtete Stillstand mit Bodenkontakt bestätigt werden.

Für T-05 ist der größte zulässige Messabstand von 100 ms eine lokale Regel zur Beurteilung der Datenqualität. Sie gilt auch für den Beginn und das Ende der Empfangsspuren. Zusätzlich prüft die Auswertung die Zeitmarken des Fahrkerns. Ein wiederholter alter Nullwert kann so keinen Stillstand vortäuschen.

**Befehlsvorrang.** Bei IT-18 kam in 50 Fällen die erste Vorgabe von Nav2 und in 50 Fällen vom Joystick. Eine manuelle Ausgabe bei 35 ms nach dem Joystick bei 30 ms belegt noch keinen Vorrang gegenüber Nav2 bei 40 ms. Vor der Kante bei 50 ms muss eine passende Ausgabe nach beiden Eingängen erkennbar sein oder die Ausgabe von Nav2 nachweislich ausbleiben. Im zweiten Fall müssen die frühe manuelle Ausgabe und der erste Nullbefehl nach der Kante vom selben Endpunkt mit unmittelbar aufeinanderfolgenden Sendenummern kommen. Im vollständigen Beispiel bestanden 100 von 100 Fällen. Ein einziger unbelegter Fall verhindert das Bestehen.

Die Aufzeichnung zeigt, welche Befehle der Beobachter empfangen hat. Die interne Entscheidung des Knotens bleibt unbeobachtet. Sind Zeitfolge, Quelle oder Sendenummern für die Unterdrückung unklar, bleibt der Fall offen. Eine falsche Ausgabe hat Vorrang vor anderen fehlenden Belegen.

## 6.7 AP08, Schritt 2. Messbarkeit und Versionsstand

Der [Versionsvergleich](../docs/plan/bericht-ap08.md#schritt-2) zeigt, warum die Versionsnummer allein für eine Wiederholung nicht genügt. Die lokale Drive-Datei hat 366 864 Byte. Der auf dem Pi gebaute und als geflasht dokumentierte Stand 4.3.0 hatte 366 688 Byte. Bei Sensor 3.4.1 stimmen Länge und der bekannte Anfang der Prüfsumme überein. Für beide Steuergeräte fehlen die vollständigen Flashbelege. Bei einem Versionswechsel beginnt ein neuer Lauf mit eigener Kennung.

**Kantenstopp.** Für IT-08 zählt die Zeit vom Ende des ersten positiven CAN-Rahmens `0x120` bis zur Sperre beider Antriebe. Im künstlichen Beispiel betrug sie 5,30 ± 0,05 ms. Links erreichte die PWM 0,50 ms nach der Sperre null, rechts nach 0,70 ms. Diese beiden Zeiten werden gesondert erfasst. Der Sperrzeitpunkt selbst muss am Fahrzeug noch sichtbar gemacht werden.

**Bedienung.** Für FA-13 zählt das ungerundete Maximum aller 100 eindeutig zugeordneten Befehle vom WebSocket-Versand bis zum Empfang auf `/cmd_vel`. Bei 99 kurzen Latenzen und einmal 400 ms scheitert IT-09. Bereits 300 ms verfehlen die Grenze. Die 6 000 Servoempfänge in 600 s benötigen eine eigene Aufzeichnung am zweiten XIAO.

**Quellzyklen.** Der AP07-Puffer hält je Pfad 256 Einträge. Allein die beiden IMU-Rahmen mit je 50 Hz belegen diesen Platz in 2,56 s. Für einen längeren Vergleich müssen die Quellzyklen auf beiden Wegen fortlaufend erfasst werden. Im Kurzexport ließen sich drei künstliche Zyklen eindeutig paaren. Der Nachweis einer lückenlosen Aufnahme am Fahrzeug steht aus.

**Buslast und Diagnose.** Den Abstand der Rahmenanfänge von Drive und Sensor muss ein unabhängiges Gerät am Bus messen. Erst nach einer kurzen Vorprobe wird die Grenze für A1 und A2 festgelegt. Die vorgeschlagenen drei Sekunden für die Ausfallmeldung nach SIA-18 sind noch offen.

## 6.8 Schritt 3. Gegenproben für AP09 bis AP11

Drei [Gegenproben](../docs/plan/gesamtpruefung-ap00-ap11.md#schritt-3) prüfen, ob die Auswertung aus unvollständigen Daten auf eine bestandene Prüfung schließt. Die folgenden Zahlen stammen aus dem Modell.

**AP09 – Takt und Latenz.** Eine Busspur mit 50 Hz und eine Berechnungsreihe mit 10 Hz beschreiben verschiedene Versuche. Die 12 ms vom Ausgang des Pi bis zum Ende der Schattenberechnung sind das 95. Perzentil der 10-Hz-Reihe. Für die gemeinsame Aussage in T-11 müssen Lauf, Systemstart, Zeitbasis, Messfenster, Quellzyklus und Rahmeninhalt zusammenpassen. Das vollständige Beispiel verbindet 300 Zyklen in sechs Sekunden.

**AP10 – Wirkung am Motor.** Jeder Befehl benötigt einen eigenen Wirkzeitpunkt je Motor. Die spätere der beiden Reaktionen zählt. Ein doppelt verwendeter Pinwechsel macht die Zuordnung unklar. In diesem Fall bleibt NFA-14 offen. Bei 20 gültigen Paaren zählt für das 95. Perzentil der 19. Wert der sortierten Latenzen. Ein einzelner Ausreißer auf 90 ms lässt den Rangwert von 24 ms unverändert.

**AP11 – Querender Transportwagen.** Der Wagen beginnt jede Querung an einer anderen Position. Die Auswertung vergleicht alle 21 Stützstellen mit der vorgegebenen Bahn. Neun Kopien der ersten Bahn belegen nur eine von zehn Varianten. Zwischen den Stützstellen prüft die Auswertung den kleinsten Abstand der beiden bewegten Körper. So erkennt sie auch eine Kollision zwischen zwei freien Messpunkten.

## 6.9 Schritt 4. Bestandsaufnahme und Vorprobe auf dem Bock

Der erste Termin mit dem AMR galt dem Versionsstand und einer Vorprobe am aufgebockten Fahrzeug. Der Pi 5 stand auf `86cebc8`, der Mac auf `657bc71`. Die Wartungsarchive enthalten die zum letzten Flashprotokoll passenden Dateien für Drive 4.3.0 und Sensor 3.4.1. Die Sensor-Datei stimmt mit der Mac-Sicherung überein. Das Auslesen des Flashspeichers und ein Versionswechsel gehörten nicht zum Versuch.

Unter dem vorderen IR-Sensor lag eine weiße Karte. Der AMR blieb bei kaltweißem LED-Licht auf dem Bock. Das Labornetzteil war auf 12 V und 5 A eingestellt, der Akku abgeklemmt. Bei etwa 3 m Kabellänge meldete der INA260 in der Wiederholung 11,406 bis 11,566 V und +0,762 bis +1,051 A. Ohne zeitgleiche Messung am Netzteil bleibt der Spannungsabfall über das Kabel offen.

Die ersten Messfenster A und B überlappten sich um 1,291 s. Der erste Kartenwechsel lag außerhalb beider Fenster. Für die Wiederholung endete die Aufzeichnung erst nach der Rückmeldung vor Ort. Beim Entfernen der Karte wechselte das Signal von `false` auf `true`, nach dem Zurücklegen wieder auf `false`. Zwischen den empfangenen Flanken lagen 10,5665 s. Das entspricht ungefähr der beobachteten Dauer ohne Karte. Die Reaktionszeit des Sensors bleibt unbekannt.

[Messfenster C](../docs/plan/bericht-ap08.md#schritt-4) dauerte 229,146 s.

| Messkanal | Beobachtung | Größte Lücke |
|---|---|---:|
| `/cliff` am Pi | 4 568 Werte, davon 210 positiv | 166,606 ms |
| `/odom` am Pi | 4 508 Werte | 155,806 ms |
| `/odom` an der Quelle | Zeitstempel streng steigend | 123,002 ms |

Die Räder blieben laut Beobachtung stehen. Alle empfangenen Geschwindigkeiten und Gierraten waren null. Es gingen keine Fahrbefehle ein. Der Sensor reagierte auf den Kartenwechsel. Bei beiden Messkanälen überschritten die Empfangslücken jedoch die lokale Grenze von 100 ms. Für BA-04 fehlen weiterhin 600 s mit Bodenkontakt, lückenlose Messwerte und der Nachweis von null Fehlalarmen.

**[Zeitlücken über 100 ms](../docs/plan/bericht-ap08.md#zeitluecken).** Während der längsten Pause von 359,440 ms bei `/odom` in Fenster A erfasste der zweite Beobachter in B zwei Zwischenwerte. Bei ihm betrug der größte Abstand in diesem Ausschnitt 53,087 ms. Ein voller Empfangspuffer kann den Unterschied erklären. Was die Verarbeitung in A verzögerte, bleibt offen.

In den drei Fenstern lagen 152 Empfangsabstände von `/odom` über 100 ms. Auf 151 dieser Abstände folgte der nächste Wert nach höchstens 22,641 ms. In 136 Fällen überschritt der Abstand der Quellstempel die Grenze erst beim nächsten Wertepaar. In 22 von 23 langen Pausen bei `/cliff` traf mindestens ein Odometriewert ein. In sieben Abschnitten blieben beide Kanäle länger als 100 ms still. Ohne Quellzeit des Kantensignals lässt sich die Ursache der Kantenlücken nicht eindeutig bestimmen.

## 6.10 Bewertung nach L1

Am 28.12.2026 weist L1 33 von 91 Anforderungen als erfüllt aus, darunter 27 von 70 MUSS-Anforderungen. K0 bis K2 sind abgeschlossen. K3 und G1 werden getrennt bewertet und bleiben am Fahrzeug offen. Für die einzelnen Abnahmen gilt die [Anforderungsliste](../docs/anforderungsliste-L1.md).

| Bezug | Beobachtung | Bewertung |
|---|---|---|
| NFA-01 | PID mit 50 Hz, Jitter unter 2 ms | Regelrate und Jitter belegt. |
| FA-03 | IT-05 mit vier Zielposen bestanden | Einzelwerte von IT-06 fehlen. |
| FA-16 | IT-07 mit zehn Andockerfolgen | Versuch 9 überschreitet die Einzelgrenze. |
| FA-13, OP-12 | Maximum unter 300 ms festgelegt | 100 Einzelpaare unter Last ausstehend. |
| OP-11 | Vorprobe auf dem Bock mit Zeitlücken | 600 s am Boden ausstehend. |
| SIA-15 | IT-18 mit beiden Eingangsfolgen lokal geprüft | Ein Publisher und 100 von 100 Fällen am Fahrzeug zu belegen. |
| NFA-19, NFA-21 | MCP2515 verbleibt am Pi 5 | Lastvergleich und Bedienung unter gleichzeitiger Last offen. |

### PDF im Stil von schreiben_md_pdf

**[Projektarbeit als PDF (46 Seiten)](AMR-Projektarbeit.pdf)**

Die [LaTeX-Klasse](latex/amr.cls) übernimmt die helle Palette und die Gestaltung von Titel, Überschriften, Tabellen und Seitenköpfen aus [Jan Ungers Notizenstil, Stand 491767d](https://github.com/unger-robotics/schreiben_md_pdf/blob/491767dde6806f467435a1be5552a573e8802b00/latex/amr-notes-style.tex). Die Kapitelstruktur bleibt in KOMA-Script. Das Titelblatt beginnt mit Logo, Titel und Untertitel. Direkt darunter stehen die [Vektorzeichnung](../docs/assets/amr-schema.svg) und das [Werkstattfoto vom 30.12.2026](../hardware/media/amr-seitenansicht_web.png) nebeneinander. Zeichnung und QR-Code öffnen das [interaktive Modell im Messlabor](https://www.messlabor.cloud/#amr). Das Foto führt zur [Großansicht](https://www.messlabor.cloud/assets/amr.png).

Das Makefile erzeugt aus der SVG-Zeichnung mit `rsvg-convert` aus librsvg die Vektordatei `out/amr.pdf`. Das [Druckstylesheet](latex/titelbild.css) vergrößert die Beschriftungen nur auf dem Titelblatt. TeX Live benötigt das Paket `qrcode`. Im Stamm des Fahrzeugprojekts bauen und prüfen.

```bash
make -C projektarbeit/latex -B
make -C projektarbeit/latex check
```

Die lokale Ausgabe liegt in `projektarbeit/latex/main.pdf`. Mit `make -C projektarbeit/latex druckfassung` werden die Prüfungen ausgeführt und die PDF für GitHub nach `projektarbeit/AMR-Projektarbeit.pdf` kopiert. Ein normaler Build lässt diese Fassung unverändert.

Das [Makefile](latex/Makefile) findet den lokalen Vorlagenordner in der Laborstruktur oder im parallelen Checkout `schreiben_md_pdf/latex`. Für einen anderen Ort beim ersten Befehl `AMR_NOTES_DIR="/pfad/zu/schreiben_md_pdf/latex"` ergänzen. XeLaTeX liest Oswald, Pagella, JetBrains Mono und das runde Logo direkt aus diesem Ordner. Es gelten die [Lizenzen der Vorlage](https://github.com/unger-robotics/schreiben_md_pdf/blob/491767dde6806f467435a1be5552a573e8802b00/LICENSE). Mit `AMR_NOTES_DIR=` entsteht eine Ausgabe mit TeX-Live-Schriften ohne Logo. Zeichnung, Foto und QR-Code bleiben erhalten. Sobald `out/amr.pdf` vorliegt, lässt sich die Arbeit in `projektarbeit/latex` auch direkt mit `xelatex -no-shell-escape main.tex` setzen. Für das Inhaltsverzeichnis und die Querverweise den Aufruf insgesamt dreimal ausführen.

**A4-Druckprüfung vom 30.12.2026.** Das Titelblatt hat rund 20 mm Weißraum an allen vier Seiten. Bei 100 % Druckgröße sind beide Bilder jeweils 82,5 mm breit. Das Foto erreicht 366 ppi. Beide XeLaTeX-Ausgaben haben 46 A4-Seiten und alle Schriften sind eingebettet. Der 21 mm große QR-Code der Laborfassung ließ sich in Farbe bei 300 dpi und in Graustufen bei 150 dpi auslesen. Die Seiten 2 bis 46 der Laborfassung stimmen im Text und im Bildvergleich bei 1080 Pixeln Seitenhöhe mit der vorherigen Fassung überein.

**Prüfung vom 28.12.2026.** Drei XeLaTeX-Durchläufe über Make und ein unabhängiger Bau mit `latexmk -xelatex` und den gleichen Schriftsuchpfaden ergaben 46 A4-Seiten mit identischem extrahiertem Text. Auch ohne Vorlagenordner entstanden 46 Seiten. In der Laborfassung beginnen die Abschnitte 6.6 und 6.7 auf den Seiten 37 und 38. Schritt 3 und die Vorprobe aus Schritt 4 beginnen auf Seite 39. Die Messtabelle, die Diagnose der Zeitlücken und die Bewertung nach L1 stehen auf Seite 40. Seite 46 verlinkt den Prüfbericht zum Stand `612fda3`.
