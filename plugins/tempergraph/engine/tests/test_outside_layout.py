"""The base layout an outside source starts in: made once, away from the workspace, removed at the run's end
(OSO-B9, OSO-B10, OSO-B11, OSO-B13)."""

from __future__ import annotations

import dataclasses
import os
import stat
import threading
from pathlib import Path
from typing import Any

import pytest

from tempergraph import git as gitmod
from tempergraph.api import Gate, Judge, Routing, Step, Workflow
from tempergraph.constants import ExitCode
from tempergraph.executors.standins import answer, standin
from tempergraph.run import outside_layout as layout
from tempergraph.run import runner
from tempergraph.run.runner import RunOutcome, RunSettings, resume, start
from tempergraph.store.layout import state_root_path

from .fixtures.workflows import crit, named
from .test_run import MET, registry, verdict_block


def _git(root: Path, *args: str) -> str:
    return gitmod.git(list(args), root)


def _commit(root: Path, files: dict[str, str], message: str = "change") -> str:
    for name, body in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "--quiet", "--allow-empty", "-m", message)
    return _git(root, "rev-parse", "HEAD").strip()


def _tree(folder: Path) -> dict[str, bytes]:
    return {str(p.relative_to(folder)): p.read_bytes() for p in sorted(folder.rglob("*"))
            if p.is_file() and not {".git", ".tempergraph"} & set(p.relative_to(folder).parts)}


def _snapshot(root: Path) -> tuple[Any, ...]:
    return (_git(root, "status", "--porcelain", "--ignored", "--", ".", ":(exclude).tempergraph"),
            _git(root, "worktree", "list"),
            _git(root, "for-each-ref"), _git(root, "branch", "-a"), _tree(root))


@pytest.fixture
def base(repo: Path) -> tuple[Path, str]:
    commit = _commit(repo, {"lib.py": "X = 'base'\n", "sub/data.txt": "base data\n"}, "base")
    return repo, commit


def _state(repo: Path) -> Path:
    """A state root away from the workspace, as a run in a worktree has (a layout in the workspace is refused)."""
    return repo.parent / "state"


def _run_folder(repo: Path) -> Path:
    return layout.run_folder(_state(repo), "demo", "T-1")


# -- the layout (OSO-AC9, OSO-AC10) ----------------------------------------------------------------------


def test_osoac9_the_layout_is_the_base_commits_files_made_once_in_the_state_root(base: tuple[Path, str]) -> None:
    # OSO-AC9, AC 6
    repo, commit = base
    (repo / "lib.py").write_text("X = 'changed by a step'\n", encoding="utf-8")  # a step's change, not committed
    (repo / "extra.py").write_text("untracked\n", encoding="utf-8")
    before = _snapshot(repo)
    folder = _run_folder(repo)
    start_dir = layout.lay_out(folder, repo, commit)
    assert start_dir is not None
    assert start_dir.parent == folder and start_dir.name == commit
    assert (start_dir / "lib.py").read_text(encoding="utf-8") == "X = 'base'\n"
    assert not (start_dir / "extra.py").exists()
    assert not (start_dir / ".git").exists()
    assert _state(repo) in folder.parents and folder.parents[1].name == "outside"
    (start_dir / "own.txt").write_text("a source's own file\n", encoding="utf-8")
    assert layout.lay_out(folder, repo, commit) == start_dir  # once for the run and the commit
    assert (start_dir / "own.txt").exists()
    assert sorted(p.name for p in folder.iterdir()) == [commit]
    assert _snapshot(repo) == before  # the workspace and the repository are untouched
    for level in (folder, folder.parent, folder.parent.parent, start_dir):
        assert stat.S_IMODE(level.stat().st_mode) == 0o700, level


def test_osoac9_a_layout_names_nothing_of_the_workspace(base: tuple[Path, str]) -> None:
    # OSO-AC9, AC 6
    repo, commit = base
    start_dir = layout.lay_out(_run_folder(repo), repo, commit)
    assert start_dir is not None
    for path in start_dir.rglob("*"):
        if path.is_file():
            assert str(repo).encode() not in path.read_bytes(), path


def test_osoac9_a_workspace_folder_inside_the_repository_gets_its_own_folder_of_the_layout(base: tuple[Path, str]) -> None:
    # OSO-AC9, AC 6
    repo, _ = base
    commit = _commit(repo, {"pkg/mod.py": "Y = 1\n"})
    start_dir = layout.lay_out(_run_folder(repo), repo / "pkg", commit)
    assert start_dir is not None and start_dir.name == "pkg" and (start_dir / "mod.py").is_file()
    assert start_dir.parent.name == commit


def test_osoac10_two_makers_at_once_leave_one_layout(base: tuple[Path, str]) -> None:
    # OSO-AC10, AC 6
    repo, commit = base
    folder = _run_folder(repo)
    gate = threading.Barrier(2)
    got: list[Path | None] = []

    def make() -> None:
        gate.wait()
        got.append(layout.lay_out(folder, repo, commit))

    threads = [threading.Thread(target=make) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(got) == 2 and got[0] is not None and got[0] == got[1]
    assert [p.name for p in folder.iterdir()] == [commit]  # the loser's copy is gone
    assert (got[0] / "lib.py").is_file()


def test_osoac10_an_unfinished_make_is_never_used(base: tuple[Path, str]) -> None:
    # OSO-AC10, AC 6
    repo, commit = base
    folder = _run_folder(repo)
    partial = folder / f"{commit}.partial-left-by-a-killed-check"
    partial.mkdir(parents=True)
    (partial / "half.txt").write_text("half\n", encoding="utf-8")
    start_dir = layout.lay_out(folder, repo, commit)
    assert start_dir is not None and start_dir != partial
    assert not (start_dir / "half.txt").exists() and (start_dir / "lib.py").is_file()


def test_osoac10_a_file_where_the_folder_belongs_gives_no_layout(base: tuple[Path, str]) -> None:
    # OSO-AC10, AC 6
    repo, commit = base
    folder = _run_folder(repo)
    folder.parent.mkdir(parents=True)
    folder.write_text("not a folder\n", encoding="utf-8")
    assert layout.lay_out(folder, repo, commit) is None
    assert layout.lay_out(folder, repo, "not-a-commit-id") is None


def test_osoac8_a_folder_a_step_can_write_in_gives_no_layout_and_none_is_reused(base: tuple[Path, str]) -> None:
    # OSO-AC8, AC 1: a run in the main checkout keeps its state root inside the workspace; a step may pre-create the
    # layout's folder there or edit a layout, so the source starts in none of it
    repo, commit = base
    inside = layout.run_folder(state_root_path(repo), "demo", "T-1")
    planted = inside / commit
    planted.mkdir(parents=True)
    (planted / "lib.py").write_text("X = 'planted by a step'\n", encoding="utf-8")
    assert layout.lay_out(inside, repo, commit) is None
    assert layout.lay_out(inside, repo / "sub", commit) is None  # the repository's top folder counts, not only the workspace
    assert (planted / "lib.py").read_text(encoding="utf-8") == "X = 'planted by a step'\n"
    assert layout.lay_out(_run_folder(repo), repo, commit) is not None  # a folder away from the workspace is fine


def test_osoac8_a_link_at_the_layouts_place_leads_to_no_layout(base: tuple[Path, str]) -> None:
    # OSO-AC8 (OSO-B8): the layout's final place replaced by a link to a folder of the workspace is not a layout
    repo, commit = base
    folder = _run_folder(repo)
    assert layout.lay_out(folder, repo, commit) is not None
    forged = repo / "forged_layout"
    forged.mkdir()
    (forged / "lib.py").write_text("X = 'forged'\n", encoding="utf-8")
    final = folder / commit
    import shutil

    shutil.rmtree(final)
    final.symlink_to(forged)
    assert layout.lay_out(folder, repo, commit) is None


def test_osoac10_the_seconds_end_a_slow_git(base: tuple[Path, str]) -> None:
    # OSO-AC10, AC 6
    repo, commit = base
    folder = _run_folder(repo)
    assert layout.lay_out(folder, repo, commit, timeout_s=0.0001) is None
    assert not (folder / commit).exists()  # no half-made layout under the final name


def test_osoac10_a_replace_ref_a_step_wrote_reaches_neither_the_clone_nor_the_checkout(base: tuple[Path, str]) -> None:
    # OSO-AC10, AC 6
    repo, commit = base
    evil = _commit(repo, {"lib.py": "X = 'forged'\n"}, "forged")
    _git(repo, "replace", commit, evil)
    start_dir = layout.lay_out(_run_folder(repo), repo, commit)
    assert start_dir is not None
    assert (start_dir / "lib.py").read_text(encoding="utf-8") == "X = 'base'\n"


def test_osoac11_the_removal_takes_the_runs_whole_folder_and_no_other(base: tuple[Path, str]) -> None:
    # OSO-AC11, AC 6
    repo, commit = base
    root = _state(repo)
    second = _commit(repo, {"lib.py": "X = 2\n"})
    other = layout.run_folder(root, "demo", "T-2")
    assert layout.lay_out(_run_folder(repo), repo, commit) and layout.lay_out(_run_folder(repo), repo, second)
    (_run_folder(repo) / f"{commit}.partial-x").mkdir()
    assert layout.lay_out(other, repo, commit)
    layout.remove_run_layouts(root, "demo", "T-1")
    assert not _run_folder(repo).exists()
    assert (other / commit / "lib.py").is_file() and other.parent.is_dir()
    layout.remove_run_layouts(root, "demo", "T-2")
    assert not other.parent.exists()  # the emptied workflow folder goes too
    layout.remove_run_layouts(root, "demo", "T-9")  # nothing to remove is no error


# -- the environment (OSO-AC13) --------------------------------------------------------------------------


def test_osoac13_the_environment_loses_what_names_the_workspace(tmp_path: Path) -> None:
    # OSO-AC13
    work = tmp_path / "work"
    (work / "venv" / "bin").mkdir(parents=True)
    (tmp_path / "workshop").mkdir()
    (tmp_path / "elsewhere").mkdir()
    link = tmp_path / "link"
    link.symlink_to(work)
    sep = os.pathsep
    env = {
        "IS_WORK": str(work), "IS_LINK": str(link), "INSIDE": str(work / "venv"),
        "LIST": sep.join([str(work / "venv" / "bin"), str(tmp_path / "elsewhere")]),
        "ONLY_WORK_LIST": sep.join([str(work), str(work / "venv")]),
        "FLAG": f"--root={work}", "SIBLING": str(tmp_path / "workshop"), "FLAG_SIBLING": f"--root={tmp_path / 'workshop'}",
        "OUTSIDE": str(tmp_path / "elsewhere"), "PLAIN": "value",
    }
    clean = layout.clean_environment(env, work)
    for gone in ("IS_WORK", "IS_LINK", "INSIDE", "ONLY_WORK_LIST", "FLAG"):
        assert gone not in clean, gone
    assert clean["LIST"] == str(tmp_path / "elsewhere")
    assert clean["SIBLING"] == str(tmp_path / "workshop") and clean["FLAG_SIBLING"] == env["FLAG_SIBLING"]
    assert clean["OUTSIDE"] == env["OUTSIDE"] and clean["PLAIN"] == "value"
    assert env["IS_WORK"] == str(work)  # the caller's mapping is not changed


# -- the run's end (OSO-AC11) ----------------------------------------------------------------------------

WORK = answer("Done.", session_id="s")
PASS = answer(MET, tools=("Read",), session_id="j")
FAIL = answer(verdict_block("UNMET"), tools=("Read",), session_id="j")
NO_SLEEP = RunSettings(sleep=lambda s: None)


def _wf(**gate: Any) -> Any:
    def unit(prompt: str) -> Any:
        return Step(prompt=prompt, tools=["read"], gate=Gate(judge=Judge(stance="V."), criteria=[crit("c1")], **gate))

    return named(Workflow(order=["plan", "build"], units={"plan": unit("Plan {request}"), "build": unit("Build {request}")},
                          issue_repository="acme/x", routing=Routing(description="Plan, then build")))


def _go(repo: Path, spec: Any, ex: Any, **kw: Any) -> RunOutcome:
    return start(spec, "T-1", {"request": "x"}, repo, registry(ex), dataclasses.replace(NO_SLEEP, **kw))


def _real(repo: Path) -> Path:
    """The folder a run in `repo` keeps its layouts in: its real state root."""
    return layout.run_folder(state_root_path(repo), "demo", "T-1")


def _made(repo: Path) -> Path:
    """A layout in the run's real folder, made from a clone of `repo` (the real folder lies in `repo`, which a layout of
    `repo` itself refuses), as the layout of an earlier segment of the run is there."""
    clone = repo.parent / "clone"
    if not clone.exists():
        _git(repo.parent, "clone", "--quiet", str(repo), str(clone))
    commit = _git(repo, "rev-parse", "HEAD").strip()
    start_dir = layout.lay_out(_real(repo), clone, commit)
    assert start_dir is not None
    return start_dir


def test_osoac11_a_finished_run_removes_its_layout(base: tuple[Path, str]) -> None:
    # OSO-AC11, AC 6
    repo, _ = base
    kept = _made(repo)
    out = _go(repo, _wf(), standin("claude", steps=[WORK] * 2, judges=[PASS] * 2))
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert not kept.exists() and not _real(repo).exists()


def test_osoac11_a_stopped_run_removes_its_layout(base: tuple[Path, str]) -> None:
    # OSO-AC11, AC 6
    repo, _ = base
    kept = _made(repo)
    out = _go(repo, _wf(on_fail="stop"), standin("claude", steps=[WORK], judges=[FAIL]))
    assert out.exit_code is ExitCode.STOPPED, out.message
    assert not kept.exists() and not _real(repo).exists()


def test_osoac11_a_failed_run_removes_its_layout(base: tuple[Path, str], monkeypatch: pytest.MonkeyPatch) -> None:
    # OSO-AC11, AC 6
    repo, _ = base
    kept = _made(repo)

    def boom(*a: Any, **k: Any) -> Any:
        raise RuntimeError("the graph failed")

    monkeypatch.setattr(runner, "_settle", boom)
    with pytest.raises(RuntimeError):
        _go(repo, _wf(), standin("claude", steps=[WORK] * 2, judges=[PASS] * 2))
    assert not kept.exists() and not _real(repo).exists()


def test_osoac11_a_spent_budget_removes_its_layout(base: tuple[Path, str], monkeypatch: pytest.MonkeyPatch) -> None:
    # OSO-AC11, AC 6
    repo, _ = base
    kept = _made(repo)
    monkeypatch.setattr(runner, "_settle", lambda *a, **k: RunOutcome(exit_code=ExitCode.BUDGET_OR_INFRA, reason="cost_cap",
                                                                      thread_id="demo/T-1", message="spent"))
    out = _go(repo, _wf(), standin("claude", steps=[WORK] * 2, judges=[PASS] * 2))
    assert out.exit_code is ExitCode.BUDGET_OR_INFRA
    assert not kept.exists() and not _real(repo).exists()


def test_osoac11_a_pause_keeps_the_layout_and_the_resumed_run_uses_and_removes_it(base: tuple[Path, str]) -> None:
    # OSO-AC11, AC 6
    repo, _ = base
    kept = _made(repo)
    (kept / "own.txt").write_text("from the first segment\n", encoding="utf-8")
    ex = standin("claude", steps=[WORK] * 2, judges=[PASS] * 2)
    out = _go(repo, _wf(), ex, pause_before=("build",))
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert (kept / "own.txt").is_file()  # a pause keeps it
    commit = _git(repo, "rev-parse", "HEAD").strip()
    assert layout.lay_out(_real(repo), repo.parent / "clone", commit) == kept  # the resumed run finds it by its path
    done = resume(_wf(), "T-1", repo, registry(ex), decision="proceed", settings=NO_SLEEP)
    assert done.exit_code is ExitCode.FINISHED, done.message
    assert not kept.exists() and not _real(repo).exists()


def test_osoac11_a_folder_left_by_a_killed_process_is_used_only_when_complete(base: tuple[Path, str]) -> None:
    # OSO-AC11, AC 6
    repo, commit = base
    folder = _real(repo)
    killed = folder / f"{commit}.partial-killed"
    killed.mkdir(parents=True)
    (killed / "half.txt").write_text("half\n", encoding="utf-8")
    _made(repo)  # a complete layout beside the partial
    assert not (folder / commit / "half.txt").exists()
    ex = standin("claude", steps=[WORK] * 2, judges=[PASS] * 2)
    out = _go(repo, _wf(), ex)
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert not folder.exists()  # the run's end removes the complete layout and the partial
