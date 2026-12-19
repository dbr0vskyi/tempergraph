"""What a continued thread's hand-off and pull request text list as not done or changed (spec `continued-thread`
CTD-B8; spec `pull-request-description` PRD-B12, PRD-B13; task h2pb, AC 2). Each case is a fixture run of the loaded
package started with the adjustment a `run --continues` gives and stand-in sessions; the hand-off is the file the
discovery visit left after its `after` scripts, the text is built from the same run's workspace."""

from __future__ import annotations

import dataclasses
import importlib
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from tempergraph.constants import ExitCode
from tempergraph.executors.registry import Registry
from tempergraph.executors.standins import answer
from tempergraph.run.checks import GitFacts
from tempergraph.run.commands import CommandRun
from tempergraph.run.runner import RunSettings, start

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))
ct = importlib.import_module("test_continued_thread")
ir = ct.ir
TASK = ct.TASK
summary = importlib.import_module("tgwf_temperspec.summary")

HANDOFF = f"# Hand-off: {TASK}\n\n## Problem\n\nA problem.\n\n## Reading list\n\n- `src/app.py`: where it is\n"
LEFT_LABELS = ("3", "c3", "AC3")
NO_LABELS = ("c4", "docs")


class Stand(ct.Stand):
    """The continued-thread stand-in with a hand-off that holds a reading list, for both discovery visits; the
    workspace the run used is kept."""

    work: Path | None = None

    def run_step(self, req: Any, sink: Any) -> Any:
        out = super().run_step(req, sink)
        type(self).work = Path(req.workdir)
        if req.session_key.split(".")[0] in ("discovery", "discovery_short"):
            (Path(req.workdir) / f"docs/tasks/{TASK}.handoff.md").write_text(HANDOFF, encoding="utf-8")
        return out


def _adjustment(left: tuple[str, ...], changed: bool) -> dict[str, Any]:
    return {"thread": "temperspec/BASE", "changed": [{"label": "c1", "reason": ct.CHANGED}] if changed else [],
            "left_out": [{"label": label, "reason": f"later {i}"} for i, label in enumerate(left)]}


def _run(tmp_path: Path, short: bool, adjustment: dict[str, Any] | None) -> tuple[Path, Any]:
    stand = Stand(short=short)
    tmp_path.mkdir(parents=True, exist_ok=True)
    out = ct._go(tmp_path / "repo", stand, adjustment)
    assert out.exit_code is ExitCode.FINISHED, out.message
    work = Stand.work
    assert work is not None
    return work, out


def _handoff(work: Path) -> str:
    return (work / f"docs/tasks/{TASK}.handoff.md").read_text(encoding="utf-8")


def _text(work: Path, adjustment: dict[str, Any] | None) -> str:
    (work / "report.md").write_text("# Code report\n\n## Verification\n\n- `pytest`: passed\n", encoding="utf-8")
    ctx = SimpleNamespace(
        workdir=work, out_dir=work / ".out", task_id=TASK, base="main", git=GitFacts(branch="tg/x"),
        artifacts={"triage": {"triage_note": f"docs/tasks/{TASK}.triage.md"},
                   "discovery": {"handoff": f"docs/tasks/{TASK}.handoff.md"}, "code": {"code_report": "report.md"}},
        values={"triage": {"route": "discovery"}}, adjustment=adjustment,
        run=lambda cmd: CommandRun(argv=tuple(cmd.split()), not_started=True))
    return str(summary.build(ctx))


def _under(text: str, heading: str) -> list[str]:
    lines = text.splitlines()
    at = next(i for i, ln in enumerate(lines) if ln.lstrip("# ").strip() == heading)
    out = []
    for ln in lines[at + 1:]:
        if ln.startswith("#"):
            break
        if ln.strip():
            out.append(ln)
    return out


def _headings(text: str) -> list[str]:
    return [ln.lstrip("# ").strip() for ln in text.splitlines() if ln.startswith("#")]


@pytest.mark.parametrize("short", [False, True])
def test_ctd_ac7_the_handoff_of_each_discovery_visit_lists_what_is_not_done_and_what_changed(
        tmp_path: Path, short: bool) -> None:  # CTD-AC7, CTD-AC1, CTD-AC4, AC 2
    work, _ = _run(tmp_path, short, _adjustment(("c3", "docs"), True))
    text = _handoff(work)
    heads = _headings(text)
    assert heads.index("Criteria not done") < heads.index("Criteria changed") < heads.index("Reading list")
    not_done = _under(text, "Criteria not done")
    assert not_done[0].strip("-* ").startswith("2 criteria left out")
    assert any("`c3`" in ln and "criterion 3" in ln and "later 0" in ln for ln in not_done)
    docs = next(ln for ln in not_done if "`docs`" in ln)
    assert "later 1" in docs and "criterion" not in docs.replace("names no criterion", "")
    changed = _under(text, "Criteria changed")
    assert any("`c1`" in ln and "criterion 1" in ln and ct.CHANGED in ln for ln in changed)


def test_ctd_ac7_a_heading_is_written_only_for_a_kind_of_entry_the_adjustment_holds(tmp_path: Path) -> None:
    # CTD-AC7, AC 2
    work, _ = _run(tmp_path / "a", False, _adjustment((), True))
    assert _headings(_handoff(work)) == ["Hand-off: I-1", "Problem", "Criteria changed", "Reading list"]
    work, _ = _run(tmp_path / "b", False, _adjustment(("c3",), False))
    assert "Criteria changed" not in _headings(_handoff(work)) and "Criteria not done" in _headings(_handoff(work))
    work, _ = _run(tmp_path / "c", False, None)
    assert _handoff(work) == HANDOFF


@pytest.mark.parametrize("label", LEFT_LABELS)
def test_prd_ac12_the_text_lists_the_criterion_left_out_as_not_done_directly_after_the_criteria(
        tmp_path: Path, label: str) -> None:  # PRD-AC12, PRD-AC13, CTD-AC1, AC 2
    adjustment = _adjustment((label,), True)
    work, out = _run(tmp_path, False, adjustment)
    body = _text(work, adjustment)
    heads = _headings(body)
    at = heads.index("Acceptance criteria of the task")
    assert heads[at + 1:at + 3] == ["Criteria not done", "Criteria changed"]
    not_done = _under(body, "Criteria not done")
    assert not_done[0].strip("-* ").startswith("1 criterion left out")
    assert any("criterion 3" in ln and "later 0" in ln for ln in not_done[1:])
    kept = " ".join(_under(body, "Acceptance criteria of the task"))
    assert "First thing" in kept and "Second thing" in kept and "Third thing" not in kept
    changed = _under(body, "Criteria changed")
    assert any("criterion 1" in ln and ct.CHANGED in ln for ln in changed)
    assert "First thing" in kept  # the changed criterion stays in the list as the note states it


@pytest.mark.parametrize("label", NO_LABELS)
def test_prd_ac12_an_entry_that_names_no_criterion_is_listed_and_takes_none_out_of_the_list(
        tmp_path: Path, label: str) -> None:  # PRD-AC12, CTD-AC1, AC 2
    adjustment = _adjustment((label,), False)
    work, _ = _run(tmp_path, False, adjustment)
    body = _text(work, adjustment)
    line = next(ln for ln in _under(body, "Criteria not done") if f"`{label}`" in ln)
    assert "later 0" in line and "names no criterion" in line
    assert "Third thing" in " ".join(_under(body, "Acceptance criteria of the task"))
    assert "Criteria changed" not in _headings(body)


def test_prd_ac12_the_run_ends_with_the_verdict_met_with_open_and_the_criterion_left_out(tmp_path: Path) -> None:
    # PRD-AC12, CTD-AC7, AC 2
    work, _ = _run(tmp_path, False, _adjustment(("c3",), True))
    records = ir._records(tmp_path / "repo", "outcome")
    assert records, "the run writes its outcome record"
    record = records[-1]
    assert record["verdict"] == "met_with_open"
    assert [e["label"] for e in record["left_out"]] == ["c3"]


EARLIER = "H2P"
OWN = "H2PB"
MARK = "earlier-thread-marker"


def _earlier_documents(work: Path, owns: tuple[str, ...] = (EARLIER, OWN)) -> None:
    """The documents of the earlier thread on the branch: its triage note, hand-off, plan, code report and findings
    (and the findings of each task id of `owns`)."""
    tasks = work / "docs" / "tasks"
    tasks.mkdir(parents=True, exist_ok=True)
    (work / "docs" / "plans").mkdir(parents=True, exist_ok=True)
    note = ct.NOTE3.replace("{route}", "discovery").replace("{change}", "")
    (tasks / f"{EARLIER}.triage.md").write_text(note.replace("First thing", MARK), encoding="utf-8")
    (tasks / f"{EARLIER}.handoff.md").write_text(HANDOFF.replace("A problem.", MARK), encoding="utf-8")
    (tasks / f"{EARLIER}.report.md").write_text(f"# Code report\n\n{MARK}\n", encoding="utf-8")
    (work / "docs" / "plans" / f"{EARLIER}.plan.md").write_text(f"# Plan: {MARK}\n", encoding="utf-8")
    for task in owns:
        (tasks / f"{task}.review.md").write_text(
            f"## Findings\n\n1. `src/app.py:2` not blocking: {task}-finding\n", encoding="utf-8")


def _own_check(work: Path, unit: str, name: str, preview: bool) -> Any:
    ctx = checks_context(unit, work, {})
    ctx.request = {"task_id": OWN}
    ctx.preview = preview
    return getattr(checks, name)(ctx)


checks_context = importlib.import_module("test_temperspec")._context
checks = importlib.import_module("tgwf_temperspec.checks")


@pytest.mark.parametrize("unit, name, preview", [
    ("triage", "triage_check", False), ("triage", "triage_check", True),
    ("discovery", "discovery_check", False), ("discovery", "discovery_check", True),
    ("discovery_short", "discovery_short_check", False), ("discovery_short", "discovery_short_check", True),
    ("plan", "plan_check", False), ("code", "code_check", False), ("outcome", "outcome_check", False),
    ("independent_review", "review_check", False), ("review_verdict", "review_verdict_check", False)])
def test_ctd_ac8_a_check_reports_its_own_missing_document_and_reads_none_of_the_earlier_thread(
        tmp_path: Path, unit: str, name: str, preview: bool) -> None:  # CTD-AC8, AC 3
    _earlier_documents(tmp_path)
    res = _own_check(tmp_path, unit, name, preview)
    shown = " ".join([str(res.evidence), *(f"{f.place} {f.message}" for f in res.findings)])
    assert res.result == "FAIL", shown
    assert MARK not in shown and f"{EARLIER}." not in shown and f"{EARLIER}-finding" not in shown


class Silent(Stand):
    """The stand-in whose triage step names its note and writes none."""

    def run_step(self, req: Any, sink: Any) -> Any:
        if req.session_key.split(".")[0] != "triage":
            return super().run_step(req, sink)
        self.sessions.append({"kind": "step", "unit": "triage", "prompt": req.prompt})
        return answer(f"Triaged.\nARTIFACT triage_note: docs/tasks/{TASK}.triage.md\nARTIFACT gaps: some\n"
                      "ARTIFACT route: discovery\nARTIFACT covered: no", session_id=f"s-{len(self.units())}")


def _start_on_a_branch_with_the_earlier_thread(path: Path, stand: Stand, own_triage_check: bool) -> Any:
    """`start` of a continued thread in a repository whose branch already holds the earlier thread's documents; the
    triage gate runs the package's own check when asked (every other gate but the review's and the outcome's passes)."""
    repo = ct._repo(path / "repo")
    _earlier_documents(repo, owns=(EARLIER,))
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "-m", "the earlier thread"], cwd=repo, check=True, capture_output=True)
    spec = ct._spec()
    if own_triage_check:
        units = dict(spec.units)
        units["triage"] = dataclasses.replace(units["triage"], gate=ir.SPEC.units["triage"].gate)
        spec = dataclasses.replace(spec, units=units)
    registry = Registry()
    registry.register(stand)
    return start(spec, TASK, {"request": "x"}, repo, registry,
                 RunSettings(sleep=lambda s: None, flags={"code_mode.arm": "single"}, continues=ct.THREAD))


def test_ctd_ac8_a_run_reads_none_of_the_earlier_threads_documents_on_its_branch(tmp_path: Path) -> None:
    # CTD-AC8, AC 3
    stand = Stand()
    out = _start_on_a_branch_with_the_earlier_thread(tmp_path, stand, own_triage_check=False)
    assert out.exit_code is ExitCode.FINISHED, out.message
    seen = [str(s["prompt"]) for s in stand.sessions] + [r[k] for r in stand.readers for k in r]
    assert seen and not [t for t in seen if MARK in t or f"{EARLIER}-finding" in t or f"{EARLIER}." in t]
    work = Stand.work
    assert work is not None
    own = (work / "docs" / "tasks" / f"{TASK}.review.md").read_text(encoding="utf-8")
    assert f"{EARLIER}-finding" not in own and MARK not in own


def test_ctd_ac8_a_run_whose_own_note_is_missing_reports_it_missing_and_reads_the_earlier_note_as_none_of_its_own(
        tmp_path: Path) -> None:  # CTD-AC8, AC 3
    stand = Silent()
    out = _start_on_a_branch_with_the_earlier_thread(tmp_path, stand, own_triage_check=True)
    assert out.exit_code is not ExitCode.FINISHED, "a triage note that was never written passes no gate"
    retries = [str(s["prompt"]) for s in stand.sessions if s["unit"] == "triage"][1:]
    assert retries, "the gate sent the step back to write its note"
    for told in retries:  # what the gate found reaches the step: its own note cannot be read
        assert "cannot be read" in told and f"{TASK}.triage.md" in told, told[-600:]
    assert not [s for s in stand.sessions if MARK in str(s["prompt"]) or f"{EARLIER}." in str(s["prompt"])]
    assert "discovery" not in stand.units(), "a run whose own note is missing goes no further"


def test_ctd_ac8_the_text_lists_nothing_from_an_earlier_document_and_the_findings_of_its_own_id_only(
        tmp_path: Path) -> None:  # CTD-AC8, AC 3
    _earlier_documents(tmp_path)
    work = tmp_path
    own_note = work / "docs" / "tasks" / f"{OWN}.triage.md"
    assert not own_note.exists()
    body = _text_of(work, OWN, f"docs/tasks/{OWN}.triage.md")
    assert MARK not in body and f"{EARLIER}-finding" not in body
    own_note.write_text(ct.NOTE3.replace("{route}", "discovery").replace("{change}", ""), encoding="utf-8")
    body = _text_of(work, OWN, f"docs/tasks/{OWN}.triage.md")
    assert f"{OWN}-finding" in body and f"{EARLIER}-finding" not in body and MARK not in body


def _text_of(work: Path, task: str, note: str) -> str:
    ctx = SimpleNamespace(
        workdir=work, out_dir=work / ".out", task_id=task, base="main", git=GitFacts(branch="tg/x"),
        artifacts={"triage": {"triage_note": note}}, values={"triage": {"route": "discovery"}}, adjustment=None,
        run=lambda cmd: CommandRun(argv=tuple(cmd.split()), not_started=True))
    return str(summary.build(ctx))


def test_prd_ac12_a_run_with_no_entry_has_neither_heading_in_the_text(tmp_path: Path) -> None:
    # PRD-AC12, PRD-AC13, CTD-AC7, AC 2
    work, _ = _run(tmp_path, False, None)
    body = _text(work, None)
    assert "Criteria not done" not in _headings(body) and "Criteria changed" not in _headings(body)
    only = _adjustment((), True)
    assert "Criteria not done" not in _headings(_text(work, only))
    assert "Criteria changed" in _headings(_text(work, only))
    assert "Criteria changed" not in _headings(_text(work, _adjustment(("c3",), False)))
