"""Baut aus geometrie.json die Blender-Datei mit Animation und rendert Einzelbilder.

Film (10 s): Die Baugruppen setzen sich zusammen, dann faehrt der AMR geradeaus, in einer
Kurve und dreht am Stand. Radwinkel und Weg folgen der Kinematik des Differentialantriebs
mit Raddurchmesser und Spurbreite aus dem Modell. Laengen in m, 1 Bild = 1/24 s.
Aufruf: blender -b -P 50_blender.py -- geometrie.json AMR_Animation.blend [bilderordner von bis]
(oder mit dem Python-Paket bpy: python 50_blender.py geometrie.json ...)
"""

import json
import math
import os
import sys

import bpy
from mathutils import Vector

ARG = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
with open(ARG[0]) as stream:
    G = json.load(stream)
ZIEL = os.path.abspath(ARG[1])
FPS, DAUER, T_BAU = 24, 10.0, 2.75
M = G["masse"]
R, B = M["rad_d"] / 2000, M["spur"] / 1000
# (Dauer s, v in m/s, w in rad/s): Sollwerte nach dem Zusammenbau
FAHRT = [
    (0.35, 0, 0),
    (2.1, 0.28, 0),
    (2.1, 0.24, 0.75),
    (0.45, 0, 0),
    (1.65, 0, -1.3),
    (0.6, 0, 0),
]


def bahn():
    """Pose und Radwinkel je Bild; Radbeschleunigung begrenzt wie in der Firmware (a_rad)."""
    n, sub = int(FPS * DAUER), 40
    dt = 1 / FPS / sub
    x, y, th, pl, pr, wl, wr = -0.30, -0.02, 0.0, 0.0, 0.0, 0.0, 0.0
    amax, aus = M["a_rad"] * 2.2, []  # Film: 2,2-fache Rampe, damit die Fahrt in 10 s passt
    for k in range(n + 1):
        aus.append((x, y, th, pl, pr))
        for i in range(sub):
            t = k / FPS + i * dt - T_BAU
            v = w = 0.0
            if t >= 0:
                s = 0.0
                for d, a, b in FAHRT:
                    if s <= t < s + d:
                        v, w = a, b
                    s += d
            zl, zr = (v - w * B / 2) / R, (v + w * B / 2) / R
            wl += max(-amax * dt, min(amax * dt, zl - wl))
            wr += max(-amax * dt, min(amax * dt, zr - wr))
            vi, wi = R * (wl + wr) / 2, R * (wr - wl) / B
            x += vi * math.cos(th + wi * dt / 2) * dt
            y += vi * math.sin(th + wi * dt / 2) * dt
            th += wi * dt
            pl += wl * dt
            pr += wr * dt
    return aus


def werkstoff(name, farbe, metall=0.0, rau=0.5, leucht=0.0, alpha=1.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    lin = [((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92 for c in farbe]
    p.inputs["Base Color"].default_value = (*lin, 1)
    p.inputs["Metallic"].default_value = metall
    p.inputs["Roughness"].default_value = rau
    if leucht:
        p.inputs["Emission Color"].default_value = (*lin, 1)
        p.inputs["Emission Strength"].default_value = leucht
    m.diffuse_color = (*lin, 1)
    return m


def material_fuer(t):
    n, f = t["name"], t["farbe"]
    if "Bolzen" in n or "Distanz" in n:
        return werkstoff("Messing", (0.80, 0.62, 0.30), 1, 0.32)
    if "Felge" in n:
        return werkstoff("Felge blau", (0.03, 0.42, 0.85), 0.85, 0.28)
    if "Reifen" in n:
        return werkstoff("Gummi", (0.075, 0.075, 0.08), 0, 0.85)
    if n in ("Grundplatte", "Mittelplatte", "Oberplatte"):
        return werkstoff("Alu schwarz", (0.15, 0.17, 0.20), 0.55, 0.42)
    if (
        n in ("Motor", "Welle")
        or n.endswith(".Motor")
        or n.endswith(".Welle")
        or n.startswith("Kugel")
        or n.startswith("UsKapsel")
        or n in ("LidarMotor", "SchwenkTeller", "PiKuehler")
        or "Buchse" in n
    ):
        return werkstoff("Stahl", (0.72, 0.74, 0.77), 1, 0.3)
    k = "Farbe " + "".join(f"{int(255 * c):02x}" for c in f)
    return werkstoff(k, f, 0, 0.45)


def szene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.fps = FPS
    s.frame_start, s.frame_end = 1, int(FPS * DAUER)
    s.unit_settings.system, s.unit_settings.length_unit = "METRIC", "MILLIMETERS"
    s["Modellstand"], s["Quelle"] = G["stand"], G["quelle"]
    txt = bpy.data.texts.new("LIESMICH")
    txt.write(
        f"Abgeleitet aus {G['quelle']}, Modellstand {G['stand']}.\nGeometrie hier nicht aendern: Mass im FreeCAD-Modell aendern, dann 40_export.py und 50_blender.py neu ausfuehren.\n"
    )
    col = bpy.data.collections.new("AMR")
    s.collection.children.link(col)
    base = bpy.data.objects.new("base_link", None)
    base.empty_display_size = 0.08
    col.objects.link(base)
    gelenk = {}
    for g, p in G["drehpunkte"].items():
        e = bpy.data.objects.new(g, None)
        e.empty_display_size = 0.03
        e.parent = base
        e.location = [c / 1000 for c in p]
        col.objects.link(e)
        gelenk[g] = e
    teile = []
    for t in G["teile"]:
        me = bpy.data.meshes.new(t["name"])
        v, i = t["v"], t["i"]
        me.from_pydata(
            [(v[k] / 1000, v[k + 1] / 1000, v[k + 2] / 1000) for k in range(0, len(v), 3)],
            [],
            [tuple(i[k : k + 3]) for k in range(0, len(i), 3)],
        )
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(32))
        me.update()
        o = bpy.data.objects.new(t["name"], me)
        o.parent = gelenk[t["gruppe"]]
        me.materials.append(material_fuer(t))
        col.objects.link(o)
        teile.append((o, t))
    return s, col, base, gelenk, teile


def zusammenbau(teile, gelenk):
    """Explosionsdarstellung am Anfang: Versatz je Teil nach Hoehe, Raeder seitlich."""
    f1 = int(T_BAU * FPS)
    for o, t in teile:
        g = t["gruppe"]
        z = t["v"][2::3]
        zc = (min(z) + max(z)) / 2 + G["drehpunkte"][g][2]
        zmin = min(z) + G["drehpunkte"][g][2]
        d = Vector((0, 0, 0))
        if (
            g == "rad_links"
            or t["name"].startswith("Motor_") is False
            and t["name"] in ("Motor", "Welle", "Motorhalter")
        ):
            d.y = 0.11 if g == "rad_links" else 0.05
        elif g == "rad_rechts" or t["name"].startswith("Motor_rechts"):
            d.y = -0.11 if g == "rad_rechts" else -0.05
        elif g == "kamerakopf" or t["name"].startswith("Us") or t["name"] == "KantenSensor":
            d.x, d.z = 0.10, 0.05
        elif zmin > 53:
            stufe = (zmin > 53) + (zmin > 95) + (zmin > 157) + (zmin > 180)
            d.z = 0.034 * stufe + (0.02 if "Bolzen" in t["name"] else 0)
        else:
            d.z = -0.0
        verz = 0 if zc < 60 else min(1.0, (zc - 60) / 190) * 0.45
        for f in range(1, f1 + 2, 2):
            u = max(0.0, min(1.0, (f / f1 - 0.12 - verz) / 0.42))
            k = 1 - (1 - (1 - u) ** 3)
            o.location = d * k
            o.keyframe_insert("location", frame=f)


def fahren(base, gelenk):
    for k, (x, y, th, pl, pr) in enumerate(bahn()):
        f = k + 1
        base.location, base.rotation_euler = (x, y, 0), (0, 0, th)
        base.keyframe_insert("location", frame=f)
        base.keyframe_insert("rotation_euler", frame=f)
        for n, w in (("rad_links", pl), ("rad_rechts", pr)):
            gelenk[n].rotation_euler = (0, w, 0)
            gelenk[n].keyframe_insert("rotation_euler", frame=f)
        t = k / FPS
        p = 0 if t < 3.2 else math.radians(26) * math.sin((t - 3.2) * 1.15)
        gelenk["kamerakopf"].rotation_euler = (0, 0, p)
        gelenk["kamerakopf"].keyframe_insert("rotation_euler", frame=f)


def umgebung(s, base):
    w = bpy.data.worlds.new("Welt")
    s.world = w
    if w.node_tree is None:
        w.use_nodes = True
    bg = [n for n in w.node_tree.nodes if n.type == "BACKGROUND"][0]
    bg.inputs[0].default_value = (0.030, 0.055, 0.085, 1)
    bg.inputs[1].default_value = 2.2
    nt = w.node_tree  # Kamera sieht dunklen Himmel, Licht bleibt hell
    dunkel, misch, weg_ = (
        nt.nodes.new("ShaderNodeBackground"),
        nt.nodes.new("ShaderNodeMixShader"),
        nt.nodes.new("ShaderNodeLightPath"),
    )
    dunkel.inputs[0].default_value = (0.004, 0.009, 0.015, 1)
    aus = [n for n in nt.nodes if n.type == "OUTPUT_WORLD"][0]
    nt.links.new(weg_.outputs["Is Camera Ray"], misch.inputs[0])
    nt.links.new(bg.outputs[0], misch.inputs[1])
    nt.links.new(dunkel.outputs[0], misch.inputs[2])
    nt.links.new(misch.outputs[0], aus.inputs[0])
    bpy.ops.mesh.primitive_plane_add(size=60)
    boden = bpy.context.object
    boden.name = "Boden"
    boden.data.materials.append(werkstoff("Boden", (0.085, 0.125, 0.175), 0, 0.55))
    lin = werkstoff("Raster 100 mm", (0.0, 0.48, 0.60), 0, 0.6, 0.35)
    lin2 = werkstoff("Raster 500 mm", (0.0, 0.70, 0.85), 0, 0.6, 0.8)
    vv, ff, v2, f2 = [], [], [], []
    for i in range(-15, 16):
        for quer in (0, 1):
            stark = i % 5 == 0
            a, V_, F_ = (0.0009 if stark else 0.0005), (v2 if stark else vv), (f2 if stark else ff)
            p = [(-1.5, i * 0.1 - a), (1.5, i * 0.1 - a), (1.5, i * 0.1 + a), (-1.5, i * 0.1 + a)]
            n = len(V_)
            V_ += [((q[1], q[0], 0.0004) if quer else (q[0], q[1], 0.0004)) for q in p]
            F_.append((n, n + 1, n + 2, n + 3))
    for n, V_, F_, m in (("Raster_100mm", vv, ff, lin), ("Raster_500mm", v2, f2, lin2)):
        me = bpy.data.meshes.new(n)
        me.from_pydata(V_, [], F_)
        me.materials.append(m)
        s.collection.objects.link(bpy.data.objects.new(n, me))

    def licht(name, ort, gr, watt, farbe=(1, 1, 1)):
        l = bpy.data.lights.new(name, "AREA")
        l.size, l.energy, l.color = gr, watt, farbe
        o = bpy.data.objects.new(name, l)
        o.location = ort
        o.rotation_euler = (Vector((0, 0, 0.1)) - Vector(ort)).to_track_quat("-Z", "Y").to_euler()
        s.collection.objects.link(o)

    licht("Hauptlicht", (0.9, -1.2, 1.5), 0.9, 44, (1, 0.96, 0.9))
    licht("Aufheller", (-1.3, -0.7, 0.9), 1.2, 20, (0.75, 0.88, 1))
    licht("Kante", (-0.6, 1.3, 1.1), 0.7, 30, (0.7, 0.9, 1))
    licht("Front", (1.5, 0.5, 0.8), 1.0, 22, (1, 0.97, 0.93))
    ziel = bpy.data.objects.new("Kameraziel", None)
    ziel.empty_display_size = 0.02
    s.collection.objects.link(ziel)
    kd = bpy.data.cameras.new("Filmkamera")
    kd.lens, kd.clip_start, kd.clip_end = 50, 0.02, 20
    ka = bpy.data.objects.new("Filmkamera", kd)
    s.collection.objects.link(ka)
    c = ka.constraints.new("TRACK_TO")
    c.target, c.track_axis, c.up_axis = ziel, "TRACK_NEGATIVE_Z", "UP_Y"
    s.camera = ka
    weg = bahn()
    n = int(FPS * DAUER)
    for f in range(1, n + 1, 3):
        x, y, th = weg[f - 1][:3]
        t = (f - 1) / n

        def mitt(i, frame=f):
            return sum(weg[max(0, min(n, frame - 1 + d))][i] for d in range(-24, 25, 6)) / 9

        ziel.location = (
            mitt(0) + 0.07 * math.cos(th),
            mitt(1) + 0.07 * math.sin(th),
            0.17 - 0.055 * min(1, t * 3),
        )
        ziel.keyframe_insert("location", frame=f)
        a = math.radians(-62 + 74 * (t * t * (3 - 2 * t)))
        u = min(1, t / 0.32)
        r = 1.52 - 0.36 * u * u * (3 - 2 * u)
        ka.location = (
            ziel.location.x + r * math.cos(a),
            ziel.location.y + r * math.sin(a),
            0.56 - 0.14 * t,
        )
        ka.keyframe_insert("location", frame=f)


def linear():
    for a in bpy.data.actions:
        kurven = getattr(a, "fcurves", None)
        if kurven is None:
            kurven = [
                k for l in a.layers for st in l.strips for b in st.channelbags for k in b.fcurves
            ]
        for k in kurven:
            for p in k.keyframe_points:
                p.interpolation = (
                    "LINEAR" if "euler" in k.data_path or a.name.startswith("base") else "BEZIER"
                )


s, col, base, gelenk, teile = szene()
zusammenbau(teile, gelenk)
fahren(base, gelenk)
umgebung(s, base)
linear()
r = s.render
r.engine = "CYCLES"
s.cycles.device = "CPU"
s.cycles.samples = 8
s.cycles.use_denoising = True
try:
    s.cycles.denoising_quality, s.cycles.denoising_prefilter = "FAST", "FAST"
except Exception as e:
    print(e)
s.cycles.max_bounces = 3
s.cycles.use_adaptive_sampling = True
r.use_persistent_data = True
r.resolution_x, r.resolution_y, r.resolution_percentage = 1280, 720, 100
r.use_motion_blur = False
s.view_settings.view_transform = "AgX"
s.view_settings.look = "AgX - Medium High Contrast"
s.view_settings.exposure = 0.55
s.frame_set(1)
r.filepath = "//AMR_Film_"
bpy.ops.wm.save_as_mainfile(filepath=ZIEL, compress=True)
print("gespeichert", ZIEL, "Stand", G["stand"], "Teile", len(teile), flush=True)
if len(ARG) > 2:
    ordner, von, bis = os.path.abspath(ARG[2]), int(ARG[3]), int(ARG[4])
    schritt = int(ARG[5]) if len(ARG) > 5 else 1
    r.image_settings.file_format = "JPEG"
    r.image_settings.quality = 95
    for f in range(von, bis + 1, schritt):
        r.filepath = f"{ordner}/f{f:04d}.jpg"
        if os.path.exists(r.filepath):
            continue
        s.frame_set(f)
        bpy.ops.render.render(write_still=True)
