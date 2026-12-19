"""Fixture runs of the code gate and the outcome gate on one scratch repository whose plan lists a declared script that
counts its starts in a file outside the workspace (VCG-B1 to VCG-B5). The gates' own checks run with the engine's
command store, so a second ask for a command on an unchanged tree is answered from the first run. The repository
declares no regeneration, as RGN-B8 states. The file builds its own repository, so it passes alone."""

from __future__ import annotations

import importlib
import json
import subprocess
import time
from pathlib import Path
from typing import Any, NamedTuple

import pytest
from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, git_facts, run_check
from tempergraph.run.outcome import outcome_unit

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
checks = importlib.import_module("tgwf_temperspec.checks")
verification = importlib.import_module("tgwf_temperspec.verification")
DONE = ROOT / "evals" / "checks" / "code" / "must-pass" / "1-done"
OWNER = {key: unit for unit in SPEC.order for key in (SPEC.units[unit].step.produces if SPEC.units[unit].step else {})}
CODE_GATE = SPEC.units["code"].gate
OUTCOME_GATE = outcome_unit(SPEC).gate  # type: ignore[union-attr]
TASK = "R-1"
SLOW = "pytest tests/test_count.py"
OTHER = "git --version"
NOTES = verification.notes(TASK, "docs/tasks")
QUICK_NOTE = f"""# Triage: {TASK}

## Task

A task.

## Acceptance criteria

1. A thing

## Existing documents

- None

## Gaps

None

## Owner decisions

None

## Route

- Deliver: code
- Route: quick

## Change

- Files: `src/app.py`, `src/tool/config.py`
- Tests: `tests/test_count.py`
- Verify: `{SLOW}`
- Specs: None
"""
QUICK_REPORT = """# Code report: R-1

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `tests/test_count.py::test_count` |

## Verification

- `pytest tests/test_count.py`: passed

## Deviations

- None
"""


WELL_FORMED_SPEC = ("# Alpha\n\n## Purpose\n\nA scratch spec.\n\n## Behaviours\n\n### AAA-B1 A thing\n\n"
                    "WHEN a thing happens THE service SHALL answer.\n\n- GIVEN a state WHEN an event THEN a result\n\n"
                    "## Acceptance criteria\n\n- AAA-AC1 (AAA-B1): A request is answered\n")


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=cwd,
                          capture_output=True, text=True, check=True).stdout.strip()


def _write(root: Path, rel: str, text: str) -> None:
    (root / rel).parent.mkdir(parents=True, exist_ok=True)
    (root / rel).write_text(text, encoding="utf-8")


def _commit(root: Path, message: str) -> None:
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", message)


def _plan_text(commands: list[str]) -> str:
    """The finished plan of the `1-done` fixture, with `commands` as its verification list."""
    text = (DONE / "phases.md").read_text(encoding="utf-8").replace("`git --version`", f"`{commands[0]}`")
    extra = "".join(f"- `{c}`\n" for c in commands[1:])
    return text.replace(f"- `{commands[0]}`\n", f"- `{commands[0]}`\n{extra}", 1)


class Env(NamedTuple):
    root: Path
    base: str
    counter: Path
    store: Path
    artifacts: dict[str, dict[str, str]]
    quick: bool


def _starts(env: Env) -> int:
    return len(env.counter.read_text()) if env.counter.exists() else 0


def _repo(tmp_path: Path, commands: list[str] | None = None, quick: bool = False, fail: bool = False) -> Env:
    """A repository with a base commit and, as its head, the code step's finished change: the plan, the report, the
    counting test and the files the plan's rows name."""
    root, counter = tmp_path / "repo", tmp_path / "counter.txt"
    root.mkdir()
    _git(root, "init", "-q", "-b", "main")
    _write(root, "README.md", "base readme\n")
    _write(root, ".gitignore", "__pycache__/\n.pytest_cache/\n.tempergraph/\n")
    _write(root, "tempergraph.commands.json", json.dumps({"schema_version": 1, "commands": ["pytest", "git --version"]}))
    _commit(root, "base")
    base = _git(root, "rev-parse", "HEAD")
    for f in sorted(p for p in DONE.rglob("*") if p.is_file() and p.name != "phases.md"):
        _write(root, f.relative_to(DONE).as_posix(), f.read_text(encoding="utf-8"))
    _write(root, "tests/test_count.py", "import time\nfrom pathlib import Path\n\n\ndef test_count() -> None:  # AC 1\n"
           f"    Path({str(counter)!r}).open('a').write('x')\n    time.sleep(0.2)\n    assert {not fail}\n")
    artifacts: dict[str, dict[str, str]] = {}
    if quick:
        _write(root, "docs/tasks/R-1.triage.md", QUICK_NOTE)
        _write(root, "docs/tasks/R-1.report.md", QUICK_REPORT)
        artifacts = {"triage": {"triage_note": "docs/tasks/R-1.triage.md"},
                     OWNER["code_report"]: {"code_report": "docs/tasks/R-1.report.md"}}
    else:
        _write(root, "phases.md", _plan_text(commands or [SLOW]))
        for stem in ("phases", "code_report"):
            artifacts.setdefault(OWNER[stem], {})[stem] = f"{stem}.md"
    _commit(root, "the code step")
    return Env(root, base, counter, tmp_path / "command_runs.jsonl", artifacts, quick)


def _ctx(env: Env, unit: str, facts: dict[str, Any] | None = None) -> CheckContext:
    git = git_facts(env.root, env.base)
    ctx = CheckContext(unit=unit, workdir=env.root, request={"task_id": TASK}, artifacts=env.artifacts, git=git,
                       allow=SPEC.allow_commands, values={"triage": {"route": "quick" if env.quick else "plan"}},
                       out_dir=env.root.parent / f"out-{unit}", deadline_at=time.monotonic() + 120,
                       reuse_store=env.store, facts=facts or {})
    ctx.settings = {"deliverables": [], "outcome_check": SPEC.outcome.check.ref}  # type: ignore[union-attr]
    return ctx


def _code(env: Env) -> Any:
    res, _ = run_check(CODE_GATE, _ctx(env, "code"))
    return res


def _outcome(env: Env, code: Any | dict[str, Any] | None) -> Any:
    facts = {} if code is None else {"code": dict(code if isinstance(code, dict) else code.facts)}
    res, _ = run_check(OUTCOME_GATE, _ctx(env, "outcome", facts))
    return res


def _line(res: Any, command: str) -> str:
    return next(ln for ln in res.evidence.splitlines() if ln.startswith(f"`{command}`:"))


def _plan_runs(res: Any, needle: str = "test_count.py") -> list[dict[str, Any]]:
    return [r for r in res.runs if list(r.get("argv", ()))[:1] == ["pytest"]
            and needle in " ".join(str(a) for a in r.get("argv", ()))]


def _verify(res: Any) -> list[Any]:
    return [f for f in res.findings if f.criterion == "ts-verify"]


# -- the outcome gate starts no process for a command the code gate ran (VCG-B1, VCG-B2, VCG-B3) -----------------


def test_vcg_ac2_ac3_only_a_note_changed_since_the_code_gate_starts_no_process_and_the_evidence_says_reused(
        tmp_path: Path) -> None:
    # VCG-AC2, VCG-AC3, AC 1, RGN-AC8: a repository that declares no regeneration
    env = _repo(tmp_path)
    code = _code(env)
    assert _starts(env) == 1 and _line(code, SLOW) == f"`{SLOW}`: run"
    assert [r.get("left_out") for r in _plan_runs(code)] == [sorted(NOTES)]
    _write(env.root, "docs/tasks/R-1.review.md", "## Findings\n\nNone\n")
    _commit(env.root, "the review")
    res = _outcome(env, code)
    assert _starts(env) == 1, res.evidence
    assert _line(res, SLOW) == f"`{SLOW}`: reused"
    (run,) = _plan_runs(res)
    assert run["reused"] is True and run["left_out"] == sorted(NOTES)


@pytest.mark.parametrize("path", ["src/tool/config.py", "tests/test_config.py", "docs/specs/a.spec.md", "generated.txt"])
def test_vcg_ac2_ac3_a_source_a_test_a_spec_or_a_generated_file_changed_starts_the_command_once(
        tmp_path: Path, path: str) -> None:
    # VCG-AC2, VCG-AC3, VCG-AC1, AC 1
    env = _repo(tmp_path)
    code = _code(env)
    if path.endswith(".spec.md"):  # a spec in its form whose criterion a test carries: no criterion fails, so VCG-B7 holds back nothing
        _write(env.root, path, WELL_FORMED_SPEC)
        _write(env.root, "tests/test_alpha.py", "def test_alpha() -> None:  # AAA-AC1\n    assert True\n")
    else:
        _write(env.root, path, "# changed after the code gate\n")
    _commit(env.root, "a change")
    res = _outcome(env, code)
    assert _starts(env) == 2, res.evidence
    assert _line(res, SLOW) == f"`{SLOW}`: run"
    assert _plan_runs(res)[0]["reused"] is False and _plan_runs(res)[0]["left_out"] == sorted(NOTES)


@pytest.mark.parametrize("path,starts", [
    ("docs/tasks/R-1.triage.md", 1), ("docs/tasks/R-1.setup.md", 1), ("docs/tasks/R-1.handoff.md", 1),
    ("docs/tasks/R-1.report.md", 1), ("docs/tasks/R-1.review.md", 1),
    ("docs/tasks/R-2.report.md", 2),  # another task id, in the notes' folder
    ("docs/other/R-1.report.md", 2),  # the task id, in another folder
    ("docs/tasks/R-1.plan.md", 2),  # the plan is not one of the five
    ("docs/tasks/R-1.notes.md", 2)])
def test_vcg_ac1_only_one_of_the_five_notes_changed_leaves_the_command_answered_from_the_code_gates_run(
        tmp_path: Path, path: str, starts: int) -> None:
    # VCG-AC1, AC 2
    env = _repo(tmp_path)
    code = _code(env)
    _write(env.root, path, "# changed after the code gate\n")
    _commit(env.root, "a change")
    _outcome(env, code)
    assert _starts(env) == starts, path


def test_vcg_ac1_a_plan_that_names_a_path_to_leave_out_changes_nothing(tmp_path: Path) -> None:
    # VCG-AC1, AC 2: the plan's own words are read by no gate as paths to leave out
    env = _repo(tmp_path)
    code = _code(env)
    _write(env.root, "src/app.py", "x = 1\n")
    _write(env.root, "phases.md", _plan_text([SLOW]) + "\nLeave out `src/app.py` and every file under `src`.\n")
    _commit(env.root, "a source change and a plan that says to leave it out")
    _outcome(env, code)
    assert _starts(env) == 2


def test_vcg_ac3_a_list_with_a_refused_command_names_every_command_not_run(tmp_path: Path) -> None:
    # VCG-AC3, AC 1: no list was recorded by the code gate, so nothing is compared
    env = _repo(tmp_path, [SLOW, "git push origin main"])
    res = _outcome(env, None)
    assert _line(res, SLOW) == f"`{SLOW}`: not run" and _line(res, "git push origin main") == "`git push origin main`: not run"
    assert _starts(env) == 0


def test_vcg_ac2_the_quick_lane_starts_the_commands_of_its_note_once_and_reuses_them_at_the_outcome_gate(
        tmp_path: Path) -> None:
    # VCG-AC2, AC 5, RGN-AC8: the quick lane's `Verify` line is the list of verification commands
    env = _repo(tmp_path, quick=True)
    code = _code(env)
    assert _starts(env) == 1, code.evidence
    _write(env.root, "docs/tasks/R-1.review.md", "## Findings\n\nNone\n")
    _commit(env.root, "the review")
    assert _line(_outcome(env, code), SLOW) == f"`{SLOW}`: reused" and _starts(env) == 1
    _write(env.root, "src/app.py", "x = 1\n")
    _commit(env.root, "a source change")
    assert _line(_outcome(env, code), SLOW) == f"`{SLOW}`: run" and _starts(env) == 2


# -- a list that is not the code gate's last passing list (VCG-B4, OGT-B13) ---------------------------------------


def _edit_plan(env: Env, commands: list[str]) -> None:
    _write(env.root, "phases.md", _plan_text(commands))
    _commit(env.root, "the plan's list edited")


def test_vcg_ac4_ogt_ac24_a_plan_with_one_command_fewer_fails_ts_verify_naming_it_and_pauses(tmp_path: Path) -> None:
    # VCG-AC4, OGT-AC24, AC 4
    env = _repo(tmp_path, [SLOW, OTHER])
    code = _code(env)
    assert "verified-digest" in code.facts, code.evidence
    _edit_plan(env, [SLOW])
    res = _outcome(env, code)
    bad = [f for f in _verify(res) if f.status == "fail"]
    assert len(bad) == 1 and f"`{OTHER}`" in bad[0].message and "removed" in bad[0].message
    assert res.environmental and res.result == "FAIL"  # a fact no step can change: the run pauses, no step is entered
    lines = res.evidence.splitlines()
    assert any(ln.startswith("ts-verify:") for ln in lines) and not any(ln.startswith("`") for ln in lines)  # no start


def test_vcg_ac4_a_narrower_command_is_named_added_and_the_original_removed(tmp_path: Path) -> None:
    # VCG-AC4, AC 4
    env = _repo(tmp_path, [SLOW])
    code = _code(env)
    narrow = f"{SLOW} -q"
    _edit_plan(env, [narrow])
    res = _outcome(env, code)
    messages = [f.message for f in _verify(res) if f.status == "fail"]
    assert len(messages) == 2
    assert any(m.endswith(f"`{narrow}` added") for m in messages) and any(m.endswith(f"`{SLOW}` removed") for m in messages)
    assert res.environmental


def test_vcg_ac4_a_list_that_differs_only_in_order_or_by_a_repeated_command_does_not_fail_for_the_list(
        tmp_path: Path) -> None:
    # VCG-AC4, AC 4
    env = _repo(tmp_path, [SLOW, OTHER])
    code = _code(env)
    _edit_plan(env, [OTHER, SLOW, OTHER])
    res = _outcome(env, code)
    assert not [f for f in _verify(res) if f.status == "fail"], res.evidence
    assert not res.environmental


def test_vcg_ac4_the_last_pass_is_compared_not_the_first(tmp_path: Path) -> None:
    # VCG-AC4, AC 4: `a` and `b` passed, then after a trip back `a` alone, and the plan lists `a` twice
    env = _repo(tmp_path, [SLOW, OTHER])
    first = _code(env)
    _edit_plan(env, [SLOW])
    second = _code(env)
    engine_facts = {**first.facts, **second.facts}  # the engine keeps a unit's facts by updating the earlier ones
    _edit_plan(env, [SLOW, SLOW])
    res = _outcome(env, engine_facts)
    assert not [f for f in _verify(res) if f.status == "fail"], res.evidence
    assert not res.environmental


def test_vcg_ac4_a_thread_whose_code_gate_recorded_no_list_compares_nothing(tmp_path: Path) -> None:
    # VCG-AC4, AC 4
    env = _repo(tmp_path, [SLOW, OTHER])
    _edit_plan(env, [SLOW])
    res = _outcome(env, None)
    assert not [f for f in _verify(res) if f.status == "fail"] and not res.environmental


def test_vcg_ac4_a_code_gate_that_failed_records_no_list(tmp_path: Path) -> None:
    # VCG-AC4, AC 4: the list the code gate passed is the one recorded
    env = _repo(tmp_path, [SLOW], fail=True)
    code = _code(env)
    assert code.result == "FAIL"
    assert not [k for k in code.facts if k.startswith("verified-")]


def test_vcg_ac4_the_code_gate_records_the_list_it_passed(tmp_path: Path) -> None:
    # VCG-AC4, AC 4
    env = _repo(tmp_path, [SLOW, OTHER])
    code = _code(env)
    assert verification.compare(code.facts, [SLOW, OTHER]) == []
    assert verification.compare(code.facts, [SLOW]) == [(OTHER, "removed")]


# -- the starts and the seconds (VCG-B5) --------------------------------------------------------------------------


def test_vcg_ac5_the_outcome_facts_state_the_starts_of_the_run_and_a_reused_command_counts_none(tmp_path: Path) -> None:
    # VCG-AC5, AC 5
    env = _repo(tmp_path)
    code = _code(env)
    _write(env.root, "docs/tasks/R-1.review.md", "## Findings\n\nNone\n")
    _commit(env.root, "the review")
    res = _outcome(env, code)
    assert list(res.facts)[:2] == ["verification-starts", "verification-seconds"]
    assert res.facts["verification-starts"] == "1" and float(res.facts["verification-seconds"]) >= 0.2
    assert verification.totals(env.root)[0] == 1


def test_vcg_ac5_a_second_start_after_a_source_change_adds_its_seconds(tmp_path: Path) -> None:
    # VCG-AC5, AC 5
    env = _repo(tmp_path)
    code = _code(env)
    one = verification.totals(env.root)
    _write(env.root, "src/app.py", "x = 1\n")
    _commit(env.root, "a source change")
    res = _outcome(env, code)
    assert res.facts["verification-starts"] == "2"
    assert float(res.facts["verification-seconds"]) > one[1] >= 0.2


def test_vcg_ac5_a_command_that_failed_and_was_started_at_the_base_commit_counts_both_starts(tmp_path: Path) -> None:
    # VCG-AC5, AC 5
    env = _repo(tmp_path, fail=True)
    code = _code(env)
    assert code.result == "FAIL"
    starts, seconds = verification.totals(env.root)
    assert starts == 2 and seconds > 0  # at the gate and at the run's base commit
    rows = json.loads((env.root / ".tempergraph" / "verification" / "tally.json").read_text())["rows"]
    assert sorted(r["at_base"] for r in rows) == [False, True]


def test_vcg_ac5_the_base_run_of_a_proving_test_file_counts_one_start_and_a_reused_one_none(tmp_path: Path) -> None:
    # VCG-AC5, AC 5
    env = _repo(tmp_path)
    plan = (env.root / "phases.md").read_text(encoding="utf-8")
    _write(env.root, "phases.md", plan.replace(f"| `tests/test_config.py` | `{SLOW}` |",
                                               "| `tests/test_config.py` | `pytest tests/test_config.py` |"))
    _commit(env.root, "the proof table names the test file")
    code = _code(env)
    assert "`tests/test_config.py` at the base: run" in code.evidence, code.evidence
    starts, seconds = verification.totals(env.root)
    rows = json.loads((env.root / ".tempergraph" / "verification" / "tally.json").read_text())["rows"]
    assert starts == 2 and seconds > 0 and sorted(r["at_base"] for r in rows) == [False, True]  # the command, the base run
    res = _outcome(env, code)
    assert verification.totals(env.root)[0] == 2 and res.facts["verification-starts"] == "2"
    again = _code(env)  # the same tree: both answered from the store
    assert "`tests/test_config.py` at the base: reused" in again.evidence
    assert verification.totals(env.root)[0] == 2


# -- the regenerations run before the code gate (RGN-B1, RGN-B21) --------------------------------------------------

SEEN_FILE = "gate-seen.jsonl"  # beside the repository: the engine may load this module twice, so no module state


def seen_at_the_code_gate(ctx: Any) -> Any:
    """The code gate's check of these runs: it records what the tree holds when the gate starts, and passes."""
    from tempergraph.api import CheckResult

    work = Path(ctx.workdir)
    row = {"subjects": _git(work, "log", "--format=%s").splitlines(), "generated": (work / "gen.txt").is_file()}
    with (work.parent.parent / SEEN_FILE).open("a", encoding="utf-8") as seen:
        seen.write(json.dumps(row) + "\n")
    return CheckResult(result="PASS", evidence="stand-in")


def _regenerating_spec() -> Any:
    import dataclasses

    from tempergraph.contracts import CallableRef

    rr = _sibling("test_regeneration_run")
    spec = rr._spec()
    units = dict(spec.units)
    gate = dataclasses.replace(units["code"].gate, check=CallableRef(module=__name__, qualname="seen_at_the_code_gate",
                                                                     func=seen_at_the_code_gate))
    units["code"] = dataclasses.replace(units["code"], gate=gate)
    return dataclasses.replace(spec, units=units)


def _sibling(name: str) -> Any:
    import sys

    here = str(ROOT / "tests")
    if here not in sys.path:
        sys.path.insert(0, here)
    return importlib.import_module(name)


@pytest.mark.parametrize("arm", ["single", "phases"])
def test_rgn_ac1_ac21_a_due_regeneration_runs_and_commits_before_the_code_gate_once_on_each_arm(
        tmp_path: Path, arm: str) -> None:
    # RGN-AC1, RGN-AC21, AC 3: the first attempt of the code gate sees the regenerated tree
    from tempergraph.constants import ExitCode
    from tempergraph.executors.registry import Registry
    from tempergraph.run.runner import RunSettings, start

    rr = _sibling("test_regeneration_run")
    repo = tmp_path / "repo"
    repo.mkdir()
    for args in (("init", "-q", "-b", "main"), ("config", "user.email", "t@example.invalid"),
                 ("config", "user.name", "Test")):
        subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)
    _write(repo, "README.md", "scratch\n")
    _commit(repo, "init")
    rr._declare_flaky(repo, rr._flaky("gen", ""))
    stand = rr.PhasedStand()
    registry = Registry()
    registry.register(stand)
    out = start(_regenerating_spec(), rr.TASK, {"request": "x"}, repo, registry,
                RunSettings(sleep=lambda s: None, flags={"code_mode.arm": arm}))
    assert out.exit_code is ExitCode.FINISHED, json.dumps(out.payload, default=str)[:1500]
    work = rr._work(repo)
    rows = [json.loads(line) for line in (tmp_path / SEEN_FILE).read_text().splitlines()]
    assert len(rows) == 1  # the first attempt of the code gate passed: no trip back
    seen = rows[0]
    named = f"docs(temperspec): regeneration for {rr.TASK}"
    assert seen["generated"] and seen["subjects"].count(named) == 1
    assert seen["subjects"].index(named) < next(i for i, s in enumerate(seen["subjects"]) if s.startswith("feat(temperspec): code"))
    assert [s for s in rr._subjects(work) if "regeneration for" in s] == [named]
    assert int((work / ".tempergraph" / "regeneration" / "gen").read_text()) == 1  # one start, the unit started none
    assert stand.units().count("code") == 1 and ("expand" in stand.units()) is (arm == "phases")
    entered = [r["unit"] for r in rr.irv._records(repo, "gate")]
    assert entered.index("code") < entered.index("regeneration") < entered.index("independent_review")
    assert "gen.txt" in _git(work, "ls-tree", "-r", "--name-only", "HEAD").splitlines()
