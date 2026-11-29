"""Fixture runs of the file removal with the package's own phase check and code check (spec file-removal, FRM-B2,
FRM-B11): a plain delete, and a move whose old path the list of changed paths does not name. The sessions are the
stand-ins of the phase coding tests; no gate check of `phase` or `code` is replaced."""

from __future__ import annotations

import importlib
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from tempergraph.constants import ExitCode
from tempergraph.run.checks import git_facts

ROOT = Path(__file__).resolve().parents[1]
BODY = "".join(f"value_{n} = {n}\n" for n in range(1, 21))


def _load(name: str) -> Any:
    here = str(ROOT / "tests")
    if here not in sys.path:
        sys.path.insert(0, here)  # the engine imports the module's check functions by name
    return importlib.import_module(name)


phc = _load("test_phase_coding")


def _plan(extra: list[tuple[str, str, str, str, str]]) -> str:
    rows = [("1.1", "test", "tests/test_p1.py", "AC 1", ""), ("1.2", "code", "src/p1.py", "", ""), *extra]
    return str(phc._plan([("Phase 1: Alpha", rows)])).replace("tests/test_a.py", "tests/test_p1.py")


class RemovingStand(phc.Stand):  # type: ignore[misc]
    """The phase session also writes the new path of a moved file, when the plan has one, and marks the rows after
    1.2; it deletes and moves nothing itself."""

    def __init__(self, extra: list[tuple[str, str, str, str, str]]) -> None:
        super().__init__(phases=1, plans=[_plan(extra)])
        self.extra = extra
        self.old_seen: list[bool] = []

    def _phase(self, work: Path, item: str) -> Any:
        result = super()._phase(work, item)
        self.old_seen.append((work / "legacy/old.py").is_file())
        for _, kind, file, _, _ in self.extra:
            if kind != "remove":
                (work / file).parent.mkdir(parents=True, exist_ok=True)
                (work / file).write_text(BODY, encoding="utf-8")
        text = (work / "plan.md").read_text(encoding="utf-8")
        (work / "plan.md").write_text(phc._mark(text, 1, tuple(r[0] for r in self.extra)), encoding="utf-8")
        return result


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / "legacy").mkdir(parents=True)
    for args in (("init", "-q", "-b", "main"), ("config", "user.email", "t@example.invalid"),
                 ("config", "user.name", "Test")):
        subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)
    (root / "README.md").write_text("scratch\n", encoding="utf-8")
    (root / "legacy/old.py").write_text(BODY, encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=root, check=True, capture_output=True)
    return root


DELETE = [("1.3", "remove", "legacy/old.py", "", "")]
MOVE = [("1.3", "code", "src/moved.py", "", ""), ("1.4", "remove", "legacy/old.py", "", "")]


@pytest.mark.parametrize("extra", [DELETE, MOVE], ids=["delete", "move"])
def test_frm_ac13_the_real_phase_and_code_gates_pass_a_delete_and_a_move_with_no_pause(
        repo: Path, extra: list[tuple[str, str, str, str, str]]) -> None:
    # FRM-AC13, FRM-AC12, AC 3 of the task
    base = phc._head(repo)
    for name in ("phase", "code"):  # the gate checks of the two steps are the package's own
        assert phc._spec(real=("phase", "code")).units[name].gate.check == phc.SPEC.units[name].gate.check
    stand = RemovingStand(extra)
    out = phc._go(repo, stand, real=("phase", "code"))
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert phc._records(repo, "pause") == [] and phc._records(repo, "escalate") == []
    assert stand.count("step", "phase") == 1 and stand.count("step", "code") == 1  # each gate passed at once
    assert stand.old_seen == [True]  # the session left the file; the workflow removed it
    work = stand.workdir
    assert work is not None and not (work / "legacy/old.py").exists()
    tree = phc._log(stand, "ls-tree", "-r", "--name-only", "HEAD").split()
    assert "legacy/old.py" not in tree
    (commit,) = phc._phase_commits(stand)
    shown = phc._log(stand, "show", "--no-renames", "--name-status", "--format=", commit).splitlines()
    assert "D\tlegacy/old.py" in shown
    facts = git_facts(work, base)
    assert facts is not None
    if extra is MOVE:  # the case the gates must read from the row: the list names the new path only
        assert "src/moved.py" in tree and (work / "src/moved.py").read_text(encoding="utf-8") == BODY
        assert "src/moved.py" in facts.changed_paths and "legacy/old.py" not in facts.changed_paths
    else:
        assert "legacy/old.py" in facts.changed_paths
