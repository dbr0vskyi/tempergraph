"""The stop document reports an end and checks a resume from one read (STD-B26 to STD-B33, STD-AC18 to STD-AC22).

Each test of a criterion that a real run can show reads the state a real run of the stand-in executors wrote; the
shapes that a run does not easily produce (an `N/A` grade, a child's pause, a parallel block) are fed to `assemble`.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tempergraph.constants import SCHEMA, ExitCode
from tempergraph.durability import engine_file
from tempergraph.durability.checkpoint import Snapshot
from tempergraph.executors.standins import standin
from tempergraph.observe import stop_document
from tempergraph.observe.stop_document import BOUND, build, fit, to_json, to_text
from tempergraph.store.layout import run_dir, state_root_path

from .fixtures.workflows import two_step
from .test_cli import cli, happy
from .test_run import records
from .test_stop_at_pause import paused_on_retries, stop
from .test_stop_document import NOW, attempt_records, exited, gate, judged, made, rec, started, status_row


def stopped_thread(repo: Path, task: str = "T-1") -> dict[str, Any]:
    """A real thread that spent its retries at `draft`, paused, and was stopped by a person; its fitted document."""
    paused_on_retries(repo, task)
    assert stop(repo, task, standin("claude", steps=[], judges=[])).exit_code is ExitCode.STOPPED
    return fit(build(state_root_path(repo), two_step(), f"demo/{task}", now=NOW))


# -- criterion 1: the end is reported and a resume checked from the document alone -------------------------------------


def test_std_ac18_a_real_stopped_thread_gives_budgets_cost_engine_and_the_last_records(repo: Path) -> None:  # STD-AC18, AC 1
    doc = stopped_thread(repo)
    log = records(repo)
    (counter,) = [b for b in doc["budgets"] if b["name"] == "draft.retries"]
    assert counter["used"] == counter["limit"] == 2 and counter["cause"] == "blockers"
    keys = {r["session_key"] for r in log if r["kind"] == "attempt_start"}
    assert doc["spend"]["sessions"] == len(keys) > 0
    costs = [u["cost"] for u in doc["spend"]["units"]]
    assert doc["spend"]["units"][0]["unit"] == "draft" and costs == sorted(costs, reverse=True)
    status = cli(repo, None, "status")[1]["threads"][0]
    assert doc["run"] == {"engine": status["engine"], "segment": 1, "last_seq": log[-1]["seq"]}
    narrated = [r for r in log if r["kind"] in ("unit_entered", "check", "gate", "route", "pause", "human", "budget")]
    assert len(doc["events"]["last"]) == 6 and doc["events"]["last"][-1].startswith(f"{narrated[-1]['seq']} ")
    since = int(doc["events"]["since"].rsplit(" ", 1)[1])
    assert doc["events"]["since"] == f"tempergraph events demo/T-1 --since {since}"
    assert since == narrated[-6]["seq"] - 1


def test_std_ac18_the_since_command_prints_the_records_from_just_before_the_stop(repo: Path) -> None:  # STD-AC18, AC 1
    doc = stopped_thread(repo)
    argv = doc["events"]["since"].split()[1:]
    code, out, err = cli(repo, None, *argv)
    assert code == 0, err
    text = out if isinstance(out, str) else json.dumps(out)
    first = doc["events"]["last"][0].split(" ")[0]
    assert text.lstrip().startswith(first) or f" {first} " in text or f'"seq": {first}' in text
    assert text.count("\n") + 1 >= len(doc["events"]["last"])


def test_std_ac18_both_forms_hold_the_new_facts_and_say_not_recorded_for_what_is_missing(repo: Path) -> None:  # STD-AC18, AC 5
    doc = stopped_thread(repo)
    text = to_text(doc)
    for fact in ("draft.retries 2/2 (blockers)", f"sessions {doc['spend']['sessions']}", "cost by unit:",
                 f"engine: {doc['run']['engine']}, segment 1, newest record {doc['run']['last_seq']}",
                 "last records:", f"read on: {doc['events']['since']}"):
        assert fact in text, fact
    assert json.loads(to_json(doc))["budgets"] == doc["budgets"]
    bare = made(status_row(state="stopped"), Snapshot(exists=False), [])
    assert bare["run"] == {"engine": None, "segment": None, "last_seq": None}
    assert bare["spend"]["sessions"] is None and bare["events"] is None and bare["budgets"] is None
    out = to_text(bare)
    assert "budgets: not recorded" in out and "engine: not recorded, segment not recorded" in out
    assert "last records: not recorded" in out and "sessions not recorded" in out


# -- criterion 2: why the unit ran again, and the last answered pause ------------------------------------------------


def test_std_ac19_a_real_stopped_thread_gives_the_gate_the_repeat_cause_and_the_earlier_attempts(repo: Path) -> None:  # STD-AC19
    doc = stopped_thread(repo)
    att = doc["attempt"]
    assert att["number"] == 3 and att["gate"] == {"verdict": "RETRY", "route_target": "human"}
    assert att["repeat_cause"] == "blocker:c-file"
    assert [e["number"] for e in att["earlier"]] == [1, 2]
    assert att["earlier"][0] == {"number": 1, "check": {"result": "PASS", "failed": []},
                                 "judge": {"met": 0, "total": 1}, "gate": "RETRY"}
    text = to_text(doc)
    assert "gate: RETRY -> human" in text and "repeat cause: blocker:c-file" in text
    assert "  #1: check PASS; judged 0 of 1 met; gate RETRY" in text


def test_std_ac19_the_last_answered_pause_is_given_for_a_thread_that_is_not_paused(repo: Path) -> None:  # STD-AC19
    doc = stopped_thread(repo)
    assert doc["last_pause"] == {"unit": "draft", "kind": "budget", "reason": "retry_budget"}
    assert "last answered pause: draft budget, reason retry_budget" in to_text(doc)
    paused_on_retries(repo, "T-2")
    waiting = fit(build(state_root_path(repo), two_step(), "demo/T-2", now=NOW))
    assert waiting["state"] == "paused" and waiting["last_pause"] is None
    assert "last answered pause" not in to_text(waiting)
    assert cli(repo, happy(), "run", "demo", "notes", "--task-id", "T-3")[0] == 0
    done = fit(build(state_root_path(repo), two_step(), "demo/T-3", now=NOW))
    assert done["last_pause"] is None and "last answered pause: none" in to_text(done)


def test_std_ac19_the_attempts_before_the_newest_are_the_nearest_two_and_the_rest_are_counted() -> None:  # STD-AC19
    recs = [started()]
    for n in (1, 2, 3, 4):
        recs += [*attempt_records(n=n, failed=[f"c{n}"]), judged(n=n),
                 rec("gate", 40 + n, unit="review", attempt=n, verdict="RETRY", route_target="review")]
    doc = made(status_row(state="stopped"), None, [*recs, exited(5, "retry_budget")])
    assert doc["attempt"]["number"] == 4
    assert [e["number"] for e in doc["attempt"]["earlier"]] == [2, 3] and doc["left_out"]["earlier"] == 1
    assert doc["attempt"]["earlier"][0]["check"] == {"result": "FAIL", "failed": ["c2"]}
    assert "left out: earlier 1" in to_text(doc)


# -- criterion 3: no noise and no dead end in the lists ----------------------------------------------------------------


def test_std_ac20_a_criterion_the_judge_marked_na_is_counted_apart_and_not_listed_as_unmet() -> None:  # STD-AC20
    rows = [{"n": 1, "id": "c1", "status": "MET"}, {"n": 2, "id": "c2", "status": "N/A"},
            {"n": 3, "id": "c3", "status": "UNMET"}]
    doc = made(status_row(state="stopped"), None,
               [started(), *attempt_records(n=1), judged(n=1, statuses=rows), exited(5, "retry_budget")])
    assert doc["attempt"]["judge"] == {"met": 1, "total": 3, "not_applicable": 1,
                                       "unmet": [{"id": "c3", "status": "UNMET"}]}
    text = to_text(doc)
    assert "judged: 1 of 3 met, 1 not applicable" in text and "c2" not in text


def test_std_ac20_a_gate_with_no_step_whose_check_ran_a_command_gives_the_command_that_prints_it(repo: Path) -> None:  # STD-AC20
    from .test_run import DRAFT, MET, REVIEW, go, judge, verdict_block, with_outcome_spec

    spec = with_outcome_spec("person")
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(verdict_block("MET", "MET")), judge(MET)])
    assert go(repo, ex, spec, task="O-1").exit_code is ExitCode.PAUSED
    root = state_root_path(repo)
    quiet = fit(build(root, spec, "demo/O-1", now=NOW))
    unit = quiet["unit"]
    assert quiet["attempt"]["number"] is None and quiet["attempt"]["check"]["output"] is None
    assert "output: none available" in to_text(quiet)
    folder = run_dir(root, "demo", "O-1") / "checks" / unit / "1"  # a command the check ran writes here
    folder.mkdir(parents=True)
    (folder / "pytest.out").write_text("1 failed: the full output\n")
    ran = fit(build(root, spec, "demo/O-1", now=NOW))
    command = f"tempergraph logs demo/O-1 --kind check --session {unit}"
    assert ran["attempt"]["check"]["output"] == command and f"output: {command}" in to_text(ran)
    code, out, err = cli(repo, None, *command.split()[1:])
    assert code == 0, err
    assert "1 failed: the full output" in (out if isinstance(out, str) else json.dumps(out))


def test_std_ac20_a_childs_check_output_is_never_named_by_a_parent_units_folder(tmp_path: Path) -> None:  # STD-AC20
    folder = run_dir(tmp_path, "demo", "T-1") / "checks" / "survey" / "2"  # the parent's unit of the same name
    folder.mkdir(parents=True)
    (folder / "pytest.out").write_text("another check's output")
    child = {"child": "setup"}
    recs = [started(),
            rec("attempt_start", 2, unit="survey", attempt=2, session_key="setup/survey.2.step", session_kind="step",
                **child),
            rec("check", 3, unit="survey", attempt=2, result="FAIL", environmental=False, failed=["c1"], evidence="x",
                **child), exited(3, "paused")]
    doc = made(status_row(gate("setup/survey")), None, recs, root=tmp_path)
    assert doc["attempt"]["number"] == 2 and doc["attempt"]["check"]["output"] is None
    assert "output: none available" in to_text(doc) and "logs" not in to_text(doc).replace("last records", "")


# -- criterion 4: the document is right or says it cannot be built -------------------------------------------------------


def test_std_ac21_a_stopped_thread_names_the_unit_the_stop_recorded(repo: Path) -> None:  # STD-AC21
    from tempergraph.durability.checkpoint import snapshot
    from tempergraph.observe.detail import _snapshot

    doc = stopped_thread(repo)
    recorded = _snapshot(state_root_path(repo), two_step(), "demo/T-1").values["run"]["stopped"]["unit"]
    assert doc["unit"] == recorded == "draft"
    assert snapshot  # the checkpoint's own record is the source


def test_std_ac21_a_later_record_naming_another_unit_does_not_move_the_stop() -> None:  # STD-AC21
    snap = Snapshot(exists=True, values={"run": {"stopped": {"reason": "budget", "unit": "draft"}}})
    recs = [started(), *attempt_records("draft", n=1), *attempt_records("review", n=1), exited(5, "retry_budget")]
    doc = made(status_row(state="stopped"), snap, recs)
    assert doc["unit"] == "draft" and doc["attempt"]["number"] == 1
    assert made(status_row(state="stopped"), None, recs)["unit"] == "review"  # no recorded stop: the newest record


def test_std_ac22_a_checkpoint_that_cannot_be_read_is_reported_with_exit_1_and_no_traceback(repo: Path) -> None:  # STD-AC22
    paused_on_retries(repo, "T-1")
    db = engine_file.checkpoint_of(state_root_path(repo), "demo", "T-1")
    db.write_bytes(b"this is not a database" * 100)
    code, text, err = cli(repo, None, "why", "demo/T-1")
    assert code == ExitCode.INTERNAL == 1 and "Traceback" not in err
    assert isinstance(text, str) and "demo/T-1 (demo) is unreadable (" in text and "no stop document" in text
    code, doc, err = cli(repo, None, "why", "demo/T-1", "--json")
    assert code == 1 and "Traceback" not in err
    assert list(doc) == ["schema_version", "thread_id", "workflow", "state", "error"] and doc["state"] == "unreadable"
    assert doc["schema_version"] == SCHEMA["stop"]


# -- criterion 5: the bound holds with the additions -------------------------------------------------------------------


def test_std_ac23_the_text_form_stays_within_the_bound_with_every_new_list_full_and_counts_what_it_leaves_out() -> None:  # STD-AC23
    recs = [started()]
    for n in range(1, 5):
        recs += [*attempt_records(n=n, failed=[f"criterion-{n}-{i}" for i in range(30)]), judged(n=n),
                 rec("budget", 60 + n, unit=f"u{n}", counter="retries", used=3, limit=3, cause="c" * 300)]
    row = status_row(state="stopped")
    recs += [rec("pause", 80, unit="review", pause_kind="budget", reason="r" * 400),
             rec("human", 81, unit="review", decision="retry"), exited(5, "x" * 400)]
    doc = fit(made(row, None, recs))
    text = to_text(doc)
    assert len(text) <= BOUND
    shown = {n: len(stop_document._items(doc, n)) for n in ("failed", "earlier")}
    assert shown["failed"] + doc["left_out"].get("failed", 0) == 30
    assert shown["earlier"] + doc["left_out"].get("earlier", 0) == 3
    assert doc["left_out"] and text.splitlines()[-1].startswith("left out: ")
    assert json.loads(to_json(doc))["left_out"] == doc["left_out"]
