"""Bench suites: a package's workflow cases under named setups, `k` times each (EVS-B19, EVS-B20).

A suite is `evals/suites/<name>.json` in the package: `cases` (ids of the reviewed workflow cases of EVS-B12),
`setups` (a `name` and any of a `profile`, a `settings` map, an `executor`, a `model` and an `effort`) and `k`.
One case under one setup once is a cell. The suite and its check are data and rules only: they name no workflow.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import re
import statistics
import time
import uuid
from collections.abc import Callable, Collection, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from tempergraph.contracts import WorkflowSpec

SUITE_NAME = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
SETUP_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$")
SHORTHAND = {"executor": "steps.executor", "model": "steps.model", "effort": "steps.effort"}
FIXED_KEYS = frozenset({"run.workspace", "run.worktree.base"})  # every cell runs in its own worktree at the case's base
SETUP_FIELDS = frozenset({"name", "profile", "settings", *SHORTHAND})


class BenchRefused(Exception):
    """Refused before any spend (exit 2)."""


@dataclass(frozen=True, kw_only=True)
class Setup:
    name: str
    profile: str | None = None
    flags: Mapping[str, Any] = field(default_factory=dict)  # setting key -> value, `--set` spelling

    def digest(self, profile_values: Mapping[str, Any] | None = None) -> str:
        doc = {"profile": self.profile, "profile_values": dict(profile_values or {}), "flags": dict(self.flags)}
        return hashlib.sha256(json.dumps(doc, sort_keys=True, default=str).encode()).hexdigest()[:16]


@dataclass(frozen=True, kw_only=True)
class Suite:
    name: str
    cases: tuple[str, ...]
    setups: tuple[Setup, ...]
    k: int = 1

    def cells(self) -> list[dict[str, Any]]:
        """Case by case, then repetition, then setup: a cap that stops a run leaves whole pairs behind it."""
        return [{"case": c, "repetition": t, "setup": s.name} for c in self.cases for t in range(1, self.k + 1)
                for s in self.setups]


def suite_path(spec: WorkflowSpec, name: str) -> Path:
    if not SUITE_NAME.match(name):
        raise BenchRefused(f"{name!r} is not a suite name (lower case letters, digits, `-` and `_`)")
    if spec.package_root is None:
        raise BenchRefused(f"{spec.name} has no package folder to hold evals/suites/")
    return spec.package_root / "evals" / "suites" / f"{name}.json"


def _problem(code: str, where: str, message: str, *, cell: bool = False) -> dict[str, Any]:
    return {"code": code, "where": where, "message": message, **({"cell": True} if cell else {})}


def read_suite(spec: WorkflowSpec, name: str) -> tuple[Suite | None, list[dict[str, Any]]]:
    """The suite file's shape (EVS-B19); what it names is checked by `check`."""
    path = suite_path(spec, name)
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except OSError:
        return None, [_problem("no_suite", name, f"no suite file evals/suites/{name}.json in the package")]
    except ValueError:
        return None, [_problem("not_json", name, f"evals/suites/{name}.json is not JSON")]
    if not isinstance(doc, dict):
        return None, [_problem("not_json", name, "the suite is not a JSON object")]
    out: list[dict[str, Any]] = []
    raw_cases = doc.get("cases")
    if not isinstance(raw_cases, list) or not all(isinstance(c, str) and c for c in raw_cases):
        out.append(_problem("no_case", "cases", "`cases` is a list of case ids"))
        raw_cases = []
    if not raw_cases:
        out.append(_problem("no_case", "cases", "the suite names no case"))
    for c in sorted({c for c in raw_cases if raw_cases.count(c) > 1}):
        out.append(_problem("repeated_case", f"case {c}", f"case {c!r} is listed twice"))
    k = doc.get("k", 1)
    if isinstance(k, bool) or not isinstance(k, int) or not 1 <= k <= 20:
        out.append(_problem("bad_k", "k", "`k` is a whole number from 1 to 20"))
        k = 1
    raw_setups = doc.get("setups")
    setups: list[Setup] = []
    if not isinstance(raw_setups, list) or not raw_setups:
        out.append(_problem("no_setup", "setups", "`setups` is a list of at least one setup"))
        raw_setups = []
    for i, s in enumerate(raw_setups):
        where = f"setups[{i}]"
        if not isinstance(s, dict) or not isinstance(s.get("name"), str) or not SETUP_NAME.match(s["name"]):
            out.append(_problem("bad_setup", where, "a setup is an object whose `name` is letters, digits, `.`, "
                                                    "`-` or `_`, at most 32"))
            continue
        where = f"setup {s['name']}"
        extra = sorted(set(s) - SETUP_FIELDS)
        if extra:
            out.append(_problem("bad_setup", where, f"unknown field {extra[0]!r} (name, profile, settings, "
                                                    "executor, model, effort)"))
        given = s.get("settings") or {}
        if not isinstance(given, dict):
            out.append(_problem("bad_setup", where, "`settings` is a map of setting keys to values"))
            given = {}
        flags = {str(key): v for key, v in given.items()}
        for short, key in SHORTHAND.items():
            if short in s:
                if key in flags:
                    out.append(_problem("bad_setup", where, f"`{short}` and `settings.{key}` both set {key}"))
                flags[key] = s[short]
        profile = s.get("profile")
        if profile is not None and not isinstance(profile, str):
            out.append(_problem("bad_setup", where, "`profile` is a profile name"))
            profile = None
        setups.append(Setup(name=s["name"], profile=profile, flags=flags))
    names = [s.name for s in setups]
    for n in sorted({n for n in names if names.count(n) > 1}):
        out.append(_problem("repeated_setup", f"setup {n}", f"setup name {n!r} is given twice"))
    suite = Suite(name=name, cases=tuple(dict.fromkeys(raw_cases)), setups=tuple(setups), k=int(k))
    return suite, out


def _base_held(repo: Path, base: str) -> bool:
    from tempergraph import git as gitmod

    try:
        gitmod.git(["rev-parse", "--verify", "-q", f"{base}^{{commit}}"], repo)
    except gitmod.GitError:
        return False
    return True


def _setup_problems(spec: WorkflowSpec, s: Setup, files: Any,
                    executors: Collection[str] | None) -> list[dict[str, Any]]:
    from tempergraph import settings as rst

    where = f"setup {s.name}"
    out: list[dict[str, Any]] = []
    layers: dict[str, dict[str, dict[str, Any]]] = {"flag": {}, "profile": {}}
    for key, value in s.flags.items():
        if key in FIXED_KEYS or key.startswith("run.worktree."):
            out.append(_problem("fixed_by_bench", where, f"{key}: every cell runs in its own worktree at its "
                                                         "case's base, so a setup cannot set it"))
            continue
        layers["flag"][key] = {"value": value, "ref": key}
    if s.profile is not None:
        found = rst.find_profile(spec, s.profile, files)
        if found is None:
            out.append(_problem("unknown_profile", where, f"no profile {s.profile!r} in a settings file or the "
                                                          "workflow"))
        else:
            layers["profile"] = {str(key): {"value": v, "ref": f"profile {s.profile}: {key}"}
                                 for key, v in found[0].items()}
    for f in rst.validate_layers(spec, layers):
        out.append(_problem(f.code, where, f.message))
    name = s.flags.get("steps.executor")
    if executors is not None and isinstance(name, str) and name not in executors:
        out.append(_problem("unknown_executor", where, f"no executor {name!r} is registered "
                                                       f"({', '.join(sorted(executors)) or 'none'})"))
    return out


def profile_values(spec: WorkflowSpec, s: Setup, files: Any) -> Mapping[str, Any] | None:
    from tempergraph import settings as rst

    found = rst.find_profile(spec, s.profile, files) if s.profile else None
    return found[0] if found else None


def check(spec: WorkflowSpec, name: str, repo: Path, *, files: Any = None,
          executors: Collection[str] | None = None) -> dict[str, Any]:
    return _checked(spec, name, repo, files=files, executors=executors)[1]


def _checked(spec: WorkflowSpec, name: str, repo: Path, *, files: Any = None,
             executors: Collection[str] | None = None) -> tuple[Suite | None, dict[str, Any]]:
    """`evals suite check` (EVS-B20): every fault of the suite, named, and its cells; no model call.

    A case whose base commit the repository does not hold is a fault of the suite here and an invalid cell to a
    bench run, which runs the rest (EVS-B12)."""
    from tempergraph import settings as rst
    from tempergraph.improve.suites import workflow_cases

    files = files if files is not None else rst.ConfigFiles()
    suite, problems = read_suite(spec, name)
    cells: list[dict[str, Any]] = []
    if suite is not None:
        known = {e["case"].case_id: e for e in workflow_cases(spec)}
        missing_base: set[str] = set()
        for c in suite.cases:
            if c not in known:
                problems.append(_problem("unknown_case", f"case {c}", f"no reviewed workflow case {c!r} in "
                                                                       "evals/cases.json"))
            elif not _base_held(repo, known[c]["case"].base):
                missing_base.add(c)
                problems.append(_problem("base_missing", f"case {c}", f"the repository holds no base commit "
                                                                       f"{known[c]['case'].base!r}", cell=True))
        for s in suite.setups:
            problems += _setup_problems(spec, s, files, executors)
        cells = [{**cell, "valid": cell["case"] in known and cell["case"] not in missing_base}
                 for cell in suite.cells()]
    return suite, {"schema_version": 1, "workflow": spec.name, "suite": name,
                   "cases": list(suite.cases) if suite else [],
                   "setups": [s.name for s in suite.setups] if suite else [],
                   "k": suite.k if suite else None, "cells": cells, "problems": problems, "valid": not problems}


# -- running (EVS-B21 to EVS-B26) ------------------------------------------------------------------------------

UNCOUNTED = ("paused", "infra_failed", "not_run", "invalid", "needs_person")  # listed apart, in no rate


def recorded_costs(root: Path, workflow: str) -> list[float]:
    """The cost of each ended run of the workflow under the state root; a paused or live run is left out."""
    from tempergraph.improve.trials import _records, run_cost
    from tempergraph.store.logs import threads

    out = []
    for t in threads(root):
        if t.workflow == workflow and t.finished:
            out.append(run_cost(_records(root, workflow, t.task_id)))
    return out


def _median(xs: list[float]) -> float | None:
    return round(float(statistics.median(xs)), 6) if xs else None


def _cell_key(r: Mapping[str, Any]) -> tuple[str, str, str, int]:
    return (str(r.get("setup")), str(r.get("setup_digest")), str(r.get("case")), int(r.get("trial") or 0))


def _with_setup(s: Setup) -> Callable[[Any], Any]:
    """The setup's settings as a person's `--set` and `--profile` give them (RST-B8)."""
    def apply(rs: Any) -> Any:
        return dataclasses.replace(rs, flags={**dict(rs.flags), **dict(s.flags)},
                                   profiles=(s.profile,) if s.profile else rs.profiles)
    return apply


def run(spec: WorkflowSpec, name: str, root: Path, repo: Path, registry: Any, *, cap_usd: float | None = None,
        again: bool = False, check_only: bool = False, files: Any = None,
        judge_state: Callable[[str], str] | None = None) -> dict[str, Any]:
    """`evals bench run` (EVS-B21 to EVS-B26). `check_only` starts nothing (EVS-B23)."""
    from tempergraph import settings as rst
    from tempergraph.docs import append_jsonl
    from tempergraph.improve import calibration
    from tempergraph.improve import suites as evs

    files = files if files is not None else rst.ConfigFiles()
    suite, doc = _checked(spec, name, repo, files=files, executors=registry.available())
    blocking = [p for p in doc["problems"] if not p.get("cell")]
    if suite is None or blocking:
        raise BenchRefused("; ".join(f"{p['where']}: {p['message']}" for p in blocking or doc["problems"]))
    from tempergraph.executors.registry import UnknownExecutor

    for s in suite.setups:  # EVS-B13: no live session from the test suite
        try:
            ex = registry.get(str(s.flags.get("steps.executor") or spec.default_executor))
        except UnknownExecutor as exc:
            raise BenchRefused(f"setup {s.name}: {exc}") from exc
        evs.refuse_live("workflow", ex)
    entries = {e["case"].case_id: e for e in evs.workflow_cases(spec)}
    setups = {s.name: s for s in suite.setups}
    digests = {s.name: s.digest(profile_values(spec, s, files)) for s in suite.setups}
    done = {_cell_key(r) for r in evs.read_results(root) if r.get("kind") == "bench"
            and r.get("workflow") == spec.name and r.get("suite") == name
            and r.get("status") not in ("not_run", "invalid")}
    cap = evs.DEFAULT_CAP_USD if cap_usd is None else float(cap_usd)
    costs = recorded_costs(root, spec.name)
    cells = []
    for c in doc["cells"]:
        key = (c["setup"], digests[c["setup"]], c["case"], c["repetition"])
        state = "invalid" if not c["valid"] else "has_row" if key in done and not again else "to_run"
        cells.append({"case": c["case"], "setup": c["setup"], "repetition": c["repetition"], "state": state})
    per = _median(costs)
    todo = sum(1 for c in cells if c["state"] == "to_run")
    out: dict[str, Any] = {"schema_version": 1, "workflow": spec.name, "suite": name, "cap_usd": cap,
                           "estimate": {"per_cell": per, "cells": todo, "from_runs": len(costs),
                                        "total": round(per * todo, 6) if per is not None else None},
                           "cells": cells}
    if check_only:
        return out
    run_id = uuid.uuid4().hex[:12]
    state_of = judge_state or calibration.state_name_for(spec, root)
    spent, stopped = 0.0, False
    rows: list[dict[str, Any]] = []
    index = {s.name: i for i, s in enumerate(suite.setups)}
    for c in cells:
        if c["state"] == "has_row":
            continue
        s = setups[c["setup"]]
        tag = {"suite": name, "setup": s.name, "setup_digest": digests[s.name], "cap_usd": cap,
               "workflow": spec.name}
        per = _median(costs)
        if c["state"] == "to_run" and (stopped or spent >= cap or (per is not None and spent + per > cap)):
            stopped = True  # EVS-B24: no further cell starts
            row = evs._row(run_id, "bench", spec.name, c["case"], entries[c["case"]]["role"], c["repetition"],
                           "not_run", "code", reason="cap", cost_usd=0.0, **tag)
        else:
            t0 = time.monotonic()
            row = evs.run_workflow_trial(spec, entries[c["case"]], repo, registry, c["repetition"], run_id,
                                         judge_state=state_of, settings=_with_setup(s),
                                         arm=f"s{index[s.name]}r{c['repetition']}", hooks=evs.TrialHooks(root))
            row.update(kind="bench", wall_s=round(time.monotonic() - t0, 3), **tag)
            if "task" in row:
                row["thread"] = f"{spec.name}/{row['task']}"
            if row.get("exit_code") == 5 and row.get("exit_reason") == "infra":  # EVS-B26: not a verdict on the work
                row.update(status="infra_failed", graded_by="code")
            if row["status"] != "invalid":
                spent += float(row.get("cost_usd") or 0.0)
                costs.append(float(row.get("cost_usd") or 0.0))
        append_jsonl(evs.results_path(root), row)
        rows.append(row)
    out.update(run_id=run_id, cost_usd=round(spent, 6), partial=stopped, results=rows)
    return out


# -- reporting (EVS-B27 to EVS-B29) ----------------------------------------------------------------------------

COMPLETED = ("passed", "failed", "needs_person")  # the run ended on its own: its end state can be read
MET = ("met", "met_with_open")


def _rate(n: int, d: int) -> float | None:
    return round(n / d, 4) if d else None


def latest_cells(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The latest row of each cell (setup, case, repetition); a `not_run` row only where the cell has no other."""
    best: dict[tuple[str, str, int], dict[str, Any]] = {}
    for r in rows:
        key = (str(r.get("setup")), str(r.get("case")), int(r.get("trial") or 0))
        if r.get("status") == "not_run" and key in best and best[key].get("status") != "not_run":
            continue
        best[key] = r
    return list(best.values())


def _setup_figures(cells: list[dict[str, Any]]) -> dict[str, Any]:
    from tempergraph.improve.suites import figures

    done = [r for r in cells if r.get("status") in COMPLETED]
    held = [r for r in done if r.get("exit_code") == 0 and not r.get("failures")]
    judged = [r for r in done if r.get("outcome")]
    ran = [r for r in cells if r.get("status") not in ("not_run", "invalid")]
    walls = [float(r.get("wall_s") or 0.0) for r in ran]
    fig = figures(ran)
    counted = [r for r in cells if r.get("status") in ("passed", "failed")]
    by_rep: dict[int, list[dict[str, Any]]] = {}
    by_case: dict[str, set[str]] = {}
    for r in counted:
        by_rep.setdefault(int(r.get("trial") or 0), []).append(r)
        by_case.setdefault(str(r.get("case")), set()).add(str(r.get("status")))
    return {
        "cells": len(cells), "cases_run": len({str(r.get("case")) for r in done}),
        "end_state_pass": _rate(len(held), len(done)),
        "outcome_met": _rate(sum(1 for r in judged if r.get("outcome") in MET), len(judged)),
        "pass_at_1": fig["pass_at_1"], "pass_hat_k": fig["pass_hat_k"],
        "wall_s": {"median": round(float(statistics.median(walls)), 3) if walls else None,
                   "total": round(sum(walls), 3)},
        "cost_usd": round(sum(float(r.get("cost_usd") or 0.0) for r in ran), 6),
        "cost_per_pass": fig["cost_per_pass"],
        "spread": {"pass_by_repetition": [_rate(sum(1 for r in rs if r["status"] == "passed"), len(rs))
                                          for _, rs in sorted(by_rep.items())],
                   "cases_differ": sorted(c for c, st in by_case.items() if len(st) > 1)},
        "not_counted": [{"case": r.get("case"), "repetition": r.get("trial"), "status": r.get("status"),
                         **({"reason": r["reason"]} if r.get("reason") else {})}
                        for r in cells if r.get("status") in UNCOUNTED],
    }


def pair(cells: list[dict[str, Any]], a: str, b: str) -> dict[str, Any]:
    """EVS-B28: `b` against `a` on the cases both completed, by the paired trial's rule (PRP-B19)."""
    from tempergraph.improve import params
    from tempergraph.improve.trials import decide

    def shares(setup: str) -> dict[str, float]:
        got: dict[str, list[bool]] = {}
        for r in cells:
            if r.get("setup") == setup and r.get("status") in ("passed", "failed"):
                got.setdefault(str(r.get("case")), []).append(r["status"] == "passed")
        return {c: sum(v) / len(v) for c, v in got.items()}

    sa, sb = shares(a), shares(b)
    pairs = []
    for c in sorted(set(sa) & set(sb)):
        result = "tie" if abs(sa[c] - sb[c]) < 1e-9 else "win" if sb[c] > sa[c] else "loss"
        pairs.append({"case": c, "a": round(sa[c], 4), "b": round(sb[c], 4), "result": result})
    got = decide(pairs, [])
    counts = got["counts"]
    return {"a": a, "b": b, "pairs": pairs, "decision": got["decision"], "reason": got.get("reason"),
            "counts": {k: counts[k] for k in ("wins", "losses", "ties")},
            "non_tied": counts["wins"] + counts["losses"], "need": got.get("need"),
            "min_pairs": params.value("trial.min_pairs")}


def report(root: Path, workflow: str, suite: str, *, pair_with: tuple[str, str] | None = None) -> dict[str, Any]:
    """`evals bench report` (EVS-B27 to EVS-B29): read rows only; no model call, nothing written."""
    from tempergraph.improve.suites import read_results

    rows = [r for r in read_results(root) if r.get("kind") == "bench" and r.get("workflow") == workflow
            and r.get("suite") == suite]
    cells = latest_cells(rows)
    names = list(dict.fromkeys(str(r.get("setup")) for r in rows))
    out: dict[str, Any] = {"schema_version": 1, "workflow": workflow, "suite": suite,
                           "setups": [{"setup": n, **_setup_figures([r for r in cells if r.get("setup") == n])}
                                      for n in names]}
    if pair_with is not None:
        missing = [n for n in pair_with if n not in names]
        if missing:
            raise BenchRefused(f"suite {suite} has no row of setup {missing[0]!r} ({', '.join(names) or 'none'})")
        out["pair"] = pair(cells, *pair_with)
    return out


def report_text(doc: Mapping[str, Any]) -> str:
    def num(v: Any, fmt: str = "{:.2f}") -> str:
        return "-" if v is None else fmt.format(v)

    lines = [f"{doc['workflow']} bench {doc['suite']}: {len(doc['setups'])} setups"]
    if not doc["setups"]:
        lines.append("no bench row recorded; run `tempergraph evals bench run` first")
    for s in doc["setups"]:
        sp = s["spread"]
        lines.append(
            f"{s['setup']}: {s['cases_run']} cases run, end state {num(s['end_state_pass'])}, outcome met "
            f"{num(s['outcome_met'])}, pass {num(s['pass_at_1'])}, wall median {num(s['wall_s']['median'], '{:.1f}')} s "
            f"total {s['wall_s']['total']:.1f} s, cost ${s['cost_usd']:.2f}, ${num(s['cost_per_pass'])} a pass, "
            f"pass by repetition {', '.join(num(x) for x in sp['pass_by_repetition']) or '-'}, "
            f"{len(sp['cases_differ'])} cases differ across repetitions"
            + (f" ({', '.join(sp['cases_differ'])})" if sp["cases_differ"] else ""))
        lines += [f"  not counted: {c['case']} #{c['repetition']} {c['status']}" for c in s["not_counted"]]
    p = doc.get("pair")
    if p:
        c = p["counts"]
        lines.append(f"pair {p['a']} -> {p['b']}: {p['decision']}" + (f" ({p['reason']})" if p["reason"] else "")
                     + f"; {c['wins']} wins, {c['losses']} losses, {c['ties']} ties over {len(p['pairs'])} cases "
                       f"both completed; {p['non_tied']} non-tied pairs, at least {p['min_pairs']} needed")
    return "\n".join(lines) + "\n"
