# P-CAN3 · Sollwerte im CAN-Schattenbetrieb prüfen

**AP09 · Lokaler Prüfablauf ohne Roboter**

[Arbeitsauftrag](../../docs/plan/arbeitsplan-korrekturen.md#ap09) · [Prüfplan](../../docs/plan/pruefplan-ap09.md) · [Leeres Protokoll](pruefprotokoll.md) · [Ergebnisse](../../docs/plan/bericht-ap09.md)

Für den getrennten Prüfablauf von K5 und K6 siehe [AP10](ap10.md) und [Prüfprotokoll AP10](pruefprotokoll-ap10.md). Die AP09-Dateien beschreiben ausschließlich den Schattenbetrieb.

Im geplanten Modus `CAN_SHADOW` steuert ausschließlich die serielle micro-ROS-Referenz. Der Fahrkern soll parallel den CAN-Befehl auswerten. Die letzte dokumentierte Drive-Firmware 4.3.0 kennt diesen Modus noch nicht. Dieses Werkzeug liest Dateien. Es startet keine Knoten und sendet weder ROS- noch CAN-Nachrichten.

## 1. Probelauf auf dem Mac

Im Stammverzeichnis des Repositorys mit der Projektumgebung ausführen. Für jeden Lauf ein neues Verzeichnis verwenden.

```sh
work_dir="$(mktemp -d)"
.venv/bin/python -Bm pytest -q tests/test_ap09.py
.venv/bin/python -B scripts/ap09.py demo "$work_dir/demo.json" > "$work_dir/bericht.md"
cat "$work_dir/bericht.md"
digest="$(shasum -a 256 "$work_dir/demo.json" | cut -d' ' -f1)"
.venv/bin/python -B scripts/ap09.py check "$work_dir/demo.json" --sha256 "$digest" --json
.venv/bin/python -B scripts/ap09.py init "$work_dir/leer.json"
```

Der folgende Negativtest muss mit Rückgabewert 2 enden. Das leere Formular darf keine Messung bestätigen.

```sh
.venv/bin/python -B scripts/ap09.py check "$work_dir/leer.json"
```

`demo` schreibt einen vollständigen künstlichen Beispieldatensatz. `init` legt nur die Grundstruktur für einen späteren Export an. Beide verweigern das Überschreiben. `check` liest den Export und gibt standardmäßig Markdown aus. Die Option `--sha256` vergleicht die Dateibytes mit einem separat gesicherten Wert. Der Vergleich im Beispiel demonstriert die Bedienung. Er bestätigt keine Herkunft.

| Code | Aussage beim Prüfen |
|---|---|
| 0 · PASS | Die lokalen Regeln sind erfüllt. Auch bei einer Aufzeichnung bleiben IT-18, G2 und Fahrfreigabe offen. |
| 1 · FAIL | Mindestens ein auswertbarer Versuch verletzt ein Kriterium. Einzelbefunde auf weitere Datenlücken prüfen. |
| 2 · INCOMPLETE | Eine Zuordnung, ein notwendiger Marker oder die Integrität der Daten fehlt. Auch ungültige Aufrufe und Dateifehler liefern 2. |

## 2. Aufbau und Messpunkte für später

**Vor dem Fahrzeugversuch** K3 abschließen, G1 bestehen und IT-18 am Zielsystem belegen. Erst dann den Messaufbau und die Instrumentierung gesondert freigeben. Die [AP08-Unterlagen](../AP08/README.md) halten die Eingangsnachweise getrennt.

- [Verbauter Stand](../../docs/reference/hardware-software.md) mit Raspberry Pi 5, SBC-CAN01 (MCP2515 über SPI, `mcp251x`, `can0`, 1 Mbit/s), zwei XIAO ESP32-S3 mit TWAI und SN65HVD230. Der MCP2515 bleibt nach D-01 erhalten.
- XIAO #1 ist der Fahrkern mit Cytron MDD3A und zwei JGA25-370. XIAO #2 erfasst unter anderem die INA260-Messwerte. Ausgangsstand 4.3.0/3.4.1. Die ältere K2b-Messung mit 3.3.0 belegt keinen Schattenbetrieb.
- Quelle je Lauf protokollieren. Beim Labornetzteil mit abgeklemmtem Akku Leitungslänge und Spannung am Fahrzeug berücksichtigen. Bei Akkuwechsel neuer Lauf. Strom und Spannung mit Vorzeichen sichern. Die Ladezustandsanzeige ist eine Schätzung. OP-13 für den Akku bleibt ohne BMS offen und hindert die lokale Vorbereitung nicht. Kabelgebundene Fahrversuche erfordern die Freigabe für J5.
- Nach der Sicherheitslogik am Pi den gemeinsamen Quellzyklus **vor** der Aufteilung markieren. Empfang beider Wege und Quellenwahl am Fahrkern unabhängig erfassen. Den Berechnungsabschluss des Schattenpfads getrennt markieren. Eine Änderung am Ausgang der Quellenwahl, an PWM oder Radbewegung durch den Schattenpfad sperrt G2.
- Für Buszeit und Laufzeit externe Busbeobachtung bzw. belegten Uhrenabgleich verwenden. Pi-Sendeaufruf, SPI-Treiberzeit und Empfang auf dem Bus sind unterschiedliche Messpunkte. Uhrversatz, Drift, Auflösung und Unsicherheit festhalten. Überlappt die Unsicherheit eine Grenze, bleibt der Nachweis offen.

## 3. Versuchsfolge und Regeln

1. **IT-10** prüft eine vollständige serielle Referenz und die CAN-Empfänge derselben Solltakte. Positive und negative Werte beider Größen vorsehen. Nach [L1 § 12](../../docs/anforderungsliste-L1.md) die Vorgaben in m/s und rad/s mit 1000 skalieren und Richtung null abschneiden. Für beide Komponenten höchstens eine Stufe Abweichung. Ein Takt zählt nur dann als exakt, wenn beide Stufen passen und der Versatz höchstens 60 ms beträgt. Mindestens 99,9 % aller Solltakte exakt, Verlust unter 0,1 %. Bei 1 000 Takten ist eine Stufenabweichung zulässig, ein fehlender Takt verfehlt bereits die Verlustgrenze.
2. **IT-10 Zeit** wertet je Paar den Betrag der Empfangsdifferenz einschließlich verspäteter Paare aus. Median ≤ 25 ms und p95 ≤ 60 ms mit aufgerundetem Rang. Mindestens 20 Paare wie in AP07. Den geplanten Umfang vorab festhalten. Ein zu später Wert erhält keine Gutschrift in der Exaktquote.
3. **T-11 als Vorschlag für G2** prüft den 8-Byte-Rahmen bei wechselndem Eingang, gehaltenem Sollwert und Eingangspause. Frequenz 50 Hz ± 10 %. Die lokale Gegenprobe verlangt für jeden vollständigen Abstand 18 182 bis 22 222 µs sowie abgedeckte Fensterränder. p95 von der Ausgabe am Pi bis zur Schattenberechnung ≤ 40 ms. Diese Vorprüfung endet vor der Motoransteuerung.
4. **T-14** vergleicht 100 einzeln identifizierte Fehler mit 100 gültigen Kontrollen aus demselben jeweiligen Vorzustand. Nur die Prüfsumme ändern, den Zähler mit gültiger CRC springen lassen oder den gesamten Vorgänger wiederholen. Alle drei Arten müssen vorkommen. 100/100 erkannt und verworfen, alle Kontrollen angenommen. Quellenwahl und serielle Sollwerte bleiben unverändert. Während einer belegten fünfsekündigen Blockade der Dashboard-Bridge muss das Gateway weiter lückenlos Zähler und CRC erzeugen. Übergang 15 auf 0 gültig. Kein Watchdog-Ereignis.
5. **T-15 am Gateway** beginnt vor dem ersten Befehl mit null. Unregelmäßige gültige, von null verschiedene Vorgaben halten. Ungültige Eingänge erneuern die Frist nicht. Ab 300 ms seit dem letzten gültigen Empfang am Gateway beim nächsten Abtasten zyklisch null senden. Erste Ersatznull auf dem Bus spätestens 350 ms nach dem Versand des letzten gültigen Befehls auf `/cmd_vel`. Frischer gültiger Eingang ersetzt die Null ohne Gateway-Verriegelung.
6. **T-15 am Fahrkern** prüft getrennte Ausfälle bei jeweils frischer anderer Quelle. Fehlender CAN-Befehl ab 300 ms bewirkt nur eine Diagnose. Ausfall der seriellen Quelle sperrt ab 500 ms. Ein Entriegelungsversuch bei bestehender Ursache und die bloße Rückkehr frischer Daten dürfen die Sperre nicht lösen. Erst nach Wegfall der Ursache explizit entriegeln.

Die Vorzeichenwechsel, die Einzelabstände und die exakten Grenzpaare bei 299 999/300 000 und 499 999/500 000 µs sind lokale Prüfvorgaben. Beim realen 10-ms-Grundtakt den ersten fälligen Prüftakt beobachten und die tatsächliche Auflösung ausweisen. Keine Mikrosekundenwerte interpolieren. Ohne passende Marker bleibt die automatische Prüfung unvollständig. Die Beurteilung einer realen Stellwirkung braucht unabhängig aufgezeichnete Ausgangsdaten.

**T-11 und getrennte Reihen.** `T-11 Takt` prüft die Busspur. `Berechnung separat` berichtet das p95 der Vergleichsreihe ohne Taktbezug. Erst `T-11 Latenz` verbindet beide Prüfungen. Bei unterschiedlichen Läufen, fehlenden Schlüsseln oder abweichenden Fenstern bleibt dieses gemeinsame Urteil INCOMPLETE. Dasselbe gilt für eine auf 10 Hz gestreckte Vergleichsreihe, selbst wenn deren p95 bei 12 ms liegt. Die Einzelbefunde bleiben erhalten. [Gegenprobe 3](../../docs/plan/gesamtpruefung-ap00-ap11.md#schritt-3)

## 4. Datenvertrag des lokalen Auswerters

Das vollständige Beispiel erzeugt [ap09_demo.py](../../scripts/ap09_demo.py). Der [Dateileser](../../scripts/ap09.py) prüft den Kopf, [ap09_shadow.py](../../scripts/ap09_shadow.py) die vier Teilversuche. Für spätere Aufzeichnungen die Rohdaten unverändert sichern, den Export getrennt erzeugen und seine Zuordnung zum Rohbeleg prüfen. Eine automatische Konvertierung von Fahrzeuglogs ist noch offen.

| JSON-Bereich | Bedeutung |
|---|---|
| Kopf | `mode` ist `synthetic` oder `recording`. `run_id`, `boot_id`, `clock_id` und `evidence` bezeichnen Lauf, Start, Zeitbasis und Rohbeleg. Die Vorlage enthält Hardware, Einheiten, `CAN_SHADOW`, `frame_id` 1024 und SHA-256 der [DBC](../../hardware/can-bus/amr_vehicle.dbc). |
| `comparison` und `stream` | Jeweils `run_id`, `boot_id`, `clock_id`, `start_us` und `duration_us`. Der Kopf der Datei bezeichnet die Vergleichsreihe. Zeitmarken je Teilversuch relativ zu seinem Start in der angegebenen Uhr. |
| `comparison` | `expected` legt die Sollzahl fest. `reference` und `frames` führen je Zeile die drei Kennungen plus `source_cycle` ab 0, `issued_us` und je Pfad `received_us`. Keine Zuordnung über nächste Zeit oder 4-Bit-Zähler allein. |
| `comparison.reference` | `velocity_x_mps`, `yaw_rate_radps`, `enable`, `limit_percent`, dazu `selected_source` und beobachtete `selected_velocity_x_mps`, `selected_yaw_rate_radps`. Die Gierrate ist kein Lenkwinkel. |
| `comparison.frames` | `payload` als 16 Hexziffern in Busreihenfolge, `calculated_us` und `endpoint` gleich `shadow_calculated`. |
| `stream` | `duration_us`, `block_start_us`, `block_end_us` mit exklusivem Ende und `bridge_blocked`. `inputs` enthalten `issued_us`, `received_us`, `valid` und bei gültigem Eingang beide Sollwerte. `frames` enthalten je Rahmen die drei Kennungen, `source_cycle`, `issued_us`, `sample_us`, `bus_us`, `payload`, `producer`, `watchdog` und `gateway_latched`. |
| `faults` | `trial` 1 bis 100, `fault` aus `crc`, `jump`, `repeat`, dazu `previous`, `control`, `injected` als Hextext. `detected`, `accepted`, `control_detected`, `control_accepted`, `failsafe` und die serielle Vorgabe mit beobachteter Quellenwahl erfassen. |
| `timeouts` | Neun geordnete `phase`-Werte gemäß `TIMEOUT_PHASES`. Jeweils `observed_us`, `last_can_us`, `last_serial_us`, `can_missing`, `failsafe`, `confirmed_unlock` und `selected_source`. Die Bestätigung markiert den Entriegelungsversuch, auch bei zurückgewiesenem Antrag. |

**Gemeinsame T-11-Reihe.** Im gleichen halboffenen Zeitfenster alle Sollzyklen genau einmal belegen. Für jeden Busrahmen müssen der Quellzyklus, die Pi-Ausgabezeit und die acht Nutzdatenbytes zur Vergleichsreihe passen. Die Buszeit liegt zwischen Pi-Ausgabe und CAN-Empfang am Fahrkern. Sowohl die Pi-Ausgaben als auch die Busrahmen müssen den Takt einschließlich der Fensterränder einhalten. Nachlaufende Antwortzeiten vollständig auswerten. Im Beispiel gehören 300 Rahmen und 300 Berechnungen zu denselben sechs Sekunden.

Jeder Teilversuch hat einen dokumentierten Zeitursprung. Zeiten sind nichtnegative ganze Mikrosekunden. Beobachtungen aus unterschiedlichen Uhren vor dem Export auf dieselbe Zeitachse beziehen. Wahrheitswerte als JSON-Booleans eintragen. Prüfergebnisse, Herkunft und Freigabe im [Protokoll](pruefprotokoll.md) getrennt beurteilen.
