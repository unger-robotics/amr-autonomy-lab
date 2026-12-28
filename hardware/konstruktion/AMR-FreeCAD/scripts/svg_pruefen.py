"""Ergänzt bei Bedarf den fehlenden XML-Namensraum des deutschen Schriftfelds.
Nur die Deklaration im Wurzelelement, keine Geometrie, Texte oder Maße.
"""

import sys
import xml.etree.ElementTree as ET
from pathlib import Path

for p in map(Path, sys.argv[1:]):
    original = p.read_text(encoding="utf-8")
    svg = original
    if " index:editable=" in original and "xmlns:index=" not in original:
        uri = "https://www.freecad.org/wiki/index.php?title=Svg_Namespace"
        assert 'xmlns:freecad="' + uri + '"' in svg
        svg = svg.replace("<svg ", '<svg xmlns:index="' + uri + '" ', 1)
        assert svg[svg.index(">\n <title>") :] == original[original.index(">\n <title>") :]
    root = ET.fromstring(svg)
    assert root.get("width") == "420mm" and root.get("height") == "297mm"
    if svg != original:
        p.write_text(svg, encoding="utf-8")
    print(p.name, "SVG geprüft")
