"""The delivery level of the last stage (spec `delivery-level`, DLV-B1 to DLV-B15; task i295a, `AC <n>` are the task's).

Every test of the last stage runs against a real git workspace with a local bare `origin`: the commands go through the
real `git`, and `gh` is answered from a table. Each command is recorded."""

from __future__ import annotations

import importlib
import os
import stat
import subprocess
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from tempergraph.package.loader import load_package
from tempergraph.run.checks import GitFacts
from tempergraph.run.commands import CommandRefusal, CommandRun, resolve_command
from tempergraph.run.finalize import run_finalizer
from tempergraph.settings import ConfigFiles, options_snapshot, resolve, workflow_settings

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
routing = importlib.import_module("tgwf_temperspec.routing")

LEVELS = ("pull_request", "push", "commit", "none")
OPENED = {"gh pr list": (0, "[]\n"), "gh pr create": (0, "https://github.com/acme/tool/pull/12\n")}
WRITES = ("git push", "git add", "git commit", "gh")


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout


@pytest.fixture(autouse=True)
def _no_identity(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """No git identity anywhere but where a test sets it: the end commit must not depend on the machine's."""
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


class Ctx:
    """A finalizer context over a real workspace: every command is resolved against the workflow's allow-list and
    run through the real `git`; `gh` is answered from `gh`."""

    def __init__(self, work: Path, branch: str, level: str | None, mode: str = "worktree",
                 gh: dict[str, tuple[int, str]] | None = None) -> None:
        self.workdir, self.branch, self.base, self.ran, self.refused = work, branch, "main", [], []
        self.git = GitFacts(branch=branch)
        self.run_options = {"mode": mode}
        self.allow = tuple(SPEC.allow_commands)
        self.gh = gh or {}
        if level is not None:
            self.settings = {"delivery": level}

    def run(self, cmd: str) -> CommandRun:
        self.ran.append(cmd)
        got = resolve_command(self.allow, cmd, self.workdir)
        if isinstance(got, CommandRefusal):
            self.refused.append(cmd)
            return CommandRun(argv=tuple(cmd.split()), not_started=True)
        if cmd.startswith("gh "):
            for prefix, (code, tail) in self.gh.items():
                if cmd.startswith(prefix):
                    return CommandRun(argv=got.argv, finished=True, exit_code=code, tail=tail)
            return CommandRun(argv=got.argv, not_started=True)
        done = subprocess.run(got.argv, cwd=self.workdir, capture_output=True, text=True)
        return CommandRun(argv=got.argv, finished=True, exit_code=done.returncode, tail=done.stdout + done.stderr)


class World:
    def __init__(self, root: Path, branch: str) -> None:
        root.mkdir(parents=True, exist_ok=True)
        self.bare, self.work, self.branch = root / "origin.git", root / "work", branch
        _git(root, "init", "-q", "--bare", "-b", "main", str(self.bare))
        self.work.mkdir()
        _git(self.work, "init", "-q", "-b", "main")
        for name in ("a.txt", "b.txt"):
            (self.work / name).write_text("one\n")
        self.commit("start")
        _git(self.work, "remote", "add", "origin", str(self.bare))
        _git(self.work, "push", "-q", "-u", "origin", "main")
        _git(self.work, "checkout", "-q", "-b", branch)
        (self.work / "docs").mkdir()
        (self.work / "docs" / "step.md").write_text("step\n")
        self.commit("docs(temperspec): triage for t")

    def commit(self, message: str) -> None:
        _git(self.work, "add", "-A")
        _git(self.work, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", message)

    def ctx(self, level: str | None, **kw: Any) -> Ctx:
        return Ctx(self.work, kw.pop("branch", self.branch), level, **kw)

    def refs(self) -> dict[str, str]:
        rows = _git(self.bare, "for-each-ref", "--format=%(refname) %(objectname)").splitlines()
        return dict(r.split(" ") for r in rows)

    def head(self) -> str:
        return _git(self.work, "rev-parse", "HEAD").strip()

    def count(self) -> int:
        return int(_git(self.work, "rev-list", "--count", "HEAD").strip())

    def dirty(self) -> None:
        """A modified, a deleted and a new file outside the state folder, and one change inside it."""
        (self.work / "a.txt").write_text("two\n")
        (self.work / "b.txt").unlink()
        (self.work / "c.txt").write_text("new\n")
        (self.work / ".tempergraph").mkdir(exist_ok=True)
        (self.work / ".tempergraph" / "state.json").write_text("{}\n")

    def status(self) -> str:
        return _git(self.work, "status", "--porcelain", "-uall")


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path, "tg/task-7")


def _wrote(ctx: Ctx) -> list[str]:
    return [c for c in ctx.ran if c.startswith(WRITES)]


# -- the setting (DLV-B1) ---------------------------------------------------------------------------------


def _resolved(flags: dict[str, Any]) -> tuple[Any, list[Any]]:
    opts, findings = options_snapshot(SPEC, flags, (), ConfigFiles())
    return resolve(SPEC, opts), findings


def test_the_workflow_declares_the_delivery_setting() -> None:  # DLV-AC1, AC 1
    decl = SPEC.settings["delivery"]
    assert decl.kind == "choice" and tuple(decl.choices or ()) == LEVELS
    assert decl.default == "pull_request" and decl.meaning


def test_a_start_with_no_value_gives_pull_request_and_the_flag_gives_push() -> None:  # DLV-AC1, AC 1
    res, findings = _resolved({})
    assert findings == [] and workflow_settings(res)["delivery"] == "pull_request"
    assert [r.layer for r in res.rows if r.key == "settings.delivery"] == ["workflow:default"]
    res, findings = _resolved({"settings.delivery": "push"})
    assert findings == [] and workflow_settings(res)["delivery"] == "push"
    assert [(r.value, r.layer) for r in res.rows if r.key == "settings.delivery"] == [("push", "flag")]


def test_a_level_outside_the_four_is_refused_and_lists_them() -> None:  # DLV-AC1, AC 1
    _, findings = _resolved({"settings.delivery": "publish"})
    assert [f.code for f in findings] == ["setting_value"]
    for level in LEVELS:
        assert level in findings[0].message


# -- level pull_request (DLV-B2 to DLV-B4) ----------------------------------------------------------------


@pytest.mark.parametrize("with_settings", [True, False])
def test_pull_request_opens_a_draft_and_changes_only_the_branch_ref(world: World, with_settings: bool) -> None:
    # DLV-AC2, AC 4: a context with no `settings` reads as this level
    before = world.refs()
    ctx = world.ctx("pull_request" if with_settings else None, gh=OPENED)
    got = routing.finalize(ctx)
    assert (got.outcome, got.url, got.manual_steps) == ("opened", "https://github.com/acme/tool/pull/12", [])
    assert ctx.ran[:2] == ["git remote", "git push -u origin tg/task-7"]
    assert ctx.ran[-1] == "gh pr create --draft --fill --base main --head tg/task-7"
    after = world.refs()
    assert {k for k in after if after[k] != before.get(k)} == {"refs/heads/tg/task-7"}
    assert after["refs/heads/tg/task-7"] == world.head() and ctx.refused == []


def test_pull_request_reuses_the_open_one(world: World) -> None:  # DLV-AC2, AC 4
    before = world.refs()
    url = "https://github.com/acme/tool/pull/9"
    ctx = world.ctx("pull_request", gh={"gh pr list": (0, f'[{{"url":"{url}"}}]\n'), "gh pr edit": (0, "")})
    got = routing.finalize(ctx)
    assert (got.outcome, got.url) == ("reused", url)
    assert not any(c.startswith("gh pr create") for c in ctx.ran)
    assert {k for k in world.refs() if world.refs()[k] != before.get(k)} == {"refs/heads/tg/task-7"}


def test_pull_request_that_cannot_be_opened_ends_pushed_with_one_manual_step(world: World) -> None:
    # DLV-AC2, AC 4
    ctx = world.ctx("pull_request", gh={"gh pr list": (0, "[]\n"), "gh pr create": (1, "no")})
    got = routing.finalize(ctx)
    assert got.outcome == "pushed" and len(got.manual_steps) == 1 and "draft pull request" in got.manual_steps[0]


def _refuse_pushes(world: World) -> None:
    hook = world.bare / "hooks" / "pre-receive"
    hook.write_text("#!/bin/sh\nexit 1\n")
    hook.chmod(hook.stat().st_mode | stat.S_IXUSR)


def test_pull_request_with_a_refused_push_or_no_origin_ends_skipped(world: World) -> None:  # DLV-AC2, AC 4
    _refuse_pushes(world)
    before = world.refs()
    got = routing.finalize(world.ctx("pull_request", gh=OPENED))
    assert got.outcome == "skipped" and got.manual_steps and "git push" in got.manual_steps[0]
    assert world.refs() == before
    _git(world.work, "remote", "remove", "origin")
    ctx = world.ctx("pull_request", gh=OPENED)
    got = routing.finalize(ctx)
    assert got.outcome == "skipped" and got.manual_steps and "tg/task-7" in got.reason
    assert not any(c.startswith("gh") for c in ctx.ran)


# -- level push (DLV-B4 to DLV-B6) ------------------------------------------------------------------------


def test_push_pushes_the_branch_and_opens_nothing(world: World) -> None:  # DLV-AC3, AC 5
    before = world.refs()
    ctx = world.ctx("push", gh=OPENED)
    got = routing.finalize(ctx)
    assert got.outcome == "pushed" and got.manual_steps == [] and got.url is None
    assert "tg/task-7" in got.reason and "origin" in got.reason
    assert not any(c.startswith("gh") for c in ctx.ran)
    after = world.refs()
    assert after["refs/heads/tg/task-7"] == world.head()
    assert {k for k in after if after[k] != before.get(k)} == {"refs/heads/tg/task-7"}
    assert not any(c.startswith(("git add", "git commit")) for c in ctx.ran)


def test_push_to_a_remote_that_refuses_is_skipped_and_names_the_push_only(world: World) -> None:  # DLV-AC3, AC 5
    _refuse_pushes(world)
    got = routing.finalize(world.ctx("push"))
    assert got.outcome == "skipped" and len(got.manual_steps) == 1
    assert "git push" in got.manual_steps[0] and "pull request" not in got.manual_steps[0]


def test_push_with_no_remote_is_skipped(world: World) -> None:  # DLV-AC3, AC 5
    _git(world.work, "remote", "remove", "origin")
    got = routing.finalize(world.ctx("push"))
    assert got.outcome == "skipped" and got.manual_steps and "pull request" not in " ".join(got.manual_steps)


# -- level commit (DLV-B7 to DLV-B10) ---------------------------------------------------------------------


def test_commit_makes_one_commit_of_what_remains_outside_the_state_folder(world: World) -> None:
    # DLV-AC4, AC 6
    world.dirty()
    before_refs, count = world.refs(), world.count()
    ctx = world.ctx("commit", gh=OPENED)
    got = routing.finalize(ctx)
    assert got.outcome == "committed" and got.manual_steps == []
    assert world.count() == count + 1
    assert sorted(_git(world.work, "show", "--name-only", "--format=", "HEAD").split()) == ["a.txt", "b.txt", "c.txt"]
    assert "tg/task-7" in got.reason and world.head() in got.reason and len(world.head()) == 40
    assert all(line.startswith("?? .tempergraph/") for line in world.status().splitlines())  # in no commit
    assert "?? .tempergraph/state.json" in world.status()
    assert world.refs() == before_refs
    assert not any(c.startswith(("git push", "gh")) for c in ctx.ran)
    assert ctx.refused == []
    for cmd in ctx.ran:  # every command the stage ran is on the allow-list
        assert not isinstance(resolve_command(SPEC.allow_commands, cmd, world.work), CommandRefusal), cmd


def test_commit_with_nothing_to_commit_makes_no_commit_and_names_the_head(world: World) -> None:  # DLV-AC4, AC 6
    head, count = world.head(), world.count()
    got = routing.finalize(world.ctx("commit"))
    assert got.outcome == "committed" and got.manual_steps == []
    assert world.head() == head and world.count() == count and head in got.reason


def test_commit_with_a_change_only_in_the_state_folder_makes_no_commit(world: World) -> None:  # DLV-AC4, AC 6
    (world.work / ".tempergraph").mkdir()
    (world.work / ".tempergraph" / "x.md").write_text("x\n")
    head = world.head()
    got = routing.finalize(world.ctx("commit"))
    assert got.outcome == "committed" and world.head() == head


def test_commit_works_when_git_ignores_the_state_folder_and_with_no_identity(world: World) -> None:
    # DLV-AC4, AC 6
    (world.work / ".gitignore").write_text(".tempergraph/\n")
    world.commit("ignore")
    world.dirty()
    got = routing.finalize(world.ctx("commit"))
    assert got.outcome == "committed", got
    assert _git(world.work, "log", "-1", "--format=%ae").strip() == "temperspec@localhost"
    assert world.status() == ""


def test_commit_that_is_refused_ends_skipped_and_keeps_the_changes(world: World) -> None:  # DLV-AC5, AC 6
    hook = world.work / ".git" / "hooks" / "pre-commit"
    hook.write_text("#!/bin/sh\nexit 1\n")
    hook.chmod(hook.stat().st_mode | stat.S_IXUSR)
    world.dirty()
    head = world.head()
    got = routing.finalize(world.ctx("commit"))
    assert got.outcome == "skipped" and len(got.manual_steps) == 1 and "by hand" in got.manual_steps[0]
    assert world.head() == head
    assert (world.work / "c.txt").read_text() == "new\n" and (world.work / "a.txt").read_text() == "two\n"
    assert not (world.work / "b.txt").exists()


# -- level none (DLV-B11, DLV-B12) ------------------------------------------------------------------------


@pytest.mark.parametrize("mode", ["worktree", "in_place"])
def test_none_leaves_everything_as_it_was_and_ends_left(world: World, mode: str) -> None:  # DLV-AC6, AC 7
    world.dirty()
    before = (world.head(), world.status(), world.refs(), _git(world.work, "diff", "--cached"),
              (world.work / "a.txt").read_text())
    ctx = world.ctx("none", mode=mode, gh=OPENED)
    got = routing.finalize(ctx)
    assert got.outcome == "left" and got.manual_steps == []
    assert "tg/task-7" in got.reason and mode in got.reason
    assert before == (world.head(), world.status(), world.refs(), _git(world.work, "diff", "--cached"),
                      (world.work / "a.txt").read_text())
    assert _wrote(ctx) == []


# -- the steps commit the same at every level (DLV-B13) ---------------------------------------------------


def test_the_steps_commits_are_the_same_at_every_level(tmp_path: Path) -> None:  # DLV-AC7, AC 7
    logs: dict[str, str] = {}
    counts: dict[str, int] = {}
    for level in LEVELS:
        w = World(tmp_path / level, "tg/task-7")
        for i, unit in enumerate(("triage", "plan"), 1):
            (w.work / f"{unit}.md").write_text(f"{i}\n")
            assert routing.commit_step(SimpleNamespace(
                workdir=w.work, unit=unit, request={"task_id": "t"}, settings={"delivery": level})) == {}
        steps = _git(w.work, "log", "--reverse", "--format=%s", "--name-only")
        w.dirty()
        routing.finalize(w.ctx(level, gh=OPENED))
        counts[level] = w.count()
        logs[level] = steps
        assert _git(w.work, "log", "--reverse", "--format=%s", "--name-only").startswith(steps)
    assert len(set(logs.values())) == 1 and "plan for t" in logs["none"]
    base = counts["none"]
    assert counts == {"pull_request": base, "push": base, "commit": base + 1, "none": base}


# -- a branch name outside the safe set (DLV-B14) ---------------------------------------------------------


@pytest.mark.parametrize("level", LEVELS)
@pytest.mark.parametrize("name", ["bad branch", "-x", "a" * 202, ""])
def test_a_branch_name_outside_the_set_ends_skipped_with_no_command(world: World, level: str, name: str) -> None:
    # DLV-AC8, AC 8
    ctx = world.ctx(level, branch=name, gh=OPENED)
    got = routing.finalize(ctx)
    assert got.outcome == "skipped" and "branch name" in got.reason and ctx.ran == []


@pytest.mark.parametrize(("level", "outcome"), [("pull_request", "opened"), ("push", "pushed"),
                                                ("commit", "committed"), ("none", "left")])
def test_a_branch_name_of_201_characters_takes_the_action_of_its_level(tmp_path: Path, level: str,
                                                                       outcome: str) -> None:  # DLV-AC8, AC 8
    w = World(tmp_path, "a" * 201)
    assert routing.finalize(w.ctx(level, gh=OPENED)).outcome == outcome


# -- the six outcomes (DLV-B15) ---------------------------------------------------------------------------


def test_the_workflow_declares_exactly_the_six_outcomes() -> None:  # DLV-AC9, AC 8
    assert set(SPEC.finalizer_outcomes) == {"opened", "reused", "pushed", "skipped", "committed", "left"}
    assert len(SPEC.finalizer_outcomes) == 6


@pytest.mark.parametrize(("level", "outcome"), [("pull_request", "pushed"), ("push", "pushed"),
                                                ("commit", "committed"), ("none", "left")])
def test_the_engine_records_the_outcome_as_returned_at_each_level(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, level: str, outcome: str) -> None:  # DLV-AC9, AC 8
    w = World(tmp_path, "tg/task-7")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "git").symlink_to(subprocess.run(["which", "git"], capture_output=True, text=True).stdout.strip())
    monkeypatch.setenv("PATH", str(bin_dir))  # no `gh`: the pull request cannot be opened
    ctx = SimpleNamespace(spec=SPEC, task_id="t", thread="temperspec/t", state_root=tmp_path / "state",
                          main_checkout=None, settings={"delivery": level})
    state = {"workspace": {"path": str(w.work), "branch": "tg/task-7", "base_branch": "main", "mode": "worktree"}}
    got = run_finalizer(ctx, state)  # type: ignore[arg-type]
    assert got["outcome"] == outcome, got
    assert "tg/task-7" in got["reason"]


# -- documents and versions (AC 14, AC 15) -----------------------------------------------------------------

PLUGINS = ROOT.parent
ENGINE_PLUGIN = PLUGINS / "tempergraph"


def test_the_readme_states_the_levels_and_never_says_the_last_stage_always_opens_a_pull_request() -> None:  # AC 14
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "\n### Where a run ends\n" in text
    section = text.split("\n### Where a run ends\n", 1)[1].split("\n## ", 1)[0].split("\n### ", 1)[0]
    for level in LEVELS:
        assert f"`{level}`" in section, level
    for outcome in ("opened", "pushed", "committed", "left"):
        assert outcome in section, outcome
    assert "run.worktree.cleanup" in section and "on_finish" in section
    assert "shared branch" in section
    for line in text.splitlines():
        low = line.lower()
        if "last stage" in low:
            assert "always" not in low or "pull request" not in low, line
    assert "Pushes the branch and opens a draft pull request, or reuses" not in text


def test_both_versions_and_their_change_notes_agree() -> None:  # AC 15
    import json
    import re
    engine = ENGINE_PLUGIN / "engine"
    data = engine / "src/tempergraph/data"
    version = json.loads((data / "release.json").read_text())["engine_version"]
    assert json.loads((ENGINE_PLUGIN / ".claude-plugin" / "plugin.json").read_text())["version"] == version
    assert re.search(rf'^version = "{re.escape(version)}"', (engine / "pyproject.toml").read_text(), re.M)
    assert f'ENGINE_VERSION = "{version}"' in (engine / "src/tempergraph/constants.py").read_text()
    assert (data / f"changelog/{version}.json").is_file()
    note = json.loads((data / "changelog/0.6.0.json").read_text())
    assert note["engine_version"] == "0.6.0"
    assert any(e["kind"] == "added" for e in note["entries"])
    current = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())["version"]
    assert (ROOT / f"changes/{current}.json").is_file()  # the package's version has its change notes
    pkg = json.loads((ROOT / "changes/0.5.0.json").read_text())
    assert pkg["version"] == "0.5.0" and pkg["entries"]
