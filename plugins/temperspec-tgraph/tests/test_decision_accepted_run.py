"""Task i325: stand-in runs of the package with the real discovery check and the git facts the engine gives it. The
repository's base commit holds decision records in an older form; a scripted discovery session changes them the way a
run does, and the gate's first check is read from the run log. A session whose change fails restores the base copy
on its retry, so every run finishes. `AC <n>` are the task's."""

from __future__ import annotations

import dataclasses
import json
import re
import subprocess
from collections.abc import Callable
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
from tempergraph.store.layout import run_dir, state_root_path

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
FIXTURE = ROOT / "evals" / "checks" / "discovery" / "must-pass" / "2-new-spec"
GOOD_RECORD = (ROOT / "evals" / "checks" / "discovery" / "must-pass" / "4-new-decision" / "docs" / "adr"
               / "config-errors-go-to-standard-error.adr.md")
TASK = "A-1"
HAND = f"docs/tasks/{TASK}.handoff.md"
NOTE_PATH = f"docs/tasks/{TASK}.triage.md"
NOTE = ("# Triage: A-1\n\n## Task\n\nA task.\n\n## Acceptance criteria\n\n1. A thing\n\n## Existing documents\n\n- None\n\n"
        "## Gaps\n\n- G1 spec gap: a. Searched `docs/specs/`: nothing. Findable\n\n## Owner decisions\n\nNone\n\n"
        "## Route\n\n- Deliver: code\n- Route: discovery\n")
OLD = "docs/adr/the-older-choice.adr.md"
REPLACED = "docs/adr/the-first-choice.adr.md"
NEWER = "docs/adr/the-newer-choice.adr.md"
CREATED = "docs/adr/a-choice-of-this-run.adr.md"
OLD_TEXT = ("# The older choice\n\n| | |\n|---|---|\n| Status | accepted |\n| Supersedes | — |\n\n## Context\n\n"
            "Some history of the choice, in the older table form.\n\n## Decision\n\nUse the older way.\n")
REPLACED_TEXT = OLD_TEXT.replace("The older choice", "The first choice")
NEWER_TEXT = OLD_TEXT.replace("The older choice", "The newer choice").replace(
    "Some history", "This record replaces [`the-first-choice`](the-first-choice.adr.md). Some history")
POINTER = ("Replaced by [`a-choice-of-this-run`](a-choice-of-this-run.adr.md), which restates this record's rule "
           "unchanged. This record stays as it was accepted and holds the reasons.")
BASE = {OLD: OLD_TEXT, REPLACED: REPLACED_TEXT, NEWER: NEWER_TEXT}


def passes(ctx: Any) -> CheckResult:
    return CheckResult(result="PASS", evidence="stand-in")


def ready(ctx: Any) -> dict[str, str]:
    return {"setup_ready": "yes"}


def _under_title(text: str, line: str) -> str:
    title, rest = text.split("\n", 1)
    return f"{title}\n\n{line}\n{rest}"


class Stand:
    """Answers by the unit of the session key. The first discovery session writes the fixture's documents and makes
    `change` in the workspace; a later one puts every record of the base commit back and removes what `change` made."""

    def __init__(self, change: Callable[[Path], list[str]]) -> None:
        self.inner = standin("claude")
        self.name = self.inner.name
        self.change = change
        self.sessions: list[str] = []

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
            for f in sorted(p for p in FIXTURE.rglob("*") if p.is_file() and p.name != "handoff.md"):
                target = work / f.relative_to(FIXTURE)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(f.read_bytes())
            hand = (FIXTURE / "handoff.md").read_text(encoding="utf-8")
            if self.sessions.count("discovery") == 1:
                listed = "".join(f"- `{p}`: changed\n" for p in self.change(work))
                hand = hand.replace("## Decisions", f"{listed}\n## Decisions", 1).replace(
                    ": new\n\n- `docs/adr", ": new\n- `docs/adr")
            else:
                for path, text in BASE.items():
                    (work / path).write_bytes(text.encode("utf-8"))
                (work / CREATED).unlink(missing_ok=True)
            (work / HAND).parent.mkdir(parents=True, exist_ok=True)
            (work / HAND).write_text(hand, encoding="utf-8")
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
    """The package's spec with the checks of every unit but `discovery` replaced by one that passes."""
    units = {}
    for name, u in SPEC.units.items():
        gate = u.gate
        if gate.check is not None and name != "discovery":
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
    for path, text in BASE.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_bytes(text.encode("utf-8"))
    subprocess.run(["git", "add", "-A"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=root, check=True, capture_output=True)
    return root


def _first_check(repo: Path, change: Callable[[Path], list[str]]) -> tuple[dict[str, Any], str]:
    """The record of the discovery gate's first check of a finished run, and that record as text."""
    registry = Registry()
    registry.register(Stand(change))
    out = start(_spec(), TASK, {"request": "x", "task_id": TASK}, repo, registry,
                RunSettings(sleep=lambda s: None, flags={"code_mode.arm": "single"}))
    assert out.exit_code is ExitCode.FINISHED, out.message
    path = run_dir(state_root_path(repo), SPEC.name, TASK) / "run.jsonl"
    rows = map(json.loads, path.read_text(encoding="utf-8").splitlines())
    first = [r for r in rows if r["kind"] == "check" and r.get("unit") == "discovery"][0]
    return first, json.dumps(first)


def _put(path: str, text: str) -> Callable[[Path], list[str]]:
    def change(work: Path) -> list[str]:
        (work / path).write_bytes(text.encode("utf-8"))
        return [path]
    return change


def test_a_run_that_adds_only_the_pointer_line_to_an_accepted_record_passes_the_gate(repo: Path) -> None:
    # AC 1, ts-dis-adrpointer, ts-dis-adrbody
    first, said = _first_check(repo, _put(OLD, _under_title(OLD_TEXT, POINTER)))
    assert first["result"] == "PASS", said
    assert first["failed"] == [], said


def test_a_run_that_adds_the_pointer_line_and_the_record_that_replaces_passes_the_gate(repo: Path) -> None:
    # AC 1, AC 3, ts-dis-adrpointer, ts-dis-adrform
    def change(work: Path) -> list[str]:
        (work / OLD).write_bytes(_under_title(OLD_TEXT, POINTER).encode("utf-8"))
        text = GOOD_RECORD.read_text(encoding="utf-8")
        (work / CREATED).write_text(text.replace("## Context\n\n", f"## Context\n\nThis record replaces `{OLD}`. ", 1),
                                    encoding="utf-8")
        return [OLD, CREATED]

    first, said = _first_check(repo, change)
    assert first["result"] == "PASS", said


def test_a_run_that_edits_the_body_of_an_accepted_record_fails_the_gate_with_the_body_finding(repo: Path) -> None:
    # AC 2, ts-dis-adrbody
    first, said = _first_check(repo, _put(OLD, OLD_TEXT.replace("Use the older way.", "Use the newer way.")))
    assert first["result"] == "FAIL", said
    assert first["failed"] == ["ts-dis-adrbody"], said
    assert "body is not edited" in said and OLD in said, said


def test_a_run_that_rewrites_an_accepted_record_to_the_current_form_fails_the_gate(repo: Path) -> None:
    # AC 2, ts-dis-adrbody
    first, said = _first_check(repo, _put(OLD, GOOD_RECORD.read_text(encoding="utf-8")))
    assert first["result"] == "FAIL", said
    assert first["failed"] == ["ts-dis-adrbody"], said


def test_a_record_the_run_wrote_in_the_older_form_fails_the_form_criterion(repo: Path) -> None:
    # AC 3, ts-dis-adrform
    first, said = _first_check(repo, _put(CREATED, OLD_TEXT.replace("The older choice", "A choice of this run")))
    assert first["result"] == "FAIL", said
    assert first["failed"] == ["ts-dis-adrform"], said


def test_a_base_record_that_another_base_record_replaces_is_read_for_every_section(repo: Path) -> None:
    # AC 3, ts-dis-adrform, ABH-B9
    first, said = _first_check(repo, _put(REPLACED, _under_title(REPLACED_TEXT, POINTER)))
    assert first["result"] == "FAIL", said
    assert first["failed"] == ["ts-dis-adrform"], said


def test_a_base_record_that_says_it_replaces_another_is_itself_accepted(repo: Path) -> None:
    # AC 1, AC 2, ts-dis-adrbody, ABH-B9
    first, said = _first_check(repo, _put(NEWER, NEWER_TEXT.replace("Use the older way.", "Use the newer way.")))
    assert first["result"] == "FAIL", said
    assert first["failed"] == ["ts-dis-adrbody"] and NEWER in said, said


def _commit_more(repo: Path, records: dict[str, str]) -> None:
    for path, text in records.items():
        (repo / path).parent.mkdir(parents=True, exist_ok=True)
        (repo / path).write_bytes(text.encode("utf-8"))
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "-m", "more"], cwd=repo, check=True, capture_output=True)


def test_two_base_records_that_point_at_each_other_stay_accepted_in_a_run(repo: Path) -> None:
    # ABH-AC5, AC 2, AC 5
    one, two = "docs/adr/beside-one.adr.md", "docs/adr/beside-two.adr.md"
    to_two = "Stands beside [`beside-two`](beside-two.adr.md), which draws the other boundary."
    to_one = "Stands beside [`beside-one`](beside-one.adr.md), which draws the other boundary."
    one_text = _under_title(OLD_TEXT.replace("The older choice", "Beside one"), to_two)
    two_text = _under_title(OLD_TEXT.replace("The older choice", "Beside two").replace(
        "Some history", "This does not replace `beside-one.adr.md`. Some history"), to_one)
    _commit_more(repo, {one: one_text, two: two_text})
    first, said = _first_check(repo, _put(one, _under_title(one_text, POINTER)))
    assert first["result"] == "PASS", said
    assert first["failed"] == [], said


@pytest.mark.parametrize(("edited", "text", "failed"), [
    (OLD, OLD_TEXT, "ts-dis-adrbody"),
    (REPLACED, REPLACED_TEXT, "ts-dis-adrform"),
])
def test_a_context_that_replaces_one_record_and_names_a_second_leaves_the_second_accepted(
        repo: Path, edited: str, text: str, failed: str) -> None:
    # ABH-AC5, ABH-AC11, AC 2, AC 5
    named = OLD_TEXT.replace("The older choice", "The naming choice").replace(
        "Some history", "This replaces [`the-first-choice`](the-first-choice.adr.md) whole. It builds on "
        "[`the-older-choice`](the-older-choice.adr.md). Some history")
    _commit_more(repo, {"docs/adr/the-naming-choice.adr.md": named})
    change = _put(edited, text.replace("Use the older way.", "Use the other way.")) if failed == "ts-dis-adrbody" \
        else _put(edited, _under_title(text, POINTER))
    first, said = _first_check(repo, change)
    assert first["result"] == "FAIL", said
    assert first["failed"] == [failed], said


def test_a_run_that_removes_an_accepted_record_fails_the_gate_with_the_body_finding(repo: Path) -> None:
    # AC 2, ts-dis-adrbody
    def change(work: Path) -> list[str]:
        (work / OLD).unlink()
        return []

    first, said = _first_check(repo, change)
    assert first["result"] == "FAIL", said
    assert first["failed"] == ["ts-dis-adrbody"] and OLD in said, said
