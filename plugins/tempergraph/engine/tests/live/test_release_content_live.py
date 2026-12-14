"""Live check of the `release-content` skill (RLC-AC10, RLC-AC11, RLC-AC12, AC 4).

Skipped unless TEMPERGRAPH_LIVE=1. A signed-in `claude -p` is given the skill's text in a scratch repository whose
raised version has notes with no release content. Run from `plugins/tempergraph/engine/`:

    TEMPERGRAPH_LIVE=1 python -m pytest tests/live/test_release_content_live.py -v -rA -o addopts=""
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from tests.conftest import REPO_ROOT
from tests.test_repository_versions import commit, manifest, put, scratch

pytestmark = pytest.mark.live
MODEL = os.environ.get("TEMPERGRAPH_LIVE_MODEL", "haiku")
SKILL = Path(__file__).resolve().parents[3] / "skills" / "release-content" / "SKILL.md"
NOTES = "plugins/oth/changes/1.1.0.json"


def _bare() -> dict[str, Any]:
    return {
        "schema_version": 1,
        "entries": [{
            "id": "E1.1.0-1", "kind": "added", "breaking": False,
            "subject": "A new option `--quiet` hides the progress lines.",
            "migrate": {"action": "none", "reason": "nothing to change"},
            "note": "The command takes `--quiet`, which hides the progress lines it prints.",
        }],
    }


def _spans(doc: Any) -> set[str]:
    return set(re.findall(r"`([^`]+)`", json.dumps(doc)))


def test_the_skill_writes_the_readable_parts_and_the_check_passes(repo: Path) -> None:
    assert shutil.which("claude"), "claude is not on PATH"
    base = scratch(repo, "oth")
    manifest(repo, "oth", "1.1.0")
    put(repo, NOTES, _bare())
    (repo / ".github").mkdir()
    shutil.copy(REPO_ROOT / ".github" / "check-versions.py", repo / ".github" / "check-versions.py")
    (repo / "SKILL.md").write_text(SKILL.read_text(encoding="utf-8"), encoding="utf-8")
    before = json.loads((repo / NOTES).read_text(encoding="utf-8"))
    prompt = (f"Follow SKILL.md to write the release content of {NOTES}. The person says yes to what you show. "
              f"The base revision is {base}. Ask nothing; finish the steps.")
    env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDECODE")}
    subprocess.run(["claude", "-p", "--model", MODEL, "--max-budget-usd", "0.50",
                    "--permission-mode", "acceptEdits",
                    "--allowedTools", "Read,Edit,Write,Bash(git:*),Bash(python:*)"],
                   input=prompt, capture_output=True, text=True, cwd=repo, env=env, timeout=600, check=False)
    after = json.loads((repo / NOTES).read_text(encoding="utf-8"))
    entry = after["entries"][0]
    assert entry.get("line") and entry.get("group") and after.get("release")
    assert {k: v for k, v in entry.items() if k not in ("line", "group")} == before["entries"][0]
    assert {k: v for k, v in after.items() if k not in ("release",)}["entries"][0]["id"] == "E1.1.0-1"
    texts = json.dumps([before["entries"][0]["subject"], before["entries"][0]["note"],
                        before["entries"][0]["migrate"]])
    assert _spans(after) <= _spans(json.loads(texts)) | _spans(texts), _spans(after)
    head = commit(repo)
    got = subprocess.run([sys.executable, ".github/check-versions.py", "--base", base, "--head", head], cwd=repo,
                         capture_output=True, text=True, check=False, timeout=60)
    assert got.returncode == 0, got.stdout + got.stderr
