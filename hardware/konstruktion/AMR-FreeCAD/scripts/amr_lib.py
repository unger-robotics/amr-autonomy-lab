"""Gemeinsame Funktionen: Modellstand, Koerper einsammeln, Meldungen."""

import hashlib
import sys

import FreeCAD as App


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def neu_rechnen(doc):
    """Alle Objekte zum Neuberechnen markieren, dann rechnen.

    FreeCAD 26.3 meldet gespeicherte Formeln der Koerper nach dem Oeffnen nicht bei der Tabelle an.
    Ein einfaches recompute() liesse Koerper nach einer Massaenderung auf dem alten Stand.
    """
    for o in doc.Objects:
        o.touch()
    doc.recompute()


def masse(doc):
    """Alle Werte der Masstabelle als {Alias: Zahl in Grundeinheit}."""
    s = doc.Parameter
    aus = {}
    for z in s.getUsedCells():
        a = s.getAlias(z)
        if a:
            w = s.get(a)
            aus[a] = float(
                f"{float(getattr(w, 'Value', w)):.7g}"
            )  # gueltige Stellen, damit auch die Dichte (kg/mm3) zaehlt
    return aus


def stand(doc):
    """Kurzer Stempel der Masstabelle. Gleicher Stempel heisst: Ableitung passt zum Modell."""
    t = ";".join(f"{k}={v}" for k, v in sorted(masse(doc).items()))
    return hashlib.sha256(t.encode()).hexdigest()[:8]


def sammeln(doc):
    """Sichtbare Volumenkoerper mit Lage im Fahrzeug-KS: Name -> (Shape, Quellobjekt, Wurzelgruppe)."""
    aus = {}

    def geh(o, pl, weg, gruppe):
        if o.TypeId == "App::Part":
            for c in o.Group:
                geh(c, pl * o.Placement, weg, gruppe or o.Name)
        elif o.TypeId == "App::Link":
            q = o.LinkedObject
            if q.TypeId == "App::Part":
                for c in q.Group:
                    geh(c, pl * o.Placement, weg + o.Name + ".", gruppe or o.Name)
            else:
                s = q.Shape.copy()
                s.Placement = (
                    pl
                    * (o.Placement if not o.LinkTransform else o.Placement * q.Placement)
                    * q.Placement.inverse()
                    * s.Placement
                )
                aus[weg + o.Name] = (s, q, gruppe or o.Name)
        elif (
            o.isDerivedFrom("Part::Feature")
            and o.TypeId not in ("Part::LocalCoordinateSystem", "Part::Line")
            and o.Shape.Solids
        ):
            if any(p.TypeId in ("Part::MultiFuse", "Part::Cut") for p in o.InList):
                return
            s = o.Shape.copy()
            s.Placement = pl * s.Placement
            aus[weg + o.Name] = (s, o, gruppe or o.Name)

    for c in doc.AMR.Group:
        geh(c, App.Placement(), "", None)
    return aus
