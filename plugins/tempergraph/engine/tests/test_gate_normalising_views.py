"""The check preview reports a normalising step's repairs and refusals and changes nothing (NRM-B11, NRM-B12, NRM-AC9)."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any

from tempergraph.api import CheckFinding, CheckResult, Gate, Normalise
from tempergraph.run import checks as checkmod
from tempergraph.run import selfcheck

from .conftest import hash_tree

STATE = "state"


def ok_check(ctx: Any) -> CheckResult:
    return CheckResult(result="PASS", findings=[CheckFinding(status="pass", message="fine")])


def strip_ends(text: str) -> str:
    return "\n".join(line.rstrip() for line in text.split("\n"))


def strip_and_drop(text: str) -> str:
    lines = [line.rstrip() for line in text.split("\n")]
    del lines[1]
    return "\n".join(lines)


def lines_of(text: str) -> Any:
    return [line.rstrip() for line in text.split("\n")]


def _ticket(tmp_path: Path, repair: Any, artifacts: dict[str, Any]) -> tuple[Path, str]:
    root = tmp_path / STATE
    gate = Gate(check=ok_check, normalise=[Normalise(name="trim", artifact="doc", repair=repair, extract=lines_of)])
    ctx = checkmod.CheckContext(unit="draft", workdir=tmp_path, request={}, attempt=2, artifacts=artifacts)
    ticket = selfcheck.issue(root, gate, ctx, thread="demo/S-1", limit=3)
    return root, ticket


def _state(root: Path) -> dict[str, str]:
    return {k: v for k, v in hash_tree(root).items() if "tickets/" not in k}


def _preview(root: Path, ticket: str) -> str:
    out = io.StringIO()
    assert selfcheck.run(root, ticket, out) == 0
    return out.getvalue()


def test_nrm_ac9_a_retry_preview_prints_one_line_for_a_repair_and_changes_nothing(tmp_path: Path) -> None:
    f = tmp_path / "doc.md"
    f.write_bytes(b"a\nb\nc\nd  \ne  \nf\n")
    root, ticket = _ticket(tmp_path, strip_ends, {"draft": {"doc": "doc.md"}})
    before_state, before_bytes = _state(root), f.read_bytes()
    text = _preview(root, ticket)
    assert "  pass | - | - | fine" in text  # the check's own findings stay
    assert text.count("repair") == text.count("repair: trim | doc | place 4 | count 2") == 1
    assert text.index("fine") < text.index("repair: trim")
    again = _preview(root, ticket)
    assert again.count("repair: trim | doc | place 4 | count 2") == 1  # the file is as it was, so the same line
    assert f.read_bytes() == before_bytes and _state(root) == before_state
    assert not list(tmp_path.rglob("run.jsonl")) and not list(tmp_path.glob(".repair-*"))


def test_nrm_ac9_a_first_attempt_with_no_file_artifact_prints_no_repair_line(tmp_path: Path) -> None:
    root, ticket = _ticket(tmp_path, strip_ends, {})
    assert "repair" not in _preview(root, ticket)


def test_nrm_ac9_a_refusal_line_names_the_reason(tmp_path: Path) -> None:
    f = tmp_path / "doc.md"
    f.write_bytes(b"a\nb  \nc\n")
    root, ticket = _ticket(tmp_path, strip_and_drop, {"draft": {"doc": "doc.md"}})
    before_state = _state(root)
    text = _preview(root, ticket)
    assert "repair refused (meaning): trim | doc | place 2 | count 1" in text
    assert f.read_bytes() == b"a\nb  \nc\n" and _state(root) == before_state
