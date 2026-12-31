"""The `check` record of a cut check holds `evidence_omitted`, the count of characters left out (CEV-B2, CEV-AC2, task AC 3);
a check kept whole has no such key. Every record is read back from the run log of a fixture run. Nothing here names a workflow."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import CheckResult, Gate, Judge, Routing, Step, Workflow
from tempergraph.constants import ExitCode
from tempergraph.contracts import CheckFinding
from tempergraph.executors.standins import standin

from . import test_map_concurrent_writers as writers
from .fixtures.workflows import crit, named
from .test_gate_back import A_DONE, _state_file, script_call  # noqa: F401  (the autouse state file)
from .test_run import go, judge, records

ENV = "EVIDENCE_RECORD_LENGTH"
LIMIT = 8000
KEPT = 7960  # head and tail kept around the marker
ROOT = Path(__file__).resolve().parents[1]  # the engine folder
SPECS = ROOT.parents[0] / "docs" / "specs"


def sized_check(ctx: Any) -> CheckResult:
    """A check that passes with evidence of the length the environment holds (it may run in a worker process)."""
    return CheckResult(result="PASS", evidence="e" * int(os.environ[ENV]),
                       findings=[CheckFinding(status="pass", criterion="c-a")])


def of_length(monkeypatch: pytest.MonkeyPatch, n: int) -> None:
    monkeypatch.setenv(ENV, str(n))


def step_wf() -> Any:
    units = {"a": Step(prompt="Do {request}", tools=["read"],
                       gate=Gate(judge=Judge(stance="V."), criteria=[crit("c-a")], check=sized_check))}
    return named(Workflow(order=["a"], units=units, issue_repository="acme/x",
                          routing=Routing(description="A step whose gate has a check")))


def step_record(repo: Path) -> dict[str, Any]:
    ex = standin("claude", steps=[A_DONE], judges=[judge()])
    out = go(repo, ex, step_wf())
    assert out.exit_code is ExitCode.FINISHED, out.message
    (rec,) = [r for r in records(repo) if r["kind"] == "check" and r["unit"] == "a"]
    return rec


def joined_record(repo: Path) -> dict[str, Any]:
    ex = writers.Writes(writers.TWO, {"p1": {"one.txt": "1\n"}, "p2": {"two.txt": "2\n"}})
    out = writers.go(repo, writers.writing(check=sized_check), ex)
    assert out.exit_code is ExitCode.FINISHED, out.message
    (joined,) = [r for r in writers.recs_of(repo, "check") if r["unit"] == "phase" and r["item"] is None]
    return joined


MARKER = re.compile(r"⟨… (\d+) chars omitted …⟩")


def facts_check(ctx: Any) -> CheckResult:
    """A check returning 20,000 characters with one fact near the start, one in the middle and one near the end."""
    chars = list("." * 20_000)
    for at, fact in ((500, "FACT-HEAD"), (10_000, "FACT-MIDDLE"), (19_000, "FACT-TAIL")):
        chars[at : at + len(fact)] = fact
    return CheckResult(result="PASS", evidence="".join(chars), findings=[CheckFinding(status="pass", criterion="c-a")])


def test_a_run_stores_the_evidence_cut_once_and_the_judge_counts_the_whole_AC_1_AC_2_AC_5(repo: Path) -> None:  # CEV-AC1, RDR-AC13, AC 1, AC 2, AC 5
    from tempergraph.durability.checkpoint import observer_graph, open_readonly, snapshot
    from tempergraph.run.outcome import with_outcome
    from tempergraph.store.layout import state_root_path

    spec = named(Workflow(order=["a"], issue_repository="acme/x", routing=Routing(description="A gate whose check returns a long evidence"),
                          units={"a": Step(prompt="Do {request}", tools=["read"],
                                           gate=Gate(judge=Judge(stance="V."), criteria=[crit("c-a")], check=facts_check))}))
    ex = standin("claude", steps=[A_DONE], judges=[judge()])
    out = go(repo, ex, spec)
    assert out.exit_code is ExitCode.FINISHED, out.message
    with open_readonly(state_root_path(repo) / "checkpoints" / "demo.sqlite") as saver:
        assert saver is not None
        values = dict(snapshot(observer_graph(with_outcome(spec), saver), "demo/T-1").values)
    stored = values["attempts"]["a"]["check"]["evidence"]
    assert len(stored) <= LIMIT
    assert MARKER.findall(stored) == [str(20_000 - KEPT)]  # one marker, naming what the stored copy left out
    assert "FACT-HEAD" in stored and "FACT-TAIL" in stored and "FACT-MIDDLE" not in stored
    (prompt,) = [c.request.prompt for c in ex.calls if c.kind == "judge"]
    assert MARKER.findall(prompt) == ["16040"]  # one marker, naming what was left out of the whole 20,000
    assert "FACT-HEAD" in prompt and "FACT-TAIL" in prompt and "FACT-MIDDLE" not in prompt


def test_cev_ac2_a_cut_checks_record_holds_the_count_left_out_AC3(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # CEV-AC2, AC 3
    of_length(monkeypatch, 12_345)
    rec = step_record(repo)
    assert rec["evidence_omitted"] == 12_345 - KEPT == 4385
    assert "e" * 20 not in json.dumps(rec["evidence_omitted"])  # the key holds a number, no text of the evidence


def test_cev_ac2_the_joined_check_of_a_map_holds_the_count_left_out_AC3(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # CEV-AC2, AC 3
    of_length(monkeypatch, 12_345)
    assert joined_record(repo)["evidence_omitted"] == 4385


def test_cev_ac2_a_check_kept_whole_has_no_count_AC3(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # CEV-AC2, AC 3
    of_length(monkeypatch, LIMIT)
    assert "evidence_omitted" not in step_record(repo)


def test_cev_ac2_the_joined_check_kept_whole_has_no_count_AC3(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # CEV-AC2, AC 3
    of_length(monkeypatch, LIMIT)
    assert "evidence_omitted" not in joined_record(repo)


def test_the_two_specs_and_the_changelog_state_the_change_AC_7() -> None:  # AC 7
    for name in ("check-evidence", "gate-readers"):
        path = SPECS / f"{name}.spec.md"
        raw = path.read_bytes()
        assert len(raw) <= 30_720, f"{name}: {len(raw)} bytes"
        assert len(raw.decode().splitlines()) <= 400, f"{name}: too many lines"
    notes = json.loads((ROOT / "src" / "tempergraph" / "data" / "changelog" / "0.14.0.json").read_text())
    named_ac1 = [e for e in notes["entries"] if "CEV-AC1" in e.get("proof", [])]
    assert len(named_ac1) == 1
    entry = named_ac1[0]
    assert sorted(entry["proof"]) == ["CEV-AC1", "CEV-AC2", "CEV-AC3", "RDR-AC13"]
    assert len(entry["note"].split()) <= 25
