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


ALLOWED = {"executors/antigravity_executor.py", "executors/optin.py"}  # EXI-AC19: the executor and the opt-in only
EXECUTOR_IMPORT = re.compile(r"antigravity_executor\b")


def test_nothing_else_imports_the_module() -> None:
    # AC 5, SSN-AC5; EXI-AC19
    offenders = []
    for path in SRC.rglob("*.py"):
        if path == MODULE or path.relative_to(SRC).as_posix() in ALLOWED:
            continue
        if IMPORT.search(path.read_text(encoding="utf-8")):
            offenders.append(path.relative_to(SRC).as_posix())
    assert offenders == []


def test_only_the_opt_in_reaches_the_executor_class_EXI_AC19() -> None:
    # no command or run module imports the class: they call `executors/optin.py`, which registers it for a chosen run
    offenders = [p.relative_to(SRC).as_posix() for p in SRC.rglob("*.py")
                 if p.relative_to(SRC).parts[0] != "executors" and EXECUTOR_IMPORT.search(p.read_text(encoding="utf-8"))]
    assert offenders == []
    assert (SRC / "executors" / "optin.py").is_file()


def test_module_starts_no_process_and_reads_no_environment() -> None:
    # AC 5, SSN-AC5
    text = MODULE.read_text(encoding="utf-8")
    assert not re.search(r"\bsubprocess\b|\bos\.environ\b|\bgetenv\b|\bPATH\b|\bos\.system\b|expanduser|Path\.home", text)


def test_registry_and_constants_hold_no_antigravity() -> None:
    # AC 5, SSN-AC5
    assert default_registry().available() == ["claude"]
    assert "antigravity" not in SHIPPED_EXECUTORS
    assert EXECUTOR_NAMES == ("claude", "agent-sdk", "messages-api", "antigravity")


COMMAND_MODULE = SRC / "executors" / "antigravity_command.py"
COMMAND_IMPORT = re.compile(r"^\s*(?:from\s+tempergraph(?:\.executors)?(?:\.antigravity_command)?\s+import\s+[^\n]*\bantigravity_command\b"
                            r"|from\s+tempergraph\.executors\.antigravity_command\s+import"
                            r"|import\s+tempergraph\.executors\.antigravity_command"
                            r"|from\s+\.antigravity_command\s+import|from\s+\.\s+import\s+[^\n]*\bantigravity_command\b)", re.M)


def test_command_module_is_reachable_from_nothing_outside_executors_AGC_AC1() -> None:
    # AGC-AC1; AC 12
    assert COMMAND_MODULE.is_file()
    offenders = []
    for path in SRC.rglob("*.py"):
        if path == COMMAND_MODULE or "executors" in path.relative_to(SRC).parts[:1]:
            continue
        if COMMAND_IMPORT.search(path.read_text(encoding="utf-8")):
            offenders.append(path.relative_to(SRC).as_posix())
    assert offenders == []


def test_command_module_starts_no_process_and_reads_no_environment_AGC_AC1() -> None:
    # AGC-AC1; AC 12
    text = COMMAND_MODULE.read_text(encoding="utf-8")
    assert not re.search(r"\bsubprocess\b|\bos\.environ\b|\bgetenv\b|\bPATH\b|\bos\.system\b|expanduser|Path\.home", text)


def test_the_command_builder_registers_nothing_AGC_AC1() -> None:
    # AGC-AC1; AC 12
    assert default_registry().available() == ["claude"]
    assert "antigravity" not in SHIPPED_EXECUTORS
    assert EXECUTOR_NAMES == ("claude", "agent-sdk", "messages-api", "antigravity")


def test_one_change_note_says_the_builder_changes_nothing_a_user_sees_AGC_AC1() -> None:
    # AGC-AC1
    notes = [json.loads(f.read_text(encoding="utf-8")) for f in sorted((SRC / "data" / "changelog").glob("*.json"))]
    (entry,) = [e for n in notes for e in n.get("entries", []) if "AGC-AC1" in e.get("proof", [])]
    assert (entry["kind"], entry["audience"], entry["surface"], entry["breaking"]) == (
        "behaviour", "integration", "capability", False)
    assert len(entry["line"].split()) <= 25
    assert "no user-visible" in entry["line"]
    assert entry["migrate"]["action"] == "none"
    assert "no registered executor" in entry["migrate"]["reason"]


def test_rule_denied_is_a_class_of_the_executor_only_and_five_fields_stay_false_AC12() -> None:
    # EAG-AC17; AC 7; AC 12
    from typing import Literal, get_args, get_origin

    from tempergraph import contracts
    from tempergraph.executors import antigravity as agy
    from tempergraph.executors.capabilities import ANTIGRAVITY

    assert "rule_denied" in agy.CLASSES
    error_kinds = set(get_args(contracts.ErrorKind))
    assert error_kinds and "rule_denied" not in error_kinds
    closed = [v for v in vars(contracts).values() if get_origin(v) is Literal]
    assert contracts.ErrorKind in closed
    for literal in closed:
        assert "rule_denied" not in get_args(literal)
    for flag in ("step_allow_rules", "restricts_judge_tools", "enforces_step_tools", "isolates_user_config", "judge_mcp"):
        assert getattr(ANTIGRAVITY, flag) is False, flag


def test_change_note_says_no_user_visible_change() -> None:
    # AC 5, SSN-AC5
    notes = json.loads((SRC / "data" / "changelog" / "0.12.1.json").read_text(encoding="utf-8"))
    entry = next(e for e in notes["entries"] if e["line"].startswith("The engine reads Antigravity output lines"))
    assert (entry["kind"], entry["audience"], entry["surface"]) == ("behaviour", "integration", "capability")
    assert len(entry["line"].split()) <= 25
