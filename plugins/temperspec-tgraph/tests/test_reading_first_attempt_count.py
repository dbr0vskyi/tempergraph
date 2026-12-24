"""The first-attempt count of a thread's gap readings (spec reading-first-attempt-count, RFA-*): the counting rule on the
run log of a fixture run with stand-in executors, and the documented command line over the records of that thread."""

from __future__ import annotations

import contextlib
import importlib
import json
import subprocess
import sys
import threading
from pathlib import Path
from typing import Any

import pytest
import test_gap_finding_check as gfc
import test_parallel_reading as pr
from tempergraph.contracts import SessionRequest, SessionResult
from tempergraph.executors.registry import Registry
from tempergraph.executors.standins import answer
from tempergraph.run.runner import RunSettings, start

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "workflow" / "temperspec" / "first_attempt.py"
count = importlib.import_module("tgwf_temperspec.first_attempt").count


class Ends(gfc.Script):
    """A scripted stand-in that ends the run in its second visit of the reading step: G1's reading is read once more
    (its check fails once), and no other reading of that visit is let through before that check is written."""

    def __init__(self, *a: Any, **kw: Any) -> None:
        super().__init__(*a, **kw)
        self.second_visit = threading.Event()

    def run_step(self, req: SessionRequest, sink: Any) -> SessionResult:
        unit, item = self.whose(req)
        if unit == "read_gap":
            seen = self.count("step", "read_gap", item)  # the sessions of the item that were started before this one
            if item == "G1" and seen == 3:  # the first session of G1's second visit has been checked: end the run
                self.second_visit.set()
                raise pr.Stop("the second visit's check has been written")
            if item == "G2" and seen == 1:  # G2's second visit ends with no findings line, so no check is made of it
                with self.lock:
                    self.counts["step.read_gap.G2"] = self.counts.get("step.read_gap.G2", 0) + 1
                    self.sessions.append({"kind": "step", "unit": unit, "item": item, "prompt": req.prompt})
                return answer("Read it, nothing to report.", session_id="s-G2-quiet")
            if item == "G2" and seen == 2:
                self.second_visit.wait(30)
                raise pr.Stop("the quiet reading of G2 is not repeated")
        return super().run_step(req, sink)


@pytest.fixture(scope="module")
def thread(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Ends]:
    """The state of a fixture run: G1's reading fails its check and passes at the second attempt, G2's passes at its
    first, and after a rewind to the reading step G1's reading fails its check once more."""
    root = tmp_path_factory.mktemp("rfa")
    ex = Ends({"G1": [gfc.BAD_ID, gfc.GOOD, gfc.BAD_ID], "G2": [gfc.GOOD]}, gaps=2, route="discovery")
    repo = pr._repo(root / "repo", gfc.FILES)
    reg = Registry()
    reg.register(ex)
    settings = RunSettings(sleep=lambda s: None, flags={"code_mode.arm": "single"})
    with contextlib.suppress(pr.Stop):  # the stand-in ends the run where the planning step would start
        start(gfc._spec(), pr.TASK, {"request": "x"}, repo, reg, settings)
    with contextlib.suppress(pr.Stop):
        gfc._resume(repo, reg, "rewind:read_gap")
    return root, ex


def _log(root: Path) -> Path:
    return next(root.rglob("run.jsonl"))


def _tree(root: Path) -> dict[str, tuple[int, int]]:
    return {str(p): (p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(root.rglob("*")) if p.is_file()}


def _run_cli(*args: str) -> str:
    done = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, check=True)
    return done.stdout


def test_rfa_ac1_a_first_attempt_is_the_first_check_after_an_entry(thread: tuple[Path, Ends]) -> None:  # RFA-AC1, AC 5
    root, _ = thread
    records = [json.loads(ln) for ln in _log(root).read_text(encoding="utf-8").splitlines() if ln.strip()]
    got = count(records)
    assert (got["first_passed"], got["first_failed"]) == (1, 2)  # G1 failed, G2 passed, G1 failed again after the rewind
    assert (got["every_passed"], got["every_failed"]) == (2, 2)  # the retry that passed is no first attempt


def test_rfa_ac2_the_documented_command_line_prints_the_four_counts(thread: tuple[Path, Ends], tmp_path: Path) -> None:
    root, ex = thread  # RFA-AC2, AC 5
    before, sessions = _tree(root), len(ex.sessions)
    out = " ".join(_run_cli(str(_log(root))).split())
    assert "first attempt: 1 passed, 2 failed" in out
    assert "every attempt: 2 passed, 2 failed" in out
    assert len(ex.sessions) == sessions and _tree(root) == before  # no model session and no write

    empty = tmp_path / "empty.jsonl"
    empty.write_text(json.dumps({"kind": "unit_entered", "unit": "read_gap"}) + "\n", encoding="utf-8")
    out = " ".join(_run_cli(str(empty)).split())
    assert "first attempt: 0 passed, 0 failed" in out and "every attempt: 0 passed, 0 failed" in out
