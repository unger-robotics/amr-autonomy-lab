"""Prüfe die Auslöser der Host-Tests für isolierte Änderungen an AP-Skripten."""

from pathlib import Path, PurePosixPath

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github/workflows/can-dbc-check.yml"


@pytest.mark.parametrize("event", ["push", "pull_request"])
def test_script_only_change(event: str) -> None:
    """Prüfe jeden AP-Pfad einzeln, ohne eine gleichzeitig geänderte Testdatei."""
    # BaseLoader erhält den GitHub-Schlüssel „on“ als Text.
    workflow = yaml.load(WORKFLOW.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)
    patterns = workflow["on"][event]["paths"]
    assert "scripts/ap*.py" in patterns
    assert not any(pattern.startswith("!") for pattern in patterns)
    scripts = sorted((ROOT / "scripts").glob("ap*.py"))
    assert scripts
    for script in scripts:
        change = PurePosixPath(script.relative_to(ROOT))
        assert any(change.match(pattern) for pattern in patterns), change
