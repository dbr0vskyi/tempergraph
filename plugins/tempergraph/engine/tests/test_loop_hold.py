"""A finding that one run saw and no rule names is held `one_run`; a second run, a rule or an engine fault of the outcome
lens files it (HLF-AC1, HLF-AC2, HLF-AC3; task f12, AC 1)."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from tempergraph.executors.standins import standin
from tempergraph.improve import child, filing, hold, record
from tempergraph.improve.codehost import MemoryCodeHost

from .test_answer_filing import seed
from .test_filing import finding
from .test_loop_child import judge_says, loop_rows
from .test_loop_issues import section
from .test_loop_remedy_rules import DECLARED, START, judged
from .test_run import registry

CAUSE = "judge_blocked:c1"
NOW = datetime(2026, 12, 15, tzinfo=UTC)
AT = (NOW - timedelta(days=2)).isoformat(timespec="seconds")


def run(root: Path, host: MemoryCodeHost, n: int, cause: str = CAUSE, **kw: Any) -> dict[str, Any]:
    ticket = seed(root, n, cause, **{k: v for k, v in kw.items() if k in ("rows", "side", "count")})
    ticket.update({k: v for k, v in kw.items() if k in ("declared",)})
    return child.process(ticket, registry(standin("claude", judges=[judge_says(0.9)] * 2)), host)


def reasons(out: dict[str, Any]) -> list[str]:
    return [str(r.get("reason") or r["op"]) for r in out["results"]]


def test_hlf_ac1_one_thread_in_two_segments_is_held_and_a_second_thread_opens_one_issue(tmp_path: Path) -> None:
    # HLF-AC1; AC 1
    root, host = tmp_path / ".tempergraph", MemoryCodeHost()
    out = run(root, host, 1, rows=2)
    assert reasons(out) == ["one_run"] and not host.issues and not host.comments
    assert len(record.read_findings(root, "demo", "F-1")) == 2  # a held finding stays recorded
    out = run(root, host, 2)
    assert [r["op"] for r in out["results"]] == ["filed"] and len(host.issues) == 1


def test_hlf_ac1_a_thread_and_its_rerun_are_one_run(tmp_path: Path) -> None:  # HLF-AC1; AC 1
    root, host = tmp_path / ".tempergraph", MemoryCodeHost()
    run(root, host, 1)
    seed(root, 2, CAUSE)
    start = {"kind": "run_started", "rerun_of": {"thread": "demo/F-1"}}
    (root / "runs" / "demo" / "F-2" / "run.jsonl").write_text(json.dumps(start) + "\n")
    out = run(root, host, 2)
    assert reasons(out) == ["one_run"] and not host.issues


def test_hlf_ac1_a_judged_friction_finding_of_one_run_is_held_and_a_rule_files_it(tmp_path: Path) -> None:
    # HLF-AC1, HLF-AC2
    root, host = tmp_path / ".tempergraph", MemoryCodeHost()
    out = run(root, host, 1)
    assert reasons(out) == ["one_run"] and not host.issues and not host.comments
    ticket = seed(root, 2, "loop_budget_spent")
    ticket["declared"] = DECLARED
    records = [START, {"kind": "budget", "unit": "draft", "counter": "loops:draft", "used": 1, "limit": 1},
               judged("c1"), judged("c2")]
    (root / "runs" / "demo" / "F-2" / "run.jsonl").write_text("".join(json.dumps(r) + "\n" for r in records))
    out = child.process(ticket, registry(standin("claude", judges=[judge_says(0.9)])), host)
    assert [r["op"] for r in out["results"]] == ["filed"] and len(host.issues) == 1  # one run, a rule names it
    assert section(str(host.issues[0]["body"]), "## Suggested remedy").startswith("`loop_budget_blockers_differ`")
    assert any(r["kind"] == "issue_filed" for r in loop_rows(root, "F-2"))


def test_hlf_ac1_review_and_cost_findings_of_one_run_are_held(tmp_path: Path) -> None:  # HLF-AC1; AC 1
    review = finding(cause="review_repeat", lens="review", thread="demo/T-1", at=AT, fingerprint="fp-review")
    cost = finding(cause="cost_cap", lens="cost", thread="demo/T-1", at=AT, fingerprint="fp-cost", files=True,
                   figures={"share": None})
    for f, lens in ((review, "review"), (cost, "cost")):
        d = filing.decide(filing.Candidate(finding=f, lens=lens), [], "team/notes", NOW)
        assert d.action == "file"
        held = hold.apply(d, [], {}, NOW)
        assert (held.action, held.reason) == ("record", "one_run")
        again = {**f, "thread": "demo/T-2"}
        d2 = filing.decide(filing.Candidate(finding=again, lens=lens), [f], "team/notes", NOW)
        assert hold.apply(d2, [f], {}, NOW).action == "file"


def test_hlf_ac1_a_review_repeat_recorded_at_the_third_run_files_at_the_fourth(tmp_path: Path) -> None:  # HLF-AC1; AC 1
    f = [finding(cause="review_repeat", lens="review", thread=f"demo/T-{n}", at=AT, fingerprint="fp-r") for n in range(1, 5)]
    third = filing.decide(filing.Candidate(finding=f[2], lens="review"), f[:2], "team/notes", NOW)
    assert hold.apply(third, f[:2], {}, NOW).action == "file"  # two earlier runs saw it
    alone = filing.decide(filing.Candidate(finding=f[3], lens="review"), [], "team/notes", NOW)
    assert hold.apply(alone, [], {}, NOW).reason == "one_run"
    fourth = filing.decide(filing.Candidate(finding=f[3], lens="review"), f[:3], "team/notes", NOW)
    assert hold.apply(fourth, f[:3], {}, NOW).action == "file"


def test_hlf_ac3_an_outcome_engine_fault_of_one_run_files_and_a_friction_one_is_held(tmp_path: Path) -> None:
    # HLF-AC3
    out_f = finding(cause="outcome_fault", side="engine", thread="demo/T-1", at=AT, fingerprint="fp-o")
    d = filing.decide(filing.Candidate(finding=out_f, lens="outcome", calibrated=True), [], "team/notes", NOW)
    assert d.action == "file" and hold.apply(d, [], {}, NOW).action == "file"
    root, host = tmp_path / ".tempergraph", MemoryCodeHost()
    out = run(root, host, 1, side="engine")
    assert reasons(out) == ["one_run"] and not host.issues
