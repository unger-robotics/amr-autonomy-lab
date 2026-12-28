"""Erstellt die lokale Einzeldatei der Simulation aus dem aktuellen Export."""

import base64
import json
import re
import sys
from pathlib import Path

ordner = Path(sys.argv[1] if len(sys.argv) > 1 else "simulation")
lib = Path(__file__).resolve().parent / "three-0.186.0"
html = (ordner / "index.html").read_text(encoding="utf-8")
daten = (
    Path(sys.argv[2]) if len(sys.argv) > 2 else ordner.parent / "ableitung/geometrie.json"
).read_text(encoding="utf-8")
modell = json.loads(daten)
assert modell["teile"] and modell["einheit"] == "mm"


def modul(name):
    js = (lib / name).read_text(encoding="utf-8")
    js = re.sub(r"(?m)^//# sourceMappingURL=.*$", "", js)
    js = js.replace('"./three.core.js"', '"three/core"')
    return "data:text/javascript;base64," + base64.b64encode(js.encode()).decode("ascii")


imports = {
    "three": modul("three.module.min.js"),
    "three/core": modul("three.core.min.js"),
    "three/addons/controls/OrbitControls.js": modul("OrbitControls.js"),
    "three/addons/environments/RoomEnvironment.js": modul("RoomEnvironment.js"),
}
html, n = re.subn(
    r'<script type="importmap">.*?</script>',
    lambda m: '<script type="importmap">' + json.dumps({"imports": imports}) + "</script>",
    html,
)
assert n == 1
html = re.sub(r"(?m)^<link [^>]*https://fonts\.[^>]*>", "", html)
html, n = re.subn(
    r"(?m)^const G=await fetch\('(?:\.\./ableitung/)?geometrie\.json'\).*$",
    lambda m: "const G=" + daten.replace("<", r"\u003c") + ";",
    html,
)
assert n == 1
lizenz = (lib / "LICENSE").read_text(encoding="utf-8")
html = html.replace("</head>", "<!-- Three.js 0.186.0\n" + lizenz + "\n-->\n</head>")
assert lizenz in html
(ordner / "AMR_Offline.html").write_text(html, encoding="utf-8")
print("Offline-Simulation", modell["stand"], len(modell["teile"]), "Körper")
