"""The loop's spend is kept and shown by kind of work: `judges`, `reviews`, `analyses`, `proposals`, `trials`, reported
and estimated apart, in a child's `loop_summary`, in `report --loop`, and in the output of an exit whose loop ran
inline (spec `loop-limits` LLIM-AC7, `self-improvement` SIL-AC78, SIL-AC79; AC 2). Stand-in sessions only."""

# ruff: noqa: F811 - the fixture `own_pkg` is imported from the file that defines it
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.executors.standins import answer, standin
from tempergraph.improve import autonomy, child, loop_report
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.store.layout import now_iso, state_root_path

from .test_loop_child import fake_clock, loop_rows, retry_ticket, spent, summary_of
from .test_loop_own_proposals import WF, drafting, finding, judged, proposer, ticket
from .test_loop_own_proposals import pkg as own_pkg  # noqa: F401 - a fixture
from .test_loop_summary import inline_exit
from .test_review_budget import NONE_FOUND, build_run
from .test_run import registry

KINDS = ("judges", "reviews", "analyses", "proposals", "trials")


def test_ac2_llim_ac7_a_review_that_is_retried_is_counted_under_reviews_and_not_under_judges(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # AC 2, LLIM-AC7, SIL-AC78
    monkeypatch.setenv("TEMPERGRAPH_LOOP", "detached")
    c = fake_clock(monkeypatch)
    build_run(tmp_path, "S-1", 1)
    ex = standin("claude", judges=[spent(c.now + 3600, cost=0.10), answer(NONE_FOUND, cost=0.10, session_id="again")])
    child.process(retry_ticket(tmp_path, "S-1"), registry(ex), MemoryCodeHost())
    spend = summary_of(tmp_path, "S-1")["spend"]
    assert set(spend) == {"reviews"}  # SIL-B66: a kind that cost nothing is left out; the review's cost is no judge's
    assert spend["reviews"]["reported"] == pytest.approx(0.20)


def test_ac2_sil_b66_a_child_that_spent_nothing_holds_an_empty_spend(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # AC 2, SIL-AC78 (SIL-B66)
    monkeypatch.setenv("TEMPERGRAPH_LOOP", "detached")
    build_run(tmp_path, "S-3", 1)
    child.process({**retry_ticket(tmp_path, "S-3"), "review": "off"}, registry(standin("claude")), MemoryCodeHost())
    assert summary_of(tmp_path, "S-3")["spend"] == {}


def test_ac2_llim_ac7_a_review_cap_that_is_reached_still_shows_the_kinds_and_what_it_held_back(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # AC 2, LLIM-AC7, SIL-AC78
    monkeypatch.setenv("TEMPERGRAPH_LOOP", "detached")
    build_run(tmp_path, "S-2", 6)
    ex = standin("claude", judges=[answer(NONE_FOUND, cost=0.10, session_id=f"r{i}") for i in range(6)])
    t = {**retry_ticket(tmp_path, "S-2"), "limits": {"review_run_cap_usd": 0.25}}
    child.process(t, registry(ex), MemoryCodeHost())
    spend = summary_of(tmp_path, "S-2")["spend"]
    assert set(spend) == {"reviews"} and spend["reviews"]["reported"] == pytest.approx(0.20)
    held = [r for r in loop_rows(tmp_path, "S-2") if r["kind"] == "review_skipped" and r["reason"] == "budget"]
    assert held  # the cap was reached and still records what it held back


def test_ac2_llim_ac7_the_report_shows_proposal_judge_and_analysis_spend_each_under_its_kind(
        repo: Path, own_pkg: Path) -> None:  # AC 2, LLIM-AC7, SIL-AC78
    finding(repo, "T-1")
    out = autonomy.act(ticket(repo, own_pkg), registry(proposer(step=drafting(0.40), judges=[judged(0.10)])),
                       MemoryCodeHost(), state_root_path(repo) / "l.jsonl")
    assert out["spend"]["proposals"]["reported"] == pytest.approx(0.50)  # the proposer and its judge together
    assert out["spend"]["trials"] == {"reported": 0.0, "estimated": 0.0}
    root = state_root_path(repo)
    folder = root / "improve" / "analyses"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "a1.json").write_text(json.dumps({"workflow": WF, "at": now_iso(), "spend": {
        "sessions": 1, "reported_cost_usd": 0.40, "estimated_cost_usd": 0.0}}))
    (folder / "a2.json").write_text(json.dumps({"workflow": WF, "at": now_iso(), "spend": {
        "sessions": 1, "reported_cost_usd": 0.0, "estimated_cost_usd": 0.07}}))
    doc = loop_report.report(root, [WF], None)
    (w,) = doc["workflows"]
    s = w["loop_spend"]
    assert list(s) == list(KINDS)
    assert s["proposals"]["reported"] == pytest.approx(0.50) and s["judges"] == {"reported": 0.0, "estimated": 0.0}
    assert s["analyses"] == {"reported": 0.4, "estimated": 0.07}  # reported and estimated stay apart
    assert s["reviews"] == s["trials"] == {"reported": 0.0, "estimated": 0.0}
    assert w["proposal_volume"]["cost_usd"] == pytest.approx(0.97)
    line = next(ln for ln in loop_report.text(doc).splitlines() if ln.startswith("  spend:"))
    assert all(k in line for k in KINDS)


def test_ac2_llim_ac7_an_inline_exit_names_the_loops_spend_only_when_it_is_not_zero(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # AC 2, LLIM-AC7, SIL-AC79
    def spend(judges: float, reviews: float = 0.0) -> dict[str, Any]:
        paid = {"judges": judges, "reviews": reviews}
        return {k: {"reported": v, "estimated": 0.0} for k, v in paid.items() if v > 0}  # as a child writes it

    quiet = {"recorded": 0, "filed": 0, "top": [], "review_failed": {}, "sent": [], "waiting": 0, "withheld": 0}
    code, doc, err = inline_exit(repo, monkeypatch, "P-1", {**quiet, "spend": spend(0.30)})
    assert code == 0, err
    assert "loop spent 0.30 USD with 0.30 USD for judges\n" in err  # a kind that cost nothing is not named
    assert doc["loop"]["spend"]["judges"]["reported"] == 0.30 and doc["loop"]["spend"]["total_usd"] == 0.30
    code, doc, err = inline_exit(repo, monkeypatch, "P-4", {**quiet, "spend": spend(0.50, 1.00)})
    assert code == 0, err  # SIL-AC79: the total and the cost of each kind
    assert "loop spent 1.50 USD with 0.50 USD for judges and 1.00 USD for reviews\n" in err
    assert doc["loop"]["spend"]["total_usd"] == 1.5
    code, doc, err = inline_exit(repo, monkeypatch, "P-2", {**quiet, "spend": spend(0.0)})
    assert code == 0 and "loop spent" not in err and "spend" not in (doc.get("loop") or {})
    code, doc, err = inline_exit(repo, monkeypatch, "P-3", {**quiet, "spend": spend(0.30)}, mode="detached")
    assert code == 0 and "loop spent" not in err and "spend" not in (doc.get("loop") or {})
