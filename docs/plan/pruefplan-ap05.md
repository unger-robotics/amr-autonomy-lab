# AP05 · Sollwerte für die Prüfung der Projektunterlagen

**27.12.2026 · [Arbeitsauftrag B5 und B8](arbeitsplan-korrekturen.md#ap05)**

## Vor dem Abgleich

| Quelle oder Gegenprobe | Erwartung |
|---|---|
| Git `86cebc8`, L1 1.15 und Phasenplan 2.8 | 91 eindeutige Anforderungen, 70 MUSS, 43 mit Ausbaupaketen. In § 6.2 fehlen 16 verschiedene Ausbau-IDs, davon zehn MUSS. Gruppierte Zeilen und die reservierte FA-28 dürfen die Differenz nicht verfälschen. |
| Lokaler Eingang nach AP03 und AP04 | 37 erfüllt, darunter 31 MUSS. 39 vom 26.12. und 41 vom 27.12. sind frühere Stände. Urteile aus AP01–04 gegen die Belege prüfen. |
| Projektgrenze gemäß Auftraggeber | Autonomes Fahren im Raum nach Winner (2025) als Schwerpunkt. KLT als Szenario, Dockingstation nur zur Untersuchung des Andockens, keine Ladefunktion. Keine zusätzliche Transportabnahme für Z1 oder Z2. |

## Nach dem Abgleich

| Prüfung | Abnahmebedingung |
|---|---|
| Inventar | §§ 4–7 und 8.2 einmal je ID. Keine neuen IDs. Alle 70 MUSS mit Prüfverfahren, Verantwortungsbereich und Beleg oder konkreter offener Abnahme. |
| Ausbau | Genau die 43 Ausbau-IDs aus L1, einmal je ID. Sämtliche Paket- und Testzuordnungen, Projektfragen und Abschlüsse stimmen überein. FA-28 und IT-17 bleiben reserviert. |
| Testverzeichnis | 21 + 12 + 5 = 38 Testfälle. Registrierte Programme separat am Quelltext von `setup.py` zählen. Hilfsmittel und Inspektion erkennbar. |
| Status | Summen aus Einzelzeilen reproduzierbar. Lokale Softwareprüfung, Flashstand und historische Messung getrennt. Keine neuen Freigaben. |
| Fehlerproben nur im Speicher | Eine ganze ID, nur ein zweites Paket, ein Test, ein Beleg oder eine Version fehlt bzw. ist falsch. Eine doppelte ID, ein falscher Zähler und eine reservierte Kennung müssen ebenfalls auffallen. |
| Abschluss | Statische Prüfungen, Python, C und C++ sowie Linux/ROS und strenger Dokumentationsbau. Verweise und lokale To-do-Datei separat prüfen. AP06 bleibt unverändert. |

[Ergebnisse und Gegenproben im Prüfbericht](bericht-ap05.md)
