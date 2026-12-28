"""Prueft AMR.FCStd: Gueltigkeit, Skizzen voll bestimmt, Durchdringungen. Optional Bilder.
Aufruf: MODELL=AMR.FCStd BILDER=ordner sh fc.sh 90_pruefen.py
"""

import itertools
import os
import sys
import traceback

import FreeCAD as App

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from amr_lib import neu_rechnen  # noqa: E402


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def sammeln(doc):
    """Alle sichtbaren Volumenkoerper mit globaler Lage: Name -> Shape."""
    aus = {}

    def geh(o, pl, weg):
        if o.TypeId == "App::Part":
            for c in o.Group:
                geh(c, pl * o.Placement, weg)
        elif o.TypeId == "App::Link":
            q = o.LinkedObject
            if q.TypeId == "App::Part":
                for c in q.Group:
                    geh(c, pl * o.Placement, weg + o.Name + ".")
            else:
                s = q.Shape.copy()
                s.Placement = pl * o.Placement * q.Placement.inverse() * s.Placement
                aus[weg + o.Name] = s
        elif (
            o.isDerivedFrom("Part::Feature")
            and o.TypeId != "Part::LocalCoordinateSystem"
            and o.Shape.Solids
        ):
            if any(p.TypeId in ("Part::MultiFuse", "Part::Cut") for p in o.InList):
                return
            s = o.Shape.copy()
            s.Placement = pl * s.Placement
            aus[weg + o.Name] = s

    geh(doc.AMR, App.Placement(), "")
    return aus


def main():
    doc = App.openDocument(os.path.abspath(os.environ.get("MODELL", "AMR.FCStd")))
    neu_rechnen(doc)
    fehl = [o.Label for o in doc.Objects if not o.isValid()]
    log("Objekte", len(doc.Objects), "ungueltig", fehl)
    offen = {
        s.Name: s.solve()
        for s in doc.Objects
        if s.TypeId == "Sketcher::SketchObject" and (s.solve() != 0 or not s.FullyConstrained)
    }
    log("Skizzen nicht voll bestimmt:", offen)
    k = sammeln(doc)
    log("Koerper", len(k), "ungueltige Formen", [n for n, s in k.items() if not s.isValid()])
    treffer = []
    for (n1, a), (n2, b) in itertools.combinations(k.items(), 2):
        if a.BoundBox.intersect(b.BoundBox):
            v = a.common(b).Volume
            if v > 1:
                treffer.append((n1, n2, round(v, 1)))
    log("Durchdringungen > 1 mm3:", treffer)
    bb = App.BoundBox()
    for s in k.values():
        bb.add(s.optimalBoundingBox(False))
    log("Huelle", [round(x, 2) for x in (bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax)])
    ziel = os.environ.get("BILDER")
    if ziel:
        import FreeCADGui as Gui

        v = Gui.activeDocument().activeView()
        for n, rot in (
            ("iso", None),
            ("oben", "viewTop"),
            ("seite", "viewFront"),
            ("vorn", "viewRight"),
            ("unten", "viewBottom"),
        ):
            (getattr(v, rot) if rot else v.viewIsometric)()
            v.fitAll()
            for _ in range(20):
                Gui.updateGui()
            v.saveImage(os.path.join(os.path.abspath(ziel), f"m_{n}.png"), 1300, 950, "White")


if os.environ.get("MODELL"):
    ok = 1
    try:
        main()
        ok = 0
    except Exception:
        traceback.print_exc()
    sys.stderr.flush()
    os._exit(ok)
