"""The loop judges the findings of a thread's earlier pauses at every final exit (SIL-B28, SIL-B37, SIL-B38)."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.constants import ExitCode
from tempergraph.executors.standins import answer, standin
from tempergraph.improve import child, filing, pause_facts, review
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.record import findings_path, read_findings, write_findings
from tempergraph.run.runner import resume, start
from tempergraph.store.layout import state_root_path

from .fixtures.workflows import two_step
from .test_run import DRAFT, NO_SLEEP, REVIEW, go, judge, registry, verdict_block
from .test_stop_at_pause import asks, loop_on, no_retries, paused_on_retries, stop, tickets

UNVERIFIABLE = verdict_block("UNVERIFIABLE")
REPO = "acme/notes"  # the issue repository of the `two_step` fixture


def paused_on_gap(repo: Path, task: str, monkeypatch: pytest.MonkeyPatch, spec: Any = None, draft: Any = DRAFT) -> Any:
    """A first segment that pauses `review` on `gap_escalation`, with the loop's child started by the test."""
    loop_on(monkeypatch)
    ex = standin("claude", steps=[draft, REVIEW], judges=[judge(), judge(UNVERIFIABLE)])
    out = go(repo, ex, spec, task=task)
    assert out.exit_code is ExitCode.PAUSED and out.payload["unit"] == "review", out.message
    return ex


def finish(repo: Path, task: str, ex: Any, decision: str = "proceed", spec: Any = None, feedback: str | None = None,
           **kw: Any) -> Any:
    out = resume(spec or two_step(), task, repo, registry(ex), decision=decision, feedback=feedback,
                 settings=dataclasses.replace(NO_SLEEP, **kw))
    assert out.exit_code is ExitCode.FINISHED, out.message
    return out


def finding_of(repo: Path, task: str, cause: str) -> dict[str, Any]:
    return next(f for f in read_findings(state_root_path(repo), "demo", task)
                if f["cause"] == cause and f.get("segment_exit") == 3)


def name_a_failing_thing(repo: Path, task: str, cause: str) -> None:
    """Rewrite the thread's findings so every finding of `cause` names a failing thing (`failed` holds an id), and
    record the same findings under a second thread of the workflow, so none is held for one run (HLF-B1)."""
    path = findings_path(state_root_path(repo), "demo", task)
    doc = json.loads(path.read_text())
    for f in doc["findings"]:
        if f.get("cause") == cause:
            f["failed"] = ["c-fixture"]
    path.write_text(json.dumps(doc))
    prior = f"{task}-prior"
    write_findings(state_root_path(repo), "demo", prior, f"demo/{prior}",
                   [{**f, "thread": f"demo/{prior}"} for f in doc["findings"]])


def held(doc: dict[str, Any]) -> set[str]:
    return {*doc.get("fingerprints", ()), *doc.get("pause_fingerprints", ())}


def started(repo: Path, task: str) -> list[dict[str, Any]]:
    log = child.loop_log(state_root_path(repo), "demo", task)
    return [r for r in map(json.loads, log.read_text().splitlines()) if r["kind"] == "loop_started"]


def test_a_final_exit_after_a_pause_judges_the_pause_findings(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # SIL-AC39, AC 1, AC 5
    ex = paused_on_gap(repo, "F-1", monkeypatch)
    assert tickets() == []  # a pause is no final exit
    finish(repo, "F-1", ex)
    fp = finding_of(repo, "F-1", "gap_escalation")["fingerprint"]
    (t,) = tickets()
    doc = json.loads(t.read_text())
    assert doc["lenses"]["friction"] is True and fp in held(doc)
    seen, reply = asks()
    child.drain(registry=registry(standin("claude", judges=[reply])), host=lambda: MemoryCodeHost())
    (prompt,) = seen
    assert "cause `gap_escalation`" in prompt and "unit `review`" in prompt and fp in prompt


def test_a_later_final_exit_hands_the_loop_no_finding_an_earlier_loop_was_handed(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # SIL-AC40, AC 2
    loop_on(monkeypatch)
    ex = paused_on_retries(repo, "F-2")
    assert stop(repo, "F-2", ex).exit_code is ExitCode.STOPPED
    first, reply1 = asks(answering=True)  # SIL-AC40, AC 3: the answer is recorded, so the finding is not handed again
    child.drain(registry=registry(standin("claude", judges=[reply1])), host=lambda: MemoryCodeHost())
    assert len(first) == 1 and "cause `retries_spent`" in first[0]
    (earlier,) = started(repo, "F-2")
    ex.steps, ex.judges = [DRAFT, REVIEW], [judge(), judge(UNVERIFIABLE)]
    again = resume(two_step(), "F-2", repo, registry(ex), decision="retry", settings=NO_SLEEP)
    assert again.exit_code is ExitCode.PAUSED and again.payload["unit"] == "review", again.message
    finish(repo, "F-2", ex)
    (t,) = tickets()
    doc = json.loads(t.read_text())
    gap = finding_of(repo, "F-2", "gap_escalation")["fingerprint"]
    assert gap in held(doc) and not held(doc) & set(earlier["fingerprints"])
    second, reply2 = asks()
    child.drain(registry=registry(standin("claude", judges=[reply2])), host=lambda: MemoryCodeHost())
    (prompt,) = second
    assert "cause `gap_escalation`" in prompt and "cause `retries_spent`" not in prompt
    assert not any(fp in prompt for fp in earlier["fingerprints"])


def drain_with_issue(repo: Path, task: str, how: str, monkeypatch: pytest.MonkeyPatch) -> tuple[MemoryCodeHost, Any]:
    """The thread of SIL-AC39 drained with a judge that attributes every finding, against a host whose one open loop
    issue holds the finding's fingerprint line (`how` is `fingerprint`) or its cause line (`cause`)."""
    monkeypatch.delenv("TEMPERGRAPH_AUTONOMY", raising=False)  # a machine setting of `record` would only record
    ex = paused_on_gap(repo, task, monkeypatch)
    finish(repo, task, ex)
    name_a_failing_thing(repo, task, "gap_escalation")
    f = finding_of(repo, task, "gap_escalation")
    body = f"<!-- {filing.marker(f['fingerprint'])} -->" if how == "fingerprint" \
        else f"<!-- tempergraph:cause={filing.cause_key(f)} -->"
    host = MemoryCodeHost()
    host.issues.append({"repo": REPO, "number": 1, "title": "[loop] demo: gap_escalation", "body": body,
                        "state": "open", "url": f"https://example.test/{REPO}/issues/1"})
    (out,) = child.drain(registry=registry(standin("claude", judges=[gap_only])), host=lambda: host)
    return host, out


def gap_only(req: Any) -> Any:
    """A stand-in judge that attributes the `gap_escalation` finding at 0.9 and answers for no other."""
    fps = [ln.split("`")[1] for ln in req.prompt.splitlines() if ln.startswith("- `") and "cause `gap_escalation`" in ln]
    rows = [{"fingerprint": fp, "attributed": True, "confidence": 0.9} for fp in fps]
    return answer("```json\n" + json.dumps({"findings": rows}) + "\n```", session_id="loop")


@pytest.mark.parametrize("how", ["fingerprint", "cause"])
def test_a_pause_finding_matching_an_open_issue_comments_and_files_none(  # FFD-AC17
        repo: Path, monkeypatch: pytest.MonkeyPatch, how: str) -> None:  # SIL-AC43, AC 4, AC 6
    host, out = drain_with_issue(repo, "F-3", how, monkeypatch)
    assert [r["op"] for r in out["results"] if r["op"] != "recorded"] == ["commented"]
    assert len(host.issues) == 1 and [c["number"] for c in host.comments] == [1]


def test_a_final_exit_that_is_not_a_stop_plans_no_review_from_the_pauses(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # SIL-AC45, AC 7
    loop_on(monkeypatch)
    monkeypatch.setattr(review, "probation", lambda *a, **k: False)
    spec = no_retries(dataclasses.replace(two_step(), improvement_mode="stable"))
    ex = paused_on_retries(repo, "F-7", spec)
    ex.steps, ex.judges = [DRAFT, REVIEW], [judge(), judge()]
    out = resume(spec, "F-7", repo, registry(ex), decision="retry", settings=NO_SLEEP)
    assert out.exit_code is ExitCode.FINISHED, out.message
    (t,) = tickets()
    doc = json.loads(t.read_text())
    fp = finding_of(repo, "F-7", "retries_spent")["fingerprint"]
    assert fp in doc["pause_fingerprints"] and fp not in doc["fingerprints"]
    assert review.plan_for(doc)["depth"] == "none"


SECTION = "## What answered each pause"
CANARY = {"request": "canary-request-aardvark", "feedback": "canary-feedback-zebra",
          "output": "canary-output-heron", "file": "canary-file-ibis", "ruling": "canary-ruling-lemur"}


def judged_prompts() -> list[str]:
    """The prompts a recording friction judge is asked about the waiting tickets."""
    seen, reply = asks()
    child.drain(registry=registry(standin("claude", judges=[reply])), host=lambda: MemoryCodeHost())
    return seen


def facts_of(prompt: str, fp: str) -> str:
    """The line of the prompt's section on what answered each pause that names the finding."""
    assert SECTION in prompt, prompt
    return next(ln for ln in prompt.split(SECTION, 1)[1].splitlines() if fp in ln)


def test_the_judge_is_told_what_answered_the_pause(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # SIL-AC41, AC 3, AC 5
    ex = paused_on_gap(repo, "F-8", monkeypatch)
    finish(repo, "F-8", ex, caller={"kind": "person"})
    (prompt,) = judged_prompts()
    line = facts_of(prompt, finding_of(repo, "F-8", "gap_escalation")["fingerprint"])
    for fact in ("reason `unresolved_gap`", "decision `proceed`", "caller `person`", "feedback not given",
                 "workspace unchanged", "next gate verdict `none`"):
        assert fact in line, line


def test_the_judge_is_told_the_feedback_was_given_and_never_its_words(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # SIL-AC42, AC 3
    loop_on(monkeypatch)
    ex = paused_on_retries(repo, "F-9")
    ex.steps, ex.judges = [DRAFT, REVIEW], [judge(), judge()]
    finish(repo, "F-9", ex, "retry", feedback=CANARY["feedback"], caller={"kind": "agent"},
           operator_reason="other")
    log = [json.loads(ln) for ln in (state_root_path(repo) / "runs" / "demo" / "F-9" / "run.jsonl").read_text().splitlines()]
    asked = max(i for i, r in enumerate(log) if r["kind"] == "pause" and r["unit"] == "draft")
    verdict = next(r["verdict"] for r in log[asked:] if r["kind"] == "gate" and r["unit"] == "draft")
    assert verdict
    (prompt,) = judged_prompts()
    line = facts_of(prompt, finding_of(repo, "F-9", "retries_spent")["fingerprint"])
    for fact in ("decision `retry`", "caller `agent`", "feedback given", f"next gate verdict `{verdict}`"):
        assert fact in line, line
    assert CANARY["feedback"] not in prompt


def committed_in_worktree(repo: Path, task: str) -> None:
    from .test_run import records
    from .test_worktree_cleanup import git

    wt = Path(next(r for r in records(repo, task) if r["kind"] == "workspace")["path"])
    (wt / "by-a-person.txt").write_text("a person's file\n")
    git(wt, "add", "-A")
    git(wt, "commit", "-m", "a person's change")


def writes_and_commits(req: Any) -> Any:
    """A step that writes a file and commits it in the worktree before the run pauses."""
    from .test_worktree_cleanup import git

    (req.workdir / "own.txt").write_text("the run's own file\n")
    git(req.workdir, "add", "-A")
    git(req.workdir, "commit", "-m", "the run's own commit")
    return DRAFT


def test_the_judge_is_told_whether_the_workspace_changed(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # SIL-AC46, WTR-AC15, AC 2
    ex = paused_on_gap(repo, "F-13", monkeypatch, draft=writes_and_commits)
    finish(repo, "F-13", ex)  # nothing done between the pause and the resume
    (prompt,) = judged_prompts()
    assert "workspace unchanged" in facts_of(prompt, finding_of(repo, "F-13", "gap_escalation")["fingerprint"])
    ex = paused_on_gap(repo, "F-10", monkeypatch, draft=writes_and_commits)
    committed_in_worktree(repo, "F-10")
    finish(repo, "F-10", ex)
    (prompt,) = judged_prompts()
    assert "workspace changed" in facts_of(prompt, finding_of(repo, "F-10", "gap_escalation")["fingerprint"])
    place = two_step(workspace="in_place")  # the engine compares no workspace between the segments of a run in place
    ex = paused_on_gap(repo, "F-11", monkeypatch, spec=place)
    finish(repo, "F-11", ex, spec=place)
    (prompt,) = judged_prompts()
    assert "workspace not recorded" in facts_of(prompt, finding_of(repo, "F-11", "gap_escalation")["fingerprint"])


def test_no_text_of_the_run_reaches_the_judge_or_the_loop_log(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # SIL-AC44, AC 8
    def writes(req: Any) -> Any:  # the step's answer holds a word and the file it writes holds another
        (req.workdir / "notes.md").write_text(CANARY["file"] + "\n")
        return answer(f"Wrote notes.md {CANARY['output']}\nARTIFACT notes: notes.md", session_id="s-draft")

    loop_on(monkeypatch)
    ex = standin("claude", steps=[writes, REVIEW], judges=[judge(), judge(UNVERIFIABLE)])
    out = start(two_step(), "F-12", {"request": CANARY["request"]}, repo, registry(ex), NO_SLEEP)
    assert out.exit_code is ExitCode.PAUSED, out.message
    ex.steps, ex.judges = [REVIEW], [judge()]
    finish(repo, "F-12", ex, "retry", feedback=CANARY["feedback"])
    (prompt,) = judged_prompts()
    log = child.loop_log(state_root_path(repo), "demo", "F-12").read_text()
    for word in CANARY.values():
        assert word not in prompt and word not in log, word
    paused = [f for f in read_findings(state_root_path(repo), "demo", "F-12")
              if f.get("segment_exit") == 3 and f["class"] == "fault" and f.get("lens") not in ("outcome", "review")]
    decided = [f for f in paused if f["cause"].split(":", 1)[0] in filing.JUDGE_FAULT_CAUSES]
    assert decided and not any(f["fingerprint"] in prompt for f in decided)  # JFF-B4: the judge is not asked about these
    asked = [f for f in paused if f not in decided]
    assert asked
    for f in asked:
        assert (f"- `{f['fingerprint']}` cause `{f['cause']}` class {f['class']} side `{f['side']}` "
                f"unit `{f['unit']}` count {f['count']}") in prompt
    assert "reason `unresolved_gap`" in facts_of(prompt, finding_of(repo, "F-12", "gap_escalation")["fingerprint"])


def run_log(repo: Path, task: str) -> list[dict[str, Any]]:
    p = state_root_path(repo) / "runs" / "demo" / task / "run.jsonl"
    return [json.loads(ln) for ln in p.read_text().splitlines()]


def facts_by_finding(repo: Path, task: str) -> list[tuple[dict[str, Any], dict[str, str]]]:
    """Each finding of a paused segment of the thread with its facts from `pause_facts.of` (None-free: rows only)."""
    found = [f for f in read_findings(state_root_path(repo), "demo", task) if f.get("segment_exit") == 3]
    facts = pause_facts.of(state_root_path(repo), "demo", task, found)
    return [(f, facts[f["fingerprint"]]) for f in found if f["fingerprint"] in facts]


def test_a_finding_is_told_the_pause_of_its_own_segment(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # SIL-AC49, AC 1
    loop_on(monkeypatch)
    ex = paused_on_retries(repo, "F-20")  # segment 1 pauses at `draft`
    ex.steps, ex.judges = [DRAFT, REVIEW], [judge(), judge(UNVERIFIABLE)]
    again = resume(two_step(), "F-20", repo, registry(ex), decision="retry", settings=NO_SLEEP)
    assert again.exit_code is ExitCode.PAUSED and again.payload["unit"] == "review", again.message  # segment 2: `review`
    starts = [r["ts"] for r in run_log(repo, "F-20") if r["kind"] == "run_started"]
    assert len(starts) == 2
    lines = [f for f in read_findings(state_root_path(repo), "demo", "F-20") if f.get("segment_exit") == 3]
    assert {f["segment_started"] for f in lines} == set(starts)
    rows = facts_by_finding(repo, "F-20")
    by_segment = {f["segment_started"]: row for f, row in rows}
    assert by_segment[starts[0]]["unit"] == "draft" and by_segment[starts[0]]["reason"] != "unresolved_gap"
    assert by_segment[starts[1]]["unit"] == "review" and by_segment[starts[1]]["reason"] == "unresolved_gap"
    # a finding of the first unit told in the second segment names the pause at `review`, not the earlier one
    stray = dict(next(f for f in lines if f["segment_started"] == starts[1]), unit="draft", fingerprint="stray")
    row = pause_facts.of(state_root_path(repo), "demo", "F-20", [stray])["stray"]
    assert row["unit"] == "review" and row["reason"] == "unresolved_gap"


def test_a_finding_with_nothing_recorded_gets_no_row(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # SIL-AC50, AC 1
    paused_on_gap(repo, "F-21", monkeypatch)  # one pause, no answer yet
    ((f, row),) = [x for x in facts_by_finding(repo, "F-21") if x[0]["cause"] == "gap_escalation"]
    assert row["reason"] == "unresolved_gap" and row["decision"] == pause_facts.UNKNOWN and row["unit"] == "review"
    nothing = {"kind": "finding", "thread": "demo/F-22", "segment_exit": 3, "unit": "ghost", "fingerprint": "ghost",
               "segment_started": "2000-01-01T00:00:00+00:00", "at": "2000-01-01T00:00:01+00:00"}
    answers = pause_facts.of(state_root_path(repo), "demo", "F-22", [nothing])
    assert answers == {}  # no pause, decision or gate
    assert SECTION not in child.prompt([nothing], [], answers)  # and no row means no section


def mapped_pause(repo: Path, task: str) -> tuple[Any, Any]:
    """A map whose first item spends its retry and pauses; returns the spec and the first segment's stand-in."""
    from .test_map import FAIL, THREE, item_ok, mapped, planner, run

    spec = mapped(check=None)
    out, ex = run(repo, spec, [planner(THREE[:2]), item_ok(), item_ok()], [judge(), judge(FAIL), judge(FAIL)], task=task)
    assert out.exit_code is ExitCode.PAUSED and out.payload["item"] == "p1", out.message
    return spec, ex


def test_the_next_gate_is_that_of_the_paused_item(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # SIL-AC51, AC 3
    from .test_map import FAIL, item_ok

    loop_on(monkeypatch)
    spec, _ = mapped_pause(repo, "F-23")
    ex = standin("claude", steps=[item_ok(), item_ok(), answer("Joined.", session_id="join")],
                 judges=[judge(FAIL), judge(), judge()])  # p2's first gate is RETRY
    done = resume(spec, "F-23", repo, registry(ex), decision="proceed", settings=NO_SLEEP)
    assert done.exit_code is ExitCode.FINISHED, done.message
    log = run_log(repo, "F-23")
    later = next(r for r in log[max(i for i, r in enumerate(log) if r["kind"] == "pause"):]
                 if r["kind"] == "gate" and r.get("item") == "p2")
    assert later["token"] == "RETRY"
    rows = [row for f, row in facts_by_finding(repo, "F-23") if row["unit"] == "phase"]
    assert rows and all(row["item"] == "p1" and row["next_gate"] == "none" for row in rows), rows


def test_the_next_gate_of_the_same_item_is_read(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # SIL-AC51, AC 3
    from .test_map import item_ok

    loop_on(monkeypatch)
    spec, _ = mapped_pause(repo, "F-24")
    ex = standin("claude", steps=[item_ok(), item_ok(), answer("Joined.", session_id="join")],
                 judges=[judge(), judge(), judge()])
    done = resume(spec, "F-24", repo, registry(ex), decision="retry", settings=NO_SLEEP)
    assert done.exit_code is ExitCode.FINISHED, done.message
    log = run_log(repo, "F-24")
    gate = next(r for r in log[max(i for i, r in enumerate(log) if r["kind"] == "pause"):]
                if r["kind"] == "gate" and r.get("item") == "p1")
    rows = [row for f, row in facts_by_finding(repo, "F-24") if row["unit"] == "phase"]
    assert rows and all(row["next_gate"] == gate["verdict"] != "none" for row in rows), rows


def test_the_facts_say_a_ruling_was_given_and_never_its_words(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # SIL-AC52, SIL-AC53, SIL-AC44, AC 4
    ex = paused_on_gap(repo, "F-25", monkeypatch)
    finish(repo, "F-25", ex, feedback=CANARY["ruling"], ruling=True, caller={"kind": "agent"}, operator_reason="other")
    (prompt,) = judged_prompts()
    ledger = [json.loads(ln) for ln in (state_root_path(repo) / "ledger.jsonl").read_text().splitlines()]
    (decision,) = [r for r in ledger if r.get("kind") == "intervention" and r.get("thread_id") == "demo/F-25"
                   and r.get("ruling")]
    assert [t.get("class") for t in decision.get("touches") or []] == ["rescue"]  # an escalation answered `proceed`
    (row,) = [r for f, r in facts_by_finding(repo, "F-25") if f["cause"] == "gap_escalation"]
    assert row["ruling"] == "given" and row["feedback"] == "not given" and row["touch"] == "rescue", row
    assert CANARY["ruling"] not in prompt
    assert CANARY["ruling"] not in child.loop_log(state_root_path(repo), "demo", "F-25").read_text()
    assert "feedback not given" in facts_of(prompt, finding_of(repo, "F-25", "gap_escalation")["fingerprint"])


def test_an_escalation_answered_stop_is_told_every_touch_class_once(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # SIL-AC53
    ex = paused_on_gap(repo, "F-26", monkeypatch)
    assert stop(repo, "F-26", ex).exit_code is ExitCode.STOPPED
    ledger = [json.loads(ln) for ln in (state_root_path(repo) / "ledger.jsonl").read_text().splitlines()]
    (decision,) = [r for r in ledger if r.get("kind") == "intervention" and r.get("thread_id") == "demo/F-26"
                   and r.get("decision") == "stop"]
    assert [t.get("class") for t in decision["touches"]] == ["rescue", "steer"]
    (row,) = [r for f, r in facts_by_finding(repo, "F-26") if f["cause"] == "gap_escalation"]
    assert row["decision"] == "stop" and row["touch"] == "rescue,steer", row
    (prompt,) = judged_prompts()
    assert "touch `rescue,steer`" in facts_of(prompt, finding_of(repo, "F-26", "gap_escalation")["fingerprint"])


def test_the_touch_classes_of_a_decision_are_each_told_once_in_order_and_none_is_not_recorded() -> None:  # SIL-AC53
    touch = pause_facts._touch
    assert touch({"touches": [{"class": "steer"}, {"class": "rescue"}, {"class": "rescue"}]}) == "rescue,steer"
    assert touch({"touches": [{"class": "engine"}, {"class": "steer"}, {"class": "designed"}]}) == \
        "designed,steer,engine"
    assert touch({"touches": [{"class": "rescue"}]}) == "rescue"
    assert touch({"touches": []}) == pause_facts.UNKNOWN == "not recorded"
    assert touch({}) == pause_facts.UNKNOWN
    assert touch({"touches": [{"class": "bogus"}, "text"]}) == pause_facts.UNKNOWN


def test_an_issue_and_a_comment_are_built_from_the_paused_segment(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # ISS-AC13, ISS-AC14, AC 7
    monkeypatch.delenv("TEMPERGRAPH_AUTONOMY", raising=False)
    ex = paused_on_gap(repo, "F-40", monkeypatch)
    finish(repo, "F-40", ex)
    name_a_failing_thing(repo, "F-40", "gap_escalation")  # FFD-AC17
    f = finding_of(repo, "F-40", "gap_escalation")
    host = MemoryCodeHost()
    child.drain(registry=registry(standin("claude", judges=[gap_only])), host=lambda: host)
    (issue,) = host.issues
    check_paused_context(issue["body"], f, *pause_and_exit_reasons(repo, "F-40"))


def pause_and_exit_reasons(repo: Path, task: str) -> tuple[str, str]:
    """The reason of the pause that ended the paused segment and the reason of that segment's `run_exit` record."""
    log = run_log(repo, task)
    ended = next(i for i, r in enumerate(log) if r["kind"] == "run_exit" and r["exit_code"] == 3)
    pause = next(r for r in reversed(log[:ended]) if r["kind"] == "pause")
    return str(pause["reason"]), str(log[ended]["reason"])


def check_paused_context(text: str, f: dict[str, Any], reason: str, exit_reason: str) -> None:
    assert reason != exit_reason, (reason, exit_reason)  # so the two cannot be mixed up
    run = text.split("## Run\n")[1].split("\n## ")[0]
    assert f"Segment started (UTC): `{f['segment_started'][:19]}`" in run
    assert "Exit code: `3`" in run and f"Exit reason: `{reason}`" in run
    facts = next(ln for ln in run.splitlines() if "pause=" in ln)  # ISS-B15: the facts of SIL-B37, ids and enums only
    for word in ("pause=unresolved_gap", "unit=review", "decision=proceed", "caller=", "ruling=not_given",
                 "feedback=not_given", "touch=rescue", "workspace=", "next_gate=none"):
        assert word in facts, (word, facts)
    assert "item=" not in facts, facts  # LRF-B21: an item is never a name, so no report shows it
    runlog = text.split("## Run log\n")[1].split("\n## ")[0]
    assert "unit=review" in runlog and "exit_code=3" in runlog and "exit_code=0" not in runlog


def test_a_seen_again_comment_is_built_from_the_paused_segment(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # ISS-AC14, AC 7
    host, _ = drain_with_issue(repo, "F-41", "cause", monkeypatch)
    f = finding_of(repo, "F-41", "gap_escalation")
    check_paused_context(host.comments[0]["body"], f, *pause_and_exit_reasons(repo, "F-41"))


def test_an_issue_shows_the_pauses_reason_when_no_facts_row_was_made(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # ISS-AC13, AC 8
    monkeypatch.delenv("TEMPERGRAPH_AUTONOMY", raising=False)

    def broken(*a: Any, **k: Any) -> Any:
        raise OSError("facts unreadable")

    monkeypatch.setattr(pause_facts, "of", broken)
    ex = paused_on_gap(repo, "F-42", monkeypatch)
    finish(repo, "F-42", ex)
    name_a_failing_thing(repo, "F-42", "gap_escalation")  # FFD-AC17
    host = MemoryCodeHost()
    child.drain(registry=registry(standin("claude", judges=[gap_only])), host=lambda: host)
    (issue,) = host.issues
    reason, exit_reason = pause_and_exit_reasons(repo, "F-42")
    run = issue["body"].split("## Run\n")[1].split("\n## ")[0]
    assert reason != exit_reason and f"Exit reason: `{reason}`" in run and "pause=" not in run


def test_the_brief_tells_what_the_pauses_section_is_and_how_an_answer_bears_on_attribution(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # SIL-AC54, AC 5
    ex = paused_on_gap(repo, "F-30", monkeypatch)
    finish(repo, "F-30", ex)
    (prompt,) = judged_prompts()
    assert SECTION in prompt
    flat = " ".join(prompt.split())
    assert "section `What answered each pause`" in flat or "section on what answered each pause" in flat.lower()
    assert "`retry` that passes with the workspace unchanged" in flat and "points at the judge or the check" in flat
    assert "not at the step" in flat
    assert "`proceed` with a ruling" in flat and "overrode the gate" in flat
    assert "supervising caller" in flat
    assert "can file the finding by the count whatever its confidence" in flat  # FFD-B6


def test_each_paused_segment_with_a_listed_finding_has_a_section_of_its_own(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # SIL-AC55, AC 6
    loop_on(monkeypatch)
    ex = paused_on_retries(repo, "F-31")  # segment 1 pauses at `draft`
    ex.steps, ex.judges = [DRAFT, REVIEW], [judge(), judge(UNVERIFIABLE)]
    again = resume(two_step(), "F-31", repo, registry(ex), decision="retry", feedback=CANARY["feedback"],
                   settings=NO_SLEEP)
    assert again.exit_code is ExitCode.PAUSED and again.payload["unit"] == "review", again.message  # segment 2
    finish(repo, "F-31", ex, feedback=CANARY["ruling"], ruling=True, caller={"kind": "agent"},
           operator_reason="other")  # segment 3, final
    (prompt,) = judged_prompts()
    heads = [ln for ln in prompt.splitlines() if ln.startswith("## The segment's records")]
    assert len(heads) == 3, heads
    assert [("exit code 3" in h, "exit code 0" in h) for h in heads] == [(True, False), (True, False), (False, True)]
    assert all("reason " in h for h in heads), heads
    pauses = [r for r in run_log(repo, "F-31") if r["kind"] == "pause"]  # the pause's own reason, not the exit's (SIL-B45)
    exits = [r for r in run_log(repo, "F-31") if r["kind"] == "run_exit" and r["exit_code"] == 3]
    assert len(pauses) == 2 and len(exits) == 2, (pauses, exits)
    for head, pause, ended in zip(heads[:2], pauses, exits, strict=True):
        assert pause["reason"], pause
        assert f"reason {pause['reason']})" in head, (head, pause["reason"])
        assert pause["reason"] != ended["reason"], (pause["reason"], ended["reason"])  # so the two cannot be mixed up
    parts = prompt.split("## The segment's records")[1:]
    assert any("`draft`" in p and "gate" in p for p in parts[:1])  # the first segment's own units and records
    assert all(CANARY[k] not in prompt for k in CANARY)
    for ln in prompt.splitlines():  # `test_loop_child.py` reads a `- ` line with a backtick and `cause` as a fingerprint
        if ln.startswith("- `") and "cause" in ln:
            assert "class " in ln and "side " in ln, ln  # only finding rows


def test_a_pause_reason_with_spaces_a_newline_and_an_at_sign_does_not_reach_the_prompt() -> None:  # SIL-AC55, SIL-B45
    started = "2026-12-08T10:00:00+00:00"
    records = [{"kind": "run_started", "ts": started},
               {"kind": "pause", "unit": "draft", "reason": "needs a look\n@alice please", "ts": started},
               {"kind": "run_exit", "exit_code": 3, "reason": "paused", "ts": started}]
    finding = {"fingerprint": "fp1", "cause": "gap_escalation", "class": "defect", "side": "engine", "unit": "draft",
               "count": 1, "segment_started": started, "segment_exit": 3}
    text = child.prompt([finding], records)
    head = next(ln for ln in text.splitlines() if ln.startswith("## The segment's records"))
    assert "exit code 3" in head and head.endswith(")"), head
    assert "@" not in head and "needs a look" not in text and "@alice" not in text, head  # no text of the record
    assert "reason needsalookaliceplease)" in head, head  # only the safe alphabet is kept


@pytest.mark.parametrize("how", ["stopped_by_request", "attempt_cap", "cost_cap"])
def test_a_final_exit_that_is_not_a_finish_carries_the_earlier_pause_fingerprint(
        repo: Path, monkeypatch: pytest.MonkeyPatch, how: str) -> None:  # SIL-AC48, AC 9
    loop_on(monkeypatch)
    ex = paused_on_retries(repo, f"F-4-{how}")
    ex.steps, ex.judges = [DRAFT, REVIEW], [judge(), judge(UNVERIFIABLE)]
    flags: dict[str, Any] = {}
    if how == "stopped_by_request":
        from tempergraph.durability import control
        monkeypatch.setattr(control, "take_stop", lambda *a, **k: control.TakenStop(mode="drain", caller={}))
    elif how == "attempt_cap":
        flags = {"run.attempt_cap": 1}
    else:
        flags = {"run.run_cost_cap_usd": 0.001}
    out = resume(two_step(), f"F-4-{how}", repo, registry(ex), decision="retry",
                 settings=dataclasses.replace(NO_SLEEP, flags=flags))
    code = ExitCode.BUDGET_OR_INFRA if how == "cost_cap" else ExitCode.STOPPED
    assert out.exit_code is code and out.reason == how, out.message
    fp = finding_of(repo, f"F-4-{how}", "retries_spent")["fingerprint"]
    (t,) = tickets()
    doc = json.loads(t.read_text())
    assert fp in doc["pause_fingerprints"], doc


def test_the_guide_names_every_exit_that_is_final(
        repo: Path) -> None:  # SIL-AC48, SIL-AC46, AC 9, AC 10
    guide = Path(__file__).resolve().parents[2] / "docs" / "guides" / "improving-workflows.guide.md"
    para = next(p for p in guide.read_text().split("\n\n") if "final exit" in p and "exit 5" in p)
    assert "exit 0" in para and "exit 4" in para and "exit 5" in para
