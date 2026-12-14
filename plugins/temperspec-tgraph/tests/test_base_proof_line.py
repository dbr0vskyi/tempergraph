"""Fixture runs of the code check and the review check: the review check adds the `Base proof:` line the code check
made to its evidence unchanged, and neither holds one when the code check asked for no base run (JRD-B16). The file
builds its own repository, so it passes alone."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path
from typing import Any

import pytest
from tempergraph.run.commands import CommandRun

HERE = str(Path(__file__).resolve().parent)
if HERE not in sys.path:
    sys.path.insert(0, HERE)
base_files = importlib.import_module("test_proving_base_files")
build, gate, scripted, context, VERIFY = (base_files.build, base_files.gate, base_files.scripted, base_files.context,
                                          base_files.VERIFY)
checks = base_files.checks
F = "tests/test_a.py"
TEXT = "def test_a():  # AC 1\n    assert True\n"
LINE = "Base proof: 1 fail without the change, 0 pass, 0 not verified"


class _Failing(base_files.Ctx):
    """A context whose verification command exits 1 at the gate."""

    def run(self, cmd: str, **kw: Any) -> Any:  # type: ignore[override]
        if cmd == VERIFY and not kw.get("at_base"):
            got = CommandRun(argv=("git", "--version"), exit_code=1, finished=True, at_base=False, duration_s=0.1,
                             tail="boom")
            self.runs.append(got)
            return got
        return super().run(cmd, **kw)


def _repo(tmp_path: Path) -> tuple[Path, str]:
    return build(tmp_path, base={"src/util.py": "U = 0\n"}, head={F: TEXT, "src/util.py": "U = 1\n"},
                 rows=[("1.1", "test", F, "AC 1", ""), ("1.2", "code", "src/util.py", "", "")],
                 proof=[("AC 1", F, f"pytest {F}")], declared={"python_path": ["src"]})


def _script() -> dict[str, Any]:
    return {f"pytest {F}": scripted(1, tail="1 failed, 1 passed")}


def _lines(evidence: str) -> list[str]:
    return [ln for ln in evidence.splitlines() if ln.startswith("Base proof:")]


def _review(root: Path, base: str) -> str:
    return str(checks.review_check(context(root, base, unit="review")).evidence)


def test_jrd_ac18_the_review_check_holds_the_line_the_code_check_made_also_at_a_second_visit(tmp_path: Path) -> None:
    # JRD-AC18, AC 2
    root, base = _repo(tmp_path)
    res, _ = gate(root, base, script=_script())
    assert _lines(res.evidence) == [LINE], res.evidence
    assert _lines(_review(root, base)) == [LINE]
    again, _ = gate(root, base, script=_script())
    assert _lines(again.evidence) == [LINE]
    assert _lines(_review(root, base)) == [LINE]


def test_jrd_ac18_neither_evidence_holds_a_line_when_the_code_check_asked_for_no_base_run(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # JRD-AC18, AC 2
    root, base = _repo(tmp_path)
    gate(root, base, script=_script())  # an earlier visit left a line: it must not outlive the next check
    monkeypatch.setattr(base_files, "Ctx", _Failing)
    res, _ = gate(root, base, script=_script())
    assert _lines(res.evidence) == [], res.evidence
    assert _lines(_review(root, base)) == []
