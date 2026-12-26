---
description: >-
  Veröffentlichung der AMR-Dokumentation, Sitemap, Weiterleitungen
  und Indexierung in der Google Search Console prüfen.
robots: noindex, nofollow
---

# Veröffentlichung und Google Search Console

Die [AMR-Dokumentation](https://unger-robotics.github.io/amr-autonomy-lab/)
läuft seit dem 26. Dezember 2026 unter `/amr-autonomy-lab/`.
Google hat die Inhaberschaft per HTML-Datei bestätigt und die neue Startseite
als indexiert gemeldet. Die Bestätigungsdatei in `docs/` muss erhalten bleiben.

## Sitemap beim Build prüfen

Die Vorlage `docs/overrides/sitemap.xml` wertet das Feld `robots` im Kopf
der Markdown-Dateien aus. MkDocs erzeugt daraus `sitemap.xml` und
`sitemap.xml.gz`. Der Build veröffentlicht weiter alle 35 HTML-Seiten.
Die fünf internen Seiten zu Dokumentationsprüfung, Literaturarbeit,
Schreibstil, Qualitätsprüfungen und dieser Checkliste tragen `noindex`.
Damit enthält die Sitemap zum Umzug 30 URLs. Neue öffentliche Seiten
kommen beim nächsten Build automatisch hinzu.

`noindex` verhindert keine direkten Aufrufe. Vertrauliche Informationen
gehören außerhalb der veröffentlichten Dokumentation.

Im Repository mit installierten MkDocs-Abhängigkeiten ausführen.

```bash
mkdocs build --strict
python3 - <<'PY'
import gzip
from pathlib import Path
from xml.etree import ElementTree

xml = Path("site/sitemap.xml").read_bytes()
assert gzip.decompress(Path("site/sitemap.xml.gz").read_bytes()) == xml
urls = [e.text for e in ElementTree.fromstring(xml).findall(".//{*}loc")]
assert len(urls) == len(set(urls))
assert all(u.startswith("https://unger-robotics.github.io/amr-autonomy-lab/") for u in urls)
print(len(urls), "eindeutige URLs")
PY
```

Änderungen in `docs/` oder `mkdocs.yml` auf `main` starten die
[Veröffentlichung auf GitHub Pages](https://github.com/unger-robotics/amr-autonomy-lab/actions/workflows/deploy-docs.yml).
Nach dem erfolgreichen Lauf die [öffentliche Sitemap](https://unger-robotics.github.io/amr-autonomy-lab/sitemap.xml)
mit dem lokalen Build vergleichen.

## Abruf und Indexierung unterscheiden

1. Im [Sitemaps-Bericht](https://search.google.com/search-console/sitemaps?resource_id=https%3A%2F%2Funger-robotics.github.io%2Famr-autonomy-lab%2F)
   für `/sitemap.xml` den Status, das letzte Lesedatum und die Zahl der erkannten Seiten prüfen.
   Für den Stand vom 26.12.2026 sind 30 Einträge vorgesehen.
2. Bei einem Abruffehler die Detailmeldung öffnen und die XML-Adresse mit der
   URL-Prüfung live testen. Ein erfolgreicher Live-Test allein bestätigt noch
   keine Verarbeitung der Sitemap.
3. Im Bericht **Seiten** die Indexierung getrennt prüfen. Bei abweichenden
   Zahlen das letzte Crawling der einzelnen URL und den Berichtsstand vergleichen.
   Nach ein bis zwei Wochen die Entwicklung erneut beurteilen.

## Alte Lesezeichen

Die [Weiterleitungen](https://github.com/unger-robotics/unger-robotics.github.io)
erhalten den Pfad aller 35 früheren Seiten unter `/amr-projekt/`.
Die alte Property für den Verlauf behalten. Die frühere Sitemap entfällt.
Für den Pfadwechsel auf derselben Domain ist keine Adressänderung in der
Search Console nötig. Bestehende Suchtreffer können bis zum nächsten
Crawling noch die alte URL zeigen.

## Weitere Prüfungen

Bei Bedarf die Vorschau des Titelbilds und der Beschreibung prüfen.
Für [Bing Webmaster Tools](https://www.bing.com/webmasters) kann dieselbe
öffentliche Sitemap verwendet werden.
