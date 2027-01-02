#!/usr/bin/env python3
"""The CI source: this repository's whole-suite test results, taken from its CI for exactly one commit.

The engine starts this program as an outside source (`tempergraph.commands.json`, key `outside_sources`) with
`TEMPERGRAPH_OUTSIDE_COMMAND` (a whole-suite command of the repository), `TEMPERGRAPH_OUTSIDE_COMMIT` (the commit a
gate judges) and `TEMPERGRAPH_OUTSIDE_SECONDS` (the seconds it may take). It prints one line, the answer, as JSON with
`commit`, `command`, `finished`, `exit_code`, `seconds`, `tail` and `output`, and ends with the exit code 0.

What it answers:

- a pass (`finished` true, `exit_code` 0) or a fail (`exit_code` 1) from the jobs of the CI workflow that run the
  command's tests, in a run of the workflow whose head is the commit; the command's own jobs decide: a run that has
  not ended is read once every job of the command has a conclusion, whatever its other jobs do;
- in every other case a fail-safe answer (`finished` false, `exit_code` null, empty `output`, and as `tail` one word
  of `WORDS`), which makes the engine run the command on the machine.

The text of a pass is one line for each job read, with its conclusion. The text of a fail holds those lines (the jobs
that did not succeed last), then one line for each failing test that the logs of those jobs name (`FAILED <id>`, cut at
the end of the id, in the form the `names` of `test_file_failures` declares): an id is a path inside the command's
folder with its test parts and parameters, holds no whitespace or control character, no `..` part and no absolute or home
path, and is at most 300 characters; a failing-test line whose id breaks this names no test. The text holds at most 100 test lines. A
word in parentheses ends the line of a job whose log yields no test (`log unreadable`, `log too long`, `no failing
test named`), and a last line `<N> failed test(s)` that the declared `pattern` finds is written only when every failed
job named a test, no failing-test line was refused and no test was left out. The log of a failed job is read once the
job has ended, whether or not its run has ended, by one request for that job's log; the logs are asked for once for
each failed job. No other line of a log enters the text.

Where the run comes from: the newest run of a push or a manual dispatch that the code host holds for the commit and
that is ready for the command. When there is none, the program pushes one ref `tg-ask/<12 characters of the commit>-<8 random hex digits>`
that names the commit, asks for one manual run of the workflow on that ref, waits for it inside its seconds and removes
the ref before it ends. A run it answered from before the run ended is left to end (the next ask of the commit reads
it); a run not ready when the wait ends is cancelled. It makes nothing else on the code host: no pull request, issue, comment, tag or release. It
trusts the CI only when the workflow file at the commit is, byte for byte, the file of the layout it starts in.

It uses git and the code host's command-line tool as the machine has them, holds no sign-in of its own and reads no
file but the two workflow files and the file of commands `tempergraph.commands.json` (the `test_file_failures` entry
of the command asked). Python 3.11, standard library only.
"""

from __future__ import annotations

import contextlib
import dataclasses
import json
import os
import re
import secrets
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

WORKFLOW_PATH = ".github/workflows/ci.yml"
WORKFLOW = "ci.yml"
# The repository whose CI is asked, fixed here: nothing the machine's git configuration holds (a remote, a rewritten
# address) says where the push or the questions go, and a step can write that configuration.
REPOSITORY = "dbr0vskyi/tempergraph"
# The two addresses of that repository, tried in this order; neither comes from configuration or the environment.
PUSH_URLS = (f"https://github.com/{REPOSITORY}.git", f"git@github.com:{REPOSITORY}.git")
RUN_URL_START = f"https://github.com/{REPOSITORY}/actions/runs/"
RUN_FIELDS = "databaseId,headSha,event,status,conclusion,createdAt,url"
READ_EVENTS = ("push", "workflow_dispatch")

NOT_A_SUITE = "not a suite command"
FILE_DIFFERS = "CI file differs"
NOT_PUSHABLE = "not pushable"
HOST = "host unavailable"
NO_ANSWER = "no answer in time"
STILL_RUNNING = "job still running"
CANCELLED = "run cancelled"
MISSING = "job missing"
SKIPPED = "job skipped"
OTHER_COMMIT = "other commit"
NOT_ATTRIBUTABLE = "failure not attributable"
WORDS = (NOT_A_SUITE, FILE_DIFFERS, NOT_PUSHABLE, HOST, NO_ANSWER, STILL_RUNNING, CANCELLED, MISSING, SKIPPED,
         OTHER_COMMIT, NOT_ATTRIBUTABLE)

FULL_ID = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")  # the only text taken as a commit: no name, no abbreviation, no option

# What would choose the program that git starts for ssh or for a password, or answer a prompt: dropped. Git is given
# its own ssh command with no prompt (`Context.git`).
GIT_TRANSPORT_VARS = ("GIT_SSH", "GIT_SSH_COMMAND", "GIT_SSH_VARIANT", "GIT_ASKPASS", "SSH_ASKPASS", "GIT_PROXY_COMMAND")
SSH_COMMAND = "ssh -o BatchMode=yes -o ConnectTimeout=15"
REACH_S = 25.0  # the longest the check of one address may take

GIT_PLACE_VARS = ("GIT_DIR", "GIT_COMMON_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY",
                  "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_NAMESPACE", "GIT_CONFIG_PARAMETERS", "GIT_CONFIG_COUNT")

POLL_S = 20.0  # seconds between two looks at the run that was asked for
MIN_POLL_S = 3.0  # less time than this to the end of the wait leaves no time to ask for a run
CALL_S = 60.0  # the longest any one call of git or of the code host's tool may take
RESERVE_S = 15.0  # the most seconds kept at the end for the removal of the ref and the answer


@dataclass(frozen=True)
class Suite:
    """The jobs of the workflow, as the code host names them, that run a command's tests, whether they run only that
    command's tests (a failed job is then the command's failure), and whether it is a workflow package's command."""
    jobs: tuple[str, ...]
    alone: bool
    package: bool = False


_SUITE_JOBS = tuple(f"suite ({python}, {share}/3)" for python in ("3.11", "3.12") for share in (1, 2, 3))


def _package_suite(folder: str) -> Suite:
    """The row of a workflow package's command: the `package` jobs of its folder under `plugins/`, one per Python."""
    return Suite(tuple(f"package ({folder}, {python})" for python in ("3.11", "3.12")), True, True)


# The table: each whole-suite command of `tempergraph.commands.json` that the CI runs as it is run on the machine, to
# the jobs of `.github/workflows/ci.yml` that run its tests.
# - The engine's command: the `suite` jobs run `python -m pytest --shard K/3` in the same folder on two Pythons. The
#   shards keep every N-th test by node id (`plugins/tempergraph/engine/conftest.py`, proved by
#   `tests/test_suite_runner.py::test_the_shares_run_every_test_once`), so six green jobs ran every test of the
#   command, with the same options and folder.
# - The site's command: the `site` job runs `python -m pytest -q` in `site`.
# - A workflow package's command: its `package` jobs run `python -m pytest` in the package's folder as the machine does,
#   with the options found there and no other, the `python_path` folders of the file of commands first on the Python
#   path and the engine installed with its `dev` extra (`tests/test_ci_package_suite_jobs.py` holds the workflow file to
#   that). The engine suite runs a package's tests too, in another way; no `suite` job is read for a package's command.
# A test of the repository fails when the workflow file, this table and the file of commands stop agreeing.
SUITES: dict[str, Suite] = {
    "cd plugins/tempergraph/engine && python -m pytest": Suite(_SUITE_JOBS, True),
    "cd plugins/temperspec-tgraph && python -m pytest": _package_suite("temperspec-tgraph"),
    "cd plugins/doc-refresh-tgraph && python -m pytest": _package_suite("doc-refresh-tgraph"),
    "cd plugins/release-notes-tgraph && python -m pytest": _package_suite("release-notes-tgraph"),
    "cd site && python -m pytest": Suite(("site",), True),
}


class Terminated(BaseException):
    """The program was told to end (SIGTERM): the refs it made are removed first."""


def _on_term(signum: int, frame: object) -> None:
    raise Terminated


class Fail(Exception):
    """A case that ends in a fail-safe answer: `word` is one of `WORDS`."""

    def __init__(self, word: str) -> None:
        super().__init__(word)
        self.word = word


@dataclass(frozen=True)
class Run:
    id: int
    head: str
    event: str
    status: str
    conclusion: str
    created: str
    url: str = ""


@dataclass(frozen=True)
class View:
    status: str
    conclusion: str
    head: str
    jobs: dict[str, str]
    url: str = ""
    job_ids: dict[str, int] = field(default_factory=dict)  # each job's `databaseId` beside its conclusion in `jobs`
    run_id: int = 0


@dataclass(frozen=True)
class Verdict:
    exit_code: int
    lines: tuple[str, ...]


@dataclass
class Context:
    commit: str
    command: str
    top: Path
    env: dict[str, str]
    now: Callable[[], float]
    sleep: Callable[[float], None]
    start: float
    seconds: float
    made: list[tuple[str, str]] = field(default_factory=list)
    asked_ref: str = ""  # the ref this program asked a run on: the one run it may cancel is the run on that ref
    own_ended: bool = False  # the run it asked for has really ended
    own_answered: bool = False  # it answered from the run it asked for: that run is never cancelled
    scratch: Path | None = None  # a folder of the program's own: the start folder of every call and the git directory
    gitdir: Path | None = None  # an empty bare repository that reads the commit's objects by path, with no configuration of its own

    @property
    def reserve(self) -> float:
        return min(RESERVE_S, self.seconds // 4)

    @property
    def wait_ends(self) -> float:
        return self.start + self.seconds - self.reserve

    def call_limit(self) -> float:
        return max(1.0, min(CALL_S, self.wait_ends - self.now()))

    def run(self, argv: Sequence[str], *, limit: float | None = None) -> bytes:
        """One call of git or of the code host's tool: its output, or `host unavailable` when it is missing, takes
        too long or ends with a non-zero exit code."""
        try:
            done = subprocess.run(list(argv), cwd=self.scratch or self.top, env=self.env, stdin=subprocess.DEVNULL,
                                  capture_output=True, timeout=limit or self.call_limit(), check=False)
        except (OSError, subprocess.SubprocessError):
            raise Fail(HOST) from None
        if done.returncode != 0:
            raise Fail(HOST)
        return done.stdout

    def host(self, verb: str, noun: str, *rest: str) -> list[str]:
        """The code host's tool for the pinned repository, named on every call, never taken from a remote."""
        return ["gh", verb, noun, *rest, "-R", REPOSITORY]

    def git(self, *args: str) -> list[str]:
        """Git in the program's own bare repository: the repository's configuration (which a step can write) is not
        read, and no hook runs. What stays in play is the operator's own global and system configuration."""
        assert self.gitdir is not None
        return ["git", f"--git-dir={self.gitdir}", "-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false",
                "-c", f"core.sshCommand={SSH_COMMAND}", *args]

    def open_scratch(self) -> None:
        """Make the folder and the bare repository that reads the objects of the repository around `top`."""
        objects = _objects_of(self.top)
        try:
            if objects is None:
                raise Fail(FILE_DIFFERS)
            self.scratch = Path(tempfile.mkdtemp(prefix="ci-suite-source-"))
            self.gitdir = self.scratch / "g"
            subprocess.run(["git", "init", "--quiet", "--bare", str(self.gitdir)], cwd=self.scratch, env=self.env,
                           stdin=subprocess.DEVNULL, capture_output=True, timeout=self.call_limit(), check=True)
            (self.gitdir / "objects" / "info").mkdir(parents=True, exist_ok=True)
            (self.gitdir / "objects" / "info" / "alternates").write_text(f"{objects}\n", encoding="utf-8")
        except (OSError, subprocess.SubprocessError):
            raise Fail(FILE_DIFFERS) from None

    def close_scratch(self) -> None:
        if self.scratch is not None:
            shutil.rmtree(self.scratch, ignore_errors=True)

    def reply(self, argv: Sequence[str]) -> object:
        try:
            return json.loads(self.run(argv).decode("utf-8"))
        except ValueError:
            raise Fail(HOST) from None


def _objects_of(top: Path) -> Path | None:
    """The object folder of the repository that holds `top` (the main checkout, for a base layout under its state
    root), found by looking for its `.git` upward: no git command and no configuration is read to find it."""
    for folder in (top.resolve(), *top.resolve().parents):
        marker = folder / ".git"
        if marker.is_dir():
            return marker / "objects"
        if marker.is_file():
            try:
                line = marker.read_text(encoding="utf-8").strip()
                gitdir = (folder / line.removeprefix("gitdir:").strip()).resolve()
                common = gitdir / "commondir"
                base = (gitdir / common.read_text(encoding="utf-8").strip()).resolve() if common.is_file() else gitdir
            except OSError:
                return None
            return base / "objects"
    return None


def _text(item: object, key: str) -> str:
    value = item.get(key) if isinstance(item, dict) else None
    return value if isinstance(value, str) else ""


def read_runs(reply: object) -> list[Run]:
    if not isinstance(reply, list):
        raise Fail(HOST)
    runs = []
    for item in reply:
        if not isinstance(item, dict) or isinstance(item.get("databaseId"), bool) \
                or not isinstance(item.get("databaseId"), int):
            raise Fail(HOST)
        runs.append(Run(item["databaseId"], _text(item, "headSha"), _text(item, "event"), _text(item, "status"),
                        _text(item, "conclusion"), _text(item, "createdAt"), _text(item, "url")))
    return runs


def read_view(reply: object) -> View:
    if not isinstance(reply, dict) or not isinstance(reply.get("jobs"), list):
        raise Fail(HOST)
    jobs: dict[str, str] = {}
    ids: dict[str, int] = {}
    for item in reply["jobs"]:
        name = _text(item, "name")
        if not name:
            raise Fail(HOST)
        jobs[name] = _text(item, "conclusion")
        number = item.get("databaseId") if isinstance(item, dict) else None
        if isinstance(number, int) and not isinstance(number, bool):
            ids[name] = number
    return View(_text(reply, "status"), _text(reply, "conclusion"), _text(reply, "headSha"), jobs, _text(reply, "url"),
                ids)


def check_workflow_file(ctx: Context) -> None:
    """CIS-B11: the workflow file at the commit is, byte for byte, the file of the layout this program starts in."""
    try:
        held = (ctx.top / WORKFLOW_PATH).read_bytes()
        done = subprocess.run(ctx.git("show", f"{ctx.commit}:{WORKFLOW_PATH}"), cwd=ctx.scratch, env=ctx.env,
                              stdin=subprocess.DEVNULL, capture_output=True, timeout=ctx.call_limit(), check=False)
    except (OSError, subprocess.SubprocessError):
        raise Fail(FILE_DIFFERS) from None
    if done.returncode != 0 or done.stdout != held:
        raise Fail(FILE_DIFFERS)


def view_of(ctx: Context, run_id: int) -> View:
    view = read_view(ctx.reply(ctx.host("run", "view", str(run_id), "--json", "status,conclusion,headSha,url,jobs")))
    if not view.url.startswith(RUN_URL_START):  # a run of another repository is no run of this one
        raise Fail(OTHER_COMMIT)
    return dataclasses.replace(view, run_id=run_id)


LOG_UNREADABLE = "log unreadable"
LOG_TOO_LONG = "log too long"
NO_TEST_NAMED = "no failing test named"
LOG_TOO_LONG_MARK = "\x00" + LOG_TOO_LONG
LOG_CAP = 8_388_608  # the most bytes of one job's log that are read
COMMANDS_FILE = "tempergraph.commands.json"
COLOUR = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
STAMP = re.compile(r"^\ufeff?\d{4}-\d\d-\d\dT[\d:.]+Z ?")
ID_MAX = 300  # the most characters of a failing test's id
TESTS_MAX = 100  # the most failing-test lines in the text
# What an id never holds: whitespace, a control character (an escape sequence that a terminal would act on), and a `/`,
# `\` or `~` that no letter, digit, `.` or `_` directly precedes (an absolute or home path). A `..` part is a whole part
# between `/`, `\`, `[`, `]`, `::` or an end of the id.
ID_REFUSED = re.compile(r"\s|[\x00-\x1f\x7f-\x9f]|(?<![\w.])[/\\~]")
ID_PARTS = re.compile(r"[/\\\[\]]|::")


def declared_reading(ctx: Context) -> tuple[re.Pattern[str], re.Pattern[str]] | None:
    """The `names` and the `pattern` that the file of commands of the layout declares (`test_file_failures`) for the
    command asked, compiled; None when the file, the entry or a form is missing or invalid. Neither form is typed here."""
    try:
        declared = json.loads((ctx.top / COMMANDS_FILE).read_text(encoding="utf-8"))
        entries = declared["test_file_failures"]
        entry = next(v for k, v in entries.items() if " ".join(k.split()) == " ".join(ctx.command.split()))
        names, pattern = re.compile(entry["names"]), re.compile(entry["pattern"])
    except (OSError, ValueError, KeyError, TypeError, AttributeError, StopIteration, re.error):
        return None
    return (names, pattern) if names.groups >= 1 else None


def job_log(ctx: Context, view: View, name: str) -> str | None:
    """The log of one job, asked for once; None when the host refuses it or gives it after the wait ends, and
    `LOG_TOO_LONG_MARK` for a log over `LOG_CAP` bytes."""
    number = view.job_ids.get(name)
    if number is None or ctx.now() >= ctx.wait_ends:
        return None
    try:
        # the host's interface for one job's log: it gives the log of a job that has ended whether or not its run has
        # ended (the run view refuses it while the run works) and names the repository in its path
        done = subprocess.run(["gh", "api", f"repos/{REPOSITORY}/actions/jobs/{number}/logs"],
                              cwd=ctx.scratch or ctx.top, env=ctx.env, stdin=subprocess.DEVNULL,
                              capture_output=True, timeout=ctx.call_limit(), check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    if done.returncode != 0 or ctx.now() > ctx.wait_ends:
        return None
    if len(done.stdout) > LOG_CAP:
        return LOG_TOO_LONG_MARK
    return done.stdout.decode("utf-8", errors="replace")


def names_in(log: str, names: re.Pattern[str]) -> tuple[list[tuple[str, str]], int]:
    """The failing tests a log names, in its order: (id, the line cut at the end of the id), the host's prefix and the
    colour codes removed, and the number of failing-test lines refused. An id names a test of the command's folder only
    when it is at most `ID_MAX` characters and holds no whitespace (nothing is stripped from it), no `..` part and no
    absolute or home path."""
    found: list[tuple[str, str]] = []
    refused = 0
    for raw in log.splitlines():
        line = STAMP.sub("", COLOUR.sub("", raw))
        match = names.search(line)
        if match is None:
            continue
        ident = match.group(1)
        if len(ident) > ID_MAX or ID_REFUSED.search(ident) or ".." in ID_PARTS.split(ident):
            refused += 1
            continue
        found.append((ident, line[:match.end(1)]))
    return found, refused


def classify(ctx: Context, suite: Suite, view: View) -> Verdict:
    """The answer from a run that is ready, the first condition that applies in the order of CIS-B24."""
    if view.head != ctx.commit:
        raise Fail(OTHER_COMMIT)
    read = {name: view.jobs.get(name) for name in suite.jobs}
    if view.conclusion == "cancelled" or "cancelled" in read.values():
        raise Fail(CANCELLED)
    if any(conclusion is None for conclusion in read.values()):
        raise Fail(MISSING)
    if "" in read.values():  # a job of an ended run whose conclusion the host does not give
        raise Fail(STILL_RUNNING)
    if "skipped" in read.values():
        raise Fail(SKIPPED)
    ok = [f"{name}: {c}" for name, c in read.items() if c == "success"]
    failed = [name for name, c in read.items() if c != "success"]
    if failed and not suite.alone:
        raise Fail(NOT_ATTRIBUTABLE)
    reading = declared_reading(ctx) if failed else None
    bad: list[str] = []
    tests: dict[str, str] = {}  # each failing test once, at its first place
    every_job_named = True
    refused = 0  # failing-test lines whose id is refused
    for name in failed:  # the log of each job that did not succeed, once, and no other
        log = job_log(ctx, view, name) if reading is not None else ""
        found, cut = names_in(log, reading[0]) if log and log != LOG_TOO_LONG_MARK and reading is not None else ([], 0)
        refused += cut
        word = LOG_TOO_LONG if log == LOG_TOO_LONG_MARK else LOG_UNREADABLE if log is None else "" if found else NO_TEST_NAMED
        if reading is None:
            word = NO_TEST_NAMED
        for ident, line in found:
            tests.setdefault(ident, line)
        every_job_named = every_job_named and not word
        bad.append(f"{name}: {read[name]}" + (f" ({word})" if word else ""))
    text = list(tests.values())[:TESTS_MAX]  # the first tests in the order of the jobs' lines and then of the logs
    if failed and every_job_named and not refused and len(tests) <= TESTS_MAX:
        text.append(f"{len(tests)} failed test{'s' if len(tests) != 1 else ''}")
    return Verdict(1 if failed else 0, tuple(ok + bad + text))


def ready(suite: Suite, view: View) -> bool:
    """CIS-B27: the run is ready for the command when it has ended, or when it lists every job of the command and each
    has a conclusion, whatever the run's other jobs are doing."""
    if view.status == "completed":
        return True
    return all(view.jobs.get(name) for name in suite.jobs)


MAX_VIEWS = 5  # the most views of runs that have not ended for one ask


def find_run(ctx: Context, suite: Suite) -> tuple[Run | None, Run | None]:
    """The newest run of a push or a manual dispatch of the repository whose head is the commit that is ready for the
    command: the newest ended run, else the newest not-ended run newer than it that is ready (at most `MAX_VIEWS`
    views). When none is ready, the newest run that has not ended, to wait for."""
    runs = read_runs(ctx.reply(ctx.host("run", "list", "--workflow", WORKFLOW, "--commit", ctx.commit,
                                        "--json", RUN_FIELDS, "--limit", "50")))
    mine = [r for r in runs if r.event in READ_EVENTS and r.head == ctx.commit and r.url.startswith(RUN_URL_START)]
    ended = [r for r in mine if r.status == "completed"]
    newest_ended = max(ended, key=lambda r: r.created) if ended else None
    newer = sorted((r for r in mine if r.status != "completed"
                    and (newest_ended is None or r.created > newest_ended.created)),
                   key=lambda r: r.created, reverse=True)
    for run in newer[:MAX_VIEWS]:
        if ready(suite, view_of(ctx, run.id)):
            return run, None
    if newest_ended is not None:
        return newest_ended, None
    return None, newer[0] if newer else None


def wait_for(ctx: Context, suite: Suite, run_id: int) -> View:
    """The run `run_id` once it is ready for the command, looking every `POLL_S` seconds until the wait ends."""
    while True:
        view = view_of(ctx, run_id)
        if ready(suite, view):
            return view
        left = ctx.wait_ends - ctx.now()
        if left <= 0:
            raise Fail(STILL_RUNNING)
        ctx.sleep(min(POLL_S, left))


def choose_address(ctx: Context, ref: str) -> str:
    """The first address of `PUSH_URLS` at which a push of the commit under `ref` would be taken: a push with
    `--dry-run`, which writes nothing, no prompt and a short limit. A ref of that name that is already there ends it."""
    for address in PUSH_URLS:
        try:
            held = ctx.run(ctx.git("ls-remote", "--heads", address, f"refs/heads/{ref}"), limit=min(REACH_S, ctx.call_limit()))
            if held.strip():  # a ref of that name is not this program's: it is neither pushed over nor removed
                raise Fail(NOT_PUSHABLE)
            ctx.run(ctx.git("push", "--dry-run", "--quiet", "--no-verify", address, f"{ctx.commit}:refs/heads/{ref}"),
                    limit=min(REACH_S, ctx.call_limit()))
        except Fail as failed:
            if failed.word == NOT_PUSHABLE:
                raise
            continue
        return address
    raise Fail(NOT_PUSHABLE)


def ask(ctx: Context, suite: Suite) -> Verdict:
    """CIS-B6: push one ref that names the commit, ask for one manual run on it and wait for that run."""
    if ctx.wait_ends - ctx.now() < MIN_POLL_S:
        raise Fail(NO_ANSWER)
    ref = f"tg-ask/{ctx.commit[:12]}-{secrets.token_hex(4)}"
    remote = choose_address(ctx, ref)
    ctx.made.append((remote, ref))  # before the push: a push that fails after the remote holds the ref leaves none
    try:
        subprocess.run(ctx.git("push", "--quiet", "--no-verify", remote, f"{ctx.commit}:refs/heads/{ref}"),
                       cwd=ctx.scratch, env=ctx.env, stdin=subprocess.DEVNULL, capture_output=True,
                       timeout=ctx.call_limit(), check=True)
    except (OSError, subprocess.SubprocessError):
        raise Fail(NOT_PUSHABLE) from None
    ctx.asked_ref = ref
    ctx.run(ctx.host("workflow", "run", WORKFLOW, "--ref", ref))
    listed = False
    while True:
        runs = [r for r in read_runs(ctx.reply(ctx.host("run", "list", "--workflow", WORKFLOW, "--branch", ref,
                                                        "--json", RUN_FIELDS))) if r.url.startswith(RUN_URL_START)]
        if runs:
            listed = True
            view = view_of(ctx, max(runs, key=lambda r: r.created).id)
            if ready(suite, view):
                ctx.own_ended = view.status == "completed"
                ctx.own_answered = True  # a run that goes on is left to end: the next ask reads it (CIS-B28)
                return classify(ctx, suite, view)
        left = ctx.wait_ends - ctx.now()
        if left <= 0:
            raise Fail(STILL_RUNNING if listed else NO_ANSWER)
        ctx.sleep(min(POLL_S, left))


def cancel_own(ctx: Context) -> None:
    """A run this program asked for, whose wait ended with no answer from it, is cancelled: only a run on its own ref,
    never another. A run it answered from is left to end."""
    if not ctx.asked_ref or ctx.own_ended or ctx.own_answered:
        return
    limit = max(2.0, ctx.reserve / 4)
    try:
        runs = read_runs(json.loads(ctx.run(ctx.host("run", "list", "--workflow", WORKFLOW, "--branch", ctx.asked_ref,
                                                      "--json", RUN_FIELDS), limit=limit).decode("utf-8")))
        for run in runs:
            if run.status != "completed" and run.url.startswith(RUN_URL_START):
                ctx.run(ctx.host("run", "cancel", str(run.id)), limit=limit)
    except (Fail, ValueError):
        pass


def remove_refs(ctx: Context) -> None:
    """CIS-B17: remove each ref this program made, trying a second time when the first removal fails."""
    for remote, ref in list(ctx.made):
        for _ in range(2):
            try:
                subprocess.run(ctx.git("push", "--quiet", "--no-verify", remote, "--delete", f"refs/heads/{ref}"),
                               cwd=ctx.scratch, env=ctx.env, stdin=subprocess.DEVNULL, capture_output=True,
                               timeout=max(2.0, ctx.reserve / 2), check=True)
            except (OSError, subprocess.SubprocessError):
                continue
            ctx.made.remove((remote, ref))
            break


def decide(ctx: Context) -> Verdict:
    suite = SUITES.get(" ".join(ctx.command.split()))
    if suite is None:
        raise Fail(NOT_A_SUITE)
    if FULL_ID.fullmatch(ctx.commit) is None:
        raise Fail(OTHER_COMMIT)
    ctx.open_scratch()
    check_workflow_file(ctx)
    found, running = find_run(ctx, suite)
    if found is not None:
        view = view_of(ctx, found.id)
        if not ready(suite, view):
            raise Fail(STILL_RUNNING)
        return classify(ctx, suite, view)
    if running is not None:  # a run of the commit is on its way: wait for it, ask for no second one
        return classify(ctx, suite, wait_for(ctx, suite, running.id))
    return ask(ctx, suite)


def seconds_of(text: str) -> float:
    try:
        return max(0.0, float(int(float(text))))
    except (ValueError, OverflowError):
        return 0.0


def _ignore_term() -> None:
    """Ignore a second SIGTERM while the refs are removed, only when this program set its own handler (as a script);
    a caller that runs `main` in its own process keeps its signals."""
    with contextlib.suppress(ValueError):  # not the main thread: the caller owns the signals
        if signal.getsignal(signal.SIGTERM) is _on_term:
            signal.signal(signal.SIGTERM, signal.SIG_IGN)


def main(argv: Sequence[str] | None = None, env: Mapping[str, str] | None = None, *,
         now: Callable[[], float] = time.monotonic, sleep: Callable[[float], None] = time.sleep,
         top: Path | None = None) -> int:
    """Answer for the command and commit in `env`; the exit code is 0 with an answer line, 2 with none."""
    given = dict(os.environ if env is None else env)
    start = now()
    ctx = Context(
        commit=given.get("TEMPERGRAPH_OUTSIDE_COMMIT", ""), command=given.get("TEMPERGRAPH_OUTSIDE_COMMAND", ""),
        top=top or Path(__file__).resolve().parent.parent, env={**{k: v for k, v in given.items() if k not in GIT_PLACE_VARS + GIT_TRANSPORT_VARS}, "GIT_TERMINAL_PROMPT": "0"},
        now=now, sleep=sleep, start=start, seconds=seconds_of(given.get("TEMPERGRAPH_OUTSIDE_SECONDS", "0")))
    verdict: Verdict | None = None
    word = ""
    try:
        try:
            verdict = decide(ctx)
        except Fail as failed:
            word = failed.word
        finally:
            _ignore_term()
            try:
                cancel_own(ctx)
                remove_refs(ctx)
            finally:
                ctx.close_scratch()
    except Exception:
        return 2
    except Terminated:
        return 2
    text = "\n".join(verdict.lines) if verdict else ""
    print(json.dumps({"commit": ctx.commit, "command": ctx.command, "finished": verdict is not None,
                      "exit_code": verdict.exit_code if verdict else None,
                      "seconds": round(max(0.0, now() - start), 3), "tail": text if verdict else word,
                      "output": text}))
    return 0


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, _on_term)
    sys.exit(main())
