"""Kontrolliert und exportiert die drei vorhandenen A3-Blätter aus der AliExpress-Testkopie.
Nur für die angepasste Baugruppe. Maße nur in der Tabelle Parameter verändern.
"""

import datetime
import os
import sys
import time
import traceback

import FreeCAD as App
import FreeCADGui as Gui

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from amr_lib import neu_rechnen, stand  # noqa: E402

V = App.Vector
FOTO = " *"


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def warten(doc, sek=3.0):
    doc.recompute()
    t = time.time()
    while time.time() - t < sek:
        Gui.updateGui()
        time.sleep(0.02)


def ecken(view):
    n, aus = 0, []
    while True:
        try:
            q = view.getVertexByIndex(n)
        except Exception:
            return aus
        aus.append(V(q.Point.x, q.Point.y, 0))
        n += 1


def kreise(view):
    n, aus = 0, []
    while True:
        try:
            e = view.getEdgeByIndex(n)
        except Exception:
            return aus
        if hasattr(e.Curve, "Radius"):
            aus.append((n, V(e.Curve.Center.x, e.Curve.Center.y, 0), e.Curve.Radius))
        n += 1


class Masse:
    """Setzt Masse ueber Modellpunkte; (u, v) sind Modellkoordinaten der Ansicht.

    Mit alt (Folge vorhandener Masse) werden nur die Bezuege neu gesucht. Noetig nach einer
    Massaenderung: TechDraw merkt sich Kantennummern, und die koennen sich dabei verschieben.
    """

    def __init__(self, blatt, view, mitte, alt=None):
        self.b, self.v, self.m, self.alt = blatt, view, mitte, alt
        self.ek = ecken(view)

    def objekt(self, art, bezug, x, y, soll, zusatz):
        if self.alt:
            d = next(self.alt)
            if d.Soll != soll:
                raise RuntimeError(f"{d.Name}: erwartet {soll}, gefunden {d.Soll}")
            d.References2D = bezug
            return d
        d = self.b.doc.addObject("TechDraw::DrawViewDimension", "Mass")
        d.Type = art
        d.References2D = bezug
        self.fertig(d, x, y, soll, zusatz)
        return d

    def ecke(self, u, v):
        q = V(u - self.m[0], v - self.m[1], 0)
        i = min(range(len(self.ek)), key=lambda k: (self.ek[k] - q).Length)
        d = (self.ek[i] - q).Length
        if d > 0.3:
            log(f"  {self.v.Name}: keine Ecke bei ({u:.1f}, {v:.1f}), naechste {d:.1f} mm entfernt")
        return f"Vertex{i}"

    def mass(self, art, a, b, x, y, soll, zusatz=""):
        """a, b: Modellpunkte (u, v); x, y: Textlage auf dem Blatt relativ zur Ansichtsmitte."""
        return self.objekt(
            art, [(self.v, self.ecke(*a)), (self.v, self.ecke(*b))], x, y, soll, zusatz
        )

    def durchmesser(self, u, v, r, x, y, soll, zusatz=""):
        q = V(u - self.m[0], v - self.m[1], 0)
        k = [c for c in kreise(self.v) if (c[1] - q).Length < 0.3 and abs(c[2] - r) < 0.2]
        if not k:
            raise RuntimeError(f"{self.v.Name}: kein Kreis r={r} bei ({u}, {v})")
        return self.objekt("Diameter", [(self.v, f"Edge{k[0][0]}")], x, y, soll, zusatz)

    def fertig(self, d, x, y, soll, zusatz):
        self.b.p.addView(d)
        d.FormatSpec = ("Ø " if d.Type == "Diameter" else "") + "%.2w" + zusatz
        d.addProperty("App::PropertyString", "Soll", "AMR", "Ausdruck aus der Masstabelle")
        d.Soll = soll
        d.X, d.Y = x, y
        vo = d.ViewObject
        vo.Fontsize, vo.Arrowsize, vo.LineWidth = 3.5, 2.5, 0.18
        vo.Color = (0.0, 0.0, 0.0)


def masse_setzen(doc, b1=None, b2=None, b3=None):
    """Mit Blaettern: Masse anlegen. Ohne: vorhandene Masse an die richtigen Kanten neu anbinden."""

    def g(n):
        cell = doc.Parameter.get(n)
        return getattr(cell, "Value", cell)

    def aw(n):
        return doc.Auswertung.get(n).Value

    alt = (
        None
        if b1
        else iter(
            sorted(
                (d for d in doc.Objects if d.TypeId == "TechDraw::DrawViewDimension"),
                key=lambda d: d.ID,
            )
        )
    )
    r, vorn, hint = g("rad_d") / 2, g("us_x") + g("kamera_vor_us"), g("grund_hinten")
    mx, mz = (vorn - hint) / 2, g("hoehe_ges") / 2
    gx = (g("grund_vorn") - hint) / 2
    M = Masse(b1, doc.Seite, (mx, mz), alt)
    zg, zm = g("grund_z") + g("grund_t"), g("grund_z") + g("grund_t") + g("bolzen_l1") + g("ober_t")
    M.mass("DistanceX", (-hint, g("grund_z")), (vorn, 0), 0, -78, "Auswertung.laenge_ges", FOTO)
    M.mass("DistanceX", (0, r), (aw("x_kugel"), 0), -18, -71, "Auswertung.x_kugel", FOTO)
    M.mass(
        "DistanceY",
        (vorn, 0),
        (g("lidar_x") + g("lidar_d") / 2, g("lidar_z")),
        86,
        6,
        "Parameter.lidar_z",
    )
    M.mass(
        "DistanceY",
        (vorn, 0),
        (g("lidar_x") + g("lidar_d") / 2, g("hoehe_ges")),
        94,
        0,
        "Parameter.hoehe_ges",
    )
    M.mass("DistanceY", (-hint, 0), (-hint, g("grund_z")), -87, -50, "Parameter.grund_z", FOTO)
    M.mass(
        "DistanceY",
        (-hint, zg),
        (-g("ober_hinten"), zg + g("bolzen_l1")),
        -87,
        -26,
        "Parameter.bolzen_l1",
        FOTO,
    )
    M.mass(
        "DistanceY",
        (-g("ober_hinten"), zm),
        (-g("ober_hinten"), zm + g("bolzen_l2")),
        -87,
        0,
        "Parameter.bolzen_l2",
        FOTO,
    )
    M.durchmesser(0, r, r, -14, -54, "Parameter.rad_d")
    M = Masse(b1, doc.Draufsicht, (mx, 0), alt)
    M.mass("DistanceY", (r, -g("spur") / 2), (r, g("spur") / 2), -87, 0, "Parameter.spur")
    M.mass(
        "DistanceY",
        (r - 3, -aw("breite_ges") / 2),
        (r - 3, aw("breite_ges") / 2),
        -95,
        0,
        "Auswertung.breite_ges",
        FOTO,
    )
    xr = max(
        pt.Point.x
        for pt in doc.Grundplatte.Shape.Vertexes
        if abs(pt.Point.y - g("grund_b") / 2) < 0.0001
    )
    M.mass("DistanceY", (xr, -g("grund_b") / 2), (xr, g("grund_b") / 2), 88, 0, "Parameter.grund_b")
    M.mass(
        "DistanceX",
        (0, -aw("breite_ges") / 2),
        (vorn, g("kamera_y") - g("objektiv_d") / 2),
        10,
        -58,
        "Parameter.us_x + Parameter.kamera_vor_us",
        FOTO,
    )
    M.durchmesser(g("lidar_x"), 0, g("lidar_d") / 2, 22, -47, "Parameter.lidar_d")
    M = Masse(b2, doc.Platte, (gx, 0), alt)

    hi, B, v = g("grund_hinten"), g("grund_b") / 2, g("grund_vorn")
    yn = min(pt.Point.y for pt in doc.Grundplatte.Shape.Vertexes if abs(pt.Point.x - v) < 1e-4)
    yh = min(pt.Point.y for pt in doc.Grundplatte.Shape.Vertexes if abs(pt.Point.x + hi) < 1e-4)
    M.mass("DistanceX", (-hi, yh), (v, yn), 0, -108, "Parameter.kauf_l")
    M.mass("DistanceX", (-hi, yh), (0, -B), -84, -95, "Parameter.grund_hinten", FOTO)
    M.mass("DistanceX", (0, -B), (v, yn), 30, -95, "Parameter.grund_vorn", FOTO)
    M.mass("DistanceY", (xr, -B), (xr, B), 130, 0, "Parameter.grund_b")
    M.mass("DistanceX", (-hi, -yh), (g("k_v15") - hi, g("k_y3")), -107, 85, "Parameter.k_v15", FOTO)
    M.mass(
        "DistanceX",
        (g("k_v3") - hi, g("k_y3")),
        (v, -yn),
        104,
        85,
        "Parameter.kauf_l - Parameter.k_v3",
        FOTO,
    )
    M.mass(
        "DistanceX",
        (g("k_v15") - hi, g("k_y3")),
        (g("k_v3") - hi, g("k_y3")),
        0,
        85,
        "Parameter.k_v3 - Parameter.k_v15",
        FOTO,
    )
    M.mass(
        "DistanceY",
        (g("k_v15") - hi, -g("k_y3")),
        (g("k_v15") - hi, g("k_y3")),
        -128,
        0,
        "2 * Parameter.k_y3",
        FOTO,
    )
    M.mass(
        "DistanceY",
        (g("schlitz_a_x1") - g("schlitz_b") / 2, -g("schlitz_a_y")),
        (g("schlitz_a_x1") - g("schlitz_b") / 2, g("schlitz_a_y")),
        121,
        0,
        "2 * Parameter.schlitz_a_y",
        FOTO,
    )
    M.mass(
        "DistanceX",
        (g("fen_m_s") - hi - g("fen_m_l") / 2, g("fen_m_b") / 2),
        (g("fen_m_s") - hi + g("fen_m_l") / 2, g("fen_m_b") / 2),
        17,
        0,
        "Parameter.fen_m_l",
        FOTO,
    )
    M.mass(
        "DistanceY",
        (g("fen_m_s") - hi - g("fen_m_l") / 2, -g("fen_m_b") / 2),
        (g("fen_m_s") - hi - g("fen_m_l") / 2, g("fen_m_b") / 2),
        -15,
        0,
        "Parameter.fen_m_b",
        FOTO,
    )

    kurz_h, kurz_v = g("ober_hinten"), g("ober_vorn")
    M = Masse(b3, doc.Zuschnitt, ((kurz_v - kurz_h) / 2, 0), alt)
    h1 = g("k_v15") - kurz_h
    h2 = g("quer_f_sh") - kurz_h
    h3 = g("quer_f_sv") - kurz_h
    M.mass(
        "DistanceX",
        (-kurz_h, yh),
        (kurz_v, -B),
        0,
        -102,
        "Parameter.ober_vorn + Parameter.ober_hinten",
        FOTO,
    )
    M.mass("DistanceX", (-kurz_h, yh), (0, -B), -28, -89, "Parameter.ober_hinten", FOTO)
    M.mass("DistanceX", (0, -B), (kurz_v, -B), 25, -89, "Parameter.ober_vorn", FOTO)
    M.mass("DistanceY", (kurz_v, -B), (kurz_v, B), 76, 0, "Parameter.grund_b")
    M.mass("DistanceY", (h1, -g("k_y3")), (h1, g("k_y3")), -66, 0, "2 * Parameter.k_y3", FOTO)
    M.mass(
        "DistanceX",
        (h2, g("k_y11")),
        (h3, g("k_y11")),
        12,
        85,
        "Parameter.quer_f_sv - Parameter.quer_f_sh",
        FOTO,
    )
    M.mass("DistanceY", (h3, -g("k_y11")), (h3, g("k_y11")), 65, 0, "2 * Parameter.k_y11", FOTO)
    M.mass("DistanceX", (-kurz_h, -yh), (h1, g("k_y3")), -49, 85, "Parameter.k_v15", FOTO)


def ausgeben(doc, ordner):
    import TechDrawGui

    os.makedirs(ordner, exist_ok=True)
    for n in ("Blatt1", "Blatt2", "Blatt3"):
        v = doc.getObject(n + "Vorlage")
        e = dict(v.EditableTexts)
        e["fc-date"] = datetime.date.today().strftime("%d.%m.%Y")
        e["Sachnummer"] = f"AMR.FCStd, Stand {stand(doc)}"
        v.EditableTexts = e
    for n, datei in (
        ("Blatt1", "AMR_Blatt1_Zusammenbau"),
        ("Blatt2", "AMR_Blatt2_Grundplatte"),
        ("Blatt3", "AMR_Blatt3_Zuschnitt"),
    ):
        doc.getObject(n).ViewObject.show()
        warten(doc, 2.5)
        TechDrawGui.exportPageAsPdf(doc.getObject(n), os.path.join(ordner, datei + ".pdf"))
        TechDrawGui.exportPageAsSvg(doc.getObject(n), os.path.join(ordner, datei + ".svg"))


def masse_pruefen(doc):
    """Vergleicht jedes Zeichnungsmass mit der Masstabelle. Rueckgabe: Liste (Name, Ist, Soll)."""
    aus = []
    for d in doc.Objects:
        if d.TypeId == "TechDraw::DrawViewDimension":
            soll = doc.AMR.evalExpression(d.Soll)
            aus.append(
                (d.Name, d.Soll, round(d.getRawValue(), 3), round(getattr(soll, "Value", soll), 3))
            )
    return aus


def neu():
    doc = App.openDocument(os.path.abspath(os.environ["MODELL"]))
    assert all(doc.getObject(n) is not None for n in ("Zuschnitt", "Blatt3", "Verzweigungen"))
    for pg in [doc.Blatt1, doc.Blatt2, doc.Blatt3]:
        pg.KeepUpdated = True
        pg.ViewObject.show()
    neu_rechnen(doc)
    warten(doc, 4)

    def fehler():
        a = masse_pruefen(doc)
        assert len(a) == 32
        return [r for r in a if abs(r[2] - r[3]) > 0.05]

    log("Öffnen", stand(doc), "Abweichungen vor Neuzuordnung", fehler())
    masse_setzen(doc)
    doc.Hinweis2.Text = [
        "KAUFPLATTE   /   TEST",
        f"Aluminium, Dicke {doc.Parameter.grund_t.Value:g} mm",
        "* aus Grafiken geschätzt",
        "Lochbild und Zuschnitt prüfen",
        "Senkrechte Linie = Radachse",
        "Keine Fertigungsfreigabe",
    ]
    warten(doc, 2)
    if fehler():
        raise RuntimeError("Abweichende Zeichnungsmaße " + str(fehler()))
    if os.environ.get("AUS"):
        ausgeben(doc, os.path.abspath(os.environ["AUS"]))
    assert not fehler()
    assert not [o.Name for o in doc.Objects if not o.isValid()]
    log("Alle 32 Maße geprüft. Stand", stand(doc))
    for pg in [doc.Blatt1, doc.Blatt2, doc.Blatt3]:
        pg.ViewObject.hide()
    warten(doc, 0.4)
    if os.environ.get("SICHERN") == "1":
        doc.save()


if os.environ.get("MODELL"):
    try:
        neu()
    except Exception:
        traceback.print_exc()
        sys.stderr.flush()
        os._exit(1)
    sys.stderr.flush()
    os._exit(0)
