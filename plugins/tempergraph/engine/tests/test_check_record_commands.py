"""The `check` record states what each command a check asked for did (CRR-B5 to CRR-B7, CRR-AC4).

Real runs: a gate whose check asks for commands listed in the environment variable `CRC_PLAN` (the check may run in a
worker process, so the list travels through the environment). The record in `run.jsonl` lists each command with its
state, a count and a digest, and holds no argument text. Nothing here names a workflow.
"""

from __future__ import annotations

import dataclasses
import json
import os
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import CheckFinding, CheckResult, Gate, Judge, Routing, Step, Workflow
from tempergraph.executors.standins import answer, standin

from .fixtures.workflows import crit, named
from .test_run import go, judge, records

PLAN_ENV = "CRC_PLAN"
CANARY = "canaryarg7731"
LOG = f"git log --oneline --grep={CANARY}"  # finishes with no output; its argument text must never be recorded
SLOW = "python -m timeit -n 1000000000 pass"  # runs far past its limit of one second
STATUS = "git status"
KEYS = ("commands", "command_count", "command_digest")


def call(cmd: str, **kw: Any) -> dict[str, Any]:
    return {"cmd": cmd, "kw": kw}


def asking(ctx: Any) -> CheckResult:
    """Runs the calls of the plan the environment holds, for the joined check or the gate's check, never for an item."""
    if getattr(ctx, "item", None) is not None:
        return CheckResult(result="PASS", evidence="item", findings=[CheckFinding(status="pass", criterion="c-item")])
    for c in json.loads(os.environ[PLAN_ENV]):
        ctx.run(c["cmd"], **c["kw"])
    return CheckResult(result="PASS", evidence="done",
                       findings=[CheckFinding(status="pass", criterion="c1", place="notes.md", message="ok")])


def four(first: str = LOG, last: str = STATUS, *, reuse: bool = True, finish: bool = False) -> list[dict[str, Any]]:
    """Four commands: one that runs, one answered from it (`reuse`), one killed at its limit, one with no time to start."""
    return [call(first, reuse=True, leave_out=["notes.md"]),
            call(first, reuse=reuse, leave_out=["notes.md"]),
            call(SLOW, timeout_s=1),
            call(last, **({} if finish else {"min_start_s": 10**9}))]


def flow() -> Any:
    units = {"build": Step(prompt="Build {request}", tools=["read"],
                           gate=Gate(check=asking, check_timeout_s=60, judge=Judge(stance="V."),
                                     criteria=[crit("c1")]))}
    return named(Workflow(order=["build"], units=units, issue_repository="acme/x", allow_commands=("git", "python"),
                          routing=Routing(description="A gate whose check asks for commands")))


def checks_of(repo: Path, plan: list[dict[str, Any]], task: str, monkeypatch: pytest.MonkeyPatch,
              spec: Any = None) -> dict[str, Any]:
    monkeypatch.setenv(PLAN_ENV, json.dumps(plan))
    ex = standin("claude", steps=[answer("Built.", session_id="s")] * 3, judges=[judge()] * 3)
    go(repo, ex, spec or flow(), task=task)
    found = [r for r in records(repo, task) if r["kind"] == "check" and r["unit"] == "build"]
    assert found, "no check record"
    return found[-1]


def test_crr_ac4_the_record_lists_each_command_with_its_state_in_order(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # CRR-AC4, AC 4, CRR-B5, CRR-B6: run, reused, killed and not started, in the order the check asked
    rec = checks_of(repo, four(), "S-1", monkeypatch)
    cmds = rec["commands"]
    assert [c["state"] for c in cmds] == ["run", "reused", "killed", "not_started"]
    assert rec["command_count"] == 4 and isinstance(rec["command_digest"], str) and rec["command_digest"]
    for c in cmds:
        assert {"state", "prefix", "cwd", "at_base"} <= set(c)
        assert c["at_base"] is False
    assert cmds[0]["prefix"] == cmds[1]["prefix"]
    assert cmds[0]["left_out"] == ["notes.md"] and cmds[1]["left_out"] == ["notes.md"]  # the calls that named paths
    assert "left_out" not in cmds[2] and "left_out" not in cmds[3]
    assert CANARY not in json.dumps({k: rec[k] for k in KEYS})


def test_crr_ac4_a_map_units_joined_check_lists_its_commands_too(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # CRR-AC4, CRR-B6: the joined check (`item` null); an item's check asked for none and holds none of the keys
    from .test_map_concurrent import concurrent
    from .test_map_concurrent import go as go_map
    from .test_map_concurrent_writers import TWO, Writes

    monkeypatch.setenv(PLAN_ENV, json.dumps(four()))
    spec = concurrent(tools=("read", "write"), check=asking, item_gate={"check_timeout_s": 60})
    spec = dataclasses.replace(spec, allow_commands=("git", "python"))
    go_map(repo, spec, Writes(TWO, {"p1": {"one.txt": "1\n"}, "p2": {"two.txt": "2\n"}}))
    recs = [r for r in records(repo, "M-1") if r["kind"] == "check" and r["unit"] == "phase"]
    none_item = [r for r in recs if r.get("item") is None]
    assert len(none_item) == 1, [(r["unit"], r.get("item"), r["result"]) for r in recs]
    (joined,) = none_item
    assert [c["state"] for c in joined["commands"]] == ["run", "reused", "killed", "not_started"]
    assert joined["command_count"] == 4 and joined["command_digest"]
    items = [r for r in recs if r.get("item") is not None]
    assert items and all(not any(k in r for k in KEYS) for r in items)


def test_crr_ac4_the_same_commands_give_the_same_digest_and_a_different_list_another(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # CRR-AC4, CRR-B6, CRR-B7: the digest follows the list of commands, not their states or their argument text
    base = checks_of(repo, four(), "S-1", monkeypatch)
    again = checks_of(repo, four(reuse=False, finish=True), "S-2", monkeypatch)  # run, run, killed, run
    assert [c["state"] for c in again["commands"]] == ["run", "run", "killed", "run"]
    assert (again["command_digest"], again["command_count"]) == (base["command_digest"], base["command_count"])
    other_argument = checks_of(repo, four(last=f"{STATUS} -s"), "S-3", monkeypatch)
    assert other_argument["command_digest"] != base["command_digest"]
    reordered = checks_of(repo, list(reversed(four())), "S-4", monkeypatch)
    assert reordered["command_digest"] != base["command_digest"] and reordered["command_count"] == 4
    shorter = checks_of(repo, four()[:3], "S-5", monkeypatch)
    assert shorter["command_digest"] != base["command_digest"] and shorter["command_count"] == 3
    for rec in (base, again, other_argument, reordered, shorter):
        assert CANARY not in json.dumps({k: rec[k] for k in KEYS})  # no argument text in what the record adds


def test_crr_ac4_a_command_with_a_folder_keeps_its_digest_and_entry_fields_when_it_does_not_start(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # CRR-AC4, CRR-B6, CRR-B7: a command run in a folder gives the same digest, prefix and folder whether it ran, did not
    # start for lack of time, or was asked at the base and did not start
    (repo / "sub").mkdir()
    in_sub = f"cd sub && {STATUS}"
    ran = checks_of(repo, [call(in_sub)], "S-7", monkeypatch)
    skipped = checks_of(repo, [call(in_sub, min_start_s=10**9)], "S-8", monkeypatch)
    at_base = checks_of(repo, [call(in_sub, min_start_s=10**9, at_base=True)], "S-9", monkeypatch)
    assert [c["state"] for c in ran["commands"]] == ["run"]
    assert [c["state"] for c in skipped["commands"]] == ["not_started"]
    assert [c["state"] for c in at_base["commands"]] == ["not_started"]
    for rec in (ran, skipped):
        assert (rec["commands"][0]["prefix"], rec["commands"][0]["cwd"]) == ("git", "sub")
    assert (at_base["commands"][0]["prefix"], at_base["commands"][0]["cwd"]) == ("git", "sub")
    assert skipped["command_digest"] == ran["command_digest"]
    assert at_base["command_digest"] != ran["command_digest"]  # the at_base flag is part of the list


REASONS = {"command refused", "overlay needs at_base", "overlay path names no file",
           "overlay path outside the workspace", "overlay path in the state root", "overlay path in the git folder",
           "overlay path holds a NUL byte", "overlay path name too long", "overlay names too many files",
           "overlay files too large", "python path outside the workspace",
           "not a base run: environment cannot be cleaned", "no time left", "no base commit",
           "folder not in base commit", "checkout failed", "no turn", "left to the gate", "runner missing", "limit"}


def test_crr_ac8_each_overlay_refusal_is_an_entry_with_its_own_word(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # CRR-AC8, CRR-B10: one fixture call for each overlay cause, read from the check record
    (repo / "big.bin").write_bytes(b"\0" * 33_554_433)
    plan = [call(STATUS, overlay=["a.py"]), call(STATUS, at_base=True, overlay=["nope.py"]),
            call(STATUS, at_base=True, overlay=["../x"]), call(STATUS, at_base=True, overlay=[".tempergraph/x"]),
            call(STATUS, at_base=True, overlay=[".git/config"]), call(STATUS, at_base=True, overlay=["a\x00b"]),
            call(STATUS, at_base=True, overlay=["a" * 256]),
            call(STATUS, at_base=True, overlay=[f"f{i}.py" for i in range(501)]),
            call(STATUS, at_base=True, overlay=["big.bin"])]
    rec = checks_of(repo, plan, "S-12", monkeypatch)
    assert [c["reason"] for c in rec["commands"]] == [
        "overlay needs at_base", "overlay path names no file", "overlay path outside the workspace",
        "overlay path in the state root", "overlay path in the git folder", "overlay path holds a NUL byte",
        "overlay path name too long", "overlay names too many files", "overlay files too large"]
    assert {c["state"] for c in rec["commands"]} == {"not_started"}
    assert all(c["reason"] in REASONS for c in rec["commands"])
    assert "a\x00b" not in json.dumps(rec["commands"]) and "big.bin" not in json.dumps(
        [{k: v for k, v in c.items() if k != "overlay"} for c in rec["commands"]])


def test_crr_ac8_each_base_turn_gate_and_runner_cause_is_an_entry_with_its_own_word(
        repo: Path, tmp_path: Path) -> None:
    # CRR-AC8, CRR-B10: one context call for each cause the record test cannot reach; the entries are the record's own
    import json as _json

    from tempergraph.run.checks import command_entries

    from .test_check_at_base import make

    head = _git(repo, "rev-parse", "HEAD")
    causes: dict[str, Any] = {}

    def entry(tag: str, base: str | None, cmd: str, *, prepare: Any = None, **kw: Any) -> str | None:
        ctx = make(repo, tmp_path, base, base_dir=tmp_path / f"bases-{tag}", tag=tag)
        ctx.allow = (*ctx.allow, "sleep", MISSING)
        if prepare is not None:
            prepare(ctx)
        r = ctx.run(cmd, **kw)
        assert r.not_started and not r.finished and r.exit_code is None, tag
        (e,), _, _ = command_entries([_json.loads(_json.dumps(r.to_json()))])
        assert e["state"] == "not_started"
        ctx.cleanup()
        return e.get("reason")

    def turn_spent(ctx: Any) -> None:
        ctx.turn_home, ctx.turn_lock, ctx.turn_thread, ctx.turn_off = tmp_path / "home", tmp_path / "me.lock", "wf/me", True

    def previewing(ctx: Any) -> None:
        ctx.preview = True

    (repo / "tempergraph.commands.json").write_text(
        _json.dumps({"schema_version": 1, "long_commands": ["sleep"]}), encoding="utf-8")
    causes["no time left"] = entry("a", head, STATUS, min_start_s=10**9)
    causes["no base commit"] = entry("b", "", STATUS, at_base=True)
    causes["folder not in base commit"] = entry("c", head, "cd newpkg && git status", at_base=True)
    causes["checkout failed"] = entry("d", "0" * 40, STATUS, at_base=True)
    causes["no turn"] = entry("e", head, "sleep 0.2", prepare=turn_spent, timeout_s=100)
    causes["left to the gate"] = entry("f", head, STATUS, prepare=previewing, min_start_s=10**9)
    causes["runner missing"] = entry("g", head, f"{MISSING} --go")
    assert {k: v for k, v in causes.items() if k != v} == {}
    assert set(causes) <= REASONS


def _git(repo: Path, *args: str) -> str:
    import subprocess

    return subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()


def test_crr_ac8_an_entry_holds_only_its_runs_own_word_and_none_is_made_up() -> None:
    # CRR-AC8, CRR-B10: a killed run with no reason reads `limit`; a not-started run with none has no `reason`
    from tempergraph.run.checks import command_entries
    from tempergraph.run.commands import CommandRun

    runs = [CommandRun(argv=("x",), timed_out=True).to_json(), CommandRun(argv=("x",), not_started=True).to_json(),
            CommandRun(argv=("x",), not_started=True, reason="no turn").to_json(),
            CommandRun(argv=("x",), finished=True, exit_code=0).to_json()]
    entries, _, _ = command_entries(runs)
    assert [e.get("reason") for e in entries] == ["limit", None, "no turn", None]
    assert "reason" not in entries[1]


def test_crr_ac6_crr_ac8_every_refused_call_is_an_entry_with_a_reason_and_no_argument_text(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # CRR-AC6, CRR-AC8, CRR-B8, CRR-B10, AC 2: a refused text, overlay, python path and environment at the base
    # the suite's own entry (the engine's source) stays, so that a worker process finds the engine; the entry that
    # cannot be cleaned is a symbolic link that loops (a path into the workspace is cleaned and starts)
    loop = repo.parent / "loop-link"
    loop.symlink_to("loop-link")
    monkeypatch.setenv("PYTHONPATH", os.pathsep.join(p for p in (os.environ.get("PYTHONPATH"), str(loop)) if p))
    plan = [call(f"curl {CANARY}"), call(STATUS, at_base=True, overlay=["nope.py"]),
            call(STATUS, python_path=["../x"]), call(STATUS, at_base=True), call(STATUS)]
    rec = checks_of(repo, plan, "S-10", monkeypatch)
    cmds = rec["commands"]
    assert [c["state"] for c in cmds] == ["not_started"] * 4 + ["run"]
    assert rec["command_count"] == 5
    assert [c["reason"] for c in cmds[:4]] == [
        "command refused", "overlay path names no file", "python path outside the workspace",
        "not a base run: environment cannot be cleaned"]
    assert cmds[1]["at_base"] is True and cmds[1]["overlay"] == ["nope.py"]
    assert "reason" not in cmds[4]
    assert CANARY not in json.dumps({k: rec[k] for k in KEYS})


def test_crr_ac8_a_killed_and_an_unstarted_entry_hold_a_reason_of_the_closed_set(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # CRR-AC8, CRR-B10: reasons `limit` and `no time left`; run and reused entries hold none
    rec = checks_of(repo, four(), "S-11", monkeypatch)
    cmds = rec["commands"]
    assert [c["state"] for c in cmds] == ["run", "reused", "killed", "not_started"]
    assert [c.get("reason") for c in cmds] == [None, None, "limit", "no time left"]
    assert all(c["reason"] in REASONS for c in cmds if c["state"] in ("killed", "not_started"))


def test_crr_ac6_the_previews_counts_keep_their_four_words_with_a_refused_call() -> None:
    # CRR-AC6, LTG-B7: a refused call is no run, reuse, kill or left command
    from tempergraph.run.checks import command_counts
    from tempergraph.run.commands import CommandRun

    refused = CommandRun(argv=("curl",), not_started=True, reason="command refused").to_json()
    assert command_counts([refused]) == {"run": 0, "reused": 0, "killed": 0, "left_to_gate": 0}


MISSING = "tg-no-such-program-4417"


def test_crr_ac7_a_command_whose_program_is_missing_did_not_start(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # CRR-AC7, CRR-B9, AC 2: through the context and through the record
    import time

    from tempergraph.run.checks import CheckContext, GitFacts

    ctx = CheckContext(unit="draft", workdir=repo, request={}, visit=1, attempt=1, allow=(MISSING,),
                       git=GitFacts(base="", head=""), out_dir=repo.parent / "out-missing",
                       deadline_at=time.monotonic() + 60)
    r = ctx.run(f"{MISSING} --go")
    assert r.not_started is True and r.finished is False and r.exit_code is None
    spec = dataclasses.replace(flow(), allow_commands=(MISSING,))
    rec = checks_of(repo, [call(f"{MISSING} --go")], "S-12", monkeypatch, spec=spec)
    (entry,) = rec["commands"]
    assert entry["state"] == "not_started" and entry["reason"] == "runner missing"


def _pause(repo: Path, plan: list[dict[str, Any]], monkeypatch: pytest.MonkeyPatch, task: str) -> Any:
    monkeypatch.setenv(PLAN_ENV, json.dumps(plan))
    ex = standin("claude", steps=[answer("Built.", session_id="s")] * 3, judges=[judge()] * 3)
    spec = dataclasses.replace(flow(), units={"build": dataclasses.replace(
        flow().units["build"], gate=Gate(check=undecided, check_timeout_s=60, judge=Judge(stance="V."),
                                         criteria=[crit("c1")]))})
    return go(repo, ex, spec, task=task)


def undecided(ctx: Any) -> CheckResult:
    """FAIL when the last command ran and failed, MAYBE for any other state."""
    for c in json.loads(os.environ[PLAN_ENV]):
        ctx.run(c["cmd"], **c["kw"])
    failed = ctx.runs[-1].ran_and_failed
    return CheckResult(result="FAIL" if failed else "MAYBE", evidence="e",
                       findings=[CheckFinding(status="fail" if failed else "maybe", criterion="c1", place="notes.md",
                                              message="m")])


@pytest.mark.parametrize(("plan", "why"), [
    ([call(f"curl {CANARY}")], "environmental"), ([call(STATUS, min_start_s=10**9)], "environmental"),
    ([call(SLOW, timeout_s=1)], "command_killed")], ids=["refused", "not-started", "killed"])
def test_crr_ac9_a_not_run_command_is_no_failure_and_the_gate_pauses_instead_of_failing(
        repo: Path, monkeypatch: pytest.MonkeyPatch, plan: list[dict[str, Any]], why: str) -> None:
    # CRR-AC9, CRR-B11, NDC-B2, NDC-B3: the check read `ran_and_failed` as no and answered MAYBE, never FAIL
    out = _pause(repo, plan, monkeypatch, "S-13")
    assert out.payload["kind"] == "escalation" and out.payload["reason"] == why, out.message
    rec = [r for r in records(repo, "S-13") if r["kind"] == "check"][-1]
    assert rec["command_count"] == 1 and rec["commands"][0]["state"] != "run"
    if why == "environmental":  # a killed command's check is read as the kill's own pause (KIL-B4), not as MAYBE
        assert rec["result"] == "MAYBE"


def test_crr_ac9_a_finished_command_with_a_failing_exit_code_is_a_failure(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # CRR-AC9, CRR-B11
    _pause(repo, [call("git show HEAD:absent.txt")], monkeypatch, "S-14")
    rec = [r for r in records(repo, "S-14") if r["kind"] == "check"][-1]
    assert rec["result"] == "FAIL" and rec["commands"][0]["state"] == "run"


def test_crr_ac4_a_check_that_asked_for_no_command_holds_none_of_the_keys(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # CRR-AC4, CRR-B7
    rec = checks_of(repo, [], "S-6", monkeypatch)
    assert rec["result"] == "PASS"
    assert not any(k in rec for k in KEYS)
