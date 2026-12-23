"""A regeneration pass that finds no content change leaves the tree as it was (RGN-B22; RGN-AC22).

The fixture is the one of `test_regeneration_shape.py`: a repository with a copy of the engine source and a verified
package, whose declared regeneration is `author verify` on the package."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path
from typing import Any

from tempergraph.constants import ExitCode

HERE = str(Path(__file__).resolve().parent)
if HERE not in sys.path:
    sys.path.insert(0, HERE)
shape = importlib.import_module("test_regeneration_shape")
repo = shape.repo  # the fixture, under its own name
irv, rr = shape.irv, shape.rr
PACKAGE, OUTPUTS, TASK = shape.PACKAGE, shape.OUTPUTS, shape.TASK


class TouchStand(irv.Stand):
    """The review's stand-in whose code step adds one file the package's records do not cover."""

    def run_step(self, req: Any, sink: Any) -> Any:
        out = super().run_step(req, sink)
        if req.session_key.split(".")[0] == "code":
            (Path(req.workdir) / PACKAGE / "scratch.txt").write_text("a file no stamp covers\n", encoding="utf-8")
        return out


def test_rgn_ac22_a_due_regeneration_with_no_content_change_makes_no_commit_and_leaves_status_clean(repo: Path) -> None:
    # RGN-AC22 (RGN-B22): the pass runs (an input changed), verifies, and finds every record's content as it was
    (repo / ".gitignore").write_text("__pycache__/\n*.pyc\n", encoding="utf-8")  # the compiled files the command leaves
    shape._git(repo, "add", ".gitignore")
    shape._git(repo, "commit", "-q", "-m", "ignore compiled files")
    stand = TouchStand()
    out = rr._go(repo, stand)
    assert out.exit_code is ExitCode.FINISHED, str(out.message)[:800]
    work = rr._work(repo)
    assert not any("regeneration for" in s for s in rr._subjects(work))
    base = irv._git_out(repo, "rev-parse", "main").strip()
    held = irv._git_out(work, "diff", "--name-only", base, "HEAD", "--", *OUTPUTS)
    assert held.strip() == "", held
    assert irv._git_out(work, "status", "--porcelain", "--", *OUTPUTS).strip() == ""
    assert rr._gate_units(repo).count("regeneration") == 1  # the unit still ran and judged the pass
