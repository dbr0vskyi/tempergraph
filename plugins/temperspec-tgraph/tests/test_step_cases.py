"""The step cases of the package under `evals/steps/` are well formed: the engine's own loader reads every one, each
workspace is small and clean, each `expect` uses the assertion forms the engine decides, and no fixture holds a path of
a home folder, an e-mail address or a key. The cases are run by `tempergraph evals run <workflow> --kind step`, never
by this suite."""

from __future__ import annotations

import importlib
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

import pytest
from tempergraph.improve import suites
from tempergraph.package.loader import load_package

ROOT = Path(__file__).resolve().parents[1]
STEPS = ROOT / "evals" / "steps"
SPEC = load_package(ROOT).spec
routing = importlib.import_module("tgwf_temperspec.routing")

CASES, INVALID = suites.step_cases(SPEC)
FILES = sorted(p for p in STEPS.rglob("*") if p.is_file())
WORKSPACES = sorted(p for p in STEPS.glob("*/*/workspace") if p.is_dir())
CASE_KEYS = {"case_id", "role", "about", "inputs", "item", "expect", "covered", "trials"}
MAX_FILE_BYTES = 8_000
MAX_WORKSPACE_BYTES = 40_000
ASSERTION_FORMS = ({"changed_within"}, {"path"}, {"path", "absent"}, {"path", "pattern"}, {"path", "heading"})
PRIVATE = {
    "a home path": re.compile(r"/home/|/Users/|[A-Za-z]:\\Users\\|~/\.ssh"),
    "an e-mail address": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}"),
    "a key": re.compile(r"sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|xox[baprs]-[A-Za-z0-9-]{10,}"
                        r"|-----BEGIN [A-Z ]*PRIVATE KEY-----|(?=[A-Za-z0-9+/=]*\d)(?=[A-Za-z0-9+/=]*[a-z])[A-Za-z0-9+/=]{40,}"),
}


def _doc(case: suites.StepCase) -> dict[str, Any]:
    return json.loads((STEPS / case.unit / case.case_id / "case.json").read_text(encoding="utf-8"))


def test_the_package_holds_step_cases_of_the_reading_and_the_code_steps() -> None:
    by_unit = Counter(c.unit for c in CASES)
    assert by_unit["read_gap"] == 10
    assert 5 <= by_unit["code"] <= 10
    assert set(by_unit) == {"read_gap", "code"}


def test_the_engines_loader_lists_no_case_invalid() -> None:
    assert INVALID == []


def test_case_ids_are_unique_and_name_their_folder() -> None:
    ids = [c.case_id for c in CASES]
    assert len(ids) == len(set(ids))
    assert sorted(f"{c.unit}/{c.case_id}" for c in CASES) == sorted(
        f"{p.parent.parent.name}/{p.parent.name}" for p in STEPS.glob("*/*/case.json"))


@pytest.mark.parametrize("case", CASES, ids=lambda c: f"{c.unit}/{c.case_id}")
def test_each_case_file_holds_known_keys_and_a_workspace(case: suites.StepCase) -> None:
    doc = _doc(case)
    assert set(doc) <= CASE_KEYS, set(doc) - CASE_KEYS
    assert case.workspace is not None and case.workspace.is_dir()
    assert case.role in suites.ROLES and case.trials == suites.STEP_TRIALS
    assert isinstance(doc.get("about"), str) and doc["about"]
    assert doc.get("covered") in (True, False) and (not case.covered or case.expect)


@pytest.mark.parametrize("case", CASES, ids=lambda c: f"{c.unit}/{c.case_id}")
def test_each_expect_uses_only_assertions_the_engine_decides(case: suites.StepCase) -> None:
    for a in case.expect:
        assert set(a) in ASSERTION_FORMS, a
        if "changed_within" in a:
            assert isinstance(a["changed_within"], list) and all(isinstance(g, str) for g in a["changed_within"])
            continue
        assert isinstance(a["path"], str) and not Path(a["path"]).is_absolute() and ".." not in Path(a["path"]).parts
        if "pattern" in a:
            re.compile(a["pattern"])
        if "absent" in a:
            assert a["absent"] is True and not (case.workspace / a["path"]).exists()  # a file that is not there at the start


@pytest.mark.parametrize("case", CASES, ids=lambda c: f"{c.unit}/{c.case_id}")
def test_each_input_that_names_a_file_names_one_of_the_workspace(case: suites.StepCase) -> None:
    for key in ("triage_note", "plan"):
        value = case.inputs.get(key)
        if value and value != "none":
            assert (case.workspace / value).is_file(), (key, value)
    assert case.inputs.get("request")


@pytest.mark.parametrize("case", [c for c in CASES if c.unit == "read_gap"], ids=lambda c: c.case_id)
def test_the_item_of_a_reading_case_is_the_row_the_unit_would_hand_its_session(case: suites.StepCase) -> None:
    assert case.item is not None
    note = (case.workspace / case.inputs["triage_note"]).read_text(encoding="utf-8")
    rows = routing.gap_item_texts(note)
    assert len(rows) >= 2, "the unit starts no reading session for fewer than two rows"
    assert rows[case.item.id] == case.item.text


@pytest.mark.parametrize("case", [c for c in CASES if c.unit == "code"], ids=lambda c: c.case_id)
def test_a_code_case_declares_the_commands_its_gate_runs_and_its_tests_pass_before_the_step(case: suites.StepCase) -> None:
    assert case.item is None
    declared = json.loads((case.workspace / "tempergraph.commands.json").read_text(encoding="utf-8"))
    assert declared["commands"] and (case.workspace / "tests").is_dir()


@pytest.mark.parametrize("workspace", WORKSPACES, ids=lambda p: f"{p.parent.parent.name}/{p.parent.name}")
def test_each_workspace_is_small_and_holds_no_compiled_cache(workspace: Path) -> None:
    files = [p for p in workspace.rglob("*") if p.is_file()]
    assert files
    assert not [p for p in workspace.rglob("__pycache__")], "a compiled cache folder"
    assert not [p for p in files if p.suffix in (".pyc", ".pyo")]
    assert not [p for p in workspace.rglob("*") if p.name in (".pytest_cache", ".mypy_cache", ".ruff_cache", ".git")]
    assert all(p.stat().st_size <= MAX_FILE_BYTES for p in files), [p.name for p in files if p.stat().st_size > MAX_FILE_BYTES]
    assert sum(p.stat().st_size for p in files) <= MAX_WORKSPACE_BYTES


def test_no_step_fixture_holds_a_cache_anywhere() -> None:
    assert not [p for p in STEPS.rglob("*") if p.name == "__pycache__" or p.suffix in (".pyc", ".pyo")]


@pytest.mark.parametrize("path", FILES, ids=lambda p: str(p.relative_to(STEPS)))
def test_no_fixture_holds_a_home_path_an_email_address_or_a_key(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    found = [name for name, pattern in PRIVATE.items() if pattern.search(text)]
    assert not found, found
