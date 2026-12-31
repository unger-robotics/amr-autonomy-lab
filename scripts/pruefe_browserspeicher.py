"""Den Build stoppen, falls Material wieder Farb- oder Tab-Einstellungen speichert."""

import re
from pathlib import Path

from mkdocs.exceptions import PluginError

# Nur aktive Skripte und Komponenten im erzeugten HTML prüfen. Das allgemeine
# Material-Bundle enthält auch Code für nicht aktivierte Funktionen.
SPEICHER = re.compile(
    r"""__md_(?:get|set)\(\s*["']__(?:palette|tabs)["']|data-md-component=["']?palette\b"""
)


def on_post_build(*, config):
    site = Path(config.site_dir)
    for page in site.rglob("*.html"):
        html = page.read_text(encoding="utf-8")
        if SPEICHER.search(html):
            raise PluginError(
                f"{page.relative_to(site)} aktiviert den Browserspeicher für Farben oder Tabs."
            )
