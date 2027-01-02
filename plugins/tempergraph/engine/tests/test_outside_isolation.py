"""What an outside source starts with: the base commit's files in a layout, away from the workspace (OSO-B8, OSO-B12,
OSO-B13, OSO-B14, OSO-B15; OCR-B8, OCR-B16)."""

from __future__ import annotations

import json
import os
import shutil
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from tempergraph import git as gitmod
from tempergraph.run import checks as checkmod
from tempergraph.run import outside
from tempergraph.run import outside_layout as layout
from tempergraph.run.commands import OutsideSource, ResolvedCommand, resolve_command
from tempergraph.store.layout import state_root_path

from . import test_outside_calls as shared
from .test_outside_calls import COMMAND
from .test_outside_calls import Repo as CallRepo

repo = shared.repo  # the fixture, shared by name

PROGRAM = '''
import json, os, sys
import helper, colorsys
mode = json.load(open(os.environ["FAKE_MODE"]))
ws = mode["workspace"]
obs = {"helper": helper.VALUE, "data": open("data.txt").read().strip(), "shadow": hasattr(colorsys, "STEP_MARK"),
       "hidden": os.path.exists("hidden.py"), "ignored": os.path.exists("ignored.py"),
       "planted": os.path.exists("__pycache__/planted.pyc"), "cwd": os.path.realpath(os.getcwd()),
       "leaks": sorted(k for k, v in os.environ.items() if ws in v),
       "pythonpath": os.environ.get("PYTHONPATH", ""), "virtual_env": os.environ.get("VIRTUAL_ENV"),
       "command": os.environ["TEMPERGRAPH_OUTSIDE_COMMAND"],
       "variables": sorted(k for k in os.environ if k.startswith("TEMPERGRAPH_OUTSIDE_"))}
print(json.dumps({"commit": os.environ["TEMPERGRAPH_OUTSIDE_COMMIT"], "command": obs["command"], "finished": True,
                  "exit_code": 0, "seconds": 1, "tail": "t", "output": json.dumps(obs)}))
'''

CMD = ResolvedCommand(argv=("make", "test"), prefix="make test")
SOURCE = OutsideSource(prefix="make test", command="python3 fake.py", name="elsewhere", bound_s=60)


def _git(root: Path, *args: str) -> str:
    return gitmod.git(list(args), root).strip()


def _commit(root: Path, files: dict[str, str], message: str) -> str:
    for name, body in files.items():
        (root / name).write_text(body, encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "--quiet", "-m", message)
    return _git(root, "rev-parse", "HEAD")


@dataclass
class Space:
    root: Path
    base: str
    tmp: Path

    @property
    def state(self) -> Path:
        return layout.run_folder(self.tmp / "state", "wf", "T-1")

    def lay(self) -> Callable[[float], Path | None]:
        return lambda seconds: layout.lay_out(self.state, self.root, self.base, timeout_s=seconds)

    def go(self, *, cmd: ResolvedCommand = CMD, lay_out: Callable[[float], Path | None] | None | str = "default",
           **kw: Any) -> outside.Asked:
        extra = {} if lay_out is None else {"lay_out": self.lay() if lay_out == "default" else lay_out}
        return outside.ask(
            SOURCE, cmd, self.root, left_s=kw.pop("left_s", 1000.0), min_start_s=kw.pop("min_start_s", 1.0),
            recorded_s=None, out_dir=self.tmp / "out", number=1, resolve=lambda t: resolve_command(
                ["python3 fake.py"], t, self.root), **extra, **kw)

    def seen(self, got: outside.Asked) -> dict[str, Any]:
        assert got.run is not None, got.word
        seen: dict[str, Any] = json.loads(Path(got.run.output_path).read_text(encoding="utf-8"))
        return seen


@pytest.fixture
def space(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Space:
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init", "--quiet")
    for k, v in (("user.email", "t@example.invalid"), ("user.name", "t"), ("commit.gpgsign", "false")):
        _git(root, "config", k, v)
    base = _commit(root, {"fake.py": PROGRAM, "helper.py": "VALUE = 'base'\n", "data.txt": "base\n"}, "base")
    _commit(root, {"colorsys.py": "STEP_MARK = 1\n", "helper.py": "VALUE = 'step'\n", "data.txt": "step\n",
                   ".gitignore": "ignored.py\n__pycache__/\n"}, "step")
    (root / "ignored.py").write_text("x = 1\n", encoding="utf-8")
    (root / "__pycache__").mkdir()
    (root / "__pycache__" / "planted.pyc").write_bytes(b"planted")
    (root / "hidden.py").write_text("x = 1\n", encoding="utf-8")
    with open(root / ".git" / "info" / "exclude", "a", encoding="utf-8") as fh:
        fh.write("hidden.py\n")
    mode = tmp_path / "mode.json"
    mode.write_text(json.dumps({"workspace": str(root)}), encoding="utf-8")
    monkeypatch.setenv("FAKE_MODE", str(mode))
    return Space(root, base, tmp_path)


def test_osoac8_a_source_loads_nothing_a_step_wrote(space: Space) -> None:
    # OSO-AC8, AC 1, AC 2: a committed file named like a library module, a helper and a data file a step changed, an
    # ignored file, an excluded file and a planted compiled-cache file are not what the source loads or reads
    seen = space.seen(space.go())
    assert (seen["shadow"], seen["helper"], seen["data"]) == (False, "base", "base")
    assert (seen["hidden"], seen["ignored"], seen["planted"]) == (False, False, False)
    assert Path(seen["cwd"]).is_relative_to((space.tmp / "state").resolve())


def test_osoac8_a_staged_or_unstaged_change_leaves_the_call_not_asked_and_makes_no_layout(space: Space) -> None:
    # OSO-AC8, OSO-AC9, AC 1: the workspace is not clean, so no source starts and no layout is made
    (space.root / "helper.py").write_text("VALUE = 'unstaged'\n", encoding="utf-8")
    assert space.go().word == "not asked"
    _git(space.root, "add", "-A")
    assert space.go().word == "not asked"
    assert not (space.tmp / "state").exists()


def test_osoac13_the_start_folder_is_the_layouts_and_the_command_text_keeps_its_cd(space: Space) -> None:
    # OSO-AC13 (OSO-B8, OCR-B8), AC 3
    cmd = ResolvedCommand(argv=("make", "test"), prefix="make test", cwd="sub")
    seen = space.seen(space.go(cmd=cmd))
    assert seen["command"] == "cd sub && make test"
    assert Path(seen["cwd"]) == (space.state / space.base).resolve()


def test_osoac13_the_source_is_handed_only_the_four_variables_and_nothing_naming_the_workspace(
        space: Space, monkeypatch: pytest.MonkeyPatch) -> None:
    # OSO-AC13 (OSO-B13, OCR-B8), AC 3
    elsewhere = space.tmp / "elsewhere"
    monkeypatch.setenv("PYTHONPATH", os.pathsep.join([str(space.root / "lib"), str(elsewhere)]))
    monkeypatch.setenv("VIRTUAL_ENV", str(space.root / ".venv"))
    monkeypatch.setenv("WORKSPACE_FLAG", f"--root={space.root}")
    seen = space.seen(space.go())
    assert seen["leaks"] == [] and seen["virtual_env"] is None
    assert seen["pythonpath"] == str(elsewhere)
    assert seen["variables"] == ["TEMPERGRAPH_OUTSIDE_COMMAND", "TEMPERGRAPH_OUTSIDE_COMMIT",
                                 "TEMPERGRAPH_OUTSIDE_SECONDS", "TEMPERGRAPH_OUTSIDE_TREE"]
    space.go()
    final = space.state / space.base
    for path in final.rglob("*"):
        if path.is_file():
            assert str(space.root).encode() not in path.read_bytes(), path


def test_osoac12_no_layout_function_leaves_the_call_no_base_layout(space: Space) -> None:
    # OSO-AC12, OCR-AC11, AC 5: `ask` never starts a source in the workspace
    got = space.go(lay_out=None)
    assert got.word == "no base layout" and got.run is None and got.isolation == "" and got.commit_asked == ""
    assert not (space.tmp / "out" / "1.outside.out").exists()


def test_osoac12_a_layout_that_cannot_be_made_leaves_the_call_no_base_layout(space: Space) -> None:
    # OSO-AC12, AC 5
    got = space.go(lay_out=lambda _s: None)
    assert got.word == "no base layout" and got.isolation == "" and got.commit_asked == ""


def test_osoac12_a_refused_command_is_unavailable_and_makes_no_layout(space: Space) -> None:
    # OSO-AC12 (OSO-B12), AC 5
    src = OutsideSource(prefix="make test", command="/nowhere/prog", name="elsewhere", bound_s=60)
    got = outside.ask(src, CMD, space.root, left_s=100, min_start_s=1, recorded_s=None, out_dir=space.tmp / "out",
                      number=1, resolve=lambda t: resolve_command([], t, space.root), lay_out=space.lay())
    assert got.word == "unavailable" and got.isolation == ""
    assert not (space.tmp / "state").exists()


def test_osoac12_the_layouts_seconds_count_and_a_call_left_no_bound_is_not_asked_with_the_layout_kept(
        space: Space) -> None:
    # OSO-AC12 (OCR-B7, OCR-B6), OSS-AC3 (OSS-B2), AC 5
    given: list[float] = []

    def slow(seconds: float) -> Path | None:
        given.append(seconds)
        start = space.lay()(seconds)
        time.sleep(1.2)
        return start

    # 61.5 s left hold the 60 s bound before the layout (a need of 1 s) and do not after its 1.2 s
    got = space.go(lay_out=slow, left_s=61.5, min_start_s=1.0)
    assert got.word == "not asked" and got.reason == "no room" and got.seconds_used >= 1.2 and got.run is None
    assert given and given[0] <= 60.0
    assert (space.state / space.base).is_dir()
    assert not (space.tmp / "out" / "1.outside.out").exists()
    # 2 s left do not hold the bound at once: no layout is made
    given.clear()
    shutil.rmtree(space.tmp / "state")
    none = space.go(lay_out=slow, left_s=2.0, min_start_s=1.0)
    assert none.word == "not asked" and none.reason == "no room" and none.seconds_used == 0 and given == []
    assert not (space.tmp / "state").exists()


# --- through a check call ------------------------------------------------------------------------------------------


def test_osoac12_a_check_call_with_no_layout_runs_on_the_machine_and_records_the_word(
        repo: CallRepo, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    # OSO-AC12, OCR-AC11, OSO-AC15, AC 5: no `outside_dir`, a file where the folder belongs, git failing
    def check(ctx: checkmod.CheckContext, why: str) -> None:
        run = ctx.run(COMMAND, reuse=True)
        assert (run.source, run.outside_result, run.commit_asked, run.isolation) == ("elsewhere", "no base layout", "", ""), why
        assert run.finished and repo.starts() == 0
        entry = checkmod.command_entries([r.to_json() for r in ctx.runs])[0][0]
        assert entry["source"] == "elsewhere" and entry["outside_result"] == "no base layout", why
        assert "commit_asked" not in entry and "isolation" not in entry, why

    check(repo.ctx(outside_dir=None), "no folder")
    (tmp_path / "blocked").write_text("a file", encoding="utf-8")
    repo.commit({"a.txt": "1\n"})  # another tree: the machine's stored run of the first call is not returned
    check(repo.ctx(unit="two", outside_dir=tmp_path / "blocked" / "run"), "file in the way")

    def boom(*_a: Any, **_k: Any) -> Path:
        raise gitmod.GitError("git failed")

    monkeypatch.setattr(gitmod, "base_checkout", boom)
    repo.commit({"a.txt": "2\n"})
    check(repo.ctx(unit="three", outside_dir=tmp_path / "fresh" / "wf" / "T-1"), "git failing")
    assert repo.machine_runs() == 3


def test_osoac12_a_failed_layout_is_not_tried_again_by_the_same_context(repo: CallRepo, tmp_path: Path) -> None:
    # OSO-AC12 (OSO-B12), AC 5: one call pays for the attempt, later calls of the check do not retry
    blocked = tmp_path / "blocked"
    blocked.write_text("a file", encoding="utf-8")
    ctx = repo.ctx(outside_dir=blocked / "wf" / "T-1")
    assert ctx.run(COMMAND, reuse=True).outside_result == "no base layout"
    blocked.unlink()
    repo.commit({"a.txt": "1\n"})
    again = ctx.run(COMMAND, reuse=True)
    assert again.outside_result == "no base layout" and repo.starts() == 0
    repo.commit({"a.txt": "2\n"})
    fresh = repo.ctx(unit="two", outside_dir=blocked / "wf" / "T-1").run(COMMAND, reuse=True)
    assert fresh.outside_result == "answered" and repo.starts() == 1


def test_osoac12_no_base_commit_keeps_its_word_and_a_refused_command_keeps_unavailable(
        repo: CallRepo, tmp_path: Path) -> None:  # OSO-AC12, OCR-AC11, AC 5
    run = repo.ctx(git=checkmod.GitFacts(base="")).run(COMMAND, reuse=True)
    assert run.outside_result == "no base commit" and run.isolation == "" and repo.starts() == 0
    repo.declare(command="/nowhere/prog")
    gone = repo.ctx(unit="two", outside_program_folders=(str(tmp_path / "ops"),)).run(COMMAND, reuse=True)
    assert gone.outside_result == "unavailable" and gone.isolation == "" and repo.starts() == 0
    assert not (tmp_path / "outside").exists()


def test_osoac12_a_run_in_place_gets_no_base_layout_and_a_run_in_a_worktree_gets_one(
        repo: CallRepo, tmp_path: Path) -> None:
    # OSO-AC12 (OSO-B8, OSO-B9, OSO-B12), OSO-AC9, AC 1, AC 5, AC 6: the state root lies in the main checkout. A run in
    # place has the main checkout as its workspace, so its layout would lie in the workspace and none is made; a run in
    # a worktree has its state root beside its workspace and gets the layout
    state = state_root_path(repo.root)
    in_place = layout.run_folder(state, "wf", "T-1")
    ctx = repo.ctx(outside_dir=in_place)
    run = ctx.run(COMMAND, reuse=True)
    assert (run.source, run.outside_result, run.commit_asked, run.isolation) == ("elsewhere", "no base layout", "", "")
    assert run.finished and repo.starts() == 0 and repo.machine_runs() == 1  # the machine ran the command
    assert not state.exists() and not gitmod.git(["status", "--porcelain"], repo.root).strip()
    entry = checkmod.command_entries([r.to_json() for r in ctx.runs])[0][0]
    assert entry["outside_result"] == "no base layout" and "isolation" not in entry

    repo.commit({"a.txt": "1\n"})  # another tree: the machine's stored run of the first call is not returned
    worktree = tmp_path / "wt"
    _git(repo.root, "worktree", "add", "--quiet", "--detach", str(worktree))
    assert state_root_path(worktree) == state  # a worktree's state root is the main checkout's
    wt_ctx = repo.ctx(unit="two", outside_dir=layout.run_folder(state, "wf", "T-1"))
    wt_ctx.workdir = worktree
    got = wt_ctx.run(COMMAND, reuse=True)
    assert (got.outside_result, got.isolation) == ("answered", "base layout") and repo.starts() == 1
    assert (in_place / _git(worktree, "rev-parse", "HEAD")).is_dir()  # made in the state root, away from the worktree
    assert not in_place.resolve().is_relative_to(worktree.resolve())


def test_osoac15_an_answered_call_and_a_started_one_that_fell_back_record_isolation(repo: CallRepo) -> None:
    # OSO-AC15, AC 7: a source whose process started shows the closed word; a call that never started one shows none
    run = repo.ctx().run(COMMAND, reuse=True)
    assert run.outside_result == "answered" and run.isolation == "base layout"
    assert repo.rows()[-1]["run"]["isolation"] == "base layout"
    stored = repo.ctx(unit="two").run(COMMAND, reuse=True)
    assert stored.reused and stored.isolation == "base layout"
    repo.mode(exit=1)  # the source starts and fails: the command runs on the machine
    repo.commit({"a.txt": "2\n"})
    ctx = repo.ctx(unit="three")
    fell = ctx.run(COMMAND, reuse=True)
    assert fell.outside_result == "unavailable" and fell.isolation == "base layout" and fell.commit_asked
    entry = checkmod.command_entries([r.to_json() for r in ctx.runs])[0][0]
    assert entry["isolation"] == "base layout" and "tail" not in json.dumps(entry)


def _ops_program(tmp_path: Path) -> Path:
    ops = tmp_path / "ops"
    ops.mkdir()
    from .test_outside_calls import FAKE

    (ops / "prog.py").write_text(f"#!{sys.executable}\n{FAKE}", encoding="utf-8")  # the first word of the command
    (ops / "prog.py").chmod(0o755)
    return ops


def test_osoac14_a_program_outside_the_repository_starts_in_a_layout_and_is_not_compared(
        repo: CallRepo, tmp_path: Path) -> None:
    # OSO-AC14 (OSO-B14, OSO-B5), AC 4
    ops = _ops_program(tmp_path)
    repo.declare(command=str(ops / "prog.py"))
    (ops / "prog.py").write_text((ops / "prog.py").read_text(encoding="utf-8") + "\n# edited since the base\n",
                                 encoding="utf-8")
    run = repo.ctx(outside_program_folders=(str(ops),)).run(COMMAND, reuse=True)
    assert run.outside_result == "answered" and run.isolation == "base layout" and repo.starts() == 1


def test_osoac14_a_later_word_naming_a_changed_file_of_the_base_still_leaves_the_program_changed(
        repo: CallRepo, tmp_path: Path) -> None:
    # OSO-AC14 (OSO-B14, OSO-B4), AC 4
    ops = _ops_program(tmp_path)
    repo.declare(command=f"{ops / 'prog.py'} a.txt")
    base = gitmod.git(["rev-parse", "HEAD"], repo.root).strip()
    repo.commit({"a.txt": "changed by a step\n"})
    run = repo.ctx(git=checkmod.GitFacts(base=base), outside_program_folders=(str(ops),)).run(COMMAND, reuse=True)
    assert run.outside_result == "source program changed" and run.isolation == "" and repo.starts() == 0
