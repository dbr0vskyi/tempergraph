"""SSN-AC5: the Antigravity reader is reachable from nothing outside `executors/` and registers nothing."""

from __future__ import annotations

import json
import re
from pathlib import Path

from tempergraph.constants import EXECUTOR_NAMES, SHIPPED_EXECUTORS
from tempergraph.executors.registry import default_registry

SRC = Path(__file__).resolve().parents[1] / "src" / "tempergraph"
MODULE = SRC / "executors" / "antigravity.py"
IMPORT = re.compile(r"^\s*(?:from\s+tempergraph(?:\.executors)?(?:\.antigravity)?\s+import\s+[^\n]*\bantigravity\b"
                    r"|from\s+tempergraph\.executors\.antigravity\s+import"
                    r"|import\s+tempergraph\.executors\.antigravity"
                    r"|from\s+\.antigravity\s+import|from\s+\.\s+import\s+[^\n]*\bantigravity\b)", re.M)


def test_module_exists() -> None:
    assert MODULE.is_file()


def test_nothing_else_imports_the_module() -> None:
    # AC 5, SSN-AC5
    offenders = []
    for path in SRC.rglob("*.py"):
        if path == MODULE:
            continue
        if IMPORT.search(path.read_text(encoding="utf-8")):
            offenders.append(path.relative_to(SRC).as_posix())
    assert offenders == []


def test_module_starts_no_process_and_reads_no_environment() -> None:
    # AC 5, SSN-AC5
    text = MODULE.read_text(encoding="utf-8")
    assert not re.search(r"\bsubprocess\b|\bos\.environ\b|\bgetenv\b|\bPATH\b|\bos\.system\b|expanduser|Path\.home", text)


def test_registry_and_constants_hold_no_antigravity() -> None:
    # AC 5, SSN-AC5
    assert default_registry().available() == ["claude"]
    assert "antigravity" not in SHIPPED_EXECUTORS
    assert EXECUTOR_NAMES == ("claude", "agent-sdk", "messages-api", "antigravity")


def test_change_note_says_no_user_visible_change() -> None:
    # AC 5, SSN-AC5
    notes = json.loads((SRC / "data" / "changelog" / "0.12.1.json").read_text(encoding="utf-8"))
    entry = next(e for e in notes["entries"] if e["line"].startswith("The engine reads Antigravity output lines"))
    assert (entry["kind"], entry["audience"], entry["surface"]) == ("behaviour", "integration", "capability")
    assert len(entry["line"].split()) <= 25
