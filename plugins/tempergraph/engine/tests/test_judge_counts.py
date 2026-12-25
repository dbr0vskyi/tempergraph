"""How each judge behaves, counted from run logs and printed by `report --judges` (JBC-AC1 to JBC-AC5, JBC-AC8).

Run logs are written by hand in the real line shape; no model is called and no code host is read."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from tempergraph.improve import judge_counts
from tempergraph.store.layout import state_root_path

from .test_cli import cli

WF = "demo"
NOW = datetime.now(UTC)


def ts(days: float = 0.0) -> str:
    return (NOW - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")


def judgement(unit: str, grades: dict[str, str], *, attempt: int = 1, item: str | None = None, days: float = 0.0,
              blockers: tuple[str, ...] = (), decided: tuple[str, ...] = (), **extra: Any) -> dict[str, Any]:
    statuses: list[dict[str, Any]] = [{"id": d, "status": "MET"} for d in decided]  # the check's, with no `n`
    statuses += [{"n": i, "id": c, "status": s} for i, (c, s) in enumerate(grades.items(), 1)]
    return {"kind": "judgement", "unit": unit, "item": item, "attempt": attempt, "statuses": statuses,
            "blockers": list(blockers), "ts": ts(days), **extra}


def pause(unit: str, reason: str, *, item: str | None = None, days: float = 0.0) -> dict[str, Any]:
    kind = "budget" if reason == "retry_budget" else "breakpoint" if reason == "breakpoint" else "escalation"
    return {"kind": "pause", "unit": unit, "item": item, "pause_kind": kind, "reason": reason, "ts": ts(days)}


def gate(unit: str) -> dict[str, Any]:
    return {"kind": "gate", "unit": unit, "item": None, "verdict": "RETRY", "token": "RETRY", "ts": ts(0)}


def human(unit: str, reason: str | None, *, item: str | None = None, days: float = 0.0) -> dict[str, Any]:
    return {"kind": "human", "unit": unit, "item": item, "decision": "retry", "operator_reason": reason, "ts": ts(days)}


def thread(root: Path, task: str, *records: dict[str, Any]) -> None:
    folder = root / "runs" / WF / task
    folder.mkdir(parents=True, exist_ok=True)
    lines = [{"kind": "run_started", "ts": ts(0), "seq": 1}]
    lines += [{**r, "seq": i + 2, "thread_id": f"{WF}/{task}", "segment": 0} for i, r in enumerate(records)]
    (folder / "run.jsonl").write_text("".join(json.dumps(x) + "\n" for x in lines), encoding="utf-8")


def by(rows: list[dict[str, Any]]) -> dict[tuple[str, str], dict[str, Any]]:
    return {(r["gate"], r["criterion"]): r for r in rows}


def fig(row: dict[str, Any], name: str) -> tuple[int, int]:
    return row[name]["count"], row[name]["of"]


def report(repo: Path, *window: str, workflow: str = WF) -> dict[str, Any]:
    """`report --judges <workflow> [window] --json` over the repository's state root."""
    code, doc, err = cli(repo, None, "report", "--judges", workflow, *window, "--json")
    assert code == 0, err
    return dict(doc)


def test_one_row_per_gate_and_criterion_with_graded_and_statuses_jbc_ac1(repo: Path) -> None:
    """JBC-AC1: rows of two gates, a check-decided criterion in none, the window, a re-read counted once."""
    root = state_root_path(repo)
    for i, s in enumerate(["MET", "MET", "UNMET", "PARTIAL", "N/A"]):
        thread(root, f"t{i}", judgement("a", {"c1": s}, decided=("chk",)))
    thread(root, "tb", judgement("b", {"c1": "MET"}))
    thread(root, "old", judgement("a", {"c1": "UNMET"}, days=8))
    thread(root, "rr", judgement("a", {"c2": "MET"}, reread={"criteria": ["c2"], "gap": False,
                                                              "first": {"c2": "PARTIAL"}}))
    doc = report(repo)
    assert doc["window"] == "30d"
    (p,) = [p for p in doc["params"] if p["name"] == "judge_counts.min_cases"]
    assert (p["value"], p["provenance"]) == (10, "default_no_data")
    got = by(doc["rows"])
    assert set(got) == {("a", "c1"), ("a", "c2"), ("b", "c1")}  # no row for the criterion only the check decided
    a1 = got[("a", "c1")]
    assert a1["graded"] == 6
    assert a1["statuses"] == {"MET": 2, "UNMET": 2, "PARTIAL": 1, "UNVERIFIABLE": 0, "N/A": 1}
    assert fig(a1, "unsure") == (1, 6)
    c2 = got[("a", "c2")]  # the attempt counts once, as the re-read's
    assert c2["graded"] == 1 and c2["statuses"]["MET"] == 1 and c2["statuses"]["PARTIAL"] == 0
    assert by(report(repo, "7d")["rows"])[("a", "c1")]["graded"] == 5  # the judgement 8 days old is left out
    assert by(report(repo, "all")["rows"])[("a", "c1")]["graded"] == 6
    assert report(repo, workflow="nothing")["rows"] == []


def test_unread_place_pauses_and_rereads_jbc_ac2_jbc_ac8(repo: Path) -> None:
    """JBC-AC2, JBC-AC8: a pause for an unread place counts in each listed blocker's row, not a `no_place` one; a
    re-read counts a change out of the re-reads that record first statuses and the others as not recorded."""
    root = state_root_path(repo)
    thread(root, "u", judgement("a", {"c1": "PARTIAL", "c2": "UNMET", "c3": "MET"}, blockers=("c1", "c2")),
           pause("a", "unread_place"))
    thread(root, "n", judgement("a", {"c1": "PARTIAL", "c2": "MET", "c3": "MET"}, blockers=("c1",)),
           pause("a", "no_place"))
    thread(root, "r1", judgement("a", {"c1": "MET", "c2": "MET"},
                                 reread={"criteria": ["c1"], "gap": False, "first": {"c1": "PARTIAL", "c2": "MET"}}))
    thread(root, "r2", judgement("a", {"c1": "MET"}, reread={"criteria": ["c1"], "gap": False}))  # no `first`
    thread(root, "plain", judgement("a", {"c1": "MET", "c2": "MET"}))
    got = by(report(repo, "all")["rows"])
    assert fig(got[("a", "c1")], "unread_pause") == (1, 5) and fig(got[("a", "c2")], "unread_pause") == (1, 4)
    assert fig(got[("a", "c3")], "unread_pause") == (0, 2)
    assert fig(got[("a", "c1")], "reread_changed") == (1, 1) and got[("a", "c1")]["reread_changed"]["not_recorded"] == 1
    assert fig(got[("a", "c2")], "reread_changed") == (0, 1) and got[("a", "c2")]["reread_changed"]["not_recorded"] == 0


def test_a_flip_needs_a_cited_file_that_did_not_change_jbc_ac3_jbc_ac8(tmp_path: Path) -> None:
    """JBC-AC3, JBC-AC8: PARTIAL then MET with the file identical is a flip; with it changed it is none and stays in
    the denominator; a grade citing no file is out of it; a missing file fact is not recorded and in no count."""
    def pair(task: str, c: str, since: dict[str, Any] | None) -> None:
        extra: dict[str, Any] = {} if since is None else {"files_since": since}
        thread(tmp_path, task, judgement("a", {c: "PARTIAL"}, attempt=1, blockers=(c,)),
               judgement("a", {c: "MET"}, attempt=2, **extra))
    pair("same", "f1", {"f1": {"cited": 1, "changed": 0}})
    pair("moved", "f2", {"f2": {"cited": 2, "changed": 1}})
    pair("none", "f3", {"f3": {"cited": 0, "changed": 0}})
    pair("lost", "f4", None)
    thread(tmp_path, "unmet-again", judgement("a", {"f1": "PARTIAL"}, attempt=1, blockers=("f1",)),
           judgement("a", {"f1": "UNMET"}, attempt=2, blockers=("f1",), files_since={"f1": {"cited": 1, "changed": 0}}))
    got = by(judge_counts.rows(tmp_path, WF, None))
    assert fig(got[("a", "f1")], "flip") == (1, 2)  # the second pair's next grade is not MET: in the denominator only
    assert fig(got[("a", "f2")], "flip") == (0, 1)
    assert fig(got[("a", "f3")], "flip") == (0, 0)
    assert fig(got[("a", "f4")], "flip") == (0, 0) and got[("a", "f4")]["flip"]["not_recorded"] == 1


def test_a_flip_is_a_met_grade_at_the_next_attempt_of_the_same_visit_jbc_ac3(tmp_path: Path) -> None:
    """JBC-AC3 (JBC-B6): a MET two attempts later, after one no judge graded, is no flip though the grade was followed
    by a next attempt; an attempt of a later visit follows none."""
    since = {"c1": {"cited": 1, "changed": 0}}
    thread(tmp_path, "gap", judgement("a", {"c1": "PARTIAL"}, attempt=1, blockers=("c1",)),
           judgement("a", {"c1": "MET"}, attempt=3, files_since=since))
    entered = [{"kind": "unit_entered", "unit": "b", "visit": v, "ts": ts(0)} for v in (1, 2)]
    thread(tmp_path, "visits", entered[0], judgement("b", {"c1": "PARTIAL"}, attempt=1, blockers=("c1",)),
           entered[1], judgement("b", {"c1": "MET"}, attempt=2, files_since=since))
    got = by(judge_counts.rows(tmp_path, WF, None))
    assert fig(got[("a", "c1")], "flip") == (0, 1)
    assert fig(got[("b", "c1")], "flip") == (0, 0)
    for task in ("gap", "visits"):
        log = tmp_path / "runs" / WF / task / "run.jsonl"
        assert judge_counts.flips([json.loads(ln) for ln in log.read_text(encoding="utf-8").splitlines()]) == []


def test_answers_and_contradicted_grades_jbc_ac4(tmp_path: Path) -> None:
    """JBC-AC4: three answered pauses give one judge-error answer out of three with one `not given`, an unanswered
    pause is in neither count, and a MET grade failed by a later gate of the same thread is contradicted."""
    steps: list[dict[str, Any]] = []
    for n, reason in enumerate(["judge_error", "plan", None], 1):
        steps += [judgement("a", {"c1": "UNMET"}, attempt=n, blockers=("c1",)), gate("a"), pause("a", "retry_budget"),
                  human("a", reason)]
    steps += [judgement("a", {"c1": "UNMET"}, attempt=4, blockers=("c1",)), gate("a"),
              pause("a", "retry_budget")]  # never answered
    thread(tmp_path, "answers", *steps)
    thread(tmp_path, "later", judgement("a", {"c3": "MET"}), judgement("b", {"c3": "UNMET"}))
    thread(tmp_path, "alone", judgement("a", {"c3": "MET"}))
    got = by(judge_counts.rows(tmp_path, WF, None))
    c1 = got[("a", "c1")]
    assert fig(c1, "judge_error") == (1, 3) and c1["judge_error"]["not_given"] == 1
    assert fig(got[("a", "c3")], "contradicted") == (1, 2)  # one of its two MET grades
    assert fig(got[("b", "c3")], "contradicted") == (0, 0)


def test_only_an_answer_to_a_pause_the_judgement_caused_counts_jbc_ac4(tmp_path: Path) -> None:
    """JBC-AC4 (JBC-B7): after a judgement with blockers, the answer to a pause for a usage limit, tool access, a guard
    or a breakpoint is in neither count, nor is one to a budget spent by a later attempt whose judge never ran; nor
    does a decision answer the earlier pause once another pause of the unit follows it."""
    for n, reason in enumerate(["usage_limit", "tool_access", "guard:outside_call", "breakpoint"]):
        thread(tmp_path, f"other{n}", judgement("a", {"c1": "UNMET"}, blockers=("c1",)), gate("a"), pause("a", reason),
               human("a", "judge_error"))
    check = {"kind": "check", "unit": "a", "item": None, "result": "FAIL", "ts": ts(0)}
    thread(tmp_path, "unjudged", judgement("a", {"c1": "UNMET"}, blockers=("c1",)), gate("a"), check, gate("a"),
           pause("a", "retry_budget"), human("a", "judge_error"))
    thread(tmp_path, "passed-over", judgement("a", {"c1": "UNMET"}, blockers=("c1",)), gate("a"),
           pause("a", "unresolved_gap"), pause("a", "usage_limit"), human("a", "judge_error"))
    got = by(judge_counts.rows(tmp_path, WF, None))
    assert fig(got[("a", "c1")], "judge_error") == (0, 0)


def test_a_later_partial_contradicts_and_a_number_matches_no_other_gate_jbc_ac4(tmp_path: Path) -> None:
    """JBC-AC4 (JBC-B8): a later gate's PARTIAL contradicts as its UNMET does; a criterion with no id is known by its
    number in its own gate alone, so the same number at a later gate contradicts nothing."""
    thread(tmp_path, "partial", judgement("a", {"c4": "MET"}), judgement("b", {"c4": "PARTIAL"}))

    def unnamed(unit: str, status: str) -> dict[str, Any]:
        rec = judgement(unit, {})
        rec["statuses"] = [{"n": 1, "id": None, "status": status}]
        return rec

    thread(tmp_path, "numbers", unnamed("a", "MET"), unnamed("b", "UNMET"))
    got = by(judge_counts.rows(tmp_path, WF, None))
    assert fig(got[("a", "c4")], "contradicted") == (1, 1)
    assert fig(got[("a", "1")], "contradicted") == (0, 1)


def test_a_childs_grades_are_counted_for_the_child_workflow_jbc_ac1(tmp_path: Path) -> None:
    """JBC-AC1 (JBC-B1): a sub-workflow child's judgements sit in the parent's log with `child`; they are rows of the
    child workflow, not of the parent, and a child's unit and a parent's unit of one name never pair."""
    started = {"kind": "run_started", "ts": ts(0), "children": {"sub": {"workflow": "kid", "workflow_version": "1"}}}
    mine = judgement("a", {"c1": "PARTIAL"}, attempt=1, blockers=("c1",))
    theirs = judgement("a", {"c1": "MET"}, attempt=2, child="sub", files_since={"c1": {"cited": 1, "changed": 0}})
    thread(tmp_path, "t", started, mine, theirs)
    parent = by(judge_counts.rows(tmp_path, WF, None))
    assert parent[("a", "c1")]["graded"] == 1 and fig(parent[("a", "c1")], "flip") == (0, 0)
    kid = by(judge_counts.rows(tmp_path, "kid", None))
    assert set(kid) == {("a", "c1")} and kid[("a", "c1")]["statuses"]["MET"] == 1


def grade_many(root: Path, gate: str, cid: str, faulted: int, total: int, *, doubled: int = 0) -> None:
    for i in range(total):
        status = "PARTIAL" if i < faulted else "MET"
        extra: dict[str, Any] = {}
        if i < doubled:  # a second figure counts the same judgement
            extra["reread"] = {"criteria": [cid], "gap": False, "first": {cid: "UNMET"}}
        thread(root, f"{gate}{cid}{i}", judgement(gate, {cid: status}, **extra))


def test_too_few_cases_shares_and_order_jbc_ac5(repo: Path) -> None:
    """JBC-AC5: 3 of 9 is too few and shows no rate, 3 of 10 is 30%, a judgement two figures count counts once, and
    rows order by share, then faulted count, then the rows under the minimum."""
    root = state_root_path(repo)
    grade_many(root, "x", "c", 10, 20, doubled=2)
    grade_many(root, "w", "c", 10, 40)
    grade_many(root, "y", "c", 3, 12)
    grade_many(root, "z", "c", 5, 5)
    grade_many(root, "nine", "c", 3, 9)
    grade_many(root, "ten", "c", 3, 10)
    rows = report(repo, "all")["rows"]
    got = by(rows)
    assert fig(got[("nine", "c")], "unsure") == (3, 9) and got[("nine", "c")]["unsure"]["too_few"] is True
    assert got[("nine", "c")]["unsure"]["rate"] is None and got[("nine", "c")]["fault_share"]["rate"] is None
    assert fig(got[("ten", "c")], "unsure") == (3, 10) and got[("ten", "c")]["unsure"]["rate"] == 0.3
    assert fig(got[("x", "c")], "fault_share") == (10, 20) and got[("x", "c")]["fault_share"]["rate"] == 0.5
    # 50%, 30%, then 25% twice (the larger faulted count first), then under the minimum by faulted count
    assert [r["gate"] for r in rows] == ["x", "ten", "w", "y", "z", "nine"]
    assert got[("z", "c")]["fault_share"]["too_few"] is True


# -- JBC-B7 over real runs: the pause a judgement caused, and the one its gate no longer held ----------------------

def passes_once(ctx: Any) -> Any:
    """The draft check passes at the first attempt and fails at every later one."""
    from tempergraph.api import CheckResult

    return CheckResult(result="PASS" if ctx.attempt == 1 else "FAIL", evidence="checked")


def _judge_error_figures(repo: Path, flaky: bool, task: str) -> dict[str, Any]:
    import dataclasses

    from tempergraph.api import callable_ref
    from tempergraph.run.runner import resume, start

    from .fixtures.workflows import two_step
    from .test_judge_grades_kept import block
    from .test_run import DRAFT, NO_SLEEP, registry

    spec = two_step()
    gate = dataclasses.replace(spec.units["draft"].gate, retry_budget=1,
                               **({"check": callable_ref(passes_once)} if flaky else {}))
    spec = dataclasses.replace(spec, units={**spec.units, "draft": dataclasses.replace(spec.units["draft"], gate=gate)})
    from tempergraph.executors.standins import standin

    from .test_run import judge

    unmet = judge(block([{"status": "UNMET", "evidence": "notes.md:1 is empty", "place": "notes.md:1"}]))
    start(spec, task, {"request": "notes"}, repo, registry(standin("claude", steps=[DRAFT] * 3, judges=[unmet] * 3)),
          NO_SLEEP)
    resume(spec, task, repo, registry(standin("claude", steps=[DRAFT])), decision="stop", settings=NO_SLEEP)
    root = state_root_path(repo)
    return by(judge_counts.rows(root, "demo", None))[("draft", "c-file")]["judge_error"]


def test_a_gate_with_no_judgement_of_its_own_drops_the_pending_one_in_a_real_run_jbc_b7(repo: Path) -> None:
    """A real run writes `unit_entered` and the gate records: when the retry's attempt fails its check, no judge
    answers, and the budget pause that follows is not one the earlier judgement's blocker caused."""
    caused = _judge_error_figures(repo, flaky=False, task="T-1")  # the judge blocks twice, the budget is spent on it
    assert (caused["of"], caused["not_given"]) == (1, 1), caused
    dropped = _judge_error_figures(repo, flaky=True, task="T-2")  # the second attempt fails its check: no judgement
    assert (dropped["of"], dropped["not_given"]) == (1, 1), dropped  # only T-1's pause: T-2's is not counted


def test_a_trial_of_an_eval_suite_or_a_proposal_is_no_run_whose_judge_is_counted(repo: Path) -> None:
    """EVS-B41: one ordinary run and two trials of the same gate give the counts of the ordinary run alone."""
    root = state_root_path(repo)
    for task, mark in (("ordinary", {}), ("suite", {"suite_trial": True, "origin": "trial"}),
                       ("proposal", {"origin": "trial"})):
        thread(root, task, judgement("draft", {"c1": "UNMET"}, blockers=("c1",)))
        path = root / "runs" / WF / task / "run.jsonl"
        first, *rest = path.read_text(encoding="utf-8").splitlines()
        path.write_text("\n".join([json.dumps({**json.loads(first), **mark}), *rest]) + "\n", encoding="utf-8")
    (row,) = report(repo)["rows"]
    assert row["graded"] == 1
