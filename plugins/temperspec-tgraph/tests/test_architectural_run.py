"""A stand-in run on a made-up repository with one architectural spec, through the package's own prepare, triage check,
question list and route: a criterion that conflicts with an architectural behaviour is asked of the owner at the one
pause (spec `architectural-behaviours`, ABH-AC1, ABH-AC2, ABH-AC4; spec `capability-list`, CAPL-AC5).

Every spec and note is a string of a made-up repository (prefix QOR)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from tempergraph.constants import ExitCode
from tempergraph.contracts import SessionRequest, SessionResult
from tempergraph.executors.registry import Registry
from tempergraph.executors.standins import answer, standin
from tempergraph.package.loader import load_package
from tempergraph.run.runner import RunSettings, start
from tempergraph.store.layout import run_dir, state_root_path

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
TASK = "T"
QUEUE_SPEC = """# Queue order
Kind: architecture

## Purpose

Orders a queue.

## Behaviours

### QOR-B1 Arrival order

WHEN items wait THE queue SHALL serve them in the order of arrival.

- GIVEN two items WHEN one is served THEN the older goes first

## Acceptance criteria

- QOR-AC1 (QOR-B1): The older of two items is served first
"""

REQUEST = ("Add a priority lane to the queue.\n\nAcceptance criteria:\n1. An item can carry a priority flag\n"
           "2. A flagged item is served before every older item\n3. The flag is shown in the listing\n")

NOTE = """# Triage: T

## Task

Add a priority lane to the queue.

## Acceptance criteria

1. An item can carry a priority flag
2. A flagged item is served before every older item
3. The flag is shown in the listing

## Intent

- Goal: g
- In scope: i
- Out of scope: o
- Assumptions: None

## Existing documents

- `docs/specs/queue-order.spec.md`: orders the queue

## Architectural behaviours

- QOR-B1: conflicts criterion 2. a flagged item jumps the order of arrival

## Uncertainties

None

## Gaps

- G1 decision needed: QOR-B1 conflicts with criterion 2. Owner decision

## Owner decisions

- G1: Criterion 2 would make QOR-B1 false; follow the criterion or keep the behaviour?
  - Options: a) keep the behaviour and stop for a changed request; b) follow criterion 2 and change the behaviour in this run
  - Default: a
  - If wrong: a run stops that could have gone on

## Route

- Deliver: code
- Route: discovery
"""

OVERVIEW = "# Overview\n\n## Purpose\n\nA queue service.\n"
NOTE_PATH = f"docs/tasks/{TASK}.triage.md"


class Stop(AssertionError):
    """The stand-in ends the run where the test has seen what it needs."""


class Stand:
    """A stand-in executor whose triage session writes the given note; its judges grade every criterion MET."""

    def __init__(self, note: str) -> None:
        self.inner = standin("claude")
        self.name = self.inner.name
        self.note = note
        self.units: list[str] = []
        self.listing = ""

    def __getattr__(self, name: str) -> Any:
        return getattr(self.inner, name)

    def run_step(self, req: SessionRequest, sink: Any) -> SessionResult:
        unit = req.session_key.split(".")[0]
        self.units.append(unit)
        work = Path(req.workdir)
        if unit == "triage":
            self.listing = (work / ".tempergraph" / "capabilities.md").read_text(encoding="utf-8")
            (work / "docs" / "tasks").mkdir(parents=True, exist_ok=True)
            (work / NOTE_PATH).write_text(self.note, encoding="utf-8")
            return answer(f"Triaged.\nARTIFACT triage_note: {NOTE_PATH}\nARTIFACT gaps: some\nARTIFACT route: discovery\n"
                          "ARTIFACT covered: no", session_id="s-triage")
        if unit == "read_gap":
            return answer("Read.\nARTIFACT gap_finding: a finding", session_id="s-read")
        raise Stop(f"{unit} reached")

    def run_judge(self, req: SessionRequest, views: Any, sink: Any) -> SessionResult:
        unit = req.session_key.split(".")[0]
        rows = [{"n": i, "status": "MET", "evidence": "stand-in", "defect_in": None, "no_change": False}
                for i in range(1, max(len(SPEC.units[unit].gate.criteria), 1) + 1)]
        text = "Reviewed.\n```json\n" + json.dumps({"criteria": rows, "gap": False, "confidence": 0.9}) + "\n```"
        return answer(text, tools=("Read",), session_id=f"j-{unit}")


def _repo(root: Path) -> Path:
    (root / "docs" / "specs").mkdir(parents=True)
    (root / "docs" / "specs" / "overview.spec.md").write_text(OVERVIEW, encoding="utf-8")
    (root / "docs" / "specs" / "queue-order.spec.md").write_text(QUEUE_SPEC, encoding="utf-8")
    (root / "README.md").write_text("scratch\n", encoding="utf-8")

    def git(*args: str) -> None:
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=root,
                       check=True, capture_output=True)

    git("init", "-q", "-b", "main")
    git("add", "-f", "-A")
    git("commit", "-q", "-m", "start")
    return root


def _begin(repo: Path, ex: Stand, conversation: str = "blocking") -> Any:
    reg = Registry()
    reg.register(ex)
    settings = RunSettings(sleep=lambda s: None, flags={"settings.conversation": conversation})
    try:
        return start(SPEC, TASK, {"request": REQUEST}, repo, reg, settings)
    except Stop:
        return None


def _checks(repo: Path, unit: str) -> list[dict[str, Any]]:
    path = run_dir(state_root_path(repo), SPEC.name, TASK) / "run.jsonl"
    return [r for r in map(json.loads, path.read_text(encoding="utf-8").splitlines())
            if r["kind"] == "check" and r.get("unit") == unit]


def test_a_conflicting_criterion_is_asked_of_the_owner_at_the_pause_of_a_run(tmp_path: Path) -> None:
    # ABH-AC4 (ABH-B6), ABH-AC1, CAPL-AC5: prepare's list carries the mark, the note passes the package's own triage
    # check, and the run's one pause holds the decision's question
    ex = Stand(NOTE)
    out = _begin(_repo(tmp_path / "r"), ex)
    assert "Kind: architecture" in ex.listing
    assert out is not None and out.exit_code is ExitCode.PAUSED and out.payload["kind"] == "input", out
    assert "discovery" not in ex.units  # asked before discovery writes
    (question,) = out.payload["questions"]
    assert question["name"] == "g1" and question["choices"] == ["a", "b"] and question["default"] == "a"
    assert "criterion 2" in question["text"].lower() and "QOR-B1" in question["text"]
    assert [c["result"] for c in _checks(tmp_path / "r", "triage")] == ["PASS"]


def _failed(repo: Path) -> list[str]:
    return [cid for c in _checks(repo, "triage") if c["result"] == "FAIL" for cid in c["failed"]]


def test_a_run_whose_note_has_no_list_does_not_pass_triage(tmp_path: Path) -> None:  # ABH-AC2 (ABH-B2)
    start_at, end_at = NOTE.index("## Architectural behaviours"), NOTE.index("## Uncertainties")
    ex = Stand(NOTE[:start_at] + NOTE[end_at:])
    out = _begin(_repo(tmp_path / "r"), ex)
    assert "ts-tri-architectural" in _failed(tmp_path / "r")
    assert "read_gap" not in ex.units and (out is None or (out.payload or {}).get("kind") != "input")


def test_a_run_whose_conflicts_row_is_not_in_the_row_form_does_not_pass_triage(tmp_path: Path) -> None:
    # ABH-AC2 (ABH-B16): with the row unread and no owner decision the run would go on with nothing asked
    note = NOTE.replace("- QOR-B1: conflicts criterion 2.", "- QOR-B1 \u2014 conflicts criterion 2.")
    note = note.replace(NOTE[NOTE.index("- G1 decision needed"):NOTE.index("## Route")],
                        "- G1 spec gap: the priority lane. Searched `docs/specs/`: nothing. Findable\n\n"
                        "## Owner decisions\n\nNone\n\n")
    ex = Stand(note)
    out = _begin(_repo(tmp_path / "r"), ex)
    assert "ts-tri-architectural" in _failed(tmp_path / "r")
    assert "read_gap" not in ex.units and (out is None or (out.payload or {}).get("kind") != "input")


def test_under_never_the_same_run_asks_nothing_and_reaches_discovery(tmp_path: Path) -> None:  # ABH-AC4, ABH-AC6
    ex = Stand(NOTE)
    out = _begin(_repo(tmp_path / "r"), ex, conversation="never")
    assert out is None and ex.units[-1] == "discovery"  # the stand-in stops the run at the discovery session
    assert [c["result"] for c in _checks(tmp_path / "r", "triage")] == ["PASS"]
