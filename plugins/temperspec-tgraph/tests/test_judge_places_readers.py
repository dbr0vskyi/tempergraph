"""The readers of the code gate: one read-only session for each place marked for a reader, before the judge's session,
their results under the places' names and the verdict the judge's alone (judge-places JPL-B4 to JPL-B7). The run is a
stand-in run of the package like `test_judge_reread_run.py`; the list of the readers comes from the file the check
writes, and a second group of tests runs the package's own code check on a scratch workspace."""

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
from tempergraph.contracts import CallableRef, ExtractContext, SessionRequest, SessionResult, Usage
from tempergraph.executors.registry import Registry
from tempergraph.executors.standins import answer, standin
from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts, run_check
from tempergraph.run.runner import RunSettings, start

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec  # loading the package makes its modules importable
places = importlib.import_module("tgwf_temperspec.places")
CODE_CASE = ROOT / "evals" / "checks" / "code" / "must-pass" / "1-done"
OWNER = {key: unit for unit in SPEC.order for key in (SPEC.units[unit].step.produces if SPEC.units[unit].step else {})}
TASK = "O-3"
NOTE_PATH = f"docs/tasks/{TASK}.triage.md"
NOTE = ("# Triage: O-3\n\n## Task\n\nA task.\n\n## Acceptance criteria\n\n1. A thing\n\n## Existing documents\n\n- None\n\n"
        "## Gaps\n\n- G1 spec gap: a. Searched `docs/specs/`: nothing. Findable\n\n## Owner decisions\n\nNone\n\n"
        "## Route\n\n- Deliver: code\n- Route: discovery\n")
FIXTURE = ROOT / "evals" / "checks" / "discovery" / "must-pass" / "2-new-spec"
HAND = f"docs/tasks/{TASK}.handoff.md"
FILE = ".tempergraph/places/readers.json"

LISTED = "stand-in-places.json"  # the places the stand-in check lists, committed to the repository by the test


def passes(ctx: Any) -> CheckResult:
    # the check may run in a process of its own: it reads what the test committed
    path = Path(ctx.workdir) / LISTED
    listed = [places.Place(**d) for d in json.loads(path.read_text(encoding="utf-8"))] if path.is_file() else []
    places.write_readers(Path(ctx.workdir), listed)
    return CheckResult(result="PASS", evidence="stand-in")


def ready(ctx: Any) -> dict[str, str]:
    return {"setup_ready": "yes"}


def _place(name: str, kind: str, path: str, lines: str, compare: str, mark: str = places.READER) -> places.Place:
    return places.Place(name, kind, path, lines, compare, mark)


class Stand:
    """Answers each step by the unit of its session key; a reader answers `RESULT-<its item>` unless its item is in
    `fail`, and the judges answer every criterion MET."""

    def __init__(self, fail: tuple[str, ...] = ()) -> None:
        self.inner = standin("claude")
        self.name = self.inner.name
        self.fail = fail
        self.sessions: list[str] = []
        self.kinds: list[tuple[str, str]] = []  # (kind, unit) of every judge-side session, in order
        self.prompts: dict[str, list[str]] = {}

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
        self.kinds.append((req.kind, unit))
        self.prompts.setdefault(f"{req.kind}:{unit}", []).append(req.prompt)
        if req.kind == "reader":
            item = re.search(r"^## Item (\S+)$", req.prompt, re.M)
            name = item.group(1) if item else "?"
            if name in self.fail:
                return SessionResult(ok=False, timed_out=True, usage=Usage())
            return answer(f"RESULT-{name}: read lines 4-9 of the place", tools=("Read",), session_id=f"r-{name}")
        if unit == "outcome":
            count = len(re.findall(r"^\d+\. \[", req.prompt, re.M))
        else:
            count = max(len(SPEC.units[unit].gate.criteria), 1)
        rows = [{"n": i, "status": "MET", "evidence": "stand-in", "defect_in": None, "no_change": False}
                for i in range(1, count + 1)]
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


def _go(repo: Path, stand: Stand, listed: list[places.Place], task: str = TASK) -> Any:
    (repo / LISTED).write_text(json.dumps([dataclasses.asdict(p) for p in listed]), encoding="utf-8")
    for args in (("add", "-A"), ("commit", "-q", "--allow-empty", "-m", "places")):
        subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)
    registry = Registry()
    registry.register(stand)
    return start(_spec(), task, {"request": "x", "task_id": task}, repo, registry,
                 RunSettings(sleep=lambda s: None, flags={"code_mode.arm": "single"}))


THREE = [
    _place("alpha", places.SPECS, "docs/specs/a.spec.md", "10-14", "A-B1 (lines 11): src/tool/a.py"),
    _place("beta", places.ROWS, "src/tool/b.py", "1-40", "Add the b module"),
    _place("gamma", places.TESTS, "tests/test_g.py", "4-9", "the test's call and the code it calls, for AC 1, AC 2"),
]


def test_jpl_ac4_each_place_marked_for_a_reader_starts_a_session_before_the_judge_and_the_verdict_is_the_judges(
        repo: Path) -> None:
    # JPL-AC4: three places over the budget, one of whose readers times out
    stand = Stand(fail=("beta",))
    out = _go(repo, stand, THREE)
    assert out.exit_code is ExitCode.FINISHED, out.message
    code = [kind for kind, unit in stand.kinds if unit == "code"]
    assert code == ["reader", "reader", "reader", "judge"], code  # the judge's session follows the third reader
    assert stand.sessions.count("code") == 1, stand.sessions  # no retry of the step: no reader spends one
    seen = stand.prompts["reader:code"]
    assert [re.search(r"^## Item (\S+)$", p, re.M).group(1) for p in seen] == ["alpha", "beta", "gamma"]  # type: ignore[union-attr]
    judge = stand.prompts["judge:code"][-1]
    assert "Reader results" in judge
    assert "RESULT-alpha" in judge and "RESULT-gamma" in judge
    assert "### beta\nNot read: timed_out" in judge
    assert "### alpha\nNot read" not in judge


def test_jpl_ac4_a_run_with_no_place_for_a_reader_starts_none_and_shows_no_results(repo: Path) -> None:
    # JPL-AC4: places that are all marked for the judge or for nobody, and a change with no place at all
    marked = [dataclasses.replace(p, mark=places.JUDGE) for p in THREE[:2]] + [
        dataclasses.replace(THREE[2], mark=places.NOBODY, reason="beyond the budget")]
    for n, listed in enumerate((marked, [])):
        stand = Stand()
        out = _go(repo, stand, listed, f"{TASK}-{n}")
        assert out.exit_code is ExitCode.FINISHED, out.message
        assert "reader" not in [kind for kind, _ in stand.kinds]
        assert "Reader results" not in stand.prompts["judge:code"][-1]


def test_jpl_ac5_the_prompt_of_the_reader_of_each_kind_holds_its_place_and_asks_for_a_report_and_no_grade(
        repo: Path) -> None:
    # JPL-AC5
    stand = Stand()
    out = _go(repo, stand, THREE)
    assert out.exit_code is ExitCode.FINISHED, out.message
    prompts = {re.search(r"^## Item (\S+)$", p, re.M).group(1): p  # type: ignore[union-attr]
               for p in stand.prompts["reader:code"]}
    assert "docs/specs/a.spec.md" in prompts["alpha"] and "10-14" in prompts["alpha"]
    assert "A-B1" in prompts["alpha"] and "src/tool/a.py" in prompts["alpha"]
    assert "src/tool/b.py" in prompts["beta"] and "1-40" in prompts["beta"] and "Add the b module" in prompts["beta"]
    assert "tests/test_g.py" in prompts["gamma"] and "4-9" in prompts["gamma"]
    assert "AC 1" in prompts["gamma"] and "AC 2" in prompts["gamma"] and "call" in prompts["gamma"]
    for prompt in prompts.values():
        low = prompt.lower()
        assert "line numbers" in low and "no grade" in low


def _ctx(work: Path) -> ExtractContext:
    return ExtractContext(artifact=work / "triage.md", workdir=work, values={})


def test_jpl_ac4_the_list_of_the_readers_is_the_places_marked_for_a_reader_and_never_raises(tmp_path: Path) -> None:
    # JPL-AC4: the callable reads the file the check wrote
    assert places.reader_items(_ctx(tmp_path)) == []  # a missing file
    places.write_readers(tmp_path, [*THREE, dataclasses.replace(THREE[0], name="delta", mark=places.JUDGE)])
    items = places.reader_items(_ctx(tmp_path))
    assert [i["id"] if isinstance(i, dict) else i.id for i in items] == ["alpha", "beta", "gamma"]
    for item in items:
        text = item["text"] if isinstance(item, dict) else item.text
        assert 0 < len(text) <= 4000
    target = tmp_path / FILE
    target.write_text("not json", encoding="utf-8")  # an unreadable file
    assert places.reader_items(_ctx(tmp_path)) == []
    target.write_text(json.dumps([{"id": f"p{n}", "text": "t"} for n in range(places.MAX_ITEMS + 1)]), encoding="utf-8")
    assert places.reader_items(_ctx(tmp_path)) == []  # an over-long file
    target.unlink()
    target.mkdir()  # a path that cannot be read as a file
    assert places.reader_items(_ctx(tmp_path)) == []
    assert places.MAX_ITEMS == 20 == places.MAX_READERS
    assert places.READER_INSTRUCTION.strip()


# -- the package's own code check writes the file the callable reads ------------------------------------------------

def _scratch(tmp: Path, files: dict[str, str]) -> Path:
    work = tmp / "w"
    shutil.copytree(CODE_CASE, work)
    for rel, text in files.items():
        (work / rel).parent.mkdir(parents=True, exist_ok=True)
        (work / rel).write_text(text, encoding="utf-8")
    return work


def _run(work: Path, tmp: Path, paths: tuple[str, ...]) -> Any:
    arts = {OWNER[p.stem]: {p.stem: p.name} for p in work.glob("*.md") if p.stem in OWNER}
    ctx = CheckContext(unit="code", workdir=work, request={}, artifacts=arts, values={"triage": {"route": "plan"}},
                       git=GitFacts(changed_paths=paths), allow=SPEC.allow_commands, out_dir=tmp / "out",
                       deadline_at=time.monotonic() + 120)
    return run_check(SPEC.units["code"].gate, ctx)[0]


def test_jpl_ac4_the_code_check_writes_the_readers_file_each_attempt_and_removes_it_when_it_lists_no_place(
        tmp_path: Path) -> None:
    # JPL-AC4, JPL-AC5: a related spec that names a changed file is a place for a reader, with its path, the
    # behaviour id and the touched name in its item
    spec_text = ("# Thing\n\n## Purpose\n\nWhat it is for.\n\n## Behaviours\n\n### RL-B1 First\n\n"
                 "WHEN a call arrives THE service SHALL read `src/tool/a.py`.\n\n- GIVEN a call WHEN it arrives THEN it "
                 "is answered\n\n## Acceptance criteria\n\n- RL-AC1 (RL-B1): A call is answered\n")
    main = spec_text.replace("RL-", "MN-").replace("It reads", "").replace("`src/tool/a.py`", "it (RL-B1)")
    work = _scratch(tmp_path, {"src/tool/a.py": "def a_one():\n    return 1\n", "docs/specs/rel.spec.md": spec_text,
                               "docs/specs/main.spec.md": main})
    paths = ("src/tool/a.py", "docs/specs/main.spec.md")
    _run(work, tmp_path, paths)
    items = places.reader_items(_ctx(work))
    got = {(i["id"] if isinstance(i, dict) else i.id): (i["text"] if isinstance(i, dict) else i.text) for i in items}
    assert "spec-rel" in got, got
    assert "docs/specs/rel.spec.md" in got["spec-rel"] and "RL-B1" in got["spec-rel"] and "src/tool/a.py" in got["spec-rel"]
    # a change with no place: the file the earlier attempt wrote is gone
    (work / "docs/specs/rel.spec.md").unlink()
    (work / "docs/specs/main.spec.md").unlink()
    (work / "phases.md").write_text(
        (work / "phases.md").read_text(encoding="utf-8").replace("`src/tool/a.py`", "`src/tool/gone.py`"), encoding="utf-8")
    assert (work / FILE).is_file()
    _run(work, tmp_path / "again", ("src/tool/gone.py",))
    assert places.reader_items(_ctx(work)) == []
