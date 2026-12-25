"""Eval suites for checks, steps and whole workflows (EVS-B8, EVS-B17, EVS-B18).

A suite's cases live in the package (`evals/checks/<unit>/`, `evals/steps/<unit>/<case>/`, `evals/cases.json`);
its results are rows of `evals/results.jsonl` under the state root, holding ids, statuses, counts and digests
only. Graders are trusted in a fixed order: code, then an accepted judge, then a person (ADR `eval-graders-in-a-fixed-order-of-trust`).
"""

from __future__ import annotations

import contextlib
import dataclasses
import fnmatch
import functools
import hashlib
import json
import os
import re
import shutil
import tempfile
import threading
import uuid
from collections import defaultdict
from collections.abc import Callable, Iterator, Mapping, Sequence
from pathlib import Path
from typing import Any

from tempergraph.contracts import (
    CallableRef,
    GateSpec,
    InputDeclaration,
    MapItem,
    Param,
    ScriptSpec,
    SessionResult,
    UnitSpec,
    WorkflowSpec,
)
from tempergraph.docs import append_jsonl
from tempergraph.store.layout import now_iso

KINDS = ("check", "judge", "step", "workflow")
ROLES = ("regression", "capability")
LIVE_KINDS = ("judge", "step", "workflow")
DEFAULT_CAP_USD = 20.0
STEP_TRIALS = 3
NEVER_PASSED_MIN = 5
GRADUATE_RUNS = 3
TEST_MARKER = "PYTEST_CURRENT_TEST"


class SuiteRefused(Exception):
    pass


def results_path(root: Path) -> Path:
    return root / "evals" / "results.jsonl"


def under_test() -> bool:
    """The engine's test marker (EVS-B13, EVS-B12, EVS-B14): set by the test runner, lifted only for marked live checks."""
    return TEST_MARKER in os.environ and os.environ.get("TEMPERGRAPH_LIVE") != "1"


def is_live(executor: Any) -> bool:
    """A scripted stand-in says so itself; every other executor makes model calls."""
    return not getattr(executor, "scripted", False)


def refuse_live(kind: str, executor: Any) -> None:
    """EVS-AC3: no live suite starts under the test marker."""
    if kind in LIVE_KINDS and is_live(executor) and under_test():
        raise SuiteRefused(f"a live `{kind}` suite cannot start from the test suite or CI")


# -- assertions (EVS-B9, EVS-B2, EVS-B10 `expect`, EVS-B12 `end_state`) --------------------------------------------------------

def assertion_failures(asserts: Sequence[Mapping[str, Any]], workdir: Path, changed: Sequence[str] = (),
                       returned: Mapping[str, str] | None = None, task_id: str | None = None) -> list[str]:
    """The assertions that do not hold, by index and kind; the texts they read are never returned. A step trial gives
    what the step `returned`, for a `value` assertion (STC-B13), and its `task_id`, for `{task_id}` (STC-B14)."""
    out = []
    for i, a in enumerate(asserts):
        if "value" in a and returned is not None:
            got = returned.get(str(a["value"]))
            holds = got is None if a.get("absent") else got is not None and (
                "pattern" not in a or re.search(str(a["pattern"]), got, re.M) is not None)
            if not holds:
                out.append(f"{i}:value")
            continue
        raw = str(a["path"]) if a.get("path") else ""
        if task_id is not None:
            raw = raw.replace("{task_id}", task_id)
        path = workdir / raw if raw else None
        if path is not None and not path.resolve().is_relative_to(workdir.resolve()):
            out.append(f"{i}:outside_workspace")
            continue
        text = None
        if path is not None and path.is_file():
            text = path.read_text(encoding="utf-8", errors="replace")
        if "changed_within" in a:
            globs = [str(g) for g in a["changed_within"]]
            if any(not any(fnmatch.fnmatchcase(p, g) for g in globs) for p in changed):
                out.append(f"{i}:changed_within")
        elif path is None:
            out.append(f"{i}:unknown_assertion")
        elif a.get("absent"):
            if path.exists():
                out.append(f"{i}:absent")
        elif "pattern" in a:
            if text is None or not re.search(str(a["pattern"]), text, re.M):
                out.append(f"{i}:pattern")
        elif "heading" in a:
            want = str(a["heading"]).strip().lower()
            heads = [ln.lstrip("#").strip().lower() for ln in (text or "").splitlines() if ln.startswith("#")]
            if want not in heads:
                out.append(f"{i}:heading")
        elif not path.exists():
            out.append(f"{i}:path")
    return out


# -- cases ---------------------------------------------------------------------------------------------------

@dataclasses.dataclass(frozen=True, kw_only=True)
class StepCase:
    unit: str
    case_id: str
    role: str = "regression"
    inputs: Mapping[str, str] = dataclasses.field(default_factory=dict)
    expect: tuple[Mapping[str, Any], ...] = ()
    covered: bool = False  # the assertions cover the case fully, so code decides a pass (EVS-B16)
    trials: int = STEP_TRIALS
    workspace: Path | None = None
    item: MapItem | None = None  # the one item a mapped step runs on (EVS-B10, EVS-B33)
    # STC-B1, STC-B2: earlier unit -> key -> a path in the workspace, or a mapped unit's item ids and paths
    artifacts: Mapping[str, Mapping[str, str | Mapping[str, str]]] = dataclasses.field(default_factory=dict)
    expect_end: str = ""  # STC-B5: `blocked` or `back:<unit>`; "" where the step is to go on
    folder: Path | None = None  # the case's own folder, whose digest a continuation compares (LVM-B11)


def _file_keys(u: UnitSpec, seen: frozenset[str] = frozenset()) -> set[str]:
    """The keys a case may give a file for: what the unit writes as a `file`, an ask's `answers`, and what a
    sub-workflow exposes that its child writes as a file (STC-B1)."""
    from tempergraph.model import subworkflow, validate

    keys = validate._produced_files(u)
    if u.kind == "ask":
        keys.add("answers")
    if u.subworkflow is not None and u.subworkflow.workflow not in seen:
        child = subworkflow.read_child(u.subworkflow.workflow)
        if isinstance(child, subworkflow.Child):
            made: set[str] = set()
            for c in child.spec.units.values():
                made |= _file_keys(c, seen | {u.subworkflow.workflow})
            keys |= made & set(subworkflow.exposed_keys(u, child))
    return keys


def _case_file(workspace: Path | None, path: Any) -> bool:
    """A relative path of a file inside the case's workspace (STC-B3)."""
    if workspace is None or not isinstance(path, str) or Path(path).is_absolute():
        return False
    try:
        found = (workspace / path).resolve()
        return found.is_relative_to(workspace.resolve()) and found.is_file()
    except (OSError, ValueError):
        return False


def case_artifacts(spec: WorkflowSpec, unit: str, raw: Any,
                   workspace: Path | None) -> tuple[dict[str, dict[str, Any]], str]:
    """A case's `artifacts`, or why no run could hold one of them (STC-B1 to STC-B3). A reason holds no file text."""
    from tempergraph.run.mapping import ITEM_ID

    if raw is None:
        return {}, ""
    if not isinstance(raw, Mapping):
        return {}, "`artifacts` is not an object"
    earlier = spec.order[: spec.order.index(unit)] if unit in spec.order else ()
    out: dict[str, dict[str, Any]] = {}
    for owner, keys in raw.items():
        if not isinstance(keys, Mapping):
            return {}, f"the artifacts of {owner!r} are not an object"
        if owner not in earlier:
            return {}, f"{owner!r} is no unit before {unit!r}"
        u = spec.units[owner]
        made = _file_keys(u)
        for key, given in keys.items():
            if key not in made:
                return {}, f"{owner!r} produces no file {key!r}"
            if u.map is None:
                if not isinstance(given, str):
                    return {}, f"{owner!r} is not mapped: {key!r} takes one path"
                paths = [given]
            else:
                if not isinstance(given, Mapping):
                    return {}, f"{owner!r} is mapped: {key!r} takes item ids and paths"
                if not all(ITEM_ID.match(str(i)) for i in given):
                    return {}, f"an item id of {key!r} of {owner!r} is not a slug"
                paths = list(given.values())
            if not all(_case_file(workspace, p) for p in paths):
                return {}, f"{key!r} of {owner!r} names no file of the case's workspace"
        out[owner] = dict(keys)
    return out, ""


def case_item(raw: Any) -> tuple[MapItem | None, str]:
    """The one item of a mapped step's case, in the forms a map's list holds an item (a string, or an object with an
    `id` and `text`), or why it is none (EVS-B33)."""
    from tempergraph.run.mapping import ITEM_ID

    if raw is None:
        return None, "a mapped step's case holds no item"
    if isinstance(raw, str):
        item = MapItem(id=raw, text=raw)
    elif isinstance(raw, Mapping) and isinstance(raw.get("id"), str) and isinstance(raw.get("text", ""), str):
        item = MapItem(id=raw["id"], text=raw.get("text", ""))
    else:
        return None, "the item is neither a string nor an object with an id and a text"
    if not ITEM_ID.match(item.id):
        return None, "the item's id is not a slug"
    return item, ""


def _end_problem(u: UnitSpec, end: Any) -> str:
    """Why a case's `expect_end` is no end the step can have (STC-B6)."""
    if end is None:
        return ""
    if end == "blocked":
        return "a script unit cannot say it is blocked" if u.script is not None else ""
    if not isinstance(end, str) or not end.startswith("back:"):
        return "`expect_end` is `blocked` or `back:<unit>`"
    g = u.gate
    if end[5:] not in g.back_targets or (g.judge is None and g.on_fail != "back"):
        return "the unit's gate cannot send the work back to the unit `expect_end` names"
    return ""


def step_cases(spec: WorkflowSpec) -> tuple[list[StepCase], list[dict[str, str]]]:
    """`evals/steps/<unit>/<case_id>/case.json` with an optional `workspace/`; invalid cases are listed."""
    root = spec.package_root
    out: list[StepCase] = []
    bad: list[dict[str, str]] = []
    if root is None:
        return out, bad
    for folder in sorted((root / "evals" / "steps").glob("*/*")):
        unit, cid = folder.parent.name, folder.name
        try:
            doc = json.loads((folder / "case.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            bad.append({"unit": unit, "case": cid, "reason": "case.json is missing or not JSON"})
            continue
        u = spec.units.get(unit)
        if u is None or (u.step is None and u.script is None):
            bad.append({"unit": unit, "case": cid, "reason": "not a model step or script unit of the workflow"})
            continue
        if u.script is not None and u.script.side_effects == "external":  # STC-B15
            bad.append({"unit": unit, "case": cid, "reason": "the script acts outside the workspace"})
            continue
        if doc.get("role", "regression") not in ROLES:
            bad.append({"unit": unit, "case": cid, "reason": "role is regression or capability"})
            continue
        item, why = (case_item(doc.get("item")) if u.map is not None else
                     (None, "" if doc.get("item") is None else "an item belongs to a mapped step's case"))
        why = why or _end_problem(u, doc.get("expect_end"))
        if why:
            bad.append({"unit": unit, "case": cid, "reason": why})
            continue
        ws = folder / "workspace"
        workspace = ws if ws.is_dir() else None
        artifacts, why = case_artifacts(spec, unit, doc.get("artifacts"), workspace)
        if why:
            bad.append({"unit": unit, "case": cid, "reason": why})
            continue
        out.append(StepCase(unit=unit, case_id=str(doc.get("case_id") or cid), role=doc.get("role", "regression"),
                            inputs={str(k): str(v) for k, v in (doc.get("inputs") or {}).items()},
                            expect=tuple(doc.get("expect") or ()), covered=bool(doc.get("covered")),
                            trials=int(doc.get("trials") or STEP_TRIALS), workspace=workspace,
                            item=item, artifacts=artifacts, expect_end=doc.get("expect_end") or "", folder=folder))
    return out, bad


def workflow_cases(spec: WorkflowSpec) -> list[dict[str, Any]]:
    """The reviewed entries of `evals/cases.json` (PRP-B17) with the fields of EVS-B12."""
    from tempergraph.improve.trials import case_set

    root = spec.package_root
    reviewed = {c.case_id: c for c in case_set(spec)[0]}
    try:
        doc = json.loads((root / "evals" / "cases.json").read_text(encoding="utf-8")) if root else []
    except (OSError, ValueError):
        return []
    rows = doc.get("cases") if isinstance(doc, dict) else doc
    out = []
    for r in rows or []:
        cid = str(r.get("case_id") or r.get("id") or "") if isinstance(r, dict) else ""
        if cid in reviewed:
            default = 3 if spec.improvement_mode == "stable" and r.get("role", "regression") == "regression" else 1
            out.append({"case": reviewed[cid], "role": r.get("role", "regression"),
                        "end_state": list(r.get("end_state") or []), "answers": list(r.get("answers") or []),
                        "covered": bool(r.get("covered")), "trials": int(r.get("trials") or default)})
    return out


# -- bindings ------------------------------------------------------------------------------------------------

def _sha(data: Any) -> str:
    return hashlib.sha256(json.dumps(data, sort_keys=True, default=str).encode()).hexdigest()[:16]


def step_binding(spec: WorkflowSpec, unit: str) -> str:
    """The digest of what a step trial ran on: the step's executor, alias, effort and prompt, or a script unit's
    workflow version id and script, and the judge's binding (EVS-B13, EVS-B14, STC-B16)."""
    from tempergraph.improve import calibration
    from tempergraph.model.text import TextUnreadable, load_text
    from tempergraph.package.loader import full_version

    u = spec.units[unit]
    # JCL-B3: a result's binding is not the score's; the engine's judge instructions mark a score stale
    # (JCL-B26), not every earlier suite result
    judged = {} if u.gate.judge is None else calibration.current_binding(spec, unit)
    judge = {k: v for k, v in judged.items() if k != "engine_digest"}
    if u.script is not None:
        sc = u.script
        # the version id carries the content digest, so changed code under an unchanged version is read
        return _sha({"version": full_version(spec), "run": sc.run, "call": sc.call.ref if sc.call else None,
                     "judge": judge})
    st = u.step
    assert st is not None
    try:
        prompt = load_text(spec, st.prompt)
    except TextUnreadable:
        prompt = ""
    opts = st.session_options
    return _sha({"executor": st.executor or spec.default_executor, "alias": st.model, "prompt": _sha(prompt),
                 "effort": opts.effort if opts else None, "ladder": list(st.effort_ladder), "judge": judge})


def workflow_binding(spec: WorkflowSpec) -> str:
    return _sha({"version": spec.version, "units": {n: step_binding(spec, n) for n, u in spec.units.items()
                                                    if u.step is not None and u.gate.judge is not None}})


# -- grading (EVS-B16) --------------------------------------------------------------------------------------

def grade(*, finished: bool, failures: Sequence[str], covered: bool, failed_by_code: bool,
          judge_state: str) -> tuple[str, str]:
    """`(status, graded_by)` of one trial: code decides a failed assertion or check and a fully covered case,
    an `accepted` judge decides the rest, and otherwise a person must."""
    if failures or (not finished and failed_by_code):
        return "failed", "code"
    if finished and covered:
        return "passed", "code"
    if judge_state == "accepted":
        return ("passed" if finished else "failed"), "judge"
    return "needs_person", "person"


def _unit_end(recs: Sequence[Mapping[str, Any]], unit: str) -> tuple[int, bool]:
    """A unit's attempts in the run and whether its last failure was decided by code (a check, a step that
    did not end with a result) and not by the judge's blockers. A script unit writes no `attempt_start`: its
    attempts are its `script` records of phase `unit`."""
    attempts = sum(1 for r in recs if r.get("unit") == unit and (
        (r.get("kind") == "attempt_start" and r.get("session_kind") in ("step", "retry"))
        or (r.get("kind") == "script" and r.get("phase") == "unit")))
    checks = [r for r in recs if r.get("kind") == "check" and r.get("unit") == unit]
    judged = [r for r in recs if r.get("kind") == "judgement" and r.get("unit") == unit]
    by_code = bool(checks and checks[-1].get("result") == "FAIL") or not judged
    return attempts, by_code


# -- running -------------------------------------------------------------------------------------------------

def _row(run_id: str, kind: str, subject: str, case: str, role: str, trial: int, status: str, graded_by: str,
         **more: Any) -> dict[str, Any]:
    return {"schema_version": 1, "result_id": uuid.uuid4().hex[:12], "run_id": run_id, "at": now_iso(),
            "kind": kind, "subject": subject, "case": case, "role": role, "trial": trial, "status": status,
            "graded_by": graded_by, **more}


def run_checks(spec: WorkflowSpec, run_id: str) -> list[dict[str, Any]]:
    """The `check` suite: every fixture with LF and CRLF line endings; a case passes when both give the
    expected result and the findings name a criterion (EVS-B2). Model-free."""
    from tempergraph.package import selftest

    root = spec.package_root
    if root is None:
        return []
    with tempfile.TemporaryDirectory() as tmp:
        runs = selftest.fixture_runs(root, Path(tmp), spec)
    cases: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    out = []
    for r in runs:
        if "missing" in r:
            out.append(_row(run_id, "check", r["unit"], "fixtures", "regression", 1, "invalid", "code",
                            reason="check_without_" + ("fail" if "must-fail" in r["missing"] else "pass") + "_case"))
        else:
            cases[(r["unit"], r["which"], r["fixture"])].append(r)
    for (unit, which, fixture), both in sorted(cases.items()):
        want = "PASS" if which == "must-pass" else "FAIL"
        ok = all(r["result"] == want and r["named"] for r in both)
        differs = len({r["result"] for r in both}) > 1
        out.append(_row(run_id, "check", unit, f"{which}/{fixture}", "regression", 1,
                        "passed" if ok else "failed", "code", expected=want,
                        results=[r["result"] for r in both], line_endings_differ=differs))
    return out


def _given(case: StepCase) -> list[dict[str, str]]:
    """The artifacts a case gives, by unit, key and item id, with no path (STC-B4)."""
    out: list[dict[str, str]] = []
    for unit, keys in case.artifacts.items():
        for key, given in keys.items():
            if isinstance(given, str):
                out.append({"unit": unit, "key": key})
            else:
                out.extend({"unit": unit, "key": key, "item": item} for item in given)
    return out


def _published(keys: Mapping[str, str | Mapping[str, str]]) -> dict[str, str]:
    """The artifacts of one earlier unit as a run holds them: a mapped unit's by item, its plain key the last item's
    (STC-B2)."""
    out: dict[str, str] = {}
    for key, given in keys.items():
        if isinstance(given, str):
            out[key] = given
        elif given:
            out.update({f"{key}[{item}]": path for item, path in given.items()})
            out[key] = list(given.values())[-1]
    return out


def _stand_in(real: UnitSpec, publish: Callable[[Any], dict[str, str]], keys: Sequence[str]) -> UnitSpec:
    """One script unit that publishes an earlier unit's artifacts and stands for it."""
    return UnitSpec(kind="script", gate=GateSpec(), extra={"stands_for": real}, script=ScriptSpec(
        call=CallableRef(module=__name__, qualname="publish", func=publish), produces={k: "file" for k in keys},
        side_effects="workspace", summary="The artifacts of an earlier unit of a step case"))


def _step_spec(spec: WorkflowSpec, case: StepCase) -> WorkflowSpec:
    """The one step as its own workflow: its prompt, tools, check, judge and budgets unchanged; what earlier
    units would have produced comes from the case's inputs, and the files it names as their artifacts from a script
    unit that stands for each (STC-B1). A mapped step keeps its map, whose list is the case's one item, read from
    the artifact its source unit would have published (EVS-B33)."""
    u = spec.units[case.unit]
    g = u.gate
    back = bool(case.expect_end)  # STC-B7: only a case with an expected end offers the ways back
    on_fail = "stop" if g.on_fail == "fallback" else "retry" if g.on_fail == "back" and not back else g.on_fail
    gate = dataclasses.replace(g, back_targets=g.back_targets if back else (), fallback=None, on_fail=on_fail,
                               on_budget_spent="stop" if g.on_budget_spent == "fallback" else g.on_budget_spent)
    names = list(dict.fromkeys(["request", *case.inputs]))
    step = dataclasses.replace(u, gate=gate)
    published = {owner: got for owner, keys in case.artifacts.items() if (got := _published(keys))}
    for target in gate.back_targets:  # a send-back names a unit of the trial's workflow
        for name in (target, *spec.units[target].branches):
            published.setdefault(name, {})
    source, listed_key = u.map.items_from if u.map is not None and case.item is not None else ("", "")
    if u.map is not None and case.item is not None:
        item = case.item
        names = [n for n in names if n != listed_key]  # the source unit publishes it, as in a run
        published.setdefault(source, {})

        def one_item(ctx: Any) -> list[MapItem]:
            return [item]

        step = dataclasses.replace(step, map=dataclasses.replace(
            u.map, extract=CallableRef(module=__name__, qualname="one_item", func=one_item), on_empty="stop"))

    def publisher(owner: str, paths: Mapping[str, str]) -> Callable[[Any], dict[str, str]]:
        def publish(ctx: Any) -> dict[str, str]:
            out = dict(paths)
            if spec.units[owner].kind == "ask" and "answers" in out:  # a run stores the answers file's full path
                out["answers"] = str(ctx.workdir / out["answers"])
            if owner == source and listed_key not in out:  # the list: the case's input file, or a list file
                given = case.inputs.get(listed_key)
                if given and (ctx.workdir / given).is_file():
                    out[listed_key] = given
                else:
                    assert case.item is not None
                    listed = ctx.workdir / ".tempergraph" / "case-items.json"
                    listed.parent.mkdir(parents=True, exist_ok=True)
                    listed.write_text(json.dumps([{"id": case.item.id, "text": case.item.text}]), encoding="utf-8")
                    out[listed_key] = listed.relative_to(ctx.workdir).as_posix()
            return out
        return publish

    order = (*sorted(published, key=spec.order.index), case.unit)
    units: dict[str, UnitSpec] = {}
    for owner in order[:-1]:
        keys = list(published[owner])
        if owner == source and listed_key not in keys:
            keys.append(listed_key)
        units[owner] = _stand_in(spec.units[owner], publisher(owner, published[owner]), keys)
    units[case.unit] = step
    return dataclasses.replace(
        spec, order=order, units=units, outcome=None, flow={},
        input=InputDeclaration(kind="any", parameters=tuple(Param(name=n) for n in names)), settings={}, profiles={})


def _start_inputs(spec: WorkflowSpec, case: StepCase) -> dict[str, str]:
    """The case's inputs as the sub-workflow's start values: a mapped step's list key is the source unit's, not an input."""
    m = spec.units[case.unit].map
    return {k: v for k, v in case.inputs.items() if m is None or case.item is None or k != m.items_from[1]}


def _git_repo(workspace: Path | None, into: Path, package: Path | None) -> Path:
    from tempergraph import git as gitmod
    from tempergraph.package import installed

    repo = into / "repo"
    if workspace is not None:
        shutil.copytree(workspace, repo)
    else:
        repo.mkdir(parents=True)
    (repo / ".gitignore").write_text(".tempergraph/\n", encoding="utf-8") if not (repo / ".gitignore").exists() else None
    installed.place(package, repo)  # before the base commit: an installed file is no change of the case (CWS-B4)
    gitmod.git(["init", "-q"], repo)
    gitmod.git(["add", "-A"], repo)
    gitmod.git(["-c", "user.email=evals@example.invalid", "-c", "user.name=evals", "commit", "-q", "--allow-empty",
                "-m", "case base"], repo)
    return repo


class TrialHooks:
    """What a trial of a suite or bench run adds to its runs: the suite mark (EVS-B41), each session's cost as it is
    learned (LVM-B14) and its answer, kept should the trial wait for a person (LVM-B17). A trial of a proposal takes
    none."""

    def __init__(self, root: Path | None, spend: Callable[[float], None] | None = None) -> None:
        self.root, self.spend = root, spend  # `root` is where the material is kept; None keeps none
        self.spent = 0.0
        self.steps: list[dict[str, str]] = []
        self.judges: list[dict[str, str]] = []
        self._lock = threading.Lock()  # the items of a map end their sessions on threads of their own

    def on_session(self, key: str, kind: str, result: SessionResult, cost_usd: float) -> None:
        with self._lock:
            self.spent += cost_usd
            if self.spend is not None:
                self.spend(cost_usd)
            judged = kind.startswith("judge") or kind == "reader"
            (self.judges if judged else self.steps).append({"session": key, "text": result.text})

    def apply(self, rs: Any) -> Any:
        return dataclasses.replace(rs, suite_trial=True, on_session=self.on_session)

    def keep(self, row: Mapping[str, Any], *, given: Mapping[str, Any], returned: Mapping[str, str],
             workspace: Path | None, work: Path | None, base: str | None) -> None:
        """The material of a trial that waits for a person, written while its files are still there."""
        from tempergraph import git as gitmod
        from tempergraph.improve import measurements

        if self.root is None or row["status"] != "needs_person":
            return
        there = work if work is not None and work.is_dir() else None
        measurements.keep_material(self.root, str(row["result_id"]), {
            "given": dict(given), "returned": {"unit": dict(returned), "answers": self.steps},
            "judge": self.judges, **({} if there is not None else {"files": "gone"})}, given=workspace, work=there,
            changed=gitmod.changed_paths(there, base) if there is not None else [])


# STC-B12: the reasons of a pause that is no end of a step even where its case expects one
_NO_END = frozenset({"usage_limit", "auth", "refused", "tool_access", "environmental", "machine_busy", "command_killed",
                     "answers_undelivered", "workflow_fault"})


def _ends_step(pause: Mapping[str, Any], case: StepCase) -> bool:
    """Whether a pause record is an end of the trial's step (STC-B12): a spent budget, or an expected end's pause."""
    reason = str(pause.get("reason"))
    if pause.get("pause_kind") == "budget" and reason != "escalation_offer":  # an offer spends no budget
        return True
    return bool(case.expect_end) and reason not in _NO_END


def run_step_trial(spec: WorkflowSpec, case: StepCase, registry: Any, trial: int, run_id: str, *,
                   judge_state: Callable[[str], str], settings: Callable[..., Any] | None = None,
                   hooks: TrialHooks | None = None) -> dict[str, Any]:
    """One step trial in a fresh repository at the case's workspace: the step, its check and its judge exactly
    as in a run (EVS-B9, EVS-B2, EVS-B10)."""
    from tempergraph import git as gitmod
    from tempergraph.constants import ExitCode
    from tempergraph.improve.trials import _records, run_cost
    from tempergraph.package.held import registered_root
    from tempergraph.run.nodes import TrialObserver
    from tempergraph.run.runner import RunSettings, start
    from tempergraph.store.layout import state_root_path

    sub = _step_spec(spec, case)
    observer = TrialObserver(unit=case.unit)
    with tempfile.TemporaryDirectory() as tmp:
        repo = _git_repo(case.workspace, Path(tmp), registered_root(spec))
        rs = RunSettings(origin="trial", dry_run=True, workspace="in_place", sleep=lambda s: None,
                         caller={"kind": "pipeline", "decided_by": "engine", "caller_app": "evals"},
                         judge_state=judge_state, observer=observer)
        if settings is not None:
            rs = settings(rs)
        if hooks is not None:
            rs = hooks.apply(rs)
        case_base = gitmod.head(repo)
        task = re.sub(r"[^A-Za-z0-9._-]", "-", f"ev-{run_id[:8]}-{case.case_id}-{trial}")[:64]
        out = start(sub, task, {"request": case.inputs.get("request", ""), **_start_inputs(spec, case)}, repo,
                    registry, rs)
        recs = _records(state_root_path(repo), sub.name, task)
        finished = out.exit_code is ExitCode.FINISHED
        refused = not recs or out.reason in ("not_in_release", "preflight", "validation")
        pause = next((r for r in reversed(recs) if r.get("kind") == "pause"), None) if not finished else None
        waits = pause is not None and not _ends_step(pause, case)
        graded = not refused and out.reason != "infra" and not waits
        failures = assertion_failures(case.expect, repo, gitmod.changed_paths(repo), observer.returned, task) \
            if graded and (finished or case.expect_end) else []
        attempts, by_code = _unit_end(recs, case.unit)
        first_attempt = finished and attempts == 1
        if refused:
            status, by = "invalid", "code"
        elif out.reason == "infra":
            status, by = "infra_failed", "code"
        elif waits:
            status, by = "paused", "code"
        elif case.expect_end:  # STC-B10: code decides, whatever the judge's state
            met = (pause is not None and pause.get("reason") == "blocked") if case.expect_end == "blocked" \
                else observer.sent_to == case.expect_end[5:]
            status, by = "passed" if met and not failures else "failed", "code"
            first_attempt = met and attempts == 1
        elif spec.units[case.unit].gate.judge is None:  # EVS-B32
            status, by = "passed" if finished and not failures else "failed", "code"
        else:
            status, by = grade(finished=finished, failures=failures, covered=case.covered, failed_by_code=by_code,
                               judge_state=judge_state(case.unit))
        row = _row(run_id, "step", case.unit, case.case_id, case.role, trial, status, by, attempts=attempts,
                   first_attempt=first_attempt, cost_usd=round(run_cost(recs), 6),
                   failures=failures, binding=step_binding(spec, case.unit), artifacts=_given(case),
                   **({"reason": out.reason} if refused else {}))
        if hooks is not None:  # before the scratch folder goes
            item = None if case.item is None else {"id": case.item.id, "text": case.item.text}
            hooks.keep(row, given={"request": case.inputs.get("request", ""), "inputs": dict(case.inputs),
                                   "item": item, "artifacts": dict(case.artifacts)},
                       returned=observer.returned, workspace=case.workspace, work=repo, base=case_base)
    return row


@contextlib.contextmanager
def _trial_files(repo: Path, work: Path, branch: str) -> Iterator[Path | None]:
    """The folder a workflow trial's files are read from (LVM-B17). A run that ends under `worktree.cleanup:
    on_finish` removes its worktree when it is clean, keeping its branch, whose tip then holds every change: it is
    checked out for the reading and removed again. None where neither is there."""
    from tempergraph import git as gitmod

    if work.is_dir():
        yield work
        return
    if not branch:
        yield None
        return
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / "files"
        try:
            gitmod.git(["worktree", "add", "--detach", "--end-of-options", str(folder), branch], repo)
        except gitmod.GitError:
            yield None
            return
        try:
            yield folder
        finally:
            gitmod.git(["worktree", "remove", "--force", "--end-of-options", str(folder)], repo, check=False)


def run_workflow_trial(spec: WorkflowSpec, entry: Mapping[str, Any], repo: Path, registry: Any, trial: int,
                       run_id: str, *, judge_state: Callable[[str], str],
                       settings: Callable[..., Any] | None = None, arm: str | None = None,
                       token: str | None = None, hooks: TrialHooks | None = None) -> dict[str, Any]:
    """One whole run on a fixed case as a dry run, with the recorded answers applied to its pauses in order
    (EVS-B12). `arm` tells apart the threads of one case and trial run under several setups (EVS-B21); a trial run
    again by a continuation takes a `token` of its own for its task id, so it never meets the killed thread."""
    from tempergraph import git as gitmod
    from tempergraph.constants import ExitCode
    from tempergraph.improve.trials import ChildRuns, _records, run_cost
    from tempergraph.run.runner import RunSettings, read_exit, resume
    from tempergraph.store.layout import state_root_path

    case = entry["case"]
    binding = workflow_binding(spec)
    try:
        gitmod.git(["rev-parse", "--verify", "-q", f"{case.base}^{{commit}}"], repo)
    except gitmod.GitError:
        return _row(run_id, "workflow", spec.name, case.case_id, entry["role"], trial, "invalid", "code",
                    reason="base_missing", binding=binding)
    if hooks is not None:  # the start and every answered resume of the trial
        inner = settings
        settings = lambda rs: hooks.apply(rs if inner is None else inner(rs))  # noqa: E731
    runner = ChildRuns(repo=repo, registry=registry, settings=settings)
    runner(spec, case, arm or f"ev{trial}", token or run_id)
    task = runner.tasks[-1]
    root = state_root_path(repo)
    caller = {"kind": "pipeline", "decided_by": "engine", "caller_app": "evals"}
    answers = list(entry.get("answers") or [])
    paused = False
    while True:
        ex = read_exit(root, spec.name, task) or {}
        if ex.get("exit_code") != int(ExitCode.PAUSED):
            break
        if not answers:
            paused = True
            break
        a = answers.pop(0)
        rs = RunSettings(origin="trial", dry_run=True, caller=caller, relayed=True, sleep=lambda s: None)
        if settings is not None:
            rs = settings(rs)
        got = resume(spec, task, repo, registry, decision=str(a.get("decision") or "proceed"),
                     feedback=a.get("feedback"), settings=rs)
        if got.exit_code is ExitCode.USAGE:
            paused = True
            break
    recs = _records(root, spec.name, task)
    ex = read_exit(root, spec.name, task) or {}
    finished = ex.get("exit_code") == int(ExitCode.FINISHED)
    held: Mapping[str, Any] = next((r for r in reversed(recs) if r.get("kind") == "workspace" and r.get("path")), {})
    work = Path(str(held.get("path") or repo))
    with _trial_files(repo, work, str(held.get("branch") or "")) as there:
        failures = assertion_failures(entry["end_state"], there, gitmod.changed_paths(there, case.base)) \
            if finished and there is not None else []
        verdict = next((r.get("verdict") for r in reversed(recs) if r.get("kind") == "outcome"), None)
        more = {"cost_usd": round(run_cost(recs), 6), "failures": failures, "binding": binding, "task": task,
                "exit_code": ex.get("exit_code"), "exit_reason": ex.get("reason"), "outcome": verdict}
        if paused:
            return _row(run_id, "workflow", spec.name, case.case_id, entry["role"], trial, "paused", "code", **more)
        last = next((str(r.get("unit")) for r in reversed(recs) if r.get("kind") == "judgement"), "")
        grader = "outcome" if spec.outcome is not None else last
        _, by_code = _unit_end(recs, last) if last else (0, True)
        if finished and there is None and entry["end_state"]:  # its end state cannot be read: not graded as passed
            row = _row(run_id, "workflow", spec.name, case.case_id, entry["role"], trial, "infra_failed", "code",
                       reason="workspace_gone", **more)
        else:
            status, by = grade(finished=finished, failures=failures, covered=bool(entry.get("covered")),
                               failed_by_code=by_code, judge_state=judge_state(grader) if grader else "unscored")
            row = _row(run_id, "workflow", spec.name, case.case_id, entry["role"], trial, status, by, **more)
        if hooks is not None:
            given = {"request": case.request, "base": case.base, "answers": list(entry.get("answers") or [])}
            hooks.keep(row, given=given, returned={}, workspace=None, work=there, base=case.base)
    return row


# -- planning a run, and what a continuation compares (LVM-B9, LVM-B11) ---------------------------------------

def _plan(spec: WorkflowSpec, kind: str, executor: Any, role: str | None, unit: str | None, trials: int | None
          ) -> tuple[list[dict[str, Any]], dict[Any, Any], list[dict[str, str]]]:
    """Every trial of a live run, in the order it runs, the cases it runs on and the cases that are none. A trial of
    a `judge` suite is one judge session."""
    from tempergraph.improve import calibration

    planned: list[dict[str, Any]] = []
    cases: dict[Any, Any] = {}
    invalid: list[dict[str, str]] = []
    if kind == "step":
        found, invalid = step_cases(spec)
        if unit is not None:
            listed = {c.unit for c in found} | {b["unit"] for b in invalid}
            have = [n for n, u in spec.units.items() if n in listed and (u.step is not None or u.script is not None)]
            if unit not in have:
                raise SuiteRefused(f"unit {unit!r} has no step case; units with step cases: "
                                   f"{', '.join(have) or 'none'}")
            found = [c for c in found if c.unit == unit]
            invalid = [b for b in invalid if b["unit"] == unit]
        for c in found:
            if role not in (None, c.role):
                continue
            cases[(c.unit, c.case_id)] = c
            planned += [{"key": f"{c.unit}/{c.case_id}/{t}", "subject": c.unit, "case": c.case_id, "role": c.role,
                         "trial": t} for t in range(1, (trials or c.trials) + 1)]
    elif kind == "workflow":
        for e in workflow_cases(spec):
            if role not in (None, e["role"]):
                continue
            cid = e["case"].case_id
            cases[cid] = e
            planned += [{"key": f"{cid}/{t}", "subject": spec.name, "case": cid, "role": e["role"], "trial": t}
                        for t in range(1, (trials or e["trials"]) + 1)]
    else:  # judge: each judged gate's gold set, at each risk level
        for gate in calibration.judged_gates(spec):
            for level in [None, *calibration.levels(spec, gate)[1:]]:
                try:
                    sessions = calibration.planned_sessions(spec, gate, executor)
                except calibration.CalibrationError as exc:
                    invalid.append({"unit": gate, "case": level or "", "reason": str(exc)[:120]})
                    continue
                planned += [{"key": f"{gate}@{level or ''}/{u.case.case_id}/{s.variant}/{r}", "subject": gate,
                             "case": u.case.case_id, "role": "regression", "trial": 1, "level": level,
                             "variant": s.variant, "repeat": r} for u, s, r in sessions]
    return planned, cases, invalid


# what a judge is, of its binding: never the executor's version or an installed file
_JUDGE_KEYS = ("executor", "alias", "model_slug", "brief_digest", "criteria_digest", "engine_digest", "sampling")


def _judge_subject(spec: WorkflowSpec, gate: str, level: str | None, within: str = "",
                   executor: str | None = None) -> dict[str, str]:
    """`within` names the sub-workflow units a child's gate is reached through. `executor` is the one a `judge`
    run's sessions run on; without it the gate's judge is bound to the executor the workflow gives it."""
    from tempergraph.improve import calibration

    name = f"judge of {within}{gate}" + (f" at level {level}" if level else "")
    try:
        bound = calibration.current_binding(spec, gate, executor, level=level)
    except calibration.CalibrationError:
        return {name: ""}
    return {name: _sha({k: bound.get(k) for k in _JUDGE_KEYS})}


def _model_of(spec: WorkflowSpec, executor: str | None, model: Any) -> list[Any]:
    """An executor, an alias or a ladder of them, and the model each alias names."""
    from tempergraph.executors import binding as bindings

    name = executor or spec.default_executor
    slugs: list[str | None] = []
    for alias in model if isinstance(model, tuple) else (model or "inherit",):
        try:
            slugs.append(bindings.load(None).for_executor(str(name)).model(alias))
        except bindings.BindingError:
            slugs.append(None)
    return [name, model, slugs]


def _unit_subjects(spec: WorkflowSpec, unit: str, within: str = "") -> dict[str, str]:
    """The prompts and models a unit's sessions run on: a step's, with its contest slots and map models, a council's
    members and chair, and what a switch's arms override. A script unit has none. `within` names the sub-workflow
    units a child's unit is reached through."""
    from tempergraph.model.text import TextUnreadable, load_text

    def text(source: Any) -> str:
        try:
            return load_text(spec, source)
        except TextUnreadable:
            return ""

    u = spec.units.get(unit)
    if u is None:
        return {}
    prompts: list[Any] = []
    models: list[Any] = []
    if u.step is not None:
        st = u.step
        opts = st.session_options
        prompts.append(text(st.prompt))
        models.append([_model_of(spec, st.executor, st.model), opts.effort if opts else None, list(st.effort_ladder)])
        if u.contest is not None and not isinstance(u.contest.slots, int):
            for s in u.contest.slots:
                prompts.append(s.prompt_variant)
                models.append(_model_of(spec, s.executor or st.executor, s.model or st.model))
        if u.map is not None:
            models += [_model_of(spec, st.executor, m) for m in u.map.models]
    if u.council is not None:
        c = u.council
        prompts += [text(c.question), [m.stance for m in c.members], c.chair.prompt if c.chair else None]
        models += [_model_of(spec, m.executor, m.model) for m in c.members]
        if c.chair is not None:
            models.append(_model_of(spec, c.chair.executor, c.chair.model))
    if u.switch is not None:
        for arm, units in sorted(u.switch.arm_overrides.items()):
            for target, values in sorted(units.items()):
                mine = {k: v for k, v in values.items() if k in ("model", "effort", "effort_ladder")}
                if mine:
                    st_of = spec.units[target].step if target in spec.units else None
                    named = _model_of(spec, st_of.executor if st_of else None, mine.get("model"))
                    models.append([arm, target, mine, named[2]])
    out = {f"prompt of {within}{unit}": _sha(prompts)} if prompts else {}
    if models:
        out[f"model of {within}{unit}"] = _sha(models)
    return out


def _within(spec: WorkflowSpec, prefix: str = "", seen: frozenset[str] = frozenset()
            ) -> list[tuple[str, WorkflowSpec | None]]:
    """The workflow and each sub-workflow child it runs, by the path of units that reaches it; None for one that
    cannot be read."""
    from tempergraph.model import subworkflow

    found: list[tuple[str, WorkflowSpec | None]] = [(prefix, spec)]
    for name, u in spec.units.items():
        if u.subworkflow is None or u.subworkflow.workflow in seen:
            continue
        child = subworkflow.read_child(u.subworkflow.workflow)
        if isinstance(child, subworkflow.Child):
            found += _within(child.spec, f"{prefix}{name}/", seen | {u.subworkflow.workflow})
        else:
            found.append((f"{prefix}{name}/", None))
    return found


def _subjects(spec: WorkflowSpec, kind: str, planned: Sequence[Mapping[str, Any]], executor: str | None
              ) -> dict[str, str]:
    """The digest of each thing the planned trials measure, by the name a refusal gives it: the case, the prompt,
    the model and the judge. Never a check, a tool list, a script or an executor version (LVM-B11). `executor`
    is the run's, which the sessions of a `judge` run run on."""
    from tempergraph.improve import calibration
    from tempergraph.package import installed
    from tempergraph.package.held import registered_root

    out: dict[str, str] = {}
    units: list[str] = []
    gates: list[tuple[str, str | None]] = []
    if kind == "step":
        folders = {(c.unit, c.case_id): c.folder for c in step_cases(spec)[0]}
        for p in planned:
            folder = folders.get((p["subject"], p["case"]))
            out[f"case {p['subject']}/{p['case']}"] = calibration.tree_digest(folder) if folder else ""
        units = list(dict.fromkeys(str(p["subject"]) for p in planned))
    elif kind == "workflow":
        live = {e["case"].case_id for e in workflow_cases(spec)}
        try:
            doc = json.loads(((spec.package_root or Path()) / "evals" / "cases.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            doc = []
        raw = {str(r.get("case_id") or r.get("id") or ""): r
               for r in (doc.get("cases") if isinstance(doc, dict) else doc) or [] if isinstance(r, dict)}
        for p in planned:
            out[f"case {p['case']}"] = _sha(raw.get(p["case"])) if p["case"] in live else ""
    else:
        gates =list(dict.fromkeys((str(p["subject"]), p.get("level")) for p in planned))
        root = registered_root(spec) or Path(".")
        for p in planned:
            folder = calibration.calibration_dir(root, str(p["subject"])) / str(p["case"])
            out[f"case {p['subject']}/{p['case']}"] = calibration.tree_digest(folder)
    measured: list[tuple[str, WorkflowSpec | None]] = [("", spec)]
    if kind == "workflow":  # the units of each sub-workflow child are units of the run
        measured = _within(spec)
    for within, sub in measured:
        if sub is None:
            out[f"sub-workflow {within.rstrip('/')}"] = ""
            continue
        for name in sub.units if kind == "workflow" else units:
            out.update(_unit_subjects(sub, name, within))
        judged = [] if kind == "judge" else calibration.judged_gates(sub)
        for gate in judged if kind == "workflow" else [g for g in units if g in judged]:
            for level in [None, *calibration.levels(sub, gate)[1:]]:
                out.update(_judge_subject(sub, gate, level, within))
    for gate, level in gates:
        out.update(_judge_subject(spec, gate, level, executor=executor))
    files = installed.digest(registered_root(spec))  # CWS-B1: what each case's workspace holds; None where none is declared
    if files:
        out["installed files"] = files
    return out


# -- the run -------------------------------------------------------------------------------------------------

def run(spec: WorkflowSpec, kind: str, root: Path, *, registry: Any = None, repo: Path | None = None,
        executor: Any = None, role: str | None = None, trials: int | None = None, cap_usd: float | None = None,
        judge_state: Callable[[str], str] | None = None, settings: Callable[..., Any] | None = None,
        write: bool = True, unit: str | None = None, progress: Callable[[str], None] | None = None
        ) -> dict[str, Any]:
    """`evals run`: the suites of one kind, recorded. A cap reached keeps the record `partial` (EVS-B6). `unit`
    runs one unit's step cases, and the record names it (EVS-B34 to EVS-B37). A live run records what it planned
    before its first trial and each result as its trial ends (LVM-B1); `progress` gets a line for each (LVM-B13)."""
    from tempergraph.improve import measurements

    if kind not in KINDS:
        raise SuiteRefused(f"unknown suite kind {kind!r} ({', '.join(KINDS)})")
    if role is not None and role not in ROLES:
        raise SuiteRefused(f"unknown role {role!r} ({', '.join(ROLES)})")
    if unit is not None and kind != "step":
        raise SuiteRefused(f"a unit is selected for a `step` suite only, not `{kind}`")
    refuse_live(kind, executor)
    run_id = uuid.uuid4().hex[:12]
    cap = DEFAULT_CAP_USD if cap_usd is None else float(cap_usd)
    selected = {} if unit is None else {"selected_unit": unit}
    if kind == "check":
        rows = [r for r in run_checks(spec, run_id) if role in (None, r["role"])]
        for r in rows:
            r.update(partial=False, workflow=spec.name)
            if write:
                append_jsonl(results_path(root), r)
        return _document(spec, run_id, kind, False, 0.0, cap, rows, [], selected)
    if kind == "workflow" and repo is None:
        raise SuiteRefused("a workflow suite needs the repository its cases are based on")
    planned, cases, invalid = _plan(spec, kind, executor, role, unit, trials)
    record = None if not write else measurements.start_run(root, run_id, {
        "workflow": spec.name, "kind": kind, "role": role, "unit": unit, "trials": trials,
        "executor": getattr(executor, "name", None), "cap_usd": cap, "planned": planned,
        "subjects": _subjects(spec, kind, planned, getattr(executor, "name", None))})
    try:
        return _execute(spec, kind, root, run_id, record, planned, cases, invalid, [], cap=cap, selected=selected,
                        registry=registry, repo=repo, executor=executor, judge_state=judge_state, settings=settings,
                        progress=progress, continued=False)
    finally:
        if record is not None:
            record.release()


def continue_run(spec: WorkflowSpec, root: Path, run_id: str, *, registry: Any = None, repo: Path | None = None,
                 executor: Any = None, cap_usd: float | None = None, judge_state: Callable[[str], str] | None = None,
                 settings: Callable[..., Any] | None = None, progress: Callable[[str], None] | None = None
                 ) -> dict[str, Any]:
    """`evals run --continue`: the planned trials of a run that have no result, under its id and with what it spent
    counted against the cap (LVM-B9 to LVM-B12)."""
    from tempergraph.improve import measurements

    record = _recorded(spec, root, run_id)
    doc = record.doc
    kind = str(doc["kind"])
    refuse_live(kind, executor)
    if not record.acquire():
        raise SuiteRefused(f"run {run_id} is running")
    try:
        planned = list(doc["planned"])
        prior = [r for r in read_results(root) if r.get("run_id") == run_id]
        if not measurements.finished_trials(kind, planned, prior, record.sessions())[1]:
            raise SuiteRefused(f"run {run_id} has nothing left to run")
        now = _subjects(spec, kind, planned, getattr(executor, "name", None))
        changed = [name for name, digest in doc["subjects"].items() if now.get(name) != digest]
        if changed:
            raise SuiteRefused(f"run {run_id} is not continued: changed since it started: {', '.join(changed)}")
        _, cases, invalid = _plan(spec, kind, executor, doc.get("role"), doc.get("unit"), doc.get("trials"))
        selected = {} if doc.get("unit") is None else {"selected_unit": doc["unit"]}
        cap = float(doc["cap_usd"] if cap_usd is None else cap_usd)
        return _execute(spec, kind, root, run_id, record, planned, cases, invalid, prior, cap=cap, selected=selected,
                        registry=registry, repo=repo, executor=executor, judge_state=judge_state, settings=settings,
                        progress=progress, continued=True)
    finally:
        record.release()


def _recorded(spec: WorkflowSpec, root: Path, run_id: str) -> Any:
    from tempergraph.improve import measurements

    record = measurements.load_run(root, run_id)
    if record is None or record.doc.get("workflow") != spec.name:
        raise SuiteRefused(f"no suite run {run_id!r} of {spec.name}")
    return record


def run_executor(spec: WorkflowSpec, root: Path, run_id: str) -> str | None:
    """The executor a recorded run was started on, which its continuation runs on too."""
    return _recorded(spec, root, run_id).doc.get("executor")


def _document(spec: WorkflowSpec, run_id: str, kind: str, partial: bool, spent: float, cap: float,
              rows: list[dict[str, Any]], invalid: list[dict[str, str]], selected: Mapping[str, str]
              ) -> dict[str, Any]:
    return {"schema_version": 1, "run_id": run_id, "workflow": spec.name, "kind": kind, "partial": partial,
            "cost_usd": round(spent, 6), "cap_usd": cap, "results": rows, "invalid": invalid, **selected}


def _execute(spec: WorkflowSpec, kind: str, root: Path, run_id: str, record: Any, planned: list[dict[str, Any]],
             cases: Mapping[Any, Any], invalid: list[dict[str, str]], prior: list[dict[str, Any]], *, cap: float,
             selected: Mapping[str, str], registry: Any, repo: Path | None, executor: Any,
             judge_state: Callable[[str], str] | None, settings: Callable[..., Any] | None,
             progress: Callable[[str], None] | None, continued: bool) -> dict[str, Any]:
    """The planned trials that have no result, each recorded as it ends, until the cap. `prior` are the rows the run
    already holds; its spend counts against the cap."""
    from tempergraph.improve import calibration, measurements

    state_of = judge_state or calibration.state_name_for(spec, root)
    rows = list(prior)
    spent = record.spent() if record is not None else 0.0
    had_sessions = record.sessions() if record is not None else []
    finished = len(measurements.finished_trials(kind, planned, prior, had_sessions)[0])
    partial = False

    def take(row: dict[str, Any]) -> None:
        # `partial` on the recorded row: the cap was reached with a planned trial left (EVS-B6)
        row.update(partial=spent >= cap and finished < len(planned), workflow=spec.name, **selected)
        rows.append(row)
        if record is not None or continued:
            append_jsonl(results_path(root), row)

    if kind != "judge":
        done = {measurements.row_key(kind, r) for r in prior}
        for p in planned:
            if p["key"] in done:
                continue
            if spent >= cap:
                partial = True
                break
            spend = None if record is None else functools.partial(record.spend, p["key"])
            hooks = TrialHooks(None if record is None else root, spend)
            if kind == "step":
                row = run_step_trial(spec, cases[(p["subject"], p["case"])], registry, p["trial"], run_id,
                                     judge_state=state_of, settings=settings, hooks=hooks)
            else:
                assert repo is not None
                row = run_workflow_trial(spec, cases[p["case"]], repo, registry, p["trial"], run_id,
                                         judge_state=state_of, settings=settings,
                                         token=uuid.uuid4().hex[:12] if continued else None, hooks=hooks)
            cost = float(row.get("cost_usd") or 0.0)
            if spend is not None and cost - hooks.spent > 1e-9:  # a cost no session end told of
                spend(cost - hooks.spent)
            cost = max(cost, hooks.spent)  # LVM-B14: every session the trial started
            row["cost_usd"] = round(cost, 6)
            spent += cost
            finished += 1
            take(row)
            if progress is not None:
                progress(f"{kind} {p['subject']} {p['case']} trial {p['trial']}: {finished} of {len(planned)}, "
                         f"{row['status']}, ${spent:.2f} so far")
    else:
        sessions = record.sessions() if record is not None else []
        whole = {(r.get("subject"), r.get("case")) for r in prior}

        def paid(entry: dict[str, Any]) -> None:
            nonlocal spent, finished
            spent += float(entry["cost_usd"])
            finished += 1
            if record is not None:
                key = f"{entry['gate']}@{entry['level'] or ''}/{entry['case']}/{entry['variant']}/{entry['repeat']}"
                record.spend(key, float(entry["cost_usd"]))
                record.session(entry)

        for index, (gate, level) in enumerate(dict.fromkeys((p["subject"], p["level"]) for p in planned)):
            if (gate, level or "judge") in whole:
                continue
            only = {(p["case"], p["variant"], p["repeat"]) for p in planned
                    if (p["subject"], p["level"]) == (gate, level)}
            had = {(s["case"], s["variant"], s["repeat"]): s for s in sessions
                   if (s["gate"], s["level"]) == (gate, level)}
            if spent >= cap and only - set(had):
                partial = True
                continue
            keeper = None if record is None else measurements.JudgeKeeper(root, "score", spec.name,
                                                                          f"{run_id}-{index}")
            try:
                rec = calibration.score(spec, gate, executor, cap_usd=cap - spent, level=level, only=only, done=had,
                                        on_session=paid, progress=progress, before=(finished, len(planned), spent),
                                        keeper=keeper)
            except calibration.CalibrationError as exc:
                invalid.append({"unit": gate, "case": level or "", "reason": str(exc)[:120]})
                continue
            if rec["partial"]:  # the row is appended when the gate and level are whole
                partial = True
                continue
            name = calibration.state(spec, gate, level=level).state
            take(_row(run_id, "judge", gate, level or "judge", "regression", 1,
                      "passed" if name in ("accepted", "provisional") else "failed", "gold",
                      score_id=rec["score_id"], state=name, cost_usd=rec["usage"]["cost_usd"]))
    for r in rows:
        r["partial"] = partial
    return _document(spec, run_id, kind, partial, spent, cap, rows, invalid, selected)


# -- reading, grading by a person, figures (EVS-B17, EVS-B18) --------------------------------------------------------

def read_results(root: Path) -> list[dict[str, Any]]:
    try:
        lines = results_path(root).read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    rows: list[dict[str, Any]] = []
    grades: dict[str, dict[str, Any]] = {}
    for ln in lines:
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        if isinstance(r, dict) and r.get("record") == "grade":
            grades[str(r.get("result_id"))] = r
        elif isinstance(r, dict):
            rows.append(r)
    for r in rows:
        g = grades.get(str(r.get("result_id")))
        if g and r.get("status") == "needs_person":
            r.update(status="passed" if g.get("passed") else "failed", graded_by="person", graded_at=g.get("at"))
    return rows


def person_grade(root: Path, result_id: str, passed: bool, reason: str, by: str) -> dict[str, Any]:
    """`evals grade`: a person's grade for a `needs_person` trial. No model call. The answer names the folder of the
    trial's material; a trial whose material is gone takes no grade (LVM-B18, LVM-B19)."""
    from tempergraph.improve import measurements

    row = next((r for r in read_results(root) if r.get("result_id") == result_id), None)
    if row is None:
        raise SuiteRefused(f"no eval result {result_id!r}")
    if row.get("status") != "needs_person":
        raise SuiteRefused(f"result {result_id} is {row.get('status')}, graded by {row.get('graded_by')}: "
                           "only a `needs_person` trial takes a person's grade")
    folder = measurements.material_of(root, result_id)
    if folder is None:
        raise SuiteRefused(f"result {result_id}: what the trial kept is gone, so there is nothing to grade it by")
    if not reason.strip():
        raise SuiteRefused("a grade needs a reason")
    rec = {"schema_version": 1, "record": "grade", "result_id": result_id, "passed": bool(passed),
           "reason": reason.strip()[:400], "by": by, "at": now_iso()}
    append_jsonl(results_path(root), rec)
    return {**rec, "material": str(folder)}


def figures(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """The figures of one suite run. A `needs_person`, `paused` or `invalid` trial counts in no rate."""
    counted = [r for r in rows if r.get("status") in ("passed", "failed")]
    passing = [r for r in counted if r["status"] == "passed"]
    by_case: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for r in rows:
        by_case[str(r.get("case"))].append(r)
    full = [c for c, rs in by_case.items() if all(r.get("status") in ("passed", "failed") for r in rs)]
    all_pass = [c for c in full if all(r["status"] == "passed" for r in by_case[c])]
    cost = sum(float(r.get("cost_usd") or 0.0) for r in rows)
    attempts = [int(r["attempts"]) for r in passing if r.get("attempts")]
    n = len(counted)
    return {"trials": len(rows), "counted": n, "cases": len(by_case),
            "pass_at_1": round(len(passing) / n, 4) if n else None,
            "pass_hat_k": round(len(all_pass) / len(full), 4) if full else None,
            "first_attempt_pass": round(sum(1 for r in counted if r.get("first_attempt")) / n, 4)
            if n and any("first_attempt" in r for r in counted) else None,
            "mean_attempts": round(sum(attempts) / len(attempts), 4) if attempts else None,
            "cost_per_pass": round(cost / len(passing), 6) if passing and cost else None,
            "needs_person": sum(1 for r in rows if r.get("status") == "needs_person")}


def suite_status(role: str, rows: Sequence[Mapping[str, Any]]) -> str:
    """A regression suite fails on one failing case and is `incomplete` while a trial waits on a person or a
    pause (EVS-AC4); a capability suite is tracked as a rate and never fails."""
    if role == "capability":
        return "tracked"
    if any(r.get("status") in ("failed", "invalid") for r in rows):
        return "failed"
    if any(r.get("status") in ("needs_person", "paused", "infra_failed") for r in rows) \
            or any(r.get("partial") for r in rows):
        return "incomplete"
    return "passed" if rows else "empty"


def _corrected(spec: WorkflowSpec, gate: str, raw: float | None) -> dict[str, Any]:
    """A judge-graded pass rate with the judge's state and, where it allows, the corrected estimate."""
    from tempergraph.improve import calibration

    try:
        return calibration.corrected(raw, calibration.state(spec, gate))
    except (calibration.CalibrationError, OSError, ValueError):
        return {"raw": raw, "label": "uncorrected (unscored)", "state": "unscored"}


def report(spec: WorkflowSpec, root: Path) -> dict[str, Any]:
    """`evals report`: the latest run of each suite, the graduation list, stale and `needs_person` results,
    and cases that never passed. A suite its latest run did not finish reads `running` or `interrupted`
    (LVM-B5 to LVM-B8). No model call."""
    from tempergraph.improve import measurements

    records = {r.run_id: r for r in measurements.recorded_runs(root, spec.name)}
    live = {run_id for run_id, r in records.items() if r.running()}  # before the rows: a run may end meanwhile
    rows = [r for r in read_results(root) if r.get("workflow") == spec.name]
    suites: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        if r.get("kind") != "bench":  # a bench row is a cell of a comparison, read by `evals bench report`
            suites[(str(r.get("kind")), str(r.get("subject")), str(r.get("role")))].append(r)
    plans: dict[tuple[str, str, str], dict[str, list[dict[str, Any]]]] = defaultdict(dict)  # suite -> run -> trials
    for run_id, record in records.items():
        for p in record.doc.get("planned") or []:
            key = (str(record.doc["kind"]), str(p["subject"]), str(p["role"]))
            plans[key].setdefault(run_id, []).append(p)
            suites.setdefault(key, [])

    def started(run_id: str) -> tuple[bool, int]:
        """Runs with no `run.json` come first, in the order of their rows; a continuation does not move a run."""
        record = records.get(run_id)
        return (record is not None, int(record.doc.get("started_ns") or 0) if record is not None else 0)

    def runs_of(found: Sequence[Mapping[str, Any]], planned_in: Mapping[str, Any]) -> list[str]:
        return sorted(dict.fromkeys([*(str(r.get("run_id")) for r in found), *planned_in]), key=started)
    current: dict[str, Callable[[str], str]] = {"step": lambda s: step_binding(spec, s) if s in spec.units else "",
                                               "workflow": lambda s: workflow_binding(spec)}
    out = []
    graduation: list[dict[str, str]] = []
    never: list[dict[str, Any]] = []
    for (kind, subject, role), rs in sorted(suites.items()):
        planned_in = plans.get((kind, subject, role), {})
        latest_id = runs_of(rs, planned_in)[-1]
        latest = [r for r in rs if r.get("run_id") == latest_id]
        now = current[kind](subject) if kind in current else None
        stale = now is not None and any(r.get("binding") != now for r in latest)
        fig = figures(latest)
        if kind == "step" and any(r.get("graded_by") == "judge" for r in latest):  # EVS-B15
            fig["judge_graded"] = _corrected(spec, subject, fig["pass_at_1"])
        unfinished: dict[str, Any] = {}
        if latest_id in planned_in:  # finished is read from what was planned, never from a row's `partial`
            record = records[latest_id]
            mine = planned_in[latest_id]
            done, lacking = measurements.finished_trials(kind, mine, latest,
                                                         record.sessions() if kind == "judge" else [])
            if lacking:
                unfinished = {"finished": len(done), "planned": len(mine), "cost_usd": round(record.spent(), 6),
                              "partial": True, **({"stale": True} if stale else {})}
        if unfinished:
            status = "running" if latest_id in live else "interrupted"
        elif stale:
            status = "stale"
        else:
            status = suite_status(role, [{**r, "partial": False} for r in latest] if latest_id in planned_in
                                  else latest)
        out.append({"kind": kind, "subject": subject, "role": role, "run_id": latest_id, "status": status,
                    "figures": fig, **unfinished,
                    "cases": [{"case": r.get("case"), "trial": r.get("trial"), "status": r.get("status"),
                               "graded_by": r.get("graded_by"), "result_id": r.get("result_id")} for r in latest]})
        by_case: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for r in rs:
            by_case[str(r.get("case"))].append(r)
        for case, crs in sorted(by_case.items()):
            counted = [r for r in crs if r.get("status") in ("passed", "failed")]
            if len(counted) >= NEVER_PASSED_MIN and not any(r["status"] == "passed" for r in counted):
                never.append({"kind": kind, "subject": subject, "case": case, "trials": len(counted),
                              "advice": "check the case first"})
            if role == "capability":
                on_now = [r for r in crs if now is None or r.get("binding") == now]
                last = [run_id for run_id in runs_of(on_now, {})
                        if _recorded_run(kind, case, [r for r in crs if r.get("run_id") == run_id],
                                         planned_in.get(run_id, []))][-GRADUATE_RUNS:]
                if len(last) == GRADUATE_RUNS and all(
                        all(r.get("status") == "passed" for r in on_now if r.get("run_id") == rid) for rid in last):
                    graduation.append({"kind": kind, "subject": subject, "case": case})
    waiting: list[dict[str, Any]] = []
    for r in rows:
        if r.get("status") != "needs_person":
            continue
        folder = measurements.material_of(root, str(r.get("result_id")))  # LVM-B18, LVM-B19
        waiting.append({"result_id": r.get("result_id"), "kind": r.get("kind"), "subject": r.get("subject"),
                        "case": r.get("case"), **({"gone": True} if folder is None else {
                            "material": str(folder), "command": f"tempergraph evals grade {r.get('result_id')} "
                                                                "--pass|--fail --reason <text>"})})
    return {"schema_version": 1, "workflow": spec.name, "suites": out, "graduation": graduation,
            "needs_person": waiting, "never_passed": never}


def _recorded_run(kind: str, case: str, rows: Sequence[Mapping[str, Any]],
                  planned: Sequence[Mapping[str, Any]]) -> bool:
    """Whether a run is one of a case's recorded runs for graduation (EVS-B8): a trial of the case did not pass,
    which ends its streak, or every trial the run planned for the case has a result. A `judge` row is whole."""
    if kind == "judge" or any(r.get("status") != "passed" for r in rows):
        return True
    return len(rows) >= sum(1 for p in planned if p["case"] == case)


def green_model_free(spec: WorkflowSpec) -> list[str]:
    """EVS-B7: the failing cases of the model-free regression suites, for a stamp. A check with no fixture
    has no case to fail; validation warns about it (EVS-B1)."""
    return [f"{r['subject']} {r['case']}: expected {r.get('expected')}, got {'/'.join(r.get('results') or [])}"
            for r in run_checks(spec, "stamp") if r["status"] == "failed"]
