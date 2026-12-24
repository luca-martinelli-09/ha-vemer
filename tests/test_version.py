"""La release usa la versione del manifest e le note del changelog."""

import json
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).parent.parent


def test_versions_match():
    manifest = json.loads((ROOT / "custom_components/vemer/manifest.json").read_text())
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    changelog = (ROOT / "CHANGELOG.md").read_text()
    latest = re.search(r"^## (.+)$", changelog, re.MULTILINE)
    assert manifest["version"] == project["version"] == latest[1]
