"""The package's tests on workers keep to folders of their own and leave the real folders as they were
(PTS-B5, PTS-B9, PTS-B10).

The snapshot helpers below are the guard: the files that git tracks or does not ignore outside cache folders (by
content hash), and the real home folder and the real state root (by size and time). A thread running beside the
suite holds its run lock; its run folder and lock files and the files every run shares are excused, and any other
changed path fails the comparison. Nested runs start with an environment less every `PYTEST_XDIST*` name."""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from tempergraph.durability.lock import RunLock, is_held
from tempergraph.store.layout import (
    lock_path,
    run_dir,
    shared_file_in_home,
    shared_file_in_state_root,
    state_root_path,
)

PACKAGE = Path(__file__).resolve().parents[1]
CACHE_DIRS = frozenset({"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"})
# Three files of the package, light ones: the file whose test used to write into the package folder (that one test),
# and two files that read the package's tree. The sample runs twice in every suite run (workers, one process), and a
# gate or the engine's case of this file pays for it; heavy files here made this file's case 535 s of a CI share.
SAMPLE = ("tests/test_parallel_reading.py::test_diagram_files_follow_the_spec", "tests/test_package_neutrality.py",
          "tests/test_min_engine.py")
AREAS = ("home", "state_root")


def _repo_root() -> Path:
    out = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=PACKAGE, capture_output=True, text=True,
                         check=True).stdout.strip()
    return Path(out)


def repo_files_snapshot(repo: Path) -> dict[str, str]:
    """A hash of every file that git tracks or would add, outside cache folders."""
    listed = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=repo,
                            capture_output=True, check=False).stdout.decode("utf-8", "replace")
    out: dict[str, str] = {}
    for rel in sorted(p for p in listed.split("\0") if p):
        if CACHE_DIRS & set(Path(rel).parts):
            continue
        path = repo / rel
        if path.is_file():
            out[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
    return out


def stat_tree(root: Path) -> dict[str, str]:
    """Every path under `root` with its size and modification time; a folder is keyed with a trailing `/`."""
    out: dict[str, str] = {}
    if root.is_dir():
        for p in sorted(root.rglob("*")):
            try:
                st = p.lstat()
            except OSError:
                continue
            out[str(p.relative_to(root)) + ("/" if stat.S_ISDIR(st.st_mode) else "")] = f"{st.st_size}:{st.st_mtime_ns}"
    return out


def held_threads(state_root: Path) -> frozenset[tuple[str, str]]:
    """The `(workflow, task)` of each thread whose run lock is held now."""
    held: set[tuple[str, str]] = set()
    locks = state_root / "locks"
    for path in sorted(locks.glob("*/*.lock")) if locks.is_dir() else ():
        if shared_file_in_state_root(path.relative_to(state_root).as_posix()):
            continue
        workflow, task = path.parent.name, path.name[: -len(".lock")]
        if is_held(lock_path(state_root, workflow, task)):
            held.add((workflow, task))
    return frozenset(held)


def snapshot(repo: Path, home: Path, state_root: Path, *, driven: bool = False) -> dict[str, Any]:
    """The repository's files and the two real folders. A suite that an engine drives (it sets its session key) is
    not alone in the two folders: the driving engine and the runs beside it write their own files there, so only
    the repository is read then."""
    folders = {"home": home, "state_root": state_root}
    if driven:
        return {"repo": repo_files_snapshot(repo), "home": {}, "state_root": {}, "folders": folders,
                "held": frozenset()}
    return {"repo": repo_files_snapshot(repo), "home": stat_tree(home), "state_root": stat_tree(state_root),
            "folders": folders, "held": held_threads(state_root)}


def _differing(a: dict[str, str], b: dict[str, str]) -> list[str]:
    return sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))


def _owned_by_a_held_thread(path: Path, state_root: Path, held: frozenset[tuple[str, str]]) -> bool:
    for workflow, task in held:
        folder, lock = run_dir(state_root, workflow, task), lock_path(state_root, workflow, task)
        if path == folder or folder in path.parents or path in (lock, lock.with_suffix(".holder.json")):
            return True
    return False


def compare(before: dict[str, Any], after: dict[str, Any]) -> list[str]:
    """The changed paths that fail the guard, as `area:path`: the repository in full; with no run lock held at
    either moment every changed path of the two real folders; with one held, only a path that is neither a held
    thread's nor a file every run shares."""
    failures = [f"repo:{k}" for k in _differing(before["repo"], after["repo"])]
    held = before["held"] | after["held"]
    state_root = after["folders"]["state_root"]
    for area in AREAS:
        shared = shared_file_in_home if area == "home" else shared_file_in_state_root
        for key in _differing(before[area], after[area]):
            rel = key.rstrip("/")
            if held and (key.endswith("/") or shared(rel) or _owned_by_a_held_thread(
                    after["folders"][area] / rel, state_root, held)):
                continue
            failures.append(f"{area}:{key}")
    return failures


def _env(**extra: str) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTEST_XDIST")}
    env.update(extra)
    return env


def _run_sample(cwd: Path, files: tuple[str, ...], *workers: str, env: dict[str, str] | None = None
                ) -> subprocess.CompletedProcess[str]:
    cmd = [sys.executable, "-m", "pytest", "-o", "addopts=", "-p", "no:cacheprovider", "-q", *workers, *files]
    return subprocess.run(cmd, cwd=cwd, env=env or _env(), capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, timeout=1500, check=False)


def _counts(output: str) -> dict[str, int]:
    for line in reversed(output.strip().splitlines()):
        found = re.findall(r"(\d+) (passed|failed|skipped|error|errors)", line)
        if found and " in " in line:
            return {word: int(n) for n, word in found}
    return {}


def _real_folders() -> tuple[Path, Path, Path]:
    repo = _repo_root()
    return repo, Path.home() / ".tempergraph", state_root_path(repo)


@pytest.fixture(scope="module")
def sample_runs() -> dict[str, Any]:
    """The sample on two workers and in one process, with the real folders compared around the run on workers."""
    repo, home, state_root = _real_folders()
    driven = "TEMPERGRAPH_SESSION_KEY" in os.environ
    before = snapshot(repo, home, state_root, driven=driven)
    on_workers = _run_sample(PACKAGE, SAMPLE, "-n", "2", "--dist", "loadfile")
    after = snapshot(repo, home, state_root, driven=driven)
    one_process = _run_sample(PACKAGE, SAMPLE, "-n", "0")
    return {"workers": on_workers, "single": one_process, "before": before, "after": after}


def test_pts_ac5_the_sample_passes_and_skips_the_same_tests_on_workers(sample_runs: dict[str, Any]) -> None:  # PTS-AC5, task AC 3
    workers, single = sample_runs["workers"], sample_runs["single"]
    assert workers.returncode == 0, workers.stdout + workers.stderr
    assert single.returncode == 0, single.stdout + single.stderr
    counts = _counts(workers.stdout)
    assert counts.get("passed", 0) > 0 and "failed" not in counts
    assert counts == _counts(single.stdout)


def test_pts_ac10_a_run_on_workers_leaves_the_real_folders_as_they_were(sample_runs: dict[str, Any]) -> None:  # PTS-AC10, task AC 4
    assert compare(sample_runs["before"], sample_runs["after"]) == []


def test_pts_ac10_a_file_written_into_the_repository_fails_the_comparison_and_is_named(tmp_path: Path) -> None:  # PTS-AC10
    repo = tmp_path / "repo"
    (repo / "tests").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    (repo / "tests" / "test_quiet.py").write_text("def test_quiet():\n    pass\n", encoding="utf-8")
    (repo / "tests" / "test_leaky.py").write_text(
        "from pathlib import Path\n\n\ndef test_leaky():\n    (Path(__file__).parents[1] / 'leaked.txt').write_text('x')\n",
        encoding="utf-8")
    home, state_root = tmp_path / "home" / ".tempergraph", tmp_path / "state"
    before = snapshot(repo, home, state_root)
    run = _run_sample(repo, ("tests/test_quiet.py", "tests/test_leaky.py"), "-n", "2", "--dist", "loadfile")
    assert run.returncode == 0, run.stdout + run.stderr
    assert _counts(run.stdout) == {"passed": 2}
    assert compare(before, snapshot(repo, home, state_root)) == ["repo:leaked.txt"]


def test_pts_ac10_only_a_held_threads_paths_and_shared_files_changing_pass(tmp_path: Path) -> None:  # PTS-AC10
    repo, home, state_root = tmp_path / "repo", tmp_path / "home", tmp_path / "state"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    (repo / "kept.txt").write_text("same", encoding="utf-8")
    home.mkdir()
    state_root.mkdir()
    (state_root / "ledger.jsonl").write_text("", encoding="utf-8")
    lock = RunLock(lock_path(state_root, "wf", "t1")).acquire()
    try:
        before = snapshot(repo, home, state_root)
        assert before["held"] == {("wf", "t1")}
        (run_dir(state_root, "wf", "t1") / "events").mkdir(parents=True)
        (run_dir(state_root, "wf", "t1") / "events" / "log.jsonl").write_text("{}", encoding="utf-8")
        (state_root / "ledger.jsonl").write_text('{"a": 1}\n', encoding="utf-8")
        (home / "index.json").write_text("{}", encoding="utf-8")
        assert compare(before, snapshot(repo, home, state_root)) == []
        (state_root / "stray.txt").write_text("x", encoding="utf-8")  # no thread owns it and no run shares it
        assert compare(before, snapshot(repo, home, state_root)) == ["state_root:stray.txt"]
    finally:
        lock.release()
    # with no lock held at either moment every changed path fails
    quiet = snapshot(repo, home, state_root)
    (home / "index.json").write_text('{"b": 2}', encoding="utf-8")
    assert compare(quiet, snapshot(repo, home, state_root)) == ["home:index.json"]


_MEETING = """\
import dataclasses
import json
import os
import subprocess
import time
from pathlib import Path

from tempergraph.api import CheckResult, Criterion, Gate, Judge, Routing, Step, Value, Workflow
from tempergraph.constants import ExitCode
from tempergraph.contracts import CheckFinding
from tempergraph.executors.registry import Registry
from tempergraph.executors.standins import answer, standin
from tempergraph.run.runner import RunSettings, start
from tempergraph.store.layout import state_root_path

NAME = {name!r}


def passes(ctx):
    return CheckResult(result="PASS", evidence="ok", findings=[CheckFinding(status="pass", criterion="c-ok")])


def test_meet_and_look(tmp_path):
    shared = Path(os.environ["RENDEZVOUS"])
    (shared / f"here-{{NAME}}").write_text("x")
    deadline = time.monotonic() + 60
    while len(list(shared.glob("here-*"))) < 2 and time.monotonic() < deadline:
        time.sleep(0.05)
    assert len(list(shared.glob("here-*"))) == 2  # both ran at the same time
    repo = tmp_path / "repo"
    repo.mkdir()
    for args in (("init", "-q", "-b", "main"), ("config", "user.email", "t@example.invalid"),
                 ("config", "user.name", "Test")):
        subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)
    (repo / "README.md").write_text("scratch\\n")
    subprocess.run(["git", "add", "README.md"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=repo, check=True, capture_output=True)
    registry = Registry()
    met = "Reviewed.\\n```json\\n" + json.dumps({{"criteria": [{{"n": 1, "status": "MET", "evidence": "the answer says ok",
                                                          "defect_in": None, "no_change": False}}],
                                               "gap": False, "confidence": 0.8}}) + "\\n```"
    registry.register(standin("claude", steps=[answer("Done\\nARTIFACT verdict: ok", session_id="s-" + NAME)],
                              judges=[answer(met, tools=("Read",), session_id="j-" + NAME)]))
    criterion = Criterion(id="c-ok", text="The answer is ok", check_method="Read the answer", severity="blocker")
    spec = dataclasses.replace(Workflow(order=["only"], routing=Routing(description="One step"),
                                        issue_repository="acme/notes", units={{
        "only": Step(prompt="Say {{request}}", tools=["read"], produces={{"verdict": Value(choices=["ok"])}},
                     gate=Gate(check=passes, judge=Judge(stance="Verify.", brief="Read the answer"),
                               criteria=[criterion]))}}), name="wf", version="0.1.0")
    out = start(spec, "t-" + NAME, {{"request": "hello"}}, repo, registry, RunSettings(sleep=lambda s: None))
    assert out.exit_code is ExitCode.FINISHED, out.message
    mine = sorted(p.name for p in (state_root_path(repo) / "runs" / "wf").iterdir())
    (shared / f"result-{{NAME}}.json").write_text(json.dumps(
        {{"tmp": str(tmp_path), "home": os.environ["TEMPERGRAPH_HOME"], "records": mine}}))
"""


def test_pts_ac9_two_tests_at_the_same_time_keep_to_folders_of_their_own(tmp_path: Path) -> None:  # PTS-AC9
    scratch, shared = tmp_path / "scratch", tmp_path / "rendezvous"
    scratch.mkdir()
    shared.mkdir()
    for name in ("a", "b"):
        (scratch / f"test_meeting_{name}.py").write_text(_MEETING.format(name=name), encoding="utf-8")
    run = _run_sample(scratch, ("test_meeting_a.py", "test_meeting_b.py"), "-n", "2", "--dist", "loadfile",
                      env=_env(RENDEZVOUS=str(shared)))
    assert run.returncode == 0, run.stdout + run.stderr
    results = {n: json.loads((shared / f"result-{n}.json").read_text(encoding="utf-8")) for n in ("a", "b")}
    assert results["a"]["tmp"] != results["b"]["tmp"]
    assert results["a"]["home"] != results["b"]["home"]
    assert results["a"]["records"] == ["t-a"] and results["b"]["records"] == ["t-b"]
