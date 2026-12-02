"""Task i134, AC 3 (ts-dis-mended): a stand-in run of the package with the real discovery check. A scripted discovery
session writes a hand-off with a form defect, calls the preview the way a model runs the granted command, reads the
failing `ts-dis-form` finding and mends it; the gate's check then passes at attempt 1 with no retry session. A session
that leaves the defect fails the gate's check with that finding and the run retries as today."""

from __future__ import annotations

import dataclasses
import io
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
from tempergraph.run import selfcheck
from tempergraph.run.runner import RunSettings, start
from tempergraph.store.layout import run_dir, state_root_path

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
FIXTURE = ROOT / "evals" / "checks" / "discovery" / "must-pass" / "2-new-spec"
TASK = "O-1"
HAND = f"docs/tasks/{TASK}.handoff.md"
NOTE_PATH = f"docs/tasks/{TASK}.triage.md"
NOTE = ("# Triage: O-1\n\n## Task\n\nA task.\n\n## Acceptance criteria\n\n1. A thing\n\n## Existing documents\n\n- None\n\n"
        "## Gaps\n\n- G1 spec gap: a. Searched `docs/specs/`: nothing. Findable\n\n## Owner decisions\n\nNone\n\n"
        "## Route\n\n- Deliver: code\n- Route: discovery\n")


def passes(ctx: Any) -> CheckResult:
    return CheckResult(result="PASS", evidence="stand-in")


def ready(ctx: Any) -> dict[str, str]:
    return {"setup_ready": "yes"}


class Stand:
    """Answers by the unit of the session key. The discovery session writes the fixture's documents with the
    hand-off's `## Problem` section renamed, previews, and mends the hand-off when `mend` says so."""

    def __init__(self, repo: Path, *, mend: bool, mend_on_retry: bool = True) -> None:
        self.inner = standin("claude")
        self.name = self.inner.name
        self.repo, self.mend, self.mend_on_retry = repo, mend, mend_on_retry
        self.sessions: list[str] = []
        self.previews: list[tuple[int, str]] = []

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
            first = self.sessions.count("discovery") == 1
            for f in sorted(p for p in FIXTURE.rglob("*") if p.is_file() and p.name != "handoff.md"):
                target = work / f.relative_to(FIXTURE)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(f.read_bytes())
            good = (FIXTURE / "handoff.md").read_text(encoding="utf-8")
            hand = work / HAND
            hand.parent.mkdir(parents=True, exist_ok=True)
            hand.write_text(good.replace("## Problem", "## Trouble"), encoding="utf-8")
            (ticket,) = set(re.findall(r"tempergraph self-check ([0-9a-f]{32})", req.prompt))
            out = io.StringIO()
            self.previews.append((selfcheck.run(state_root_path(self.repo), ticket, out), out.getvalue()))
            if self.mend and (first or self.mend_on_retry):
                hand.write_text(good, encoding="utf-8")
            elif not first:
                hand.write_text(good, encoding="utf-8")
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
        if unit == "outcome":
            count = len(re.findall(r"^\d+\. \[", req.prompt, re.M))
        else:
            count = max(len(SPEC.units[unit].gate.criteria), 1)
        rows = [{"n": i, "status": "MET", "evidence": "stand-in", "defect_in": None, "no_change": False}
                for i in range(1, count + 1)]
        text = "Reviewed.\n```json\n" + json.dumps({"criteria": rows, "gap": False, "confidence": 0.9}) + "\n```"
        return answer(text, tools=("Read",), session_id=f"j-{unit}-{len(self.sessions)}")


def _spec() -> Any:
    """The package's spec with the checks of every unit but `discovery` replaced by one that passes: the discovery
    gate's check is the package's own and the discovery step keeps its `self_check`."""
    units = {}
    for name, u in SPEC.units.items():
        gate = u.gate
        if gate.check is not None and name != "discovery":
            gate = dataclasses.replace(gate, check=CallableRef(module=__name__, qualname="passes", func=passes))
        step = dataclasses.replace(u.step, self_check=False) if u.step is not None and name == "code" else u.step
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


def _checks(repo: Path) -> list[dict[str, Any]]:
    path = run_dir(state_root_path(repo), SPEC.name, TASK) / "run.jsonl"
    rows = map(json.loads, path.read_text(encoding="utf-8").splitlines())
    return [r for r in rows if r["kind"] == "check" and r.get("unit") == "discovery"]


def test_ts_dis_mended_a_session_that_mends_the_form_defect_passes_the_gate_at_attempt_1(repo: Path) -> None:
    # AC 3, ts-dis-mended
    stand = Stand(repo, mend=True)
    out = _go(repo, stand)
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert stand.sessions.count("discovery") == 1, stand.sessions
    (code, printed), = stand.previews
    assert code == 0 and "ts-dis-form" in printed and "fail" in printed, printed
    checks = _checks(repo)
    assert [c["result"] for c in checks] == ["PASS"], checks


def test_ts_dis_mended_a_session_that_leaves_the_defect_fails_the_gate_with_that_finding_and_retries(
        repo: Path) -> None:
    # AC 3, ts-dis-mended
    stand = Stand(repo, mend=False)
    out = _go(repo, stand)
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert stand.sessions.count("discovery") == 2, stand.sessions
    checks = _checks(repo)
    assert [c["result"] for c in checks][:2] == ["FAIL", "PASS"], checks
    assert "ts-dis-form" in json.dumps(checks[0]), checks[0]
