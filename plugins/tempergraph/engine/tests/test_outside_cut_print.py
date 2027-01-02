"""`logs --kind check` prints the line of an outside call cut at its bound beside the command's output (OSS-B4; OSS-AC5).
Whole runs with a stand-in executor and a stand-in source, read back through the `logs` verb."""

from __future__ import annotations

import dataclasses

from tempergraph.catalog import Catalog
from tempergraph.constants import ExitCode
from tempergraph.executors.standins import standin
from tempergraph.run.runner import start

from . import test_outside_calls as shared
from .test_cli import cli
from .test_gate_back import A_DONE
from .test_outside_calls import Repo
from .test_outside_canary import _flow
from .test_run import NO_SLEEP, judge, registry

repo = shared.repo  # the fixture, shared by name

MACHINE = "FAILED tests/test_m.py::machine"  # what the command prints when it runs on the machine


def _run(repo: Repo, thread: str) -> list[str]:
    """Start one whole run whose check calls the command with reuse, and read its check output back through `logs`."""
    ex = standin("claude", steps=[A_DONE] * 4, judges=[judge()] * 4)
    out = start(_flow(), thread, {"request": "r"}, repo.root, registry(ex), dataclasses.replace(
        NO_SLEEP, flags={"run.outside_results": True, "run.workspace": "worktree"}))
    assert out.exit_code is ExitCode.FINISHED, out.message
    code, text, err = cli(repo.root, None, "logs", f"demo/{thread}", "--kind", "check", "--session", "b.1",
                          catalog=Catalog(specs={"demo": _flow()}))
    assert code == 0, err
    return str(text).splitlines()


def test_oss_ac5_logs_check_prints_the_cut_line_beside_the_output_of_the_command(repo: Repo) -> None:
    """OSS-AC5, AC 3: a cut call prints its line (source, given, usual time or none, used) beside the command's
    output; an answered call prints no such line."""
    repo.declare(bound_s=2)
    repo.mode(sleep=30)  # the source never answers within its bound
    lines = _run(repo, "T-1")
    cut = [ln for ln in lines if "ended at its bound" in ln]
    assert len(cut) == 1 and repo.machine_runs() == 1 and MACHINE in lines
    assert cut[0].startswith("outside source elsewhere ended at its bound: given 2 s, usual time not known, used ")
    assert cut[0].endswith(" s") and lines.index(MACHINE) < lines.index(cut[0])

    repo.mode()  # an answer of 540 s: no line, and it makes the usual time of the source 675 s
    answered = _run(repo, "T-2")
    assert MACHINE not in answered and not [ln for ln in answered if "ended at its bound" in ln]

    repo.mode(sleep=30)
    lines = _run(repo, "T-3")
    cut = [ln for ln in lines if "ended at its bound" in ln]
    assert len(cut) == 1 and MACHINE in lines
    assert "given 2 s, usual time 675 s, used " in cut[0]
