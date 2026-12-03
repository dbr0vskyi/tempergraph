"""The ticket of a detached start and the launcher entry that starts its process (SEC-AC10, DTR-AC5)."""

from __future__ import annotations

import json
import os
import stat
import sys
import time
from pathlib import Path
from typing import Any

import pytest

from tempergraph import detach
from tempergraph.cli import detached, detached_ticket

PLANTED = "PLANTED-person-text-7f3a"


def doc() -> dict[str, Any]:
    return {"verb": "run", "words": ["demo", f"request {PLANTED}", "--task-id", "T-1"],
            "caller": {"kind": "agent", "confidence": "attested", "call_id": "c-1", "decided_by": "agent", "relay": False},
            "cwd": "/work/repo",
            "files": {"--feedback-file": f"feedback {PLANTED}", "--answers": json.dumps({"q": PLANTED}),
                      "--settings": json.dumps({"x": 1})}}


def test_ticket_is_owner_only_and_removed_when_read_SEC_AC10(tmp_path: Path) -> None:  # SEC-AC10, DTR-AC5
    root = tmp_path / "state"
    tid = detached_ticket.write(root, doc())
    path = root / "tickets" / f"{tid}.json"
    assert path.is_file() and stat.S_IMODE(path.stat().st_mode) == 0o600
    assert stat.S_IMODE(path.parent.stat().st_mode) == 0o700
    assert PLANTED in path.read_text()
    got = detached_ticket.read(root, tid)
    assert got is not None and got["verb"] == "run" and got["caller"]["call_id"] == "c-1"
    assert got["caller"]["decided_by"] == "agent" and got["caller"]["relay"] is False
    assert got["files"]["--feedback-file"] == f"feedback {PLANTED}" and got["cwd"] == "/work/repo"
    assert not path.exists()
    assert detached_ticket.read(root, tid) is None


def test_read_can_keep_the_ticket_SEC_AC10(tmp_path: Path) -> None:  # SEC-AC10
    root = tmp_path / "state"
    tid = detached_ticket.write(root, doc())
    assert detached_ticket.read(root, tid, remove=False) is not None
    assert (root / "tickets" / f"{tid}.json").exists()


def test_malformed_or_foreign_ticket_reads_as_none_SEC_AC10(tmp_path: Path) -> None:  # SEC-AC10
    root = tmp_path / "state"
    tid = detached_ticket.write(root, doc())
    other = detached_ticket.write(root, doc())
    path = root / "tickets" / f"{tid}.json"
    (root / "tickets" / f"{other}.json").write_text(path.read_text())  # a ticket holding another ticket's id
    assert detached_ticket.read(root, other) is None
    path.write_text("{not json")
    assert detached_ticket.read(root, tid) is None
    bad = detached_ticket.write(root, {**doc(), "verb": "stop"})
    assert detached_ticket.read(root, bad) is None
    assert detached_ticket.read(root, "../escape") is None
    assert detached_ticket.read(root, "missing") is None


def test_discard_removes_the_ticket_and_its_result_SEC_AC10(tmp_path: Path) -> None:  # SEC-AC10
    root = tmp_path / "state"
    tid = detached_ticket.write(root, doc())
    result = detached_ticket.result_path(root, tid)
    assert result.parent == root / "tickets" and result.name.startswith(tid)
    result.write_text("{}")
    detached_ticket.discard(root, tid)
    assert not result.exists() and not (root / "tickets" / f"{tid}.json").exists()
    detached_ticket.discard(root, tid)  # a second discard is quiet


def test_start_detached_passes_no_person_text_SEC_AC10(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # SEC-AC10, DTR-AC5
    seen: list[tuple[list[str], dict[str, str], Path | None]] = []

    def record(argv: list[str], env: Any, cwd: Path | None = None) -> bool:
        seen.append((argv, dict(env), cwd))
        return True

    monkeypatch.setattr(detach, "_spawn", record)
    monkeypatch.setenv("TEMPERGRAPH_PLANTED_ENV", "kept")
    root = tmp_path / "state"
    tid = detached_ticket.write(root, doc())
    assert detach.start_detached(tid, tmp_path / "home", cwd=tmp_path) is True
    [(argv, env, cwd)] = seen
    assert argv == [sys.executable, "-m", "tempergraph.cli.detached", tid] and cwd == tmp_path
    assert all(PLANTED not in w for w in argv) and all(PLANTED not in v for v in env.values())
    assert env["TEMPERGRAPH_HOME"] == str(tmp_path / "home") and env["TEMPERGRAPH_PLANTED_ENV"] == "kept"
    assert set(os.environ) - {"TEMPERGRAPH_HOME"} <= set(env)


def test_start_detached_refuses_an_unchecked_id_and_reports_a_failed_spawn_SEC_AC10(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # SEC-AC10
    seen: list[Any] = []
    monkeypatch.setattr(detach, "_spawn", lambda argv, env, cwd=None: seen.append(argv) or True)
    for bad in ("", "a b", "--x", "x;rm", "../t", "a" * 300, f"run {PLANTED}"):
        assert detach.start_detached(bad, tmp_path, cwd=tmp_path) is False
    assert seen == []
    monkeypatch.setattr(detach, "_spawn", lambda argv, env, cwd=None: False)
    assert detach.start_detached("abc123", tmp_path, cwd=tmp_path) is False


def test_the_thread_of_a_ticket_is_two_checked_words_SEC_AC10(tmp_path: Path) -> None:  # SEC-AC10, DTR-B7
    root = tmp_path / "state"
    good = detached_ticket.write(root, {**doc(), "thread": "demo/T-1"})
    assert (detached_ticket.read(root, good) or {}).get("thread") == "demo/T-1"
    for bad in ("../..", "../x/y", "demo/../x", "demo", "demo/", "/etc/x", "a/b/c", "demo/T 1", 7):
        tid = detached_ticket.write(root, {**doc(), "thread": bad})
        assert detached_ticket.read(root, tid) is None, bad
    assert detached.folder_of(root, "demo/T-1") == root / "runs" / "demo" / "T-1"
    assert all(detached.folder_of(root, bad) is None for bad in ("../..", "demo/../x", "a/b/c", None, 7))


def test_a_process_that_dies_at_once_is_seen_as_ended_DTR_AC4(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # DTR-AC4
    monkeypatch.setattr(detach, "DETACHED_RUN", "tempergraph_no_such_module")  # `python -m` of it exits at once
    assert detach.ended("dies1") is None  # nothing started for it
    assert detach.start_detached("dies1", tmp_path, cwd=tmp_path) is True
    deadline = time.monotonic() + 60
    while detach.ended("dies1") is None and time.monotonic() < deadline:
        time.sleep(0.05)
    assert detach.ended("dies1") not in (None, 0)


def test_the_new_module_uses_no_subprocess_SEC_AC10() -> None:  # SEC-AC10, SEC-AC1
    src = Path(detached_ticket.__file__).parent
    for name in ("detached_ticket.py", "detached.py"):
        text = (src / name).read_text()
        assert "subprocess" not in text and "os.system" not in text
