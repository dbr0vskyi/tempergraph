"""The `rate` mark of the cause catalog and the repeat class and signals of `check_fail` findings (FRC-B16, FRC-B17)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest

from tempergraph.improve import causes
from tempergraph.improve.record import read_findings, record_exit

from .test_improve import with_outcome_spec

SPEC = Path(__file__).resolve().parents[2] / "docs" / "specs" / "friction-causes.spec.md"
RATE = {"context_bloat", "idle_burn", "retry_same_path", "check_fail"}


def spec_rate_names() -> set[str]:
    text = SPEC.read_text(encoding="utf-8")
    body = text.split("### FRC-B16", 1)[1].split("###", 1)[0]
    line = next(x for x in body.splitlines() if x.startswith("WHEN"))
    return set(re.findall(r"`([a-z_]+)`", line.split("as `rate` causes", 1)[0]))


def test_frc_ac16_the_marked_causes_are_exactly_the_four_the_spec_names() -> None:  # FRC-AC16, AC 1
    marked = {name for name, c in causes.CAUSES.items() if c.rate}
    assert marked == RATE
    assert spec_rate_names() == marked  # a fifth marked cause fails here until the spec line names it
    for name in RATE:
        c = causes.CAUSES[name]
        assert (c.klass, c.side) == ("fault", "workflow") and c.remedy
    assert causes.cause_of("check_fail:code").rate is True
    assert causes.cause_of("idle_burn").rate is True
    assert causes.cause_of("answer_overrode:check").rate is False
    assert causes.cause_of("resume_no_progress").rate is False
    assert causes.cause_of("zz").rate is False


def chk(result: str, item: Any = None, unit: str = "a", **kw: Any) -> dict[str, Any]:
    r: dict[str, Any] = {"kind": "check", "unit": unit, "result": result, "environmental": False, **kw}
    if item is not None:
        r["item"] = item
    return r


def entered(unit: str = "a") -> dict[str, Any]:
    return {"kind": "unit_entered", "unit": unit}


def pause(item: Any = None, unit: str = "a") -> dict[str, Any]:
    r: dict[str, Any] = {"kind": "pause", "unit": unit, "pause_kind": "escalation", "reason": "check"}
    if item is not None:
        r["item"] = item
    return r


def cf(recs: list[dict[str, Any]]) -> dict[str, Any] | None:
    got = [f for f in causes.derive(recs) if f["cause"].startswith("check_fail:")]
    return got[0] if got else None


def gate(item: Any = None, changed: Any = True, verdict: str = "UNMET", token: str = "RETRY") -> dict[str, Any]:
    r: dict[str, Any] = {"kind": "gate", "unit": "a", "verdict": verdict, "token": token, "changed": changed}
    if item is not None:
        r["item"] = item
    return r


def done(item: Any = None) -> dict[str, Any]:
    return gate(item, True, "PROCEED", "PROCEED")


CASES = [
    ("repaired", [entered(), chk("FAIL"), gate(), chk("PASS"), done()], 1, "polish", {"repaired": 1}),
    ("ended in a pause", [entered(), chk("FAIL"), pause()], 1, "avoidable", {"paused": 1}),
    ("pass at another item", [entered(), chk("FAIL", "x"), gate("x"), chk("PASS", "y"), done("y")], 1,
     "undecided", {"unrecorded": 1}),
    ("pass in the next visit", [entered(), chk("FAIL"), gate(), entered(), chk("PASS")], 1,
     "undecided", {"unrecorded": 1}),  # RPC-B4: a later `unit_entered` is no pause; RPC-B9
    ("second failure unrepaired",
     [entered(), chk("FAIL"), gate(), chk("PASS"), gate(), chk("FAIL")], 2, "undecided",
     {"repaired": 1, "unrecorded": 1}),
    ("none, empty and 'none' are one item", [entered(), chk("FAIL", ""), gate(), chk("PASS", "none"), done()], 1,
     "polish", {"repaired": 1}),
    ("item none and no item", [entered(), chk("FAIL", None), gate(), chk("PASS", ""), done()], 1,
     "polish", {"repaired": 1}),
    ("lone failure", [chk("FAIL")], 1, "undecided", {"unrecorded": 1}),
    ("two failures, one pass", [entered(), chk("FAIL"), gate(), chk("FAIL"), gate(), chk("PASS"), done()], 2,
     "avoidable", {"repeated": 1, "repaired": 1}),
]


@pytest.mark.parametrize(("name", "recs", "count", "klass", "signals"), CASES, ids=[c[0] for c in CASES])
def test_frc_ac17_repeat_class_and_signals_on_a_check_fail_finding(
        name: str, recs: list[dict[str, Any]], count: int, klass: str, signals: dict[str, int]) -> None:
    # FRC-AC17, AC 7
    f = cf(recs)
    assert f is not None and f["cause"] == "check_fail:a" and f["count"] == count
    assert f["repeat_class"] == klass and f["signals"] == signals and "recovered" not in f


def test_frc_ac17_an_environmental_failure_makes_no_finding_and_other_causes_gain_no_key() -> None:  # AC 7
    assert cf([entered(), chk("FAIL", environmental=True), chk("PASS")]) is None
    got = causes.derive([{"kind": "unit_entered", "unit": "a"},
                         {"kind": "pause", "unit": "b", "pause_kind": "escalation", "reason": "blocked"}])
    assert got and all("repeat_class" not in f and "signals" not in f and "recovered" not in f for f in got)


def test_frc_ac17_the_threads_findings_line_carries_the_class_and_signals(tmp_path: Path) -> None:
    # FRC-AC17, AC 7
    spec = with_outcome_spec()
    root = tmp_path / "state"
    root.mkdir()
    log = tmp_path / "run.jsonl"
    log.write_text("", encoding="utf-8")
    for task, recs, want in (("R-1", [entered(), chk("FAIL"), gate(), chk("PASS"), done()], ("polish", {"repaired": 1})),
                             ("R-2", [entered(), chk("FAIL"), pause()], ("avoidable", {"paused": 1}))):
        row = {"thread_id": f"{spec.name}/{task}", "workflow": spec.name, "workflow_version": "v1", "exit_code": 0}
        (root / "ledger.jsonl").write_text(json.dumps({"kind": "run_segment", **row}) + "\n", encoding="utf-8")
        record_exit(root, spec, task, log, {}, row, seg=recs)
        (line,) = [x for x in read_findings(root, spec.name, task) if x["cause"].startswith("check_fail:")]
        assert (line["repeat_class"], line["signals"]) == want and "recovered" not in line
