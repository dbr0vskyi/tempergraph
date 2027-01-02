"""The check preview names a source call the check's limit leaves no room for (OSS-B6, OSS-B7; OSS-AC8, OSS-AC9).
A stand-in source, no model."""

from __future__ import annotations

import io
import json
import time
from pathlib import Path
from typing import Any

from tempergraph.contracts import CallableRef, CheckFinding, CheckResult, Criterion, GateSpec
from tempergraph.run import checks as checkmod
from tempergraph.run import selfcheck

from . import test_outside_calls as shared
from .test_outside_calls import Repo

repo = shared.repo  # the fixture, shared by name

PREFIX = "python3 cmd.py"
CALL = "cd sub && python3 cmd.py -j 2"
LIMIT = 1500


def preview_check(ctx: checkmod.CheckContext) -> CheckResult:
    """A fixture check: the command of the request, asked as many times as the request says."""
    for _ in range(int(ctx.request.get("times", 1))):
        ctx.run(str(ctx.request["command"]), reuse=True, min_start_s=float(ctx.request.get("min_start_s", 0)))
    return CheckResult(result="PASS", evidence="-",
                       findings=[CheckFinding(status="pass", criterion="c1", place="-", message="-")])


GATE = GateSpec(criteria=(Criterion(text="-"),), check=CallableRef(module=__name__, qualname="preview_check"),
                check_timeout_s=LIMIT)


def _rows(root: Path, *, machine: float | None = None, reported: float | None = None) -> None:
    """Stored rows of a thread: the machine's run of the command (`machine` seconds), the source's answer (`reported`)."""
    folder = root / "T-0"
    folder.mkdir(parents=True, exist_ok=True)
    argv = ["python3", "cmd.py", "-j", "2"]
    out: list[dict[str, Any]] = []
    if machine is not None:
        out.append({"argv": argv, "cwd": "sub", "finished": True, "outcome": "finished", "duration_s": machine})
    if reported is not None:
        out.append({"argv": argv, "cwd": "sub", "finished": True, "outcome": "finished", "duration_s": reported,
                    "source": "elsewhere", "outside_result": "answered", "reported_s": reported})
    with open(folder / "command_runs.jsonl", "a", encoding="utf-8") as fh:
        for run in out:
            fh.write(json.dumps({"key": "k", "at_base": False, "run": run, "unit": "gate"}) + "\n")


def _context(r: Repo, root: Path, request: dict[str, Any], *, setting: bool = True,
             store: Path | None = None) -> checkmod.CheckContext:
    c = checkmod.CheckContext(
        unit="gate", workdir=r.root, request=request, out_dir=r.tmp / "out", allow=(PREFIX, "python3 fake.py"),
        reuse_store=store or r.tmp / f"store-{time.monotonic_ns()}.jsonl",  # a stored machine run answers the next call
        outside_results=setting, base_dir=r.tmp / "bases", runs_root=root,
        git=checkmod.GitFacts(base=shared.gitmod.git(["rev-parse", "HEAD"], r.root).strip()),
        outside_dir=r.tmp / "outside" / "wf" / "T-1")
    c.out_dir.mkdir(parents=True, exist_ok=True)
    c.deadline_at = time.monotonic() + LIMIT
    return c


def _preview(r: Repo, root: Path, command: str = CALL, *, setting: bool = True, store: Path | None = None,
             **request: Any) -> str:
    ctx = _context(r, root, {"command": command, **request}, setting=setting, store=store)
    ticket = selfcheck.issue(r.tmp / "state", GATE, ctx, thread="t", limit=3)
    out = io.StringIO()
    assert selfcheck.run(r.tmp / "state", ticket, out) == 0
    return out.getvalue()


def _lines(text: str) -> list[str]:
    return [ln for ln in text.splitlines() if "elsewhere" in ln]


def _prepare(r: Repo, bound: float = 4000) -> None:
    (r.root / "sub").mkdir(exist_ok=True)
    r.commit({"sub/cmd.py": "print('x')\n"}, "a folder")
    r.declare(bound_s=bound)


def test_oss_ac8_the_preview_names_a_source_the_limit_cannot_hold_and_the_gate_records_the_call(
        repo: Repo, tmp_path: Path) -> None:  # OSS-AC8 (OSS-B6), AC 2, AC 4
    _prepare(repo, 4000)
    root = tmp_path / "runs"
    text = _preview(repo, root, times=2)
    (line,) = _lines(text)  # once for a call asked twice
    assert PREFIX in line and "sub" in line and "not asked" in line and "no room" in line
    assert "-j 2" not in text  # no argument text
    assert repo.starts() == 0
    gate = _context(repo, root, {}).run(CALL, reuse=True)  # the gate's own check keeps its record
    assert (gate.source, gate.outside_result, gate.outside_reason) == ("elsewhere", "not asked", "no room")
    assert repo.starts() == 0
    # the same when a usual time is known: 1.25 times 1,600 s is 2,000 s, still above the limit
    _rows(root, reported=1600)
    (known,) = _lines(_preview(repo, root))
    assert "not asked" in known and "no room" in known
    # no line for a call the limit holds, a command with no source, a command a stored run answers, or outside results off
    assert _lines(_preview(repo, root, setting=False)) == []
    assert _lines(_preview(repo, root, "python3 fake.py")) == []
    _prepare(repo, 1000)
    assert _lines(_preview(repo, tmp_path / "a")) == []
    _prepare(repo, 4000)
    kept = tmp_path / "kept.jsonl"
    _context(repo, tmp_path / "b", {}, setting=False, store=kept).run(CALL, reuse=True)  # the machine's run is stored
    assert _lines(_preview(repo, tmp_path / "c", store=kept)) == []


def test_oss_ac9_the_line_gives_the_seconds_the_limit_has_to_leave(repo: Repo, tmp_path: Path) -> None:
    # OSS-AC9 (OSS-B7), AC 2, AC 4
    _prepare(repo, 4000)
    a, b, c = tmp_path / "a", tmp_path / "b", tmp_path / "c"
    _rows(a, machine=200.3)  # need 1.25 * 200.3 = 250.375 s: 4,000 + 250.375 rounds up to 4,251
    (line,) = _lines(_preview(repo, a))
    assert "4251 s" in line
    (line,) = _lines(_preview(repo, b, min_start_s=30))  # no recorded duration, a minimum start of 30 s
    assert "4030 s" in line
    _rows(c, reported=1600)  # usual time 2,000 s, the default minimum start of 0
    (line,) = _lines(_preview(repo, c))
    assert "2000 s" in line
