"""Speicherzugriffe für Ansicht und Suchwörter in Anfragen beim Bau verhindern."""

import re
from html.parser import HTMLParser
from pathlib import Path

from mkdocs.exceptions import PluginError

# Nur aktive Skripte und Komponenten im erzeugten HTML prüfen. Das allgemeine
# Material-Bundle enthält auch Code für nicht aktivierte Funktionen.
SPEICHER = re.compile(
    r"""__md_(?:get|set)\(\s*["']__(?:palette|tabs)["']|data-md-component=["']?palette\b"""
)


class Suchseite(HTMLParser):
    """Auch die von Material erzeugte 404-Seite und minifiziertes HTML prüfen."""

    def __init__(self):
        super().__init__()
        self.felder = []
        self.skripte = []

    def handle_starttag(self, tag, attrs):
        attribute = dict(attrs)
        if tag == "input" and attribute.get("data-md-component") == "search-query":
            self.felder.append(attribute.get("name"))
        if tag == "script" and "src" in attribute:
            self.skripte.append(attribute["src"])

    def pruefen(self, html, name):
        self.feed(html)
        if self.felder != [None]:
            raise PluginError(f"{name}: Genau ein Suchfeld ohne Formularnamen erwartet.")
        if not self.skripte or not self.skripte[0].endswith("assets/suche.js"):
            raise PluginError(f"{name}: Lokale Suche vor dem Material-Skript laden.")


def on_post_build(*, config):
    if {"search.highlight", "search.share"}.intersection(config.theme["features"]):
        raise PluginError("Material darf keine Suchwörter in Treffer- oder Teilen-Links setzen.")
    site = Path(config.site_dir)
    # Nur die beiden Module der deutschen Suche ausliefern. Vor dem
    # Entfernen anhand der gepinnten Theme-Dateien die Herkunft prüfen.
    import material

    lunr = Path("assets/javascripts/lunr")
    original = Path(material.__file__).parent / "templates" / lunr
    behalten = {"min/lunr.de.min.js", "min/lunr.stemmer.support.min.js"}
    for pfad in (site / lunr).rglob("*.js"):
        relativ = pfad.relative_to(site / lunr)
        if pfad.is_symlink() or pfad.read_bytes() != (original / relativ).read_bytes():
            raise PluginError(f"Unbekanntes Suchmodul: {relativ}")
        if relativ.as_posix() not in behalten:
            pfad.unlink()
    if any(not (site / lunr / name).is_file() for name in behalten):
        raise PluginError("Deutsche Suchmodule fehlen.")
    # Clipboard enthält zusätzlich tiny-emitter mit eigenem Urhebervermerk.
    dateiname = "Tiny-Emitter-MIT.txt"
    lizenz = site / "assets/lizenzen" / dateiname
    verzeichnis = site / "drittlizenzen/index.html"
    if (
        not lizenz.is_file()
        or "Copyright (c) 2017 Scott Corgan" not in lizenz.read_text(encoding="utf-8")
        or not verzeichnis.is_file()
        or f"assets/lizenzen/{dateiname}" not in verzeichnis.read_text(encoding="utf-8")
    ):
        raise PluginError("MIT-Vermerk oder Lizenzlink für tiny-emitter fehlt.")
    for page in site.rglob("*.html"):
        html = page.read_text(encoding="utf-8")
        if "__config" in html:
            Suchseite().pruefen(html, page.relative_to(site))
            for ziel in ("nutzungsrechte", "drittlizenzen"):
                if (
                    f"/amr-autonomy-lab/{ziel}/" not in html
                    or not (site / ziel / "index.html").is_file()
                ):
                    raise PluginError(f"{page.name}: Verweis auf {ziel} fehlt.")
        if SPEICHER.search(html):
            raise PluginError(
                f"{page.relative_to(site)} aktiviert den Browserspeicher für Farben oder Tabs."
            )
