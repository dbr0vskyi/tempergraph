"""The package's change notes of its manifest version hold their release content."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1]
CHECK = PACKAGE.parents[1] / ".github" / "check-versions.py"


def test_the_change_notes_of_the_manifest_version_hold_their_release_content() -> None:  # RLC-AC1, AC 4
    spec = importlib.util.spec_from_file_location("check_versions", CHECK)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    version = json.loads((PACKAGE / ".claude-plugin" / "plugin.json").read_text())["version"]
    doc = json.loads((PACKAGE / "changes" / f"{version}.json").read_text())
    assert module.content_problems(doc, False) == []
    release = doc["release"]
    assert release["summary"] and release["highlights"]
