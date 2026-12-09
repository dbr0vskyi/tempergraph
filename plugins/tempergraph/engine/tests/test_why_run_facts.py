"""The stop document's run facts, on state a real run wrote (x-o1b; STD-B7, STD-AC4)."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import CheckResult, Routing, Workflow, callable_ref
from tempergraph.catalog import Catalog
from tempergraph.constants import ExitCode
from tempergraph.contracts import WorkflowSpec
from tempergraph.durability.status import row as status_row
from tempergraph.executors.standins import answer, standin
from tempergraph.observe import stop_document
from tempergraph.observe.detail import detail
from tempergraph.run.runner import resume
from tempergraph.store.layout import run_dir, state_root_path

from . import test_run, test_subworkflow_run
from .fixtures.subworkflows import home_dir, register_workflow
from .fixtures.workflows import named, two_step
from .test_cli import cli
from .test_parallel import FAIL, MET, NO_SLEEP, ByUnit, go, step, wf
from .test_run import DRAFT, REVIEW, judge, registry, verdict_block
from .test_stop_document import NOW, check_same_facts
from .test_subworkflow_run import WORK, parent


def runs_git_status(ctx: Any) -> CheckResult:
    """A check that runs one command, so its folder holds the command's output."""
    ctx.run("git status")
    return CheckResult(result="PASS", evidence="ok")


def test_std_ac4_a_stopped_thread_names_the_unit_the_stop_recorded_when_a_parallel_unit_wrote_later(
        repo: Path) -> None:
    # STD-AC4, AC 4: `security` stops at its first gate while `perf` retries, so `perf` writes records after the stop
    spec = wf(retry_budget=0, on_budget_spent="stop")
    out = go(repo, spec, ByUnit(judges={"security": [FAIL], "perf": [FAIL, MET]}))
    assert out.exit_code is ExitCode.BUDGET_OR_INFRA, out.message
    log = run_dir(state_root_path(repo), "demo", "P-1") / "run.jsonl"
    units = [r["unit"] for r in map(json.loads, log.read_text().splitlines()) if r.get("unit")]
    assert units[-1] == "perf", units  # the premise: a parallel unit's record is the newest of the log
    model = stop_document.fit(stop_document.build(state_root_path(repo), spec, "demo/P-1"))
    assert model["state"] == "stopped" and model["unit"] == "security"
    assert "stopped at: security" in stop_document.to_text(model)


def _printed(repo: Path, spec: WorkflowSpec, command: str) -> str:
    """Run a command the document gave, through the verb it names."""
    argv = command.split()
    assert argv[0] == "tempergraph"
    code, out, err = cli(repo, None, *argv[1:], catalog=Catalog(specs={spec.name: spec}))
    assert code == 0, err
    return out if isinstance(out, str) else json.dumps(out)


def _folder_text(folder: Path) -> str:
    return "".join(p.read_text(errors="replace") for p in sorted(folder.rglob("*")) if p.is_file())


def test_std_ac15_a_real_pause_at_a_gate_with_no_step_gives_the_command_that_prints_its_check_output(
        repo: Path) -> None:
    # STD-AC15, AC 3: the outcome gate has no step; its check ran `git status`, whose output is in its folder
    base = test_run.with_outcome_spec("person")
    assert base.outcome is not None
    spec = dataclasses.replace(base, outcome=dataclasses.replace(base.outcome, check=callable_ref(runs_git_status)))
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(verdict_block("MET", "MET")), judge(test_run.MET)])
    assert test_run.go(repo, ex, spec, task="O-1").exit_code is ExitCode.PAUSED
    root = state_root_path(repo)
    doc = stop_document.fit(stop_document.build(root, spec, "demo/O-1"))
    assert doc["attempt"]["number"] is None and doc["attempt"]["check"]["result"] == "PASS"
    unit = doc["unit"]
    command = doc["attempt"]["check"]["output"]
    assert command == f"tempergraph logs demo/O-1 --kind check --session {unit}.1"
    folder = run_dir(root, "demo", "O-1") / "checks" / unit / "1"
    held = _folder_text(folder)
    assert held.strip()
    assert _printed(repo, spec, command).strip() == held.strip()
    assert f"output: {command}" in stop_document.to_text(doc)


CHILD_CHECK = '''

def run_git_status(ctx):
    ctx.run("git status")
    return CheckResult(result="PASS", evidence="ok")
'''


def _child_that_runs_a_command(tmp_path: Path) -> None:
    """The fixture child `child` whose `work` gate runs a command in its check and then asks a person."""
    root = register_workflow(home_dir(), tmp_path / "pkgs", "child", produces=["overview"], approval=True)
    init = root / "workflow" / "child" / "__init__.py"
    text = init.read_text()
    text = text.replace("from tempergraph.api import ", "from tempergraph.api import CheckResult, ", 1)
    text = text.replace("gate=Gate(approval=True, ", "gate=Gate(check=run_git_status, approval=True, ")
    text = text.replace("issue_repository=", "allow_commands=['git status'], issue_repository=")
    assert "check=run_git_status" in text
    init.write_text(text.replace("\n\ndef workflow():", CHILD_CHECK + "\n\ndef workflow():", 1))


def test_std_ac19_a_real_pause_inside_a_child_gives_the_command_that_prints_the_childs_check_output(
        tmp_path: Path, repo: Path) -> None:
    # STD-AC19, AC 3
    _child_that_runs_a_command(tmp_path)
    spec = parent()
    ex = standin("claude", steps=[DRAFT, WORK], judges=[judge(), judge()])
    out = test_subworkflow_run.go(repo, ex, spec)
    assert out.exit_code is ExitCode.PAUSED and out.payload["unit"] == "setup/work", (out.message, out.payload)
    root = state_root_path(repo)
    doc = stop_document.fit(stop_document.build(root, spec, "deliver/T-1"))
    command = doc["attempt"]["check"]["output"]
    assert command == "tempergraph logs deliver/T-1 --kind check --session work.1"
    held = _folder_text(run_dir(root, "deliver", "T-1") / "checks" / "work" / "1")
    assert held.strip() and _printed(repo, spec, command).strip() == held.strip()


def test_std_ac19_when_another_unit_of_the_same_name_shares_the_folder_no_output_is_named(
        tmp_path: Path, repo: Path) -> None:
    # STD-AC19, AC 3: the parent's own `work` unit checked into the same folder, so the output could be either's
    _child_that_runs_a_command(tmp_path)
    base = parent()
    units = {"draft": base.units["draft"], "work": base.units["draft"], **{k: v for k, v in base.units.items()
                                                                           if k != "draft"}}
    spec = dataclasses.replace(base, units=units, order=("draft", "work", "setup", "review"))
    ex = standin("claude", steps=[DRAFT, DRAFT, WORK], judges=[judge(), judge(), judge()])
    out = test_subworkflow_run.go(repo, ex, spec)
    assert out.exit_code is ExitCode.PAUSED and out.payload["unit"] == "setup/work", (out.message, out.payload)
    doc = stop_document.fit(stop_document.build(state_root_path(repo), spec, "deliver/T-1"))
    assert doc["unit"] == "setup/work" and doc["attempt"]["check"]["output"] is None
    text = stop_document.to_text(doc)
    assert "output: not recorded" in text and "--session work" not in text


# -- the run facts and the attempt history, on state a real run wrote (AC 1, AC 2) ---------------------------------

QUIET = answer("Done.", session_id="s-quiet")


def five_units(**last: Any) -> WorkflowSpec:
    """Five judged steps in a row; `last` is the gate of the fifth."""
    names = ("a", "b", "c", "d", "e")
    units = {n: step(f"Part {n} of {{request}}", **(last if n == "e" else {})) for n in names}
    return named(Workflow(order=list(names), units=units, issue_repository="acme/x",
                          routing=Routing(description="Five parts in a row")))


def stopped_on_the_fourth_attempt(repo: Path) -> tuple[WorkflowSpec, str]:
    """A real run whose unit `e` fails its judge four times and stops on its spent retry budget."""
    spec = five_units(retry_budget=3, on_budget_spent="stop")
    ex = standin("claude", steps=[QUIET] * 8, judges=[judge(MET)] * 4 + [judge(FAIL)] * 4)
    out = go(repo, spec, ex, task="F-1")
    assert out.exit_code is ExitCode.BUDGET_OR_INFRA, out.message
    return spec, "demo/F-1"


def no_retry_draft() -> WorkflowSpec:
    """The fixture workflow whose `draft` has no retry, so one failed judgement pauses it at its budget."""
    base = two_step()
    units = dict(base.units)
    units["draft"] = dataclasses.replace(units["draft"], gate=dataclasses.replace(units["draft"].gate, retry_budget=0))
    return dataclasses.replace(base, units=units)


def read(repo: Path, spec: WorkflowSpec, tid: str) -> tuple[dict[str, Any], dict[str, Any]]:
    """The stop document of a thread and the detail document `status <thread> --detail` gives."""
    root = state_root_path(repo)
    model = stop_document.build(root, spec, tid, now=NOW)
    det = detail(root, spec, tid, now=NOW)
    assert det is not None
    return stop_document.fit(model), det


def attempts_of(det: dict[str, Any], unit: str) -> list[dict[str, Any]]:
    held = next(u for u in det["units"] if u["name"] == unit)
    return list(held["visits"][-1]["attempts"])


def both_forms(doc: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    """The text form, and the JSON form read back with `schema_version` taken off."""
    check_same_facts(doc)
    parsed = json.loads(stop_document.to_json(doc))
    parsed.pop("schema_version")
    return stop_document.to_text(doc), parsed


def test_sdr_ac1_a_thread_stopped_on_its_fourth_attempt_gives_its_retry_counter_with_limit_and_cause(
        repo: Path) -> None:
    # SDR-AC1, AC 1
    spec, tid = stopped_on_the_fourth_attempt(repo)
    doc, det = read(repo, spec, tid)
    want = det["budgets"]["counters"]["e.retries"]
    assert want["limit"] == 3 and want["used"] > 0
    assert doc["budgets"] == [{"name": "e.retries", "used": want["used"], "limit": want["limit"],
                               "cause": want["cause"]}]
    text, parsed = both_forms(doc)
    assert parsed["budgets"] == doc["budgets"]
    assert f"e.retries: used {want['used']} of {want['limit']}" in text


def test_sdr_ac1_a_thread_with_no_charged_counter_gives_no_budget(repo: Path) -> None:
    # SDR-AC1, AC 1
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge()])
    assert test_run.go(repo, ex, task="T-1").exit_code is ExitCode.FINISHED
    doc, _ = read(repo, two_step(), "demo/T-1")
    assert doc["budgets"] == []
    assert "budgets: none charged" in stop_document.to_text(doc)


def test_sdr_ac2_a_thread_of_five_units_that_ran_sessions_gives_the_four_largest_and_the_session_count(
        repo: Path) -> None:
    # SDR-AC2, AC 1
    spec, tid = stopped_on_the_fourth_attempt(repo)
    doc, det = read(repo, spec, tid)
    ran = [{"name": u["name"], "figure": u["cost"]["figure"], "completeness": u["cost"]["completeness"]}
           for u in det["units"] if u["cost"]["completeness"] is not None]
    assert len(ran) == 5
    ranked = sorted(ran, key=lambda u: -u["figure"])  # a stable sort keeps the declared order of equal figures
    assert doc["units"] == ranked[:4] and doc["left_out"]["units"] == 1
    row = status_row(state_root_path(repo), spec, tid)
    assert doc["cost"]["sessions"] == row["cost"]["counters"]["sessions"] == 16
    text, parsed = both_forms(doc)
    assert parsed["units"] == doc["units"] and parsed["cost"]["sessions"] == 16
    assert "units by cost:" in text and "sessions 16" in text and "units 1" in text.splitlines()[-1]


def test_sdr_ac2_a_unit_that_ran_no_session_is_not_listed(repo: Path) -> None:
    # SDR-AC2, AC 1: `review` never ran
    ex = standin("claude", steps=[DRAFT], judges=[judge(FAIL)])
    spec = no_retry_draft()
    assert test_run.go(repo, ex, spec, task="U-1").exit_code is ExitCode.PAUSED
    doc, _ = read(repo, spec, "demo/U-1")
    assert [u["name"] for u in doc["units"]] == ["draft"]


def test_sdr_ac2_a_run_log_that_cannot_be_read_gives_every_fact_it_holds_as_not_recorded(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # SDR-AC2, SDR-AC3, SDR-AC4, AC 1: the log fails to read; the status row and the checkpoint still hold their facts
    spec, tid = stopped_on_the_fourth_attempt(repo)

    def broken(path: Path, since: int | None = None) -> list[dict[str, Any]]:
        raise OSError("unreadable")

    monkeypatch.setattr(stop_document, "records", broken)
    doc = stop_document.fit(stop_document.build(state_root_path(repo), spec, tid, now=NOW))
    assert doc["units"] is None and doc["events"] is None and doc["events_command"] is None
    assert doc["run"]["segment"] is None and doc["run"]["last_seq"] is None
    assert doc["cost"]["sessions"] == 16
    text, parsed = both_forms(doc)
    assert parsed["units"] is None
    for line in ("units by cost: not recorded", "last records: not recorded"):
        assert line in text
    assert "segment not recorded" in text and "last seq not recorded" in text


def test_sdh_ac1_a_thread_stopped_at_a_spent_retry_budget_gives_the_gate_verdict_and_the_repeat_cause(
        repo: Path) -> None:
    # SDH-AC1, AC 2
    spec, tid = stopped_on_the_fourth_attempt(repo)
    doc, det = read(repo, spec, tid)
    newest = attempts_of(det, "e")[-1]
    assert doc["unit"] == "e" and doc["attempt"]["number"] == newest["attempt"] == 4
    assert newest["gate"] is not None
    assert doc["attempt"]["gate"] == {"verdict": newest["gate"]["verdict"], "route_target": newest["gate"]["route_target"]}
    assert doc["attempt"]["repeat_cause"] == newest["repeat_cause"]
    text, parsed = both_forms(doc)
    assert parsed["attempt"]["gate"] == doc["attempt"]["gate"]
    assert f"gate: {newest['gate']['verdict']}" in text and "no gate verdict recorded" not in text


def test_sdh_ac2_a_thread_stopped_on_the_fourth_attempt_gives_attempts_3_and_2_and_counts_the_older_one(
        repo: Path) -> None:
    # SDH-AC2, AC 2
    spec, tid = stopped_on_the_fourth_attempt(repo)
    doc, det = read(repo, spec, tid)
    held = {a["attempt"]: a for a in attempts_of(det, "e")}
    assert sorted(held) == [1, 2, 3, 4]
    entries = doc["attempt"]["earlier"]
    assert [e["number"] for e in entries] == [3, 2] and doc["left_out"]["earlier"] == 1
    for e in entries:
        a = held[e["number"]]
        result = (a["check"] or {}).get("result")
        assert e == {"number": a["attempt"], "check": result, "failed": [] if a["check"] else None,
                     "met": a["judge"]["met"], "total": a["judge"]["total"], "gate": a["gate"]["verdict"]}
    text, parsed = both_forms(doc)
    assert parsed["attempt"]["earlier"] == entries and "earlier attempts:" in text
    first = held[3]
    assert (f"attempt 3: check {(first['check'] or {}).get('result') or 'not recorded'}, failed none, "
            f"{first['judge']['met']} of {first['judge']['total']} met, gate {first['gate']['verdict']}") in text
    assert "earlier 1" in text.splitlines()[-1]


def test_sdh_ac2_a_gate_with_no_attempt_gives_no_gate_no_cause_and_no_earlier_attempt(repo: Path) -> None:
    # SDH-AC2, SDH-AC1, AC 2: the outcome gate has no step, so no attempt and no gate record
    spec = test_run.with_outcome_spec("person")
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(verdict_block("MET", "MET")), judge(test_run.MET)])
    assert test_run.go(repo, ex, spec, task="O-2").exit_code is ExitCode.PAUSED
    doc, _ = read(repo, spec, "demo/O-2")
    assert doc["attempt"]["number"] is None
    assert doc["attempt"]["gate"] is None and doc["attempt"]["repeat_cause"] is None and doc["attempt"]["earlier"] == []
    assert "no gate verdict recorded" in both_forms(doc)[0]


def stopped_after_a_resume(repo: Path) -> tuple[WorkflowSpec, str]:
    """A real run: `draft` spends its budget and pauses, a `retry` answers it, then `review` spends its budget and
    the thread stops there."""
    base = two_step()
    units = dict(base.units)
    units["draft"] = dataclasses.replace(units["draft"], gate=dataclasses.replace(units["draft"].gate, retry_budget=0))
    units["review"] = dataclasses.replace(units["review"], gate=dataclasses.replace(
        units["review"].gate, retry_budget=0, on_budget_spent="stop"))
    spec = dataclasses.replace(base, units=units)
    ex = standin("claude", steps=[DRAFT], judges=[judge(FAIL)])
    first = test_run.go(repo, ex, spec, task="R-1")
    assert first.exit_code is ExitCode.PAUSED and first.payload["kind"] == "budget", first.message
    ex.steps, ex.judges = [DRAFT, REVIEW], [judge(MET), judge(FAIL)]
    back = resume(spec, "R-1", repo, registry(ex), decision="retry", settings=NO_SLEEP)
    assert back.exit_code is ExitCode.BUDGET_OR_INFRA, back.message
    return spec, "demo/R-1"


def test_sdr_ac3_a_thread_stopped_after_a_resume_gives_the_engine_the_segment_and_the_newest_sequence_number(
        repo: Path) -> None:
    # SDR-AC3, AC 1
    spec, tid = stopped_after_a_resume(repo)
    doc, det = read(repo, spec, tid)
    log = run_dir(state_root_path(repo), "demo", "R-1") / "run.jsonl"
    recs = [json.loads(ln) for ln in log.read_text().splitlines() if ln.strip()]
    last = [r for r in recs if "seq" in r][-1]
    row = status_row(state_root_path(repo), spec, tid)
    assert doc["run"] == {"engine": row.get("engine"), "segment": det["run"]["segment"], "last_seq": last["seq"]}
    assert det["run"]["segment"] == 1  # 0 at the start, +1 for the one resume
    text, parsed = both_forms(doc)
    assert parsed["run"] == doc["run"] and f"last seq {last['seq']}" in text and "segment 1" in text


def test_sdr_ac4_a_thread_stopped_after_more_than_six_records_gives_the_last_six_and_the_command_that_reads_on(
        repo: Path) -> None:
    # SDR-AC4, AC 1
    spec, tid = stopped_after_a_resume(repo)
    doc, det = read(repo, spec, tid)
    assert len(det["events_tail"]) > 6
    assert doc["events"] == list(reversed(det["events_tail"][-6:]))  # the detail document's lines, newest first
    oldest = int(doc["events"][-1].split()[0])
    assert doc["events_command"] == f"tempergraph events {tid} --since {oldest - 1}"
    printed = _printed(repo, spec, doc["events_command"]).splitlines()
    assert printed[0] == doc["events"][-1]  # prints the oldest of them first
    newest = int(doc["events"][0].split()[0])
    assert [int(ln.split()[0]) for ln in printed if ln.strip()][0] == oldest
    assert any(ln.startswith(f"{newest} ") for ln in printed)
    text, parsed = both_forms(doc)
    assert parsed["events"] == doc["events"] and parsed["events_command"] == doc["events_command"]
    assert doc["events_command"] in text and all(line in text for line in doc["events"])


def test_sdr_ac5_a_thread_paused_answered_with_retry_and_then_stopped_at_another_unit_gives_that_pause(
        repo: Path) -> None:
    # SDR-AC5, AC 2
    spec, tid = stopped_after_a_resume(repo)
    doc, _ = read(repo, spec, tid)
    log = run_dir(state_root_path(repo), "demo", "R-1") / "run.jsonl"
    pause = next(r for r in map(json.loads, log.read_text().splitlines()) if r.get("kind") == "pause")
    assert doc["unit"] == "review"
    assert doc["last_pause"] == {"unit": "draft", "item": None, "kind": pause["pause_kind"], "reason": pause["reason"]}
    text, parsed = both_forms(doc)
    assert parsed["last_pause"] == doc["last_pause"] and "last answered pause: draft, budget" in text


def test_sdr_ac5_a_thread_stopped_with_no_pause_answered_says_none_recorded_and_a_paused_thread_has_no_line(
        repo: Path) -> None:
    # SDR-AC5, AC 2
    spec, tid = stopped_on_the_fourth_attempt(repo)
    doc, _ = read(repo, spec, tid)
    assert doc["last_pause"] is None
    assert "last answered pause: none recorded" in both_forms(doc)[0]
    ex = standin("claude", steps=[DRAFT], judges=[judge(FAIL)])
    paused = no_retry_draft()
    assert test_run.go(repo, ex, paused, task="P-9").exit_code is ExitCode.PAUSED
    doc, _ = read(repo, paused, "demo/P-9")
    assert doc["state"] == "paused" and doc["last_pause"] is None
    assert "last answered pause" not in stop_document.to_text(doc)
