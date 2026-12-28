# AP08 · Sollurteile vor der lokalen Prüfung

**28.12.2026 · [Arbeitsauftrag](arbeitsplan-korrekturen.md#ap08) · Vorbereitung ohne Roboter**

Wir prüfen die Messwerkzeuge für das autonome Fahren im Raum nach Winner (2024). Die Tests betreffen die zuverlässige Übertragung von Messwerten, den Vorrang bei der Befehlsauswahl und die rechtzeitige Reaktion auf eine Kante. Die KLT-Aufgabe veranschaulicht eine mögliche Anwendung. Die Station ohne Ladefunktion dient nur der Andockuntersuchung.

## Festgelegte Gegenproben

| Prüfpunkt | Positivfall | Gegenprobe und erwartetes Urteil |
|---|---|---|
| Herkunft | Je Lauf frischer Ordner. Git-Stand, lokale Differenz, DBC, Messwerkzeuge, Firmware, Image, Controller, Bitzeit, Aufbau, Zeitbasis und Rohdaten sind nachvollziehbar. | Fehlende oder nachträglich veränderte Belege verhindern PASS. Altberichte und Demos schließen kein Gate. |
| BA-04, OP-11, T-05 | 600 s Bodenkontakt, Stillstand bestätigt, durchgehend `false` und unabhängige Radodometrie null. Separat Wechsel ohne Kontakt und Rückkehr. | Fehlalarm, Bewegung oder Bewegungsvorgabe ergeben FAIL. Fehlende, veraltete oder lückenhafte Messung ergibt INCOMPLETE. 0 Fehlalarme getrennt melden. |
| SIA-01, T-07 | Gültige Bewegungsvorgabe vor der Kante, erster Nullbefehl nach Empfang von `/cliff` unter 50 ms auf gemeinsamer Pi-Uhr. | 50 ms verfehlen die Grenze. Eine permanente Null oder eine fehlende Antwort belegt keinen Stopp. Kein Bremswegnachweis. |
| SIA-03, IT-08 | Ende des ersten positiven 0x120 bis Sperrentscheidung beider Antriebe ohne ROS unter 20 ms. Beide PWM-Ausgänge getrennt auf demselben Analysator erfassen. | 20 ms verfehlen die Grenze. Sammelwert für PWM, fehlende Seite, Endpunkt 0x220, grobe Auflösung oder Unsicherheitsband über der Grenze bleiben offen. |
| IT-10, SA-15, SIA-18 | Getrennte Spuren mit Quellschlüssel nach AP07. Diagnose mindestens 1 Hz über alle zwölf IDs. Ausfälle und Wiederkehr beider ECUs getrennt und gemeinsam. | Fehlender Pflichtwert, unbestätigte Frist oder fehlender Buszustand bleiben offen. Ausbleibende Meldung bei vollständigem Ausfallversuch ergibt FAIL. |
| IT-18, SIA-15 | Nur `cliff_safety_node` auf `/cmd_vel`. Beide Reihenfolgen prüfen. 100 belegte manuelle Entscheidungen oder belegte Nav2-Unterdrückungen mit Stopp. | Fehlende Reaktion ohne lückenlosen Beleg, unklare Zeitfolge oder nur 99 Fälle ergeben INCOMPLETE. Eine falsche Ausgabe oder ein weiterer Publisher ergibt FAIL. |
| T-10, NFA-19 | A1 und A2 getrennt je 600 s und fünf 120-s-Fenster nach AP06. Unabhängige Vorprobe vor beiden Profilen. SOF-Abstand beim Senderwechsel plus U je Profil höchstens so groß wie danach vereinbart. | 14/15 000 Verluste bestehen G1, 15/15 000 fallen durch. Fehlende ID, Zählerzuwachs oder Wiederverwendung desselben Laufs verhindern PASS. |
| IT-09, NFA-21 | Durchgehende kombinierte Last für 600 s. OP-12 vom 28.12.2026 verlangt das Maximum aller 100 eindeutig zugeordneten Latenzen unter 300 ms, mindestens 5 Hz Heartbeat, keine Lücke über 500 ms, Totmann jeweils unter 500 ms. | Ein einziger Befehl ab 300 ms oder 500 ms Totmann ergibt FAIL. Unsicherheitsband bis zur Latenzgrenze bleibt offen. 500 ms Heartbeat-Lücke zulässig, 500 001 µs zu lang. Fremde Sitzung verlängert keine Frist. |
| Servo und Last | 6 000 Aufträge bei 10 Hz mit eigener Empfangsspur aus `servo_cmd_callback` am zweiten XIAO. | Fehlender Empfang, Duplikat, nur ROS-Topic, zeitlich versetzte Lastkomponenten oder falsche Messdauer verhindern PASS. |
| Energieversorgung | INA260 über `/battery` mit Stromvorzeichen und Spannung. Bei Betrieb mit langen Kabeln Spannungsdifferenz aus zeitgleichen Messpaaren. | Getrennte Extrema, vertauschte Zeiten und leere Spuren liefern keinen gültigen Messwert. Die Dashboard-Schätzung ist kein Zellschutznachweis. |
| Trennung | G1 enthält T-10 und IT-09 unter Volllast. K3 hat einen eigenen Befund. | Ein K3-Fehler verändert die G1-Messwerte nicht und umgekehrt. D-01 und fachliche Abnahme werden nie automatisch entschieden. |

**Offene Festlegungen.** Vor der Hauptmessung anhand der unabhängigen Vorprobe `overlap_us` begründen. 500 µs gehören zur Demo. Für SIA-18 bleiben drei Sekunden ein Vorschlag. `deadline_us` bleibt bis zur Entscheidung leer. Eine ausgetauschte Binärdatei, fehlende Flashbelege oder unterschiedliche Pi- und Mac-Stände lassen den Versionsnachweis offen.

Zeitgrenzen werden in ganzen Mikrosekunden vor einer Anzeige-Rundung geprüft. Für die direkte Sperre gilt die [Unsicherheitsregel aus AP03](pruefplan-ap03.md). Die Probedaten, die Stichprobengröße und die vorläufige Frist aus AP07 sind keine neuen Fahrzeuganforderungen.

[Prüfprotokoll und Ablauf](../../validation/AP08/README.md) · [Lokaler Ergebnisbericht](bericht-ap08.md)
