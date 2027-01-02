"""The CI source reads a run of the CI that already holds the commit (spec `ci-suite-results`).

`World` is the stand-in the other CI-source tests import: a scratch git repository with a bare local remote, a fake
program `gh` on a `PATH` of the test's own folder (it reads and writes one JSON state file) and a copy of the CI source
under `.github/`. No test reaches a network. The comments name the spec criterion and the criterion of the task
(`AC <n>`) that each test proves.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import zlib
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from tests.conftest import REPO_ROOT
from tests.test_ci_suite_source_declaration import (
    DECLARATION,
    PROGRAM,
    engine_command,
    load_program,
    package_commands,
    package_jobs,
    site_command,
)

CI_TEXT = (REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
ENGINE = engine_command()
SITE = site_command()
PACKAGES = package_commands()
SUITE_JOBS = [f"suite ({py}, {n}/3)" for py in ("3.11", "3.12") for n in (1, 2, 3)]
PACKAGE_JOBS = [job for command in PACKAGES for job in package_jobs(command)]
OTHER_JOBS = ["lint", "engine (3.11)", "engine (3.12)", "monitor"]
ALL_JOBS = SUITE_JOBS + PACKAGE_JOBS + ["site"] + OTHER_JOBS
ZEROS = "0" * 40
REPOSITORY = "dbr0vskyi/tempergraph"
PUSH_LINE = (
    'PUSH_URLS = (f"https://github.com/{REPOSITORY}.git", f"git@github.com:{REPOSITORY}.git")')

GH_SCRIPT = r'''#!__PYTHON__
import json
import re
import subprocess
import sys

STATE = "__STATE__"
REMOTE = "__REMOTE__"
FIELDS = ("databaseId", "headSha", "event", "status", "conclusion", "createdAt", "url")
REPO = "__REPO__"
state = json.load(open(STATE))
args = sys.argv[1:]
state["calls"].append(args)


def save():
    json.dump(state, open(STATE, "w"))


def opt(name):
    return args[args.index(name) + 1] if name in args else None


verb = " ".join(args[:2])
if args[:1] == ["api"]:
    # the host's interface for one job's log: the repository is named in the path, not by `-R`; the log is given once
    # the job has a conclusion, whether or not its run has ended, in the host's own line format (a byte order mark
    # before the first time stamp, a time stamp before each line, no job or step column)
    found_path = re.fullmatch(r"repos/([^/]+/[^/]+)/actions/jobs/(\d+)/logs", args[1] if len(args) > 1 else "")
    if found_path is None or found_path.group(1) != REPO:
        state.setdefault("no_repo", []).append(args)
        save()
        sys.stderr.write("no repository\n")
        sys.exit(1)
    found = None
    for run in state["runs"]:
        for j in run["jobs"]:
            if str(j["databaseId"]) == found_path.group(2):
                found = j
    state.setdefault("log_calls", []).append(found_path.group(2))
    save()
    if found is None or not found.get("conclusion") or found.get("log_refused"):
        sys.stderr.write("no log\n")
        sys.exit(1)
    text = "".join(("\ufeff" if i == 0 else "") + "2026-01-01T00:00:%02d.1234567Z " % (i % 60) + line + "\n"
                   for i, line in enumerate(found.get("log", "").splitlines()))
    data = text.encode()
    if found.get("log_size") and found["log_size"] > len(data):
        data += b"#" * (found["log_size"] - len(data) - 1) + b"\n"
    sys.stdout.buffer.write(data)
    sys.exit(0)
if opt("-R") != REPO:  # the program names its repository on every call and never leaves it to a remote
    state.setdefault("no_repo", []).append(args)
    save()
    sys.stderr.write("no repository\n")
    sys.exit(1)
if "*" in state.get("refuse", []) or verb in state.get("refuse", []):
    save()
    sys.stderr.write("refused\n")
    sys.exit(1)
if verb in state.get("garble", []):
    save()
    print("this is not json")
    sys.exit(0)
if verb == "run list":
    commit, branch = opt("--commit"), opt("--branch")
    out = []
    for r in state["runs"]:
        if (commit and r["headSha"] == commit) or (branch and r.get("branch") == branch):
            row = {k: r[k] for k in FIELDS if k != "url"}
            row["url"] = r.get("url") or "https://github.com/" + REPO + "/actions/runs/" + str(r["databaseId"])
            out.append(row)
    save()
    print(json.dumps(out))
elif verb == "run view" and "--job" in args:
    # the host refuses the log of a job through the run view while the run works; the program does not use it
    save()
    sys.stderr.write("run is still in progress: logs will be available when it is complete\n")
    sys.exit(1)
elif verb == "run view":
    run = next(r for r in state["runs"] if str(r["databaseId"]) == args[2])
    if run.get("done_after_views") is not None:  # a run that ends after that many looks
        run["done_after_views"] -= 1
        if run["done_after_views"] < 0:
            run["status"], run["conclusion"], run["done_after_views"] = "completed", "success", None
    status, conclusion = run["status"], run["conclusion"]
    if run.get("in_progress_views", 0) > 0:
        run["in_progress_views"] -= 1
        status, conclusion = "in_progress", None
    save()
    # the reply of the host holds no log: a job's `log`, `log_refused` and `log_size` are read by the log request only
    jobs = [{k: v for k, v in j.items() if k not in ("log", "log_refused", "log_size")} for j in run["jobs"]]
    if status != "completed" and not run.get("jobs_ended"):  # a run on its way shows no job conclusion
        jobs = [dict(j, conclusion="") for j in jobs]
    print(json.dumps({"status": status, "conclusion": conclusion, "headSha": run["headSha"],
                      "url": run.get("view_url") or run.get("url") or "https://github.com/" + REPO + "/actions/runs/" + str(run["databaseId"]),
                      "jobs": jobs}))
elif verb == "run cancel":
    run = next(r for r in state["runs"] if str(r["databaseId"]) == args[2])
    state.setdefault("cancelled", []).append(run["databaseId"])
    run["status"], run["conclusion"] = "completed", "cancelled"
    save()
elif verb == "workflow run":
    ref = opt("--ref")
    state["changes"].append("workflow run " + ref)
    ask = state.get("ask")
    if ask is not None:
        sha = ask.get("headSha") or subprocess.run(
            ["git", "--git-dir", REMOTE, "rev-parse", "refs/heads/" + ref], capture_output=True, text=True
        ).stdout.strip()
        state["runs"].append(dict(ask, headSha=sha, branch=ref, databaseId=900 + len(state["runs"])))
    save()
else:
    state["changes"].append("other " + " ".join(args))
    save()
    sys.exit(1)
'''

PRE_RECEIVE = '''#!__PYTHON__
import os
import sys

root = "__ROOT__"
lines = [line.split() for line in sys.stdin.read().splitlines()]
if os.path.exists(root + "/refuse_push"):
    sys.exit(1)
if os.path.exists(root + "/fail_delete_once") and any(set(new) == {"0"} for _, new, _ in lines):
    os.remove(root + "/fail_delete_once")
    sys.exit(1)
'''

POST_RECEIVE = '''#!__PYTHON__
import sys

with open("__ROOT__/ref_log", "a") as log:
    for line in sys.stdin.read().splitlines():
        old, new, ref = line.split()
        kind = "deleted" if set(new) == {"0"} else "created" if set(old) == {"0"} else "updated"
        log.write(kind + " " + ref + " " + new + "\\n")
'''


@dataclass
class Result:
    code: int
    answer: dict[str, Any] | None
    out: str
    err: str


def last_json(out: str) -> dict[str, Any] | None:
    lines = [ln for ln in out.splitlines() if ln.strip()]
    if not lines:
        return None
    try:
        got = json.loads(lines[-1])
    except ValueError:
        return None
    return got if isinstance(got, dict) else None


def job_id(name: str) -> int:
    return 5000 + zlib.crc32(name.encode()) % 900_000


def job(name: str, conclusion: str | None = "success", status: str = "completed", **extra: Any) -> dict[str, Any]:
    return {"name": name, "databaseId": job_id(name), "status": status, "conclusion": conclusion, **extra}


def all_jobs(conclusions: dict[str, str | None] | None = None, drop: tuple[str, ...] = (),
             extra: dict[str, dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """The jobs of a run; `extra` holds for a job its `log`, `log_refused` or `log_size` (what the stand-in gives for
    the job's log)."""
    got = conclusions or {}
    return [job(n, got.get(n, "success"), **(extra or {}).get(n, {})) for n in ALL_JOBS if n not in drop]


class FakeClock:
    def __init__(self) -> None:
        self.t = 1000.0

    def now(self) -> float:
        return self.t

    def sleep(self, seconds: float) -> None:
        self.t += seconds


class World:
    def __init__(self, root: Path, *, remote: bool = True, gh: bool = True) -> None:
        self.root = root
        self.repo = root / "repo"
        self.remote = root / "remote.git"
        self.bin = root / "bin"
        self.home = root / "home"
        self.state_file = root / "state.json"
        self.n = 0
        for folder in (self.repo, self.bin, self.home):
            folder.mkdir(parents=True)
        self.git_env = {**os.environ, "HOME": str(self.home), "GIT_CONFIG_NOSYSTEM": "1",
                        "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
                        "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}
        self.git("init", "-q", "-b", "main", cwd=self.repo)
        self.put(".github/workflows/ci.yml", CI_TEXT)
        self.put("README.md", "scratch\n")
        # the program reads the declared form of a test name from the file of commands of the layout it starts in
        self.put("tempergraph.commands.json", (REPO_ROOT / "tempergraph.commands.json").read_text(encoding="utf-8"))
        text = PROGRAM.read_text(encoding="utf-8")
        assert PUSH_LINE in text
        # the program pushes to its one pinned address: the tests give it a local bare repository instead
        (self.repo / ".github" / "ci-suite-source.py").write_text(
            text.replace(PUSH_LINE, f"PUSH_URLS = ({str(self.remote)!r},)"), encoding="utf-8")
        self.sha = self.commit("first")
        self.state: dict[str, Any] = {"runs": [], "calls": [], "changes": [], "refuse": [], "garble": [],
                                      "ask": None}
        self.save()
        real_git = shutil.which("git")
        assert real_git
        (self.bin / "git").symlink_to(real_git)
        if gh:
            script = self.bin / "gh"
            script.write_text(GH_SCRIPT.replace("__PYTHON__", sys.executable).replace("__STATE__", str(self.state_file))
                              .replace("__REMOTE__", str(self.remote))
                              .replace("__REPO__", REPOSITORY))
            script.chmod(0o755)
        if remote:
            self.git("init", "-q", "--bare", str(self.remote), cwd=root)
            for name, text in (("pre-receive", PRE_RECEIVE), ("post-receive", POST_RECEIVE)):
                hook = self.remote / "hooks" / name
                hook.write_text(text.replace("__PYTHON__", sys.executable).replace("__ROOT__", str(root)))
                hook.chmod(0o755)
            self.git("remote", "add", "origin", str(self.remote), cwd=self.repo)
            self.git("push", "-q", "origin", "main", cwd=self.repo)
            (root / "ref_log").unlink(missing_ok=True)

    # -- the scratch repository

    def git(self, *args: str, cwd: Path | None = None) -> str:
        done = subprocess.run(["git", "-c", "commit.gpgsign=false", *args], cwd=cwd or self.repo, env=self.git_env,
                              capture_output=True, text=True, check=True)
        return done.stdout.strip()

    def put(self, rel: str, text: str) -> None:
        path = self.repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def commit(self, message: str) -> str:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)
        return self.git("rev-parse", "HEAD")

    def commit_with(self, rel: str, text: str) -> str:
        """A new commit that holds `text` at `rel`; the base layout's files stay as they are."""
        self.put(rel, text)
        sha = self.commit("change " + rel)
        if rel == ".github/workflows/ci.yml":
            self.put(rel, CI_TEXT)
        return sha

    def commit_without_workflow(self) -> str:
        (self.repo / ".github" / "workflows" / "ci.yml").unlink()
        sha = self.commit("drop the workflow")
        self.put(".github/workflows/ci.yml", CI_TEXT)
        return sha

    # -- the stand-in

    def save(self) -> None:
        self.state_file.write_text(json.dumps(self.state))

    def load(self) -> dict[str, Any]:
        loaded: dict[str, Any] = json.loads(self.state_file.read_text())
        return loaded

    def add_run(self, *, sha: str | None = None, event: str = "push", status: str = "completed",
                conclusion: str | None = "success", jobs: list[dict[str, Any]] | None = None,
                branch: str | None = None, url: str | None = None, jobs_ended: bool = False) -> int:
        self.n += 1
        rid = 100 + self.n
        self.state["runs"].append({
            "databaseId": rid, "headSha": sha or self.sha, "event": event, "status": status,
            "conclusion": conclusion, "createdAt": f"2026-01-01T00:00:{self.n:02d}Z",
            "jobs": all_jobs() if jobs is None else jobs, "branch": branch, "jobs_ended": jobs_ended,
            **({"url": url} if url else {})})
        self.save()
        return rid

    def set_ask(self, run: dict[str, Any] | None) -> None:
        """The run the stand-in creates when a run is asked for on a ref: its fields, or None for no run."""
        self.state["ask"] = None if run is None else {
            "event": "workflow_dispatch", "status": "completed", "conclusion": "success",
            "createdAt": "2026-02-01T00:00:00Z", "jobs": all_jobs(), **run}
        self.save()

    def refuse(self, *verbs: str) -> None:
        self.state["refuse"] = list(verbs)
        self.save()

    def garble(self, *verbs: str) -> None:
        self.state["garble"] = list(verbs)
        self.save()

    def state_calls_without_repository(self) -> list[list[str]]:
        """Calls that the stand-in refused because they named no repository or another one."""
        return list(self.load().get("no_repo", []))

    def calls(self) -> list[list[str]]:
        return list(self.load()["calls"])

    def changes(self) -> list[str]:
        return list(self.load()["changes"])

    def made_refs(self) -> list[str]:
        if not self.remote.exists():
            return []
        out = self.git("for-each-ref", "--format=%(refname)", "refs/heads/tg-ask/", cwd=self.remote)
        return out.splitlines()

    def all_refs(self) -> list[str]:
        if not self.remote.exists():
            return []
        return self.git("for-each-ref", "--format=%(refname) %(objectname)", cwd=self.remote).splitlines()

    def ref_log(self) -> list[str]:
        log = self.root / "ref_log"
        return log.read_text().splitlines() if log.exists() else []

    def refuse_pushes(self) -> None:
        (self.root / "refuse_push").write_text("")

    def fail_first_delete(self) -> None:
        (self.root / "fail_delete_once").write_text("")

    # -- starting the program

    def env(self, command: str, seconds: int | str, commit: str | None) -> dict[str, str]:
        return {"PATH": str(self.bin), "HOME": str(self.home), "TEMPERGRAPH_OUTSIDE_COMMAND": command,
                "TEMPERGRAPH_OUTSIDE_COMMIT": commit or self.sha, "TEMPERGRAPH_OUTSIDE_SECONDS": str(seconds)}

    def ask(self, command: str, seconds: int | str = 3000, commit: str | None = None,
            folder: Path | None = None) -> Result:
        """Run the copy of the program as the engine does: a subprocess with the three variables."""
        where = folder or self.repo
        done = subprocess.run([sys.executable, str(where / ".github" / "ci-suite-source.py")], cwd=where,
                              env=self.env(command, seconds, commit), capture_output=True, text=True, timeout=120)
        return Result(done.returncode, last_json(done.stdout), done.stdout, done.stderr)

    def call_main(self, command: str, seconds: int, clock: FakeClock, *, commit: str | None = None,
                  sleep: Callable[[float], None] | None = None, poll: float | None = None) -> Result:
        """Run `main` in this process with an injected clock and sleep (and a poll interval of the test's own)."""
        import contextlib
        import io

        program = load_program()
        program.PUSH_URLS = (str(self.remote),)  # never the real addresses
        if poll is not None:
            program.POLL_S = poll
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = program.main([], self.env(command, seconds, commit), now=clock.now, sleep=sleep or clock.sleep,
                                top=self.repo)
        return Result(code, last_json(out.getvalue()), out.getvalue(), "")


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


def expect_word(res: Result, w: World, command: str, word: str) -> None:
    assert res.code == 0, res.err
    assert res.answer is not None, res.out
    assert res.answer["commit"] == w.sha and res.answer["command"] == command
    assert res.answer["finished"] is False and res.answer["exit_code"] is None
    assert res.answer["output"] == "" and res.answer["tail"] == word, res.answer
    assert res.answer["seconds"] >= 0


def expect_exit(res: Result, w: World, command: str, exit_code: int) -> None:
    assert res.code == 0, res.err
    assert res.answer is not None, res.out
    assert res.answer["commit"] == w.sha and res.answer["command"] == command
    assert res.answer["finished"] is True and res.answer["exit_code"] == exit_code, res.answer
    assert res.answer["seconds"] >= 0


# -- CIS-AC2: the form of every answer ------------------------------------------------------------------------------


def _pass(w: World) -> tuple[str, str | int]:
    w.add_run()
    return ENGINE, 0


def _fail(w: World) -> tuple[str, str | int]:
    w.add_run(conclusion="failure", jobs=all_jobs({SUITE_JOBS[0]: "failure"}))
    return ENGINE, 1


def _cancelled(w: World) -> tuple[str, str | int]:
    w.add_run(conclusion="cancelled")
    return ENGINE, "run cancelled"


def _missing(w: World) -> tuple[str, str | int]:
    w.add_run(jobs=all_jobs(drop=("site",)))
    return SITE, "job missing"


def _skipped(w: World) -> tuple[str, str | int]:
    w.add_run(jobs=all_jobs({SUITE_JOBS[1]: "skipped"}))
    return ENGINE, "job skipped"


def _package(w: World) -> tuple[str, str | int]:
    w.add_run()
    return PACKAGES[0], 0


def _package_fail(w: World) -> tuple[str, str | int]:
    w.add_run(conclusion="failure", jobs=all_jobs({package_jobs(PACKAGES[0])[0]: "failure"}))
    return PACKAGES[0], 1


def _differs(w: World) -> tuple[str, str | int]:
    w.sha = w.commit_with(".github/workflows/ci.yml", CI_TEXT + "#")
    return ENGINE, "CI file differs"


def _not_suite(w: World) -> tuple[str, str | int]:
    return ENGINE + " tests/test_x.py", "not a suite command"


def _unavailable(w: World) -> tuple[str, str | int]:
    w.refuse("*")
    return ENGINE, "host unavailable"


SCENARIOS: dict[str, Callable[[World], tuple[str, str | int]]] = {
    "pass": _pass, "fail": _fail, "cancelled": _cancelled, "missing": _missing, "skipped": _skipped,
    "package suite": _package, "package fail": _package_fail, "differs": _differs, "not a suite command": _not_suite,
    "host unavailable": _unavailable,
}


@pytest.mark.parametrize("name", sorted(SCENARIOS))
def test_every_answer_is_one_json_line_that_names_the_commit_and_the_command(world: World, name: str) -> None:
    # CIS-AC2, AC 2, AC 3
    command, want = SCENARIOS[name](world)
    res = world.ask(command)
    if isinstance(want, int):
        expect_exit(res, world, command, want)
    else:
        expect_word(res, world, command, want)


def test_a_commit_with_no_remote_and_no_tool_is_left_to_the_machine_by_a_word(tmp_path: Path) -> None:
    # CIS-AC2, AC 3
    w = World(tmp_path, remote=False, gh=False)
    expect_word(w.ask(ENGINE), w, ENGINE, "host unavailable")


# -- CIS-AC3: a command that is not a whole suite -----------------------------------------------------------------


@pytest.mark.parametrize("suffix", [" tests/test_x.py", " -k name", " --shard 1/3", " tests/test_x.py::test_a"])
def test_a_suite_command_with_a_file_a_selection_or_an_option_is_not_asked_of_the_ci(world: World, suffix: str) -> None:
    # CIS-AC3, AC 3
    world.add_run()
    command = ENGINE + suffix
    expect_word(world.ask(command), world, command, "not a suite command")
    assert world.calls() == [] and world.all_refs() == [f"refs/heads/main {world.sha}"]


@pytest.mark.parametrize("command", ["ruff check src", "pytest", "", "   ", "cd site && python -m pytest ; ls"])
def test_another_tool_or_an_empty_command_is_not_asked_of_the_ci(world: World, command: str) -> None:
    # CIS-AC3, AC 3
    expect_word(world.ask(command), world, command, "not a suite command")
    assert world.calls() == [] and world.made_refs() == []


@pytest.mark.parametrize("command", [ENGINE, SITE, *PACKAGES])
def test_each_mapped_suite_command_of_the_file_is_read_from_the_ci(world: World, command: str) -> None:
    # CIS-AC3, CIS-AC18, AC 1, AC 3, AC 6
    world.add_run()
    res = world.ask(command)
    expect_exit(res, world, command, 0)
    assert world.calls()


# -- CIS-AC4: which runs are read ---------------------------------------------------------------------------------


@pytest.mark.parametrize("event", ["push", "workflow_dispatch"])
def test_an_ended_run_of_a_push_or_a_manual_dispatch_is_read_with_no_push_and_no_request(
        world: World, event: str) -> None:
    # CIS-AC4, AC 2
    world.add_run(event=event)
    expect_exit(world.ask(ENGINE), world, ENGINE, 0)
    assert world.made_refs() == [] and world.ref_log() == [] and world.changes() == []
    assert all(call[:2] == ["run", "list"] or call[:2] == ["run", "view"] for call in world.calls())


def test_of_two_ended_runs_the_one_created_later_decides(world: World) -> None:
    # CIS-AC4, AC 2
    world.add_run(conclusion="failure", jobs=all_jobs({SUITE_JOBS[0]: "failure"}))
    world.add_run()
    expect_exit(world.ask(ENGINE), world, ENGINE, 0)
    other = World(world.root / "other")
    other.add_run()
    other.add_run(conclusion="failure", jobs=all_jobs({SUITE_JOBS[0]: "failure"}))
    expect_exit(other.ask(ENGINE), other, ENGINE, 1)


def test_a_run_of_a_pull_request_is_not_read(world: World) -> None:
    # CIS-AC4, AC 2
    world.add_run(event="pull_request")
    world.set_ask({"conclusion": "failure", "jobs": all_jobs({SUITE_JOBS[0]: "failure"})})
    expect_exit(world.ask(ENGINE), world, ENGINE, 1)
    assert world.changes() == [f"workflow run {world.ref_log()[0].split()[1].removeprefix('refs/heads/')}"]


# -- CIS-AC6: the jobs of one command -----------------------------------------------------------------------------


def test_each_command_is_answered_from_the_jobs_that_run_its_tests(world: World) -> None:
    # CIS-AC6, AC 2
    world.add_run(conclusion="failure", jobs=all_jobs({"site": "failure", "lint": "failure", "monitor": "failure"}))
    expect_exit(world.ask(ENGINE), world, ENGINE, 0)
    expect_exit(world.ask(SITE), world, SITE, 1)


# -- CIS-AC7: pass, fail, failure not attributable -----------------------------------------------------------------


def test_a_failed_job_that_runs_only_the_commands_tests_is_a_fail_and_a_shared_job_is_not_attributed(
        world: World) -> None:
    # CIS-AC6, CIS-AC7, AC 2, AC 3, AC 4
    world.add_run(conclusion="failure", jobs=all_jobs({SUITE_JOBS[4]: "failure"}))
    expect_exit(world.ask(ENGINE), world, ENGINE, 1)
    for package in PACKAGES:  # a red engine job says nothing about a package's command
        expect_exit(world.ask(package), world, package, 0)
    # the log of the failed engine job is asked for by the host's interface for one job's log (first word `api`, the
    # repository in the path), which is a read like the two verbs
    assert all(call[:2] == ["run", "list"] or call[:2] == ["run", "view"]
               or (call[:1] == ["api"] and call[1].endswith("/logs")) for call in world.calls())
    expect_exit(world.ask(SITE), world, SITE, 0)


def test_the_same_run_with_the_shared_job_succeeded_is_a_pass_for_every_command(world: World) -> None:
    # CIS-AC7, AC 2, AC 7
    world.add_run()
    for command in (ENGINE, SITE, *PACKAGES):
        expect_exit(world.ask(command), world, command, 0)


# -- CIS-AC8: the CI file at the commit ---------------------------------------------------------------------------


def test_a_commit_whose_ci_file_differs_by_one_character_is_left_to_the_machine_with_no_request(world: World) -> None:
    # CIS-AC8, AC 3
    at = CI_TEXT.index("timeout-minutes: ") + len("timeout-minutes: ")  # whatever number stands there today
    changed = CI_TEXT[:at] + ("2" if CI_TEXT[at] == "1" else "1") + CI_TEXT[at + 1:]
    assert sum(a != b for a, b in zip(CI_TEXT, changed, strict=True)) == 1
    world.sha = world.commit_with(".github/workflows/ci.yml", changed)
    world.add_run()
    expect_word(world.ask(ENGINE), world, ENGINE, "CI file differs")
    assert world.calls() == [] and world.made_refs() == [] and world.ref_log() == []


def test_a_commit_whose_ci_file_cannot_be_read_is_left_to_the_machine(world: World) -> None:
    # CIS-AC8, AC 3
    world.sha = world.commit_without_workflow()
    expect_word(world.ask(ENGINE), world, ENGINE, "CI file differs")
    assert world.calls() == [] and world.ref_log() == []


def test_a_commit_that_changes_another_file_only_is_read_from_the_ci(world: World) -> None:
    # CIS-AC8, AC 2
    world.sha = world.commit_with("docs/note.md", "text\n")
    world.add_run()
    expect_exit(world.ask(ENGINE), world, ENGINE, 0)


# -- CIS-AC9: cancelled, missing, skipped ------------------------------------------------------------------------


def test_a_cancelled_run_and_a_run_with_one_cancelled_job_are_run_cancelled(world: World) -> None:
    # CIS-AC9, AC 3, AC 7
    world.add_run(conclusion="cancelled")
    expect_word(world.ask(ENGINE), world, ENGINE, "run cancelled")
    other = World(world.root / "other")
    other.add_run(conclusion="failure", jobs=all_jobs({SUITE_JOBS[3]: "cancelled"}))
    expect_word(other.ask(ENGINE), other, ENGINE, "run cancelled")
    third = World(world.root / "third")
    third.add_run(conclusion="cancelled", jobs=all_jobs())
    expect_word(third.ask(ENGINE), third, ENGINE, "run cancelled")


def test_a_run_without_a_job_of_the_command_is_job_missing(world: World) -> None:
    # CIS-AC9, AC 3, AC 7
    world.add_run(jobs=all_jobs(drop=tuple(SUITE_JOBS)))
    expect_word(world.ask(ENGINE), world, ENGINE, "job missing")
    other = World(world.root / "other")
    other.add_run(jobs=all_jobs(drop=(SUITE_JOBS[5],)))
    expect_word(other.ask(ENGINE), other, ENGINE, "job missing")


def test_a_skipped_job_of_the_command_is_job_skipped_and_another_commands_skipped_job_is_not_read(
        world: World) -> None:
    # CIS-AC9, AC 3, AC 7
    world.add_run(jobs=all_jobs({SUITE_JOBS[0]: "skipped"}))
    expect_word(world.ask(ENGINE), world, ENGINE, "job skipped")
    expect_exit(world.ask(SITE), world, SITE, 0)


# -- CIS-AC16: the order of the words ------------------------------------------------------------------------------


def test_when_several_conditions_hold_the_first_in_the_fixed_order_decides(world: World) -> None:
    # CIS-AC16, AC 3
    world.add_run(conclusion="failure", jobs=all_jobs({SUITE_JOBS[0]: "failure", SUITE_JOBS[1]: "skipped"}))
    expect_word(world.ask(ENGINE), world, ENGINE, "job skipped")
    other = World(world.root / "other")
    other.add_run(conclusion="cancelled", jobs=all_jobs(drop=("site",)))
    expect_word(other.ask(SITE), other, SITE, "run cancelled")
    third = World(world.root / "third")
    third.sha = third.commit_with(".github/workflows/ci.yml", CI_TEXT + "\n")
    third.add_run()
    expect_word(third.ask(ENGINE), third, ENGINE, "CI file differs")
    expect_word(third.ask(ENGINE + " -x"), third, ENGINE + " -x", "not a suite command")


# -- CSA-AC5 to CSA-AC7: the text of a fail ----------------------------------------------------------------------


def lines_of(res: Result) -> list[str]:
    assert res.answer is not None
    return str(res.answer["tail"]).splitlines()


def tid(x: str) -> str:
    """The id of a test of a command's folder, as a log names it."""
    return f"tests/test_{x}.py::test_{x}"


def failed_log(*ids: str, noise: tuple[str, ...] = ()) -> dict[str, Any]:
    """The log of a failed job: what pytest prints, the short summary holding one `FAILED <id>` line for each id."""
    lines = ["= FAILURES =", "E   AssertionError: assert 1 == 2", "= short test summary info =", *noise,
             *[f"FAILED {i} - AssertionError: assert 1 == 2" for i in ids], f"= {len(ids)} failed, 5 passed in 1.2s ="]
    return {"log": "\n".join(lines)}


def names_pattern(command: str) -> str:
    return str(DECLARATION["test_file_failures"][command]["pattern"])


def test_the_jobs_that_did_not_succeed_end_the_text_of_a_fail(world: World) -> None:
    # CSA-AC6, CSA-B9, AC 4
    world.add_run(conclusion="failure", jobs=all_jobs({SUITE_JOBS[0]: "failure"}, extra={SUITE_JOBS[0]: failed_log(tid("a"))}))
    first = lines_of(world.ask(ENGINE))
    assert first[len(SUITE_JOBS) - 1] == f"{SUITE_JOBS[0]}: failure"
    assert first[len(SUITE_JOBS):] == [f"FAILED {tid('a')}", "1 failed test"] and len(first) == len(SUITE_JOBS) + 2
    other = World(world.root / "other")
    other.add_run(conclusion="failure", jobs=all_jobs(
        {SUITE_JOBS[1]: "failure", SUITE_JOBS[4]: "failure"},
        extra={SUITE_JOBS[1]: failed_log(tid("a")), SUITE_JOBS[4]: failed_log(tid("b"))}))
    two = lines_of(other.ask(ENGINE))
    assert two[len(SUITE_JOBS) - 2:len(SUITE_JOBS)] == [f"{SUITE_JOBS[1]}: failure", f"{SUITE_JOBS[4]}: failure"]
    assert all(line.endswith(": success") for line in two[:len(SUITE_JOBS) - 2])
    assert two[len(SUITE_JOBS):] == [f"FAILED {tid('a')}", f"FAILED {tid('b')}", "2 failed tests"]


# -- CIS-AC18: a package's command ---------------------------------------------------------------------------------


@pytest.mark.parametrize("command", PACKAGES)
def test_a_red_package_job_fails_that_command_only_and_the_text_ends_with_the_count(
        world: World, command: str) -> None:
    # CIS-AC18, CSA-AC5, CSA-AC7, CIS-AC14, AC 3, AC 4, AC 6
    bad, good = package_jobs(command)
    world.add_run(conclusion="failure", jobs=all_jobs({bad: "failure"}, extra={bad: failed_log(tid("p"))}))
    res = world.ask(command)
    expect_exit(res, world, command, 1)
    assert lines_of(res) == [f"{good}: success", f"{bad}: failure", f"FAILED {tid('p')}", "1 failed test"]
    assert res.answer is not None and res.answer["output"] == res.answer["tail"]
    assert re.search(names_pattern(command), lines_of(res)[-1])
    for other in (ENGINE, SITE, *[c for c in PACKAGES if c != command]):
        passing = world.ask(other)
        expect_exit(passing, world, other, 0)
        assert not any(re.search(names_pattern(other), line) for line in lines_of(passing)), other


@pytest.mark.parametrize("command", PACKAGES)
def test_two_red_package_jobs_are_both_counted(world: World, command: str) -> None:
    # CSA-AC7, CSA-AC6, AC 4, AC 6
    first, second = package_jobs(command)
    world.add_run(conclusion="failure", jobs=all_jobs({first: "failure", second: "timed_out"},
                                                      extra={first: failed_log(tid("a")), second: failed_log(tid("b"))}))
    res = world.ask(command)
    expect_exit(res, world, command, 1)
    assert lines_of(res) == [f"{first}: failure", f"{second}: timed_out", f"FAILED {tid('a')}", f"FAILED {tid('b')}",
                             "2 failed tests"]


def test_a_fail_of_the_engines_or_the_sites_suite_holds_no_count_of_jobs(world: World) -> None:
    # CSA-AC7, AC 4, AC 6: the line that counts is a count of tests, for every command, and no count of jobs
    world.add_run(conclusion="failure", jobs=all_jobs(
        {SUITE_JOBS[0]: "failure", "site": "failure"}, extra={SUITE_JOBS[0]: failed_log(tid("a")), "site": failed_log(tid("s"))}))
    for command in (ENGINE, SITE):
        res = world.ask(command)
        expect_exit(res, world, command, 1)
        assert not any("failed job" in line for line in lines_of(res)), command
        assert lines_of(res)[-1] == "1 failed test", command


def _followed_by_an_option(w: World, command: str) -> str:
    w.add_run()
    return command + " -x"


def _ci_file_changed(w: World, command: str) -> str:
    w.sha = w.commit_with(".github/workflows/ci.yml", CI_TEXT + "#")
    return command


def _push_refused(w: World, command: str) -> str:
    w.refuse_pushes()
    return command


def _host_refuses(w: World, command: str) -> str:
    w.refuse("*")
    return command


def _no_run_started(w: World, command: str) -> str:
    w.set_ask(None)
    return command


def _asked_run_never_ends(w: World, command: str) -> str:
    w.set_ask({"status": "in_progress", "conclusion": None})
    return command


def _run_cancelled(w: World, command: str) -> str:
    w.add_run(conclusion="cancelled")
    return command


def _one_job_absent(w: World, command: str) -> str:
    w.add_run(jobs=all_jobs(drop=(package_jobs(command)[1],)))
    return command


def _one_job_skipped(w: World, command: str) -> str:
    w.add_run(jobs=all_jobs({package_jobs(command)[0]: "skipped"}))
    return command


def _asked_run_of_another_head(w: World, command: str) -> str:
    w.set_ask({"headSha": "1" * 40})
    return command


PACKAGE_WORDS: dict[str, Callable[[World, str], str]] = {
    "not a suite command": _followed_by_an_option, "CI file differs": _ci_file_changed,
    "not pushable": _push_refused, "host unavailable": _host_refuses, "no answer in time": _no_run_started,
    "job still running": _asked_run_never_ends, "run cancelled": _run_cancelled, "job missing": _one_job_absent,
    "job skipped": _one_job_skipped, "other commit": _asked_run_of_another_head,
}


@pytest.mark.parametrize("command", PACKAGES)
@pytest.mark.parametrize("word", sorted(PACKAGE_WORDS))
def test_a_package_command_gets_each_fail_safe_word_it_can(world: World, word: str, command: str) -> None:
    # CIS-AC18, AC 3, AC 6
    asked = PACKAGE_WORDS[word](world, command)
    expect_word(world.call_main(asked, 20, FakeClock()), world, asked, word)


@pytest.mark.parametrize("command", PACKAGES)
def test_a_run_made_by_a_workflow_file_without_the_package_jobs_is_job_missing(world: World, command: str) -> None:
    # CIS-AC18, AC 3, AC 6: the jobs of every other command succeeded, and no job of another package stands in
    world.add_run(jobs=all_jobs(drop=tuple(PACKAGE_JOBS)))
    expect_word(world.ask(command), world, command, "job missing")
    expect_exit(world.ask(ENGINE), world, ENGINE, 0)
    expect_exit(world.ask(SITE), world, SITE, 0)
    other = World(world.root / "other")
    other.add_run(jobs=all_jobs(drop=tuple(package_jobs(command))))
    expect_word(other.ask(command), other, command, "job missing")
    only_first = World(world.root / "first")
    only_first.add_run(jobs=all_jobs(drop=(package_jobs(command)[0],)))
    expect_word(only_first.ask(command), only_first, command, "job missing")


@pytest.mark.parametrize("conclusion", ["neutral", "action_required", "stale", "startup_failure", "timed_out",
                                        "failure"])
@pytest.mark.parametrize("command", PACKAGES)
def test_only_a_success_of_every_job_of_a_package_command_is_a_pass(
        world: World, command: str, conclusion: str) -> None:
    # CIS-AC18, AC 3, AC 4, AC 6
    world.add_run(conclusion="failure", jobs=all_jobs({package_jobs(command)[1]: conclusion}))
    res = world.ask(command)
    assert res.answer is not None and res.answer["exit_code"] == 1, res.answer


def test_the_words_a_package_command_is_tried_with_are_all_but_the_one_no_job_of_it_can_give() -> None:
    # CIS-AC18, AC 6: each job of a package's command runs that command alone
    assert set(load_program().WORDS) - set(PACKAGE_WORDS) == {"failure not attributable"}


# -- CIS-AC14: what the text holds ---------------------------------------------------------------------------------


def test_a_pass_and_a_fail_hold_only_job_names_and_conclusions(world: World) -> None:
    # CIS-AC14, CSA-AC5, AC 4
    secret = "ghp_" + "a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8"
    planted = {"log": f"token {secret} user alice at /home/alice/work", "steps": [{"log": secret}]}
    jobs = [{**j, **planted} for j in all_jobs({SUITE_JOBS[2]: "failure"})]
    jobs[2]["log"] = planted["log"] + f"\nFAILED {tid('s')} - AssertionError: {secret}"  # the failed job names a test
    world.add_run(conclusion="failure", jobs=jobs)
    for name, content in ((".netrc", f"machine x password {secret}"), (".config/gh/hosts.yml", f"oauth_token: {secret}"),
                          (".git-credentials", f"https://alice:{secret}@host")):
        path = world.home / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
    failing = world.ask(ENGINE)
    assert failing.answer is not None
    assert lines_of(failing) == ([f"{n}: success" for n in SUITE_JOBS if n != SUITE_JOBS[2]]
                                 + [f"{SUITE_JOBS[2]}: failure", f"FAILED {tid('s')}", "1 failed test"])
    assert failing.answer["output"] == failing.answer["tail"]
    passing = world.ask(SITE)
    assert lines_of(passing) == ["site: success"]
    assert passing.answer is not None and passing.answer["output"] == passing.answer["tail"]
    for res in (failing, passing):
        for text in (res.out, res.err):
            assert secret not in text and "alice" not in text and "/home/" not in text


def test_the_programs_own_text_names_no_credential_file_and_no_token_variable() -> None:
    # CIS-AC14, AC 6
    text = PROGRAM.read_text(encoding="utf-8")
    for word in ("TOKEN", ".netrc", "hosts.yml", "credentials", ".git-credentials"):
        assert word not in text, word


# -- CIS-AC12: the half that needs no push -----------------------------------------------------------------------


def test_a_machine_with_no_tool_or_a_tool_that_refuses_is_left_to_the_machine(world: World, tmp_path: Path) -> None:
    # CIS-AC12, AC 3, AC 6, AC 7
    world.refuse("run list")
    expect_word(world.ask(ENGINE), world, ENGINE, "host unavailable")
    no_tool = World(tmp_path / "none", gh=False)
    expect_word(no_tool.ask(ENGINE), no_tool, ENGINE, "host unavailable")
    garbled = World(tmp_path / "garbled")
    garbled.garble("run list")
    expect_word(garbled.ask(ENGINE), garbled, ENGINE, "host unavailable")


def test_a_failed_shared_job_is_not_attributed_to_the_command() -> None:
    # CIS-AC7, CIS-B10: no command of the table has a shared job; the rule holds for a row that adds one
    program = load_program()
    ctx = program.Context(commit="a" * 40, command="x", top=Path("."), env={}, now=lambda: 0.0, sleep=lambda s: None,
                          start=0.0, seconds=60.0)
    view = program.View("completed", "failure", "a" * 40, {"shared": "failure"})
    with pytest.raises(program.Fail) as got:
        program.classify(ctx, program.Suite(("shared",), False), view)
    assert got.value.word == "failure not attributable"


# -- CIS-AC20: a command is answered when its own jobs have ended ---------------------------------------------------

COMMAND_JOBS = [(ENGINE, SUITE_JOBS), (SITE, ["site"]), *[(c, package_jobs(c)) for c in PACKAGES]]


def _working(jobs: list[dict[str, Any]], *names: str) -> list[dict[str, Any]]:
    """The jobs with each named job still working (no conclusion)."""
    return [job(j["name"], None, "in_progress") if j["name"] in names else j for j in jobs]


@pytest.mark.parametrize("red", [False, True])
@pytest.mark.parametrize(("command", "own"), COMMAND_JOBS)
def test_a_command_whose_jobs_ended_is_answered_at_once_while_the_run_goes_on(
        world: World, command: str, own: list[str], red: bool) -> None:
    # CIS-AC20, CIS-B27, AC 3, AC 5
    other = "monitor" if command != ENGINE else "lint"
    jobs = _working(all_jobs({own[0]: "failure"} if red else {}), other)
    world.add_run(status="in_progress", conclusion=None, jobs=jobs, jobs_ended=True)
    expect_exit(world.call_main(command, 100, FakeClock()), world, command, 1 if red else 0)
    assert world.changes() == [] and world.made_refs() == [] and world.load().get("cancelled", []) == []


def test_one_job_of_the_command_still_working_is_waited_for_and_then_job_still_running(world: World) -> None:
    # CIS-AC20, CIS-B27, AC 3, AC 5
    world.add_run(status="in_progress", conclusion=None, jobs=_working(all_jobs(), SUITE_JOBS[4]), jobs_ended=True)
    expect_word(world.call_main(ENGINE, 40, FakeClock()), world, ENGINE, "job still running")
    assert world.changes() == [] and world.load().get("cancelled", []) == []


def test_a_run_not_ended_that_lists_all_but_one_job_of_the_command_is_not_job_missing(world: World) -> None:
    # CIS-AC20, CIS-B27, CIS-B22, AC 3, AC 5
    world.add_run(status="in_progress", conclusion=None, jobs=all_jobs(drop=(SUITE_JOBS[5],)), jobs_ended=True)
    expect_word(world.call_main(ENGINE, 40, FakeClock()), world, ENGINE, "job still running")


def test_of_two_runs_the_newest_one_that_is_ready_decides(world: World) -> None:
    # CIS-AC20, CIS-B27, AC 3, AC 5
    world.add_run()  # an ended run that passes
    world.add_run(status="in_progress", conclusion=None, jobs_ended=True,
                  jobs=_working(all_jobs({SUITE_JOBS[0]: "failure"}), "lint"))
    expect_exit(world.call_main(ENGINE, 100, FakeClock()), world, ENGINE, 1)
    other = World(world.root / "other")
    other.add_run()
    other.add_run(status="in_progress", conclusion=None, jobs=_working(all_jobs(), SUITE_JOBS[0]), jobs_ended=True)
    expect_exit(other.call_main(ENGINE, 100, FakeClock()), other, ENGINE, 0)  # the newer run is not ready: the ended one decides


@pytest.mark.parametrize(("conclusion", "word"), [("cancelled", "run cancelled"), ("skipped", "job skipped")])
def test_a_cancelled_or_skipped_job_of_a_run_not_ended_still_gives_its_word(
        world: World, conclusion: str, word: str) -> None:
    # CIS-AC20, CIS-B24, AC 3, AC 5
    world.add_run(status="in_progress", conclusion=None, jobs_ended=True,
                  jobs=_working(all_jobs({SUITE_JOBS[1]: conclusion}), "lint"))
    expect_word(world.call_main(ENGINE, 100, FakeClock()), world, ENGINE, word)


def test_a_ready_run_of_another_head_or_event_is_not_read(world: World) -> None:
    # CIS-AC20, CIS-B11, CIS-B12, AC 3, AC 5
    world.add_run(status="in_progress", conclusion=None, jobs_ended=True, event="pull_request")
    world.add_run(status="in_progress", conclusion=None, jobs_ended=True, sha="f" * 40)
    world.set_ask({"conclusion": "failure", "jobs": all_jobs({SUITE_JOBS[0]: "failure"})})
    expect_exit(world.call_main(ENGINE, 100, FakeClock()), world, ENGINE, 1)
    assert len(world.changes()) == 1


# -- CSA: a fail names its failing tests ----------------------------------------------------------------------------

SHARD_A, SHARD_B = SUITE_JOBS[0], SUITE_JOBS[1]


def fail_of(w: World, logs: dict[str, dict[str, Any]], command: str = ENGINE) -> Result:
    """A run whose jobs named in `logs` failed, each with its log; the command is asked of the program."""
    w.add_run(conclusion="failure", jobs=all_jobs({n: "failure" for n in logs}, extra=logs))
    res = w.ask(command)
    expect_exit(res, w, command, 1)
    return res


def log_calls(w: World) -> list[str]:
    return [str(c) for c in w.load().get("log_calls", [])]


def test_the_stand_in_gives_a_log_in_the_form_of_the_host_and_a_name_line_cuts_it_back(world: World) -> None:
    # CSA-AC2, AC 6: a time stamp before the line, an assertion text after the id, and a colour code around the words.
    # The stand-in's log is read through the host's interface for one job's log (the repository
    # in the path, a byte order mark and a time stamp before a line, no job or step column), the form the host gives; the
    # id of the ERROR line holds no space (`[x-y]`), as an id that keeps CSA-B5 holds none.
    world.add_run(conclusion="failure", jobs=all_jobs({SHARD_A: "failure"}, extra={SHARD_A: {"log": "\n".join([
        f"FAILED {tid('a')} - AssertionError: assert 1 == 2",
        f"\x1b[31mFAILED {tid('b')}\x1b[0m",
        f"\x1b[1m\x1b[31mERROR\x1b[0m {tid('c')}[x-y] - RuntimeError"])}}))
    raw = subprocess.run([str(world.bin / "gh"), "api", f"repos/{REPOSITORY}/actions/jobs/{job_id(SHARD_A)}/logs"],
                         capture_output=True, text=True, check=True, encoding="utf-8").stdout.splitlines()
    assert raw[0].startswith("\ufeff2026-01-01T") and len(raw) == 3, raw
    assert all(re.match(r"\ufeff?2026-01-01T\d\d:\d\d:\d\d\.\d+Z [^\t]", ln) for ln in raw), raw
    res = world.ask(ENGINE)
    expect_exit(res, world, ENGINE, 1)
    tail = lines_of(res)[len(SUITE_JOBS):]
    assert tail == [f"FAILED {tid('a')}", f"FAILED {tid('b')}", f"ERROR {tid('c')}[x-y]", "3 failed tests"]
    names = str(DECLARATION["test_file_failures"][ENGINE]["names"])
    for line, want in zip(tail, (tid("a"), tid("b"), f"{tid('c')}[x-y]"), strict=False):
        found = re.search(names, line)
        assert found is not None and found.group(1) == want
    assert res.answer is not None
    assert "\x1b" not in res.answer["tail"] and "2026" not in res.answer["tail"] and "Assertion" not in res.answer["tail"]


def test_a_failed_job_of_a_run_in_progress_is_read_and_names_its_test_as_in_an_ended_run(world: World) -> None:
    # CSA-AC11, AC 1, AC 6: the run works (a job of another command still works), the failed job has ended, and the
    # host gives a log of an ended job whatever its run does
    jobs = all_jobs({SHARD_A: "failure"}, extra={SHARD_A: failed_log(tid("a"), tid("b"))})
    world.add_run(status="in_progress", conclusion=None, jobs=_working(jobs, "lint"), jobs_ended=True)
    res = world.ask(ENGINE)
    expect_exit(res, world, ENGINE, 1)
    lines = lines_of(res)
    assert lines[len(SUITE_JOBS) - 1:] == [f"{SHARD_A}: failure", f"FAILED {tid('a')}", f"FAILED {tid('b')}",
                                           "2 failed tests"]
    assert log_calls(world) == [str(job_id(SHARD_A))]
    assert world.state_calls_without_repository() == []
    assert world.changes() == [] and world.load().get("cancelled", []) == []
    ended = World(world.root / "ended")  # the same jobs and logs in a run that has ended give the same text
    ended.add_run(conclusion="failure", jobs=all_jobs({SHARD_A: "failure"}, extra={SHARD_A: failed_log(tid("a"), tid("b"))}))
    ended_res = ended.ask(ENGINE)
    expect_exit(ended_res, ended, ENGINE, 1)
    assert lines_of(ended_res) == lines
    assert ended.state_calls_without_repository() == []


def test_a_log_in_the_hosts_own_form_names_its_tests_with_no_mark_stamp_or_colour_in_the_text(world: World) -> None:
    # CSA-AC2, AC 1, AC 5: the first line of the host's log follows a byte order mark, and each line a time stamp
    res = fail_of(world, {SHARD_A: {"log": "\n".join([
        f"\x1b[1m\x1b[31mERROR\x1b[0m {tid('first')} - RuntimeError: boom", f"\x1b[31mFAILED {tid('second')}\x1b[0m"])}})
    tail = lines_of(res)[len(SUITE_JOBS):]
    assert tail == [f"ERROR {tid('first')}", f"FAILED {tid('second')}", "2 failed tests"]
    names = str(DECLARATION["test_file_failures"][ENGINE]["names"])
    for line, want in zip(tail, (tid("first"), tid("second")), strict=False):
        found = re.search(names, line)
        assert found is not None and found.group(1) == want
    assert res.answer is not None
    for bad in ("\ufeff", "2026-01-01", "\x1b", "RuntimeError"):
        assert bad not in res.answer["tail"] and bad not in res.answer["output"], bad
    assert world.state_calls_without_repository() == []


def test_a_message_that_holds_a_tab_keeps_its_test(world: World) -> None:
    # CSA-AC2, AC 3, AC 5: a tab after the separator of the message, several tabs, and a tab in the assertion text
    res = fail_of(world, {SHARD_A: {"log": "\n".join([
        f"FAILED {tid('a')} - AssertionError: one\ttwo", f"ERROR {tid('b')} - RuntimeError:\tboom\tagain",
        f"FAILED {tid('c')} - AssertionError: assert 'x\ty' == 'z'"])}})
    assert lines_of(res)[len(SUITE_JOBS):] == [f"FAILED {tid('a')}", f"ERROR {tid('b')}", f"FAILED {tid('c')}",
                                               "3 failed tests"]
    assert res.answer is not None and "\t" not in res.answer["tail"] and "Assertion" not in res.answer["tail"]


def test_two_failed_shards_name_each_test_once_in_the_order_of_the_jobs_and_then_of_the_log(world: World) -> None:
    # CSA-AC1, CSA-AC6, AC 1, AC 5
    logs = {SHARD_A: failed_log(tid("a"), tid("b"), tid("c")), SHARD_B: failed_log(tid("c"), tid("d")),
            SUITE_JOBS[5]: {"log": f"FAILED {tid('zz')} - a job that succeeded is not read"}}
    world.add_run(conclusion="failure", jobs=all_jobs({SHARD_A: "failure", SHARD_B: "failure"}, extra=logs))
    res = world.ask(ENGINE)
    expect_exit(res, world, ENGINE, 1)
    want = [f"{n}: success" for n in SUITE_JOBS if n not in (SHARD_A, SHARD_B)]
    want += [f"{SHARD_A}: failure", f"{SHARD_B}: failure"]
    want += [f"FAILED {tid(x)}" for x in "abcd"] + ["4 failed tests"]
    assert lines_of(res) == want
    assert res.answer is not None and res.answer["output"] == res.answer["tail"]


def test_an_id_outside_the_commands_folder_is_no_failing_test(world: World) -> None:
    # CSA-AC1, AC 1, AC 5. A failing-test line that names no test beside one that names a test leaves the text
    # with no line that the declared `pattern` finds, so no count line is written.
    res = fail_of(world, {SHARD_A: failed_log("/abs/test_x.py::test_x", "tests/../other/test_y.py::test_y",
                                              "../test_z.py::test_z", tid("ok"))})
    assert lines_of(res)[len(SUITE_JOBS):] == [f"FAILED {tid('ok')}"]


def test_an_error_line_and_a_parametrised_id_are_names_and_a_line_of_no_test_is_not(world: World) -> None:
    # CSA-AC1, AC 1, AC 5. An id holds no whitespace, so the parameter holds no space (`a_b-1::c`);
    # the refused space is a case of the tests of CSA-AC8.
    param = f"{tid('p')}[a_b-1::c]"
    res = fail_of(world, {SHARD_A: failed_log(param, noise=(
        f"ERROR {tid('e')} - RuntimeError: boom", "FAILED not-a-python-file.txt - x", f"PASSED {tid('q')}",
        f"    {tid('indented')} FAILED", "= FAILURES ="))})
    assert lines_of(res)[len(SUITE_JOBS):] == [f"ERROR {tid('e')}", f"FAILED {param}", "2 failed tests"]


@pytest.mark.parametrize(("what", "extra", "word"), [
    ("refused", {"log_refused": True}, "log unreadable"),
    ("too long", {**failed_log(tid("a")), "log_size": 8_388_609}, "log too long"),
    ("no test", {"log": "= FAILURES =\nE   AssertionError\n= 1 failed in 0.1s ="}, "no failing test named"),
    ("only dropped ids", failed_log("/abs/test_x.py::t", "tests/../t.py::t"), "no failing test named"),
    ("no log", {}, "no failing test named"),
])
def test_a_failed_job_whose_log_yields_no_test_says_why_and_the_answer_stays_a_fail(
        world: World, what: str, extra: dict[str, Any], word: str) -> None:
    # CSA-AC3, CSA-AC7, AC 2, AC 5
    res = fail_of(world, {SHARD_A: extra, SHARD_B: failed_log(tid("b"))})
    lines = lines_of(res)
    assert lines[len(SUITE_JOBS) - 2:] == [f"{SHARD_A}: failure ({word})", f"{SHARD_B}: failure", f"FAILED {tid('b')}"], what
    assert not any(re.search(names_pattern(ENGINE), line) for line in lines)  # a word leaves no count line


def test_a_log_of_the_longest_size_is_read_and_one_byte_more_is_too_long(world: World) -> None:
    # CSA-AC3, AC 2, AC 5
    res = fail_of(world, {SHARD_A: {**failed_log(tid("a")), "log_size": 8_388_608}})
    assert lines_of(res)[len(SUITE_JOBS) - 1:] == [f"{SHARD_A}: failure", f"FAILED {tid('a')}", "1 failed test"]


@pytest.mark.parametrize("held", ["not json", "{}", '{"test_file_failures": {}}',
                                  '{"test_file_failures": {"%s": {"names": "(", "pattern": "x"}}}',
                                  '{"test_file_failures": {"%s": {"names": "^FAILED \\\\S+$", "pattern": "x"}}}'])
def test_a_file_of_commands_with_no_valid_entry_leaves_every_failed_job_with_the_word(world: World, held: str) -> None:
    # CSA-AC3, AC 2, AC 5
    world.put("tempergraph.commands.json", held.replace("%s", ENGINE))
    res = fail_of(world, {SHARD_A: failed_log(tid("a")), SHARD_B: failed_log(tid("b"))})
    assert lines_of(res)[-2:] == [f"{SHARD_A}: failure (no failing test named)",
                                  f"{SHARD_B}: failure (no failing test named)"]


def test_a_log_given_only_after_the_wait_ends_is_unreadable(world: World) -> None:
    # CSA-AC3, AC 2, AC 5. The log is asked for by a call whose first word is `api` (the host's
    # interface for one job's log), so the wait ends at the first such call.
    class Jumps(FakeClock):
        def now(self) -> float:  # the wait ends while the first log is being asked for
            return self.t + (10_000.0 if any(call[:1] == ["api"] for call in world.calls()) else 0.0)

    world.add_run(conclusion="failure", jobs=all_jobs({SHARD_A: "failure", SHARD_B: "failure"}, extra={
        SHARD_A: failed_log(tid("a")), SHARD_B: failed_log(tid("b"))}))
    res = world.call_main(ENGINE, 100, Jumps())
    expect_exit(res, world, ENGINE, 1)
    assert lines_of(res)[-2:] == [f"{SHARD_A}: failure (log unreadable)", f"{SHARD_B}: failure (log unreadable)"]


def test_the_host_is_asked_once_for_the_log_of_each_failed_job_of_the_command_and_for_no_other(world: World) -> None:
    # CSA-AC4, AC 2, AC 5
    logs = {SHARD_A: failed_log(tid("a")), SHARD_B: {"log_refused": True}, "site": failed_log(tid("s")),
            "lint": failed_log(tid("l"))}
    world.add_run(conclusion="failure", jobs=all_jobs({n: "failure" for n in logs}, extra=logs))
    expect_exit(world.ask(ENGINE), world, ENGINE, 1)
    assert sorted(log_calls(world)) == sorted(str(job_id(n)) for n in (SHARD_A, SHARD_B))
    passing = World(world.root / "pass")
    passing.add_run()
    for command in (ENGINE, SITE, *PACKAGES):
        expect_exit(passing.ask(command), passing, command, 0)
    assert log_calls(passing) == []


def test_a_fail_holds_no_assertion_text_token_user_name_home_path_or_environment_line(world: World) -> None:
    # CSA-AC5, AC 1, AC 5
    secret = "ghp_" + "a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8"
    noise = (f"token {secret}", "user alice", "cwd /home/alice/work/repo", "env PATH=/usr/bin SECRET_KEY=hunter2",
             "E   AssertionError: assert 'a' == 'b'")
    logs = {SHARD_A: failed_log(tid("a"), noise=noise)}
    logs[SHARD_A]["log"] += f"\nFAILED {tid('t')} - AssertionError: {secret} alice /home/alice"
    res = fail_of(world, logs)
    assert lines_of(res)[len(SUITE_JOBS):] == [f"FAILED {tid('a')}", f"FAILED {tid('t')}", "2 failed tests"]
    assert res.answer is not None
    for text in (res.answer["tail"], res.answer["output"], res.out, res.err):
        for bad in (secret, "alice", "/home/", "hunter2", "PATH=", "Assertion", "assert"):
            assert bad not in text, bad


def pattern_finds_a_line(res: Result) -> bool:
    return any(re.search(names_pattern(ENGINE), line) for line in lines_of(res))


def test_an_id_that_is_no_path_of_parts_and_parameters_names_no_test_and_a_job_of_only_such_ids_has_the_word(
        world: World) -> None:
    # CSA-AC8, CSA-AC5, CSA-AC7, AC 2, AC 5
    secret = "ghp_" + "a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8"
    kept = "tests/test_cart.py::test_total[data/prices.csv]"
    refused = [
        "/srv/shop/test_cart.py::test_total",  # a file path that begins with `/`
        "tests/test_cart.py::test_total[/srv/prices.csv]",  # a parameter that begins with `/`
        "tests/test_cart.py::test_total[~/prices.csv]",  # a parameter that begins with `~`
        f"tests/test_cart.py::test_total[token {secret}]",  # a space and a token-like text after it
        "tests/test_cart.py::test_total[/home/alice/x.csv and more]",  # a home path in a parameter
        "tests/../other/test_cart.py::test_total",  # a `..` part in the file
        "tests/test_cart.py::test_total[../secret.csv]",  # a `..` part in a parameter
        "tests/test_cart.py::test_total ",  # a trailing space: nothing is stripped from an id
        "tests/test_cart.py::test_total\t",  # a trailing tab
        "tests/test_cart.py::test_total[\\\\srv\\\\prices.csv]",  # a parameter that begins with `\`
        "tests/test_cart.py::test_total[\x1b]0;title\x07]",  # a control character that a colour code does not cover
        "tests/test_cart.py::test_total[a\x00b]",  # a NUL character
    ]
    res = fail_of(world, {SHARD_A: {"log": "\n".join(f"FAILED {i}" for i in [kept, *refused])}})
    assert lines_of(res)[len(SUITE_JOBS):] == [f"FAILED {kept}"]  # only the id that keeps the rule, and no count line
    assert not pattern_finds_a_line(res)
    assert res.answer is not None and secret not in res.answer["tail"] and "alice" not in res.answer["tail"]
    only = World(world.root / "only")  # a job whose log holds only refused lines, beside a job that names a test
    res = fail_of(only, {SHARD_A: {"log": "\n".join(f"FAILED {i}" for i in refused)}, SHARD_B: failed_log(tid("b"))})
    assert lines_of(res)[len(SUITE_JOBS) - 2:] == [f"{SHARD_A}: failure (no failing test named)", f"{SHARD_B}: failure",
                                                   f"FAILED {tid('b')}"]
    assert not pattern_finds_a_line(res)
    refused_only = World(world.root / "refused-only")  # the only failed job has only refused lines
    res = fail_of(refused_only, {SHARD_A: {"log": "\n".join(f"FAILED {i}" for i in refused)}})
    assert lines_of(res)[len(SUITE_JOBS) - 1:] == [f"{SHARD_A}: failure (no failing test named)"]


def test_an_id_of_300_characters_has_a_line_and_one_of_301_has_none(world: World) -> None:
    # CSA-AC9, AC 2, AC 5
    head = "tests/test_long.py::test_"
    ok, too_long = head + "x" * (300 - len(head)), head + "x" * (301 - len(head))
    assert (len(ok), len(too_long)) == (300, 301)
    res = fail_of(world, {SHARD_A: {"log": f"FAILED {ok} - boom\nFAILED {too_long} - boom"}})
    assert lines_of(res)[len(SUITE_JOBS):] == [f"FAILED {ok}"]  # the refused line beside it leaves no count line
    alone = World(world.root / "alone")
    res = fail_of(alone, {SHARD_A: {"log": f"FAILED {too_long} - boom"}})
    assert lines_of(res)[len(SUITE_JOBS) - 1:] == [f"{SHARD_A}: failure (no failing test named)"]


def test_the_text_names_at_most_100_failing_tests_and_counts_them_only_when_none_is_left_out(world: World) -> None:
    # CSA-AC10, CSA-AC7, AC 2, AC 5
    ids = [tid(f"t{i:03d}") for i in range(101)]
    res = fail_of(world, {SHARD_A: failed_log(*ids[:100])})
    assert lines_of(res)[len(SUITE_JOBS):] == [f"FAILED {i}" for i in ids[:100]] + ["100 failed tests"]
    over = World(world.root / "over")  # 101 tests over two jobs: the first 100 in the order of the jobs and the log
    res = fail_of(over, {SHARD_A: failed_log(*ids[:60]), SHARD_B: failed_log(*ids[60:])})
    assert lines_of(res)[len(SUITE_JOBS):] == [f"FAILED {i}" for i in ids[:100]]
    assert not pattern_finds_a_line(res)


def test_a_log_that_holds_a_refused_line_beside_a_named_one_keeps_the_named_line_and_writes_no_count(
        world: World) -> None:
    # CSA-AC7, AC 2
    res = fail_of(world, {SHARD_A: failed_log(tid("a"), "/abs/test_x.py::test_x"), SHARD_B: failed_log(tid("b"))})
    assert lines_of(res)[len(SUITE_JOBS):] == [f"FAILED {tid('a')}", f"FAILED {tid('b')}"]
    assert not pattern_finds_a_line(res)


def test_an_assertion_text_with_a_token_a_user_name_or_a_home_path_enters_the_answer_only_as_the_cut_id(
        world: World) -> None:
    # CSA-AC5, AC 5
    secret = "ghp_" + "a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8"
    res = fail_of(world, {SHARD_A: {"log": "\n".join([
        f"FAILED {tid('a')}[ok] - AssertionError: {secret} user alice /home/alice/.ssh/id",
        f"ERROR {tid('b')} - OSError: [Errno 2] '/home/alice/{secret}'"])}})
    assert lines_of(res)[len(SUITE_JOBS):] == [f"FAILED {tid('a')}[ok]", f"ERROR {tid('b')}", "2 failed tests"]
    assert res.answer is not None
    for bad in (secret, "alice", "/home/", "Assertion", "Errno"):
        assert bad not in res.answer["tail"] and bad not in res.answer["output"], bad


@pytest.mark.parametrize(("command", "own"), COMMAND_JOBS)
def test_a_fail_ends_with_the_count_of_distinct_tests_and_only_when_every_failed_job_named_one(
        world: World, command: str, own: list[str]) -> None:
    # CSA-AC7, AC 1, AC 5
    first, second = own[0], own[-1]
    shared = second != first
    logs = {first: failed_log(tid("a"), tid("b"))}
    if shared:
        logs[second] = failed_log(tid("b"), tid("c"))  # two shards, three names, one repeated
    res = fail_of(world, logs, command)
    found = re.search(names_pattern(command), lines_of(res)[-1])
    assert found is not None
    assert int(found.group().split()[0]) == (3 if shared else 2)
    assert sum(1 for ln in lines_of(res) if ln.startswith("FAILED ")) == (3 if shared else 2)
    word = World(world.root / "word")  # a job with a word: the text holds no line the pattern finds
    logs = {first: {"log_refused": True}}
    if shared:
        logs[second] = failed_log(tid("b"))
    lines = lines_of(fail_of(word, logs, command))
    assert not any(re.search(names_pattern(command), ln) for ln in lines)
    passing = World(world.root / "pass")
    passing.add_run()
    expect_exit(passing.ask(command), passing, command, 0)
    assert not any(re.search(names_pattern(command), ln) for ln in lines_of(passing.ask(command)))
