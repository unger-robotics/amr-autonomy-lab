"""Fünf freigegebene Webkopien direkt aus dem Hardwareordner in MkDocs übernehmen."""

from pathlib import Path

from mkdocs.structure.files import File


def on_files(files, config):
    """Nur diese PNGs veröffentlichen, keine Originale oder sonstigen Medien."""
    source = Path(config.docs_dir).parent / "hardware" / "media"
    for view in ("seitenansicht", "frontansicht", "links", "heckansicht", "draufsicht"):
        photo = source / f"amr-{view}_web.png"
        files.append(
            File.generated(config, f"assets/werkstatt/{view}.png", abs_src_path=str(photo))
        )
    return files
