"""Fixture runs of the code gate: a verification command of the plan that fails, whatever the reason, starts no base
run of a proving test file and `ts-code-without` is not applicable (PTB-B18). The file builds its own repository, so
it passes alone."""

from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path
from typing import Any

import pytest
from tempergraph.run.commands import CommandRun

HERE = str(Path(__file__).resolve().parent)
if HERE not in sys.path:
    sys.path.insert(0, HERE)
base_files = importlib.import_module("test_proving_base_files")
build, gate, without, scripted, VERIFY = (base_files.build, base_files.gate, base_files.without, base_files.scripted,
                                          base_files.VERIFY)
F = "tests/test_a.py"
TEXT = "def test_a():  # AC 1\n    assert True\n"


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


def _base_starts(root: Path) -> int:
    rows = json.loads((root / ".tempergraph" / "verification" / "tally.json").read_text())["rows"]
    return sum(1 for r in rows if r["at_base"])


@pytest.mark.parametrize("base_exit", [0, 1], ids=["caused by the change", "environmental"])
def test_ptb_ac15_a_failed_verification_command_starts_no_base_run_of_a_proving_file(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, base_exit: int) -> None:
    # PTB-AC15, AC 3
    monkeypatch.setattr(base_files, "Ctx", _Failing)
    root, base = _repo(tmp_path)
    script = {VERIFY: scripted(base_exit, tail="boom"), f"pytest {F}": scripted(1, tail="1 failed")}
    res, ctx = gate(root, base, script=script)
    assert [c for c, _ in ctx.base_calls if c == f"pytest {F}"] == [], res.evidence
    found = without(res)
    assert [f.status for f in found] == ["n_a"] and "verification command failed" in found[0].message, res.evidence
    assert "Base proof:" not in res.evidence


def test_ptb_ac15_a_later_visit_whose_commands_exit_0_makes_its_base_run_and_the_tally_keeps_the_earlier_start(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # PTB-AC15, AC 3
    root, base = _repo(tmp_path)
    with monkeypatch.context() as patch:
        patch.setattr(base_files, "Ctx", _Failing)
        gate(root, base, script={VERIFY: scripted(1, tail="boom")})
    earlier = _base_starts(root)
    assert earlier == 1  # the comparison run of the failing command is a start and stays counted
    res, ctx = gate(root, base, script={f"pytest {F}": scripted(1, tail="1 failed")})
    assert [c for c, _ in ctx.base_calls if c == f"pytest {F}"] == [f"pytest {F}"], res.evidence
    assert _base_starts(root) == earlier + 1
    assert "Base proof: 1 fail without the change, 0 pass, 0 not verified" in res.evidence
