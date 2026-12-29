"""The code brief and the records of the code criteria say what the check and the readers settled and what is left to
the judge (judge-places JPL-B8 to JPL-B11). A stand-in run of the package like `test_judge_places_readers.py`: the
judge's input is what the run hands the judge, and a judge that follows the brief raises no `unread` mark on a settled
place, while one that marks a listed place it did not open is read again once and then pauses."""

from __future__ import annotations

import dataclasses
import importlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any

import pytest
from tempergraph.api import CheckResult
from tempergraph.constants import ExitCode
from tempergraph.contracts import CallableRef, SessionRequest, SessionResult, Usage
from tempergraph.executors.registry import Registry
from tempergraph.executors.standins import answer, standin
from tempergraph.package.loader import load_package
from tempergraph.run.runner import RunSettings, start

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
TASK = "O-4"
NOTE_PATH = f"docs/tasks/{TASK}.triage.md"
NOTE = ("# Triage: O-4\n\n## Task\n\nA task.\n\n## Acceptance criteria\n\n1. A thing\n\n## Existing documents\n\n- None\n\n"
        "## Gaps\n\n- G1 spec gap: a. Searched `docs/specs/`: nothing. Findable\n\n## Owner decisions\n\nNone\n\n"
        "## Route\n\n- Deliver: code\n- Route: discovery\n")
FIXTURE = ROOT / "evals" / "checks" / "discovery" / "must-pass" / "2-new-spec"
HAND = f"docs/tasks/{TASK}.handoff.md"
STATEMENT = "Statement of docs/specs/cli.spec.md: names none (searched 2 files, 1 modules, 3 identifiers; 4 behaviours)"
LISTED = "stand-in-places.json"  # the places the stand-in check lists, committed to the repository by the test
places = importlib.import_module("tgwf_temperspec.places")  # loading the package makes its modules importable


def passes(ctx: Any) -> CheckResult:
    path = Path(ctx.workdir) / LISTED
    listed = [places.Place(**d) for d in json.loads(path.read_text(encoding="utf-8"))] if path.is_file() else []
    places.write_readers(Path(ctx.workdir), listed)
    return CheckResult(result="PASS", evidence="stand-in\n" + STATEMENT + "\nPlaces, tests (1 place): - t1")


def ready(ctx: Any) -> dict[str, str]:
    return {"setup_ready": "yes"}


def _code_blockers() -> list[int]:
    return [i for i, c in enumerate(SPEC.units["code"].gate.criteria, 1)
            if c.severity == "blocker" and c.verified_by != "check"]


class Stand:
    """The judge of `code` answers by `mode`: `settled` (every criterion MET, quoting what it was given), `unread` (the
    first judge-verified blocker PARTIAL, marked `unread`, in every session of the code gate, the re-read included)."""

    def __init__(self, mode: str) -> None:
        self.inner = standin("claude")
        self.name = self.inner.name
        self.mode = mode
        self.kinds: list[tuple[str, str]] = []
        self.prompts: list[str] = []  # the prompt of each judge session of the code gate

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
            (work / "report.md").write_text("# Code report\n", encoding="utf-8")
            return answer("Coded.\nARTIFACT code_report: report.md\nARTIFACT tests_passed: yes", session_id="s-code")
        if unit == "independent_review":
            (work / ".tempergraph" / "review").mkdir(parents=True, exist_ok=True)
            (work / ".tempergraph" / "review" / "findings.md").write_text("## Findings\n\nNone\n", encoding="utf-8")
            return answer("Read.", session_id="s-review")
        raise AssertionError(f"a session of {unit} that the stand-in does not answer")

    def run_judge(self, req: SessionRequest, views: Any, sink: Any) -> SessionResult:
        unit = req.session_key.split(".")[0]
        self.kinds.append((req.kind, unit))
        if req.kind == "reader":
            return SessionResult(ok=False, timed_out=True, usage=Usage())
        if unit == "code" and req.kind == "judge":
            self.prompts.append(req.prompt)
        if unit == "outcome":
            count = len(re.findall(r"^\d+\. \[", req.prompt, re.M))
        else:
            count = max(len(SPEC.units[unit].gate.criteria), 1)
        rows = []
        for i in range(1, count + 1):
            row: dict[str, Any] = {"n": i, "status": "MET", "evidence": STATEMENT if unit == "code" else "stand-in",
                                   "defect_in": None, "no_change": False}
            if self.mode == "unread" and unit == "code" and i == _code_blockers()[0]:
                row.update(status="PARTIAL", evidence="did not open the test", place="tests/test_t1.py",
                           unread=True, fix="open tests/test_t1.py, lines 1-9")
            rows.append(row)
        text = "Reviewed.\n```json\n" + json.dumps({"criteria": rows, "gap": False, "confidence": 0.9}) + "\n```"
        return answer(text, tools=("Read",), session_id=f"j-{unit}-{len(self.kinds)}")


def _spec(listed: bool) -> Any:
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


def _go(repo: Path, stand: Stand, listed: list[Any] | None = None) -> Any:
    if listed:
        (repo / LISTED).write_text(json.dumps([dataclasses.asdict(p) for p in listed]), encoding="utf-8")
        for args in (("add", "-A"), ("commit", "-q", "--allow-empty", "-m", "places")):
            subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)
    registry = Registry()
    registry.register(stand)
    return start(_spec(False), TASK, {"request": "x", "task_id": TASK}, repo, registry,
                 RunSettings(sleep=lambda s: None, flags={"code_mode.arm": "single"}))


def _said(text: str) -> str:
    return " ".join(text.split()).lower()


def _scale(crit_id: str) -> dict[str, str]:
    crit = next(c for c in SPEC.units["code"].gate.criteria if c.id == crit_id)
    return {"method": crit.check_method, **crit.verifier["scale"]}


def _code_kinds(stand: Stand) -> list[str]:
    return [kind for kind, unit in stand.kinds if unit == "code"]


def test_jpl_ac6_a_judge_that_grades_from_the_statement_ends_with_no_reread_and_no_pause(repo: Path) -> None:
    # JPL-AC6, AC 2, AC 5: the statement of a related spec that names nothing stands in the judge's input and the
    # judge, quoting it, is not read again
    stand = Stand("settled")
    out = _go(repo, stand)
    assert out.exit_code == 0, out.message
    assert _code_kinds(stand) == ["judge"], _code_kinds(stand)
    prompt = stand.prompts[0]
    assert STATEMENT in prompt
    # what the brief tells the judge to do with that statement
    assert "from that statement" in prompt and "neither to open the spec" in prompt


def test_jpl_ac6_the_record_of_related_stays_judge_verified_and_names_the_statement() -> None:
    # JPL-AC6, AC 2
    crit = next(c for c in SPEC.units["code"].gate.criteria if c.id == "ts-code-related")
    assert crit.verified_by == "judge" and crit.severity == "blocker"
    scale = _scale("ts-code-related")
    assert all("statement" in scale[k].lower() for k in ("method", "met", "evidence"))


def test_jpl_ac11_the_judge_grades_a_related_spec_from_the_whole_statement_kept_in_the_places_document(
        repo: Path) -> None:
    # JPL-AC11, AC 1, AC 3: the brief names the file that keeps the whole statement, says when to open it and from what
    # the judge grades
    stand = Stand("settled")
    out = _go(repo, stand)
    assert out.exit_code == 0, out.message
    prompt = _said(stand.prompts[0])
    assert ".tempergraph/places/code.md" in prompt
    assert "chars omitted" in prompt
    assert "a number of names in place of its names" in prompt
    assert "from the whole statement and never from a cut one" in prompt
    assert "quoting a line of the whole statement" in prompt


def test_jpl_ac12_the_judge_reads_every_behaviour_that_concerns_the_changed_code(repo: Path) -> None:
    # JPL-AC12, AC 2, AC 3: the listed behaviours are opened, the others that concern the changed code are read, and a
    # spec stated to name none is still graded from its statement
    stand = Stand("settled")
    out = _go(repo, stand)
    assert out.exit_code == 0, out.message
    prompt = _said(stand.prompts[0])
    assert "open each behaviour that the whole statement lists" in prompt
    assert "each other behaviour of the spec that concerns the changed code" in prompt
    assert "whose result the changed code produces or changes" in prompt
    assert "not limited to the listed behaviours" in prompt
    assert "from that statement" in prompt and "neither to open the spec" in prompt


def test_jrd_ac26_the_judge_is_told_to_count_what_it_read_against_the_list_before_it_answers(repo: Path) -> None:
    # JRD-AC26, AC 1, AC 2: the judge's prompt in a run holds the rule to count, and the budget rule stays after it
    stand = Stand("settled")
    out = _go(repo, stand)
    assert out.exit_code == 0, out.message
    prompt = _said(stand.prompts[0])
    phrases = ("before you end your answer, count how many of the edited specs and of the listed source files within "
               "the reading budget you have read",
               "counting a reader's result you hold for a listed source file as reading that file",
               "read each one you have not read",
               "a partial for a file you did not read sends the code step back, or the run into a pause, with "
               "nothing for the step to repair",
               "a criterion that rests on a listed source file beyond the reading budget is unverifiable")
    at = -1
    for phrase in phrases:
        found = prompt.find(phrase)
        assert found > at, phrase
        at = found


def test_jpl_ac7_a_reader_result_is_the_reading_of_its_place(repo: Path) -> None:
    # JPL-AC7, AC 5: a judge that grades from a reader's result and opens no file of that place is not read again
    stand = Stand("settled")
    out = _go(repo, stand)
    assert out.exit_code == 0, out.message
    assert "judge_reread" not in _code_kinds(stand)
    prompt = _said(stand.prompts[0])
    assert "reader's result" in prompt and "only when you doubt the report" in prompt
    for crit_id in ("ts-code-change", "ts-code-tests", "ts-code-entry"):
        assert "reader" in _scale(crit_id)["evidence"].lower(), crit_id


def test_jpl_ac8_a_listed_place_the_judge_marked_and_did_not_open_is_read_again_once(repo: Path) -> None:
    # JPL-AC8, AC 5, AC 6: the brief has the judge open each place marked for it before a grade rests on it
    stand = Stand("unread")
    out = _go(repo, stand)
    assert _code_kinds(stand)[:2] == ["judge", "judge_reread"], _code_kinds(stand)
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert out.payload["reason"] == "unread_place", out.payload
    assert "open it with the read tool before you end your answer with a grade that rests on it" in stand.prompts[0]


def test_jpl_ac9_a_place_nobody_read_is_unverifiable_and_a_timed_out_reader_is_named(repo: Path) -> None:
    # JPL-AC9, AC 5: the brief grades UNVERIFIABLE what rests on a place nobody read, and the judge's input names the
    # place whose reader timed out
    stand = Stand("settled")
    listed = [places.Place("beta", places.ROWS, "src/tool/b.py", "1-40", "Add the b module", places.READER)]
    out = _go(repo, stand, listed)
    assert out.exit_code == 0, out.message
    assert "reader" in _code_kinds(stand)
    prompt = stand.prompts[0]
    assert "### beta\nNot read: timed_out" in prompt
    assert "unverifiable" in prompt.lower() and "left out" in prompt
    # the brief keeps the file rules and names no document of another repository
    for held in ("beyond the reading budget", "is never marked unread", "quote the line"):
        assert held in prompt, held
    assert "gate-readers.spec.md" not in prompt and "../../" not in prompt
