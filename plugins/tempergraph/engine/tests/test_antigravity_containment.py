"""Containment of the Antigravity stream reader (SSN-AC5, task AC 5): reachable from nothing outside `executors/`."""

from __future__ import annotations

import json
import re
from pathlib import Path

from tempergraph.constants import EXECUTOR_NAMES, SHIPPED_EXECUTORS
from tempergraph.executors.registry import default_registry

SRC = Path(__file__).resolve().parents[1] / "src" / "tempergraph"
MODULE = SRC / "executors" / "antigravity.py"
IMPORT = re.compile(r"^\s*(?:from\s+tempergraph(?:\.executors)?(?:\.antigravity)?\s+import\s+[^\n]*\bantigravity\b"
                    r"|from\s+tempergraph\.executors\.antigravity\s+import|import\s+tempergraph\.executors\.antigravity"
                    r"|from\s+\.antigravity\s+import|from\s+\.\s+import\s+[^\n]*\bantigravity\b)", re.M)


def test_module_exists_and_nothing_imports_it() -> None:
    # SSN-AC5 / AC 5: the module exists and nothing that ships imports it
    assert MODULE.is_file()
    offenders = []
    for path in SRC.rglob("*.py"):
        if path == MODULE:
            continue
        in_executors = SRC / "executors" in path.parents
        reachable_from = (path.name in ("registry.py", "__init__.py") and in_executors) or not in_executors
        if reachable_from and IMPORT.search(path.read_text(encoding="utf-8")):
            offenders.append(str(path.relative_to(SRC)))
    assert offenders == []


def test_module_starts_no_process_and_reads_no_environment() -> None:
    text = MODULE.read_text(encoding="utf-8")
    assert not re.search(r"\bsubprocess\b|\bos\.environ\b|\bgetenv\b|\bPATH\b|\bshutil\.which\b|expanduser|Path\.home", text)


def test_registry_and_constants_hold_no_antigravity_executor() -> None:
    reg = default_registry()
    assert reg.available() == ["claude"]
    assert SHIPPED_EXECUTORS == ("claude",)
    # the name stays reserved in EXECUTOR_NAMES; it is shipped nowhere
    assert "antigravity" not in SHIPPED_EXECUTORS
    assert EXECUTOR_NAMES == ("claude", "agent-sdk", "messages-api", "antigravity")


def test_change_note_e0_12_1_15() -> None:
    doc = json.loads((SRC / "data" / "changelog" / "0.12.1.json").read_text(encoding="utf-8"))
    entry = next(e for e in doc["entries"] if e["id"] == "E0.12.1-15")
    assert entry["kind"] == "behaviour"
    assert entry["audience"] == "integration"
    assert entry["surface"] == "capability"
    assert len(entry["line"].split()) <= 25
