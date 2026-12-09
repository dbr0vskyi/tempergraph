"""Task i134: the discovery step declares the engine's check preview, its prompt says when to ask and when to end, the
gate keeps every criterion and sizing, and `outcome.json` holds the five new criteria (ts-dis-preview,
ts-dis-previewed, ts-dis-pending, ts-dis-gate, ts-dis-mended). `AC <n>` are the task's."""

from __future__ import annotations

import importlib
import json
import re
import shutil
import time
from pathlib import Path
from typing import Any

from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts, run_check

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
checks = importlib.import_module("tgwf_temperspec.checks")
PROMPT = ROOT / "prompts" / "discovery.md"
PASSING = ROOT / "evals" / "checks" / "discovery" / "must-pass" / "2-new-spec"
HAND = "docs/tasks/i1.handoff.md"
NEW = ("ts-dis-preview", "ts-dis-previewed", "ts-dis-pending", "ts-dis-gate", "ts-dis-mended")
# The rows `outcome.json` holds for the discovery gate on the trunk: id -> (severity, verified_by, check verifier).
CHECK = "tgwf_temperspec.checks:discovery_check"
TRUNK: dict[str, tuple[str, str, str | None]] = {
    "ts-dis-form": ("blocker", "check", CHECK), "ts-dis-budget": ("blocker", "check", CHECK),
    "ts-dis-over": ("blocker", "check", CHECK), "ts-dis-names": ("blocker", "check", CHECK),
    "ts-dis-links": ("blocker", "check", CHECK), "ts-dis-ruleread": ("blocker", "check", CHECK),
    "ts-dis-commit": ("blocker", "check", CHECK), "ts-dis-gaps": ("blocker", "judge", None),
    "ts-dis-behaviour": ("blocker", "judge", None), "ts-dis-named": ("blocker", "check", CHECK),
    "ts-dis-literal": ("warning", "check", CHECK), "ts-dis-wording": ("warning", "check", CHECK),
    "ts-dis-specname": ("blocker", "check", CHECK), "ts-dis-depends": ("warning", "check", CHECK),
    "ts-dis-adrform": ("blocker", "check", CHECK), "ts-dis-adrbody": ("blocker", "check", CHECK),
    "ts-dis-adrpointer": ("blocker", "check", CHECK),
    "ts-dis-adrlead": ("warning", "check", CHECK),
    "ts-dis-adrspecs": ("blocker", "check", CHECK),
    "ts-dis-adrpair": ("warning", "check", CHECK),
    "ts-dis-adrunread": ("warning", "check", CHECK),
    "ts-dis-general": ("blocker", "judge", None), "ts-dis-scope": ("warning", "judge", None),
    "ts-dis-reading": ("blocker", "check", CHECK), "ts-dis-uncertain": ("blocker", "check", CHECK),
    "ts-dis-answered": ("blocker", "check", CHECK),
    "ts-dis-architectural": ("blocker", "check", CHECK), "ts-dis-conflict": ("blocker", "check", CHECK),
    "ts-dis-narrow": ("warning", "check", CHECK),
}


def _prompt() -> str:
    return " ".join(PROMPT.read_text(encoding="utf-8").split())


def _rows() -> dict[str, dict[str, Any]]:
    data = json.loads((ROOT / "outcome.json").read_text(encoding="utf-8"))
    return _find_group(data)


def _find_group(node: Any) -> dict[str, dict[str, Any]]:
    if isinstance(node, dict):
        if isinstance(node.get("discovery"), dict) and "criteria" in node["discovery"]:
            return {c["id"]: c for c in node["discovery"]["criteria"]}
        for v in node.values():
            found = _find_group(v)
            if found:
                return found
    return {}


def test_the_discovery_step_declares_the_preview_and_its_prompt_says_when_to_ask_and_end() -> None:
    # AC 4, ts-dis-preview (CHK-B17)
    step = SPEC.units["discovery"].step
    assert step is not None and step.self_check is True
    text = _prompt().lower()
    assert "after the last document and the hand-off are written" in text
    assert "no failing finding" in text and "its limit for the attempt" in text
    assert "status | criterion | place | message | fix" in text
    assert "`maybe` line is a lead and no failure" in text
    assert "no shell except the check preview" in text
    assert "run it with the shell tool" in text
    assert "this step has no shell:" not in text
    for phrase in checks.PROMPT_SAYS["ts-dis-preview"][1]:
        assert phrase in text, phrase
    assert checks.PROMPT_SAYS["ts-dis-preview"][0] == "discovery.md"


def test_the_gate_check_fails_when_the_prompt_lacks_a_preview_phrase(tmp_path: Path, monkeypatch: Any) -> None:
    # AC 4, ts-dis-preview
    fake = tmp_path / "prompts"
    fake.mkdir()
    (fake / "discovery.md").write_text(_prompt().lower().replace("a `maybe` line is a lead and no failure", ""),
                                       encoding="utf-8")
    monkeypatch.setattr(checks, "PROMPTS", fake)
    found = checks._prompt_says("ts-dis-preview")
    assert [f.criterion for f in found if f.status == "fail"] == ["ts-dis-preview"]


def test_the_step_and_the_judge_keep_their_sizing() -> None:
    # AC 4, ts-dis-gate
    step = SPEC.units["discovery"].step
    assert step is not None
    assert (step.model, step.session_options.effort, step.timeout_s) == ("medium", "max", 3600)
    judge = SPEC.units["discovery"].gate.judge
    assert (judge.model, judge.session_options.effort) == ("medium", "high")


def test_no_trunk_criterion_is_dropped_lowered_or_moved() -> None:
    # AC 4, ts-dis-gate
    rows = _rows()
    for cid, (severity, by, check) in TRUNK.items():
        row = rows[cid]
        assert (row["severity"], row["verified_by"]) == (severity, by), cid
        if check:
            assert row["verifier"]["check"] == check, cid
        else:
            assert "check" not in row["verifier"], cid


def test_a_preview_grades_each_criterion_as_the_gate_does(tmp_path: Path) -> None:
    # AC 4, ts-dis-gate
    for f in sorted(p for p in PASSING.rglob("*") if p.is_file()):
        target = tmp_path / f.relative_to(PASSING)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, target)
    hand = tmp_path / "handoff.md"
    if hand.exists():
        (tmp_path / HAND).parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(hand), tmp_path / HAND)

    changed = tuple(sorted(p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*.md")))

    def graded(preview: bool) -> dict[str, str]:
        ctx = CheckContext(unit="discovery", workdir=tmp_path, request={"task_id": "i1"},
                           artifacts={"discovery": {} if preview else {"handoff": HAND}},
                           git=GitFacts(changed_paths=changed, clean=True), allow=SPEC.allow_commands,
                           out_dir=tmp_path.parent / f"{tmp_path.name}.out", deadline_at=time.monotonic() + 60,
                           preview=preview)
        return {f.criterion: f.status for f in run_check(SPEC.units["discovery"].gate, ctx)[0].findings
                if f.criterion not in ("ts-dis-previewed", "ts-dis-pending", "ts-dis-gate", "ts-dis-mended",
                                       "ts-dis-commit")}

    assert graded(True) == graded(False)


def _spec_line(cid: str) -> str:
    for line in (ROOT / "docs" / "specs" / "discovery.spec.md").read_text(encoding="utf-8").splitlines():
        m = re.match(rf"^- \[[ x]\] {re.escape(cid)} (.*)$", line)
        if m:
            return m.group(1)
    raise AssertionError(cid)


def test_outcome_holds_the_five_new_criteria_with_the_spec_text() -> None:
    # AC 5, ts-dis-preview, ts-dis-previewed, ts-dis-pending, ts-dis-gate, ts-dis-mended
    rows = _rows()
    for cid in NEW:
        row = rows[cid]
        assert row["verified_by"] == "check" and row["verifier"]["check"] == CHECK, cid
        assert row["text"] == _spec_line(cid), cid
    ids = list(rows)
    assert ids.index("ts-dis-narrow") < ids.index("ts-dis-preview")


def test_the_decision_record_rows_hold_the_spec_text_in_order() -> None:
    # AC 4, ts-dis-adrform, ts-dis-adrbody, ts-dis-adrlead
    rows = _rows()
    for cid in ("ts-dis-adrform", "ts-dis-adrbody", "ts-dis-adrpointer", "ts-dis-adrlead"):
        assert rows[cid]["text"] == _spec_line(cid), cid
    ids = list(rows)
    assert ids.index("ts-dis-adrform") + 1 == ids.index("ts-dis-adrbody")
    assert ids.index("ts-dis-adrbody") + 1 == ids.index("ts-dis-adrpointer")


def test_the_answered_row_follows_the_uncertain_row_and_both_hold_the_spec_text() -> None:
    # AC 3, ts-dis-answered, ts-dis-uncertain
    rows = _rows()
    for cid in ("ts-dis-uncertain", "ts-dis-answered"):
        assert rows[cid]["text"] == _spec_line(cid), cid
        assert rows[cid]["check_method"].strip(), cid
    ids = list(rows)
    assert ids.index("ts-dis-uncertain") + 1 == ids.index("ts-dis-answered")


def test_the_spec_side_and_pair_rows_hold_the_spec_text_and_a_check_method() -> None:
    # AC 3, AC 4, ts-dis-adrspecs, ts-dis-adrpair, ts-dis-adrunread, ts-dis-adrpointer
    rows = _rows()
    for cid in ("ts-dis-adrspecs", "ts-dis-adrpair", "ts-dis-adrunread", "ts-dis-adrpointer"):
        assert rows[cid]["text"] == _spec_line(cid), cid
        assert rows[cid]["check_method"].strip(), cid
    assert rows["ts-dis-adrspecs"]["severity"] == "blocker"
    assert rows["ts-dis-adrpair"]["severity"] == rows["ts-dis-adrunread"]["severity"] == "warning"


def test_the_outcome_record_holds_an_authored_revision_for_the_preview_criteria() -> None:
    # ts-dis-preview, ts-dis-previewed, ts-dis-pending, ts-dis-gate, ts-dis-mended
    doc = json.loads((ROOT / "outcome.json").read_text(encoding="utf-8"))
    entry = next((r for r in doc["revisions"] if "issue 134" in r.get("note", "")), None)
    assert entry is not None and entry["origin"] == "authored" and entry["revision"] > 34
    assert all(cid in entry["note"] for cid in NEW)
    assert doc["revision"] == doc["revisions"][-1]["revision"] >= entry["revision"]
