"""Task v1b: the verdict check decides `ts-rev-blockers`, the step a blocking finding goes back to and the statement
of a finding marked `cannot be met` (RBV-B1 to RBV-B5, RBV-B12); the review check decides none of it.

The fixture tests run `review_verdict_check` on a findings document, through the engine's own `run_check` on a gate
with no judge, two back targets and `on_fail: back`, so that the engine's refusals of a result with no target are in
the way."""

from __future__ import annotations

import importlib
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import pytest
from tempergraph.api import Gate
from tempergraph.constants import ExitCode
from tempergraph.contracts import Criterion
from tempergraph.executors.registry import Registry
from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts, run_check
from tempergraph.run.runner import RunSettings, start

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))  # the engine imports the module's check functions by name
ir = importlib.import_module("test_independent_review")
SPEC = load_package(ROOT).spec
checks = importlib.import_module("tgwf_temperspec.checks")

CRITERION = "ts-rev-blockers"
GATE = Gate(check=checks.review_verdict_check, on_fail="back", back_targets=["plan", "code"], loop_budget=1,
            criteria=[Criterion(id=CRITERION, text="the review found no blocking finding", verified_by="check")])
CHANGED = ("src/a.py",)


@pytest.fixture(autouse=True)
def _valid_inputs(monkeypatch: pytest.MonkeyPatch) -> None:
    """The reader's inputs, the session record and the commit state are fine: only the document is under test."""
    monkeypatch.setattr(checks, "_review_inputs", lambda ctx, changed: [])
    monkeypatch.setattr(checks, "_review_session", lambda ctx, criterion: [checks._ok(criterion)])
    monkeypatch.setattr(checks, "_committed", lambda ctx, criterion: checks._ok(criterion))
    monkeypatch.setattr(checks, "_first_trip", lambda ctx: "plan")


def _ctx(tmp_path: Path, document: str | None, *, unit: str, quick: bool = False,
         changed: tuple[str, ...] = CHANGED) -> CheckContext:
    (tmp_path / "src").mkdir(parents=True, exist_ok=True)
    (tmp_path / "src" / "a.py").write_text("".join(f"line {i}\n" for i in range(1, 51)))
    (tmp_path / "src" / "b.py").write_text("".join(f"line {i}\n" for i in range(1, 51)))
    (tmp_path / "docs" / "tasks").mkdir(parents=True, exist_ok=True)
    if document is not None:
        (tmp_path / "docs" / "tasks" / "v1.review.md").write_text(document)
    return CheckContext(unit=unit, workdir=tmp_path, request={"task_id": "v1"},
                        values={"triage": {"route": "quick"}} if quick else {}, git=GitFacts(changed_paths=changed),
                        artifacts={"independent_review": {"findings": "docs/tasks/v1.review.md"}},
                        allow=SPEC.allow_commands, out_dir=tmp_path.parent / f"{tmp_path.name}.out",
                        deadline_at=time.monotonic() + 60)


def _run(tmp_path: Path, document: str | None, *, quick: bool = False, changed: tuple[str, ...] = CHANGED) -> Any:
    """The verdict unit's check, as the engine runs it on the verdict unit's gate."""
    return run_check(GATE, _ctx(tmp_path, document, unit="review_verdict", quick=quick, changed=changed))[0]


def _doc(*items: str, earlier: tuple[str, ...] = ()) -> str:
    text = "# Review: v1\n\n## Findings\n\n" + "\n".join(items or ("None",)) + "\n"
    if earlier:
        text += "\n## Earlier review\n\n" + "\n".join(earlier) + "\n"
    return text


def _blockers(res: Any) -> list[Any]:
    return [f for f in res.findings if f.criterion == CRITERION]


def _failed(res: Any) -> bool:
    """The criterion is not met: a finding of it that is not a pass."""
    return res.result != "PASS" and any(f.status != "pass" for f in _blockers(res))


MIXED = _doc("1. `src/a.py:3` blocking: first", "2. `src/a.py:4` not blocking: second",
             "3. `src/b.py:5` blocking: third")


def test_rbv_ac1_each_blocking_finding_fails_the_criterion_by_number_in_order(tmp_path: Path) -> None:
    # RBV-AC1, AC 1
    res = _run(tmp_path, MIXED)
    failing = [f for f in _blockers(res) if f.status == "fail"]
    assert [(f.place, f.message) for f in failing] == [("src/a.py:3", "finding 1: first"),
                                                       ("src/b.py:5", "finding 3: third")]
    assert res.result == "FAIL"


@pytest.mark.parametrize("document", [_doc("1. `src/a.py:3` not blocking: fine"), _doc("None")],
                         ids=["not-blocking", "none"])
def test_rbv_ac1_no_blocking_finding_passes_the_criterion(tmp_path: Path, document: str) -> None:
    # RBV-AC1, AC 1
    res = _run(tmp_path, document)
    assert res.result == "PASS" and res.back_to is None
    assert [f.status for f in _blockers(res)] == ["pass"]


@pytest.mark.parametrize("document", [
    None, "", "# Review: v1\n\nno sections\n", "# Review: v1\n\n## Findings\n\n",
    "# Review: v1\n\n## Findings\n\nnothing wrong here.\n",
    _doc("1. `src/missing.py:3` blocking: a file that does not exist"),
    _doc("1. `src/a.py:3` maybe: a mark that is none of three"),
], ids=["missing", "empty", "no-section", "empty-section", "sentence", "no-file", "bad-mark"])
def test_rbv_ac2_a_document_that_cannot_be_read_never_means_no_blocker(tmp_path: Path, document: str | None) -> None:
    # RBV-AC2, RVF-AC4, AC 2, RBV-AC3: no judge is consulted, the reader is retried, no step is named
    res = _run(tmp_path, document)
    assert res.result == "FAIL" and _failed(res)
    assert res.back_to is None
    assert not [f for f in res.findings if f.status == "fail"]  # the engine retries, it does not refuse
    assert res.evidence.strip()


@pytest.mark.parametrize("adjustment", [
    {"thread": "t/x", "changed": [], "left_out": [{"label": "c3", "reason": "later"}]}, None],
    ids=["criterion-left-out", "continues-none"])
def test_rbv_ac11_the_verdict_check_reads_no_adjustment(tmp_path: Path, adjustment: dict[str, Any] | None) -> None:
    # RBV-AC11, AC 1, AC 3: a blocking finding on a left-out criterion still blocks; no finding still passes
    blocked = _ctx(tmp_path / "a", _doc("1. `src/a.py:3` blocking: criterion 3 has no result"), unit="review_verdict")
    blocked.adjustment = adjustment
    res = run_check(GATE, blocked)[0]
    failing = [f for f in _blockers(res) if f.status == "fail"]
    assert res.result == "FAIL" and len(failing) == 1 and "finding 1" in failing[0].message
    assert res.back_to in ("plan", "code")
    clean = _ctx(tmp_path / "b", _doc("None"), unit="review_verdict")
    clean.adjustment = adjustment
    res = run_check(GATE, clean)[0]
    assert res.result == "PASS" and res.back_to is None


def test_rbv_ac4_the_step_is_code_for_changed_files_and_plan_for_untouched_ones(tmp_path: Path) -> None:
    # RBV-AC4, AC 3
    assert _run(tmp_path / "a", _doc("1. `src/a.py:3` blocking: x", "2. `src/a.py:9` blocking: y")).back_to == "code"
    assert _run(tmp_path / "b", _doc("1. `src/b.py:3` blocking: x")).back_to == "plan"
    assert _run(tmp_path / "c", _doc("1. `src/a.py:3` blocking: x", "2. `src/b.py:3` blocking: y")).back_to == "plan"


def test_rbv_ac4_the_quick_lane_goes_to_code_whichever_file(tmp_path: Path) -> None:
    # RBV-AC4 (IRV-B27), AC 3
    assert _run(tmp_path, _doc("1. `src/b.py:3` blocking: x"), quick=True).back_to == "code"


def test_rbv_ac4_a_second_review_is_held_to_the_step_of_the_first_trip(tmp_path: Path) -> None:
    # RBV-AC4 (IRV-B12), AC 3: the first trip went to `plan`, the finding is on a changed file
    second = _doc("1. `src/a.py:3` blocking: x", earlier=("1. `src/a.py:3` blocking: before Visit: fixed",))
    assert _run(tmp_path, second).back_to == "plan"


def test_rbv_ac4_the_reason_numbers_each_blocking_finding_and_a_clean_review_names_no_step(tmp_path: Path) -> None:
    # RBV-AC4 (IRV-B11), AC 3
    res = _run(tmp_path / "a", MIXED)
    assert "1. `src/a.py:3` first" in res.evidence and "3. `src/b.py:5` third" in res.evidence
    assert "second" not in res.evidence
    assert _run(tmp_path / "b", _doc("1. `src/a.py:3` not blocking: fine")).back_to is None


class _Unreadable(ir.Stand):
    """The review tests' stand-in whose reader writes no findings document, or one with no `Findings` section."""

    def __init__(self, document: str | None) -> None:
        super().__init__()
        self.document = document

    def run_step(self, req: Any, sink: Any) -> Any:
        if req.session_key.split(".")[0] != "independent_review":
            return super().run_step(req, sink)
        from tempergraph.executors.standins import answer

        self.sessions.append({"kind": "step", "unit": "independent_review", "prompt": req.prompt})
        self.readers.append({"prompt": req.prompt})
        if self.document is not None:
            path = Path(req.workdir) / ".tempergraph" / "review" / "findings.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(self.document, encoding="utf-8")
        return answer("Read.", session_id=f"s-{len(self.readers)}")


@pytest.mark.parametrize("document", [None, "# Review\n\nno sections here\n"], ids=["no-document", "no-section"])
def test_rbv_ac3_a_findings_document_that_cannot_be_read_retries_the_reader_and_asks_no_judge(
        tmp_path: Path, document: str | None) -> None:
    # RBV-AC3, AC 2: the run of the loaded workflow reaches neither the plan or code step again nor the outcome gate
    repo = tmp_path / "repo"
    repo.mkdir()
    for args in (("init", "-q", "-b", "main"), ("config", "user.email", "t@example.invalid"),
                 ("config", "user.name", "Test")):
        subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)
    (repo / "README.md").write_text("scratch\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=repo, check=True, capture_output=True)
    stand = _Unreadable(document)
    registry = Registry()
    registry.register(stand)
    run_spec = ir._spec()
    out = start(run_spec, ir.TASK, {"request": "x"}, repo, registry,
                RunSettings(sleep=lambda s: None, flags={"code_mode.arm": "single"}))
    assert out.exit_code is not ExitCode.FINISHED
    steps = stand.units()
    assert len(stand.readers) > 1, "the reader is retried"
    assert steps.count("plan") == 1 and steps.count("code") == 1, "no step is gone back to"
    assert "independent_review" not in stand.units("judge"), "no judge session starts for the review"
    assert not [r for r in ir._records(repo, "gate") if r.get("unit") == "review_verdict"], "the verdict unit is not entered"
    assert not [r for r in ir._records(repo, "gate") if r.get("unit") == "outcome"], "the outcome gate is not reached"


def _repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    for args in (("init", "-q", "-b", "main"), ("config", "user.email", "t@example.invalid"),
                 ("config", "user.name", "Test")):
        subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)
    (repo / "README.md").write_text("scratch\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=repo, check=True, capture_output=True)
    return repo


def _start(repo: Path, stand: Any) -> Any:
    registry = Registry()
    registry.register(stand)
    return start(ir._spec(), ir.TASK, {"request": "x"}, repo, registry,
                 RunSettings(sleep=lambda s: None, flags={"code_mode.arm": "single"}))


def test_rbv_ac9_a_form_passing_document_graded_met_enters_the_verdict_unit_next(tmp_path: Path) -> None:
    # RBV-AC9, AC 2: the review judge grades `ts-rev-examined`, then the verdict unit's gate runs before the outcome gate
    repo = _repo(tmp_path)
    stand = ir.Stand()
    out = _start(repo, stand)
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert "independent_review" in stand.units("judge")
    gates = [r["unit"] for r in ir._records(repo, "gate")]
    assert gates.index("independent_review") < gates.index("review_verdict") < gates.index("outcome")


@pytest.mark.parametrize("all_met", [False, True], ids=["no-judge-change", "every-judge-met"])
def test_rbv_ac3_a_blocking_finding_sends_the_run_back_whatever_a_judge_grades(tmp_path: Path, all_met: bool) -> None:
    # RBV-AC3, AC 1: the verdict unit starts no judge session; the run goes back to the code step and not on
    repo = _repo(tmp_path)
    stand = ir.Stand(reviews=[[ir.BLOCKS], ["None"]], all_met=all_met)
    out = _start(repo, stand)
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert stand.units().count("code") == 2 and len(stand.readers) == 2
    assert "review_verdict" not in stand.units("judge")
    gates = [r["unit"] for r in ir._records(repo, "gate")]
    assert gates.index("review_verdict") < gates.index("outcome")


@pytest.mark.parametrize("all_met", [False, True], ids=["no-judge-change", "every-judge-met"])
def test_jrd_ac17_a_cannot_be_met_finding_pauses_the_run_whatever_a_judge_grades(tmp_path: Path, all_met: bool) -> None:
    # RBV-AC12, AC 4
    repo = _repo(tmp_path)
    stand = ir.Stand(reviews=[[ir.ALONE]], all_met=all_met)
    out = _start(repo, stand)
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "cannot_be_met", out.message
    assert ir.FACT in str(out.payload) and "review_verdict" not in stand.units("judge")
    assert not [r for r in ir._records(repo, "gate") if r.get("unit") == "outcome"]


def test_jrd_ac17_a_finding_marked_cannot_be_met_is_stated_and_passes_the_criterion(tmp_path: Path) -> None:
    # RBV-AC12, IRV-B28, AC 4
    res = _run(tmp_path, _doc("1. `src/a.py:3` cannot be met: criterion 2 names a file no step can make"))
    assert res.cannot_be_met == {CRITERION: "1. `src/a.py:3` criterion 2 names a file no step can make"}
    assert res.result == "PASS" and not res.back_to
    assert [f.status for f in _blockers(res)] == ["pass"]


def test_jrd_ac17_a_blocking_finding_beside_the_statement_fails_the_criterion_and_names_the_step(
        tmp_path: Path) -> None:
    # RBV-AC12, IRV-B28, AC 4 (RBV-B12, second scenario): the fact is stated, the blocking finding is listed
    res = _run(tmp_path, _doc("1. `src/a.py:3` cannot be met: the fact", "2. `src/a.py:4` blocking: a defect"))
    assert CRITERION in res.cannot_be_met and "the fact" in res.cannot_be_met[CRITERION]
    assert res.result == "FAIL" and res.back_to == "code"
    assert [(f.place, f.message) for f in _blockers(res) if f.status == "fail"] == [("src/a.py:4", "finding 2: a defect")]
    assert "2. `src/a.py:4` a defect" in res.evidence


def test_jrd_ac17_a_document_with_no_such_finding_states_nothing(tmp_path: Path) -> None:
    # RBV-AC12, AC 4
    assert _run(tmp_path, MIXED).cannot_be_met == {}


def test_rbv_ac10_the_review_check_keeps_fail_for_form_and_decides_nothing_about_blockers(tmp_path: Path) -> None:
    # RBV-AC10, RVF-AC4, AC 2: the review check only reads the form, the session and the commit state
    bad = _doc("1. `src/missing.py:3` blocking: a file that does not exist")
    res = checks.review_check(_ctx(tmp_path / "a", bad, unit="independent_review"))
    form = [f for f in res.findings if f.criterion == "ts-rev-form"]
    assert form and all(f.status == "fail" for f in form if f.place != "docs/tasks/v1.review.md")
    assert any(f.status == "fail" for f in form)
    assert not [f for f in res.findings if f.criterion == CRITERION]
    assert not res.back_to and not res.cannot_be_met
    good = checks.review_check(_ctx(tmp_path / "b", MIXED, unit="independent_review"))
    assert not [f for f in good.findings if f.criterion == CRITERION]
    assert not good.back_to and not good.cannot_be_met
