"""Task i58, RCM-B1 to RCM-B5: the checks and the code step take their verification commands from the repository's
`tempergraph.commands.json`. The file builds its own scratch repository, so it passes alone."""

from __future__ import annotations

import importlib
import json
import re
import subprocess
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts, git_facts, run_check
from tempergraph.run.commands import expand
from tempergraph.run.outcome import outcome_unit

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
checks = importlib.import_module("tgwf_temperspec.checks")
fmt = importlib.import_module("tgwf_temperspec.specfmt")
OWNER = {key: unit for unit in SPEC.order for key in (SPEC.units[unit].step.produces if SPEC.units[unit].step else {})}
EVALS = ROOT / "evals" / "checks"
GIT_COMMANDS = ("git --version", "git status", "git diff", "git log", "git show")


def _copy(src: Path, dst: Path) -> list[Path]:
    out = []
    for f in sorted(p for p in src.rglob("*") if p.is_file()):
        target = dst / f.relative_to(src)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(f.read_bytes())
        out.append(target)
    return out


def _declare(root: Path, *commands: str) -> None:
    (root / "tempergraph.commands.json").write_text(json.dumps({"schema_version": 1, "commands": list(commands)}))


@pytest.fixture
def non_python(tmp_path: Path) -> Path:
    """A repository with a `package.json`, no Python project file and its own commands file."""
    root = tmp_path / "web-repo"
    root.mkdir()
    (root / "package.json").write_text('{"scripts": {"test": "vitest", "lint": "eslint ."}}\n')
    _declare(root, "npm test", "npm run lint")
    return root


def _context(unit: str, work: Path, artifacts: dict[str, dict[str, str]], values: dict[str, Any] | None = None,
             git: GitFacts | None = None) -> CheckContext:
    return CheckContext(unit=unit, workdir=work, request={}, artifacts=artifacts, values=values or {},
                        git=git or GitFacts(), allow=SPEC.allow_commands, out_dir=work.parent / f"{work.name}.out",
                        deadline_at=time.monotonic() + 60)


def _artifacts(files: list[Path], work: Path) -> dict[str, dict[str, str]]:
    out: dict[str, dict[str, str]] = {}
    for f in files:
        if f.stem in OWNER:
            out.setdefault(OWNER[f.stem], {})[f.stem] = f.relative_to(work).as_posix()
    return out


def _plan_with(work: Path, command: str, fixture: str = "plan/must-pass/2-simple", name: str = "plan.md") -> list[Path]:
    files = _copy(EVALS / fixture, work)
    plan = work / name
    plan.write_text(plan.read_text().replace("`git --version`", f"`{command}`"))
    return files


def _plan_gate(work: Path, command: str) -> Any:
    files = _plan_with(work, command)
    res, _ = run_check(SPEC.units["plan"].gate, _context("plan", work, _artifacts(files, work)))
    return res


def _expand_gate(work: Path, command: str) -> Any:
    files = _plan_with(work, command, "expand/must-pass/1-expanded", "phases.md")
    res, _ = run_check(SPEC.units["expand"].gate, _context("expand", work, _artifacts(files, work)))
    return res


def _triage_gate(work: Path, command: str) -> Any:
    _copy(EVALS / "triage" / "must-pass" / "4-quick", work)
    note = work / "triage_note.md"
    note.write_text(note.read_text().replace("`git --version`", f"`{command}`"))
    ctx = _context("triage", work, {"triage": {"triage_note": "triage_note.md"}},
                   {"triage": {"route": "quick", "gaps": "none"}})
    res, _ = run_check(SPEC.units["triage"].gate, ctx)
    return res


def _statuses(res: Any, criterion: str) -> list[str]:
    return [f.status for f in res.findings if f.criterion == criterion]


def _told(res: Any, criterion: str) -> str:
    return " ".join(f"{f.message} {f.fix}" for f in res.findings if f.criterion == criterion and f.status == "fail")


def test_rcm_ac1_a_declared_command_is_accepted(non_python: Path, tmp_path: Path) -> None:
    """RCM-AC1 (RCM-B1)."""
    (non_python / "web").mkdir()
    for command in ("npm test -- --run", "cd web && npm run lint"):
        res = _plan_gate(non_python, command)
        assert _statuses(res, "ts-plan-form") == ["pass"], (command, res.evidence)
    res = _expand_gate(non_python, "npm test")
    assert _statuses(res, "ts-exp-commands") == ["pass"], res.evidence
    res = _triage_gate(non_python, "npm test")
    assert _statuses(res, "ts-tri-route") == ["pass"], res.evidence


def test_rcm_ac2_a_command_no_declaration_covers_is_refused(non_python: Path) -> None:
    """RCM-AC2 (RCM-B2)."""
    res = _plan_gate(non_python, "pytest")
    assert _statuses(res, "ts-plan-form") == ["fail"] and "tempergraph.commands.json" in _told(res, "ts-plan-form")
    res = _expand_gate(non_python, "pytest")
    assert _statuses(res, "ts-exp-commands") == ["fail"] and "tempergraph.commands.json" in _told(res, "ts-exp-commands")
    res = _triage_gate(non_python, "pytest")
    assert _statuses(res, "ts-tri-route") == ["fail"] and "tempergraph.commands.json" in _told(res, "ts-tri-route")
    root, base = _gate_repo(non_python.parent / "gate", "pytest", "exit 0\n")
    res, _ = run_check(SPEC.units["code"].gate, _gate_ctx(root, base))
    assert "fail" in _statuses(res, "ts-code-verify") and "tempergraph.commands.json" in _told(res, "ts-code-verify")


def test_rcm_ac2_without_a_file_or_with_an_invalid_one_the_refusal_names_the_file(tmp_path: Path) -> None:
    """RCM-AC2 (RCM-B2)."""
    bare = tmp_path / "bare"
    bare.mkdir()
    res = _plan_gate(bare, "make test")
    assert _statuses(res, "ts-plan-form") == ["fail"] and "tempergraph.commands.json" in _told(res, "ts-plan-form")
    broken = tmp_path / "broken"
    broken.mkdir()
    (broken / "tempergraph.commands.json").write_text("{not json")
    res = _plan_gate(broken, "make test")
    assert _statuses(res, "ts-plan-form") == ["fail"] and "tempergraph.commands.json" in _told(res, "ts-plan-form")


def test_rcm_ac3_read_only_git_is_accepted_in_every_repository(tmp_path: Path, non_python: Path) -> None:
    """RCM-AC3 (RCM-B3)."""
    bare = tmp_path / "bare"
    bare.mkdir()
    narrow = tmp_path / "narrow"
    narrow.mkdir()
    _declare(narrow, "npm test")
    for work in (bare, narrow):
        ctx = _context("plan", work, {})
        for command in ("git status", "git diff --stat", "git log -1"):
            assert checks._commands(ctx, fmt.Plan(commands=[command]), "ts-plan-form") == [], (work.name, command)
    root, base = _gate_repo(tmp_path / "gate", "git --version", "exit 0\n", declare=False)
    res, _ = run_check(SPEC.units["code"].gate, _gate_ctx(root, base))
    assert _statuses(res, "ts-code-verify") == ["pass"], res.evidence


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=cwd,
                          capture_output=True, text=True, check=True).stdout


DONE = EVALS / "code" / "must-pass" / "1-done"


def _gate_repo(root: Path, command: str, script: str, *, declare: bool = True, folder: str = "") -> tuple[Path, str]:
    """A repository with no Python project file whose base commit holds `check.sh` (in `folder`) as an exit 0 and
    whose head is the finished plan of the `1-done` fixture with `command`, and `script` as `check.sh`."""
    root.mkdir(parents=True)
    _git(root, "init", "-q", "-b", "main")
    (root / "package.json").write_text("{}\n")
    where = root / folder if folder else root
    where.mkdir(parents=True, exist_ok=True)
    (where / "check.sh").write_text("exit 0\n")
    if declare:
        _declare(root, "sh check.sh")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "base")
    base = _git(root, "rev-parse", "HEAD").strip()
    for f in sorted(p for p in DONE.rglob("*") if p.is_file()):
        target = root / f.relative_to(DONE)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(f.read_text().replace("`git --version`", f"`{command}`"))
    (where / "check.sh").write_text(script)
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "the code step")
    return root, base


def _gate_ctx(root: Path, base: str, unit: str = "code") -> CheckContext:
    artifacts: dict[str, dict[str, str]] = {}
    for f in sorted(p for p in DONE.rglob("*") if p.is_file()):
        if f.stem in OWNER:
            artifacts.setdefault(OWNER[f.stem], {})[f.stem] = f.relative_to(DONE).as_posix()
    ctx = CheckContext(unit=unit, workdir=root, request={}, artifacts=artifacts, git=git_facts(root, base),
                       allow=SPEC.allow_commands, values={"triage": {"route": "plan"}},
                       out_dir=root.parent / f"{root.name}.out", deadline_at=time.monotonic() + 120)
    return ctx


def test_rcm_ac4_the_code_gate_runs_a_declared_command(tmp_path: Path) -> None:
    """RCM-AC4 (RCM-B4): the exit code of the declared command decides `ts-code-verify`."""
    root, base = _gate_repo(tmp_path / "ok", "sh check.sh", "exit 0\n")
    res, _ = run_check(SPEC.units["code"].gate, _gate_ctx(root, base))
    assert _statuses(res, "ts-code-verify") == ["pass"], res.evidence
    assert "`sh check.sh`: run" in res.evidence
    root, base = _gate_repo(tmp_path / "bad", "sh check.sh", "exit 1\n")
    res, _ = run_check(SPEC.units["code"].gate, _gate_ctx(root, base))
    failed = [f for f in res.findings if f.criterion == "ts-code-verify" and f.status == "fail"]
    assert len(failed) == 1 and "sh check.sh" in failed[0].message and "exit 1" in failed[0].message, res.evidence


def test_rcm_ac4_a_command_in_a_folder_runs_there(tmp_path: Path) -> None:
    """RCM-AC4 (RCM-B4): `cd tools && sh check.sh` runs in `tools`."""
    script = 'case "$PWD" in */tools) exit 0;; *) exit 1;; esac\n'
    root, base = _gate_repo(tmp_path / "tools", "cd tools && sh check.sh", script, folder="tools")
    res, _ = run_check(SPEC.units["code"].gate, _gate_ctx(root, base))
    assert _statuses(res, "ts-code-verify") == ["pass"], res.evidence


def test_rcm_ac4_the_outcome_check_runs_a_declared_command(tmp_path: Path) -> None:
    """RCM-AC4 (RCM-B4): `ts-verify` passes for the passing script."""
    root, base = _gate_repo(tmp_path / "ok", "sh check.sh", "exit 0\n")
    ctx = _gate_ctx(root, base, "outcome")
    ctx.settings = {"deliverables": [], "outcome_check": SPEC.outcome.check.ref}  # type: ignore[union-attr]
    res, _ = run_check(outcome_unit(SPEC).gate, ctx)  # type: ignore[union-attr]
    assert _statuses(res, "ts-verify") == ["pass"], res.evidence


def test_rcm_ac5_the_code_step_commands_come_from_the_repository(tmp_path: Path, non_python: Path) -> None:
    """RCM-AC5 (RCM-B5)."""
    step = SPEC.units["code"].step
    assert step is not None
    got = expand(step.commands, non_python)
    assert set(got) == {"npm test", "npm run lint", *GIT_COMMANDS} and "pytest" not in got
    bare = tmp_path / "bare"
    bare.mkdir()
    assert set(expand(step.commands, bare)) == set(GIT_COMMANDS)


# -- RCM-B12 to RCM-B14: what the repository declares for the base run of a proving test file -----------------

trace = importlib.import_module("tgwf_temperspec.traceability")


def _declared(root: Path, **doc: Any) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "tempergraph.commands.json").write_text(json.dumps({"schema_version": 1, **doc}))
    return root


def test_rcm_ac12_a_test_file_is_run_by_the_first_declared_command_that_holds_it(tmp_path: Path) -> None:
    # RCM-AC12
    py = _declared(tmp_path / "py", commands=["python -m pytest"], test_file_commands=["python -m pytest"])
    got = trace.test_file_command(py, "tests/test_a.py")
    assert (got.command, got.folder) == ("python -m pytest tests/test_a.py", "")
    web = _declared(tmp_path / "web", commands=["npm test"], test_file_commands=["cd web && npm test --"])
    got = trace.test_file_command(web, "web/src/a.test.js")
    assert (got.command, got.folder) == ("cd web && npm test -- src/a.test.js", "web")
    assert trace.test_file_command(web, "tests/test_a.py") is None
    stray = _declared(tmp_path / "stray", commands=["pytest"], test_file_commands=["make one"])
    assert trace.test_file_command(stray, "tests/test_a.py") is None
    assert trace.test_file_command(tmp_path / "none", "tests/test_a.py") is None


def test_rcm_ac15_a_repository_declares_how_a_runner_ends_when_a_test_failed(tmp_path: Path) -> None:
    # RCM-AC15
    def read(name: str, failures: Any, **more: Any) -> Any:
        root = _declared(tmp_path / name, commands=["python -m pytest", "npm test"],
                         test_file_commands=["python -m pytest", "cd web && npm test --"],
                         test_file_failures=failures, **more)
        return trace.test_file_failures(root, "tests/test_a.py")

    got = read("codes", {"python -m pytest": {"exit_codes": [1]}})
    assert got is not None and tuple(got.exit_codes) == (1,) and got.pattern is None
    web = _declared(tmp_path / "web", commands=["npm test"], test_file_commands=["cd web && npm test --"],
                    test_file_failures={"cd web && npm test --": {"exit_codes": [1], "pattern": "Tests: +[1-9][0-9]* failed"}})
    got = trace.test_file_failures(web, "web/src/a.test.js")
    assert got is not None and tuple(got.exit_codes) == (1,) and got.pattern == "Tests: +[1-9][0-9]* failed"
    only = read("pattern", {"python -m pytest": {"pattern": "FAILED"}})
    assert only is not None and tuple(only.exit_codes) == () and only.pattern == "FAILED"
    assert read("badre", {"python -m pytest": {"pattern": "("}}) is None
    assert read("neither", {"python -m pytest": {}}) is None
    assert read("unlisted", {"make one": {"exit_codes": [1]}}) is None
    assert read("nokey", None) is None
    assert read("nolist", {"python -m pytest": "1"}) is None
    dropped = read("dropped", {"python -m pytest": {"exit_codes": [0, "1", True, 2]}})
    assert dropped is not None and tuple(dropped.exit_codes) == (2,)
    assert read("allbad", {"python -m pytest": {"exit_codes": [0, "1", True]}}) is None
    assert trace.test_file_failures(tmp_path / "none", "tests/test_a.py") is None
    (tmp_path / "broken").mkdir()
    (tmp_path / "broken" / "tempergraph.commands.json").write_text("{")
    assert trace.test_file_failures(tmp_path / "broken", "tests/test_a.py") is None


def test_rcm_ac16_a_listed_command_declares_how_failing_names_are_read(tmp_path: Path) -> None:
    # RCM-AC16, AC 4 of the task
    def read(name: str, failures: Any, command: str = "python -m pytest tests/test_a.py") -> Any:
        root = _declared(tmp_path / name, commands=["python -m pytest"], test_file_commands=["python -m pytest"],
                         test_file_failures=failures)
        return root, trace.names_pattern(root, command)

    root, got = read("ok", {"python -m pytest": {"names": r"FAILED (\S+)", "exit_codes": [1]}})
    assert got is not None and got.findall("FAILED a::b\nFAILED c::d") == ["a::b", "c::d"]
    assert trace.names_pattern(root, "python   -m pytest   tests/test_a.py") is not None
    assert trace.names_pattern(root, "npm test") is None
    only_root, only = read("only", {"python -m pytest": {"names": r"^FAILED (\S+)"}})
    assert only is not None
    # the example of RCM-B16: a line anchor matches at each line of the whole output, not only at its start
    out = tmp_path / "anchored.txt"
    out.write_text("== short summary ==\nFAILED a::b - boom\nFAILED c::d\n")
    assert trace.failing_names(SimpleNamespace(output_path=str(out), tail=""), only) == ["a::b", "c::d"]
    assert trace.test_file_failures(only_root, "tests/test_a.py") is None  # RCM-B15: `names` alone declares no ending
    _, unlisted = read("unlisted", {"make one": {"names": r"(\S+)"}}, command="make one tests/test_a.py")
    assert unlisted is None
    assert trace.names_pattern(tmp_path / "none", "python -m pytest") is None


def test_rcm_ac17_an_invalid_names_declaration_declares_nothing(tmp_path: Path) -> None:
    # RCM-AC17
    for i, bad in enumerate([7, "", "(", r"FAILED \S+", r"(a)(b)", None, ["(x)"]]):
        root = _declared(tmp_path / f"bad{i}", commands=["python -m pytest"], test_file_commands=["python -m pytest"],
                         test_file_failures={"python -m pytest": {"names": bad, "exit_codes": [1], "pattern": "FAILED"}})
        assert trace.names_pattern(root, "python -m pytest tests/t.py") is None
        got = trace.test_file_failures(root, "tests/t.py")
        assert got is not None and tuple(got.exit_codes) == (1,) and got.pattern == "FAILED"

    out = tmp_path / "out.txt"
    out.write_text("FAILED a::x \nFAILED \nFAILED b::y\nFAILED a::x\nok\n")
    pattern = re.compile(r"^FAILED (.*)$", re.M)
    run = SimpleNamespace(output_path=str(out), tail="FAILED tail::only")
    assert trace.failing_names(run, pattern) == ["a::x", "b::y"]
    for gone in (SimpleNamespace(output_path=None, tail="FAILED t::1"),
                 SimpleNamespace(output_path=str(tmp_path / "missing"), tail="FAILED t::1")):
        assert trace.failing_names(gone, pattern) == []


def test_rcm_ac16_the_first_listed_command_that_is_a_prefix_gives_the_entry(tmp_path: Path) -> None:
    # RCM-AC16: the order of `test_file_commands` decides, not the order of the `test_file_failures` keys
    root = _declared(tmp_path, commands=["python -m pytest"],
                     test_file_commands=["python -m pytest -n 0", "python -m pytest"],
                     test_file_failures={"python -m pytest": {"names": r"SHORT (\S+)"},
                                         "python -m pytest -n 0": {"names": r"SERIAL (\S+)"}})
    got = trace.names_pattern(root, "python -m pytest -n 0 tests/test_a.py")
    assert got is not None and got.findall("SHORT a\nSERIAL b") == ["b"]


def test_rcm_ac19_failing_tests_are_run_by_name_with_the_declared_form(tmp_path: Path) -> None:
    # RCM-AC19
    def entry(run_named: str) -> dict[str, Any]:
        return {"names": r"^FAILED (\S+)", "exit_codes": [1], "run_named": run_named}

    py = _declared(tmp_path / "py", commands=["python -m pytest"], test_file_commands=["python -m pytest"],
                   test_file_failures={"python -m pytest": entry("{command} -n 0 {names}")})
    (py / "tests").mkdir()
    got = trace.run_named(py, "python -m pytest tests", ["tests/test_a.py::test_x"])
    assert got == "python -m pytest -n 0 tests/test_a.py::test_x"
    web = _declared(tmp_path / "web", commands=["npm test"], test_file_commands=["cd web && npm test --"],
                    test_file_failures={"cd web && npm test --": entry("{command} {names}")})
    (web / "web").mkdir()
    (web / "web" / "a.test.js").write_text("")
    assert trace.run_named(web, "cd web && npm test -- a.test.js", ["a"]) == "cd web && npm test -- a"
    assert trace.run_named(web, "cd web && npm test --", ["a", "b"]) == "cd web && npm test -- a b"


@pytest.mark.parametrize("command, listed, declared, run_named, name, by_name", [
    ("python -m pytest tests", "python -m pytest", "python -m pytest", "{command} -n 0 {names}",
     "tests/test_a.py::test_x", "python -m pytest -n 0 tests/test_a.py::test_x"),
    ("cd web && npm test --", "cd web && npm test --", "npm test", "{command} {names}", "a", "cd web && npm test -- a"),
], ids=["root", "folder"])
def test_rcm_ac19_the_code_check_runs_a_failing_test_by_name(tmp_path: Path, command: str, listed: str, declared: str,
                                                             run_named: str, name: str, by_name: str) -> None:
    # RCM-AC19: what the code check asks to run, with scripted runs
    scripted = importlib.import_module("test_failing_test_no_time")
    (tmp_path / "web").mkdir()
    (tmp_path / "tests").mkdir()
    stand = scripted._Stand(tmp_path, None)
    _declared(tmp_path, commands=[declared], test_file_commands=[listed],
              test_file_failures={listed: {"names": r"^FAILED (\S+)", "exit_codes": [1], "run_named": run_named}})
    ctx = scripted._Ctx(unit="code", workdir=tmp_path, request={}, artifacts={}, git=GitFacts(base="0" * 40),
                        allow=SPEC.allow_commands, values={}, out_dir=tmp_path / "out",
                        deadline_at=time.monotonic() + 120, preview=False)
    ctx.script = {(command, False): stand.run([name]), (by_name, False): stand.run([], 0)}
    ctx.asked = []
    checks._run_commands(ctx, SimpleNamespace(commands=[command], specs=[], rows=[]), "ts-code-verify", compare=True)
    assert [asked for asked, _, _ in ctx.asked] == [command, by_name]


def test_rcm_ac20_a_named_run_that_cannot_be_used_declares_none(tmp_path: Path) -> None:
    # RCM-AC20
    good = {"names": r"^FAILED (\S+)", "exit_codes": [1], "run_named": "{command} {names}"}
    unusable: list[dict[str, Any]] = [
        {**good, "run_named": bad}
        for bad in (7, "{command}", "{command} {names} {names}", "{command} --only={names}", "make one {names}")
    ]
    unusable.append({k: v for k, v in good.items() if k != "names"})
    unusable.append({k: v for k, v in good.items() if k != "exit_codes"})
    for i, entry in enumerate(unusable):
        root = _declared(tmp_path / f"u{i}", commands=["python -m pytest"], test_file_commands=["python -m pytest"],
                         test_file_failures={"python -m pytest": entry})
        assert trace.run_named(root, "python -m pytest", ["a"]) is None, entry
        assert (trace.names_pattern(root, "python -m pytest") is None) == ("names" not in entry), entry
        end = trace.declared_end(root, "python -m pytest")
        if "exit_codes" in entry:
            assert end is not None and tuple(end.exit_codes) == (1,), entry
        else:
            assert end is None, entry


def test_rcm_ac22_a_command_with_further_words_is_not_run_by_name(tmp_path: Path) -> None:
    # RCM-AC22
    entry = {"names": r"^FAILED (\S+)", "exit_codes": [1], "run_named": "{command} {names}"}
    py = _declared(tmp_path / "py", commands=["python -m pytest"], test_file_commands=["python -m pytest"],
                   test_file_failures={"python -m pytest": entry})
    (py / "tests").mkdir()
    (py / "tests" / "test_a.py").write_text("")
    assert trace.run_named(py, "python -m pytest -W error tests", ["a"]) is None
    got = trace.run_named(py, "python -m pytest tests tests/test_a.py::test_x", ["a"])
    assert got == "python -m pytest a"
    web = _declared(tmp_path / "web", commands=["npm test"], test_file_commands=["cd web && npm test --"],
                    test_file_failures={"cd web && npm test --": entry})
    (web / "tests").mkdir()  # at the root only, not in the folder the command runs in
    assert trace.run_named(web, "cd web && npm test -- tests", ["a"]) is None
    listed = _declared(tmp_path / "listed", commands=["python -m pytest"],
                       test_file_commands=["python -m pytest -W error", "python -m pytest"],
                       test_file_failures={"python -m pytest -W error": entry, "python -m pytest": entry})
    (listed / "tests").mkdir()
    got = trace.run_named(listed, "python -m pytest -W error tests", ["a"])
    assert got == "python -m pytest -W error a"


def test_rcm_ac21_run_first_commands_are_read_with_their_folders(tmp_path: Path) -> None:
    # RCM-AC21
    root = _declared(tmp_path / "a", commands=["npm run lint", "python -m pytest"],
                     run_first=["cd web && npm run lint", "python -m pytest tests/test_form.py", "make check", 7])
    assert [tuple(x) for x in trace.run_first(root)] == [
        ("cd web && npm run lint", "web"), ("python -m pytest tests/test_form.py", "")]
    text = _declared(tmp_path / "b", commands=["npm run lint"], run_first="npm run lint")
    assert trace.run_first(text) == []
    assert trace.run_first(tmp_path / "none") == []


def test_vcg_ac15_a_long_command_is_one_that_starts_with_a_long_commands_entry(tmp_path: Path) -> None:
    # VCG-AC15
    root = _declared(tmp_path / "a", commands=["python -m pytest"], long_commands=["python -m pytest"])
    assert trace.is_long(root, "python -m pytest")
    assert trace.is_long(root, "cd plugins/x && python -m pytest -q")
    assert not trace.is_long(root, "python -m pytester")
    assert not trace.is_long(root, "ruff check")
    assert not trace.is_long(_declared(tmp_path / "b", commands=["python -m pytest"]), "python -m pytest")


def test_rcm_ac13_test_helpers_choose_a_file_and_ignore_entries_that_are_no_path(tmp_path: Path) -> None:
    # RCM-AC13
    root = _declared(tmp_path / "h", test_helpers=["conftest.py", "fixtures"])
    helpers = trace.test_helpers(root)
    assert helpers == ["conftest.py", "fixtures"]
    assert trace.is_helper(helpers, "conftest.py") and trace.is_helper(helpers, "fixtures/data.json")
    assert not trace.is_helper(helpers, "src/util.py")
    bad = _declared(tmp_path / "bad", test_helpers=["/etc/hosts", "../x", 7, "conftest.py"])
    assert trace.test_helpers(bad) == ["conftest.py"]
    assert trace.test_helpers(tmp_path / "none") == []


def test_rcm_ac14_python_path_is_a_list_or_not_declared(tmp_path: Path) -> None:
    # RCM-AC14
    assert trace.python_path(_declared(tmp_path / "a", python_path=["lib"])) == ["lib"]
    assert trace.python_path(_declared(tmp_path / "b", python_path=[])) == []
    assert trace.python_path(_declared(tmp_path / "c", python_path="lib")) is None
    assert trace.python_path(_declared(tmp_path / "d")) is None
    assert trace.python_path(tmp_path / "none") is None


def _python_path_run(tmp_path: Path, declared: dict[str, Any]) -> tuple[dict[str, Any] | None, Any]:
    """The code gate on a repository whose folder `lib` reads `base` at the base commit and `head` in the workspace:
    what the base run of the proving test file saw (None when it wrote nothing), and the gate's result."""
    import sys

    here = str(ROOT / "tests")
    if here not in sys.path:
        sys.path.insert(0, here)
    files = importlib.import_module("test_proving_base_files")
    out = tmp_path / "seen.json"
    test = ("import json\nimport os\nimport pathlib\n\n\ndef test_p():  # AC 1\n    try:\n        import mod\n"
            "        value = mod.VALUE\n    except ImportError:\n        value = None\n"
            f"    pathlib.Path({str(out)!r}).write_text(json.dumps({{'v': value, 'pp': os.environ.get('PYTHONPATH', '')}}))\n")
    f = "tests/test_p.py"
    root, base = files.build(tmp_path, base={"lib/mod.py": "VALUE = 'base'\n"},
                             head={f: test, "lib/mod.py": "VALUE = 'head'\n"},
                             rows=[("1.1", "test", f, "AC 1", ""), ("1.2", "code", "lib/mod.py", "", "")],
                             proof=[("AC 1", f, f"pytest {f}")], declared=declared)
    res, _ = files.gate(root, base)
    return (json.loads(out.read_text()) if out.exists() else None), res


def test_rcm_ac14_a_base_run_puts_the_declared_folders_of_the_base_first(tmp_path: Path) -> None:
    # RCM-AC14, AC 3
    seen, _ = _python_path_run(tmp_path / "a", {"python_path": ["lib"]})
    assert seen is not None and seen["v"] == "base" and "lib" in seen["pp"]
    seen, _ = _python_path_run(tmp_path / "b", {"python_path": []})
    assert seen is not None and seen["v"] is None and "lib" not in seen["pp"]
    seen, res = _python_path_run(tmp_path / "c", {"python_path": "lib"})  # no list: none declared
    assert seen is not None and seen["v"] is None
    assert "may have used the changed source" in res.evidence


def test_rcm_ac14_a_folder_the_base_commit_lacks_starts_no_process(tmp_path: Path) -> None:
    # RCM-AC14, AC 3
    seen, res = _python_path_run(tmp_path, {"python_path": ["missing"]})
    assert seen is None
    line = next(ln for ln in res.evidence.splitlines() if "tests/test_p.py" in ln and "at the base" in ln)
    assert "not run" in line and "not verified" in line
