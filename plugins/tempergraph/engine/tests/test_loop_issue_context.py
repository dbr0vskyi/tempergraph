"""One issue per cause and the context a loop issue carries (ISS-AC7 to ISS-AC10), against a fake code host."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.constants import ENGINE_VERSION
from tempergraph.improve import filing, issue_context
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.filing import Candidate, Outbox, decide

from .test_filing import CANARY, finding
from .test_loop_issues import NOW, REPO, ago, section
from .test_loop_title_key_ids import bare

RECORDS: list[dict[str, Any]] = [
    {"kind": "run_started", "ts": "2026-11-25T04:00:00+00:00", "engine_version": "0.3.0", "workflow_version": "v1",
     "unit": "", "label": CANARY},
    {"kind": "task", "ts": "2026-11-25T04:00:01+00:00", "unit": "", "request": f"Write the notes {CANARY}"},
    {"kind": "attempt_start", "ts": "2026-11-25T04:00:02+00:00", "unit": "plan", "attempt": 1, "alias": "opus",
     "executor": "claude", "session_key": "plan.step.1"},
    {"kind": "session_opened", "ts": "2026-11-25T04:00:03+00:00", "unit": "plan", "model": "claude-opus-4-5",
     "transcript": f"/home/someone/{CANARY}.jsonl"},
    {"kind": "agent_run", "ts": "2026-11-25T04:01:00+00:00", "unit": "plan", "attempt": 1, "executor": "claude",
     "cli_version": "2.1.330", "ok": True, "duration_s": 61.5, "usage": {"reported_cost_usd": 0.42},
     "changed_paths": [f"{CANARY}.md", "b.md"], "session_key": "plan.step.1", "error_kind": f"broke {CANARY}"},
    {"kind": "check", "ts": "2026-11-25T04:01:01+00:00", "unit": "plan", "attempt": 1, "result": "fail",
     "notes": f"pytest said {CANARY}", "evidence": CANARY},
    {"kind": "judgement", "ts": "2026-11-25T04:01:30+00:00", "unit": "plan", "attempt": 1, "blockers": ["c-file"],
     "statuses": {"c-file": "UNMET"}, "confidence": 0.8, "gap": f"the judge wrote {CANARY}"},
    {"kind": "agent_run", "ts": "2026-11-25T04:02:00+00:00", "unit": "draft", "attempt": 1, "executor": "claude",
     "cli_version": "2.1.330", "ok": True},
    {"kind": "run_exit", "ts": "2026-11-25T04:03:00+00:00", "unit": "", "exit_code": 0, "reason": "finished",
     "cost_so_far": 1.25},
]


def cand(unit: str, fp: str, cause: str = "judge_unread_pass", **kw: Any) -> Candidate:
    return Candidate(finding=finding(unit=unit, fingerprint=fp, cause=cause, thread="demo/T-9", **kw), confidence=0.9,
                     attributed=True, records=RECORDS, mode="dev", judge_executor="claude",
                     declared={"workflow": "demo", "units": ["plan"], "aliases": ["opus"],  # LRF-B3: the ticket's names
                               "criteria": ["c-file", "c-fixture"]})


def file_all(host: MemoryCodeHost, tmp_path: Path, *cs: Candidate) -> list[dict[str, Any]]:
    return filing.file([decide(c, [], REPO) for c in cs], host, Outbox.at(tmp_path), now=NOW)


def test_one_cause_at_three_units_opens_one_issue(tmp_path: Path) -> None:  # ISS-AC7
    host = MemoryCodeHost()
    res = file_all(host, tmp_path, cand("plan", "a" * 16), cand("expand", "b" * 16), cand("phase", "c" * 16))
    assert len(host.issues) == 1 and not host.comments
    assert [r["op"] for r in res] == ["filed", "grouped", "grouped"] and {r["url"] for r in res} == {host.issues[0]["url"]}
    issue = host.issues[0]
    assert bare(issue["title"]) == "[loop] demo: judge_unread_pass"  # the cause, not one unit
    summary = section(issue["body"], "## Summary")
    assert "`plan`" in summary and "`expand`" in summary and "`phase`" in summary
    for fp in ("a" * 16, "b" * 16, "c" * 16):
        assert f"<!-- {filing.marker(fp)} -->" in issue["body"].splitlines()
    # a fourth unit of the same cause in a later run comments on that issue
    (again,) = file_all(host, tmp_path, cand("code", "d" * 16))
    assert again["op"] == "commented" and len(host.issues) == 1 and host.comments[0]["number"] == 1
    assert "`code`" in host.comments[0]["body"]
    # another cause opens its own issue
    (other,) = file_all(host, tmp_path, cand("phase", "e" * 16, cause="check_fail:phase"))
    assert other["op"] == "filed" and len(host.issues) == 2


def test_an_issue_with_only_a_fingerprint_line_still_takes_its_comments(tmp_path: Path) -> None:  # ISS-AC7, SIL-B2
    host = MemoryCodeHost()
    host.create(REPO, "old", f"<!-- {filing.marker('a' * 16)} -->\nbody", ["tempergraph-loop"])  # filed before ISS-B7
    (res,) = file_all(host, tmp_path, cand("plan", "a" * 16))
    assert res["op"] == "commented" and len(host.issues) == 1
    (other_unit,) = file_all(host, tmp_path, cand("expand", "b" * 16))  # no cause line: another unit files once
    assert other_unit["op"] == "filed" and len(host.issues) == 2


def test_a_cause_closed_as_not_planned_is_muted_at_every_unit(tmp_path: Path) -> None:  # ISS-AC7, ISS-B3
    host = MemoryCodeHost()
    file_all(host, tmp_path, cand("plan", "a" * 16))
    host.close(REPO, 1, "not_planned", ago(5))
    res = file_all(host, tmp_path, cand("expand", "b" * 16), cand("phase", "c" * 16))
    assert [r["op"] for r in res] == ["muted", "muted"] and len(host.issues) == 1 and not host.comments


def test_the_open_and_closed_lists_are_read_once_per_repository(tmp_path: Path) -> None:  # ISS-AC9
    calls: list[str] = []

    class Counting(MemoryCodeHost):
        def loop_issues(self, repo: str, state: str) -> list[dict[str, Any]]:
            calls.append(state)
            return super().loop_issues(repo, state)

    host = Counting()
    file_all(host, tmp_path, cand("plan", "a" * 16), cand("plan", "b" * 16, cause="check_fail:plan"),
             cand("plan", "c" * 16, cause="retry_burst"))
    assert calls == ["open", "closed"] and len(host.issues) == 3
    # an issue the loop has just opened is found by the next filing: no search index stands between them
    calls.clear()
    (res,) = file_all(host, tmp_path, cand("plan", "a" * 16))
    assert res["op"] == "commented" and calls == ["open"]


def test_the_body_carries_environment_run_steps_and_log(tmp_path: Path) -> None:  # ISS-AC8, ISS-AC10
    host = MemoryCodeHost()
    file_all(host, tmp_path, cand("plan", "a" * 16, executor_version="2.1.330", workflow_version="1.2.0"))  # LRF-B2: a version
    text = host.issues[0]["body"]
    env = section(text, "## Environment")
    for want in ("0.3.0", ENGINE_VERSION, "1.2.0","claude", "2.1.330", "claude-opus-4-5", "opus", "dev", "Python"):
        assert want in env, want
    run = section(text, "## Run")
    for want in ("demo/T-9", "Exit code: `0`", "finished", "1.25", "plan` 1", "0.42", "m1"):
        assert want in run, want
    steps = section(text, "## Steps to reproduce")
    assert "tempergraph status demo/T-9 --detail --unit plan" in steps
    assert "tempergraph logs demo/T-9 --kind run" in steps
    assert "tempergraph rerun demo demo/T-9 --from plan --check" in steps
    log = section(text, "## Run log")
    assert "run_started" in log and "run_exit" in log and "agent_run unit=plan" in log
    assert "cli_version=2.1.330" in log and "cost_usd=0.42" in log and "changed_paths=2" in log
    assert "blockers=c-file" in log and "statuses=c-file:UNMET" in log and "result=fail" in log
    assert "unit=draft" not in log  # another unit's records are not shown
    assert CANARY not in text  # request, notes, evidence, gap, transcript, paths and free text never reach it
    assert [ln for ln in text.splitlines() if ln.startswith("## ")][-1] == "## Suggested remedy"


def test_a_seen_again_comment_carries_the_same_context(tmp_path: Path) -> None:  # ISS-AC8, SIL-B2
    host = MemoryCodeHost()
    file_all(host, tmp_path, cand("plan", "a" * 16))
    file_all(host, tmp_path, cand("plan", "a" * 16))
    body = host.comments[0]["body"]
    heads = [ln for ln in body.splitlines() if ln.startswith("## ")]
    assert heads == ["## Environment", "## Run", "## Steps to reproduce", "## Run log", "## Evidence"]
    assert "Seen again" in body and "0.3.0" in body and "agent_run unit=plan" in body and CANARY not in body


def test_the_log_shows_at_most_forty_lines_and_says_how_many_it_left_out() -> None:  # ISS-AC10, LFF-AC11
    many = [RECORDS[0]] + [{"kind": "attempt_start", "ts": f"2026-11-25T04:{n // 60:02d}:{n % 60:02d}", "unit": "plan",
                            "attempt": n} for n in range(55)]
    lines, left = issue_context.log_lines(many, ["plan"])
    assert len(lines) == issue_context.LOG_LINES == 40 and left == 16
    assert "attempt=54" in lines[-1] and "attempt=15" in lines[0] and not any("attempt=14 " in ln + " " for ln in lines)
    host_ctx = issue_context.build(many, [finding(unit="plan")])  # no record made the cause: the last 40 stay
    assert host_ctx["log_left_out"] == 16 and host_ctx["log"] == lines


def test_the_context_of_a_paused_segment_is_built_from_that_segment() -> None:  # ISS-AC13, AC 7
    def seg(t: str, code: int, reason: str, attempt: int, pause: str | None = None) -> list[dict[str, Any]]:
        paused = [{"kind": "pause", "ts": f"2026-11-25T{t}:00:02+00:00", "unit": "plan", "reason": pause}] if pause else []
        return [{"kind": "run_started", "ts": f"2026-11-25T{t}:00:00+00:00"},
                {"kind": "attempt_start", "ts": f"2026-11-25T{t}:00:01+00:00", "unit": "plan", "attempt": attempt},
                {"kind": "attempt_start", "ts": f"2026-11-25T{t}:00:02+00:00", "unit": "other", "attempt": attempt},
                *paused,
                {"kind": "run_exit", "ts": f"2026-11-25T{t}:00:03+00:00", "exit_code": code, "reason": reason}]

    # ISS-AC13, AC 8: a paused segment shows the pause's own reason, not the exit record's
    records = seg("01", 3, "budget", 1, "unresolved_gap") + seg("02", 3, "escalation", 2, "retries_spent") \
        + seg("03", 0, "finished", 3)
    facts = {"reason": "unresolved_gap", "unit": "plan", "item": "-", "decision": "proceed", "caller": "agent",
             "ruling": "given", "feedback": "not given", "touch": "rescue,steer", "workspace": "unchanged",
             "next_gate": "none"}
    ctx = issue_context.build(records, [finding(unit="plan")], segment_started="2026-11-25T01:00:00+00:00", facts=facts)
    assert ctx["run"]["started"] == "2026-11-25T01:00:00"
    assert ctx["run"]["exit_code"] == 3 and ctx["run"]["exit_reason"] == "unresolved_gap"
    bare = issue_context.build(records, [finding(unit="plan")], segment_started="2026-11-25T02:00:00+00:00")
    assert "facts" not in bare["run"] and bare["run"]["exit_reason"] == "retries_spent"  # also with no facts row
    # every fact of SIL-B37, a touch of two classes included (SIL-B43), as ids and enums
    assert ctx["run"]["facts"] == ("pause=unresolved_gap unit=plan decision=proceed caller=agent "  # LRF-B21: no item
                                   "ruling=given feedback=not_given touch=rescue,steer workspace=unchanged "
                                   "next_gate=none")
    odd = issue_context.build(records, [finding(unit="plan")], segment_started="2026-11-25T01:00:00+00:00",
                              facts={**facts, "touch": "rescue,/a/path", "item": "/a/path"})
    assert "touch=" not in odd["run"]["facts"] and "item=" not in odd["run"]["facts"]  # a non-id is left out
    assert any("attempt=1" in ln for ln in ctx["log"]) and not any("attempt=2" in ln or "attempt=3" in ln
                                                                  for ln in ctx["log"])
    assert not any("unit=other" in ln for ln in ctx["log"])
    last = issue_context.build(records, [finding(unit="plan")])  # a finding of the last segment: as today
    assert last["run"]["exit_code"] == 0 and last["run"]["exit_reason"] == "finished" and "facts" not in last["run"]
    assert any("attempt=3" in ln for ln in last["log"])
    gone = issue_context.build(records, [finding(unit="plan")], segment_started="1999-01-01T00:00:00+00:00")
    assert gone == last  # a segment start that is not found gives the last segment


def test_the_facts_line_of_a_paused_segment_shows_the_operator_reason() -> None:  # SIL-AC60, ISS-B15, AC 4
    records = [{"kind": "run_started", "ts": "2026-11-25T01:00:00+00:00"},
               {"kind": "pause", "ts": "2026-11-25T01:00:02+00:00", "unit": "plan", "reason": "unresolved_gap"},
               {"kind": "run_exit", "ts": "2026-11-25T01:00:03+00:00", "exit_code": 3, "reason": "budget"}]
    facts = {"reason": "unresolved_gap", "unit": "plan", "decision": "proceed", "operator_reason": "judge_error"}
    given = issue_context.build(records, [finding(unit="plan")], segment_started="2026-11-25T01:00:00+00:00", facts=facts)
    assert given["run"]["facts"].endswith("operator_reason=judge_error") or "operator_reason=judge_error" in given["run"]["facts"]
    none = issue_context.build(records, [finding(unit="plan")], segment_started="2026-11-25T01:00:00+00:00",
                               facts={**facts, "operator_reason": "not given"})
    assert "operator_reason=not_given" in none["run"]["facts"]
    odd = issue_context.build(records, [finding(unit="plan")], segment_started="2026-11-25T01:00:00+00:00",
                              facts={**facts, "operator_reason": "/a/path"})
    assert "operator_reason=" not in odd["run"]["facts"]  # a value that is not an id is left out


@pytest.mark.parametrize("value", [f"two words {CANARY}", "/a/path", "x" * 65, {"k": "a b"}, [f"{CANARY} y"]])
def test_a_value_that_is_not_an_id_enum_or_number_is_left_out(value: Any) -> None:  # ISS-AC10, SIL-AC2
    rec = [{"kind": "run_started", "ts": "t"}, {"kind": "agent_run", "unit": "plan", "reason": value, "model": value}]
    (_, line), _ = issue_context.log_lines(rec, ["plan"])
    assert "reason=" not in line and "model=" not in line


@pytest.mark.parametrize("value", ["claude-opus@x", "@someone", "a@b.c"])
def test_a_value_that_holds_an_at_sign_is_left_out(value: Any) -> None:  # ISS-AC10
    rec = [{"kind": "run_started", "ts": "t"},
           {"kind": "agent_run", "unit": "plan", "model": value, "executor": value, "reason": [value, "ok_one"],
            "statuses": {value: "UNMET", "c-ok": "UNMET", "c-two": value}},
           {"kind": "judgement", "unit": "plan",
            "statuses": [{"n": 1, "id": value, "status": "UNMET"}, {"n": 2, "id": "c-list", "status": "UNMET"}]},
           {"kind": "session_opened", "unit": "plan", "model": value},
           {"kind": "attempt_start", "unit": "plan", "executor": value, "alias": value},
           # LRF-B4: a reason is a word of the closed list and only a pause-like record shows one
           {"kind": "pause", "unit": "plan", "reason": [value, "blocked"]}]
    # LRF-B3: an id is shown only when the ticket declares it
    lines, _ = issue_context.log_lines(rec, ["plan"], declared={"criteria": ["c-ok", "c-list"]})
    assert lines and not any("@" in ln for ln in lines)
    assert any("reason=blocked" in ln for ln in lines)  # the element that passes stays
    assert any("c-ok:UNMET" in ln for ln in lines)  # the pair that passes stays
    assert any("statuses=c-list:UNMET" in ln for ln in lines)  # the same for the list shape
    env = issue_context.environment(rec, ["plan"], mode=value, judge_executor=value)
    assert "@" not in json.dumps(env)
    assert "executors" not in env and "judge_executor" not in env and "improvement_mode" not in env


def test_a_unit_name_with_an_at_sign_is_left_out_of_the_log_and_the_unit_list() -> None:  # ISS-AC10
    rec = [{"kind": "run_started", "ts": "t"}, {"kind": "agent_run", "unit": "pl@n", "ok": True},
           {"kind": "agent_run", "unit": "plan", "ok": True}]
    lines, _ = issue_context.log_lines(rec, ["pl@n", "plan"])
    assert not any("@" in ln for ln in lines)
    assert any("unit=plan" in ln for ln in lines)
    run = issue_context.run_facts(rec, {"thread": "demo/T-1"}, ["pl@n", "plan"])
    assert "@" not in json.dumps(run)
    assert "@" not in json.dumps(issue_context.run_facts(rec, {"thread": "d@mo/T-1", "rerun_of": "a@b"}, ["plan"]))


def test_a_model_id_and_unit_name_without_an_at_sign_are_shown() -> None:  # ISS-AC10
    rec = [{"kind": "run_started", "ts": "t"}, {"kind": "session_opened", "unit": "plan", "model": "claude-opus-4-5"}]
    env = issue_context.environment(rec, ["plan"])
    assert env["models"] == ["claude-opus-4-5"]
    lines, _ = issue_context.log_lines(rec, ["plan"])
    assert any("unit=plan" in ln and "model=claude-opus-4-5" in ln for ln in lines)


def test_a_model_of_an_agent_run_and_a_word_no_closed_list_holds_are_left_out_and_the_line_is_built() -> None:
    # LRF-AC9: a `model` is read from a `session_opened` record only; a `result` or `verdict` outside its list is left out
    rec = [{"kind": "run_started", "ts": "t"}, {"kind": "session_opened", "unit": "plan", "model": "claude-opus-4-5"},
           {"kind": "agent_run", "unit": "plan", "model": "onewordmodel", "executor": "claude", "ok": True},
           {"kind": "check", "unit": "plan", "result": "zq9canary"}, {"kind": "gate", "unit": "plan", "verdict": "zq9canary"}]
    env = issue_context.environment(rec, ["plan"])
    assert env["models"] == ["claude-opus-4-5"]
    lines, _ = issue_context.log_lines(rec, ["plan"])
    text = "\n".join(lines)
    assert "onewordmodel" not in text and "zq9canary" not in text
    assert any(ln.startswith("check") for ln in lines) and any(ln.startswith("agent_run") for ln in lines)
    assert any("model=claude-opus-4-5" in ln for ln in lines)
    got = issue_context.answers(rec, [finding(unit="plan", cause="judge_blocked:c1")], ["plan"], declared={"units": ["plan"]})
    assert "zq9canary" not in "".join(got.values()) and "verdicts not recorded" in got["what_happened"]


def test_a_loop_child_files_an_issue_with_the_runs_context(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # ISS-AC8, ISS-AC10: end to end through the loop's child
    from tempergraph.executors.standins import standin
    from tempergraph.improve import child

    from .test_loop_child import blocked_run, judge_says, second_thread, tickets
    from .test_run import registry

    blocked_run(repo, "CX-1", monkeypatch)
    second_thread(repo, "CX-1")  # HLF-B1: a second thread recorded the finding, so it is not held
    (t,) = tickets()
    doc = json.loads(t.read_text())
    t.write_text(json.dumps({**doc, "issue_repository": REPO}))
    host = MemoryCodeHost()
    child.drain(registry=registry(standin("claude", judges=[judge_says(0.9)])), host=lambda: host)
    (issue,) = host.issues
    text = issue["body"]
    assert ENGINE_VERSION in section(text, "## Environment")
    assert "demo/CX-1" in section(text, "## Run") and "tempergraph status demo/CX-1" in text
    assert "attempt_start unit=draft" in section(text, "## Run log") and "run_exit" in section(text, "## Run log")
    assert "Release 1.2 notes" not in text  # no request text
    assert text.splitlines()[0] == "Written by tempergraph's improvement loop (unconfirmed)."


def test_the_first_line_of_an_issue_and_a_comment_holds_none_of_the_runs_free_text(tmp_path: Path) -> None:
    # ISS-AC10: the canary of the run's free text is in no first line and not in the run-log excerpt
    records = [{"kind": "run_started", "ts": "2026-11-25T04:00:00+00:00"},
               {"kind": "agent_run", "ts": "2026-11-25T04:01:00+00:00", "unit": "draft",
                "reason": f"two words {CANARY}", "model": f"two words {CANARY}", "note": f"a b {CANARY}", "ok": False}]
    host = MemoryCodeHost()
    for fp in ("ab12cd34ef56ab78", "cd34ef56ab78ab12"):
        c = Candidate(finding=finding(fingerprint=fp, request=CANARY, note=CANARY, thread="demo/T-9"),
                      confidence=0.9, attributed=True, records=records)
        filing.file([decide(c, [], REPO)], host, Outbox.at(tmp_path), now=NOW)
    assert len(host.issues) == 1 and len(host.comments) == 1
    for text in (host.issues[0]["body"], host.comments[0]["body"]):
        assert text.splitlines()[0] == "Written by tempergraph's improvement loop (unconfirmed)."
        assert CANARY not in text.splitlines()[0] and CANARY not in section(text, "## Run log")


def _check_records(failed: list[str], *, kind: str = "check") -> list[dict[str, Any]]:
    return [{"kind": "run_started", "ts": "2026-11-25T04:00:00+00:00"},
            {"kind": kind, "ts": "2026-11-25T04:00:05+00:00", "unit": "draft", "attempt": 1, "result": "FAIL",
             "failed": failed}]


def _one_issue(tmp_path: Path, f: dict[str, Any], records: list[dict[str, Any]], declared: Any) -> str:
    host = MemoryCodeHost()
    c = Candidate(finding=f, confidence=0.9, attributed=True, records=records, declared=declared)
    filing.file([decide(c, [], REPO)], host, Outbox.at(tmp_path), now=NOW)
    return str(host.issues[0]["body"])


def test_a_declared_criterion_a_check_names_as_failed_is_written(tmp_path: Path) -> None:  # LRF-AC2, AC 1
    f = finding(cause="check_fail:draft", unit="draft", failed=["cites-sources"], thread="demo/T-9")
    text = _one_issue(tmp_path, f, _check_records(["cites-sources"]), {"criteria": ["cites-sources"]})
    assert "`cites-sources`" in section(text, "## Evidence")
    assert "failed=cites-sources" in section(text, "## Run log")


def test_a_word_no_declaration_or_record_names_is_in_no_field(tmp_path: Path) -> None:  # LRF-AC2
    # the id-shaped canary stands in the finding and in a record that is not a check: no field holds it
    f = finding(cause="check_fail:draft", unit="draft", failed=["k4w7"], thread="demo/T-9")
    text = _one_issue(tmp_path, f, _check_records(["k4w7"], kind="agent_run"), {"workflow": "demo"})
    assert "k4w7" not in text.replace("check_fail:redacted", "")
    assert "failed not recorded" in section(text, "## Evidence")
    # a ticket with no declared names reads `not recorded` for an id and raises nothing
    bare = _one_issue(tmp_path / "b", f, _check_records(["k4w7"], kind="agent_run"), None)
    assert "k4w7" not in bare and "failed not recorded" in section(bare, "## Evidence")


def test_a_unit_of_64_characters_is_written_and_one_of_65_is_left_out() -> None:  # LRF-AC2
    ok, long = "u" * 64, "u" * 65
    rec = [{"kind": "run_started", "ts": "t"}, {"kind": "agent_run", "unit": ok, "ok": True},
           {"kind": "agent_run", "unit": long, "ok": True}]
    lines, _ = issue_context.log_lines(rec, [ok, long])
    assert any(f"unit={ok} " in ln + " " for ln in lines)
    assert long not in "\n".join(lines)


def test_an_enum_is_written_and_a_two_word_reason_is_left_out(monkeypatch: pytest.MonkeyPatch) -> None:  # LRF-AC2
    monkeypatch.setattr(issue_context.platform, "machine", lambda: "x86_64")
    rec = [{"kind": "run_started", "ts": "t"}, {"kind": "pause", "unit": "plan", "reason": "escalate"},
           {"kind": "pause", "unit": "plan", "reason": "two words"}]
    lines, _ = issue_context.log_lines(rec, ["plan"])
    assert any("reason=escalate" in ln for ln in lines) and not any("two words" in ln or "two_words" in ln for ln in lines)
    assert issue_context.environment(rec, ["plan"])["arch"] == "x86_64"


def _rule_records() -> list[dict[str, Any]]:
    return [{"kind": "run_started", "ts": "2026-11-25T04:00:00+00:00"},
            {"kind": "budget", "unit": "plan", "counter": "loops:draft", "used": 1, "limit": 2},
            {"kind": "budget", "unit": "plan", "counter": "loops:draft", "used": 2, "limit": 2},
            {"kind": "budget", "unit": "other", "counter": "loops:draft", "used": 9, "limit": 9},
            {"kind": "check", "unit": "plan", "result": "FAIL", "failed": ["a", "b"]},
            {"kind": "check", "unit": "plan", "result": "FAIL", "failed": ["c"]},
            {"kind": "judgement", "unit": "plan", "blockers": ["c1"]},
            {"kind": "judgement", "unit": "plan", "blockers": ["c2", "c3"]}]


def test_the_rule_facts_hold_the_budget_the_failed_ids_and_the_blockers_apart() -> None:  # LRR-AC2, AC 1
    declared = {"criteria": ["a", "b", "c", "c1", "c2", "c3"]}  # an id is written only when the ticket declares it
    ctx = issue_context.build(_rule_records(), [finding(unit="plan")], declared=declared)
    facts = ctx["rule_facts"]
    assert (facts["loop_budget_used"], facts["loop_budget_limit"]) == (2, 2)  # the latest record at the unit
    assert facts["check_failed"] == [["a", "b"], ["c"]]  # the ids of each failing check, not joined
    assert facts["judge_blocked"] == [["c1"], ["c2", "c3"]]  # the blockers of each judgement, apart from the above


def test_a_part_with_no_record_is_none_in_the_rule_facts() -> None:  # LRR-AC2, AC 1
    bare = [{"kind": "run_started", "ts": "2026-11-25T04:00:00+00:00"},
            {"kind": "agent_run", "unit": "plan", "ok": True}]
    facts = issue_context.build(bare, [finding(unit="plan")])["rule_facts"]
    assert facts == {"loop_budget_used": None, "loop_budget_limit": None, "check_failed": None, "judge_blocked": None}
    # a check with no id, a judgement with no blocker: the part is recorded and empty, not missing
    some = [bare[0], {"kind": "check", "unit": "plan", "result": "FAIL"},
            {"kind": "judgement", "unit": "plan", "blockers": []}]
    got = issue_context.build(some, [finding(unit="plan")])["rule_facts"]
    assert got["check_failed"] == [[]] and got["judge_blocked"] == [[]]
    assert got["loop_budget_used"] is None and got["loop_budget_limit"] is None


def test_the_rule_facts_leave_out_an_id_the_id_type_does_not_admit() -> None:  # LRR-AC2, AC 1
    recs = [{"kind": "run_started", "ts": "t"},
            {"kind": "check", "unit": "plan", "result": "FAIL", "failed": ["ok-id", f"two words {CANARY}", "/a/path"]}]
    got = issue_context.build(recs, [finding(unit="plan")], declared={"criteria": ["ok-id"]})
    assert got["rule_facts"]["check_failed"] == [["ok-id"]]


def test_the_names_a_ticket_declares_admit_an_id_the_records_do_not_name() -> None:  # LRF-AC2
    rec = [{"kind": "run_started", "ts": "t"},
           {"kind": "judgement", "unit": "plan", "blockers": ["declared-one"], "statuses": {"declared-one": "UNMET"}}]
    lines, _ = issue_context.log_lines(rec, ["plan"], declared={"criteria": ["declared-one"]})
    assert any("statuses=declared-one:UNMET" in ln for ln in lines)
