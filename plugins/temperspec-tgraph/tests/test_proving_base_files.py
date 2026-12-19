"""Fixture runs of the code gate on a scratch repository with a base commit: which files of the change the base run of
a proving test file lays over the base, and which command it runs (PTB-B1 to PTB-B3). The scaffold is shared with
the other `test_proving_base_*.py` files. The file builds its own repository, so it passes alone."""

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
CRITERION = "ts-code-without"
VERIFY = "git --version"
MARK = "✓ 2026-11-21"


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=cwd,
                          capture_output=True, text=True, check=True).stdout.strip()


def write(root: Path, rel: str, text: str) -> None:
    (root / rel).parent.mkdir(parents=True, exist_ok=True)
    (root / rel).write_text(text, encoding="utf-8")


def commit(root: Path, message: str) -> None:
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", message)


def plan_text(rows: list[tuple[str, str, str, str, str]], proof: list[tuple[str, str, str]]) -> str:
    """A finished plan: `rows` are (id, kind, file, proves, guard); `proof` are (criterion, test file, command)."""
    table = "".join(f"| {i} | {k} | R1 | `{f}` | {p} | the change | {MARK} | {g} |\n" for i, k, f, p, g in rows)
    cells = "".join(f"| {c} | `{t}` | `{cmd}` |\n" for c, t, cmd in proof)
    return ("---\ntask: STANDIN-1\ncomplexity: complex\nstatus: completed\nspecs: []\n---\n\n# Plan: a change\n\n"
            "## 0. Hand-off\n\n- Triage note: `triage_note.md`\n- Why this design: the change is small.\n\n"
            "## 1. Requirements\n\n| Req | Criteria | Statement | Spec ids |\n|---|---|---|---|\n"
            "| R1 | AC 1, AC 2 | The change is made | |\n\n## 2. Phases\n\n### Phase 1: The change\n\n"
            "Goal: the change is made.\nWeight: light\n\n"
            "| Row | Kind | Req | File | Proves | Change | Completed | Guard |\n|---|---|---|---|---|---|---|---|\n"
            f"{table}\n## 3. Verification\n\n- `{VERIFY}`\n\n| Criterion | Test | Command |\n|---|---|---|\n{cells}\n"
            "## 4. Docs to update\n\n- None\n")


def build(tmp_path: Path, *, base: dict[str, str], head: dict[str, str | None], rows: list[tuple[str, str, str, str, str]],
          proof: list[tuple[str, str, str]], declared: dict[str, Any] | None = None) -> tuple[Path, str]:
    """A repository whose base commit holds `base` and a commands file made of `declared`, and whose head commit
    writes `head` (a `None` value deletes the file), the plan, the report and the files of the `1-done` fixture."""
    root = tmp_path / "repo"
    root.mkdir(parents=True)
    git(root, "init", "-q", "-b", "main")
    write(root, ".gitignore", "__pycache__/\n.pytest_cache/\n.tempergraph/\n")
    write(root, "tempergraph.commands.json", json.dumps({"schema_version": 1, "commands": ["pytest", VERIFY],
                                                          **(declared or {})}))
    for rel, text in base.items():
        write(root, rel, text)
    commit(root, "base")
    sha = git(root, "rev-parse", "HEAD")
    for f in sorted(p for p in DONE.rglob("*") if p.is_file() and p.name != "phases.md"):
        write(root, f.relative_to(DONE).as_posix(), f.read_text(encoding="utf-8"))
    for rel, text in head.items():
        if text is None:
            git(root, "rm", "-q", rel)
        else:
            write(root, rel, text)
    write(root, "phases.md", plan_text(rows, proof))
    commit(root, "the code step")
    return root, sha


class Ctx(CheckContext):
    """A check context that records each call at the base and answers a scripted one: `script` maps the command
    to a run, a list of runs (one for each call) or a function of the keyword arguments."""

    base_calls: list[tuple[str, dict[str, Any]]]
    script: dict[str, Any]

    def run(self, cmd: str, **kw: Any) -> Any:  # type: ignore[override]
        if not kw.get("at_base"):
            return super().run(cmd, **kw)
        self.base_calls.append((cmd, kw))
        got = self.script.get(cmd)
        if got is None:
            return super().run(cmd, **kw)
        got = got(kw) if callable(got) else got
        self.runs.append(got)
        return got


def context(root: Path, base: str | None, *, script: dict[str, Any] | None = None, store: Path | None = None,
            unit: str = "code") -> Ctx:
    artifacts: dict[str, dict[str, str]] = {}
    for f in sorted(p for p in DONE.rglob("*") if p.is_file()):
        if f.stem in OWNER:
            artifacts.setdefault(OWNER[f.stem], {})[f.stem] = f.relative_to(DONE).as_posix()
    artifacts[OWNER["phases"]]["phases"] = "phases.md"
    ctx = Ctx(unit=unit, workdir=root, request={"task_id": "STANDIN-1"}, artifacts=artifacts,
              git=git_facts(root, base) if base else None, allow=SPEC.allow_commands,
              values={"triage": {"route": "plan"}}, out_dir=root.parent / f"{root.name}.out",
              deadline_at=time.monotonic() + 120, reuse_store=store)
    ctx.base_calls, ctx.script = [], script or {}
    return ctx


def gate(root: Path, base: str | None, **kw: Any) -> tuple[Any, Ctx]:
    ctx = context(root, base, **kw)
    res, _ = run_check(GATE, ctx)
    return res, ctx


def without(res: Any) -> list[Any]:
    return [f for f in res.findings if f.criterion == CRITERION]


def scripted(exit_code: int | None, *, tail: str = "", **kw: Any) -> CommandRun:
    ok = exit_code is not None and not kw
    return CommandRun(argv=("pytest",), exit_code=exit_code, finished=ok, at_base=True, duration_s=0.1, tail=tail, **kw)


# -- PTB-B1: the checkout of the base run -----------------------------------------------------------------------

TEST_A = "tests/test_a.py"
FIXTURE_TEST = "tests/test_config.py"  # the scaffold's own file of the `1-done` fixture: part of every change
WATCH = [TEST_A, "fixtures/data.json", "src/util.py", "docs/guide.md", "src/added.py", "tests/tmp_check.py"]


def _spy(out: Path) -> str:
    return ("import json\nimport pathlib\n\nROOT = pathlib.Path(__file__).resolve().parents[1]\n\n\n"
            "def test_a():  # AC 1\n"
            f"    seen = {{p: (ROOT / p).read_text() if (ROOT / p).exists() else None for p in {WATCH!r}}}\n"
            f"    pathlib.Path({str(out)!r}).write_text(json.dumps(seen))\n")


def test_ptb_ac1_the_base_run_holds_the_test_side_files_and_the_base_of_every_other_file(tmp_path: Path) -> None:
    # PTB-AC1, AC 1
    out = tmp_path / "seen.json"
    root, base = build(
        tmp_path, base={"src/util.py": "VALUE = 'base'\n", "docs/guide.md": "base guide\n"},
        head={TEST_A: _spy(out), "fixtures/data.json": "head data\n", "src/util.py": "VALUE = 'head'\n",
              "src/added.py": "NEW = 1\n", "docs/guide.md": "head guide\n"},
        rows=[("1.1", "test", TEST_A, "AC 1", ""), ("1.2", "code", "src/util.py", "", "")],
        proof=[("AC 1", TEST_A, f"pytest {TEST_A}")],
        declared={"test_helpers": ["fixtures"], "python_path": ["src"]})
    write(root, "tests/tmp_check.py", "X = 1\n")  # a test-side file that the run added and deleted again
    commit(root, "a helper")
    git(root, "rm", "-q", "tests/tmp_check.py")
    commit(root, "no helper")
    res, ctx = gate(root, base)
    assert len(ctx.base_calls) == 1, res.evidence
    cmd, kw = ctx.base_calls[0]
    assert cmd == f"pytest {TEST_A}" and kw["overlay"] == ["fixtures/data.json", TEST_A, FIXTURE_TEST]
    assert json.loads(out.read_text()) == {TEST_A: _spy(out), "fixtures/data.json": "head data\n",
                                           "src/util.py": "VALUE = 'base'\n", "docs/guide.md": "base guide\n",
                                           "src/added.py": None, "tests/tmp_check.py": None}
    assert not [f for f in without(res) if f.status == "maybe"], res.evidence  # no refusal for the deleted file


# -- PTB-B2: which files are test-side --------------------------------------------------------------------------


def test_ptb_ac2_the_files_laid_are_test_files_and_declared_helpers_only(tmp_path: Path) -> None:
    # PTB-AC2, AC 1
    head = {TEST_A: "def test_a():  # AC 1\n    assert True\n", "tests/helpers.py": "H = 1\n", "src/util.py": "U = 1\n",
            "web/src/a.test.js": "test('a', () => {})\n", "web/src/a.js": "export const a = 1\n",
            "kit/data/x.json": "{}\n"}
    root, base = build(tmp_path, base={"README.md": "base\n"}, head=head,
                       rows=[("1.1", "test", TEST_A, "AC 1", ""), ("1.2", "code", "src/util.py", "", "")],
                       proof=[("AC 1", TEST_A, f"pytest {TEST_A}")], declared={"test_helpers": ["kit/data"]})
    _, ctx = gate(root, base, script={f"pytest {TEST_A}": scripted(1)})
    (_, kw), = ctx.base_calls
    assert kw["overlay"] == ["kit/data/x.json", "tests/helpers.py", TEST_A, FIXTURE_TEST, "web/src/a.test.js"]


# -- PTB-B3: the command of a proving test file -----------------------------------------------------------------

JS = "web/src/a.test.js"


def _command_of(tmp_path: Path, file: str, proof_command: str, declared: dict[str, Any]) -> list[str]:
    root, base = build(tmp_path, base={"README.md": "base\n"}, head={file: "// AC 1\n", "src/util.py": "U = 1\n"},
                       rows=[("1.1", "test", file, "AC 1", ""), ("1.2", "code", "src/util.py", "", "")],
                       proof=[("AC 1", file, proof_command)], declared=declared)
    _, ctx = gate(root, base, script={c: scripted(1) for c in (proof_command, f"pytest -q {file}")})
    return [c for c, _ in ctx.base_calls]


def test_ptb_ac3_the_command_is_the_declared_one_else_the_proof_tables_else_none(tmp_path: Path) -> None:
    # PTB-AC3, AC 1
    declared = {"test_file_commands": ["pytest -q"]}
    assert _command_of(tmp_path / "a", TEST_A, f"pytest {TEST_A}", declared) == [f"pytest -q {TEST_A}"]
    npm = "cd web && npm test -- src/a.test.js"
    assert _command_of(tmp_path / "b", JS, npm, {"commands": ["pytest", "npm test", VERIFY]}) == [npm]
    assert _command_of(tmp_path / "c", TEST_A, "pytest", {}) == []


def test_ptb_ac6_a_scripted_base_run_carries_its_tail_and_an_unfinished_one_fails_nothing(tmp_path: Path) -> None:
    # PTB-AC6, AC 1: the `tail` of a scripted run reaches the gate; a killed run is `not verified`, a pass fails
    assert scripted(1).tail == "" and scripted(1, tail="1 failed").tail == "1 failed"
    other = "tests/test_b.py"
    passing = "def test_it():  # AC 1\n    assert True\n"
    root, base = build(
        tmp_path, base={"src/util.py": "U = 0\n"}, head={TEST_A: passing, other: passing, "src/util.py": "U = 1\n"},
        rows=[("1.1", "test", TEST_A, "AC 1", ""), ("1.2", "test", other, "AC 1", ""),
              ("1.3", "code", "src/util.py", "", "")],
        proof=[("AC 1", TEST_A, f"pytest {TEST_A}"), ("AC 1", other, f"pytest {other}")],
        declared={"python_path": ["src"]})
    res, _ = gate(root, base, script={f"pytest {TEST_A}": scripted(0, timed_out=True, outcome="killed"),
                                      f"pytest {other}": scripted(0, tail="1 passed")})
    bad = [f for f in without(res) if f.status == "fail"]
    assert len(bad) == 1 and other in bad[0].message, res.evidence
