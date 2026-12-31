# AMR in FreeCAD

**Testmodell f695f17b** mit einer langen Kaufplatte und zwei gekuerzten Platten. Der Abgleich mit den realen Abmessungen steht noch aus. Blatt 2 enthaelt die Messliste. Die Spalte „gemessen“ bleibt bis zur Messung leer.

[Simulation starten](https://www.messlabor.cloud/amr-simulation.html) · [Film ansehen](https://www.messlabor.cloud/assets/amr-fahrt.mp4) · [Alle drei A3-Blaetter](ableitung/zeichnung/AMR_Zeichnung_A3.pdf)

![Aufbau und Fahrt des AMR in Blender](../../media/konstruktion/amr-fahrt.gif)

## Modell und Dateien

| Datei | Inhalt |
|---|---|
| [AMR.FCStd](AMR.FCStd) | Einzige Geometriequelle mit der Tabelle **Parameter**, 17 voll bestimmten Skizzen und 78 Volumenkoerpern |
| [Blatt 1](ableitung/zeichnung/AMR_Blatt1_Zusammenbau.svg) | Zusammenbau und Aussenmasse |
| [Blatt 2](ableitung/zeichnung/AMR_Blatt2_Grundplatte.svg) | Grundplatte, Lochbild und Messliste |
| [Blatt 3](ableitung/zeichnung/AMR_Blatt3_Zuschnitt.svg) | Mittlere und obere Platte mit gemeinsamer Schnittkante |
| [Blender-Szene](ableitung/blender/AMR_Animation.blend) | Montage und Fahrt in 240 Bildern bei 24 Bildern pro Sekunde. Die Radbeschleunigung ist im Film auf den 2,2-fachen Modellwert begrenzt. |
| [Geometrieexport](ableitung/geometrie.json) | Koerper, Dreiecke, Drehpunkte und Modellparameter in Millimetern |
| [Offline-Simulation herunterladen](https://raw.githubusercontent.com/unger-robotics/amr-autonomy-lab/main/hardware/konstruktion/AMR-FreeCAD/simulation/AMR_Offline.html) | Die [HTML-Datei](simulation/AMR_Offline.html) speichern und im Browser mit WebGL 2 oeffnen. Die Bibliotheken und das Modell sind eingebettet. |

## Welche Masse sind bekannt?

Der Haendler nennt fuer die ungekuerzte Aluminiumplatte **228 × 148 × 2 mm** und **133,3 g**. Bei einer angenommenen Dichte von 2700 kg/m³ ergibt das CAD-Volumen rechnerisch 138,64 g. Die Abweichung von 5,34 g ist offen. Die genaue Legierung ist unbekannt.

Aus der Haendlerzeichnung wurden 38 runde Oeffnungen, 65 Schlitze einschliesslich sechs T-Formen und sechs Fenster abgeleitet. Die 109 Durchbrueche sind ohne Gewinde modelliert. Radien, Fasen, Durchmesser und Positionen sind aus den Abbildungen geschaetzt. Das Ende mit dem asymmetrischen Fenster zeigt im Modell nach vorn.

Die Grundplatte reicht in Fahrtrichtung von x = −60 bis +168 mm. Fuer die beiden oberen Platten wird das Heck des Rohlings beibehalten, vorn wird gekuerzt. Die vorlaeufige Laenge von 109 mm ergibt sich aus 52 mm hinter und 57 mm vor der Achse. Die Mittelplatte uebernimmt das Lochbild der Grundplatte. Die Oberplatte ist eine Verknuepfung zur Mittelplatte.

## Wo spaetere Messwerte hingehoeren

| Zelle in Parameter | Alias | Wert der Testkopie | Bedeutung |
|---|---|---:|---|
| B114 | kauf_l | 228 | Gesamtlaenge der ungekuerzten Platte |
| B15 | grund_hinten | 60 | Abstand der Antriebsachse zur geraden Hinterkante |
| B14 | grund_vorn | 168 | Formel aus B114 minus B15, bitte erhalten |
| B16 | grund_b | 148 | Breite aller drei Platten |
| B17 | grund_t | 2 | Blechdicke aller drei Platten, B38 folgt per Formel |
| B36 | ober_vorn | 57 | Vorderkante des Zuschnitts vor der Achse |
| B37 | ober_hinten | 52 | Hinterkante des Zuschnitts hinter der Achse |
| B19 bis B22 | fase_v_x bis fase_h_y | 30 / 42,85 / 14 / 20 | Schraegen bis zu den gedachten Schnittpunkten der Geraden |
| B115 | kauf_r | 10 | Gemeinsamer Radius an den acht Uebergaengen |

Die oberen Platten haben die Laenge B36 + B37. Bei gemessener Zuschnittlaenge und bekanntem B37 ergibt sich B36 aus Laenge minus B37.
Die Koordinate **S** der Loecher und Schlitze beginnt an der hinteren Plattenkante. **Y** zaehlt ab der Laengsmitte, positiv nach links in Fahrtrichtung.
Der Fahrzeugursprung bleibt am Boden unter der Antriebsachse. **x** zeigt nach vorn, **z** nach oben.
Das Lochbild liegt in den bisherigen Plattenparametern und in den Abschnitten ab Zeile 113. Die Farbgebung unterscheidet Haendlerangaben in Gruen, Schaetzwerte in Orange und neu abgeleitete Werte in Grau. Spalte C nennt die Herkunft.

## Befestigungen und FEM

Im [Vergleich der Montagepunkte](Montagevergleich.svg) sind die alten Schraubpositionen auf die aktuelle CAD-Kontur gelegt.
Geprueft wurde der gesamte fruehere Lochquerschnitt von 3,2 mm Durchmesser, einschliesslich des Abstands zur naechstgelegenen Kante.
Die beiden kurzen Platten zaehlen als eine Kontur. Die [Einzelwerte](pruefung/Montagepunkte.csv) enthalten die Mittelpunkte und Randabstaende.

| Fruehere Position | Freier Querschnitt |
|---|---:|
| Motorhalter | 0 von 8 |
| Kugelrolle | 0 von 2 |
| Distanzbolzen, beide Konturen | 0 von 8 |
| Ultraschallhalter | 0 von 2 |
| Kamerafuss | 1 von 4 |
| LiDAR-Halter | 2 von 4 |

Die Position des Ultraschallhalters lag im alten Modell bei x = 171 mm. Die neue Vorderkante liegt vorlaeufig bei x = 168 mm.
Auch ein vollstaendig freier Querschnitt in einem grossen Fenster belegt keine verschraubbare Stelle.
Die Pruefung vergleicht zwei Modellstaende. Eigene Bohrungen, abweichende Halter und reale Befestigungen am AMR koennen die Situation aendern.

Die Testkopie enthaelt keine alten FEM-Netze, Lastflaechen oder Ergebnisse. Die bisherigen Einspannungen und die Kraftuebertragung passen nicht zum neuen Lochbild.
Die Tabelle „Auswertung“ enthaelt weiter die ueberschlaegige Lastrechnung mit Annahmen des Ausgangsmodells.
Eine neue FEM erfordert die tatsaechlichen Befestigungen von Motorhaltern, Kugelrolle, Bolzen und Anbauteilen. Die Legierung und Festigkeit sind unbestaetigt.
Fuer diese Platte liegt kein belastbarer Sicherheitsfaktor vor. Keine Freigabe zur Fertigung oder zum Betrieb.

## Nach einer Massenaenderung

1. Den Ordner in ein separates Verzeichnis unter `test/` kopieren. In der Kopie ausschliesslich die Eingabewerte in Spalte B der Tabelle **Parameter** aendern. Die Formeln beibehalten.
2. In FreeCAD [AMR_neu_berechnen](scripts/AMR_neu_berechnen.FCMacro) ausfuehren, die Meldungen pruefen, speichern und schliessen. Unter FreeCAD 26.3 reicht einfaches Aktualisieren nach dem Oeffnen manchmal nicht aus.
3. Im Ordner der Kopie erst die Geometrie pruefen, dann alle lokalen Ableitungen erzeugen.

```sh
MODELL="$PWD/AMR.FCStd" sh scripts/fc.sh "$PWD/scripts/90_pruefen.py"
sh scripts/alles_neu.sh
```

Der Lauf setzt FreeCAD mit TechDraw, Python ab 3.10 mit pypdf, pdfunite, Blender und ffmpeg voraus. Unter Linux benoetigt er ausserdem xvfb-run. Die Programme koennen ueber FREECAD, PYTHON, PDF_PYTHON und BLENDER vorgegeben werden. Die Ausgabe des Films liegt unter `ableitung/blender/AMR_Film.mp4`.

Zeichnungen, Geometrieexport, Blender-Szene, Film und Offline-Simulation werden neu erzeugt. Eine neue FEM braucht zunaechst gepruefte Lasten und Einspannungen. Montagevergleich, Pruefprotokolle, Vorschau und die oeffentliche Website muessen getrennt aktualisiert werden.

## Pruefstand f695f17b

- FreeCAD 26.3.0 meldete 378 gueltige Objekte und keine Ueberschneidung ueber 1 mm³. [Alle 32 Zeichnungsmasse](pruefung/Zeichnung.json) stimmen innerhalb von 0,05 mm mit den Formeln ueberein. Die reale Masshaltigkeit ist noch zu pruefen.
- Der [Aenderungstest](pruefung/Abhaengigkeiten.json) zeigt die Wirkung von Heckabstand, Schlitzlaenge und Schnittlage an Kopien. Beim wiederholten Export blieben alle Eckpunkte gleich. Zwei Dreiecke teilen eine ebene Flaeche entlang der jeweils anderen Diagonale.
- In Blender 5.3.1 wurden alle 78 Bauteile mit dem Export verglichen. [Sechs Fahrfaelle](test/simulation.cjs) lassen sich mit Node.js und Playwright ueber `node test/simulation.cjs` testen. Der Test verwendet die Offline-Datei und bricht externe Anfragen ab.
- Die Simulation beschreibt die Kinematik ohne Schlupf auf ebener Strecke. Sie sendet keine Befehle an das Fahrzeug. Der Vergleichskreis von 150 mm und der Modellradius von rund 259 mm sind keine Freigabe fuer Fahrversuche.

Die verwendeten Three.js-Dateien stehen unter der [MIT-Lizenz](scripts/three-0.186.0/LICENSE).

## Maßquellen und Rechte

Das Projekt modelliert die Baugruppe parametrisch nach Maßangaben und einer Händlerzeichnung. Die Annahmen zur Platte (228 × 148 × 2 mm, 109 Öffnungen) sind am realen Teil zu prüfen. Die Zeichnung selbst ist von der Freigabe ausgenommen. Skripte stehen unter MIT. Eigene Geometrie, Zeichnungsausgaben, `AMR_Animation.blend`, GIF und der separat exportierte Film sind unter CC BY 4.0 nutzbar. Bisherige MIT-Rechte bleiben erhalten. Die Websimulation enthält [Three.js 0.186.0 unter MIT](scripts/three-0.186.0/LICENSE).
