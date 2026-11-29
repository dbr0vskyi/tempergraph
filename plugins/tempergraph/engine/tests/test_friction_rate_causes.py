"""The `rate` mark of the cause catalog and `recovered` on `check_fail` findings (FRC-B16, FRC-B17)."""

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


CASES = [
    ("repaired", [entered(), chk("FAIL"), chk("PASS")], 1, True),
    ("ended in a pause", [entered(), chk("FAIL"), pause()], 1, False),
    ("pass at another item", [entered(), chk("FAIL", "x"), chk("PASS", "y")], 1, False),
    ("pass in the next visit", [entered(), chk("FAIL"), entered(), chk("PASS")], 1, False),
    ("second failure unrepaired", [entered(), chk("FAIL"), chk("PASS"), chk("FAIL")], 2, False),
    ("none, empty and 'none' are one item", [entered(), chk("FAIL", ""), chk("PASS", "none")], 1, True),
    ("item none and no item", [entered(), chk("FAIL", None), chk("PASS", "")], 1, True),
    ("lone failure", [chk("FAIL")], 1, False),
    ("two failures, one pass", [entered(), chk("FAIL"), chk("FAIL"), chk("PASS")], 2, True),
]


@pytest.mark.parametrize(("name", "recs", "count", "recovered"), CASES, ids=[c[0] for c in CASES])
def test_frc_ac17_recovered_on_a_check_fail_finding(name: str, recs: list[dict[str, Any]], count: int,
                                                    recovered: bool) -> None:  # FRC-AC17, AC 7
    f = cf(recs)
    assert f is not None and f["cause"] == "check_fail:a" and f["count"] == count
    assert f["recovered"] is recovered


def test_frc_ac17_an_environmental_failure_makes_no_finding_and_other_causes_gain_no_key() -> None:  # AC 7
    assert cf([entered(), chk("FAIL", environmental=True), chk("PASS")]) is None
    got = causes.derive([{"kind": "unit_entered", "unit": "a"},
                         {"kind": "pause", "unit": "b", "pause_kind": "escalation", "reason": "blocked"}])
    assert got and all("recovered" not in f for f in got)


def test_frc_ac17_the_threads_findings_line_carries_recovered(tmp_path: Path) -> None:  # FRC-AC17, AC 7
    spec = with_outcome_spec()
    root = tmp_path / "state"
    root.mkdir()
    log = tmp_path / "run.jsonl"
    log.write_text("", encoding="utf-8")
    for task, recs, want in (("R-1", [entered(), chk("FAIL"), chk("PASS")], True),
                             ("R-2", [entered(), chk("FAIL"), pause()], False)):
        row = {"thread_id": f"{spec.name}/{task}", "workflow": spec.name, "workflow_version": "v1", "exit_code": 0}
        (root / "ledger.jsonl").write_text(json.dumps({"kind": "run_segment", **row}) + "\n", encoding="utf-8")
        record_exit(root, spec, task, log, {}, row, seg=recs)
        (line,) = [x for x in read_findings(root, spec.name, task) if x["cause"].startswith("check_fail:")]
        assert line["recovered"] is want
