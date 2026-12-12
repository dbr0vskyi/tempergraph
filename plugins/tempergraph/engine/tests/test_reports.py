"""T7.4: `report` (OBS-B15), stats rows and `stats` (OBS-B15, CST-B9, CST-B14, CST-B15, CST-B16), the machine index and
`--all-roots` (CST-B8), and `attention` (CLI-B6, AC-5)."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from tempergraph.api import CheckResult
from tempergraph.contracts import CheckFinding
from tempergraph.executors.standins import standin
from tempergraph.observe import report as rep
from tempergraph.observe import rows
from tempergraph.run.log import RunLog
from tempergraph.store.layout import home_path, run_dir, state_root_path

from .conftest import hash_tree
from .test_cli import cli
from .test_judge_reread import block, drive
from .test_run import DRAFT, REVIEW, go, judge, verdict_block


def paused_run(repo: Path, task: str = "T-1") -> None:
    """The monitor fixture's run: draft retried, review sent back once, then escalated (exit 3)."""
    ex = standin("claude", steps=[DRAFT, DRAFT, REVIEW, DRAFT, REVIEW],
                 judges=[judge(verdict_block("UNMET")), judge(), judge(verdict_block("UNMET", defect_in="notes")),
                         judge(), judge(verdict_block("UNVERIFIABLE"))])
    go(repo, ex, task=task)


def write_log(root: Path, task: str, recs: list[dict[str, Any]]) -> Path:
    log = RunLog(run_dir(root, "demo", task) / "run.jsonl")
    for r in recs:
        log.write(r.pop("kind"), **r)
    return log.path


def usage(rep_usd: float | None, est_usd: float | None) -> dict[str, Any]:
    return {"input_tokens": 10, "output_tokens": 5, "reported_cost_usd": rep_usd, "estimated_cost_usd": est_usd}


def test_units_first_visit_and_repeats(repo: Path) -> None:  # OBS-AC5
    paused_run(repo)
    doc = rep.report(state_root_path(repo), None)
    units = {u["unit"]: u for u in doc["units"]}
    assert units["draft"]["first_visit"]["sessions"] == 2  # step and its judge
    assert set(units["draft"]["repeats"]) == {"retry: judge", "back:review"}
    assert set(units["review"]["repeats"]) == {"proceed"}
    assert doc["steps_and_judges"]["steps"]["sessions"] == 5 and doc["steps_and_judges"]["judges"]["sessions"] == 5
    crit = {c["criterion"]: c for c in doc["criteria"]}
    assert crit["c-file"]["statuses"] == {"MET": 2, "UNMET": 1}
    assert crit["c-review"]["statuses"] == {"UNMET": 1, "UNVERIFIABLE": 1}
    assert {(a["unit"], a["arm"]) for a in doc["arms"]} >= {("review", "gate:ESCALATE"), ("draft", "gate:RETRY")}


def test_mixed_executors_never_summed(repo: Path) -> None:  # OBS-B2, OBS-AC3
    root = state_root_path(repo)
    write_log(root, "T-9", [
        {"kind": "run_started", "workflow_version": "1"},
        {"kind": "unit_entered", "unit": "a", "visit": 1, "entered_from": "start"},
        {"kind": "agent_run", "unit": "a", "attempt": 1, "executor": "antigravity", "session_kind": "step",
         "usage": usage(None, 0.31)},
        {"kind": "agent_run", "unit": "a", "attempt": 1, "executor": "claude", "session_kind": "judge",
         "usage": usage(0.22, 0.20)},
        {"kind": "agent_run", "unit": "a", "attempt": 2, "executor": "antigravity", "session_kind": "retry",
         "usage": usage(None, 0.44)},
        {"kind": "agent_run", "unit": "a", "attempt": 2, "executor": "claude", "session_kind": "judge",
         "usage": usage(None, None)},
    ])
    doc = rep.report(root, None)
    t = doc["total"]
    assert (t["reported_usd"], t["reported_sessions"], t["sessions"]) == (0.22, 1, 4)
    assert t["estimated_usd"] == 0.95 and t["completeness"] == "incomplete" and t["unmeasured"] == 1
    assert doc["by_executor"]["antigravity"]["reported_usd"] is None
    code, text, _ = cli(repo, None, "report", "all")
    assert code == 0 and "≥ $0.22 rep (1 of 4) · $0.95 est · incomplete" in text


def test_gate_escape_and_timeouts(repo: Path) -> None:  # OBS-B15, OBS-B6
    root = state_root_path(repo)
    write_log(root, "T-8", [
        {"kind": "judgement", "unit": "a", "statuses": [{"n": 1, "id": "tests", "status": "MET"}]},
        {"kind": "gate", "unit": "a", "verdict": "PROCEED"},
        {"kind": "agent_run", "unit": "b", "attempt": 1, "session_kind": "step", "usage": usage(None, None),
         "timed_out": True, "stalled": True},
        {"kind": "agent_run", "unit": "b", "attempt": 1, "session_kind": "judge", "usage": usage(None, None),
         "stalled": True},
        {"kind": "judgement", "unit": "b", "statuses": [{"n": 1, "id": "tests", "status": "UNMET"}]},
        {"kind": "gate", "unit": "b", "verdict": "RETRY"},
    ])
    doc = rep.report(root, None)
    assert [c["escapes"] for c in doc["criteria"] if c["criterion"] == "tests"] == [1]
    assert [t["class"] for t in doc["timeouts"]] == ["hung", "stalled"]


def c1_passes(ctx: Any) -> CheckResult:  # the check decides the mechanical criterion `c1`: MET
    return CheckResult(result="PASS", evidence="ok", findings=[CheckFinding(status="pass", criterion="c1")])


def c1_not_applicable(ctx: Any) -> CheckResult:  # ... or N/A, with the reason the check gives
    return CheckResult(result="PASS", evidence="ok", findings=[
        CheckFinding(status="n_a", criterion="c1", message="not applicable here")])


def test_obs_ac8_report_shows_the_share_of_n_a_answers_per_criterion(repo: Path) -> None:  # OBS-AC8 (OBS-B21); AC 5
    from tempergraph.constants import ExitCode

    from .fixtures.workflows import crit
    from .test_criterion_selection import fixture, mech, on_arm, run

    # four runs on the `light` arm: `c1` is decided MET, MET, N/A, MET and `c2` (applies on `full`) is left out
    for i, check in enumerate([c1_passes, c1_passes, c1_not_applicable, c1_passes], 1):
        spec = fixture(mech("c1"), on_arm("c2", "full"), crit("c-any"), check=check)
        out, _ = run(repo, spec, "light", [judge(verdict_block("MET"))], f"T-{i}")
        assert out.exit_code is ExitCode.FINISHED, out.message
    # one run on the `full` arm: `c2` is shown to the judge and graded MET
    spec = fixture(mech("c1"), on_arm("c2", "full"), crit("c-any"), check=c1_passes)
    out, _ = run(repo, spec, "full", [judge(verdict_block("MET", "MET"))], "T-5")
    assert out.exit_code is ExitCode.FINISHED, out.message
    doc = rep.report(state_root_path(repo), None)
    figures = {c["criterion"]: c for c in doc["criteria"]}
    assert (figures["c1"]["records"], figures["c1"]["n_a"], figures["c1"]["share"]) == (5, 1, 0.2)
    assert figures["c1"]["statuses"] == {"MET": 4, "N/A": 1}
    # the four records that list `c2` as not selected are in no figure of it: only the `full` run counts
    assert (figures["c2"]["records"], figures["c2"]["n_a"], figures["c2"]["share"]) == (1, 0, 0.0)
    code, text, _ = cli(repo, None, "report", "all")
    assert code == 0 and "criterion demo.c1: MET 4, N/A 1 · 5 records, 1 N/A, 20%" in text
    assert "criterion demo.c2: MET 1 · 1 records, 0 N/A, 0%" in text


def _flag_thread(root: Path, task: str, units: list[tuple[str, dict[str, Any], str, str | None]]) -> None:
    """One judgement, gate and (maybe) pause per unit: (unit, judgement fields, gate verdict, pause reason)."""
    recs: list[dict[str, Any]] = []
    for unit, fields, verdict, pause in units:
        recs += [{"kind": "judgement", "unit": unit, "statuses": [], **fields},
                 {"kind": "gate", "unit": unit, "verdict": verdict}]
        if pause:
            recs.append({"kind": "pause", "unit": unit, "pause_kind": "escalation", "reason": pause})
    write_log(root, task, recs)


def test_obs_ac6_report_counts_the_judgements_that_set_the_flag(repo: Path) -> None:  # OBS-AC6, AC 5
    root = state_root_path(repo)
    flag = {"gap": True, "confidence_source": "judge"}
    _flag_thread(root, "T-1", [
        ("a", flag, "ESCALATE", "unresolved_gap"),
        ("b", flag, "RETRY", None),
        ("c", flag, "PROCEED", None),
        ("d", {"gap": False}, "PROCEED", None),
        ("e", {"gap": True, "confidence_source": "engine_placeholder"}, "ESCALATE", "unresolved_gap"),
        ("f", flag, "RETRY", "retries"),  # a retry whose budget is spent pauses at the same gate
    ])
    _flag_thread(root, "T-2", [("a", {"gap": False}, "PROCEED", None)])
    doc = rep.report(root, None)["gap_flag"]
    paused = {"retries": 1, "unresolved_gap": 1}
    assert doc["period"] == {"judgements": 7, "gap": 4, "paused": paused, "unpaused": 2}
    assert doc["threads"] == {"demo/T-1": {"judgements": 6, "gap": 4, "paused": paused, "unpaused": 2}}
    code, text, _ = cli(repo, None, "report", "all", "--json")
    assert code == 0 and (json.loads(text) if isinstance(text, str) else text)["gap_flag"] == doc
    code, text, _ = cli(repo, None, "report", "all")
    assert code == 0 and "gap flag: 7 judgements, 4 set it, pauses retries 1, pauses unresolved_gap 1, none 2" in text
    assert "demo/T-1: 6 judgements, 4 set it, pauses retries 1, pauses unresolved_gap 1, none 2" in text


def test_obs_ac6_a_period_with_no_flag_shows_zero_and_no_thread(repo: Path) -> None:  # OBS-AC6, AC 5
    root = state_root_path(repo)
    _flag_thread(root, "T-1", [("a", {"gap": False}, "PROCEED", None)])
    doc = rep.report(root, None)["gap_flag"]
    assert doc["period"]["judgements"] == 1 and doc["period"]["gap"] == 0 and doc["threads"] == {}


def test_obs_ac6_a_map_unit_pairs_each_pause_with_its_own_item(repo: Path) -> None:  # OBS-AC6, AC 5
    root = state_root_path(repo)
    flag = {"gap": True, "confidence_source": "judge"}
    write_log(root, "T-1", [
        {"kind": "judgement", "unit": "m", "item": 1, "statuses": [], **flag},
        {"kind": "judgement", "unit": "m", "item": 2, "statuses": [], "gap": False},
        {"kind": "gate", "unit": "m", "item": 1, "verdict": "PROCEED"},
        {"kind": "gate", "unit": "m", "item": 2, "verdict": "ESCALATE"},
        {"kind": "pause", "unit": "m", "item": 2, "pause_kind": "escalation", "reason": "unresolved_gap"},
    ])
    fig = rep.report(root, None)["gap_flag"]["period"]
    assert fig == {"judgements": 2, "gap": 1, "paused": {}, "unpaused": 1}


def test_obs_ac6_a_later_pause_with_no_judgement_of_its_own_is_not_the_flags_pause(repo: Path) -> None:  # OBS-AC6, AC 5
    root = state_root_path(repo)
    flag = {"gap": True, "confidence_source": "judge"}
    write_log(root, "T-1", [
        # a: the flagged judgement passes; the unit comes back and a check FAIL gate (no judgement) pauses
        {"kind": "judgement", "unit": "a", "statuses": [], **flag},
        {"kind": "gate", "unit": "a", "verdict": "PROCEED"},
        {"kind": "unit_entered", "unit": "a", "visit": 2},
        {"kind": "check", "unit": "a", "result": "FAIL"},
        {"kind": "gate", "unit": "a", "verdict": None},
        {"kind": "pause", "unit": "a", "pause_kind": "escalation", "reason": "check_failed"},
        # b: the flagged judgement passes; a breakpoint pauses before the unit runs again, with no record between
        {"kind": "judgement", "unit": "b", "statuses": [], **flag},
        {"kind": "gate", "unit": "b", "verdict": "PROCEED"},
        {"kind": "pause", "unit": "b", "pause_kind": "breakpoint", "reason": "breakpoint"},
        # c: the flagged judgement passes; a step failure pauses at a gate with no judgement
        {"kind": "judgement", "unit": "c", "statuses": [], **flag},
        {"kind": "gate", "unit": "c", "verdict": "PROCEED"},
        {"kind": "gate", "unit": "c", "verdict": None},
        {"kind": "pause", "unit": "c", "pause_kind": "escalation", "reason": "step_failed"},
        # d: the flagged judgement is followed by its own pause, which still counts
        {"kind": "judgement", "unit": "d", "statuses": [], **flag},
        {"kind": "gate", "unit": "d", "verdict": "ESCALATE"},
        {"kind": "pause", "unit": "d", "pause_kind": "escalation", "reason": "unresolved_gap"},
    ])
    fig = rep.report(root, None)["gap_flag"]["period"]
    assert fig == {"judgements": 4, "gap": 4, "paused": {"unresolved_gap": 1}, "unpaused": 3}


def test_obs_ac6_a_scripted_unverifiable_judge_counts_as_a_flag_pause(repo: Path) -> None:  # OBS-AC6, AC 5
    answers = [block([("MET", False, ""), ("UNVERIFIABLE", False, "")], gap=True, summary="out of reach")]
    drive(repo, answers, steps=1)
    doc = rep.report(state_root_path(repo), None)["gap_flag"]
    assert doc["period"] == {"judgements": 1, "gap": 1, "paused": {"unresolved_gap": 1}, "unpaused": 0}


def test_obs_ac6_a_scripted_met_judge_with_the_flag_counts_as_a_flag_without_pause(repo: Path) -> None:  # OBS-AC6, AC 5
    answers = [block([("MET", False, ""), ("MET", False, "")], gap=True, summary="out of reach")]
    drive(repo, answers, steps=2)
    doc = rep.report(state_root_path(repo), None)["gap_flag"]
    assert doc["period"]["gap"] == 1 and doc["period"]["paused"] == {} and doc["period"]["unpaused"] == 1


def test_time_profile_and_loop_signal(repo: Path) -> None:  # OBS-B5
    root = state_root_path(repo)
    log = write_log(root, "T-7", [
        {"kind": "agent_run", "unit": "a", "attempt": 1, "session_kind": "step", "session_key": "a.1.step",
         "usage": usage(None, None)}])
    journal = log.parent / "sessions" / "a.1.step" / "activity.jsonl"
    journal.parent.mkdir(parents=True)
    lines = []
    for i in range(5):
        lines += [{"ev": "tool_started", "call_id": str(i), "name": "Bash", "capability": "shell",
                   "input_summary": "/usr/bin/make test"},
                  {"ev": "tool_finished", "call_id": str(i), "ok": True, "duration_s": 1.5}]
    journal.write_text("\n".join(json.dumps(x) for x in lines) + "\n")
    doc = rep.report(root, None)
    assert doc["time_profile"] == {"sessions": 1, "tool_s": {"Bash": 7.5}, "program_s": {"make": 7.5}}
    assert doc["loops"] == [{"thread_id": "demo/T-7", "session_key": "a.1.step", "tool": "Bash", "repeats": 5}]
    assert "make test" not in json.dumps(doc)


def test_report_is_read_only_and_windowed(repo: Path) -> None:
    paused_run(repo)
    root = state_root_path(repo)
    before = hash_tree(root)
    for argv in (("report",), ("report", "7d", "--by", "executor"), ("report", "all", "--by", "version", "--json")):
        assert cli(repo, None, *argv)[0] == 0
    assert hash_tree(root) == before
    assert cli(repo, None, "report", "soon")[0] == 2
    assert rep.report(root, rep.window("1h"))["threads"] == 1


def test_stats_row_at_each_exit(repo: Path) -> None:  # OBS-B15, CST-B9
    paused_run(repo)
    files = sorted((home_path() / "stats").glob("*.jsonl"))
    assert len(files) == 1
    [row] = [json.loads(x) for x in files[0].read_text().splitlines()]
    assert row["thread_id"] == "demo/T-1" and row["exit_code"] == 3 and row["segment"] == 0
    assert row["sessions"] == 10 and row["reported_cost_usd"] == 0.1 and row["completeness"] == "complete"
    assert row["repeats"] == {"retry": 1, "back": 1, "proceed": 1} and row["gate_verdicts"]["ESCALATE"] == 1
    assert "Release 1.2 notes" not in files[0].read_text()
    code, doc, _ = cli(repo, None, "stats", "--by", "workflow", "--projection")
    assert code == 0 and doc["totals"]["runs"] == 1 and doc["by"]["groups"]["demo"]["reported_usd"] == 0.1
    assert doc["projection"] == []  # no finished run yet


def test_projection_marks_thin_samples() -> None:  # CST-B14, CST-B15, CST-B16
    found = [{"row_id": str(i), "thread_id": f"w/T-{i}", "workflow": "w", "exit_code": 0, "estimated_cost_usd": c}
             for i, c in enumerate([1.0, 2.0, 3.0, 10.0])]
    assert rows.projection(found) == [{"workflow": "w", "runs": 4, "median_usd": 2.5, "p90_usd": 10.0, "thin": True}]


def test_rows_deduplicated(tmp_path: Path) -> None:  # CST-AC3
    p = tmp_path / "a.jsonl"
    p.write_text("\n".join(json.dumps({"row_id": "r1", "n": i}) for i in range(2)) + "\n"
                 + json.dumps({"row_id": "r2", "schema_version": 2}) + "\nnot json\n")
    found, unknown = rows.read_rows([p, p])
    assert [r["row_id"] for r in found] == ["r1"] and unknown == 2


def test_machine_index_and_all_roots(repo: Path, tmp_path: Path) -> None:  # CST-B8, CST-AC5
    paused_run(repo)
    index = rows.read_index()
    assert [r["path"] for r in index] == [str(state_root_path(repo).resolve())]
    gone = tmp_path / "gone" / ".tempergraph"
    rows.touch_index(gone)
    code, doc, _ = cli(repo, None, "status", "--all-roots")
    assert code == 0 and {r["path"]: r["missing"] for r in doc["roots"]}[str(gone.resolve())] is True
    assert [t["thread_id"] for t in doc["threads"]] == ["demo/T-1"]
    assert rows.read_index()[1]["path"] == str(gone.resolve())  # a reader never removes an entry
    marked = {r["path"]: r["missing"] for r in rows.index_roots(home_path())}  # CST-AC5: still listed, marked missing
    assert marked[str(gone.resolve())] is True and marked[str(state_root_path(repo).resolve())] is False


def test_attention_lists_each_pause_once_oldest_first(repo: Path) -> None:  # CLI-B6, CLI-AC5
    paused_run(repo, "T-1")
    paused_run(repo, "T-2")
    root = state_root_path(repo)
    before = hash_tree(root)
    code, doc, _ = cli(repo, None, "attention", "--json")
    assert code == 0 and hash_tree(root) == before
    assert [i["thread_id"] for i in doc["items"]] == ["demo/T-1", "demo/T-2"]
    first = doc["items"][0]
    assert first["unit"] == "review" and first["kind"] == "escalation"
    assert first["command"] == ("tempergraph resume demo T-1 --decision <proceed|retry|back:draft|stop> "
                                "--reason <engine_defect|judge_error|environment|plan|request|other>")
    assert first["age_s"] is not None and first["decisions"] == ["proceed", "retry", "back:draft", "stop"]
    code, text, _ = cli(repo, None, "attention")
    assert code == 0 and "tempergraph resume demo T-2" in str(text)
    # the resume command of the first item is accepted by `resume`: its `stop` decision is not a usage exit
    assert first["command"].startswith("tempergraph resume demo T-1 --decision ")
    code, _, err = cli(repo, standin("claude", steps=[], judges=[]), "resume", "demo", "T-1",
                       "--decision", first["decisions"][-1])
    assert first["decisions"][-1] == "stop" and code == 4, err


def test_status_row_settings_and_stale(repo: Path) -> None:  # RST-B27
    paused_run(repo)
    code, doc, _ = cli(repo, None, "status", "demo/T-1")
    [row] = doc["threads"]
    assert code == 0 and len(row["settings_digest"]) == 64 and row["overridden_keys"] == []
    assert row["settings_stale"] is False
    (state_root_path(repo) / "config").mkdir(exist_ok=True)
    (state_root_path(repo) / "config" / "settings.json").write_text(
        json.dumps({"schema_version": 1, "defaults": {"run.attempt_cap": 9}}))
    [row] = cli(repo, None, "status", "demo/T-1")[1]["threads"]
    assert row["settings_stale"] is True


def test_status_row_rerun_lineage(repo: Path) -> None:  # RRN-B17, RRN-B18, DUR-B11
    from .test_cli import happy
    from .test_rerun import finished

    finished(repo, "R-1")
    code, _, err = cli(repo, standin("claude", steps=[REVIEW], judges=[judge()]), "rerun", "demo", "R-1",
                       "--from", "review")
    assert code == 0, err
    rows_ = {r["thread_id"]: r for r in cli(repo, happy(), "status")[1]["threads"]}
    assert [x["thread"] for x in rows_["demo/R-1"]["reruns"]] == ["demo/R-1~r1"] and "rerun_of" not in rows_["demo/R-1"]
    src = rows_["demo/R-1~r1"]["rerun_of"]
    assert src["thread"] == "demo/R-1" and src["unit"] == "review" and src["checkpoint_id"]
    assert "superseded_by" not in rows_["demo/R-1"]
    code, _, err = cli(repo, standin("claude", steps=[REVIEW], judges=[judge()]), "rerun", "demo", "R-1",
                       "--from", "review", "--same-branch")
    assert code == 0, err
    rows_ = {r["thread_id"]: r for r in cli(repo, happy(), "status")[1]["threads"]}
    assert rows_["demo/R-1"]["superseded_by"] == "demo/R-1~r2"
    assert rows_["demo/R-1"]["reruns"][-1] == {**rows_["demo/R-1"]["reruns"][-1], "same_branch": True}


def test_slow_host_agent_time_and_prompt_digests(repo: Path) -> None:  # OBS-B15, OBS-B6
    root = state_root_path(repo)
    write_log(root, "P-1", [
        {"kind": "run_started", "workflow_version": "1"},
        {"kind": "unit_entered", "unit": "draft", "visit": 1},
        {"kind": "attempt_start", "unit": "draft", "attempt": 1, "session_key": "draft.1", "prompt_digest": "aaaa"},
        {"kind": "agent_run", "unit": "draft", "attempt": 1, "session_key": "draft.1", "usage": usage(0.1, None),
         "timed_out": True, "slow_host": True, "duration_s": 600.0},
        {"kind": "gate", "unit": "draft", "verdict": "RETRY"},
        {"kind": "attempt_start", "unit": "draft", "attempt": 2, "session_key": "draft.2", "prompt_digest": "bbbb"},
        {"kind": "agent_run", "unit": "draft", "attempt": 2, "session_key": "draft.2", "usage": usage(0.1, None),
         "duration_s": 30.5},
        {"kind": "run_exit", "exit_code": 0},
    ])
    doc = rep.report(root, None, "unit")
    assert [t["class"] for t in doc["timeouts"]] == ["slow_host"]
    [unit] = [u for u in doc["units"] if u["unit"] == "draft"]
    assert unit["agent_s"] == 630.5
    got = {p["prompt_digest"]: (p["sessions"], p["repeat_rate"], p["timeouts"]) for p in doc["prompts"]}
    assert got == {"aaaa": (1, 0.0, 1), "bbbb": (1, 1.0, 0)}


def test_session_rows_are_opt_in(repo: Path, tmp_path: Path, monkeypatch: Any) -> None:  # CST-B9, CST-B11
    from .test_sinks import machine

    monkeypatch.setenv("TEMPERGRAPH_FLUSHER", "inline")
    off, on = tmp_path / "off", tmp_path / "on"
    off.mkdir()
    on.mkdir()
    machine(monkeypatch, tmp_path, "a", off)
    go(repo, standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge()]), task="S-1")
    assert not list(off.glob("machines/*/sessions/*.jsonl")) and list(off.glob("machines/*/runs/*.jsonl"))
    machine(monkeypatch, tmp_path, "b", on, include=["run", "session"])
    go(repo, standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge()]), task="S-2")
    [f] = list(on.glob("machines/*/sessions/*.jsonl"))
    rows_ = [json.loads(x) for x in f.read_text().splitlines()]
    assert len(rows_) == 4 and {r["session_kind"] for r in rows_} >= {"step"}
    assert all("thread_id" not in r and len(r["thread_hash"]) == 32 and r["outcome"] == "ok" for r in rows_)
    assert "S-2" not in f.read_text()


def test_duplicate_row_ids_with_other_content_are_shown(repo: Path) -> None:  # CST-B10, CST-B14, CST-B8
    p = home_path() / "stats" / "2026-11.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    base = {"row_id": "r1", "kind": "run", "schema_version": 1, "machine_id": "m", "workflow": "demo",
            "segment": 0, "exit_code": 0, "ended_at": "2026-11-01T00:00:00+00:00"}
    p.write_text("".join(json.dumps(r) + "\n" for r in (base, base, {**base, "ended_at": "2026-11-02T00:00:00+00:00"})))
    conflicts: list[str] = []
    found, _ = rows.read_rows([p], conflicts)
    assert len(found) == 2 and conflicts == ["r1"]
    code, doc, err = cli(repo, None, "stats", "--local")
    assert code == 0 and doc["duplicate_row_ids"] == ["r1"] and "appear twice" in err


def test_graph_overlay_counts_only(repo: Path) -> None:  # OBS-B15 run overlay, SEC-B2, CLI `graph --overlay`
    canary = "canary-0v3r"
    retry = judge(verdict_block("UNMET"))
    go(repo, standin("claude", steps=[DRAFT, DRAFT, REVIEW], judges=[retry, judge(), judge()]), task="O-1")
    root = state_root_path(repo)
    before = hash_tree(root)
    code, doc, err = cli(repo, None, "graph", "demo", "--overlay", "demo/O-1", "--format", "json")
    assert code == 0, err
    ov = doc["overlay"]
    assert ov["units"]["draft"]["sessions"] >= 2 and ov["units"]["draft"]["repeats"] >= 1
    assert ov["units"]["draft"]["verdicts"].get("RETRY") == 1 and ov["units"]["review"]["verdicts"] == {"PROCEED": 1}
    assert ["draft", "draft", "RETRY", 1] in ov["edges"] and ["draft", "review", "PROCEED", 1] in ov["edges"]
    code, text, _ = cli(repo, None, "graph", "demo", "--overlay", "demo/O-1")
    assert code == 0 and "visits" in str(text) and "retry ×1" in str(text) and canary not in str(text)
    assert hash_tree(root) == before
    assert cli(repo, None, "graph", "demo", "--overlay", "demo/none")[0] == 2


GOLDEN = Path(__file__).parent / "golden" / "graph"


def test_graph_svg_matches_its_golden_files(repo: Path) -> None:  # OBS-B15, issue 28: `graph --format svg`
    import xml.etree.ElementTree as ET

    go(repo, standin("claude", steps=[DRAFT, DRAFT, REVIEW], judges=[judge(verdict_block("UNMET")), judge(),
                                                                     judge()]), task="S-1")
    for name, extra in (("demo.svg", ()), ("demo-overlay.svg", ("--overlay", "demo/S-1"))):
        code, text, err = cli(repo, None, "graph", "demo", *extra, "--format", "svg")
        assert code == 0, err
        ET.fromstring(str(text))  # one well-formed document
        golden = GOLDEN / name
        if os.environ.get("TEMPERGRAPH_REGOLD"):
            golden.parent.mkdir(parents=True, exist_ok=True)
            golden.write_text(str(text), encoding="utf-8")
        assert str(text) == golden.read_text(encoding="utf-8"), name
    assert "visits" not in (GOLDEN / "demo.svg").read_text(encoding="utf-8")
    assert "visits 1 · sessions 4 · PROCEED 1, RETRY 1" in (GOLDEN / "demo-overlay.svg").read_text(encoding="utf-8")
