"""A judge's records say what it ran on (SSN-B14, ECC-B10, JCL-B9, JCL-B26; SSN-AC11 to SSN-AC13, JCL-AC16, JCL-AC17).

The declared effort reaches every judge-path session of the `claude` executor, and its record says which options were
applied; the loop's tool-less sessions are held and say so; a score holds the dated model ids and the digest of the
engine's own judge instructions, and either one moving reads `stale`. Stand-in `claude` and stand-in executors only."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph import contracts
from tempergraph.contracts import EventSink, SessionOptions, SessionRequest, SessionResult, Usage, ViewSet
from tempergraph.executors import claude as claudemod
from tempergraph.executors.binding import BindingTable
from tempergraph.executors.claude import ClaudeExecutor, judge_argv
from tempergraph.executors.standins import answer, standin
from tempergraph.improve import calibration as cal
from tempergraph.improve import child, review
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.run import judging

from .fixtures import streams as S
from .test_calibration import gold, oracle, spec_at
from .test_judge_reread import CLEAN, block, two_blockers
from .test_loop_child import friction_ticket, judged_row
from .test_proposal_judge import MET3, judged, proposer, world  # noqa: F401
from .test_run import DRAFT, REVIEW, go, judge, records, registry

VIEWS = ViewSet(tools=("Read", "Grep", "Glob"))


def req(tmp_path: Path, kind: str = "judge", effort: str | None = "high", **kw: Any) -> SessionRequest:
    (tmp_path / "ws").mkdir(exist_ok=True)
    return SessionRequest(kind=kind, prompt="Grade it.", workdir=tmp_path / "ws", alias="medium",  # type: ignore[arg-type]
                          session_key="g.1.judge", session_dir=tmp_path / "s",
                          options=SessionOptions(effort=effort), **kw)  # type: ignore[arg-type]


def launched(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, request: SessionRequest,
             views: ViewSet = VIEWS) -> tuple[list[str], SessionResult]:
    rec = tmp_path / "rec.json"
    S.fake_claude(tmp_path, monkeypatch, {"record": str(rec), "lines": [S.init(), S.text("ok"), S.result()]})
    res = ClaudeExecutor(bindings=BindingTable()).run_judge(request, views, EventSink())
    return json.loads(rec.read_text())["argv"], res


def flag(argv: list[str], name: str) -> str | None:
    return argv[argv.index(name) + 1] if name in argv else None


# -- N1: the declared effort reaches the judge-path launch ---------------------------------------------------

@pytest.mark.parametrize("kind", ["judge", "judge_reask", "judge_reread", "reader"])
def test_ssn_ac11_a_judge_path_launch_sends_the_declared_effort_and_says_so(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kind: str) -> None:
    argv, res = launched(tmp_path, monkeypatch, req(tmp_path, kind=kind, effort="xhigh"))
    assert flag(argv, "--effort") == "xhigh"
    assert res.applied_options == ("effort",) and res.effort_not_applied is None
    assert contracts.effort_facts("xhigh", res) == {"effort": "xhigh", "applied_options": ["effort"]}


def test_ssn_ac11_a_judge_with_mcp_views_sends_it_too(tmp_path: Path) -> None:
    argv = claudemod.judge_argv(ViewSet(tools=("Read", "mcp__tracker__get_issue")), "opus", isolated=False,
                         mcp_config=tmp_path / "mcp.json", effort="max")
    assert flag(argv, "--effort") == "max" and "--mcp-config" in argv
    assert "--effort" not in judge_argv(VIEWS, "opus", isolated=False)  # no effort, no flag


def test_ssn_ac11_no_declared_effort_sends_none_and_records_none(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    argv, res = launched(tmp_path, monkeypatch, req(tmp_path, effort=None))
    assert "--effort" not in argv and res.applied_options == () and res.effort_not_applied is None
    assert contracts.effort_facts(None, res) == {}


def test_ssn_ac11_an_effort_the_cli_does_not_list_is_recorded_by_a_closed_word(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    argv, res = launched(tmp_path, monkeypatch, req(tmp_path, effort="ultra"))
    assert "--effort" not in argv and res.applied_options == ()
    assert res.effort_not_applied == "unsupported_level" and res.effort_not_applied in contracts.NOT_APPLIED
    assert contracts.effort_facts("ultra", res)["effort_not_applied"] == "unsupported_level"


# -- N2: the loop's tool-less sessions are held, and say so --------------------------------------------------

def test_ssn_ac13_a_tool_less_session_sends_no_effort_and_names_the_hold(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    argv, res = launched(tmp_path, monkeypatch, req(tmp_path, effort="max"), ViewSet(tool_less=True))
    assert "--effort" not in argv and flag(argv, "--tools") == ""
    assert res.applied_options == () and res.effort_not_applied == "held_for_owner"
    assert claudemod.judge_effort(req(tmp_path, effort="max"), ViewSet(tool_less=True)) == (None, (), "held_for_owner")
    assert claudemod.judge_effort(req(tmp_path, effort="max"), VIEWS) == ("max", ("effort",), None)


def test_ssn_ac13_a_session_review_record_says_the_effort_was_declared_and_not_applied(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    S.fake_claude(tmp_path, monkeypatch, {"lines": [S.init(), S.text("no block"), S.result("no block")]})
    review._ask(ClaudeExecutor(bindings=BindingTable()), tmp_path / "root", "wf", "T-1", "draft.1.step", "view", {})
    rows = [json.loads(ln) for ln in review.loop_log(tmp_path / "root", "wf", "T-1").read_text().splitlines()]
    sessions = [r for r in rows if r["kind"] == "review_session"]
    assert sessions and all(r["effort"] == "max" and r["applied_options"] == []
                            and r["effort_not_applied"] == "held_for_owner" for r in sessions)


def test_ssn_ac13_a_friction_judge_record_says_the_same(tmp_path: Path) -> None:
    held = SessionResult(ok=True, text="no block", usage=Usage(reported_cost_usd=0.01), effort_not_applied="held_for_owner")
    root = tmp_path / ".tempergraph"
    child.process(friction_ticket(root, 1), registry(standin("claude", judges=[held])), MemoryCodeHost())
    row = judged_row(root, 1)
    assert row["effort"] == "max" and row["applied_options"] == [] and row["effort_not_applied"] == "held_for_owner"


# -- N1 on a run: the gate's judge, its re-ask and its re-read carry the declared effort ---------------------

def effort_spec(effort: str) -> Any:
    spec = two_blockers()
    units = dict(spec.units)
    gate = units["draft"].gate
    judge_spec = dataclasses.replace(gate.judge, session_options=SessionOptions(effort=effort))  # type: ignore[arg-type]
    units["draft"] = dataclasses.replace(units["draft"], gate=dataclasses.replace(gate, judge=judge_spec))
    return dataclasses.replace(spec, units=units)


def applying(text: str) -> SessionResult:
    return dataclasses.replace(judge(text), applied_options=("effort",))


def test_ssn_ac12_the_gate_judge_its_reask_and_its_reread_ask_for_the_declared_effort(repo: Path) -> None:
    marked = block([("MET", False, ""), ("MET", False, "")], gap=True, gap_unread=True, summary="open notes.md")
    ex = standin("claude", steps=[DRAFT] * 3 + [REVIEW] * 2,
                 judges=[applying("not a verdict block"), applying(marked), applying(CLEAN)] + [judge(CLEAN)] * 3)
    go(repo, ex, effort_spec("high"))
    asked = [(c.request.kind, c.request.options.effort) for c in ex.calls if c.request.kind != "step"][:3]
    assert asked == [("judge", "high"), ("judge_reask", "high"), ("judge_reread", "high")]
    runs = [r for r in records(repo) if r["kind"] == "agent_run" and r["session_kind"] != "step"][:3]
    assert [r["effort"] for r in runs] == ["high"] * 3 and all(r["applied_options"] == ["effort"] for r in runs)
    assert not any("effort_not_applied" in r for r in runs)


def test_ssn_ac12_an_executor_that_reports_no_option_is_recorded_as_not_reported(repo: Path) -> None:
    ex = standin("claude", steps=[DRAFT] * 2 + [REVIEW] * 2, judges=[judge(CLEAN)] * 4)
    go(repo, ex, effort_spec("medium"))
    run = next(r for r in records(repo) if r["kind"] == "agent_run" and r["session_kind"] == "judge")
    assert run["effort"] == "medium" and run["applied_options"] == [] and run["effort_not_applied"] == "not_reported"
    assert "effort" not in next(r for r in records(repo) if r["kind"] == "agent_run" and r["session_kind"] == "step")


def test_ssn_ac12_a_judge_that_declares_no_effort_writes_none(repo: Path) -> None:
    ex = standin("claude", steps=[DRAFT] * 2 + [REVIEW] * 2, judges=[judge(CLEAN)] * 4)
    go(repo, ex, two_blockers())
    run = next(r for r in records(repo) if r["kind"] == "agent_run" and r["session_kind"] == "judge")
    assert "effort" not in run and "applied_options" not in run and "effort_not_applied" not in run


def test_ssn_ac12_the_proposal_judge_asks_for_its_effort_and_its_record_says_what_was_applied(
        repo: Path, world: Path) -> None:  # noqa: F811
    ex = proposer([answer(MET3, applied_options=("effort",))])
    rec = judged(repo, world, ex)
    assert [c.request.options.effort for c in ex.calls if c.request.kind == "judge"] == ["max"]
    assert rec["judge_effort"] == {"effort": "max", "applied_options": ["effort"]}
    held = judged(repo, world, proposer([answer(MET3)]))
    assert held["judge_effort"] == {"effort": "max", "applied_options": [], "effort_not_applied": "not_reported"}


# -- N4: the engine's own judge instructions have a digest ---------------------------------------------------

@pytest.mark.parametrize("name", ["ENGINE_BRIEF", "CHECK_EVIDENCE", "NOT_DECIDED_SENTENCE", "OUT_OF_REACH",
                                  "ANSWER_FORMAT", "READER_HEADING", "READER_DATA_LINE", "RULING_SENTENCE",
                                  "DIRECTION_HEADING", "RECHECK_HEADING", "SENT_BACK_LEAD", "ACCOUNT_HEADING",
                                  "REASK_LEAD", "REASK_ASK", "REREAD_HEADING", "REREAD_ASK"])
def test_jcl_ac16_each_fixed_instruction_is_in_the_engine_digest(monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    before = judging.engine_digest()
    assert before == judging.engine_digest() and len(before) == 16
    monkeypatch.setattr(judging, name, getattr(judging, name) + " changed")
    assert judging.engine_digest() != before


def test_jcl_ac16_a_judgement_record_carries_the_engine_digest(repo: Path) -> None:
    ex = standin("claude", steps=[DRAFT] * 2 + [REVIEW] * 2, judges=[judge(CLEAN)] * 4)
    go(repo, ex, two_blockers())
    row = next(r for r in records(repo) if r["kind"] == "judgement")
    assert row["engine_digest"] == judging.engine_digest() and row["brief_digest"] and row["criteria_digest"]


# -- N3, N4: a score holds the model ids and the engine digest; either moving reads stale --------------------

@pytest.fixture(scope="module")
def scored_gate(tmp_path_factory: pytest.TempPathFactory) -> tuple[Any, dict[str, Any]]:
    """One score of a fixture gate, made once: the cases are scored once each and no variant is asked for."""
    spec = spec_at(tmp_path_factory.mktemp("package"))
    gold(spec)
    grade = oracle()

    def reply(r: SessionRequest) -> SessionResult:  # the dated model the CLI reports at session start
        return dataclasses.replace(grade(r), model="claude-sonnet-20250929")

    rec = cal.score(spec, "review", standin("claude", judges=[reply] * 400), repeats=1, variants=())
    return spec, rec


def test_jcl_ac16_a_score_holds_the_dated_model_ids_and_the_engine_digest(
        scored_gate: tuple[Any, dict[str, Any]]) -> None:
    spec, rec = scored_gate
    b = rec["binding"]
    assert b["engine_digest"] == judging.engine_digest()
    assert b["model_ids"] == ["claude-sonnet-20250929"]
    assert cal.state(spec, "review").changed == []


def test_jcl_ac16_a_dated_model_the_score_never_ran_on_reads_stale_with_its_reason(
        scored_gate: tuple[Any, dict[str, Any]]) -> None:
    spec, rec = scored_gate
    ids = rec["binding"]["model_ids"]
    same = cal.state(spec, "review", observed={"model_ids": list(ids)})
    assert same.state != "stale" and same.changed == []
    assert cal.state(spec, "review", observed={"model_ids": ids[:1]}).changed == []  # a subset is the same model
    st = cal.state(spec, "review", observed={"model_ids": [*ids, "claude-newer-20990101"]})
    assert st.state == "stale" and st.changed == ["model_ids"]
    assert "re-score: the dated model the judge ran on changed" in cal.needed(st, spec)
    assert cal.state(spec, "review", observed={"model_ids": None}).changed == []  # no observation: no reason
    assert cal.state(spec, "review", observed={"model_ids": []}).changed == []
    assert cal.state(spec, "review").changed == []


def test_jcl_ac17_a_row_before_the_fields_is_not_made_stale_by_the_model_ids_but_by_the_engine_digest(
        scored_gate: tuple[Any, dict[str, Any]]) -> None:
    spec, rec = scored_gate
    path = cal.calibration_dir(spec.package_root, "review") / "scores.jsonl"
    kept = path.read_text()
    old = {**rec, "binding": {k: v for k, v in rec["binding"].items() if k not in ("model_ids", "engine_digest")}}
    path.write_text(json.dumps(old) + "\n")  # a row as the earlier engine wrote it
    st = cal.state(spec, "review", observed={"model_ids": ["claude-newer-20990101"]})
    assert st.state == "stale" and st.changed == ["engine_digest"]
    assert any(n.startswith("re-score: the engine's own judge instructions changed") for n in cal.needed(st, spec))
    only_ids = {**rec, "binding": {k: v for k, v in rec["binding"].items() if k != "model_ids"}}
    path.write_text(json.dumps(only_ids) + "\n")
    st = cal.state(spec, "review", observed={"model_ids": ["claude-newer-20990101"]})
    assert st.state != "stale" and st.changed == []
    path.write_text(kept)  # the fixture's own score stands for the tests after this one


def test_jcl_ac17_an_engine_release_that_changes_the_instructions_marks_the_score_stale(
        scored_gate: tuple[Any, dict[str, Any]], monkeypatch: pytest.MonkeyPatch) -> None:
    spec, _ = scored_gate
    monkeypatch.setattr(judging, "ENGINE_BRIEF", judging.ENGINE_BRIEF + " Be brief.")
    st = cal.state(spec, "review")
    assert st.state == "stale" and st.changed == ["engine_digest"]


def test_jcl_ac17_every_stale_reason_has_plain_words() -> None:
    keys = [*cal._STATIC, "executor_version", "model_ids", "case_set_digest"]
    assert all(k in cal.REASONS and cal.REASONS[k] != k for k in keys)
    assert cal.reasons(["engine_digest", "unknown"]) == [cal.REASONS["engine_digest"], "unknown"]


def test_jcl_ac17_the_judge_state_of_an_eval_report_names_its_reasons(
        scored_gate: tuple[Any, dict[str, Any]]) -> None:
    spec, _ = scored_gate
    st = cal.state(spec, "review", observed={"model_ids": ["claude-newer-20990101"]})
    assert "why" not in cal.corrected(0.5, cal.state(spec, "review"))
    got = cal.corrected(0.5, st)
    assert got["state"] == "stale" and got["why"] == ["the dated model the judge ran on changed"]


def test_jcl_ac17_the_current_binding_holds_the_engine_digest_and_no_model_ids(tmp_path: Path) -> None:
    b = cal.current_binding(spec_at(tmp_path), "review")
    assert b["engine_digest"] == judging.engine_digest() and "model_ids" not in b
