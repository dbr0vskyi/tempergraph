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
