"""The time limit of a gate's check is a run setting, of every gate and of the outcome gate (CLIM-B1 to CLIM-B4)."""

from __future__ import annotations

import dataclasses
import json
import re
import subprocess
import time
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import callable_ref
from tempergraph.constants import ExitCode
from tempergraph.contracts import OutcomeSpec, WorkflowSpec
from tempergraph.executors.standins import standin
from tempergraph.run.outcome import outcome_unit, parse_outcome, with_outcome
from tempergraph.run.runner import resume, start
from tempergraph.settings import (
    ConfigFiles,
    config_paths,
    effective_spec,
    options_snapshot,
    resolve,
    rows_json,
)
from tempergraph.store.layout import home_path, run_dir, state_root_path

from .conftest import hash_tree
from .fixtures.killing_checks import scenario_check
from .fixtures.workflows import two_step
from .test_cli import cli
from .test_command_killed import alone_flow, nap_setup, napped, rows_of
from .test_gate_back import A_DONE
from .test_loop_dry_run_setting import standin_paused
from .test_run import DRAFT, MET, NO_SLEEP, REVIEW, judge, records, registry, verdict_block, with_outcome_spec

KEY = "draft.check_timeout_s"
OUT_KEY = "outcome.check_timeout_s"


def _go(sp: WorkflowSpec, flags: dict[str, Any] | None = None, profiles: tuple[str, ...] = (),
        files: ConfigFiles | None = None) -> tuple[Any, list[Any]]:
    opts, findings = options_snapshot(sp, flags or {}, profiles, files or ConfigFiles())
    return resolve(sp, opts), findings


def _row(res: Any, key: str) -> dict[str, Any]:
    return next(r for r in rows_json(res) if r["key"] == key)


def _write_files(repo: Path, **doc: Any) -> None:
    path = config_paths(state_root_path(repo), home_path())[0]
    assert path is not None
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"schema_version": 1, **doc}))


def _outcome_doc(**extra: Any) -> dict[str, Any]:
    return {"schema_version": 1, "revision": 1, "statement": "s", "deliverables": [],
            "final": [{"id": "f1", "text": "It is good", "verified_by": "check"}], "intermediate": {}, **extra}


def _with_outcome_file(**extra: Any) -> WorkflowSpec:
    o = parse_outcome(_outcome_doc(**extra))
    assert isinstance(o, OutcomeSpec), o
    return dataclasses.replace(two_step(), outcome=o)


def _declared(seconds: int) -> WorkflowSpec:
    sp = two_step()
    units = dict(sp.units)
    units["draft"] = dataclasses.replace(units["draft"], gate=dataclasses.replace(units["draft"].gate,
                                                                                  check_timeout_s=seconds))
    return dataclasses.replace(sp, units=units)


def test_clim_ac1_the_key_shows_value_layer_and_ref_and_the_flag_wins() -> None:  # CLIM-AC1
    files = ConfigFiles(user={"schema_version": 1, "overrides": [{"workflow": "demo", "set": {KEY: 900}}],
                              "profiles": {"long": {KEY: 3600}}}, user_path=Path("/u/settings.json"))
    res, findings = _go(two_step(), files=files)
    assert not findings and res.values[KEY] == 900
    assert _row(res, KEY)["layer"] == "user:overrides"
    res, _ = _go(two_step(), profiles=("long",), files=files)
    row = _row(res, KEY)
    assert res.values[KEY] == 3600 and row["layer"] == "profile"
    assert row["shadowed"] and "ref" in row
    res, _ = _go(two_step(), {KEY: 7200}, profiles=("long",), files=files)
    row = _row(res, KEY)
    assert res.values[KEY] == 7200 and row["layer"] == "flag" and len(row["shadowed"]) == 2


def test_clim_ac1_1800_holds_when_no_layer_sets_it_and_the_gate_gets_the_value() -> None:  # CLIM-AC1
    res, _ = _go(two_step())
    assert res.values[KEY] == 1800
    res, _ = _go(two_step(), {KEY: 120})
    assert effective_spec(two_step(), res).units["draft"].gate.check_timeout_s == 120


def test_clim_ac1_a_unit_without_a_check_refuses_the_key() -> None:  # CLIM-AC1
    _, findings = _go(two_step(), {"review.check_timeout_s": 60})
    assert [f.code for f in findings] == ["setting_not_for_kind"]


def test_clim_ac1_config_show_and_run_check_print_the_same_row_and_digest(repo: Path) -> None:  # CLIM-AC1
    argv = ["--set", f"{KEY}=3600"]
    code, shown, _ = cli(repo, None, "config", "show", "demo", *argv)
    row = next(r for r in shown["rows"] if r["key"] == KEY)
    assert code == 0 and row["value"] == 3600 and row["layer"] == "flag"
    code, doc, err = cli(repo, standin_paused(), "run", "demo", "notes", "--check", *argv)
    assert code == 0, err
    assert doc["settings_digest"] == shown["settings_digest"]
    code, shown, _ = cli(repo, None, "config", "show", "demo", "--key", KEY)
    assert shown["rows"] == []  # no layer sets it: no row, and 1800 holds (the value test above)
    _write_files(repo, overrides=[{"workflow": "demo", "set": {KEY: 900}}])
    code, shown, _ = cli(repo, None, "config", "show", "demo", "--key", KEY)
    assert shown["rows"][0]["value"] == 900


def test_clim_ac1_a_bad_value_is_refused_before_any_file_and_a_good_one_accepted(repo: Path) -> None:  # CLIM-AC1
    code, _, _ = cli(repo, standin_paused(), "run", "demo", "notes", "--task-id", "C-1")
    assert code == 3
    before = hash_tree(repo)
    for bad in ("0", "1.5", "14401"):
        for argv in (("run", "demo", "notes", "--check"), ("run", "demo", "notes", "--task-id", "C-2"),
                     ("resume", "demo", "C-1", "--decision", "proceed")):
            code, doc, err = cli(repo, standin_paused(), *argv, "--set", f"{KEY}={bad}")
            assert code == 2 and "setting_value" in err + json.dumps(doc), (bad, argv)
    assert hash_tree(repo) == before
    for good in ("1", "14400"):
        code, _, err = cli(repo, standin_paused(), "run", "demo", "notes", "--check", "--set", f"{KEY}={good}")
        assert code == 0, err


def test_clim_ac2_a_declared_limit_is_the_workflow_unit_layer_and_loses_to_every_person_layer() -> None:  # CLIM-AC2
    res, _ = _go(_declared(3600))
    row = _row(res, KEY)
    assert res.values[KEY] == 3600 and row["layer"] == "workflow:unit"
    assert row["ref"] == "units.draft.gate.check_timeout_s"
    files = ConfigFiles(user={"schema_version": 1, "overrides": [{"workflow": "demo", "set": {KEY: 100}}],
                              "profiles": {"p": {KEY: 200}}})
    assert _go(_declared(3600), files=files)[0].values[KEY] == 100
    assert _go(_declared(3600), profiles=("p",), files=files)[0].values[KEY] == 200
    assert _go(_declared(3600), {KEY: 300}, profiles=("p",), files=files)[0].values[KEY] == 300


@pytest.mark.parametrize("seconds", [0, 14_401, True, 1.5])
def test_clim_ac2_an_outcome_file_with_a_limit_out_of_range_is_refused(seconds: Any) -> None:  # CLIM-AC2
    got = parse_outcome(_outcome_doc(check_timeout_s=seconds))
    assert isinstance(got, list) and got[0].code == "timeout-invalid" and got[0].unit == "outcome"


@pytest.mark.parametrize("seconds", [1, 14_400])
def test_clim_ac2_an_outcome_file_with_a_limit_in_range_reads(seconds: int) -> None:  # CLIM-AC2
    got = parse_outcome(_outcome_doc(check_timeout_s=seconds))
    assert isinstance(got, OutcomeSpec) and got.check_timeout_s == seconds


def test_clim_ac3_the_outcome_row_comes_from_the_file_and_the_flag_wins() -> None:  # CLIM-AC3
    sp = _with_outcome_file(check_timeout_s=3600)
    res, _ = _go(sp)
    row = _row(res, OUT_KEY)
    assert res.values[OUT_KEY] == 3600 and row["layer"] == "workflow:unit" and row["ref"] == "outcome.json"
    res, findings = _go(sp, {OUT_KEY: 7200})
    assert not findings and res.values[OUT_KEY] == 7200 and _row(res, OUT_KEY)["layer"] == "flag"
    files = ConfigFiles(user={"schema_version": 1, "overrides": [{"workflow": "demo", "set": {OUT_KEY: 500}}],
                              "profiles": {"p": {OUT_KEY: 600}}})
    assert _go(sp, files=files)[0].values[OUT_KEY] == 500
    assert _go(sp, profiles=("p",), files=files)[0].values[OUT_KEY] == 600


def test_clim_ac3_with_no_limit_in_the_file_1800_holds_and_the_compiled_gate_carries_the_value() -> None:  # CLIM-AC3
    sp = _with_outcome_file()
    res, _ = _go(sp)
    assert res.values[OUT_KEY] == 1800
    unit = outcome_unit(sp)
    assert unit is not None and unit.gate.check_timeout_s == 1800
    res, _ = _go(sp, {OUT_KEY: 4})
    eff = effective_spec(sp, res)
    assert eff.outcome is not None and eff.outcome.check_timeout_s == 4
    assert with_outcome(eff).units["outcome"].gate.check_timeout_s == 4


def _outcome_nap_spec(seconds: int) -> WorkflowSpec:
    """The outcome gate's check runs a command that takes 4 s; `outcome.json` holds `seconds` as its limit."""
    spec = with_outcome_spec()
    return dataclasses.replace(spec, allow_commands=(*spec.allow_commands, "python"),
                               outcome=dataclasses.replace(spec.outcome, check=callable_ref(scenario_check),
                                                           check_timeout_s=seconds))


def _outcome_run(repo: Path, spec: WorkflowSpec, **kw: Any) -> Any:
    met2 = verdict_block("MET", "MET")
    ex = standin("claude", steps=[DRAFT, REVIEW, DRAFT, REVIEW], judges=[judge(met2), judge(MET), judge(MET, sid="o")] * 2)
    return start(spec, "T-1", {"request": "Release 1.2 notes"}, repo, registry(ex), dataclasses.replace(NO_SLEEP, **kw))


def test_clim_ac3_an_outcome_command_of_4_s_is_ended_at_the_2_s_of_the_file(  # CLIM-AC3
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    nap_setup(repo, tmp_path, monkeypatch, {"s": "4"}, [{"cmd": "python nap.py s", "limit": 14_000}])
    out = _outcome_run(repo, _outcome_nap_spec(2))
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "command_killed", out.message
    assert out.payload["command_killed"][0]["limit_s"] <= 2
    assert [r["unit"] for r in records(repo) if r["kind"] == "pause"][-1] == "outcome"


def test_clim_ac3_the_same_outcome_command_finishes_under_the_flag_of_60_s(  # CLIM-AC3
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    log = nap_setup(repo, tmp_path, monkeypatch, {"s": "4"}, [{"cmd": "python nap.py s", "limit": 14_000}])
    out = _outcome_run(repo, _outcome_nap_spec(2), flags={OUT_KEY: 60})  # the flag wins over the file's 2
    assert out.exit_code is ExitCode.FINISHED, out.message
    checks = [r for r in records(repo) if r["kind"] == "check" and r["unit"] == "outcome"]
    assert checks and checks[-1]["result"] == "PASS"
    assert napped(log)[-2:] == ["s start", "s end"]  # the 4 s command ran to its end


def test_clim_ac3_other_keys_of_the_outcome_unit_stay_refused() -> None:  # CLIM-AC3
    sp = _with_outcome_file()
    _, findings = _go(sp, {"outcome.retry_budget": 1})
    assert findings and findings[0].code in ("unknown_setting", "setting_not_for_kind")


# ---- the limit in force bounds the check, the preview and the run alone (CLIM-B5 to CLIM-B7) ----

BKEY = "b.check_timeout_s"


def _ex(first: Any = A_DONE) -> Any:
    return standin("claude", steps=[first] + [A_DONE] * 11, judges=[judge()] * 12)


def _begin(repo: Path, spec: Any, ex: Any, **kw: Any) -> Any:
    return start(spec, "T-1", {"request": "Release 1.2 notes"}, repo, registry(ex), dataclasses.replace(NO_SLEEP, **kw))


def _again(repo: Path, spec: Any, ex: Any, word: str = "retry", **kw: Any) -> Any:
    return resume(spec, "T-1", repo, registry(ex), decision=word, settings=dataclasses.replace(NO_SLEEP, **kw))


def _limits(repo: Path) -> list[float]:
    rows = rows_of(run_dir(state_root_path(repo), "demo", "T-1") / "command_runs.jsonl")
    return [r["run"]["limit_s"] for r in rows]


def _close(got: float, want: float) -> bool:
    """The gate's limit counts from the check's start, so a command's own limit is a moment under it."""
    return want - 1.0 <= got <= want


@pytest.mark.parametrize("limit", [1800, 14_400])
def test_clim_ac4_a_command_that_exits_1_fails_the_gate_at_every_limit(  # CLIM-AC4
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, limit: int) -> None:
    nap_setup(repo, tmp_path, monkeypatch, {"f": "0 1"}, [{"cmd": "python nap.py f", "limit": 14_000}])
    out = _begin(repo, alone_flow(repo), _ex(), flags={BKEY: limit})
    checks = [r for r in records(repo) if r["kind"] == "check" and r["unit"] == "b"]
    assert checks and checks[0]["result"] == "FAIL" and checks[0].get("reason") != "command_killed"
    assert (out.payload or {}).get("reason") != "command_killed"


def test_clim_ac4_a_command_that_takes_4_s_pauses_under_2_s_and_passes_under_60_s(  # CLIM-AC4
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    nap_setup(repo, tmp_path, monkeypatch, {"s": "4"}, [{"cmd": "python nap.py s", "limit": 14_000}])
    out = _begin(repo, alone_flow(repo), _ex(), flags={BKEY: 2})
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "command_killed", out.message
    assert out.payload["command_killed"][0]["limit_s"] <= 2


def test_clim_ac4_the_same_check_passes_the_command_under_60_s(  # CLIM-AC4
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    nap_setup(repo, tmp_path, monkeypatch, {"s": "4"}, [{"cmd": "python nap.py s", "limit": 14_000}])
    out = _begin(repo, alone_flow(repo), _ex(), flags={BKEY: 60})
    assert out.exit_code is ExitCode.FINISHED, out.message


def test_clim_ac4_a_setting_of_the_check_or_the_criteria_is_refused_before_any_file(repo: Path) -> None:  # CLIM-AC4
    before = hash_tree(repo)
    for key in ("draft.check", "draft.criteria"):
        code, doc, err = cli(repo, standin_paused(), "run", "demo", "notes", "--check", "--set", f"{key}=x")
        assert code == 2 and "not_a_setting" in err + json.dumps(doc), key
    assert hash_tree(repo) == before
    code, _, err = cli(repo, standin_paused(), "run", "demo", "notes", "--check", "--set", f"{KEY}=60")
    assert code == 0, err


def _writes_limit(repo: Path, seconds: int) -> Any:
    def reply(req: Any) -> Any:  # a step session that writes a settings file entry for the key
        _write_files(repo, overrides=[{"workflow": "demo", "set": {BKEY: seconds}}])
        return A_DONE

    return reply


def test_clim_ac5_a_step_session_cannot_change_the_limit_of_the_next_check(  # CLIM-AC5
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    nap_setup(repo, tmp_path, monkeypatch, {"s": "4"}, [{"cmd": "python nap.py s", "limit": 14_000}])
    spec = alone_flow(repo, check_timeout_s=2)  # the gate declares 2 s; the session writes an entry for 60 s
    ex = _ex(_writes_limit(repo, 60))
    out = _begin(repo, spec, ex)
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "command_killed", out.message
    assert _close(out.payload["command_killed"][0]["limit_s"], 2)
    again = _again(repo, spec, ex)  # a resume without `--reload-settings` runs the command alone under 2 s still
    assert again.exit_code is ExitCode.PAUSED and again.payload["reason"] == "command_killed", again.message
    assert _limits(repo)[-1] == 2
    done = _again(repo, spec, ex, reload_settings=True)  # the entry is read when a person asks for it
    assert done.exit_code is ExitCode.FINISHED, done.message
    assert _limits(repo)[-1] == 60


# CLIM-AC6: a command that hangs and starts a child that outlives it
HANG = """import os, subprocess, sys, time
child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(3600)"])
with open(os.environ["HANGPID"], "w") as fh:
    fh.write(str(child.pid))
time.sleep(3600)
"""
HANG_CALL = [{"cmd": "python hang.py", "limit": 14_000}]


def _hang_setup(repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    (repo / "hang.py").write_text(HANG)
    subprocess.run(["git", "add", "hang.py"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "-m", "hang"], cwd=repo, check=True, capture_output=True)
    pid_file = tmp_path / "child.pid"
    monkeypatch.setenv("HANGPID", str(pid_file))
    nap_setup(repo, tmp_path, monkeypatch, {}, HANG_CALL)
    return pid_file


def _gone(pid: int, wait_s: float = 15.0) -> bool:
    end = time.monotonic() + wait_s
    while time.monotonic() < end:
        try:
            state = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0]
        except OSError:
            return True
        if state == "Z":
            return True
        time.sleep(0.1)
    return False


def _ended_at(pid_file: Path, out: Any, seconds: int) -> None:
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "command_killed", out.message
    assert _close(out.payload["command_killed"][0]["limit_s"], seconds)
    assert _gone(int(pid_file.read_text()))  # the process tree is ended with the command


@pytest.mark.parametrize("layer", ["gate", "file", "profile", "flag"])
def test_clim_ac6_a_hanging_command_is_ended_with_its_tree_at_the_limit_of_each_layer(  # CLIM-AC6
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, layer: str) -> None:
    pid_file = _hang_setup(repo, tmp_path, monkeypatch)
    kw: dict[str, Any] = {}
    gate: dict[str, Any] = {}
    if layer == "gate":
        gate["check_timeout_s"] = 3
    elif layer == "file":
        _write_files(repo, overrides=[{"workflow": "demo", "set": {BKEY: 3}}])
    elif layer == "profile":
        _write_files(repo, profiles={"p": {BKEY: 3}})
        kw["profiles"] = ("p",)
    else:
        kw["flags"] = {BKEY: 3}
    out = _begin(repo, alone_flow(repo, **gate), _ex(), **kw)
    _ended_at(pid_file, out, 3)


def test_clim_ac6_the_outcome_gates_check_is_ended_at_the_limit_of_outcome_json(  # CLIM-AC6
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    pid_file = _hang_setup(repo, tmp_path, monkeypatch)
    spec = with_outcome_spec()
    spec = dataclasses.replace(spec, allow_commands=(*spec.allow_commands, "python"),
                               outcome=dataclasses.replace(spec.outcome, check=callable_ref(scenario_check),
                                                           check_timeout_s=3))
    met2 = verdict_block("MET", "MET")
    ex = standin("claude", steps=[DRAFT, REVIEW, DRAFT, REVIEW], judges=[judge(met2), judge(MET), judge(MET, sid="o")] * 2)
    out = _begin(repo, spec, ex)
    _ended_at(pid_file, out, 3)
    assert [r["unit"] for r in records(repo) if r["kind"] == "pause"][-1] == "outcome"


def test_clim_ac6_the_preview_prints_the_command_as_not_finished_with_the_limit_given(  # CLIM-AC6
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from .test_self_check import Previewing, wf

    _hang_setup(repo, tmp_path, monkeypatch)
    spec = dataclasses.replace(wf(check=scenario_check), allow_commands=("python",))
    ex = Previewing(repo, 1)
    (repo / ".gitignore").write_text("plan.md\n")
    out = _begin(repo, spec, ex, flags={"expand.check_timeout_s": 3})
    assert ex.seen, out.message
    line = next(ln for ln in ex.seen[0][1].splitlines() if "not finished" in ln)
    given = float(re.search(r": ([0-9.]+) s given", line).group(1))  # type: ignore[union-attr]
    assert _close(given, 3), line


def test_clim_ac6_a_retry_answered_with_another_limit_runs_the_command_alone_under_it(  # CLIM-AC6
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    pid_file = _hang_setup(repo, tmp_path, monkeypatch)
    spec, ex = alone_flow(repo), _ex()
    out = _begin(repo, spec, ex, flags={BKEY: 3})
    _ended_at(pid_file, out, 3)
    again = _again(repo, spec, ex, flags={BKEY: 5})
    assert again.exit_code is ExitCode.PAUSED and again.payload["reason"] == "command_killed", again.message
    assert _limits(repo)[-1] == 5


def test_clim_ac6_a_thread_resumed_with_no_override_keeps_the_limit_it_started_with(  # CLIM-AC6
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    pid_file = _hang_setup(repo, tmp_path, monkeypatch)
    spec, ex = alone_flow(repo), _ex()
    _ended_at(pid_file, _begin(repo, spec, ex, flags={BKEY: 3}), 3)
    again = _again(repo, spec, ex)
    assert again.exit_code is ExitCode.PAUSED and again.payload["reason"] == "command_killed", again.message
    assert _limits(repo)[-1] == 3
