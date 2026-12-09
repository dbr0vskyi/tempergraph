"""Task q5, AC 2, JRD-AC14 (JRD-B12): a stand-in run of the package whose judge of one gate answers two judge-verified
blocking criteria PARTIAL, each marked `unread` with the same file as its fix. The judgement is read again once (one
more judge session, the engine's JDG-B17) and, when the re-read grades both MET, the step is not retried. When the judge
marks only one of the two, nothing is re-read and the step is retried."""

from __future__ import annotations

import dataclasses
import json
import re
import subprocess
from pathlib import Path
from typing import Any

import pytest
from tempergraph.api import CheckResult
from tempergraph.constants import ExitCode
from tempergraph.contracts import CallableRef, SessionRequest, SessionResult
from tempergraph.executors.registry import Registry
from tempergraph.executors.standins import answer, standin
from tempergraph.package.loader import load_package
from tempergraph.run.runner import RunSettings, start

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
TASK = "O-2"
NOTE_PATH = f"docs/tasks/{TASK}.triage.md"
NOTE = ("# Triage: O-2\n\n## Task\n\nA task.\n\n## Acceptance criteria\n\n1. A thing\n\n## Existing documents\n\n- None\n\n"
        "## Gaps\n\n- G1 spec gap: a. Searched `docs/specs/`: nothing. Findable\n\n## Owner decisions\n\nNone\n\n"
        "## Route\n\n- Deliver: code\n- Route: discovery\n")
FIXTURE = ROOT / "evals" / "checks" / "discovery" / "must-pass" / "2-new-spec"
HAND = f"docs/tasks/{TASK}.handoff.md"


def passes(ctx: Any) -> CheckResult:
    return CheckResult(result="PASS", evidence="stand-in")


def ready(ctx: Any) -> dict[str, str]:
    return {"setup_ready": "yes"}


def _judged_blockers(unit: str) -> list[int]:
    """The numbers (1-based) of the blocking criteria of a gate that a judge verifies."""
    return [i for i, c in enumerate(SPEC.units[unit].gate.criteria, 1)
            if c.severity == "blocker" and c.verified_by != "check"]


# the first gate of the units the stand-in answers that holds two judge-verified blockers
TARGET = next(u for u in ("triage", "discovery", "plan", "code") if len(_judged_blockers(u)) >= 2)


def _two_blockers() -> list[int]:
    return _judged_blockers(TARGET)[:2]


# the recorded cases: one judgement that blocked on five criteria at once (the gate that holds five judge-verified
# blockers or more), and a block whose finding names no place
FIVE = next((u for u in ("triage", "discovery", "plan", "code") if len(_judged_blockers(u)) >= 5), None)


class Stand:
    """Answers by the unit of the session key; the judge of the target gate answers by `mode`: `both` (two blockers marked
    `unread`), `one` (one marked, one left UNMET), `five` (every judge-verified blocker of the gate marked, at least five)
    or `noplace` (two blockers marked `unread` whose finding names no place, the file only in its fix)."""

    def __init__(self, mode: str) -> None:
        self.inner = standin("claude")
        self.name = self.inner.name
        self.mode = mode
        self.target = FIVE if mode == "five" and FIVE else TARGET
        self.sessions: list[str] = []
        self.judges: list[tuple[str, str]] = []  # (kind, unit) of every judge session

    def __getattr__(self, name: str) -> Any:
        return getattr(self.inner, name)

    def run_step(self, req: SessionRequest, sink: Any) -> SessionResult:
        unit = req.session_key.split(".")[0]
        self.sessions.append(unit)
        work = Path(req.workdir)
        n = len(self.sessions)
        if unit == "triage":
            (work / NOTE_PATH).parent.mkdir(parents=True, exist_ok=True)
            (work / NOTE_PATH).write_text(NOTE, encoding="utf-8")
            return answer(f"Triaged.\nARTIFACT triage_note: {NOTE_PATH}\nARTIFACT gaps: some\nARTIFACT route: discovery",
                          session_id="s-triage")
        if unit == "discovery":
            for f in sorted(p for p in FIXTURE.rglob("*") if p.is_file()):
                target = work / (HAND if f.name == "handoff.md" else f.relative_to(FIXTURE))
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(f.read_bytes())
            return answer(f"Closed.\nARTIFACT handoff: {HAND}", session_id=f"s-discovery-{n}")
        if unit == "plan":
            (work / "plan.md").write_text("# Plan: a goal\n", encoding="utf-8")
            return answer("Planned.\nARTIFACT plan: plan.md\nARTIFACT complexity: simple", session_id=f"s-plan-{n}")
        if unit == "code":
            (work / "report.md").write_text(f"# Code report\n\n<!-- code session {n} -->\n", encoding="utf-8")
            return answer("Coded.\nARTIFACT code_report: report.md\nARTIFACT tests_passed: yes", session_id=f"s-code-{n}")
        if unit == "independent_review":
            (work / ".tempergraph" / "review").mkdir(parents=True, exist_ok=True)
            (work / ".tempergraph" / "review" / "findings.md").write_text("## Findings\n\nNone\n", encoding="utf-8")
            return answer("Read.", session_id=f"s-review-{n}")
        raise AssertionError(f"a session of {unit} that the stand-in does not answer")

    def run_judge(self, req: SessionRequest, views: Any, sink: Any) -> SessionResult:
        unit = req.session_key.split(".")[0]
        self.judges.append((req.kind, unit))
        if unit == "outcome":
            count = len(re.findall(r"^\d+\. \[", req.prompt, re.M))
        else:
            count = max(len(SPEC.units[unit].gate.criteria), 1)
        first_of_target = unit == self.target and not any(u == self.target for _, u in self.judges[:-1])
        blocked = _judged_blockers(self.target) if self.mode == "five" else _judged_blockers(self.target)[:2]
        rows = []
        for i in range(1, count + 1):
            row: dict[str, Any] = {"n": i, "status": "MET", "evidence": "stand-in", "defect_in": None,
                                   "no_change": False}
            if first_of_target and i in blocked:
                marked = self.mode != "one" or i == blocked[0]
                place = "" if self.mode == "noplace" else "docs/specs/a.spec.md"
                row.update(status="PARTIAL" if marked else "UNMET", evidence="did not open the file",
                           place=place, unread=marked,
                           fix="open docs/specs/a.spec.md, lines 1-40" if marked else "mend the spec")
            rows.append(row)
        text = "Reviewed.\n```json\n" + json.dumps({"criteria": rows, "gap": False, "confidence": 0.9}) + "\n```"
        return answer(text, tools=("Read",), session_id=f"j-{unit}-{len(self.judges)}")


def _spec() -> Any:
    units = {}
    for name, u in SPEC.units.items():
        gate = u.gate
        if gate.check is not None:
            gate = dataclasses.replace(gate, check=CallableRef(module=__name__, qualname="passes", func=passes))
        step = dataclasses.replace(u.step, self_check=False) if u.step is not None else u.step
        units[name] = dataclasses.replace(u, gate=gate, step=step)
    script = dataclasses.replace(SPEC.units["prepare"].script, run=None,
                                 call=CallableRef(module=__name__, qualname="ready", func=ready))
    units["prepare"] = dataclasses.replace(units["prepare"], script=script)
    assert SPEC.outcome is not None
    return dataclasses.replace(SPEC, units=units, outcome=dataclasses.replace(SPEC.outcome, check=None),
                               finalizer=None, finalizer_outcomes=())


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    for args in (("init", "-q", "-b", "main"), ("config", "user.email", "t@example.invalid"),
                 ("config", "user.name", "Test")):
        subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)
    (root / "README.md").write_text("scratch\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=root, check=True, capture_output=True)
    return root


def _go(repo: Path, stand: Stand) -> Any:
    registry = Registry()
    registry.register(stand)
    return start(_spec(), TASK, {"request": "x", "task_id": TASK}, repo, registry,
                 RunSettings(sleep=lambda s: None, flags={"code_mode.arm": "single"}))


def test_jrd_ac14_two_marked_blockers_are_read_again_once_and_the_step_is_not_retried(repo: Path) -> None:
    # AC 2, JRD-AC14
    stand = Stand("both")
    out = _go(repo, stand)
    assert out.exit_code is ExitCode.FINISHED, out.message
    target = [kind for kind, unit in stand.judges if unit == TARGET]
    assert target == ["judge", "judge_reread"], target  # exactly two judge sessions: one re-read
    assert stand.sessions.count(TARGET) == 1, stand.sessions  # no retry of the step


def test_jrd_ac14_a_judgement_that_blocks_on_five_marked_criteria_is_read_again_once_with_no_retry(repo: Path) -> None:
    # AC 2, JRD-AC14: the recorded case of one judgement blocking on five criteria at once, all resting on one place
    assert FIVE is not None, "no gate of the package holds five judge-verified blockers"
    stand = Stand("five")
    out = _go(repo, stand)
    assert out.exit_code is ExitCode.FINISHED, out.message
    target = [kind for kind, unit in stand.judges if unit == FIVE]
    assert target == ["judge", "judge_reread"], target
    assert stand.sessions.count(FIVE) == 1, stand.sessions


def test_jrd_ac14_a_marked_block_that_names_no_place_is_read_again_once_with_no_retry(repo: Path) -> None:
    # AC 2, JRD-AC14: the recorded case of a block whose finding names no place; the file to open is in its fix
    stand = Stand("noplace")
    out = _go(repo, stand)
    assert out.exit_code is ExitCode.FINISHED, out.message
    target = [kind for kind, unit in stand.judges if unit == TARGET]
    assert target == ["judge", "judge_reread"], target
    assert stand.sessions.count(TARGET) == 1, stand.sessions


def test_jrd_ac14_a_blocker_left_unmarked_is_not_read_again_and_the_step_is_retried(repo: Path) -> None:
    # AC 2, JRD-AC14
    stand = Stand("one")
    out = _go(repo, stand)
    assert out.exit_code is ExitCode.FINISHED, out.message
    target = [kind for kind, unit in stand.judges if unit == TARGET]
    assert target[0] == "judge" and "judge_reread" not in target, target
    assert stand.sessions.count(TARGET) == 2, stand.sessions
