# AP04 · Sollurteile vor der Korrektur

**27.12.2026 · [Arbeitsauftrag B4](arbeitsplan-korrekturen.md#ap04) · [Prüfergebnisse](bericht-ap04.md)**

Die Tabellen legen die erwarteten Ergebnisse unabhängig von den alten Vergleichen fest. Jeder Fall läuft mit synthetischen Eingaben durch die tatsächliche Auswertung. Geprüft werden die vorhandenen Ausgaben bis zum Rückgabecode und dessen Anzeige durch die Dashboard-Bridge. Nur ein vollständiges bestandenes Ergebnis liefert Code 0. Fehler und unvollständige Läufe liefern einen Fehlercode. Unvollständige Daten werden kenntlich gemacht. Ein altes positives Ergebnis darf keinen abgebrochenen Lauf vertreten.

## IT-05 und IT-06 · FA-03

IT-05 benutzt Nav2, die Zielrückmeldung und die Pose im Kartenrahmen `map`. IT-06 fährt eigene Vektoren und bewertet die vier Zielposen nach der Fahrt in `odom`. Die anschließende Drehung ist Diagnose. Jede der vier erwarteten Zielkennungen muss genau einmal in der geplanten Reihenfolge vorliegen. Position und Betrag der kürzesten Gierabweichung sind gemeinsam je Ziel zu prüfen. Die übrigen Zielwerte sind jeweils gültig.

| Eingabe am geprüften Ziel | IT-05 · Nav2 | IT-06 · Vektorfahrt |
|---|---|---|
| 0,029 / 0,030 / 0,031 m bei Gierfehler 0 | PASS / PASS / FAIL | PASS / PASS / FAIL |
| 0,049 / 0,050 / 0,051 rad bei Positionsfehler 0 | PASS / PASS / FAIL | PASS / PASS / FAIL |
| −0,049 / −0,050 / −0,051 rad bei Positionsfehler 0 | PASS / PASS / FAIL | PASS / PASS / FAIL |
| 0,030 m und 0,050 rad gleichzeitig | PASS | PASS |
| 0,040 m und 0,080 rad | FAIL | FAIL |
| Winkelübergang bei ±π mit 0,02 rad Differenz | PASS | PASS |
| Ziel fehlt, ist doppelt oder leerer Lauf | unvollständig | unvollständig |
| NaN, Unendlich oder fehlender Pflichtmesswert | unvollständig | unvollständig |
| Nav2 meldet keinen Zielerfolg trotz kleiner Fehler | kein PASS | entfällt |
| Abbruch vor dem letzten Ziel | unvollständig | unvollständig |

Grenzen einschließlich 0,03 m und 0,05 rad. Messwerte vor der Darstellung beurteilen. P4, Test 4.1, Schritt 3 stammt von `nav_test.py`. Eine Wiederbewertung liefert keinen IT-06- oder CAN-Nachweis für FA-30.

## IT-07 · FA-16

**Entscheidung des Auftraggebers vom 27.12.2026.** Jede erfolgreiche Andockfahrt muss einen absoluten lateralen Versatz unter 2 cm haben. Der größte Betrag entscheidet. Der Mittelwert der Beträge bleibt Diagnose.

Der Nenner ist die vorab festgelegte Zahl der Versuche. Jeder Versuch braucht eine eindeutige Nummer und einen Ausgang. Ein Timeout zählt als Fehlschlag. Nur erfolgreiche Andockvorgänge benötigen einen endlichen Versatz. Fehlende Fahrten oder fehlende Pflichtwerte verhindern ein positives Urteil. Ein Kurzlauf belegt ausschließlich seinen eigenen Umfang. Die automatische Zahl der Fahrten wird nicht erhöht.

| Eingabe | Gesamturteil |
|---|---|
| 7/10 bzw. 8/10 erfolgreich mit jeweils 1 cm, übrige Versuche Timeout | FAIL bzw. PASS |
| 10/10 mit jeweils 1,99 / 2,00 / 2,01 cm | PASS / FAIL / FAIL |
| 10/10 mit jeweils 3 cm | FAIL |
| Abwechselnd +1,99 und −1,99 cm | PASS |
| Abwechselnd +3 und −3 cm | FAIL |
| Neunmal 0,1 cm und einmal −3,18 cm | FAIL trotz kleinem Mittelwert |
| Rohwert 1,999 cm, Anzeige gerundet 2,00 cm | PASS anhand des Rohwerts |
| Fehlender oder nicht endlicher Versatz bei Erfolg, doppelte Nummer, Abbruch | unvollständig |
| Kein Erfolg bei zehn dokumentierten Fehlversuchen | FAIL |

## IT-09 · FA-13

Lokale Arbeitsregel gemäß AP04c und L1. Das ungerundete Maximum muss strikt unter 300 ms liegen. Mittelwert und p95 sind Diagnosewerte. Alle geplanten Befehle brauchen genau eine zugeordnete Antwort auf `/cmd_vel`. Der Totmann und die weiteren Teiltests behalten ihre getrennten Kriterien.

| Eingabe für Test 5.1 | Urteil |
|---|---|
| 100 Antworten mit je 5 ms | PASS |
| 99 × 5 ms und 1 × 400 ms | FAIL |
| Einzelner Grenzwert 299 / 300 / 301 ms | PASS / FAIL / FAIL |
| Jede Antwort 120 ms | PASS, trotz früherer Mittel- und p95-Grenze |
| Eine Antwort fehlt bis Messende | unvollständig, Timeout und fehlende Antwort ausweisen |
| Antwort erst nach dem Empfangsfenster von 500 ms | kein PASS, Timeout und verspätete Antwort ausweisen |
| Doppelte Antwort, Antwort eines früheren Befehls oder fremde Bewegung | kein PASS, keine Gutschrift auf einen anderen Befehl |
| Keine Stichprobe, Verbindungsfehler oder Abbruch | unvollständig |

Jeder Lauf mit 100 Messungen benötigt eine vollständige Zuordnung aller 100 Sollwerte. Zusätzlich den Gesamtstatus mit einem fehlerhaften anderen Teiltest prüfen. Eine Wiederbewertung vorhandener Summenwerte kann die Zuordnung nicht nachholen. NFA-21 erfordert zusätzlich den Lastversuch. OP-12 bleibt als projektweiter Abgleich offen.

## Ergänzungen aus den Gegenproben

- IT-05 bleibt bei zwei von drei gültigen TF-Abfragen unvollständig. Die nächstgrößere darstellbare Zahl oberhalb einer Grenze wird abgelehnt.
- IT-07 mit sieben bisherigen Erfolgen und zwei Fehlschlägen. Bei gültigem Marker und −1,999 cm entscheidet der zehnte Versuch. 59,99 s ergibt PASS. Bei 60,00 und 60,01 s muss der Timeout Vorrang haben.
- Der Sammelbericht muss alle vier Programmurteile abbilden. Bei fehlenden Ergebnissen, alten Summendaten und gekürzten Messreihen bleibt der Nachweis ausstehend. Die eigenständige Ausführung speichert im Ergebnisordner und liefert bei offenen oder verfehlten Kriterien Code 1.
- Der isolierte ROS-Test erwartet 100 zugeordnete Eingaben bei freier Strecke. Bei simulierter Kante dürfen drei gesperrte Testbefehle keine positive Rückmeldung erhalten.
