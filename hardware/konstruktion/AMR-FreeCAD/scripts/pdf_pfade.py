"""Überspringt leere Qt-Schließbefehle ohne offenen Pfad. Keine Rasterung."""

import re
import sys
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from pypdf.generic import DecodedStreamObject

for datei in map(Path, sys.argv[1:]):
    pdf = PdfReader(datei)
    w = PdfWriter(clone_from=pdf)
    n = 0
    for seite in w.pages:
        s = seite.get_contents()
        neu, aktiv = [], False
        for args, op in s.operations:
            if op in (b"m", b"re"):
                aktiv = True
            elif op == b"h" and not aktiv:
                n += 1
                continue
            elif op in (b"S", b"s", b"f", b"F", b"f*", b"b", b"b*", b"B", b"B*", b"n"):
                aktiv = False
            neu.append((args, op))
        if len(neu) < len(s.operations):
            # Nur die leeren Qt-Pfade entfernen. Zeichnungskoordinaten, Schrift
            # und die numerische Genauigkeit des TechDraw-Exports bewahren.
            raw, count = re.subn(rb"(/GState\d+ gs\s+)h(\s+f\s+Q)", rb"\1 \2", s.get_data())
            if count != len(s.operations) - len(neu):
                raise ValueError("Unbekannte PDF-Pfadstruktur, Original bleibt unverändert")
            neu_stream = DecodedStreamObject()
            neu_stream.set_data(raw)
            seite.replace_contents(neu_stream.flate_encode())
    if n or len(pdf.pages) > 1:
        tmp = datei.with_suffix(".tmp.pdf")
        w.write(tmp)
        kontrolle = PdfReader(tmp)
        assert len(kontrolle.pages) == len(pdf.pages)
        for alt, neu in zip(pdf.pages, kontrolle.pages, strict=True):
            assert alt.extract_text() == neu.extract_text() and "AMR.FCStd" in neu.extract_text()
            assert len(neu.get_contents().get_data()) > 10000
            assert alt.mediabox == neu.mediabox
        tmp.replace(datei)
    print(datei.name, "leere Pfadbefehle entfernt", n)
