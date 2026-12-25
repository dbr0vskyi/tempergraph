from __future__ import annotations

import json
import os
import re
import site
import stat
import subprocess
import sys
import time
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any, TypeVar

import pytest

T = TypeVar("T")

ENGINE_ROOT = Path(__file__).resolve().parents[1]
SRC = ENGINE_ROOT / "src" / "tempergraph"
DOCS = ENGINE_ROOT.parent / "docs"
REPO_ROOT = ENGINE_ROOT.parents[2]

# The suite tests the `src` next to it, never another copy of the engine installed in the environment; child
# processes the tests start find it the same way.
_SRC_ROOT = str(ENGINE_ROOT / "src")
if sys.path[:1] != [_SRC_ROOT]:
    sys.path.insert(0, _SRC_ROOT)
os.environ["PYTHONPATH"] = os.pathsep.join(p for p in (_SRC_ROOT, os.environ.get("PYTHONPATH", "")) if p)


def workflow_packages() -> list[Path]:
    """The workflow packages next to the engine in this repository, found by their manifest. The engine's
    tests name none of them (WFM-AC4, ADR `the-engine-names-no-workflow`)."""
    return sorted(p.parent for p in (REPO_ROOT / "plugins").glob("*/tempergraph.json"))


def workflow_names() -> list[str]:
    """Each package's workflow name and plugin name, in the hyphen and underscore spellings."""
    import json

    names: set[str] = set()
    for root in workflow_packages():
        name = str(json.loads((root / "tempergraph.json").read_text(encoding="utf-8"))["name"])
        names |= {name, name.replace("-", "_"), root.name, root.name.replace("-", "_")}
    return sorted(names)


REAL_HOME = Path.home()
"""The home folder of whoever started the suite, read once before any test moves `HOME`: only the session guard
looks at it, and only at its `.tempergraph`."""

HOME_VARS = ("HOME", "USERPROFILE")  # what `Path.home()` reads, on POSIX and on Windows
SIGN_IN_FOLDER_VAR = "CLAUDE_CONFIG_DIR"  # moves the folder that holds the `claude` sign-in file
_USER_BASE = site.getuserbase()  # a changed HOME must not hide the user's installed packages from a child process

CALLER_ENGINE_VARS = (
    "TEMPERGRAPH_STATE_ROOT",
    "TEMPERGRAPH_CALLER",
    "TEMPERGRAPH_CALLER_APP",
    "TEMPERGRAPH_SUPERVISOR_TOKEN",
    "TEMPERGRAPH_SESSION_KEY",  # a suite run from inside an engine session is not a step driving the engine (PRV-B13)
    "TEMPERGRAPH_AUTONOMY",  # a machine that holds the improvement loop's filing must not hold a test's (issue 185)
    "TEMPERGRAPH_SCHEDULE_TOKEN",  # a suite started by a scheduled run is not itself a scheduled fire (PRV-B13)
    "TEMPERGRAPH_FLUSHER",  # the caller's `off` or `inline` would change what a run's exit starts
)
"""The engine variables of the caller that no test sees (TST-B13): each one changes what a run does, so a test that
needs one sets it. `TEMPERGRAPH_HOME` and `TEMPERGRAPH_LOOP` are set, not cleared, by the fixture below."""

GIT_CONFIG = """\
[user]
\tname = Test
\temail = test@example.invalid
[commit]
\tgpgsign = false
[init]
\tdefaultBranch = main
[maintenance]
\tauto = false
[gc]
\tauto = 0
"""
"""The global git configuration of every test, in its temporary home: an empty home gives git no identity, and
git's own background maintenance after a commit would hold `objects/maintenance.lock` while a test compares a
repository before and after a command. A test's own repository configuration still wins over it."""


@pytest.fixture(autouse=True)
def _isolated_home(request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory,
                   monkeypatch: pytest.MonkeyPatch) -> None:
    """No test touches the real home folder or a real state root (WSP-AC2), and no test sees the caller's sign-in
    or its engine settings (TST-B13): the user home is a temporary folder and the credential variables and
    `CALLER_ENGINE_VARS` are unset, so a test that needs a sign-in or a setting creates it. A `live` test is the exception: it runs the real, signed-in `claude`."""
    from tempergraph.schedule.credentials import CREDENTIAL_NAMES

    home = tmp_path_factory.mktemp("home")
    monkeypatch.setenv("TEMPERGRAPH_HOME", str(home / ".tempergraph"))
    monkeypatch.setenv("TEMPERGRAPH_LOOP", "off")  # no detached loop child from a test run (SIL-B1)
    for var in CALLER_ENGINE_VARS:
        monkeypatch.delenv(var, raising=False)
    if "live" in request.node.keywords:
        return
    (home / ".gitconfig").write_text(GIT_CONFIG, encoding="utf-8")
    for var in HOME_VARS:
        monkeypatch.setenv(var, str(home))
    monkeypatch.setenv("PYTHONUSERBASE", os.environ.get("PYTHONUSERBASE") or _USER_BASE)
    for var in (*sorted(CREDENTIAL_NAMES), SIGN_IN_FOLDER_VAR):
        monkeypatch.delenv(var, raising=False)


@pytest.fixture(autouse=True)
def _isolated_cause_holds(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> None:
    """ICAP-AC17: no test writes the machine's folder of cause holds; each test gets a folder of its own, shared by
    the filings of that test. `raising=False` so the suite loads where the constant is missing."""
    monkeypatch.setattr("tempergraph.improve.filing.CAUSE_HOLD_FOLDER", tmp_path_factory.mktemp("cause-holds"),
                        raising=False)


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


@pytest.fixture
def no_real_model(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """For a test that lets a pass of the loop run (`TEMPERGRAPH_LOOP=inline`): a stub `claude` first on `PATH` that
    leaves a marker and fails on any call but `--version`, and a `child.launch` that starts no process. The test fails
    when either was reached."""
    from tempergraph.improve import child

    bindir = tmp_path / "no-model-bin"
    bindir.mkdir()
    marker = bindir / "claude-was-called"
    stub = bindir / "claude-stub.py"
    stub.write_text("import sys\n"
                    "if sys.argv[1:] == ['--version']:\n"
                    "    print('0.0.0 (stub)')\n"
                    "    raise SystemExit(0)\n"
                    f"open({str(marker)!r}, 'w').close()\n"
                    "raise SystemExit(1)\n", encoding="utf-8")
    exe = bindir / "claude"
    exe.write_text(f"#!{sys.executable}\n" + stub.read_text(encoding="utf-8"), encoding="utf-8")
    exe.chmod(exe.stat().st_mode | stat.S_IEXEC)
    if sys.platform == "win32":  # `shutil.which` there finds only a file with a `PATHEXT` extension
        (bindir / "claude.cmd").write_text(f'@"{sys.executable}" "{stub}" %*\n', encoding="utf-8")
    monkeypatch.setenv("PATH", f"{bindir}{os.pathsep}{os.environ.get('PATH', '')}")
    launched: list[Any] = []

    def launch(*args: Any, **kwargs: Any) -> bool:
        launched.append((args, kwargs))
        return False

    monkeypatch.setattr(child, "launch", launch)
    yield
    assert not marker.exists(), "the real model command was called"
    assert not launched, "a detached loop child was launched"


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """A scratch git repository with one commit."""
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "user.email", "test@example.invalid")
    _git(root, "config", "user.name", "Test")
    (root / "README.md").write_text("scratch\n")
    _git(root, "add", "README.md")
    _git(root, "commit", "-q", "-m", "init")
    return root


def hash_tree(root: Path) -> dict[str, str]:
    import hashlib

    out: dict[str, str] = {}
    if not root.exists():
        return out
    for p in sorted(root.rglob("*")):
        if p.is_file():
            out[str(p.relative_to(root))] = hashlib.sha256(p.read_bytes()).hexdigest()
        else:
            out[str(p.relative_to(root)) + "/"] = "dir"
    return out


def hash_state(root: Path) -> dict[str, str]:
    """`hash_tree(root)` less a reader's side files, which are no state (DUR-B24): every `-shm` file, and every
    `-wal` file of at most 32 bytes, a header with no record in it. The hashes of DUR-AC24 compare this."""
    out = hash_tree(root)
    for rel in list(out):
        if rel.endswith("-shm") or (rel.endswith("-wal") and (root / rel).stat().st_size <= 32):
            del out[rel]
    return out


CEILING_S = 60.0
"""The one fixed number of seconds a timing test keeps: work that takes this long fails whatever the machine does."""


def within_calibration(work: Callable[[], T], calibration: Callable[[], object], *, k: float,
                       ceiling_s: float = CEILING_S, timer: Callable[[], float] = time.perf_counter) -> T:
    """Run `work`, `calibration`, `calibration` and `work`, in that order, each timed with `timer` in this process,
    and fail unless the shortest work time is under `ceiling_s` and at most `k` times the shortest calibration time.
    Two timings of each, so that a burst of load on one of them leaves the other to stand, and a load that starts or
    stops part way leaves one work timing on the quieter side; a delay that the code under test pays on every run is
    in both, so it still fails. All four are always timed: this reruns no failed test. Returns what the last `work`
    returned. A test hands a scripted timer (`scripted_timer`) to prove the helper without loading the machine."""

    def timed(call: Callable[[], Any]) -> tuple[float, Any]:
        started = timer()
        got = call()
        return timer() - started, got

    first_work, _ = timed(work)
    first_calibration, _ = timed(calibration)
    second_calibration, _ = timed(calibration)
    second_work, result = timed(work)
    took = min(first_work, second_work)
    calibrated = min(first_calibration, second_calibration)
    assert took < ceiling_s, (f"the work took {took:.3f} s, over the {ceiling_s:g} s ceiling "
                              f"(calibration {calibrated:.3f} s, K {k:g})")
    assert took <= k * calibrated, (f"the work took {took:.3f} s and the calibration {calibrated:.3f} s: "
                                    f"{took / calibrated if calibrated else float('inf'):.1f} times, over K {k:g}")
    return result


def scripted_timer(calibration_s: float, work_s: float) -> Callable[[], float]:
    """A timer for `within_calibration` that reports the calibration as `calibration_s` and the work as `work_s`
    seconds each time, whatever the machine does: it answers the helper's eight reads of the clock from a script,
    in the helper's order of work, calibration, calibration, work."""
    clock = iter([100.0, 100.0 + work_s, 200.0, 200.0 + calibration_s,
                  300.0, 300.0 + calibration_s, 400.0, 400.0 + work_s])
    return lambda: next(clock)


# The tests of the helper sit here, beside it; `test_supervision_cost.py` imports them so that the suite collects them
# (pytest collects no test from a conftest itself).


def test_ten_times_slower_machine_passes_within_calibration() -> None:  # AC 1 (task i288)
    for factor in (1, 10):
        within_calibration(lambda: None, lambda: None, k=4.0, timer=scripted_timer(0.05 * factor, 0.05 * factor))


def test_ten_times_slower_work_fails_within_calibration() -> None:  # AC 2 (task i288)
    with pytest.raises(AssertionError) as slow:
        within_calibration(lambda: None, lambda: None, k=4.0, timer=scripted_timer(0.05, 0.5))
    assert "0.500 s" in str(slow.value) and "0.050 s" in str(slow.value) and "K 4" in str(slow.value)
    with pytest.raises(AssertionError, match="ceiling"):
        within_calibration(lambda: None, lambda: None, k=4.0, timer=scripted_timer(10_000.0, CEILING_S))


def test_the_hook_criterion_states_a_multiple_and_no_seconds() -> None:  # SCO-AC4
    [line] = [ln for ln in (DOCS / "specs" / "supervision-cost.spec.md").read_text(encoding="utf-8").splitlines()
              if ln.startswith("- SCO-AC4 ")]
    assert "multiple" in line and "same process" in line
    assert not re.search(r"\b\d+\s?(?:ms|s)\b", line), line


# --- nested runs and the guard of the real folders (TST-B4, TST-B5) --------------------------------------------

NESTED_VAR = "TEMPERGRAPH_SUITE_NESTED"
"""Set on every pytest run that a test of the suite starts: the suite-level tests return at once when it is set,
so they never nest again, and the session guard below does not run in it."""

CACHE_DIRS = frozenset({"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".git"})

# A suite run by a session that an engine drives is not alone in the real home folder and the real state root:
# the driving engine writes its own run there (PRV-B13). The two folders are compared only when it is not.
_DRIVEN_BY_ENGINE = "TEMPERGRAPH_SESSION_KEY" in os.environ

SAMPLE_TEST_FILES = (
    "tests/test_store.py",
    "tests/test_transforms.py",
    "tests/test_rerun.py",
    "tests/test_migration.py",
    "tests/test_settings.py",
)
"""Five test files from different areas: the sample that the same-result and no-leak tests run on workers."""


NORECURSEDIRS_MARK = "TEMPERGRAPH-NORECURSEDIRS "

_NORECURSEDIRS_PROBE = f"""\
import json
import sys

import pytest


class Probe:
    def pytest_configure(self, config):
        print({NORECURSEDIRS_MARK!r} + json.dumps(list(config.getini("norecursedirs"))), flush=True)

    def pytest_collection(self, session):
        return True


root = sys.argv[1]
pytest.main(["--noconftest", "-p", "no:cacheprovider", "-o", "addopts=", "--rootdir", root, root + "/tests"],
            plugins=[Probe()])
"""


def package_norecursedirs(root: Path) -> list[str]:
    """The `norecursedirs` setting pytest takes for the package's own run: the package's, or pytest's default list
    when it sets none (TST-B14). One probe process in the package root asks pytest and collects nothing."""
    got = subprocess.run([sys.executable, "-c", _NORECURSEDIRS_PROBE, str(root)], cwd=root, capture_output=True,
                         text=True, stdin=subprocess.DEVNULL, check=False, timeout=120)
    for line in got.stdout.splitlines():
        if line.startswith(NORECURSEDIRS_MARK):
            import json

            return [str(p) for p in json.loads(line[len(NORECURSEDIRS_MARK):])]
    raise AssertionError(f"pytest did not report the norecursedirs of {root}:\n{(got.stdout + got.stderr)[-2000:]}")


def package_test_files(root: Path) -> list[str]:
    """The test files (`test_*.py` and `*_test.py`, at any depth, except under a sub-folder that pytest skips by
    the package's `norecursedirs`) of `root / "tests"`, as sorted POSIX paths relative to that folder, read from the
    folder at the moment of the call (TST-B14)."""
    import fnmatch

    folder = root / "tests"
    if not folder.is_dir():
        return []
    found = sorted({p.relative_to(folder).as_posix() for pattern in ("test_*.py", "*_test.py")
                    for p in folder.rglob(pattern) if p.is_file()})
    if not any("/" in rel for rel in found):  # only a file in a sub-folder can be under a skipped one
        return found
    patterns = package_norecursedirs(root)

    def matches(directory: Path, pattern: str) -> bool:
        """As pytest's own `fnmatch_ex`: a pattern with no separator is matched with the folder's name; one with a
        separator is matched with the folder's absolute path, and a relative one gets `*/` in front first."""
        if "/" not in pattern:
            return fnmatch.fnmatchcase(directory.name, pattern)
        absolute = directory.resolve().as_posix()
        return fnmatch.fnmatchcase(absolute, pattern if pattern.startswith("/") else "*/" + pattern)

    def skipped(directory: Path) -> bool:
        return any(matches(directory, pat) for pat in patterns)

    return [rel for rel in found
            if not any(skipped(folder.joinpath(*Path(rel).parts[: i + 1])) for i in range(len(Path(rel).parts) - 1))]


def package_pytest_command(root: Path, target: Path, *args: str) -> tuple[list[str], dict[str, str]]:
    """`python -m pytest` on `target` as a package's own run (TST-B15): the package's pytest configuration and none
    of the engine's (`-o addopts=`), the package root as rootdir so that a file in a sub-folder loads the
    `conftest.py` files of the `tests` folder as the whole-folder run does (TST-B17), the engine source and the
    package's `workflow` folder on the Python path. Run it with `root` as the working directory."""
    cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-o", "addopts=", "--rootdir", str(root),
           *args, str(target)]
    env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(ENGINE_ROOT / "src"), str(root / "workflow")])}
    return cmd, env


def is_nested() -> bool:
    return os.environ.get(NESTED_VAR) == "1"


def is_xdist_worker() -> bool:
    return bool(os.environ.get("PYTEST_XDIST_WORKER"))


def nested_env() -> dict[str, str]:
    """The environment of a nested run: not a worker, and marked as nested."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTEST_XDIST")}
    env[NESTED_VAR] = "1"
    return env


def nested_pytest(
    *args: str, scratch: bool = False, timeout: float = 900, env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    """`python -m pytest` in a child process with the engine folder as working directory and the project's own
    configuration. `scratch` is for a module outside the engine folder: its root conftest and these fixtures are
    then loaded as plugins, because pytest finds conftest files only above the tests it runs. They go in through
    `PYTEST_PLUGINS`, which registers after the runner's own plugin, as a conftest in the rootdir does (a `-p`
    plugin registers before it and would be asked its hooks too late)."""
    cmd = [sys.executable, "-m", "pytest", "-c", str(ENGINE_ROOT / "pyproject.toml"), "-p", "no:cacheprovider"]
    full_env = {**nested_env(), **(env or {})}
    if scratch:
        full_env["PYTEST_PLUGINS"] = "conftest,tests.conftest"
    return subprocess.run([*cmd, *args], cwd=ENGINE_ROOT, env=full_env, capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, timeout=timeout, check=False)


def outcome_counts(output: str) -> dict[str, int]:
    """The counts of the summary line of a run (`12 passed, 1 skipped in 3.2s`)."""
    counts: dict[str, int] = {}
    for line in reversed(output.strip().splitlines()):
        found = re.findall(r"(\d+) (passed|failed|skipped|error|errors|xfailed|xpassed|deselected)", line)
        if found and " in " in line:
            for n, word in found:
                counts[word.rstrip("s") if word == "errors" else word] = int(n)
            break
    return counts


def held_thread_locks(state_root: Path) -> frozenset[tuple[str, str]]:
    """The `(workflow, task)` of each thread whose run lock is held now, probed as `status` probes it (TST-B18,
    DUR-B4). Only `locks/<workflow>/<task>.lock` is a thread's lock: a shared file of the list is not. A state root
    with no `locks` folder gives the empty set and nothing is created."""
    from tempergraph.durability.lock import is_held
    from tempergraph.store.layout import lock_path, shared_file_in_state_root

    locks = state_root / "locks"
    if not locks.is_dir():
        return frozenset()
    held: set[tuple[str, str]] = set()
    for path in sorted(locks.glob("*/*.lock")):
        workflow, task = path.parent.name, path.name[: -len(".lock")]
        if shared_file_in_state_root(path.relative_to(state_root).as_posix()):
            continue
        if is_held(lock_path(state_root, workflow, task)):
            held.add((workflow, task))
    return frozenset(held)


def reviewed_threads(home: Path, state_root: Path) -> frozenset[tuple[str, str]]:
    """The `(workflow, task)` of each thread of `state_root` that a ticket of the improvement loop in `home` names,
    waiting or claimed (TST-B18): the loop's child writes its review into the run folder of a thread whose run has
    ended, with the run lock free. A ticket that cannot be read (claimed and removed meanwhile) names none."""
    from tempergraph.improve.child import tickets_dir

    found: set[tuple[str, str]] = set()
    folder = tickets_dir(home)
    for path in sorted(folder.glob("*")) if folder.is_dir() else ():
        try:
            t = json.loads(path.read_text(encoding="utf-8"))
            if Path(str(t["state_root"])).resolve() == state_root.resolve():
                found.add((str(t["workflow"]), str(t["task_id"])))
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return frozenset(found)


def live_thread_owns(path: Path, state_root: Path, held: frozenset[tuple[str, str]]) -> bool:
    """Whether `path` lies in the run folder of a held thread or is one of its lock files, the lock and the record
    beside it (TST-B18). It reads no pid and no process: a write by any process into the folder is the thread's."""
    from tempergraph.store.layout import lock_path, run_dir

    for workflow, task in held:
        folder, lock = run_dir(state_root, workflow, task), lock_path(state_root, workflow, task)
        if path == folder or folder in path.parents or path in (lock, lock.with_suffix(".holder.json")):
            return True
    return False


def repo_files_snapshot(repo_root: Path | None = None) -> dict[str, str]:
    """A hash of every file of the repository that git tracks or would add, outside cache folders."""
    import hashlib

    repo_root = repo_root or REPO_ROOT
    listed = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=repo_root,
                            capture_output=True, check=False).stdout.decode("utf-8", "replace")
    out: dict[str, str] = {}
    for rel in sorted(p for p in listed.split("\0") if p):
        if CACHE_DIRS & set(Path(rel).parts):
            continue
        path = repo_root / rel
        if path.is_file():
            out[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
    return out


STAT_AREAS = ("home", "state_root")
"""The two real folders the snapshot reads by size and time; the repository is the third area, read by hash."""


def _shared(area: str, rel: str) -> bool:
    from tempergraph.store.layout import shared_file_in_home, shared_file_in_state_root

    return (shared_file_in_home if area == "home" else shared_file_in_state_root)(rel)


def _base_pattern(base: Path) -> re.Pattern[bytes]:
    """A path under `base`, as the suite names it or as the file system resolves it (TST-B20): the name ends at a
    character that cannot continue a folder name, so `pytest-1` is not found in `pytest-10`."""
    names = sorted({os.fsencode(str(base)), os.fsencode(str(base.resolve()))})
    return re.compile(b"(?:" + b"|".join(re.escape(n) for n in names) + rb")(?![\w\-])")


def _lines_naming_the_base(path: Path, base: Path) -> frozenset[bytes]:
    """The lines of a file (read as bytes, a database too) that name a path under `base`."""
    pattern = _base_pattern(base)
    found: set[bytes] = set()
    try:
        with path.open("rb") as handle:
            found.update(line for line in handle if pattern.search(line))
    except OSError:
        pass
    return frozenset(found)


def real_folders_snapshot(
    *, repo_root: Path | None = None, home: Path | None = None, state_root: Path | None = None,
    driven: bool | None = None, base: Path | None = None,
) -> dict[str, Any]:
    """The repository's files, and, when nothing else drives the engine here, the real home folder's
    `.tempergraph` and the real state root, with the threads whose run lock is held now or that a ticket of the
    improvement loop names (`locks`, TST-B18).

    `base` is the suite's temporary base folder when it is known before the run (a reused `--basetemp`): the lines
    that each shared file already holds and that name it are kept, so only a line added later counts (TST-B20)."""
    from tempergraph.store.layout import state_root_path

    snap: dict[str, Any] = {"repo": repo_files_snapshot(repo_root), "locks": frozenset()}
    if _DRIVEN_BY_ENGINE if driven is None else driven:
        return snap
    folders = {"home": home or REAL_HOME / ".tempergraph", "state_root": state_root or state_root_path(REPO_ROOT)}
    snap["roots"] = folders
    for area in STAT_AREAS:
        snap[area] = stat_tree(folders[area])
    snap["locks"] = (held_thread_locks(folders["state_root"])
                     | reviewed_threads(folders["home"], folders["state_root"]))
    snap["lines"] = {}
    if base is not None:
        for area in STAT_AREAS:
            kept = {key: lines for key in snap[area] if not key.endswith("/") and _shared(area, key)
                    and (lines := _lines_naming_the_base(folders[area] / key, base))}
            snap["lines"][area] = kept
    return snap


def stat_tree(root: Path) -> dict[str, str]:
    """Every path under `root` with its size and modification time (cheap, for folders that may be large). A folder
    is keyed with a trailing `/`, as `hash_tree` keys it, so that a folder is told from a file."""
    out: dict[str, str] = {}
    if root.is_dir():
        for p in sorted(root.rglob("*")):
            try:
                st = p.lstat()
            except OSError:
                continue
            key = str(p.relative_to(root)) + ("/" if stat.S_ISDIR(st.st_mode) else "")
            out[key] = f"{st.st_size}:{st.st_mtime_ns}"
    return out


def _differing(a: dict[str, str], b: dict[str, str]) -> list[str]:
    return sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))


def changed_paths(before: dict[str, Any], after: dict[str, Any]) -> list[str]:
    """Every path that differs between two snapshots, `area:path`: the plain comparison."""
    out: list[str] = []
    for area in ("repo", *STAT_AREAS):
        out += [f"{area}:{k}" for k in _differing(before.get(area, {}), after.get(area, {}))]
    return out


def compare_real_folders(before: dict[str, Any], after: dict[str, Any], *, base: Path | None) -> list[str]:
    """The changed paths that fail the suite (TST-B5, TST-B19, TST-B20): the repository in full; with no run lock
    held at either snapshot every changed path of the home folder and the state root; with one held, only a path
    that is neither a running thread's (TST-B18) nor a shared file (LOS-B19, LOS-B20), and a shared file that
    gained a line naming a path under `base`."""
    from tempergraph.store.layout import SHARED_HOME_FILES, SHARED_STATE_ROOT_FILES, lock_path, run_dir

    entries_of = {"home": SHARED_HOME_FILES, "state_root": SHARED_STATE_ROOT_FILES}
    failures = [f"repo:{k}" for k in _differing(before["repo"], after["repo"])]
    held: frozenset[tuple[str, str]] = before.get("locks", frozenset()) | after.get("locks", frozenset())
    for area in STAT_AREAS:
        if area not in before and area not in after:
            continue
        a, b = before.get(area, {}), after.get(area, {})
        if not held:
            failures += [f"{area}:{k}" for k in _differing(a, b)]
            continue
        roots = after.get("roots") or before["roots"]
        root, state_root = roots[area], roots["state_root"]
        kept = before.get("lines", {}).get(area, {})
        # the folders on the way to a held thread's run folder and lock file (`runs/<workflow>`, `locks/<workflow>`)
        ways = {p for w, t in held for p in (*run_dir(state_root, w, t).parents, *lock_path(state_root, w, t).parents)
                if p != state_root and state_root in p.parents}
        for key in _differing(a, b):
            rel, path = key.rstrip("/"), root / key.rstrip("/")
            if live_thread_owns(path, state_root, held):
                continue
            if key.endswith("/"):
                # a folder present at both moments is not compared by itself: the files under it are
                if key in a and key in b:
                    continue
                # new or gone: excused on the way to a held thread's paths, or when a listed file lies under it
                if path in ways or _shared(area, key) or any(e.startswith(key) for e in entries_of[area]):
                    continue
                failures.append(f"{area}:{key}")
            elif not _shared(area, rel):
                failures.append(f"{area}:{key}")
            elif base is not None and _lines_naming_the_base(path, base) - kept.get(key, frozenset()):
                failures.append(f"{area}:{key} (a line names the suite's temporary base folder)")
    return failures


def pytest_sessionstart(session: pytest.Session) -> None:
    """Remember the real folders once, on the controller (never on a worker, never in a nested run) (TST-B5), and
    the controller's temporary base folder, which holds the folders of every worker (TST-B20)."""
    if is_xdist_worker() or is_nested():
        return
    config = session.config
    given = getattr(config.option, "basetemp", None)
    base = Path(given).absolute() if given else None  # named before the run: the lines it already holds count
    snapshot = real_folders_snapshot(base=base)
    if base is None:  # made by this run: nothing can name it before
        factory = getattr(config, "_tmp_path_factory", None)
        base = factory.getbasetemp() if factory is not None else None
    config.stash[_BEFORE] = (snapshot, base)


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    """Fail the session when a test changed a file of the repository, the real home or the real state root that no
    running thread or shared file excuses (WSP-AC2, TST-B19)."""
    before = session.config.stash.get(_BEFORE, None)
    if before is None:
        return
    snapshot, base = before
    changed = compare_real_folders(snapshot, real_folders_snapshot(), base=base)
    if changed:
        session.config.get_terminal_writer().line(
            "the suite changed the real folders: " + ", ".join(changed[:20]), red=True)
        session.exitstatus = pytest.ExitCode.TESTS_FAILED


_BEFORE: pytest.StashKey[tuple[dict[str, Any], Path | None]] = pytest.StashKey()


os.environ.setdefault("TEMPERGRAPH_LOG_LEVEL", "WARNING")


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    """`live` tests spend money on a signed-in `claude`: skipped unless TEMPERGRAPH_LIVE=1 (live-checks plan).
    `suite_audit` tests run the suite again file by file: skipped unless TEMPERGRAPH_SUITE_AUDIT=1 (TST-AC5)."""
    live = os.environ.get("TEMPERGRAPH_LIVE") == "1"
    audit = os.environ.get("TEMPERGRAPH_SUITE_AUDIT") == "1"
    skip_live = pytest.mark.skip(reason="live: set TEMPERGRAPH_LIVE=1 on a machine with a signed-in claude")
    skip_audit = pytest.mark.skip(reason="suite_audit: set TEMPERGRAPH_SUITE_AUDIT=1 to run every test file alone")
    for item in items:
        if "live" in item.keywords and not live:
            item.add_marker(skip_live)
        if "suite_audit" in item.keywords and not audit:
            item.add_marker(skip_audit)
