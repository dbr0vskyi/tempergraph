"""A replay of five runs of a fixture workflow through the loop child, with a scripted judge and the memory code host:
the three causes the judge attributes in one run only file nothing at any exit, and the cause it attributes in every
run files one issue at the third exit and is commented within the bound (SIL-AC34, SIL-AC35; task AC 11)."""

from __future__ import annotations

import json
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
    assert len(capped) == 5 - 3 - bound and all("body" not in r and "text" not in r for r in capped)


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
    from datetime import UTC, datetime

    from tempergraph.improve import causes

    def gate(unit: str, verdict: str, target: str = "") -> dict[str, Any]:
        return {"kind": "gate", "unit": unit, "verdict": verdict, "token": verdict, "route_target": target}

    records = [
        gate("gate_a", "BACK", "draft.step"),  # a trip back
        {"kind": "judgement", "unit": "gate_b", "blockers": ["c-a"]}, gate("gate_b", "BACK", "draft.step"),
        {"kind": "judgement", "unit": "draft", "blockers": ["c-b"]}, gate("draft", "RETRY"),  # block, then a retry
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
    return ({"ticket_id": "w1", "thread": "demo/F-1", "workflow": "demo", "task_id": "F-1", "state_root": str(root),
             "issue_repository": "team/notes", "dry_run": dry_run, "executor": "claude",
             "fingerprints": [r["fingerprint"] for r in rows], "lenses": {"friction": True, "outcome": False}},
            causes_of)


def attribute_all(req: Any) -> Any:
    asked = [ln.split("`")[1] for ln in req.prompt.splitlines() if ln.startswith("- `") and "cause" in ln]
    rows = [{"fingerprint": fp, "confidence": 0.9, "attributed": True} for fp in asked]
    return answer("```json\n" + json.dumps({"findings": rows}) + "\n```", session_id="loop")


def test_ffd_ac20_a_replay_of_the_working_cases_files_one_issue_and_records_four_designed(
        tmp_path: Path) -> None:  # FFD-AC20, AC 4
    ticket, causes_of = working_case_ticket(tmp_path / ".tempergraph", dry_run=False)
    host = MemoryCodeHost()
    out = child.process(ticket, registry(standin("claude", judges=[attribute_all])), host)
    by_cause = {causes_of[r["fingerprint"]]: r for r in out["results"] if "fingerprint" in r}
    assert set(by_cause) == {"trip_back:draft", "judge_blocked:c-a", "judge_blocked:c-b", "answer_overrode:environment",
                             "loop_budget_spent"}
    assert by_cause["judge_blocked:c-b"]["op"] == "filed"
    designed = [c for c, r in by_cause.items() if c != "judge_blocked:c-b"]
    assert all(by_cause[c]["op"] == "recorded" and by_cause[c]["reason"] == "designed" for c in designed)
    assert len(host.issues) == 1 and "judge_blocked:c-b" in host.issues[0]["body"] and not host.comments


def test_ffd_ac20_the_dry_run_of_the_same_replay_leaves_one_would_file_and_writes_nothing(
        tmp_path: Path) -> None:  # FFD-AC20, FFD-AC19, AC 4
    ticket, causes_of = working_case_ticket(tmp_path / ".tempergraph", dry_run=True)
    host = MemoryCodeHost(down=True)  # any call would raise
    out = child.process(ticket, registry(standin("claude", judges=[attribute_all])), host)
    by_cause = {causes_of[r["fingerprint"]]: r for r in out["results"] if "fingerprint" in r}
    assert [c for c, r in by_cause.items() if r["op"] == "would_file"] == ["judge_blocked:c-b"]
    assert all(r["reason"] == "designed" for c, r in by_cause.items() if c != "judge_blocked:c-b")
    assert not host.issues and not host.comments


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
