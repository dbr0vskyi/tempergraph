"""A replay of five runs of a fixture workflow through the loop child, with a scripted judge and the memory code host:
the three causes the judge attributes in one run only file nothing at any exit, and the cause it attributes in every
run files one issue at the third exit and is commented within the bound (SIL-AC34, SIL-AC35; task AC 11)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from tempergraph.executors.standins import answer, standin
from tempergraph.improve import child, params, record
from tempergraph.improve.codehost import MemoryCodeHost

from .test_loop_child import friction_ticket, loop_rows
from .test_run import registry

NOISE = ("agent_decided:escalation", "check_fail:suite", "retries_spent")  # the review's three causes
STEADY = "empty_output"  # the fourth cause, attributed in every run
CAUSES = (*NOISE, STEADY)
ATTRIBUTED_IN = {"agent_decided:escalation": 1, "check_fail:suite": 3, "retries_spent": 5}  # one run each


def scripted_judge() -> Any:
    """One reply for each exit, in order: the cause of each fingerprint in the prompt is answered by its run."""
    fps = {record.fingerprint("workflow", "demo", cause, "draft"): cause for cause in CAUSES}
    exits = {"n": 0}

    def reply(req: Any) -> Any:
        exits["n"] += 1
        run = exits["n"]
        asked = [ln.split("`")[1] for ln in req.prompt.splitlines() if ln.startswith("- `") and "cause" in ln]
        rows = [{"fingerprint": fp, "confidence": 0.5,
                 "attributed": fps[fp] == STEADY or ATTRIBUTED_IN.get(fps[fp]) == run} for fp in asked]
        return answer("```json\n" + json.dumps({"findings": rows}) + "\n```", session_id="loop")

    return reply


def test_five_runs_file_one_issue_for_the_steady_cause_and_nothing_for_the_others(
        tmp_path: Path) -> None:  # SIL-AC34, SIL-AC35, ISS-AC12 (task AC 11)
    root = tmp_path / ".tempergraph"
    host = MemoryCodeHost()
    reg = registry(standin("claude", judges=[scripted_judge()] * 5))
    ops: list[list[tuple[str, str]]] = []
    for n in range(1, 6):
        out = child.process(friction_ticket(root, n, CAUSES), reg, host)
        causes_of = {record.fingerprint("workflow", "demo", c, "draft"): c for c in CAUSES}
        ops.append([(causes_of[r["fingerprint"]], r["op"]) for r in out["results"] if "fingerprint" in r])
        # at no exit does a cause of the three file or get a comment
        assert not [c for c, op in ops[-1] if c in NOISE and op in ("filed", "commented", "comment_capped")], n
        issues_now = len(host.issues)
        assert issues_now == (0 if n < 3 else 1), n  # one issue, at the third exit
    assert len(host.issues) == 1 and STEADY in host.issues[0]["body"]
    for cause in NOISE:  # no issue body or comment names a cause of the three
        assert all(cause not in text for text in [i["body"] for i in host.issues] + [c["body"] for c in host.comments])
    bound = int(params.value("seen_again.max_per_issue_per_day"))
    assert len(host.comments) == bound  # the fourth exit comments; the fifth is over the bound
    rows = [r for n in range(1, 6) for r in loop_rows(root, f"F-{n}")]
    assert len([r for r in rows if r["kind"] == "issue_commented"]) == bound
    capped = [r for r in rows if r["kind"] == "loop_result" and r.get("op") == "comment_capped"]
    # SAC-B1, SAC-B6: the fifth sighting edits the one comment, which the day's bound does not count, so none is capped
    assert not capped
    edited = [r for r in rows if r["kind"] == "comment_edited"]
    assert len(edited) == 5 - 3 - bound and all("body" not in r and "text" not in r for r in edited)


def test_the_five_runs_give_the_same_reasons_as_before_the_share_rule(tmp_path: Path) -> None:  # FFD-AC10, AC 6
    root = tmp_path / ".tempergraph"
    host = MemoryCodeHost()
    reg = registry(standin("claude", judges=[scripted_judge()] * 5))
    for n in range(1, 6):
        child.process(friction_ticket(root, n, CAUSES), reg, host)
    fp_of = {record.fingerprint("workflow", "demo", c, "draft"): c for c in CAUSES}
    reasons: dict[tuple[str, int], str] = {}
    for n in range(1, 6):
        for r in loop_rows(root, f"F-{n}"):
            if r["kind"] in ("loop_result", "issue_filed", "issue_commented") and "fingerprint" in r and "reason" in r:
                reasons[(fp_of[r["fingerprint"]], n)] = r["reason"]
    assert "base_rate" not in reasons.values() and "base_rate_unknown" not in reasons.values()
    assert all(reasons[(STEADY, n)] == "pattern_met" for n in (3, 4)) and reasons[(STEADY, 1)] != "pattern_met"
    assert all(reasons[("check_fail:suite", n)] in ("not_attributed", "below_count") for n in range(1, 6))


def working_case_ticket(root: Path, dry_run: bool) -> tuple[dict[str, Any], dict[str, str]]:
    """The ticket of one thread whose findings come from `causes.derive` on fixture records of the cases of FFD-AC20."""
    from tempergraph.improve import causes

    def gate(unit: str, verdict: str, target: str = "") -> dict[str, Any]:
        return {"kind": "gate", "unit": unit, "verdict": verdict, "token": verdict, "route_target": target}

    records = [
        gate("gate_a", "BACK", "draft.step"),  # a trip back
        {"kind": "judgement", "unit": "gate_b", "blockers": ["c-a"]}, gate("gate_b", "BACK", "draft.step"),
        {"kind": "judgement", "unit": "draft", "blockers": ["c-b"]}, gate("draft", "RETRY"),  # block, then a retry
        {"kind": "check", "unit": "gate_c", "result": "FAIL", "environmental": True,
         "failed": ["c-c"]},  # the criterion the budget ran out on, named by a check that makes no finding of its own
        {"kind": "pause", "unit": "gate_c", "pause_kind": "budget", "reason": "loop_budget"},  # a spent loop budget
    ]
    ivs = [{"kind": "intervention", "unit": "gate_d", "decision": "proceed", "item": "none",
            "answered": {"check": "FAIL", "environmental": True}}]  # a proceed over an environmental FAIL
    found = causes.derive(records, ivs)
    stamp = datetime.now(UTC).isoformat(timespec="seconds")
    rows, causes_of = [], {}
    for f in found:
        c = causes.cause_of(f["cause"])
        fp = record.fingerprint(c.side, "demo", f["cause"], f["unit"])
        causes_of[fp] = f["cause"]
        rows.append({"kind": "finding", "thread": "demo/F-1", "workflow": "demo", "unit": f["unit"],
                     "cause": f["cause"], "class": f.get("class") or c.klass, "side": c.side, "count": f["count"],
                     "remedy": c.remedy, "fingerprint": fp, "at": stamp, "request_digest": "r1", "machine": "m",
                     **{k: f[k] for k in record.ANSWER_FIELDS if k in f}})
    record.append_findings(root, "demo", "F-1", "demo/F-1", rows)
    # HLF-B1: a finding files from a second run, so another thread of the workflow recorded the same fingerprints
    record.append_findings(root, "demo", "F-0", "demo/F-0", [{**r, "thread": "demo/F-0"} for r in rows])
    return ({"ticket_id": "w1", "thread": "demo/F-1", "workflow": "demo", "task_id": "F-1", "state_root": str(root),
             "issue_repository": "team/notes", "dry_run": dry_run, "executor": "claude",
             "fingerprints": [r["fingerprint"] for r in rows], "lenses": {"friction": True, "outcome": False}},
            causes_of)


def attribute_all(req: Any) -> Any:
    asked = [ln.split("`")[1] for ln in req.prompt.splitlines() if ln.startswith("- `") and "cause" in ln]
    rows = [{"fingerprint": fp, "confidence": 0.9, "attributed": True} for fp in asked]
    return answer("```json\n" + json.dumps({"findings": rows}) + "\n```", session_id="loop")


FILING = ("trip_back:draft", "judge_blocked:c-a")  # `loop_budget_spent` meets no rule of the table: never filed (HLF-B5)


def test_ffd_ac20_a_replay_of_the_working_cases_files_the_avoidable_ones_and_records_the_rest(
        tmp_path: Path) -> None:  # FFD-AC20, AC 4
    ticket, causes_of = working_case_ticket(tmp_path / ".tempergraph", dry_run=False)
    host = MemoryCodeHost()
    out = child.process(ticket, registry(standin("claude", judges=[attribute_all])), host)
    by_cause = {causes_of[r["fingerprint"]]: r for r in out["results"] if "fingerprint" in r}
    assert set(by_cause) == {"trip_back:draft", "judge_blocked:c-a", "judge_blocked:c-b", "answer_overrode:environment",
                             "loop_budget_spent"}
    assert all(by_cause[c]["op"] == "filed" for c in FILING)  # avoidable (`defect_elsewhere`), each names a failing thing
    assert (by_cause["loop_budget_spent"]["op"], by_cause["loop_budget_spent"]["reason"]) == ("recorded", "never_filed")
    assert (by_cause["judge_blocked:c-b"]["op"], by_cause["judge_blocked:c-b"]["reason"]) == ("recorded", "undecided")
    assert (by_cause["answer_overrode:environment"]["op"], by_cause["answer_overrode:environment"]["reason"]) == (
        "recorded", "local")
    assert len(host.issues) == 2 and not host.comments


def test_ffd_ac20_the_dry_run_of_the_same_replay_leaves_a_would_file_for_each_and_writes_nothing(
        tmp_path: Path) -> None:  # FFD-AC20, FFD-AC19, AC 4
    ticket, causes_of = working_case_ticket(tmp_path / ".tempergraph", dry_run=True)
    host = MemoryCodeHost(down=True)  # any call would raise
    out = child.process(ticket, registry(standin("claude", judges=[attribute_all])), host)
    by_cause = {causes_of[r["fingerprint"]]: r for r in out["results"] if "fingerprint" in r}
    assert sorted(c for c, r in by_cause.items() if r["op"] == "would_file") == sorted(FILING)
    assert by_cause["loop_budget_spent"]["reason"] == "never_filed"
    assert by_cause["judge_blocked:c-b"]["reason"] == "undecided"
    assert by_cause["judge_blocked:c-b"]["reason"] == "undecided"
    assert by_cause["answer_overrode:environment"]["reason"] == "local"
    assert not host.issues and not host.comments


def run_records_through_the_loop(tmp_path: Path, records: list[dict[str, Any]], dry_run: bool = False,
                                 second_run: bool = True,
                                 ) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]], MemoryCodeHost]:
    """Fixture run records of one segment, through `record_exit` (so `causes.derive` and the findings line are the
    engine's own), the thread's findings file and the loop child with a judge that attributes every finding at 0.9.
    Returns the findings by cause, the child's results by cause and the host."""
    from tempergraph.improve.record import read_findings, record_exit

    from .test_run import with_outcome_spec

    spec = with_outcome_spec()
    root = tmp_path / ".tempergraph"
    root.mkdir()
    log = tmp_path / "run.jsonl"
    log.write_text("", encoding="utf-8")
    thread = f"{spec.name}/R-1"
    row = {"thread_id": thread, "workflow": spec.name, "workflow_version": "v1", "exit_code": 3}
    (root / "ledger.jsonl").write_text(json.dumps({"kind": "run_segment", **row}) + "\n", encoding="utf-8")
    record_exit(root, spec, "R-1", log, {}, row, seg=records)
    lines = read_findings(root, spec.name, "R-1")
    if second_run:  # HLF-B1: a finding files from a second run, so another thread of the workflow recorded the same ones
        from tempergraph.improve.record import write_findings
        write_findings(root, spec.name, "R-0", f"{spec.name}/R-0", [{**x, "thread": f"{spec.name}/R-0"} for x in lines])
    ticket = {"ticket_id": "w1", "thread": thread, "workflow": spec.name, "task_id": "R-1", "state_root": str(root),
              "issue_repository": "team/notes", "dry_run": dry_run, "executor": "claude",
              "fingerprints": [x["fingerprint"] for x in lines], "lenses": {"friction": True, "outcome": False}}
    host = MemoryCodeHost()
    out = child.process(ticket, registry(standin("claude", judges=[attribute_all])), host)
    by_fp = {r["fingerprint"]: r for r in out["results"] if "fingerprint" in r}
    return {x["cause"]: x for x in lines}, {x["cause"]: by_fp[x["fingerprint"]] for x in lines}, host


def test_ffd_ac21_findings_made_from_run_records_file_only_when_they_hold_an_id(
        tmp_path: Path) -> None:  # FFD-AC21, FFD-AC17, AC 1
    recs: list[dict[str, Any]] = [
        {"kind": "unit_entered", "unit": "a"},
        {"kind": "check", "unit": "a", "result": "FAIL", "environmental": False, "failed": ["c-x", "c-y"]},
        {"kind": "pause", "unit": "a", "pause_kind": "escalation", "reason": "check"},  # a check failure that ended
        {"kind": "unit_entered", "unit": "b"},
        {"kind": "check", "unit": "b", "result": "FAIL", "environmental": False, "failed": []},  # no criterion id
        {"kind": "pause", "unit": "b", "pause_kind": "escalation", "reason": "check"},
        {"kind": "unit_entered", "unit": "c"},
        {"kind": "check", "unit": "c", "result": "FAIL", "environmental": False, "failed": ["c-z"]},
        {"kind": "pause", "unit": "c", "pause_kind": "budget", "reason": "retries"},  # the retry budget is spent
        {"kind": "unit_entered", "unit": "d"},
        {"kind": "pause", "unit": "d", "pause_kind": "escalation", "reason": "gap"},  # a gap names no id
    ]
    from tempergraph.improve.record import read_findings

    found, got, host = run_records_through_the_loop(tmp_path, recs)
    # CFF-B1: a finding for each id of the check, ids only: no message, place or fix of a finding
    both = [x for x in read_findings(tmp_path / ".tempergraph", found["check_fail:a"]["workflow"], "R-1")
            if x["cause"] == "check_fail:a"]
    assert sorted(x["failed"] for x in both) == [["c-x"], ["c-y"]]
    assert found["check_fail:c"]["failed"] == ["c-z"] and found["retries_spent"]["failed"] == ["c-z"]
    assert "failed" not in found["check_fail:b"] and "failed" not in found["gap_escalation"]
    assert got["check_fail:c"]["op"] == "filed"
    # HLF-B5: a spent retry budget whose facts meet no rule of the remedy table is held, whatever it names
    assert (got["retries_spent"]["op"], got["retries_spent"]["reason"]) == ("recorded", "never_filed")
    assert got["check_fail:a"]["op"] in ("filed", "grouped")  # the two findings of one cause key share one issue
    for cause in ("check_fail:b", "gap_escalation", "escalation:check"):
        assert got[cause]["op"] == "recorded" and got[cause]["reason"] == "no_failing_thing", cause
    assert len(host.issues) == 2


def test_ffd_ac21_a_spent_retry_budget_holds_the_ids_of_the_last_failed_check(
        tmp_path: Path) -> None:  # FFD-AC21, AC 1
    recs: list[dict[str, Any]] = [
        {"kind": "unit_entered", "unit": "c"},
        {"kind": "check", "unit": "c", "result": "FAIL", "environmental": False, "failed": ["c-z"]},
        {"kind": "judgement", "unit": "c", "blockers": ["c-w"]},
        {"kind": "pause", "unit": "c", "pause_kind": "budget", "reason": "retries"},
    ]
    found, got, _ = run_records_through_the_loop(tmp_path, recs)
    assert found["retries_spent"]["failed"] == ["c-w", "c-z"]
    # HLF-B5: the finding keeps both ids, and it meets no rule of the remedy table, so it is held
    assert (got["retries_spent"]["op"], got["retries_spent"]["reason"]) == ("recorded", "never_filed")


def test_ffd_ac17_the_dry_run_of_run_records_decides_the_same_way(tmp_path: Path) -> None:  # FFD-AC17, FFD-AC19, AC 3
    recs: list[dict[str, Any]] = [
        {"kind": "unit_entered", "unit": "a"},
        {"kind": "check", "unit": "a", "result": "FAIL", "environmental": False, "failed": ["c-x"]},
        {"kind": "pause", "unit": "a", "pause_kind": "escalation", "reason": "gap"},
    ]
    _, got, host = run_records_through_the_loop(tmp_path, recs, dry_run=True)
    assert got["check_fail:a"]["op"] == "would_file" and got["gap_escalation"]["reason"] == "no_failing_thing"
    assert not host.issues and not host.comments


def test_ffd_ac21_a_finding_of_a_decision_files_by_the_count_only_with_an_id(
        tmp_path: Path) -> None:  # FFD-AC21, FFD-AC17, AC 1
    """The count-only causes (FFD-B7, FFD-B8) name a failing thing as the others do: from the answered facts."""
    from tempergraph.improve import causes, filing

    def made(facts: dict[str, Any], decision: str = "proceed") -> dict[str, dict[str, Any]]:
        iv = {"kind": "intervention", "unit": "a", "decision": decision, "item": "none", "answered": facts}
        recs: list[dict[str, Any]] = [{"kind": "pause", "unit": "a", "pause_kind": "escalation", "reason": "check"}]
        return {f["cause"]: f for f in causes.derive(recs, [iv])}

    with_ids = made({"check": "FAIL", "environmental": False, "failed": ["c-x"], "blockers": ["c-y"]}, "retry")
    assert with_ids["retry_same_failure"]["failed"] == ["c-x", "c-y"]
    without = made({"check": "FAIL", "environmental": False, "failed": [], "blockers": "not recorded"}, "retry")
    assert "failed" not in without["retry_same_failure"]
    over = made({"check": "FAIL", "environmental": False, "failed": ["c-x"]})["answer_overrode:check"]
    assert over["criteria"] == {"c-x": 1} and "failed" not in over  # the override already holds `criteria`
    now = datetime(2026, 11, 24, tzinfo=UTC)
    base = {"workflow": "demo", "class": "fault", "side": "workflow", "fingerprint": "fp", "machine": "m",
            "at": "2026-11-20T10:00:00+00:00"}
    # FFD-B7 names `retry_passed_unchanged` only: a judge's answer decides the others, and a finding that names no
    # failing thing is held back under either rule
    for fnd, want in ((with_ids["retry_same_failure"], "fault"), (without["retry_same_failure"], "no_failing_thing")):
        cur = {**base, **fnd, "thread": "demo/T-1", "request_digest": "r1"}
        hist = [{**cur, "thread": f"demo/T-{n}", "request_digest": f"r{n}"} for n in (2, 3)]
        d = filing.decide(filing.Candidate(finding=cur, confidence=0.9, attributed=True, request_digest="r1"),
                          hist, "team/notes", now=now)
        assert d.reason == want, want


def test_ffd_ac10_a_detector_in_most_threads_files_nothing_and_a_rare_one_files_once(
        tmp_path: Path) -> None:  # FFD-AC10, AC 11
    common = ("context_bloat", "idle_burn")
    rare = "retry_same_path"
    fps = {record.fingerprint("workflow", "demo", c, "draft"): c for c in (*common, rare)}

    def judge(req: Any) -> Any:
        asked = [ln.split("`")[1] for ln in req.prompt.splitlines() if ln.startswith("- `") and "cause" in ln]
        rows = [{"fingerprint": fp, "confidence": 0.5, "attributed": True} for fp in asked]
        return answer("```json\n" + json.dumps({"findings": rows}) + "\n```", session_id="loop")

    root = tmp_path / ".tempergraph"
    host = MemoryCodeHost()
    reg = registry(standin("claude", judges=[judge] * 18))
    for n in range(1, 19):
        causes = (*common, *((rare,) if n >= 12 else ())) if n <= 15 else (f"other_{n}",)
        child.process(friction_ticket(root, n, causes), reg, host)
    assert len(host.issues) == 1 and rare in host.issues[0]["body"]
    for c in common:
        assert all(c not in i["body"] for i in host.issues) and all(c not in x["body"] for x in host.comments)
    rows = [r for n in range(1, 19) for r in loop_rows(root, f"F-{n}")]
    filed = [r for r in rows if r["kind"] == "issue_filed"]
    assert len(filed) == 1 and filed[0]["reason"] == "pattern_met" and fps[filed[0]["fingerprint"]] == rare
