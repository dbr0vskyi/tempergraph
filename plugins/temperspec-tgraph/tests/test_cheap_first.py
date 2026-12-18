"""The code gate decides the criteria that need no verification command before it starts one (VCG-B6 to VCG-B12).
The file builds its own scratch repository, so it passes alone."""

from __future__ import annotations

import importlib
import json
import subprocess
import time
from pathlib import Path
from typing import Any

from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, git_facts, run_check
from tempergraph.run.commands import CommandRun

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
checks = importlib.import_module("tgwf_temperspec.checks")
DONE = ROOT / "evals" / "checks" / "code" / "must-pass" / "1-done"
OWNER = {key: unit for unit in SPEC.order for key in (SPEC.units[unit].step.produces if SPEC.units[unit].step else {})}
GATE = SPEC.units["code"].gate
RULES = ".claude/rules/temperspec"
OK_COMMAND = "git --version"
FAILING = "git show HEAD:gone.txt"  # exit 128 at the gate and 0 at the base: the change made it fail
TEST_1, CODE_1 = "tests/test_config.py", "src/tool/config.py"
NAMED_FIXED = "| AC 2 | done | `tests/test_config.py::test_missing_config_exits_with_code_2` |"
NAMED_BROKEN = "| AC 2 | done | `tests/test_config.py::test_that_does_not_exist` |"
NEEDS_NO_COMMAND = ("ts-code-rows", "ts-code-changed", "ts-code-named", "ts-code-order", "ts-code-lane",
                    "ts-code-ruleread", "ts-code-commit", "ts-code-leads")
NOT_DECIDED = ("ts-code-proof", "ts-code-without", "ts-code-covered")


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=cwd,
                          capture_output=True, text=True, check=True).stdout


def _read(name: str) -> str:
    return (ROOT / "rules" / name).read_text(encoding="utf-8") if (ROOT / "rules" / name).is_file() else "# rule\n"


def _repo(root: Path, command: str = OK_COMMAND, *, named: bool = True, changed: bool = True, rules: bool = False,
          dirty: bool = False, edit: dict[str, str] | None = None) -> tuple[Path, str]:
    """A repository whose head is the finished plan of the `1-done` fixture whose verification command is `command`.
    `named` False leaves the report naming a test that does not exist, `changed` False marks a row of a file the run
    did not change, `rules` puts the rule files in the workspace, `dirty` leaves a file uncommitted."""
    root.mkdir(parents=True)
    _git(root, "init", "-q", "-b", "main")
    (root / "README.md").write_text("base readme\n")
    (root / "gone.txt").write_text("held by the base commit\n")
    (root / "tempergraph.commands.json").write_text(json.dumps({"schema_version": 1, "commands": ["pytest"]}))
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "base")
    base = _git(root, "rev-parse", "HEAD").strip()
    texts = {"`git --version`": f"`{command}`"}
    if not named:
        texts[NAMED_FIXED] = NAMED_BROKEN
    if not changed:
        texts["| 4.1 | docs | R1 | `README.md`"] = "| 4.1 | docs | R1 | `docs/never-written.md`"
    texts.update(edit or {})
    for f in sorted(p for p in DONE.rglob("*") if p.is_file()):
        target = root / f.relative_to(DONE)
        target.parent.mkdir(parents=True, exist_ok=True)
        text = f.read_text()
        for old, new in texts.items():
            text = text.replace(old, new)
        target.write_text(text)
    if rules:
        for name in checks._rule_names("code"):
            (root / RULES).mkdir(parents=True, exist_ok=True)
            (root / RULES / name).write_text(_read(name))
    _git(root, "rm", "-q", "gone.txt")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "the code step")
    if dirty:
        (root / "stray.txt").write_text("not committed\n")
    return root, base


def _call(capability: str, target: str) -> dict[str, Any]:
    return {"name": capability, "capability": capability, "target": target, "ok": True}


def _ctx(root: Path, base: str, *, script: dict[tuple[str, bool], CommandRun] | None = None, store: Path | None = None,
         session: list[dict[str, Any]] | None = None, preview: bool = False) -> Any:
    artifacts: dict[str, dict[str, str]] = {}
    for f in sorted(p for p in DONE.rglob("*") if p.is_file()):
        if f.stem in OWNER:
            artifacts.setdefault(OWNER[f.stem], {})[f.stem] = f.relative_to(DONE).as_posix()
    started: list[tuple[str, bool]] = []
    answers = script or {}

    class Ctx(CheckContext):
        def run(self, cmd: str, **kw: Any) -> Any:  # type: ignore[override]
            at_base = bool(kw.get("at_base"))
            text = cmd if isinstance(cmd, str) else " ".join(getattr(cmd, "argv", ()))
            if not text.startswith(("git diff", "git log", "git status")):  # the check's own reads
                started.append((text, at_base))
            got = answers.get((text, at_base))
            if got is None:
                return super().run(cmd, **kw)
            self.runs.append(got)
            return got

    ctx = Ctx(unit="code", workdir=root, request={}, artifacts=artifacts, git=git_facts(root, base),
              allow=SPEC.allow_commands, values={"triage": {"route": "plan"}}, out_dir=root.parent / f"{root.name}.out",
              deadline_at=time.monotonic() + 120, reuse_store=store, preview=preview,
              session=None if session is None else tuple(session),
              visit_session=None if session is None else tuple(session))
    ctx.started = started  # type: ignore[attr-defined]
    return ctx


def _check(ctx: Any) -> Any:
    return run_check(GATE, ctx)[0]


def _failing(res: Any) -> list[str]:
    return [str(f.criterion) for f in res.findings if f.status == "fail"]


def _finding(res: Any, criterion: str) -> Any:
    return next(f for f in res.findings if f.criterion == criterion)


def _plan_starts(ctx: Any) -> list[tuple[str, bool]]:
    return list(ctx.started)


GOOD_SESSION = [_call("write", TEST_1), _call("edit", CODE_1)]
# every rule file the code step names, opened with the read tool
READ_RULES = [_call("read", f"{RULES}/{n}") for n in checks._rule_names("code")]


def _fixture(tmp: Path, case: str) -> tuple[Any, dict[str, Any]]:
    """A fixture whose only failing criterion is `case`, with a context that records each start."""
    session: list[dict[str, Any]] | None = None
    if case == "ts-code-named":
        root, base = _repo(tmp, named=False)
    elif case == "ts-code-commit":
        root, base = _repo(tmp, dirty=True)
    elif case == "ts-code-ruleread":
        root, base = _repo(tmp, rules=True)
        session = list(GOOD_SESSION)  # a record, and no rule file opened
    elif case == "ts-code-order":
        root, base = _repo(tmp, rules=True)
        session = [*READ_RULES, _call("edit", CODE_1), _call("write", TEST_1)]
    else:
        raise AssertionError(case)
    return _ctx(root, base, session=session), {"root": root, "base": base}


def test_a_failing_criterion_that_needs_no_command_starts_no_command_vcg_ac6_vcg_ac10_vcg_ac11_vcg_ac13(
        tmp_path: Path) -> None:
    # VCG-AC6, VCG-AC10, VCG-AC11, VCG-AC13, AC 1, AC 4, AC 5: each criterion in a fixture of its own
    for case in ("ts-code-named", "ts-code-order", "ts-code-ruleread", "ts-code-commit"):
        ctx, _ = _fixture(tmp_path / case, case)
        res = _check(ctx)
        assert res.result == "FAIL" and _plan_starts(ctx) == [], (case, _plan_starts(ctx), res.evidence)
        assert set(_failing(res)) == {case}, (case, res.evidence)  # a rule file each is a finding of its own
        assert f"`{OK_COMMAND}`: not run" in res.evidence
        line = next(ln for ln in res.evidence.splitlines() if "not started" in ln)
        assert case in line, line
        verify = _finding(res, "ts-code-verify")
        assert verify.status == "maybe" and "not run on this attempt" in verify.message, verify
        for crit in NOT_DECIDED:
            assert _finding(res, crit).status == "n_a", crit
        assert not [k for k in res.facts if k.startswith("verified-")], res.facts
        assert "Base proof:" not in res.evidence and "matrix built" not in res.evidence


def test_two_failing_criteria_are_listed_together_vcg_ac6(tmp_path: Path) -> None:
    # VCG-AC6, VCG-AC10: ts-code-named and ts-code-commit failing together
    root, base = _repo(tmp_path / "repo", named=False, dirty=True)
    ctx = _ctx(root, base)
    res = _check(ctx)
    assert _plan_starts(ctx) == [] and sorted(_failing(res)) == ["ts-code-commit", "ts-code-named"]
    line = next(ln for ln in res.evidence.splitlines() if "not started" in ln)
    assert "ts-code-named" in line and "ts-code-commit" in line


def test_the_declared_set_is_decided_before_the_commands_ac_2() -> None:
    # AC 2, VCG-AC6: the list the check decides first, and the three it leaves after the commands
    declared = tuple(checks.NEEDS_NO_COMMAND)
    assert sorted(declared) == sorted(NEEDS_NO_COMMAND)
    assert not set(NOT_DECIDED) & set(declared)


def test_the_next_attempt_starts_the_commands_and_fails_or_passes_on_them_vcg_ac12_vcg_ac13(tmp_path: Path) -> None:
    # VCG-AC12, VCG-AC13, AC 5: the first attempt fails ts-code-named, the second passes every criterion
    first = _ctx(*_repo(tmp_path / "a", FAILING, named=False))
    res = _check(first)
    assert "ts-code-named" in _failing(res) and _plan_starts(first) == []
    second = _ctx(*_repo(tmp_path / "b", FAILING))
    res = _check(second)
    assert _plan_starts(second).count((FAILING, False)) == 1
    assert _failing(res) == ["ts-code-verify"] and _finding(res, "ts-code-verify").status == "fail"
    third = _ctx(*_repo(tmp_path / "c", OK_COMMAND))
    res = _check(third)
    assert _plan_starts(third) == [(OK_COMMAND, False)]
    assert _finding(res, "ts-code-verify").status == "pass" and _failing(res) == []
    assert "verified-digest" in res.facts  # the list of the commands that passed is recorded


def test_with_the_criteria_passing_the_commands_start_as_before_vcg_ac8(tmp_path: Path) -> None:
    # VCG-AC8, AC 3: one start for a command, none for a command answered from a stored run of the same tree
    # the only open finding is a lead of ts-code-leads: the test replaces `load`, which the change defines
    lead = {"def test_missing_config_exits_with_code_2():  # AC 2\n    assert True":
            "def test_missing_config_exits_with_code_2():  # AC 2\n"
            "    with mock.patch(\"tool.config.load\"):\n        assert True"}
    root, base = _repo(tmp_path / "repo", OK_COMMAND, edit=lead)
    store = tmp_path / "store" / "command_runs.jsonl"
    one = _ctx(root, base, store=store)
    res = _check(one)
    assert _finding(res, "ts-code-leads").status == "maybe", res.evidence
    assert _plan_starts(one) == [(OK_COMMAND, False)] and _finding(res, "ts-code-verify").status == "pass"
    assert _failing(res) == []
    again = _ctx(root, base, store=store)
    res = _check(again)
    assert f"`{OK_COMMAND}`: reused" in res.evidence and _finding(res, "ts-code-leads").status == "maybe"
    failing_root, failing_base = _repo(tmp_path / "bad", FAILING, edit=lead)
    bad = _ctx(failing_root, failing_base)
    res = _check(bad)
    assert _finding(res, "ts-code-leads").status == "maybe"
    assert _plan_starts(bad).count((FAILING, False)) == 1
    assert _finding(res, "ts-code-verify").status == "fail" and "not run on this attempt" not in res.evidence


def test_the_preview_decides_in_the_same_order_vcg_ac7(tmp_path: Path) -> None:
    # VCG-AC7, AC 6: a failing ts-code-changed starts nothing in the preview; the engine's own leaving to the gate stays
    root, base = _repo(tmp_path / "a", changed=False)
    ctx = _ctx(root, base, preview=True)
    res = _check(ctx)
    assert _plan_starts(ctx) == [] and "ts-code-changed" in _failing(res)
    assert f"`{OK_COMMAND}`: not run" in res.evidence
    root, base = _repo(tmp_path / "b")
    left = CommandRun(argv=tuple(OK_COMMAND.split()), exit_code=None, finished=False, at_base=False, duration_s=0.0,
                      not_started=True, left_to_gate=True)
    ctx = _ctx(root, base, preview=True, script={(OK_COMMAND, False): left})
    res = _check(ctx)
    assert f"`{OK_COMMAND}`: not run" in res.evidence and "not started" not in res.evidence
    verify = _finding(res, "ts-code-verify")
    assert verify.status == "maybe" and "left this command to the gate" in verify.message


def test_a_statement_that_a_command_need_not_run_keeps_nothing_from_starting_vcg_ac14(tmp_path: Path) -> None:
    # VCG-AC14, AC 8: the report and the plan say it, and the command starts when the criteria pass
    said = {"- `git --version`: exited 0": "- `git --version`: need not run, skipped",
            "The phase's change | ✓ 2026-11-21 |\n\n### Phase 2": "The phase's change; need not run | ✓ 2026-11-21 |\n\n### Phase 2"}
    ctx = _ctx(*_repo(tmp_path / "a", edit=said))
    _check(ctx)
    assert _plan_starts(ctx) == [(OK_COMMAND, False)]
    ctx = _ctx(*_repo(tmp_path / "b", named=False, edit=said))
    res = _check(ctx)
    assert _plan_starts(ctx) == [] and "ts-code-named" in _failing(res)
    # a plan that lists no command, or one the repository does not allow, still fails the verification criterion
    for work, listed in (("c", {"- `git --version`\n\n| Criterion": "\n| Criterion"}), ("d", {})):
        command = "curl http://example.invalid" if work == "d" else OK_COMMAND
        ctx = _ctx(*_repo(tmp_path / work, command, named=False, edit=listed))
        res = _check(ctx)
        assert _plan_starts(ctx) == [] and "ts-code-verify" in _failing(res), work
        assert "not started" not in res.evidence, work
        if work == "d":
            assert f"`{command}`: not run" in res.evidence
