# AMR Autonomy Lab · Arbeitsplan für die Korrekturen

**Arbeitsstand 1.13 · 28.12.2026 · [AP00](bericht-ap00.md), [AP01](bericht-ap01.md), [AP02](bericht-ap02.md), [AP03a–c](bericht-ap03.md), [AP04](bericht-ap04.md), [AP05](bericht-ap05.md), [AP06](bericht-ap06.md) und [AP07](bericht-ap07.md) lokal geprüft · AP03d offen · [AP08](bericht-ap08.md), [AP09](bericht-ap09.md), [AP10](bericht-ap10.md) und [AP11](bericht-ap11.md) lokal vorbereitet · Keine Fahrfreigabe**

[Gesamtprüfung AP00–AP11](gesamtpruefung-ap00-ap11.md) · [Nächste Schritte mit und ohne Roboter](naechste-schritte.md)

**Einstieg.** Zuerst die Nachweise für Stillstand und Vorrang am Mac absichern. Dann den verbauten Stand aufnehmen und die **Standprüfung BA-04 (T-05)** mit 600 s Bodenkontakt durchführen. **J5** bezeichnet ausschließlich die Fahrversuche unter Jazzy. Eine bestandene Standprüfung erteilt keine Fahrfreigabe.

Ausgangsprüfung lokal im Nachbarprojekt `amr-auswertung/AMR-Pruefung-86cebc8` mit Prüfbericht, Prüfmatrix und Gegenproben. [GitHub-Stand 86cebc8](https://github.com/unger-robotics/amr-autonomy-lab/tree/86cebc81fe613c2ecda03ffcf2b67021431beaa2)

**Stand der Steuerung.** AP01 belegt lokal, dass ausschließlich der steuernde Client die Totmannfrist erneuert. AP02 hält die manuelle Führung bis zur bewussten Rückgabe. Der Ausgang der Sicherheitslogik wurde im isolierten ROS-Testaufbau geprüft. IT-09 und IT-18 am Zielsystem bleiben offen.

Die vier Leitfäden liegen als [Projektstand](konventionen/) im selben Planungsordner. Die ursprünglichen Prüfbelege liegen lokal im benachbarten Ordner `amr-auswertung`.

Der Plan ordnet die Befunde B1 bis B8 des Prüfberichts. AP bezeichnet hier eine Korrekturarbeit. K0 bis K10, Test-IDs und Gates behalten ihre Bedeutung im Projekt. Die Markierung **Vorschlag** kennzeichnet eine noch zu entscheidende Regel. Tests dafür werden erst nach fachlicher Festlegung verbindlich. Die vorgeschlagenen Ergänzungen der Gates ändern die gültigen Projektunterlagen erst nach Übernahme.

**Ausgangslage am 27.12.2026 bei Git `86cebc8`.** Die Prüfung von L1 1.15 und Phasenplan 2.8 bestätigt den dokumentierten Abschluss von K0–K2 und G0. Die Liste führt 41 von 91 Anforderungen als erfüllt, darunter 35 von 70 MUSS-Anforderungen. Teile von K3 wurden vorgezogen. Für K7 liegen Vorarbeiten vor. G1 ist offen und K4 blockiert. J5 und K3 bis K10 bleiben zurückgestellt. Keine Zeile dieses Plans ändert diese Einstufung.

**Lokaler Stand nach AP03.** L1 1.16 weist 37 von 91 Anforderungen als erfüllt aus, darunter 31 von 70 MUSS-Anforderungen. SIA-01 ist teilweise belegt. Bei SIA-04, SIA-07 und SIA-08 steht der Nachweis am Zielsystem aus. Phasenplan 2.9 und Verzahnung 1.21 übernehmen diese Arbeitsgrundlage. OP-13 und die Freigabe der Fahrversuche bleiben offen.

**Lokaler Stand nach AP05.** L1 1.17 führt 33 von 91 als erfüllt, darunter 27 von 70 MUSS. FA-03, FA-10 und FA-13 sind teilweise belegt. FA-16 verfehlt die Einzelgrenze. Der [Bericht zu AP05](bericht-ap05.md) trennt diese Bewertung von den früheren Messergebnissen. Der Phasenplan 2.10 enthält alle 43 Ausbauanforderungen.

**Stand nach AP07.** K2b belegt alle 126 000 Sollzyklen in A1. Der passive CAN-Vergleich trennt beide Datenpfade. Ohne neue Fahrzeugmessungen bleiben G1, K3 und der Eintritt in K4 offen.

## 1. Reihenfolge und Abhängigkeiten

P0 schützt die Steuerung und klärt die Sicherheitsanforderungen. P1 macht die Nachweise bis G1 belastbar. P2 beschreibt die Folgearbeiten nach den jeweiligen Freigaben. Die Priorität regelt die Reihenfolge der Korrekturen. Sie ändert keine MUSS- oder SOLL-Einstufung aus L1.

| Stand | Priorität | Arbeit und Befund | Voraussetzung | Abnahmeergebnis |
|---|---|---|---|---|
| ☑ [AP00](#ap00) | P0 | Referenzstand und Programmierregeln, alle Befunde | Auftrag für lokale Arbeit | Wiederholbare Ausgangsprüfung und vereinbarte Regeln |
| ☑ [AP01](#ap01) | P0 | Totmann je Steuersitzung, B1 | AP00 | [Zwei-Client-Test lokal bestanden](bericht-ap01.md), IT-09 in AP08 offen |
| ☑ [AP02](#ap02) | P0 | Befehlsvorrang und Übergabe, B2 | AP01 und [D-10](bericht-ap02.md#d10) | [Lokal geprüft](bericht-ap02.md), IT-18 in AP08 offen |
| ◐ [AP03](#ap03) | P0 | Sicherheitsanforderungen und OP-13, B7 | AP00 | [AP03a–c lokal geprüft](bericht-ap03.md), [Prüfplan](pruefplan-ap03.md). AP03d wartet auf Fachprüfung und Schutznachweise. |
| ☑ [AP04](#ap04) | P1 | IT-05/06, IT-07 und IT-09 korrigieren, B4 | AP00, Festlegung je Messgröße | [Prüfprogramme lokal geprüft](bericht-ap04.md), [Sollurteile](pruefplan-ap04.md). P4, Test 4.2 scheitert an Fahrt 9. |
| ☑ [AP05](#ap05) | P1 | L1, Paketmatrix, Gates, Projektgrenze, B5/B8 | AP00, Ergebnisse AP01–04 einarbeiten | [Abgleich lokal bestanden](bericht-ap05.md) mit [Prüfplan](pruefplan-ap05.md). Fahrzeugnachweise bleiben offen. |
| ☑ [AP06](#ap06) | P1 | DBC, IT-08 und T-10, B3/B8 | AP00, gültiger Sendeplan | [Lokale Prüfung bestanden](bericht-ap06.md), [118 Signale abgeglichen](can-signale-ap06.md). SA-10 teilweise umgesetzt. |
| ☑ [AP07](#ap07) | P1 | IT-10 und Diagnose, B6 | AP03a–c, AP06 und vereinbarte Signaldefinitionen | [Auswertung und Diagnose lokal geprüft](bericht-ap07.md). Fahrzeugmessung offen. |
| ☐ [AP08](#ap08) | P1 | K3 und G1 belegen, B1–B8 | AP01–07 im benötigten Umfang, K3 wieder aufgenommen | [Messwerkzeuge lokal geprüft](bericht-ap08.md). K3 und G1 am Fahrzeug getrennt offen. |
| ☐ [AP09](#ap09) | P2 | K4 und G2, B3/B5–B7 | K3 abgeschlossen, G1 bestanden und IT-18 belegt | [Auswertung lokal geprüft](bericht-ap09.md). CAN-Schattenpfad und fehlende Motorwirkung am Fahrzeug offen. |
| ☐ [AP10](#ap10) | P2 | K5, G3 und K6, B2/B4/B5/B7/B8 | G2, getrennte Freigaben je Stufe | [Prüfmodell und Auswertung lokal geprüft](bericht-ap10.md). K5, G3, K6 und Z1 am Fahrzeug offen. |
| ☐ [AP11](#ap11) | P2 | K7–K10 und Z2, B5/B8 | Simulation nach G0 und Wiederaufnahme, reale Integration später | [Prüfwerkzeuge lokal geprüft](bericht-ap11.md). Referenzszenen, G4, reale Fusion und Z2 offen. |

**Arbeitsgrenzen.** AP00–07 sind lokal bearbeitet. AP08 bis AP11 umfassen lokale Prüfmodelle, Messvorbereitung mit Testdaten und die Sichtung vorhandener Aufnahmen. Projektarbeiten, die bereits zu einem zurückgestellten K-Paket gehören, warten auf dessen Wiederaufnahme. AP03 trennt die Klärung am Schreibtisch von der späteren Hardwareabnahme. OP-13 bleibt für den Akkubetrieb offen. Der Betrieb am Labornetzteil mit abgeklemmtem Akku umfasst nach Freigabe für J5 auch kabelgebundene Fahrversuche. Prüfstand, Standprüfung, Fahrversuche J5, Firmwarewechsel und Beschaffung sind eigene Entscheidungen.

<a id="ap00"></a>

## 2. AP00 · Gute Programmiergewohnheiten ab dem ersten Test

**Betroffene Unterlagen und Werkzeuge** sind das [AMR-Makefile](../../Makefile), [ruff.toml](../../ruff.toml), [.clang-tidy](../../.clang-tidy) und [tests/gtest/CMakeLists.txt](../../tests/gtest/CMakeLists.txt). Alle weiteren Projektpfade sind relativ zum [AMR-Repository](../..).

1. Repository-Wurzel, Commit, lokale Abweichungen, Python-Umgebung, Compiler, Sprachmodus und Testauswahl protokollieren. Bei Abweichung von `86cebc8` die Gegenproben am neuen Stand neu einordnen.
2. Bestehende Tests je Sprache vor der ersten Änderung erfassen. Der frühere Lauf hatte 198 bestandene und 19 übersprungene Python-Fälle, davon 9 Linux- und 10 ROS-2-Fälle. T-09 ist darin enthalten. Hinzu kamen je 6 GoogleTests in C17/C23 und je 27 in C++17/C++20. Diese Zahlen sind Vergleichswerte. Neue Tests erhöhen die Zahl.
3. **Entschieden für AP00.** Eigene Funktionen und Methoden verwenden `snake_case`. In `.clang-tidy` ist dafür `lower_case` gesetzt. Klassen behalten `CamelCase`. Der bestehende Code wird nur bei gezielten Änderungen überarbeitet.
4. Mit `make konventionen` die Positiv- und Negativproben wiederholen. Für eine geänderte Datei `make konventionen SRC=Datei` verwenden. Die Namensprüfung muss `readSpeed` beanstanden und `read_speed` akzeptieren. Das Einheitensuffix zusätzlich im Review und durch einen Umrechnungstest prüfen.

**Abnahme AP00.** Alle vorhandenen Tests der Ausgangsprüfung sind auffindbar. Der tatsächliche Lauf je Variante ist belegt. Für jede Auslassung sind Ursache und Zielumgebung bekannt. Für jedes geänderte Modul ist festgelegt, welche Regeln automatisch und welche im Review geprüft werden. Keine pauschale Neuformatierung und keine Verschärfung der gesamten CI auf ungeprüften Altbestand.

### 2.1 Der feste Ablauf für jede kleine Änderung

| Schritt | Aufgabe | Lern- und Prüfergebnis |
|---|---|---|
| 1. Vertrag | Anforderungs-ID, Eingabe, Einheit, Bezug, Gültigkeit, Grenzoperator und Fehlerreaktion auf Deutsch festhalten. | Das erwartete Ergebnis steht vor dem Code fest. |
| 2. Gegenprobe | Einen Positivfall und den kleinsten Fehlerfall schreiben. Dann die Werte direkt unter, auf und über der Grenze ergänzen. Pro Fall möglichst eine Größe ändern. | Der Fehlerfall scheitert am alten Stand aus dem erwarteten Grund. Bei reiner Umbenennung müssen die Vergleichstests schon vorher bestehen. |
| 3. Korrektur | Nur die fehlerhafte Entscheidung ändern. Neue Bezeichner und Kommentare folgen sofort den Regeln unten. | Der Fehlerfall besteht und der Positivfall bleibt grün. |
| 4. Überarbeitung | In einem eigenen, kleinen Diff Namen, Einheiten, Verantwortlichkeiten und Dokumentation der berührten Funktionen verbessern. | Gleiche Eingaben ergeben vor und nach diesem Schritt dieselben Ausgaben, Zustandsfolgen und externen Formate. |
| 5. Regression | Einzeltest, betroffene Sprachgruppe und passende Integration wiederholen. Für gemeinsame Logik dieselben Eingabevektoren in Python, C und C++ verwenden, soweit Implementierungen existieren. | Ergebnis und tatsächliche Testanzahl je Umgebung sind dokumentiert. |
| 6. Rückblick | Diff prüfen und einen Satz zur Ursache, zum wirksamen Test und zur erlernten Regel schreiben. | Die nächste Änderung baut auf einem überprüfbaren Ergebnis auf. |

### 2.2 Regeln für Namen, Kommentare und Schnittstellen

| Bereich | Vereinbarung für die schrittweise Überarbeitung | Prüffrage |
|---|---|---|
| Gemeinsam | Englische, präzise Bezeichner. Deutsche Kommentare erklären Zweck, Grenzen, Bezugsrahmen und das Verhalten bei Fehlern. Tests benennen das erwartete Verhalten auf Englisch. | Erkennt man Bedeutung und Einheit ohne die Rechnung zu lesen? |
| Messgrößen | `distance_mm`, `distance_m`, `velocity_x_mps`, `yaw_rate_radps`, `sample_age_ms`, `received_at_us`, `has_sample`, `is_sample_valid`. Betrag und vorzeichenbehaftete Komponente unterscheiden. | Sind Rohwert, physikalische Größe, Dauer, Zeitstempel und Zeitbasis unterscheidbar? |
| Python | `WheelSample`, `read_speed`, `_read_raw`, `self._speed_mps`, `MAX_SPEED_MPS`. Typannotationen und deutsche Google-Docstrings für geänderte Module, Klassen und Funktionen. | Beginnt die Funktion mit einer knappen Aufforderung? Erläutern `Args`, `Returns` und bei Bedarf `Raises` den tatsächlichen Vertrag? |
| C17 | `WheelSample`, `wheel_read_speed`, `sample.speed_mps`, dateilokales `static`, `MAX_SPEED_MPS`, Makros mit `AMR_`. C-Quellen auch bei C++-Tests als C übersetzen. | Sind Modulschnittstelle und interne Helfer getrennt? |
| C++17 | `WheelSample`, `read_speed`, private Felder wie `speed_mps_`, öffentliche Strukturdaten ohne Suffix, `constexpr` wie `limits::max_speed_mps`. | Bleiben vorgegebene Bibliotheksnamen erhalten? Sind reservierte Namen und Arduino-Makrokollisionen vermieden? |
| C und C++ | Deutsche Doxygen-Kommentare im öffentlichen Header mit `@file`, `@brief`, `@param[in]`, ggf. `@param[out]` und `@return`. Implementierung erläutert Sonderfälle mit `//`. Die Anforderungs-ID steht am Vertrag und am Test. | Sind Einheit, erlaubte Werte, Fehlerfall und Nebeneffekte beschrieben? Keine widersprüchliche Kopie im Quelltext. |

**Beispiel für die erste gemeinsame Übung am Projekt, SIA-02.** Der Python-Docstring könnte mit „Prüfe, ob die Vorwärtsfahrt wegen eines Hindernisses gesperrt bleibt.“ beginnen. Unter `Args` gehören der Abstand in Metern und der bisherige Sperrzustand. Unter `Returns` gehört die Bedeutung von `True`. Für eine vorhandene C/C++-Schnittstelle mit Millimetern wäre ein passender Doxygen-Text „`@param[in] distance_mm` Abstand vor dem Fahrzeug in Millimetern.“ Die Grenze wird im Vertrag mit dem exakten Operator beschrieben. Es wird keine zweite Implementierung allein für diese Übung angelegt.

**Schnittstellen schützen.** ROS-Topics, Parameter, DBC-Signale, JSON-Schlüssel, öffentliche Funktionen, Fremdcode und generierte Dateien separat behandeln. Eine interne Umbenennung lässt die veröffentlichte Schnittstelle unverändert. Bei einem fachlich falschen externen Feld zunächst Verbraucher ermitteln, Migration und Kompatibilitätstest festlegen. Generierte Dateien ausschließlich über Quelle und Generator ändern.

**Werkzeugprüfung.** Das Einzelziel aktiviert ausgewählte Ruff-Regeln aus `N` und `D` mit Google-Konvention. Die bestehende Standardprüfung bleibt unverändert. `make tidy` nutzt standardmäßig Fehlerregeln. Für Namensregeln die tatsächlich wirksame Konfiguration prüfen. Doxygen-Warnungen der geänderten API auswerten. Spezielle Anforderungs-Tags nur mit passender Doxygen-Version einsetzen, sonst die ID im Klartext führen. Die Leitfäden dienen der Ausbildung und begründen keine Normkonformität.

## 3. P0 · Steuerung und Sicherheitsanforderungen

<a id="ap01"></a>

### AP01 · Totmann an die steuernde Sitzung binden

**B1 · FA-13 · IT-09.** Der erste gültige Fahrbefehl bestimmt die steuernde WebSocket-Sitzung und aktiviert die Überwachung sofort. Eine separate Anmeldung ist nicht nötig. Das [Prüfprotokoll](bericht-ap01.md) enthält die Entscheidung, den Vorher-Nachher-Vergleich und die lokale Messung mit zwei WebSockets.

| Prüffall mit virtueller monotoner Uhr | Lokal bestätigtes Verhalten |
|---|---|
| A sendet Heartbeat und Fahrbefehl, danach eine Sekunde Stille | Erste Stoppanforderung vor 500 ms. Der alte Vergleichswert von 350 ms ist kein neuer Grenzwert. |
| A sendet als erste Nachricht nur einen gültigen Fahrbefehl | Überwachung ist aktiv. Nach anschließender Stille erfolgt die Stoppanforderung vor 500 ms. |
| A verstummt, Zuschauer B sendet alle 200 ms Heartbeats | Gleiche Reaktion wie ohne B. Dessen Nachrichten verlängern die Frist von A um 0 ms. |
| A bleibt aktiv, B sendet einen unerlaubten Fahrbefehl | B verändert weder Ausgang noch Zeitstempel von A. Kein unbegründeter Stopp bei frischem A. |
| A trennt sich, B übernimmt, verspätete Nachricht von A trifft ein | Abbruch stoppt die bisherige Sitzung. Nur der neue Inhaber darf die neue Frist erneuern. |
| Regelgrenze im Auswerter mit 499, 500 und 501 ms | Nur 499 ms besteht. Unterschiedliche Timerphasen, offene Verbindung und reguläres Trennen getrennt prüfen. |

**Erster Testfall im Detail** · `test_observer_heartbeat_does_not_extend_controller_timeout`

- Bei 0 ms besitzt A die Steuerung und sendet einen Heartbeat sowie einen gültigen Fahrbefehl. Danach bleibt die Verbindung offen und A stumm.
- Nur B sendet bei 200, 400, 600 und 800 ms einen Heartbeat. Die virtuelle Uhr läuft bis 1 000 ms. Ein zweiter Lauf wiederholt exakt dieselbe Timerfolge ohne B.
- Im Prüfbericht blieb der Stopp im ersten Lauf aus. Im Kontrolllauf kam er nach 350 ms. Nach der Korrektur muss der erste Stopp in beiden Läufen zum selben Zeitpunkt vor 500 ms erfolgen. Zusätzlich prüfen, dass der Fahrbefehl von A zuvor angenommen wurde.
- Als Beleg je Lauf Zeit, Absender, gültige Controlleraktivität und ersten Stopp protokollieren. Dieser lokale Test braucht weder ROS-Graph noch Fahrzeug.

**Überarbeitung.** `_last_controller_activity_ns` hält den letzten gültigen Zeitstempel der Sitzung. Die internen Größen `velocity_x_mps` und `yaw_rate_radps` enthalten die Einheit. Das WebSocket-Format bleibt bei `linear_x` und `angular_z`. Beide Komponenten müssen endliche JSON-Zahlen sein.

**Abnahme.** Alle Varianten bestehen lokal mit nachvollziehbarer Zeitfolge. Im integrierten IT-09 in AP08 muss bei zuvor aktiver Fahrt vom letzten gültigen Heartbeat **oder** Fahrbefehl des Controllers bis zum ersten Nullbefehl auf `/cmd_vel` weniger als 500 ms vergehen. Der interne Aufruf von `publish_stop` belegt nur die Bridge. Solange die Ende-zu-Ende-Messung fehlt, bleibt sie offen.

<a id="ap02"></a>

### AP02 · Joystick, Navigation und Sicherheitslogik eindeutig priorisieren

**B2 · SIA-15 · IT-18 · D-10.** `amr/scripts/cliff_safety_node.py`, `tests/test_cliff_safety_node.py`, `tests/test_nav_cmd_gap.py` und `amr/pi5/ros2_ws/src/my_bot/launch/full_stack.launch.py` gemeinsam betrachten.

**Lokale Arbeitsentscheidung [D-10](bericht-ap02.md#d10).** Sicherheit vor Joystick vor Nav2. Auch nach Nullbefehl oder Totmannstopp bleibt die manuelle Führung aktiv. Das Ziel darf bestehen bleiben. Die ausdrückliche Rückgabe prüft Stillstandsbefehl, Sensoren, Ziel und Rückmeldung. Für die Wiederanfahrt benötigt Nav2 einen neuen Reglerbefehl und eine nachfolgende Ausgabe des Glätters. Die automatisierte Kette folgt später.

| Testfolge bei gültiger Sensorik und aktivem Ziel | Lokal bestätigtes Verhalten |
|---|---|
| Joystick −0,1 → Nav2 +0,1 → Joystick 0 → Nav2 +0,1 m/s | Während der manuellen Führung kein positiver Nav2-Ausgang. Nach dem Nullbefehl bleibt der Ausgang null. |
| Nav2 zuerst, anschließend Joystick, beide Reihenfolgen mit gleichem Zeitstempel | Ab Übernahme gewinnt der Joystick unabhängig von der Callback-Reihenfolge. |
| Controller verstummt, Nav2 sendet weiter | Im isolierten ROS-Aufbau erster Nullbefehl nach 320,71 bis 346,18 ms ab Senden des Fahrbefehls. Kein selbsttätiges Weiterfahren. |
| Notstopp oder Kante während beider Quellen, anschließend Aufhebung | Während der Sperre keine Bewegung. Nach Aufhebung kein Wiederverwenden eines gespeicherten Befehls. |
| Zielabbruch, fehlende Rückmeldung, reguläre Rückgabe | Ungültige Ziele bleiben wirkungslos. Ein gültiges neues Kommando darf nach Übergabe wieder wirken. |
| Ultraschall bei 99, 100, 140 und 141 mm aus beiden Vorzuständen | 99 sperrt vorwärts, 100 und 140 erhalten den Vorzustand, 141 hebt die Abstandssperre auf. Andere Sperren bleiben wirksam. |

**Überarbeitung.** `_active_source` bezeichnet die berechtigte Quelle. `_is_blocked` prüft die für beide Quellen geltenden Sperren. `distance_m` und die Schwellen verwenden die Darstellung des ROS-Felds `Range.range`. Das [Prüfprotokoll](bericht-ap02.md) enthält den Vergleich der Testläufe und das Inventar der Publisher.

**Abnahme.** Lokale Tests prüfen jede Zustandsfolge einschließlich Wiederanlauf. IT-18 in AP08 weist in jeder integrierten Betriebsart genau einen Publisher auf `/cmd_vel` und 100/100 erfolgreiche Sicherheitsvorrangfälle nach. Direkte Publisher in IT-02, IT-03, IT-06 und Docking-Werkzeugen inventarisieren. Einzelversuche mit direktem Ausgang markieren und für die integrierte Abnahme über die Sicherheitslogik führen.

<a id="ap03"></a>

### AP03 · Betriebsarten, Zeitmessung und Akkuschutz klären

**Ergebnis vom 27.12.2026.** Der [Prüfplan](pruefplan-ap03.md) und der [Bericht](bericht-ap03.md) trennen den lokalen Firmwarestand, das Betriebsartenmodell und die offenen Messungen. Der folgende Auftrag beschreibt den Ausgangsstand vor der Korrektur.

**B7 · L1 §§ 9 und 13 · T-01, T-05, T-07, IT-08 und IT-11.** Zuerst eine Tabelle mit Auslöser, Startpunkt, Endpunkt, Zeitbasis, Auflösung, Messunsicherheit und Zustand nach Fehler je Anforderung erstellen. Bezug sind `amr/mcu_firmware/drive_node/include/drive_safety.hpp`, `config_drive.h` im selben Ordner, beide `twai_can.hpp`, `common/ros_topics.hpp` unterhalb der Firmware und die jeweiligen `src/main.cpp`.

| Arbeitsschritt | Gegenprobe und Abnahmekriterium |
|---|---|
| AP03a · SIA-04/05/07/11/12 | Für SERIAL_REFERENCE und CAN_SHADOW ist nur die serielle Quelle wirksam, für CAN_PRIMARY nur CAN. SERVICE und FAILSAFE sperren den Antrieb. Widerspruch in L1/K5 auflösen. Pro Modus gültige, fehlende und fremde Befehle sowie unzulässige Übergänge prüfen. Das Verhalten vor dem ersten Kantenframe sowie die Sperrrichtung nach einem Ausfall ausdrücklich festlegen. |
| AP03b · Watchdog und Begrenzung | Bei 49, 50 und 51 unveränderten Core-Heartbeats prüfen, wann der Zähler reagiert und wann er zurückgesetzt wird. Aktuell greift er beim 51. Vergleich. Die Bedeutung von „50 Zyklen“ entscheiden. Den internen Watchdog von der CAN-Überwachung trennen. Für SIA-07 Stellgrößenlimit oder echte Geschwindigkeits- und Drehratenbegrenzung samt Einheiten und Nachweis festlegen. |
| AP03c · SIA-01/03/12/13/17, NFA-18 | ROS-Nullbefehl, direkte CAN-Reaktion, PWM null und mechanischen Stillstand separat erfassen. Tests bei versetzten Taktlagen vorsehen. Für den Abschaltnachweis eine Auflösung ≤ 10 ms nach L1 einplanen, bei engeren Grenzen die Messunsicherheit zusätzlich berücksichtigen. |
| AP03d · SIA-08/09, OP-13 | Motorsperre, System-Shutdown, Lasttrennung und Zellüberwachung getrennt bewerten. Schutzkonzept und Grenzwerte fachlich prüfen lassen. Ausfall einer Einzelzelle, fehlende Spannungsdaten und fehlende Shutdown-Bestätigung als simulierte Fehlerfälle planen. Keinen Abschaltwert aus der Ladezustandsanzeige ableiten. |

**Abnahme.** Jede Zeile hat eine entschiedene Sollregel oder bleibt als konkret benannter Blocker sichtbar. Die Fälle mit 72,5 ms bei 80-ms-Raster und dreimal 242,4 ms in gleicher Taktlage gelten als historische Teilbelege. Der formale Testplan enthält die unten genannten Messstrecken. AP03d bleibt bis zum separaten Nachweis der Schutzfunktionen für Akkubetrieb offen. Eine Klärung der Texte schließt keine Hardwareanforderung.

## 4. P1 · Korrekte Prüfmittel und nachvollziehbare Anforderungen

<a id="ap04"></a>

### AP04 · Falsch positive Urteile in IT-05/06, IT-07 und IT-09 verhindern

**Lokal geprüft am 27.12.2026.** [Prüfbericht](bericht-ap04.md) und [Prüfplan](pruefplan-ap04.md). 78 gezielte Tests bestanden. IT-09, Test 5.1 wurde zusätzlich mit ROS 2 im isolierten Container geprüft. Für FA-13 gilt das Maximum vorläufig als lokale Arbeitsregel. Die alten Messwerte bleiben unverändert. Die Bewertung nach den korrigierten Regeln steht gesondert im Bericht. Die Fahrzeugabnahme bleibt offen.

**B4 · FA-03, FA-13, FA-16, FA-30, NFA-21, OP-12.** Je Prüfprogramm zunächst eine unabhängige Tabelle mit Sollurteilen anlegen. Die Gegenproben anschließend gegen die tatsächlich verwendete Auswertung und die vollständige Ausgabe prüfen. Alle Dateien in der Tabelle liegen unter `amr/scripts/`.

| Teil und Datei | Testvektoren | Abnahmekriterium |
|---|---|---|
| AP04a · `nav_square_test.py` und `nav_test.py` | Bei jeweils gültiger anderer Größe 0,029 / 0,030 / 0,031 m sowie Gierfehler beider Vorzeichen mit Betrag 0,049 / 0,050 / 0,051 rad. Zusätzlich 0,04 m und 0,08 rad, fehlendes Ziel und ungültiger Messwert. | Je Ziel sind ≤ 0,03 m und ≤ 0,05 rad nötig. Der Grenzwert besteht, Überschreitung und fehlender Nachweis bestehen nicht. IT-05 mit Nav2 und IT-06 mit eigener Vektorfahrt getrennt führen. P4 dem tatsächlichen Programm zuordnen. |
| AP04b · `docking_test.py` | 7/10 und 8/10 Erfolge bei kleinem Versatz. Dann 1,99 / 2,00 / 2,01 cm, zehnmal 3 cm, gemischte Vorzeichen, ein Ausreißer und fehlender Versatz. | ≥ 80 % und gewählte Versatzkennzahl < 2 cm. Zehnmal 3 cm muss auch bei 100 % Quote scheitern. Keine Kompensation durch Vorzeichen. Fehlende Pflichtwerte verhindern ein positives Urteil. |
| AP04c · `dashboard_latency_test.py` | 100 gültige Antworten, 99 × 5 ms plus 1 × 400 ms, 299 / 300 / 301 ms, ein Timeout, doppelte und verspätete Antwort. | **Vorschlag** für FA-13 ist Maximum < 300 ms bei vollständiger Zuordnung. Nur 299 ms besteht im Grenztest. Mittelwert und p95 bleiben Diagnosewerte. Fehlende Antworten und Zeitüberschreitungen getrennt zählen. |

**Entscheidung zu AP04b vom 27.12.2026.** Der Auftraggeber verlangt für FA-16 **weniger als 2 cm absoluten Versatz bei jeder erfolgreichen Andockfahrt**. Ein einziger Ausreißer verhindert das Bestehen. Mindestens 80 % der vorab geplanten Versuche müssen erfolgreich sein. Ein Timeout zählt als Fehlschlag. Fehlt ein Versuch oder bei Erfolg der Versatz, ist die Serie unvollständig. Der Mittelwert der Beträge dient der Diagnose.

**Überarbeitung und Abnahme.** Beispielsweise `xy_err` in `position_error_m` überführen und `yaw_error_rad`, `lateral_offset_m`, `max_latency_ms` verwenden. Ein gemeinsames Urteil je Programm steuert Bericht, JSON, Dashboard und Prozessrückgabe, soweit vorhanden. Jeder absichtlich schlechte Fall muss in allen vorhandenen Ausgaben erkennbar scheitern. Fehlende Daten als unvollständig ausweisen. Die anschließende Wiederholung mit Messdaten getrennt protokollieren.

<a id="ap05"></a>

### AP05 · Anforderungen, Testverzeichnis und Phasenplan abgleichen

**B5/B8 · L1 §§ 8–13, Phasenplan §§ 3, 6–8, Verzahnung, README und lokale To-do-Liste.** L1 führt die IDs. Bei jeder Änderung Anforderung, Prüfmethode, zuständiges K-Paket, Gate oder Abschluss, Beleg und Version verbinden.

| Ziel in der Paketmatrix | In § 6.2 ergänzte IDs aus dem Prüfbericht |
|---|---|
| K3 | NFA-15, SA-15 |
| K4 | NFA-14, SA-11 |
| K5 | NFA-18, SIA-11, SIA-12, SIA-13, SIA-14 |
| K6 | SA-12 |
| K7 und K10 | FA-23 und SA-18 in beiden Paketen, SA-13 in K7, SA-17 in K10 |
| K8 und K9 | FA-18 in K8, NFA-17 in K9, jeweils dem passenden Teilpaket zuordnen |

- **Matrixprüfung.** Auf der Referenz müssen 16 fehlende eindeutige IDs, davon zehn MUSS, sichtbar werden. Nach Korrektur sind alle 43 Ausbauanforderungen einschließlich Mehrfachzuordnung enthalten. Für jede der 70 MUSS-Anforderungen ist ein geeigneter Nachweis oder eine begründete offene Aufgabe sichtbar. Eine bewusst entfernte Zuordnung und eine doppelte ID müssen die Prüfung scheitern lassen.
- **Testverzeichnis.** 38 Testfälle aus 21 + 12 + 5 von den 33 registrierten Programmen unterscheiden. T-03 und IT-01 zuordnen oder als Hilfsmittel erklären. Für NFA-08 und SIA-10 eine Test-ID oder einen nachvollziehbaren Inspektionsnachweis festlegen. Keine neuen L1-IDs im Arbeitsplan vergeben.
- **Versionsprüfung.** Status aus den 91 Einzelzeilen ableiten. Die früheren Stände mit 39 und 41 erfüllten Anforderungen mit Datum kennzeichnen. Git-Stand, geflashte Version und Messergebnis separat führen. Die Verweise auf To-do 1.7/1.16, frühere Startprobleme und den tatsächlichen Publisher-Umfang der CAN-Brücke korrigieren. Die lokale To-do-Liste bleibt außerhalb des Repositorys.
- **Projektziel vom Auftraggeber am 27.12.2026 geklärt.** Im Mittelpunkt steht das autonome Fahren im Raum nach [Winner (2024)](bericht-ap05.md#winner). Der Kleinladungsträger ist ein Beispiel aus der industriellen Intralogistik. Die Dockingstation dient ausschließlich zur Untersuchung des Andockens und hat keine Ladefunktion. Für Z1 und Z2 entfällt eine zusätzliche Abnahme des KLT-Transports.

**Ergebnis.** [Prüfbericht AP05](bericht-ap05.md). Die Prüfung bestätigt die früheren 16 fehlenden IDs, darunter zehn MUSS. Nach dem Abgleich fehlen keine mehr. Die 70 MUSS haben jeweils einen Beleg, einen dokumentierten Fehlschlag oder einen offenen Prüfauftrag. Die Ergänzungen zu G1–G4 bleiben Vorschläge.

**Abnahme.** Jede Differenz hat einen Verantwortungsbereich und eine überprüfbare Erledigungsbedingung. Die Änderungen an G1 bis G4 aus AP08–11 sind als Vorschläge oder beschlossene Regeln eindeutig gekennzeichnet. Die automatische Prüfung der Matrix und Statuszählung reagiert auf absichtlich fehlerhafte Beispieldaten. Ein grüner Dokumentationsbau allein genügt dafür nicht.

<a id="ap06"></a>

### AP06 · CAN-Auswertung mit gezielten Verlusten prüfen

**B3/B8 · SA-10, SA-20, NFA-15, NFA-19 · T-09, IT-08 und T-10.** Grundlage sind `hardware/can-bus/amr_vehicle.dbc`, `amr/scripts/can_validation_test.py`, `validation/P-CAN2/s_a_analyse.py`, `amr/scripts/can_bridge_node.py`, `tests/test_can_dbc_check.py` und `tests/gtest/can_code_test.cpp`.

1. Den historischen Tag `k2-dbc-v1` mit 116 Signalen vom Stand `86cebc8` mit 118 Signalen in 28 Nachrichten unterscheiden. Änderungen der Resetgründe dokumentieren. D-07 für `motor_limit_percent` und die verbleibende LED-Frage getrennt nachführen. Generierung und tatsächliche Verwendung in Firmware und Pi je Signal prüfen.
2. IT-08 als Funktionsprüfung kennzeichnen. Für T-10 eine vollständige Erwartungsliste je Firmwarestand aus der DBC ableiten. Alle erwarteten IDs auch bei null empfangenen Frames aufführen. Messfenster, Taktlage, Jitter, zulässige Zeitabweichung sowie Ereignisanteil vor der Auswertung definieren. Ein nicht unterscheidbarer Ereignisframe darf keinen fehlenden Zyklus als bestanden erscheinen lassen.
3. Rohwert und physikalische Einheit trennen. Für `0x130` beispielsweise `acceleration_x_raw` und `acceleration_x_mps2` verwenden. −1000, 0 und +1000 Rohschritte entsprechen −1, 0 und +1 m/s². Den bisherigen Namen `ax_mg` samt Verbrauchern prüfen. Für eigene C/C++-Dekoder die Skalierung und den Vorzeichenbereich im Doxygen-Vertrag festhalten.

| Synthetische Eingabe bei ansonsten gültigem Profil | Erwartetes Urteil für die jeweilige Teilprüfung |
|---|---|
| `0x200` mit 15 000, 14 986, 14 985 oder 13 680 von 15 000 erwarteten Zyklen in 600 s | Sowohl 0 als auch 14 Verluste erfüllen die G1-Verlustgrenze. 15 Verluste sind exakt 0,1 % und fallen ebenso durch wie 8,8 %. |
| `0x141` mit 600, 599 oder 0 periodischen Meldungen in 600 s | Nur 600 bestehen. Zusätzliche Ereignisse separat zählen. |
| Fehlender Zyklus plus Duplikat an anderer Stelle oder komplett fehlende ID bei gleichzeitigem Fehler auf `0x200` | Jede betroffene ID mit eigenem Fehler ausweisen. Keine Verrechnung von Mehr- und Minderempfang. |
| 120-s-Fenster mit genau 1 % und knapp über 1 % Verlust | Genau 1 % erfüllt NFA-19. Ein höherer Wert verfehlt die Grenze. Für G1 separat über 600 s rechnen. |
| Fehlerzähler steigt um eins, Zählerstand fehlt oder Messzeit ist unvollständig | Zuwachs verhindert G1. Bei fehlenden Daten ist die Prüfung unvollständig. |

**Abnahme.** Alle Sollurteile stimmen. Der bekannte K2b-Datensatz aus A1 mit Firmware 4.3.0/3.3.0 reproduziert 126 002 Frames, zwölf IDs und fünf vollständige 120-s-Fenster ohne Fehlbestand. Standardabweichung der Empfangsabstände je periodischer ID gegen ≤ 20 % der Nominalperiode aus NFA-15 prüfen. Die Herkunft der Zeitstempel angeben. SA-10 bleibt teilweise umgesetzt, bis auch der Laufzeitabgleich ohne Abweichung vorliegt.

**Ergebnis.** [Prüfplan](pruefplan-ap06.md) und [Prüfbericht AP06](bericht-ap06.md). K2b bestätigt 126 000 belegte Sollplätze. Die A2-Messung mit aktueller Firmware und NFA-21 stehen aus.

<a id="ap07"></a>

### AP07 · IT-10 nach Messzyklus statt nur nach Empfangszeit auswerten

**B6 · NFA-16, NFA-20, SA-15, SIA-18.** Für beide Transportpfade Erfassungszeit oder Sequenz am selben Quellwert vorsehen. Getrennte Aufzeichnungen oder eindeutig gekennzeichnete Ausgänge wählen. Bei passivem Vergleich dürfen sich ROS-Publisher nicht vermischen und die bisherige Brücke darf keinen zusätzlichen Servobefehl auf `0x150` senden.

| Probe | Erwartung |
|---|---|
| Gleicher Wert alle 20 ms, ein Pfad um genau 20 ms verschoben | Gleiche Empfangszeit verschiedener Zyklen wird als falsches Paar erkannt. Bei korrekter Zuordnung ist der Versatz 20 ms. |
| Veränderlicher Messwert, Duplikat, Auslassung, 25 Hz gegenüber 20 Hz | Jedes Paar verwendet seinen Quellzyklus höchstens einmal. Passende, fehlende, verworfene und doppelte Werte je Signal zählen. |
| Gleiche und ungleiche direkte Floatwerte und Zustände, quantisierte Abweichung 0, 1 und 2 Stufen | Direkt kopierte Werte und Zustände müssen gleich sein. Quantisierte Werte dürfen höchstens eine Stufe abweichen. |
| Gierwinkel aus Quaternion, fehlender Leistungsgegenwert, Batterie mit 2 Hz und `0x141` mit 1 Hz plus Ereignis | Messpunkt und Umrechnung je Signal festlegen. Kein Nullfehler für fehlende Referenzen. Herleitung des Zeitkriteriums für langsame Signale prüfen. |
| Ausfall von `0x1F0` oder `0x2F0`, gemeinsamer Ausfall und Wiederkehr | Betroffene ECU einzeln erkennbar. SIA-18 sieht höchstens drei fehlende Zyklen **als Vorschlag** vor. Nach Festlegung den Grenzfall prüfen. |

**Abnahme.** Signaldefinitionen, Mindestumfang der gültigen Paare und Umgang mit Ausfällen sind vor der Messung festgelegt. Für den vereinbarten Signalsatz Median ≤ 25 ms und p95 ≤ 60 ms je Signal. Messpunkte, Zeitbasis und Umrechnungen sind im Bericht sichtbar. `/can/health` meldet mindestens einmal pro Sekunde Busfehlerzustand und Alter je ID. Ein nicht zuordenbarer Pflichtwert lässt den Nachweis offen.

**Ergebnis.** [Prüfplan](pruefplan-ap07.md) und [Prüfbericht AP07](bericht-ap07.md). Quellmarken sind im optionalen Messbuild verfügbar. Auswertung und passive Diagnose wurden mit Testdaten geprüft. Vor der Messung Umfang und Frist bestätigen.

## 5. Spätere Nachweise am Zielsystem

<a id="ap08"></a>

### AP08 · K3 abschließen und G1 getrennt bewerten

**B1–B8 · erst nach Wiederaufnahme.** Den geprüften Build, beide Firmwarestände, Image, DBC, Buscontroller, Bit-Timing, Lastprofil, Messwerkzeuge und Rohdaten mit Prüfsummen festhalten. Der bisherige A1-Lauf mit Sensorfirmware 3.3.0 deckt die spätere 3.4.1 unter kombinierter Last nicht ab.

| Nachweis | Abnahmekriterium |
|---|---|
| Standprüfung BA-04 (T-05), OP-11 und getrennt T-07 | Aufbau und Untergrund festgehalten. Bei Bodenkontakt im Stand 0 Fehlalarme in 10 min, definierter Zustandswechsel ohne Kontakt. Von `/cliff` bis zum Nullbefehl auf `/cmd_vel` < 50 ms. Bremsweg separat nach Fahrfreigabe. |
| IT-08, SIA-03 | Start und Ende des direkten CAN-Pfads vorab eindeutig vereinbart. < 20 ms ohne ROS-Beteiligung mit ausreichender zeitlicher Auflösung belegt. Sensor bis Sendung und Motorreaktion getrennt ausweisen. |
| K3, IT-10 und IT-18 | AP07 für den Sensorpfad und AP02 auf dem integrierten System bestanden. Einziger Publisher und 100/100 Vorrangfälle belegt. Keine wirksamen CAN-Fahrbefehle in K3. |
| G1, T-10 und P-CAN2 | A1 ohne und A2 mit Objekterkennung jeweils 600 s. Je periodischer ID < 0,1 % Verlust. Zuwachs von `rx_over_errors` und `bus_error` jeweils null. NFA-19 je 120-s-Fenster separat ausweisen. Ungünstige Taktüberlagerung der Sender einbeziehen. |
| G1, BA-05, IT-09 und NFA-21 | Objekterkennung, MJPEG mit Overlay, Gemini und Bedienung gleichzeitig nachgewiesen. Befehlslatenz < 300 ms, Heartbeat ≥ 5 Hz ohne Lücke > 500 ms, Totmannreaktion < 500 ms in separaten Ausfallfällen. Servoempfang am Steuergerät mit 10 Hz über 600 s und 6 000 zugeordneten Sollwerten nachweisen. |

**[D-01](phasenplan-v2.md#d01).** Der SBC-CAN01 mit MCP2515 bleibt im Einsatz. K2b belegt 600 s ohne Verlust mit dem DBC-Sendeplan in A1. Für P-CAN2-B A1 und A2 mit dem aktuellen Firmwarepaar auf demselben Controller prüfen. Ein MCP2518FD kommt erst bei konkretem Messbefund erneut zur Entscheidung. G1 erfordert die vollständigen Lastnachweise.

**Versorgung.** Prüfstand und nach Freigabe für J5 auch kabelgebundene Fahrversuche sind am Labornetzteil mit abgeklemmtem Akku vorgesehen. OP-13 betrifft den Akku. Für die langen Leitungen Spannung am Fahrzeug und Netzteil unter Last sowie freien Kabelweg und Zug dokumentieren. Die lokale Vorbereitung umfasst keine Fahrt.

**Ausgang.** G1 bewertet T-10 und das erweiterte IT-09. Für den Einstieg in K4 zusätzlich den vollständigen K3-Abschluss mit IT-10, IT-18, BA-04, BA-05 und dokumentierter Controllerentscheidung verlangen. Offene Pflichtbelege blockieren den Übergang. Der historische USB-Pufferbefund schließt NFA-21 nicht.

**Lokale Vorbereitung.** [Prüfplan](pruefplan-ap08.md), [Testablauf](../../validation/AP08/README.md), [Prüfprotokoll](../../validation/AP08/pruefprotokoll.md) und [Ergebnisbericht](bericht-ap08.md). Für den verbauten SBC-CAN01 mit MCP2515 und die beiden XIAO ESP32-S3 sind die Messpunkte festgelegt. Die lokalen Tests verwendeten künstliche Eingaben. K3 bleibt zurückgestellt und G1 offen. D-01 bestätigt den vorhandenen MCP2515.

<a id="ap09"></a>

### AP09 · K4 und G2 um den Nachweis des Schattenpfads ergänzen

**B3/B5–B7 · SA-11/19, SIA-17/19/20/21, NFA-14/16/20.** Die serielle Referenz bleibt allein wirksam. Der CAN-Sollwert wird nur berechnet und verglichen. Nach K4 und L1 § 13 löst der Ausfall des CAN-Schattenpfads ausschließlich eine Diagnose aus. Die Abschaltzeit in diesem Modus bezieht sich auf den seriellen Pfad.

- **IT-10** um den Befehlspfad ergänzen. Höchstens eine Quantisierungsstufe Abweichung, in mindestens 99,9 % der Takte exakt null Stufen, Verlust < 0,1 %. Zusätzlich die Zeitgrenzen aus AP07 prüfen.
- **T-11 als Ergänzung zu G2** vorsehen. Auch bei unregelmäßigem oder ruhendem ROS-Eingang 50 Hz ± 10 % und 8 Byte prüfen. Latenz vom Pi bis zur berechneten Stellgröße mit p95 ≤ 40 ms als Vorprüfung ausweisen. Die wirksame Stellgröße folgt in K5.
- **T-14** mit Prüfsummenfehlern, Zählersprüngen und Wiederholungen planen. 100/100 Fehler erkannt, keine Fahrreaktion des Schattenpfads. Bei fünf Sekunden blockierter Dashboard-Bridge zählt ausschließlich das Gateway lückenlos weiter.
- **T-15** trennt den Ausfall des ROS-Eingangs vom Ausfall der CAN-Nachricht. Vor dem ersten Befehl und nach der 300-ms-Eingangsfrist sendet das Gateway zyklisch null, spätestens nach 350 ms auf dem Bus. Die eigenständige 300-ms-CAN-Frist aus D-05 separat prüfen. D-11 erlaubt die Rückkehr nach einem gültigen Gateway-Nullbefehl. FAILSAFE benötigt eine explizite Entriegelung.

**Abnahmekriterien.** IT-10, T-14 und T-15 müssen bestanden sein und der IT-18-Nachweis aus K3 muss vorliegen. Zusätzlich wird T-11 vorgeschlagen. Jede unbeabsichtigte Wirkung des Schattenpfads blockiert G2. Die Tests dürfen keine mechanische Abschaltung aus einem berechneten Wert ableiten.

**Lokale Vorbereitung.** [Prüfplan](pruefplan-ap09.md), [Testablauf](../../validation/P-CAN3/README.md), [Prüfprotokoll](../../validation/P-CAN3/pruefprotokoll.md) und [Ergebnisbericht mit Kursbezug](bericht-ap09.md). Der Mac prüft gespeicherte Sollwerte und Zeitmarken. Der Fahrzeugversuch wartet auf K3, G1 und IT-18. G2 bleibt offen.

<a id="ap10"></a>

### AP10 · K5, G3 und K6 in drei Schritten abnehmen

**B2/B4/B5/B7/B8.** Für die Firmware zunächst mit GoogleTest die Modus- und Zeitlogik isolieren. Danach die Zielmessung über den tatsächlich wirksamen Pfad planen. In den öffentlichen Headern Doxygen-Verträge zu Zeitbasis und Rücksetzung ergänzen. Beispielsweise `last_valid_command_ms_` für den Zeitstempel in Millisekunden und `command_timeout_ms` für die Frist unterscheiden.

**AP10a · IT-11 im Stand vor jeder K5-Fahrt.** Alle fünf Modi und ihre zulässigen Übergänge gegen AP03 prüfen. Falsche Quelle, fehlende Bestätigung, fehlendes erstes Kantensignal, Ausfall nach erstem gültigem Frame, Notstopp und Wiederanlauf abdecken. Kein selbsttätiger Wechsel der Quelle. Notstopp beider Steuergeräte in ≤ 50 ms ohne Pi-Anwendung und micro-ROS nachweisen. Batterie-Abschaltframe ohne Agent nach SIA-14 gesondert belegen.

| Ausfall und Start der Messung | Erkennung | Bis Motor-PWM null | Bis Stillstand aus 0,2 m/s |
|---|---|---|---|
| Letzter gültiger serieller Fahrbefehl in SERIAL_REFERENCE oder CAN_SHADOW | 500 ms | ≤ 700 ms | ≤ 900 ms |
| Letzter gültiger CAN-Fahrbefehl in CAN_PRIMARY | 300 ms | ≤ 350 ms | ≤ 550 ms |
| Letzter ROS-Befehl am Gateway, CAN weiterhin zyklisch | 300 ms | ≤ 400 ms | 600 ms ist ein Rechenwert aus L1 |
| Letzter Kantenframe nach Aktivierung der Überwachung | 200 ms | ≤ 250 ms | Keine eigene Stillstandsgrenze in SIA-12 |

**AP10b · Bodenanteil und G3 erst nach Fahrfreigabe.** NFA-18 verlangt gemessene Translations- und Drehgeschwindigkeit null. NFA-14 verlangt p95 ≤ 40 ms bis zur wirksamen Stellgröße. IT-02 prüft 360° mit Fehler < 5°, IT-03 über 1 m mit Drift < 5 cm und Richtungsfehler < 5°. IT-06 nutzt AP04a. Transport und aktive Sicherheitslogik sind je Fahrt aufgezeichnet. **Vorschlag für G3** ist, IT-11 einschließlich der offenen Bodenanteile zusätzlich zu IT-02/03/06 zu verlangen. Bei Fehler bleibt K6 blockiert. Ein Wechsel in den Referenzmodus erfolgt nur ausdrücklich.

**AP10c · K6 und Z1.** SV-04 weist genau ein CAN-Gateway, CAN als einzigen Betriebspfad für beide ECUs, 10/10 kollisionsfreie Zielanfahrten und die explizite Rückkehr zu SERIAL_REFERENCE ohne Flashen nach. SA-21 mit Zähler und Prüfsumme prüfen. Für FA-29 vor IT-09 den Messendpunkt festlegen. **Vorschlag** ist < 300 ms bis zum ersten wirksamen Stellimpuls. Bewegungsbeginn, Zielerreichung und die verzögert angesteuerte zweite Achse getrennt bewerten. Erst nach dokumentierter Systemabnahme Z1 schließen.

**Lokale Vorbereitung.** [Prüfplan](pruefplan-ap10.md), [Ablauf](../../validation/P-CAN3/ap10.md), [Prüfprotokoll](../../validation/P-CAN3/pruefprotokoll-ap10.md) und [Ergebnisse mit Kursbezug](bericht-ap10.md). Das C++-Modell liegt ausschließlich bei den Hosttests. G2, IT-11 am Fahrzeug, die Bodenfreigabe, G3, SV-04 und die Systemabnahme Z1 bleiben offen.

<a id="ap11"></a>

### AP11 · K7 bis K10 und Z2 prüfbar abgrenzen

**B5/B8 · getrennt wiederaufnehmbarer Simulationszweig.** Die vorgeschlagenen Schwellen der Funktionskette in K7 festlegen, bevor sie zur Bewertung dienen.

| Teilpaket | Geplanter Test und Ergebnis |
|---|---|
| K7-V und K7 | Drei Referenzszenen a–c samt Metadaten, Prüfsummen und Zuordnung zum geplanten Tag `k7v-refbags-v1` nachweisen. Probeberichte separat führen. T-12 für Simulator und SA-13, T-16 für Zeitbudget und durchgehende Verarbeitung. D-03/D-04 und Quellenzuordnung VZ-8 klären. |
| K8a und K8b | IT-19 für Wahrnehmung, IT-12 für das Umfeldmodell. FA-18 mit ≤ 50 ms Zeitstempelversatz prüfen. Bei demselben Radar- und LiDAR-Ziel eine gemeinsame Verfolgungskennung gemäß FA-23 belegen. Simulation und reale Fusion getrennt bewerten. |
| K9a, K9b und K9c | IT-15 prüft Prognose und fehlende Prognosedaten, IT-13 die erwartete Entscheidung und 100/100 Sicherheitsvorrangfälle, IT-14 die Trajektorie und NFA-17 mit p95 ≤ 200 ms. Zusätzlich IT-04/06 unter aktiver Kette wiederholen. |
| G4 und K10 | Vor Beschaffung VZ-3 entscheiden. SA-17 mit SPI3 am Pi und D-02 mit eigener Radar-ECU widersprechen einander. FA-28/IT-17 bis zur Klärung reserviert halten. Für G4 T-13, K8a und K6 nachweisen. Reale Fusion setzt zusätzlich K8b voraus. |

**Abnahme.** Für jedes Teilpaket sind Eingangsdaten, Fehlerfälle, Messgröße, beschlossener Sollwert und Ergebnis festgehalten. Für Z2 den Systemnachweis SV-05 mit realem Radar oder einen ausdrücklich begrenzten Simulationsstand ausweisen. Reine Platzhalter belegen keine reale Sensorfusion.

**Lokal vorbereitet am 28.12.2026.** [Prüfplan](pruefplan-ap11.md), [Ablauf](../../validation/P-AD2/ap11.md), [Leervorlage](../../validation/P-AD2/pruefprotokoll-ap11.md) und [Befunde](bericht-ap11.md) trennen drei Probeaufnahmen von neun synthetischen Prüfungen. Die Referenzen a bis c und das Tag fehlen. D-03, D-04, VZ-8 und VZ-3 bleiben zur Entscheidung offen.

## 6. Prüfung und Abschluss je Arbeitspaket

### Vorgesehene lokale Prüfungen nach einem Umsetzungsauftrag

Diese Auswahl stammt aus dem AMR-Projekt. Die Kursbefehle aus Schaffranek gelten in ihrem eigenen Verzeichnis. Die Tabelle beschreibt den Ablauf. Die tatsächlich für AP00 ausgeführten Prüfungen stehen im [Prüfprotokoll](bericht-ap00.md).

| Zeitpunkt | Vorgesehene Prüfung | Erwarteter Beleg |
|---|---|---|
| Erste Änderung in AP01 | `.venv/bin/python -m pytest -q -rs tests/test_dashboard_deadman.py` und `make check SRC=amr/scripts/dashboard_bridge.py` | Neuer Fall erst mit erwarteter Fehlerursache, anschließend bestanden. Dateiprüfung ohne neue Befunde. |
| AP02 | `.venv/bin/python -m pytest -q -rs tests/test_cliff_safety_node.py tests/test_nav_cmd_gap.py tests/test_dashboard_deadman.py` | Quellenwahl, Sensorgrenzen und Ausfall der Steuersitzung gemeinsam geprüft |
| AP03 | `.venv/bin/python -m pytest -q tests/test_safety_contract.py tests/test_zeitkette.py tests/test_firmware.py`, `make test-cpp17` und beide PlatformIO-Builds | Grenzvergleiche, Betriebsarten, Taktversatz und Schutzlücken nach [Prüfplan](pruefplan-ap03.md) |
| AP04 | `.venv/bin/python -Bm pytest -q tests/test_validation_outcomes.py` und [isolierter ROS-2-Test](bericht-ap04.md#loopback) | Einzelurteile bis zum Dashboard und Gesamtbericht, historische Messdaten und gesperrter Befehlspfad |
| AP05 | `.venv/bin/python -B scripts/check_traceability.py` und `.venv/bin/python -Bm pytest -q tests/test_traceability.py tests/test_verzahnung.py` | 91 Einzelzeilen, 70 MUSS, 43 Ausbau-IDs, 62 Paketzuordnungen. Gegenproben und externe To-do-Version laut [Bericht](bericht-ap05.md) |
| AP06 | `.venv/bin/python -Bm pytest -q tests/test_can_{measurement,timing,bridge,dbc_check}.py tests/test_firmware.py` | Für die Originalaufnahme `AMR_K2B` auf den lokalen Messordner setzen. [Ergebnisse](bericht-ap06.md) |
| AP07 | `.venv/bin/python -Bm pytest -q tests/test_can_{shadow,bridge,health}.py` | [IT-10 und ROS-2-Diagnose](bericht-ap07.md). Kein Fahrzeugnachweis. |
| AP08 | `.venv/bin/python -Bm pytest -q tests/test_ap08.py` und [lokaler Probelauf](../../validation/AP08/README.md) | K3 und G1 getrennt auswerten, Herkunft und Freigabe prüfen. |
| AP09 | `.venv/bin/python -Bm pytest -q tests/test_ap09.py` und [P-CAN3-Probelauf](../../validation/P-CAN3/README.md) | IT-10, T-11 als Vorschlag, T-14 und T-15 mit künstlichen Daten. |
| AP10 | `make test-cpp FALL=Ap10Mode`, `.venv/bin/python -Bm pytest -q tests/test_ap10.py` und [Dateiprüfung](../../validation/P-CAN3/ap10.md) | Betriebsarten, Prüfstand, Boden und Systemtest getrennt bewerten. |
| AP11 | `.venv/bin/python -Bm pytest -q tests/test_ap11.py` und [Dateiprüfung](../../validation/P-AD2/ap11.md) | K7-V separat inventarisieren. K7 bis K9c mit künstlichen Fällen prüfen. G4 und Z2 offen halten. |
| Python-Prüfmittel und Regression | `make test-python`, bei Bedarf `make coverage-python`, danach `make check` | Ausgelassene Fälle mit Grund. Fehlende Entscheidungszweige durch aussagekräftige Tests ergänzen. |
| DBC und Firmware | `make can-code`, `make test-c17`, `make test-cpp17`, danach `make test-c23`, `make test-cpp20` und bei betroffenen Speicherzugriffen `make asan` | C und C++ je Standard getrennt protokolliert. C17 und C++17 bilden die Basis. Vergleichsläufe ersetzen keinen Zielbuild. |
| Paketabschluss | `make check` und `make test` ohne Filter. Bei Filtern über `FALL` die tatsächlichen Treffer je Testdatei und Sprachmodus prüfen. | Keine unerklärten Ausfälle und kein als Erfolg gezählter Leerlauf. Vor weiteren Läufen benötigte Berichte aus `build/lokal` sichern. |
| Separater Linux- und ROS-2-Nachweis | `make test-linux` nur im vorgesehenen Jazzy-Container für `launch_guard` und `lifecycle_start`. Integration und Zielmessung über die zugehörigen Prüfprogramme. | Alle erforderlichen Fälle auf passender Plattform nachgeholt. Den mit ROS ausgelieferten Python-Stand dokumentieren. |

### Vorlage für einen einzelnen Nachweis

| Feld | Vor der Abnahme einzutragen |
|---|---|
| Zuordnung | AP, Befund, L1-ID, Test-ID, betroffene Funktionen, Prüfer und Datum |
| Stand | Git-Commit und lokale Differenz, Software- und Firmwareversion, Build-Prüfsumme, Plattform und Konfiguration |
| Versuchsaufbau | Eingaben, Vorzustand, Messpunkt, Uhr, Einheit, Auflösung, Anzahl und Grenzen des gültigen Datensatzes |
| Erwartung | Sollwerte, Operatoren, Statistik und erwartetes Verhalten im Fehlerfall vor dem Lauf |
| Ergebnis | Istwerte vor Korrektur, nach Korrektur und nach Überarbeitung, Anzahl bestanden, fehlgeschlagen und übersprungen mit Gründen |
| Beleg | Link zu Testdatei, Rohdaten, Prüfprotokoll und Entscheidung. Status getrennt für lokalen Test, Integration und Zielsystem |
| Rückblick | Was war die Ursache? Welcher Test erkennt den Fehler? Welche Programmierregel wird künftig angewendet? |

**Abschlussprüfung für jeden einzelnen Änderungsschritt**

- [ ] Die Änderung ist auf den beschriebenen Fehler oder die vereinbarte Überarbeitung begrenzt.
- [ ] Grenzfälle, sinnvoller Positivfall und Fehlerreaktion sind belegt. Ein dauerhafter Nullausgang würde den Positivfall verfehlen.
- [ ] Englische Namen, Einheiten, deutsche Kommentare und die zur Sprache passende Dokumentation sind geprüft.
- [ ] Verhalten und öffentliche Schnittstellen blieben beim reinen Überarbeiten gleich. Abweichungen sind als eigene fachliche Änderung behandelt.
- [ ] Jede Pflichtprüfung hat einen nachvollziehbaren Beleg. Fehlende, abgebrochene und unzureichend aufgelöste Messungen bleiben offen.
- [ ] Arbeitsverzeichnis und Diff stimmen mit dem geprüften Stand überein. Vor einem später beauftragten Commit auch die vorgemerkten Dateien einzeln prüfen. Eine Veröffentlichung ist separat zu beauftragen.

**Bei einem Fehlschlag** den betroffenen Übergang offenlassen, Eingabe und Ergebnis sichern und den kleinsten reproduzierbaren Fall isolieren. Nach der Korrektur den Gegenfall und die betroffene Regression wiederholen. Keine Grenzwerte nachträglich an ein Ergebnis anpassen.

## 7. Arbeitsgrundlagen

- [Anforderungsliste L1](../anforderungsliste-L1.md) · [Phasenplan](phasenplan-v2.md) · [Verzahnung](verzahnung-leitbuch-winner.md) · [Jazzy-Migration](arbeitspaket-jazzy-migration.md) · [Hardware und Software](../reference/hardware-software.md)
- [Fahrzeugtechnik, Robotik, Software und Standards](konventionen/Fahrzeugtechnik-Robotik-Software-und-Standards.md) · [Namenskonventionen](konventionen/namenskonventionen_fahrzeugtechnik_robotik.md) · [Kommentarkonventionen](konventionen/kommentar_konventionen_fahrzeugtechnik_robotik.md) · [Python, C und C++ lokal testen und mit Git sichern](konventionen/Python-C-Cpp-lokal-testen-mit-Git.md)

**Stand nach der [Gesamtprüfung](gesamtpruefung-ap00-ap11.md).** AP00 bis AP02, AP03a–c und AP04 bis AP07 sind lokal geprüft. AP03d, OP-13 für den Akku und die Fahrzeugmessungen aus AP08 bis AP11 bleiben offen. Für AP11 fehlen außerdem die drei Referenzszenen und das reale Radar.
