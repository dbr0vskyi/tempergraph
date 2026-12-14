"""The three scripts that judge release content (`.github/check-versions.py`, `.github/release-versions.py` and
`site/build.py`) each keep their own copy of the consistency rules; the same fixtures give the same verdict in all three.

RLC-AC1, SBD-AC8, VRL-AC15, AC 2, AC 3.
"""

from __future__ import annotations

import copy
import importlib.util
import re
import sys
from collections.abc import Callable
from types import ModuleType
from typing import Any

import pytest

from tests.conftest import REPO_ROOT


def load(name: str, path: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def judges() -> dict[str, Callable[[list[Any], Any], list[str]]]:
    site = str(REPO_ROOT / "site")
    sys.path.insert(0, site)
    try:
        build = load("parity_site_build", "site/build.py")
    finally:
        sys.path.remove(site)
    check = load("parity_check_versions", ".github/check-versions.py")
    release = load("parity_release_versions", ".github/release-versions.py")
    return {"check": check.consistency_problems, "release": release.consistency_problems,
            "site": build.consistency_problems}


def entry(ident: str, **extra: Any) -> dict[str, Any]:
    base: dict[str, Any] = {"id": ident, "kind": "added", "subject": "a thing", "note": "The thing.",
                            "migrate": {"action": "none", "reason": "nothing"}, "line": "A new thing.", "group": "Things"}
    base.update(extra)
    return base


def release(**extra: Any) -> dict[str, Any]:
    base: dict[str, Any] = {"summary": "A summary.", "highlights": ["A highlight."], "upgrade": []}
    base.update(extra)
    return base


def fixtures() -> dict[str, tuple[list[Any], Any]]:
    two = [entry("E1"), entry("E2")]
    cases: dict[str, tuple[list[Any], Any]] = {
        "consistent": (two, release()),
        "no summary": (two, release(summary="")),
        "no highlight": (two, release(highlights=[])),
        "no release": (two, None),
        "a note with no line": ([entry("E1"), entry("E2", line="")], release()),
        "a note in two lines": ([entry("E1"), entry("E1")], release()),
        "a line over 200 characters": ([entry("E1", line="x" * 201), entry("E2")], release()),
        "a step naming an unknown id": (two, release(upgrade=[{"text": "Do it.", "ids": ["E9"]}])),
        "a breaking note no step names": ([entry("E1", breaking=True), entry("E2")], release()),
        "an action note named by a step with no text": (
            [entry("E1", migrate={"action": "owner", "reason": "do"}), entry("E2")],
            release(upgrade=[{"ids": ["E1"]}])),
        "a step with no text naming a plain note": (two, release(upgrade=[{"ids": ["E1"]}])),
        "an action note named by a step": (
            [entry("E1", migrate={"action": "owner", "reason": "do"}), entry("E2")],
            release(upgrade=[{"text": "Do it.", "ids": ["E1"]}])),
    }
    return copy.deepcopy(cases)


def ids_in(problem: str) -> list[str]:
    return re.findall(r"E\d+", problem)


@pytest.mark.parametrize("name", list(fixtures()))
def test_the_three_scripts_judge_a_fixture_alike(name: str) -> None:
    # RLC-AC1, SBD-AC8, VRL-AC15, AC 2, AC 3
    entries, content = fixtures()[name]
    verdicts = {who: judge(copy.deepcopy(entries), copy.deepcopy(content)) for who, judge in judges().items()}
    consistent = {who: not problems for who, problems in verdicts.items()}
    assert len(set(consistent.values())) == 1, verdicts
    counts = {who: len(problems) for who, problems in verdicts.items()}
    assert len(set(counts.values())) == 1, verdicts
    reported = {who: sorted(i for p in problems for i in ids_in(p)) for who, problems in verdicts.items()}
    assert len({tuple(v) for v in reported.values()}) == 1, verdicts
    assert consistent["check"] == (name in ("consistent", "an action note named by a step", "a note in two lines"))


@pytest.mark.parametrize("who", ["check", "release", "site"])
def test_a_step_with_no_text_is_a_problem_not_an_error(who: str) -> None:
    # RLC-AC1, SBD-AC8, VRL-AC15, AC 2, AC 3: a step with no `text` would raise in the site's post body and leave an
    # empty item in the release body, so every judge reports it.
    for step in ({"ids": ["E1"]}, {"text": "  ", "ids": ["E1"]}, {"text": 3, "ids": ["E1"]}):
        problems = judges()[who]([entry("E1"), entry("E2")], release(upgrade=[step]))
        assert any("no `text`" in p for p in problems), problems
