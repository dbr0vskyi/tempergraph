"""A check's result may state that a criterion cannot be met and name a back target (CNM-B8, CNM-B11, CBT-B2).

The fixture names no workflow package: a step `a`, then a script unit `s` whose gate has a check and no judge. The
check is a module-level function that returns the result its state file plans.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import CheckResult, Gate, Judge, Routing, Script, Step, Workflow
from tempergraph.contracts import CallableRef, CheckFinding, Criterion, GateSpec, WorkflowSpec
from tempergraph.executors.standins import answer, standin
from tempergraph.run.check_worker import result_from
from tempergraph.run.checks import CheckContext, run_check

from .fixtures.workflows import crit, named
from .test_run import go, judge, records

A_DONE = answer("Done", session_id="s-a")
STATE_ENV = "CHECK_STATES_CRITERION_STATE"


def _state() -> Path:
    return Path(os.environ[STATE_ENV])


@pytest.fixture(autouse=True)
def _state_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(STATE_ENV, str(tmp_path / "state.json"))
    _state().write_text(json.dumps({"plan": [], "checked": 0}))


def plan(*results: dict[str, Any]) -> None:
    _state().write_text(json.dumps({"plan": list(results), "checked": 0}))


def script_call(ctx: Any) -> dict[str, str]:
    (ctx.workdir / "notes.md").write_text("notes\n")
    return {"out": "notes.md"}


def planned_check(ctx: Any) -> CheckResult:
    state = json.loads(_state().read_text())
    state["checked"] += 1
    _state().write_text(json.dumps(state))
    got = state["plan"][min(state["checked"], len(state["plan"])) - 1]
    return CheckResult(result=got.get("result", "PASS"), evidence="evidence",
                       findings=[CheckFinding(**f) for f in got.get("findings", [])],
                       environmental=got.get("environmental", False), reason=got.get("reason", ""),
                       back_to=got.get("back_to"), cannot_be_met=got.get("cannot_be_met", {}))


def fixture(**gate: Any) -> WorkflowSpec:
    fields: dict[str, Any] = {"check": planned_check, "criteria": [crit("c-s"), crit("c-t")]}
    fields.update(gate)
    units = {
        "a": Step(prompt="Do {request}", tools=["read"],
                  gate=Gate(judge=Judge(stance="V."), criteria=[crit("c-a")])),
        "s": Script(call=script_call, produces={"out": "file"}, summary="A script unit", gate=Gate(**fields)),
    }
    return named(Workflow(order=["a", "s"], units=units, issue_repository="acme/x",
                          routing=Routing(description="A step and a script unit that states facts")))


def checks(repo: Path) -> list[dict[str, Any]]:
    return [r for r in records(repo) if r["kind"] == "check" and r.get("unit") == "s"]


def drive(repo: Path, *results: dict[str, Any], **gate: Any) -> list[dict[str, Any]]:
    plan(*results)
    go(repo, standin("claude", steps=[A_DONE, A_DONE], judges=[judge(), judge()]), fixture(**gate))
    return checks(repo)


def read_in_process(tmp_path: Path, result: dict[str, Any], **gate: Any) -> tuple[CheckResult, list[str]]:
    """The engine's own reading of one result, with no worker process between the check and the engine."""
    plan(result)
    spec = GateSpec(check=CallableRef(module=__name__, qualname="planned_check"),
                    criteria=(Criterion(text="-", id="c-s"), Criterion(text="-", id="c-t")), **gate)
    return run_check(spec, CheckContext(unit="s", workdir=tmp_path, request={}))


STATEMENTS = ["not an object", {"c-unknown": "fact"}, {"c-s": 7}, {"c-s": ["fact"]}]


@pytest.mark.parametrize("statement", STATEMENTS)
def test_the_engine_refuses_a_statement_it_cannot_read(tmp_path: Path, statement: Any) -> None:  # CNM-AC11
    res, notes = read_in_process(tmp_path, {"cannot_be_met": statement})
    assert res.result == "FAIL" and not res.environmental and res.cannot_be_met == {}
    assert notes and notes[0].startswith("check_statement_invalid")


def test_the_engine_keeps_a_statement_as_one_scrubbed_line(tmp_path: Path) -> None:  # CNM-AC8, CNM-AC11
    res, notes = read_in_process(tmp_path, {"cannot_be_met": {"c-s": "one\n two", "c-t": "  \n "}})
    assert res.result == "PASS" and notes == [] and res.cannot_be_met == {"c-s": "one two"}


def test_the_engine_refuses_a_back_target_it_cannot_use(tmp_path: Path) -> None:  # CBT-AC2
    fail = {"status": "fail", "criterion": "c-s", "message": "bad"}
    judged = {"on_fail": "back", "back_targets": ("a", "b")}
    for result in ({"result": "FAIL", "findings": [fail], "back_to": "z"}, {"result": "FAIL", "findings": [fail]}):
        res, notes = read_in_process(tmp_path, result, **judged)
        assert res.result == "FAIL" and not res.environmental
        assert notes and notes[0].startswith("check_back_target_invalid")
    res, notes = read_in_process(tmp_path, {"result": "FAIL", "findings": [fail], "back_to": "b"}, **judged)
    assert notes == [] and res.back_to == "b"
    res, notes = read_in_process(tmp_path, {"result": "FAIL", "findings": [fail], "back_to": "z"})  # on_fail retry
    assert notes == [] and res.back_to == "z"  # nothing reads it there, nothing refuses it


def test_a_statement_is_kept_as_scrubbed_one_line_texts(repo: Path) -> None:  # CNM-AC8
    canary = "api_key=" + "Zq9" * 8
    long = "x" * 400
    got = drive(repo, {"cannot_be_met": 5},  # refused: a retry is spent and its record holds no key
                {"cannot_be_met": {"c-s": f"line one\n  line two {canary}", "c-t": long}})
    assert "cannot_be_met" not in got[0]
    held = got[1]["cannot_be_met"]
    assert held["c-s"] == "line one line two api_key=[redacted]" and "\n" not in held["c-s"]
    assert canary not in json.dumps(got[1])
    assert held["c-t"].startswith("x" * 299) and len(held["c-t"]) == 300


def test_a_check_with_no_statement_has_no_key(repo: Path) -> None:  # CNM-AC8
    got = drive(repo, {"result": "PASS"}, {"cannot_be_met": {"c-s": "   "}})
    assert "cannot_be_met" not in got[0]


def test_a_text_of_blanks_states_nothing(repo: Path) -> None:  # CNM-AC11
    got = drive(repo, {"cannot_be_met": {"c-s": " \n\t "}}, {"result": "PASS"})
    assert "cannot_be_met" not in got[0] and got[0]["result"] == "PASS"
    assert not any(n.startswith("check_statement_invalid") for n in got[0]["notes"])


@pytest.mark.parametrize("statement", ["not an object", {"c-unknown": "fact"}, {"c-s": 7}, {"c-s": ["fact"]}])
def test_a_statement_that_cannot_be_read_is_refused_as_a_raising_check(  # CNM-AC11
        repo: Path, statement: Any) -> None:
    got = drive(repo, {"cannot_be_met": statement})
    first = got[0]
    assert first["result"] == "FAIL" and first["environmental"] is False
    assert any(n.startswith("check_statement_invalid") for n in first["notes"])
    assert "cannot_be_met" not in first
    assert len(got) > 1  # a retry was spent


def test_a_back_target_the_gate_does_not_list_is_refused(repo: Path) -> None:  # CBT-AC2
    finding = {"status": "fail", "criterion": "c-s", "message": "bad"}
    got = drive(repo, {"result": "FAIL", "findings": [finding], "back_to": "elsewhere"},
                on_fail="back", back_targets=["a"])
    first = got[0]
    assert first["result"] == "FAIL" and first["environmental"] is False
    assert any(n.startswith("check_back_target_invalid") for n in first["notes"])


def test_a_listed_back_target_is_not_refused(repo: Path) -> None:  # CBT-AC2
    finding = {"status": "fail", "criterion": "c-s", "message": "bad"}
    got = drive(repo, {"result": "FAIL", "findings": [finding], "back_to": "a"}, {"result": "PASS"},
                on_fail="back", back_targets=["a"])
    assert not any(n.startswith("check_back_target_invalid") for r in got for n in r["notes"])


def test_the_worker_document_carries_both_fields() -> None:  # CNM-AC8, CBT-AC2
    res = result_from({"result": "FAIL", "back_to": "a", "cannot_be_met": {"c-s": "fact"}})
    assert res.back_to == "a" and res.cannot_be_met == {"c-s": "fact"}
    bare = result_from({"result": "PASS"})
    assert bare.back_to is None and bare.cannot_be_met == {}


# ---- a statement of the check pauses the run (CNM-B9 to CNM-B12) ----

CANARY = "sk-ant-CANARY0123456789abcdef"
FINDING = {"status": "fail", "criterion": "c-s", "message": "bad"}
CHECK_QUESTION = "the check says a criterion cannot be met as written"
BOTH_QUESTION = "the check and the judge say a criterion cannot be met as written"
JUDGE_QUESTION = ("the judge says a criterion cannot be met as written: check the fact, and if it holds, "
                  "adjust the task outside this run")


def graded(n: int, **said: str) -> str:
    """A judge's answer: `n` criteria all MET; `said` maps a row number (`n2`) to its `cannot_be_met`."""
    rows = [{"n": i, "status": "MET", "evidence": "notes.md:1 shows it", "place": "notes.md", "fix": "",
             "cannot_be_met": said.get(f"n{i}", "")} for i in range(1, n + 1)]
    return "Reviewed.\n```json\n" + json.dumps({"criteria": rows, "gap": False, "confidence": 0.9,
                                                "summary": "one line"}) + "\n```"


def run_it(repo: Path, *results: dict[str, Any], judges: tuple[Any, ...] = (), **gate: Any) -> tuple[Any, Any]:
    """The unit `a` is judged first; `judges` are the answers of the judge of `s` (a gate with a judge): a text, or
    a scripted session as it is."""
    plan(*results)
    ex = standin("claude", steps=[A_DONE] * 3,
                 judges=[judge(graded(1)), *(judge(j) if isinstance(j, str) else j for j in judges),
                         *(judge(graded(2)) for _ in range(3))])
    return go(repo, ex, fixture(**gate)), ex


def kinds(ex: Any) -> list[str]:
    return [c.request.kind for c in ex.calls]


def budgets(repo: Path) -> list[dict[str, Any]]:
    return [r for r in records(repo) if r["kind"] == "budget"]


def judged(**gate: Any) -> dict[str, Any]:
    return {"judge": Judge(stance="V."), **gate}


def test_a_gate_with_no_judge_pauses_on_a_check_that_passes_and_states(repo: Path) -> None:  # task AC 2; CNM-AC9, CNM-AC10, CNM-AC5, CNM-AC12
    out, ex = run_it(repo, {"result": "PASS", "cannot_be_met": {"c-s": f"the file is gone {CANARY}"}})
    assert out.exit_code.name == "PAUSED" and out.payload["kind"] == "escalation"
    assert out.payload["reason"] == "cannot_be_met"
    assert kinds(ex) == ["step", "judge"]  # the judge of `a` only: none for the gate of `s`
    assert len(checks(repo)) == 1 and budgets(repo) == []  # no retry spent, no loop counted
    assert out.payload["question"].startswith(CHECK_QUESTION)
    (entry,) = out.payload["cannot_be_met"]
    assert entry["criterion"] == "c-s" and entry["source"] == "check" and entry["fact"].startswith("the file is gone")
    assert "CANARY" not in json.dumps(out.payload)


def test_a_failing_check_with_a_statement_pauses_instead_of_going_back(repo: Path) -> None:  # CNM-AC9, CNM-AC10
    out, ex = run_it(repo, {"result": "FAIL", "findings": [FINDING], "back_to": "a",
                            "cannot_be_met": {"c-t": "no output could meet it"}},
                     on_fail="back", back_targets=["a"])
    assert out.payload["reason"] == "cannot_be_met" and kinds(ex) == ["step", "judge"]
    assert len(checks(repo)) == 1 and budgets(repo) == []
    assert [b["criterion"] for b in out.payload["blockers"]] == ["c-s"]  # the failing findings
    assert [e["criterion"] for e in out.payload["cannot_be_met"]] == ["c-t"]


def test_a_failing_check_of_a_judged_gate_starts_no_judge_and_a_passing_one_does(repo: Path) -> None:  # CNM-AC9, CNM-AC10
    out, ex = run_it(repo, {"result": "FAIL", "findings": [FINDING], "cannot_be_met": {"c-s": "a fact"}},
                     **judged())
    assert out.payload, (out.exit_code, out.message)
    assert out.payload["reason"] == "cannot_be_met" and kinds(ex) == ["step", "judge"]


def test_a_judged_gate_whose_judge_states_nothing_pauses_on_the_check(repo: Path) -> None:  # CNM-AC9, CNM-AC10
    out, ex = run_it(repo, {"result": "PASS", "cannot_be_met": {"c-t": "the registry is gone"}},
                     judges=(graded(2),), **judged())
    assert out.payload["reason"] == "cannot_be_met"
    assert kinds(ex) == ["step", "judge", "judge"]  # the judge of `s` ran as it would without the statement
    assert budgets(repo) == []
    assert [(e["criterion"], e["source"]) for e in out.payload["cannot_be_met"]] == [("c-t", "check")]
    assert out.payload["question"].startswith(CHECK_QUESTION)


def test_a_criterion_both_state_has_two_entries_the_checks_first(repo: Path) -> None:  # CNM-AC5, CNM-AC12
    out, _ = run_it(repo, {"result": "PASS", "cannot_be_met": {"c-s": "the check's fact", "c-t": "other"}},
                    judges=(graded(2, n1="the judge's fact"),), **judged())
    got = [(e["criterion"], e["source"], e["fact"]) for e in out.payload["cannot_be_met"]]
    assert got == [("c-s", "check", "the check's fact"), ("c-s", "judge", "the judge's fact"),
                   ("c-t", "check", "other")]
    assert out.payload["question"].startswith(BOTH_QUESTION)


def test_the_judge_alone_keeps_the_question_and_gives_its_source(repo: Path) -> None:  # CNM-AC5, CNM-AC12
    out, _ = run_it(repo, {"result": "PASS"}, judges=(graded(2, n2="the judge's fact"),), **judged())
    assert out.payload["question"] == JUDGE_QUESTION
    assert [(e["criterion"], e["source"]) for e in out.payload["cannot_be_met"]] == [("c-t", "judge")]


def test_a_statement_for_a_criterion_the_check_decided_is_still_in_the_pause(repo: Path) -> None:  # CNM-AC5, CNM-AC9
    # the judge is shown `c-t` only: `c-s` is mechanical and the check decided it, yet the check states it
    mech = Criterion(id="c-s", text="The file exists", check_method="Read the file", mechanical=True)
    decided = {"status": "pass", "criterion": "c-s", "message": "the file exists"}
    out, ex = run_it(repo, {"result": "PASS", "findings": [decided], "cannot_be_met": {"c-s": "the file is gone"}},
                     judges=(graded(1),), **judged(criteria=[mech, crit("c-t")]))
    assert out.payload["reason"] == "cannot_be_met"
    assert kinds(ex) == ["step", "judge", "judge"]  # the judge of `s` ran, as it would without the statement
    assert [(e["criterion"], e["source"], e["fact"]) for e in out.payload["cannot_be_met"]] == [
        ("c-s", "check", "the file is gone")]


@pytest.mark.parametrize("result", ["PASS", "MAYBE"])
def test_a_result_the_findings_make_a_fail_is_refused_for_an_unlisted_target(repo: Path, result: str) -> None:  # CBT-AC2
    # the worst finding raises the result to FAIL (CHK-B14), and then the target it names is read
    got = drive(repo, {"result": result, "findings": [FINDING], "back_to": "elsewhere"}, {"result": "PASS"},
                on_fail="back", back_targets=["a"])
    first = got[0]
    assert first["result"] == "FAIL" and first["environmental"] is False
    assert any(n.startswith("check_back_target_invalid") for n in first["notes"])
    assert len(got) > 1  # a retry was spent and the run went back to no unit


@pytest.mark.parametrize("result", ["PASS", "MAYBE"])
def test_a_result_the_findings_make_a_fail_names_a_target_among_several(tmp_path: Path, result: str) -> None:  # CBT-AC2
    gate = {"on_fail": "back", "back_targets": ("a", "b")}
    res, notes = read_in_process(tmp_path, {"result": result, "findings": [FINDING]}, **gate)
    assert res.result == "FAIL" and not res.environmental
    assert notes and notes[0].startswith("check_back_target_invalid")
    res, notes = read_in_process(tmp_path, {"result": result, "findings": [FINDING], "back_to": "b"}, **gate)
    assert res.result == "FAIL" and res.back_to == "b" and not [n for n in notes if "back_target" in n]


def cli_doc(repo: Path, spec: WorkflowSpec, *args: str) -> Any:
    from tempergraph.catalog import Catalog

    from .test_cli import cli

    code, doc, err = cli(repo, None, *args, catalog=Catalog(specs={"demo": spec}))
    assert code == 0, err
    return doc


def test_why_and_the_detail_give_each_statement_with_its_source(repo: Path) -> None:  # task AC 3; CNM-AC6, CNM-AC7, LRF-AC3
    spec = fixture(**judged())
    out, _ = run_it(repo, {"result": "PASS", "cannot_be_met": {"c-s": f"check fact {CANARY}"}},
                    judges=(graded(2, n1=f"judge fact {CANARY}"),), **judged())
    assert out.payload["reason"] == "cannot_be_met"
    why = cli_doc(repo, spec, "why", "demo/T-1", "--json")["pause"]
    assert [(e["criterion"], e["source"]) for e in why["cannot_be_met"]] == [("c-s", "check"), ("c-s", "judge")]
    assert why["cannot_be_met"][0]["fact"].startswith("check fact")
    text = cli_doc(repo, spec, "why", "demo/T-1")
    assert "check fact" in text and "judge fact" in text and "check" in text.split("cannot be met")[1]
    detail = cli_doc(repo, spec, "status", "demo/T-1", "--detail", "--json")["pause"]
    assert [(e["criterion"], e["source"]) for e in detail["cannot_be_met"]] == [("c-s", "check"), ("c-s", "judge")]
    assert [ln for ln in detail["lines"] if "c-s" in ln and "check fact" in ln and "check" in ln]
    assert [ln for ln in detail["lines"] if "c-s" in ln and "judge fact" in ln and "judge" in ln]
    report = cli_doc(repo, spec, "report", "--loop", "--json")
    for shown in (json.dumps(why), text, json.dumps(detail), json.dumps(report)):
        assert "CANARY" not in shown and CANARY not in shown


def test_a_pause_written_with_no_source_is_read_as_not_recorded() -> None:  # CNM-AC7
    from tempergraph.observe import stop_document as std

    model = {"thread_id": "demo/T-1", "workflow": "demo", "state": "paused", "unit": "s",
             "pause": {"kind": "escalation", "reason": "cannot_be_met", "decisions": ["stop"],
                       "cannot_be_met": [{"criterion": "c-s", "fact": "an old fact"}]}}
    assert "not recorded" in std.to_text(model) and "an old fact" in std.to_text(model)


# ---- the findings of the independent review (CNM-B2, CNM-B9, CNM-B10) ----

def judgements(repo: Path) -> list[dict[str, Any]]:
    return [r for r in records(repo) if r["kind"] == "judgement" and r.get("unit") == "s"]


def test_a_judges_statement_for_a_criterion_with_no_id_is_named_by_its_declared_number(repo: Path) -> None:  # CNM-AC5
    signed = Criterion(id="c-p", text="A person signs it", verified_by="person")
    open_ = Criterion(text="The output is good", check_method="Read the file and compare")
    # the judge is shown the second criterion only, as its number 1; the gate declares it as number 2
    out, _ = run_it(repo, {"result": "PASS", "cannot_be_met": {"2": "the check's fact"}},
                    judges=(graded(1, n1="the judge's fact"),), **judged(criteria=[signed, open_]))
    assert out.payload["reason"] == "cannot_be_met", (out.exit_code, out.message)
    assert [(e["criterion"], e["source"], e["fact"]) for e in out.payload["cannot_be_met"]] == [
        ("2", "check", "the check's fact"), ("2", "judge", "the judge's fact")]
    assert judgements(repo)[-1]["cannot_be_met"] == {"2": "the judge's fact"}
    spec = fixture(**judged(criteria=[signed, open_]))
    why = cli_doc(repo, spec, "why", "demo/T-1", "--json")["pause"]
    assert [(e["criterion"], e["source"]) for e in why["cannot_be_met"]] == [("2", "check"), ("2", "judge")]


def outside_call() -> Any:
    from tempergraph.executors.standins import ScriptedCall

    return answer(graded(2), tools=("Read",), session_id="j",
                  calls=[ScriptedCall(name="Write", ok=True, call_id="g0", capability="write", target="notes.md")])


NO_GRADES = {"unreadable": lambda: (judge("no answer"), judge("still none")),
             "discarded": lambda: (outside_call(),)}


@pytest.mark.parametrize("how", ["unreadable", "discarded"])
def test_a_judge_that_gave_no_grades_does_not_lose_the_checks_statement(repo: Path, how: str) -> None:  # CNM-AC9
    said = {"result": "PASS", "cannot_be_met": {"c-t": "the registry is gone"}}
    out, _ = run_it(repo, said, judges=NO_GRADES[how](), **judged())
    assert out.payload["reason"] == "cannot_be_met", (out.exit_code, out.payload)
    assert [(e["criterion"], e["source"]) for e in out.payload["cannot_be_met"]] == [("c-t", "check")]
    assert budgets(repo) == [] and not judgements(repo)[-1]["statuses"]  # no retry spent, no grade read
    if how == "discarded":
        assert judgements(repo)[-1]["guard"] == "discarded"  # the record keeps what the guard decided


@pytest.mark.parametrize("how, reason", [("unreadable", "unparsed"), ("discarded", "guard:outside_call:Write")])
def test_a_judge_that_gave_no_grades_keeps_its_own_reason_when_the_check_states_nothing(
        repo: Path, how: str, reason: str) -> None:  # CNM-AC9
    out, _ = run_it(repo, {"result": "PASS"}, judges=NO_GRADES[how](), **judged())
    assert out.payload["reason"] == reason


MAYBE_C_T = {"status": "maybe", "criterion": "c-t", "message": "unsure"}
SIGNED = Criterion(id="c-p", text="A person signs it", verified_by="person")


def test_a_maybe_check_the_judge_grades_starts_one_session_and_the_pause_holds_both(repo: Path) -> None:  # CNM-AC10
    out, ex = run_it(repo, {"result": "MAYBE", "findings": [MAYBE_C_T], "cannot_be_met": {"c-t": "the check's fact"}},
                     judges=(graded(2, n2="the judge's fact"),), **judged())
    assert kinds(ex) == ["step", "judge", "judge"]  # the judge of `s` ran: it grades the criterion
    assert out.payload["reason"] == "cannot_be_met", (out.exit_code, out.payload)
    assert [(e["criterion"], e["source"]) for e in out.payload["cannot_be_met"]] == [("c-t", "check"), ("c-t", "judge")]
    assert not out.payload.get("blockers") and budgets(repo) == []


@pytest.mark.parametrize("which", ["environmental", "not_shown"])
def test_a_maybe_check_no_judge_would_grade_starts_none_and_pauses_on_the_statement(repo: Path, which: str) -> None:  # CNM-AC10
    if which == "environmental":
        result = {"result": "MAYBE", "findings": [MAYBE_C_T], "environmental": True,
                  "cannot_be_met": {"c-t": "the check's fact"}}
        gate, shown = judged(), "c-t"
    else:
        unshown = {"status": "maybe", "criterion": "c-p", "message": "unsure"}
        result = {"result": "MAYBE", "findings": [unshown], "cannot_be_met": {"c-p": "the check's fact"}}
        gate, shown = judged(criteria=[SIGNED, crit("c-t")]), "c-p"
    out, ex = run_it(repo, result, **gate)
    assert kinds(ex) == ["step", "judge"]  # the judge of `a` only
    assert out.payload["reason"] == "cannot_be_met", (out.exit_code, out.payload)
    assert [(e["criterion"], e["source"]) for e in out.payload["cannot_be_met"]] == [(shown, "check")]
    assert not out.payload.get("blockers") and budgets(repo) == []
