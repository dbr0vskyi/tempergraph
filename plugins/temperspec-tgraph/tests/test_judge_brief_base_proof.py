"""The briefs of the code judge and the review judge on a proving test file counted `not verified` (JRD-B17 to
JRD-B19), and the judge input of a fixture run that holds such a file. The file builds its own repository, so it
passes alone."""

from __future__ import annotations

import importlib
import re
import sys
from pathlib import Path

import pytest
from tempergraph.api import checks as api_checks
from tempergraph.run.judging import JudgeInputs, render_judge

HERE = str(Path(__file__).resolve().parent)
if HERE not in sys.path:
    sys.path.insert(0, HERE)
base_files = importlib.import_module("test_proving_base_files")
ROOT = base_files.ROOT
SPEC = base_files.SPEC
F = "tests/test_added.py"
# At module level: a failing test prints its own source, and a source line that holds this text would read as the
# base run's own import error.
IMPORT_TAIL = "E   ModuleNotFoundError: No module named 'added'"


def _brief(name: str) -> str:
    return (ROOT / "judges" / f"{name}.md").read_text(encoding="utf-8").split("# Brief", 1)[1]


def _said(text: str) -> str:
    return " ".join(text.split()).lower()


def _after_base_proof_bullet(text: str) -> str:
    said = _said(text)
    start = said.index("`base proof:` line")
    return said[said.index("does not show it", start):]


@pytest.mark.parametrize("name", ["code"])
def test_jrd_ac20_a_brief_leaves_a_not_verified_file_to_the_landing_review_and_advises_no_base_run(
        name: str) -> None:
    # JRD-AC20, AC 3
    rest = _after_base_proof_bullet(_brief(name))
    bullet = rest.split(" - grade only", 1)[0]
    assert "counts `not verified` is left to the landing review" in bullet
    assert "lowers no grade of `ts-code-without`" in bullet
    assert "grade comes from the check's result" in bullet
    assert "advise no base run of a proving test file inside the run" in bullet
    assert not re.search(r"\b[a-z]{2,4}-(?:b|ac)\d+\b|\.spec\.md|\.adr\.md|docs/|\bspec\b|\brecord\b", bullet)
    # the earlier statement stays whole
    whole = _said(_brief(name))
    assert "counts `not verified` has no base run showing that it fails without the change" in whole
    assert "a pass of `ts-code-without` does not show it" in whole


@pytest.mark.parametrize("name", ["code"])
def test_jrd_ac21_the_judge_input_of_a_not_verified_file_holds_the_brief_and_no_advice_to_run_a_base_proof(
        tmp_path: Path, name: str) -> None:
    # JRD-AC21, AC 3
    root, base = base_files.build(
        tmp_path, base={"src/util.py": "VALUE = 1\n"},
        head={F: "def test_it():  # AC 1\n    assert True\n", "src/added.py": "X = 1\n"},  # the code row's file changes
        rows=[("1.1", "test", F, "AC 1", ""), ("1.2", "code", "src/added.py", "", "")],
        proof=[("AC 1", F, f"pytest {F}")], declared={"python_path": ["src"]})
    script = {f"pytest {F}": base_files.scripted(2, tail=IMPORT_TAIL)}
    res, _ = base_files.gate(root, base, script=script)
    assert [f for f in base_files.without(res) if f.status in ("fail", "maybe")] == []
    prompt = render_judge(JudgeInputs(gate=SPEC.units["code"].gate, stance="", brief=_brief(name), request="the task",
                                      check=api_checks.result(list(res.findings), evidence=res.evidence)))
    said = _said(prompt)
    assert f"`{F}` at the base" in prompt and "not verified: it ended at an import error" in prompt
    assert "left to the landing review and lowers no grade of `ts-code-without`" in said
    assert "not verified at the base" not in said
    assert "run a base proof" not in said.replace("advise no base run", "")
