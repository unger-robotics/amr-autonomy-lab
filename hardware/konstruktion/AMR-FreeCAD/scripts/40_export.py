"""Gibt die Geometrie des Modells fuer Blender und Three.js aus (eine Datei fuer beide).

Jeder Koerper wird trianguliert und einer beweglichen Gruppe zugeordnet. Die Punkte
liegen relativ zum Drehpunkt der Gruppe, alle Laengen in mm im Fahrzeug-KS (REP-103).
Aufruf: MODELL=AMR.FCStd AUS=ableitung/geometrie.json sh fc.sh 40_export.py
"""

import json
import os
import sys
import traceback

import FreeCAD as App

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from amr_lib import log, masse, neu_rechnen, sammeln, stand  # noqa: E402


def gruppen(doc):
    p, a = doc.Parameter, doc.Auswertung
    r = p.rad_d.Value / 2
    return {
        "fahrgestell": [0, 0, 0],
        "rad_links": [0, p.spur.Value / 2, r],
        "rad_rechts": [0, -p.spur.Value / 2, r],
        "kamerakopf": [p.schwenk_x.Value, p.kamera_y.Value, 0],
        "lidar_rotor": [p.lidar_x.Value, 0, p.lidar_z.Value],
        "kugel": [a.x_kugel.Value, 0, p.kugel_d.Value / 2],
    }


def zuordnung(name, wurzel):
    if name in ("Reifen", "Felge"):
        return "rad_links"
    if name in ("Reifen_rechts", "Felge_rechts"):
        return "rad_rechts"
    if wurzel == "Kamerakopf":
        return "kamerakopf"
    if name in ("RotorUnten", "RotorOben"):
        return "lidar_rotor"
    if name == "Kugel":
        return "kugel"
    return "fahrgestell"


def main():
    doc = App.openDocument(os.path.abspath(os.environ["MODELL"]))
    neu_rechnen(doc)
    gr = gruppen(doc)
    teile, n = [], 0
    for name, (s, q, wurzel) in sammeln(doc).items():
        g = zuordnung(name, wurzel)
        m = App.Vector(*gr[g])
        if g == "kamerakopf":  # Netz immer bei Schwenkwinkel 0 ablegen
            d = App.Placement(
                m, App.Rotation(App.Vector(0, 0, 1), -doc.Parameter.kamera_pan.Value)
            ) * App.Placement(-m, App.Rotation())
            s.Placement = d * s.Placement
        pkt, drei = s.tessellate(0.12)
        c = (
            q.ViewObject.ShapeColor[:3]
            if hasattr(q, "ViewObject") and q.ViewObject
            else (0.5, 0.5, 0.5)
        )
        teile.append(
            {
                "name": name,
                "gruppe": g,
                "farbe": [round(x, 3) for x in c],
                "v": [round(x, 3) for v in pkt for x in (v - m)],
                "i": [k for t in drei for k in t],
            }
        )
        n += len(drei)
    aus = {
        "quelle": os.path.basename(doc.FileName),
        "stand": stand(doc),
        "einheit": "mm",
        "drehpunkte": gr,
        "masse": masse(doc),
        "auswertung": {
            k: round(float(getattr(doc.Auswertung.get(k), "Value", doc.Auswertung.get(k))), 4)
            for k in ("x_sp", "radius_huelle", "laenge_ges", "breite_ges", "x_kugel")
        },
        "teile": teile,
    }
    ziel = os.path.abspath(os.environ["AUS"])
    os.makedirs(os.path.dirname(ziel), exist_ok=True)
    with open(ziel, "w") as stream:
        json.dump(aus, stream, separators=(",", ":"))
    log(
        f"{len(teile)} Koerper, {n} Dreiecke, Stand {aus['stand']}, {os.path.getsize(ziel) / 1e6:.2f} MB"
    )


if os.environ.get("AUS"):
    ok = 1
    try:
        main()
        ok = 0
    except Exception:
        traceback.print_exc()
    sys.stderr.flush()
    os._exit(ok)
