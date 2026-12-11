"""Bench suites: a package's workflow cases under named setups, `k` times each (EVS-B19, EVS-B20).

A suite is `evals/suites/<name>.json` in the package: `cases` (ids of the reviewed workflow cases of EVS-B12),
`setups` (a `name` and any of a `profile`, a `settings` map, an `executor`, a `model` and an `effort`) and `k`.
One case under one setup once is a cell. The suite and its check are data and rules only: they name no workflow.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Collection, Mapping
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
    return {"schema_version": 1, "workflow": spec.name, "suite": name,
            "cases": list(suite.cases) if suite else [], "setups": [s.name for s in suite.setups] if suite else [],
            "k": suite.k if suite else None, "cells": cells, "problems": problems, "valid": not problems}
