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
    for page in site.rglob("*.html"):
        html = page.read_text(encoding="utf-8")
        if "__config" in html:
            Suchseite().pruefen(html, page.relative_to(site))
        if SPEICHER.search(html):
            raise PluginError(
                f"{page.relative_to(site)} aktiviert den Browserspeicher für Farben oder Tabs."
            )
