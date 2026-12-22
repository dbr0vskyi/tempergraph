"""What the places change leaves as it was (judge-reading JRD-B4, JRD-B10; judge-places JPL-AC8): a stand-in run of the
package like `test_judge_places_brief.py`. A judge that grades `ts-code-related` UNMET with the place of a related spec
costs one retry and no pause; a judge that marks a listed place it did not open is read again once and then pauses with
`unread_place`; a source file beyond the reading budget graded UNVERIFIABLE with its name is neither read again nor
retried."""

from __future__ import annotations

import dataclasses
import importlib
import json
import re
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any

import pytest
from tempergraph.api import CheckResult
from tempergraph.constants import ExitCode
from tempergraph.contracts import CallableRef, SessionRequest, SessionResult, Usage
from tempergraph.executors.registry import Registry
from tempergraph.executors.standins import answer, standin
from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts, run_check
from tempergraph.run.runner import RunSettings, start

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
TASK = "O-5"
NOTE_PATH = f"docs/tasks/{TASK}.triage.md"
NOTE = ("# Triage: O-5\n\n## Task\n\nA task.\n\n## Acceptance criteria\n\n1. A thing\n\n## Existing documents\n\n- None\n\n"
        "## Gaps\n\n- G1 spec gap: a. Searched `docs/specs/`: nothing. Findable\n\n## Owner decisions\n\nNone\n\n"
        "## Route\n\n- Deliver: code\n- Route: discovery\n")
FIXTURE = ROOT / "evals" / "checks" / "discovery" / "must-pass" / "2-new-spec"
HAND = f"docs/tasks/{TASK}.handoff.md"
LISTED = "stand-in-places.json"  # the places the stand-in check lists, committed to the repository by the test
places = importlib.import_module("tgwf_temperspec.places")  # loading the package makes its modules importable
RELATED_PLACE = "docs/specs/cli.spec.md"
LISTED_PLACE = "src/tool/b.py"
BEYOND = "src/tool/late.py"


def passes(ctx: Any) -> CheckResult:
    path = Path(ctx.workdir) / LISTED
    listed = [places.Place(**d) for d in json.loads(path.read_text(encoding="utf-8"))] if path.is_file() else []
    places.write_readers(Path(ctx.workdir), listed)
    return CheckResult(result="PASS", evidence="stand-in")


def ready(ctx: Any) -> dict[str, str]:
    return {"setup_ready": "yes"}


def _criterion(crit_id: str) -> int:
    """The 1-based number of a criterion of the code gate."""
    return next(i for i, c in enumerate(SPEC.units["code"].gate.criteria, 1) if c.id == crit_id)


def _blockers() -> list[int]:
    return [i for i, c in enumerate(SPEC.units["code"].gate.criteria, 1)
            if c.severity == "blocker" and c.verified_by != "check"]


class Stand:
    """The judge of `code` answers by `mode`: `unmet` (the first judge session grades `ts-code-related` UNMET with the
    place of a related spec, every later one MET), `unread` (the first blocker PARTIAL, marked `unread`, on every
    session), `beyond` (the first blocker UNVERIFIABLE, naming a file beyond the reading budget, unmarked)."""

    def __init__(self, mode: str) -> None:
        self.inner = standin("claude")
        self.name = self.inner.name
        self.mode = mode
        self.kinds: list[str] = []  # the kind of each judge session of the code gate
        self.code_sessions = 0

    def __getattr__(self, name: str) -> Any:
        return getattr(self.inner, name)

    def run_step(self, req: SessionRequest, sink: Any) -> SessionResult:
        unit = req.session_key.split(".")[0]
        work = Path(req.workdir)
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
            return answer(f"Closed.\nARTIFACT handoff: {HAND}", session_id="s-discovery")
        if unit == "plan":
            (work / "plan.md").write_text("# Plan: a goal\n", encoding="utf-8")
            return answer("Planned.\nARTIFACT plan: plan.md\nARTIFACT complexity: simple", session_id="s-plan")
        if unit == "code":
            self.code_sessions += 1
            (work / "report.md").write_text(f"# Code report\n\n<!-- session {self.code_sessions} -->\n", encoding="utf-8")
            return answer("Coded.\nARTIFACT code_report: report.md\nARTIFACT tests_passed: yes",
                          session_id=f"s-code-{self.code_sessions}")
        if unit == "independent_review":
            (work / ".tempergraph" / "review").mkdir(parents=True, exist_ok=True)
            (work / ".tempergraph" / "review" / "findings.md").write_text("## Findings\n\nNone\n", encoding="utf-8")
            return answer("Read.", session_id="s-review")
        raise AssertionError(f"a session of {unit} that the stand-in does not answer")

    def run_judge(self, req: SessionRequest, views: Any, sink: Any) -> SessionResult:
        unit = req.session_key.split(".")[0]
        if req.kind == "reader":
            return SessionResult(ok=False, timed_out=True, usage=Usage())
        if unit == "outcome":
            count = len(re.findall(r"^\d+\. \[", req.prompt, re.M))
        else:
            count = max(len(SPEC.units[unit].gate.criteria), 1)
        first = unit == "code" and not self.kinds
        if unit == "code":
            self.kinds.append(req.kind)
        rows = []
        for i in range(1, count + 1):
            row: dict[str, Any] = {"n": i, "status": "MET", "evidence": "stand-in", "defect_in": None, "no_change": False}
            if unit == "code" and self.mode == "unmet" and first and i == _criterion("ts-code-related"):
                row.update(status="UNMET", evidence=f"{RELATED_PLACE} lines 3-9 do not name the change",
                           place=f"{RELATED_PLACE}:3-9", defect_in="code", fix="bring the code to the spec")
            if unit == "code" and self.mode == "unread" and i == _blockers()[0]:
                row.update(status="PARTIAL", evidence="did not open the file", place=LISTED_PLACE, unread=True,
                           fix=f"open {LISTED_PLACE}, lines 1-40")
            if unit == "code" and self.mode == "beyond" and first and i == _blockers()[0]:
                row.update(status="UNVERIFIABLE", evidence=f"{BEYOND} lies beyond the reading budget and was not read",
                           place=BEYOND)
            rows.append(row)
        text = "Reviewed.\n```json\n" + json.dumps({"criteria": rows, "gap": False, "confidence": 0.9}) + "\n```"
        return answer(text, tools=("Read",), session_id=f"j-{unit}-{len(self.kinds)}")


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


def test_jrd_ac10_an_unmet_grade_with_the_place_of_a_related_spec_gives_one_retry_and_no_pause(repo: Path) -> None:
    # AC 6, JRD-AC10: the retry of an UNMET grade that names a place is unchanged
    stand = Stand("unmet")
    out = _go(repo, stand)
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert stand.code_sessions == 2, stand.code_sessions  # the step ran once more
    assert stand.kinds == ["judge", "judge"], stand.kinds  # no re-read: nothing was marked unread


def test_jpl_ac8_a_listed_place_marked_unread_is_read_again_once_and_then_pauses(repo: Path) -> None:
    # AC 6, JPL-AC8: `unread_place` and its one re-read still fire for a listed place the judge did not open
    stand = Stand("unread")
    out = _go(repo, stand)
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert out.payload["reason"] == "unread_place", out.payload
    assert stand.kinds == ["judge", "judge_reread"], stand.kinds
    assert stand.code_sessions == 1, stand.code_sessions  # no retry before the pause


def test_jrd_ac10_ts_code_covered_stays_a_lead_of_at_most_8_that_fails_nothing(tmp_path: Path) -> None:
    # AC 6, JRD-AC10, FSI-AC9: ten changed files each read by a test of two specs the change leaves untouched
    work = tmp_path / "w"
    shutil.copytree(ROOT / "evals" / "checks" / "code" / "must-pass" / "1-done", work)
    paths = []
    for name in ("AAA", "BBB"):
        (work / "docs" / "specs").mkdir(parents=True, exist_ok=True)
        (work / "docs" / "specs" / f"{name.lower()}.spec.md").write_text(
            f"# Thing {name}\n\n## Purpose\n\nWhat.\n\n## Behaviours\n\n### {name}-B1 First\n\nWHEN a call arrives THE "
            f"service SHALL answer.\n\n- GIVEN a call WHEN it arrives THEN it is answered\n\n## Acceptance criteria\n\n"
            f"- {name}-AC1 ({name}-B1): A call is answered\n", encoding="utf-8")
    for i in range(10):
        (work / "src" / "tool").mkdir(parents=True, exist_ok=True)
        (work / "tests").mkdir(exist_ok=True)
        (work / "src" / "tool" / f"m{i:02d}.py").write_text(f"def func_{i:02d}():\n    return {i}\n", encoding="utf-8")
        (work / "tests" / f"test_m{i:02d}.py").write_text(
            f"from tool.m{i:02d} import func_{i:02d}\n\n\ndef test_{i:02d}():  # AAA-AC1 BBB-AC1\n    assert func_{i:02d}()\n",
            encoding="utf-8")
        paths.append(f"src/tool/m{i:02d}.py")
    owner = {key: unit for unit in SPEC.order for key in (SPEC.units[unit].step.produces if SPEC.units[unit].step else {})}
    artifacts = {owner[p.stem]: {p.stem: p.name} for p in work.glob("*.md") if p.stem in owner}
    ctx = CheckContext(unit="code", workdir=work, request={}, artifacts=artifacts, values={"triage": {"route": "plan"}},
                       git=GitFacts(changed_paths=("src/tool/config.py", "tests/test_config.py", "README.md", *paths)),
                       allow=SPEC.allow_commands, out_dir=tmp_path / "out", deadline_at=time.monotonic() + 120)
    res = run_check(SPEC.units["code"].gate, ctx)[0]
    covered = [f for f in res.findings if f.criterion == "ts-code-covered"]
    leads = [f for f in covered if f.status == "maybe"]
    assert len(leads) == 8, [(f.status, f.place) for f in covered]
    assert not [f for f in covered if f.status == "fail"]


def test_jrd_ac10_a_source_file_beyond_the_reading_budget_is_unverifiable_with_its_name(repo: Path) -> None:
    # AC 6, JRD-AC10: a grade that names a file beyond the budget and is not marked `unread` is never read again and
    # never ends in the `unread_place` pause (an UNVERIFIABLE blocker is the judge's own escalation)
    stand = Stand("beyond")
    out = _go(repo, stand)
    assert stand.kinds == ["judge"], stand.kinds
    assert out.payload.get("reason") != "unread_place", out.payload
    assert stand.code_sessions == 1, stand.code_sessions
