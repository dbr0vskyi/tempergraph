"""OVL-AC3: two processes that sight two causes on one open issue leave one running comment. A file-backed memory host
shared by two real processes; no live session."""

from __future__ import annotations

import fcntl
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import pytest

from tempergraph.improve import filing
from tempergraph.improve.codehost import LOOP_LABEL, MemoryCodeHost
from tempergraph.improve.filing import Candidate, Outbox, decide

from .test_loop_cause_identity import REPO, finding

FIELDS = ("issues", "comments", "thread", "pulls")
READS = ("loop_issues", "open_issues", "closed_issues", "open_pulls", "create", "comment", "edit_comment", "issue",
         "issue_comments", "close", "reopen", "comment_id")


class FileHost(MemoryCodeHost):
    """The memory host over one JSON file, each call under a file lock, so that two processes share it."""

    def __init__(self, path: str, delay: float = 0.0) -> None:
        super().__init__()
        object.__setattr__(self, "_path", Path(path))
        object.__setattr__(self, "_delay", delay)

    def _call(self, name: str, *a: Any, **k: Any) -> Any:
        with open(str(self._path) + ".lock", "a+") as lk:
            fcntl.flock(lk, fcntl.LOCK_EX)
            if self._path.exists():
                data = json.loads(self._path.read_text())
                for f in FIELDS:
                    setattr(self, f, data[f])
            if name in ("create", "comment") and self._delay:
                time.sleep(self._delay)
            out = getattr(MemoryCodeHost, name)(self, *a, **k)
            self._path.write_text(json.dumps({f: getattr(self, f) for f in FIELDS}))
            return out


for _n in READS:
    setattr(FileHost, _n, (lambda n: lambda self, *a, **k: self._call(n, *a, **k))(_n))


def seeded(path: Path, causes: list[str]) -> None:
    host = FileHost(str(path))
    body = "\n".join(f"<!-- {filing.marker(finding(None, cause=c, unit='u')['fingerprint'])} -->" for c in causes)
    host.create(REPO, "t", body, [LOOP_LABEL])


def child(root: str, hostpath: str, cause: str, delay: str) -> None:
    filing.CAUSE_HOLD_FOLDER = Path(root).parent / "holds"  # the holds of these two processes only
    host = FileHost(hostpath, float(delay))
    f = finding(["a"], cause=cause, unit="u", thread=f"demo/{cause}")
    c = Candidate(finding=f, confidence=0.9, attributed=True, lens="friction")
    filing.file([decide(c, [], REPO)], host, Outbox.at(Path(root)), issue_cap=None)


def test_two_causes_on_one_issue_make_one_running_comment(tmp_path: Path) -> None:  # OVL-AC3
    causes = ["check_fail:one", "check_fail:two"]
    seeded(tmp_path / "host.json", causes)
    env = {**os.environ, "HOME": str(tmp_path / "home"), "TEMPERGRAPH_LOOP": "off"}
    procs = [subprocess.Popen([sys.executable, "-m", "tests.test_loop_running_comment_hold", str(tmp_path / "root"),
                               str(tmp_path / "host.json"), c, "0.6"], env=env) for c in causes]
    assert [p.wait(timeout=240) for p in procs] == [0, 0]
    data = json.loads((tmp_path / "host.json").read_text())
    running = [c for c in data["thread"] if "tempergraph:seen_again=" in c["text"]]
    assert len(running) == 1 and len(data["issues"]) == 1


if __name__ == "__main__":
    child(*sys.argv[1:5])


def keyed_child(root: str, hostpath: str, failed: str, delay: str) -> None:
    filing.CAUSE_HOLD_FOLDER = Path(root).parent / "holds"
    host = FileHost(hostpath, float(delay))
    f = finding(failed.split(","), cause="judge_blocked:c1", unit="u", thread=f"demo/{failed}")
    c = Candidate(finding=f, confidence=0.9, attributed=True, lens="friction")
    filing.file([decide(c, [], REPO)], host, Outbox.at(Path(root)), issue_cap=None)


def test_a_finding_with_key_ids_and_one_without_make_one_issue(tmp_path: Path) -> None:  # OVL-AC4
    (tmp_path / "host.json").write_text(json.dumps({f: [] for f in FIELDS}))
    env = {**os.environ, "HOME": str(tmp_path / "home"), "TEMPERGRAPH_LOOP": "off"}
    procs = [subprocess.Popen([sys.executable, "-c",
                               "from tests.test_loop_running_comment_hold import keyed_child as k; import sys; k(*sys.argv[1:5])",
                               str(tmp_path / "root"), str(tmp_path / "host.json"), failed, "0.6"], env=env)
             for failed in ("c1", "c1,c2")]  # the first names no key id (its cause names `c1`), the second has `c1` and `c2`
    assert [p.wait(timeout=240) for p in procs] == [0, 0]
    assert len(json.loads((tmp_path / "host.json").read_text())["issues"]) == 1


def test_a_waiting_edit_and_a_waiting_keyed_create_take_their_holds(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # OVL-AC5
    from tempergraph.durability import lock

    monkeypatch.setattr(filing, "CAUSE_HOLD_FOLDER", tmp_path / "holds")
    taken: list[str] = []
    real = lock.exclusive

    def spy(path: Path, timeout_s: float = 60.0) -> Any:
        taken.append(str(path.relative_to(tmp_path / "holds")))
        return real(path, timeout_s)

    monkeypatch.setattr(lock, "exclusive", spy)
    box = Outbox.at(tmp_path / "root")
    box.add({"op": "edit_comment", "repo": REPO, "number": 1, "comment_id": 5, "body": "x"})
    keyed = finding(["a", "b"], cause="judge_blocked:c1")
    box.add({"op": "create", "repo": REPO, "title": "t", "body": f"<!-- tempergraph:cause={filing.cause_key(keyed)} -->",
             "keyless_cause_key": filing.cause_ids.plain_key(keyed), "labels": [], "fingerprint": "f" * 16})
    filing.file([], MemoryCodeHost(), box, issue_cap=None)
    assert any(t.startswith("running-comment/") for t in taken)
    assert sum(1 for t in taken if not t.startswith("running-comment/")) == 2  # the keyed cause and its plain key
