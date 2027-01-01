"""The count of characters a check's cut left out is set on the check's result at the cut and read from there by the
judge's prompt, the retry prompt, the `check` record and `status --detail` (CEV-B4, CEV-AC4, CEV-AC5). Model-free;
nothing here names a workflow."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from tempergraph.api import Gate, Judge, Routing, Step, Workflow
from tempergraph.constants import ExitCode
from tempergraph.contracts import CheckFinding, CheckResult, Criterion, GateSpec
from tempergraph.executors.standins import standin
from tempergraph.observe.detail import detail
from tempergraph.render.prompt import AttemptContext, _retry_block
from tempergraph.run.checks import normalise, show_evidence
from tempergraph.run.judging import JudgeInputs, render_judge
from tempergraph.store.layout import state_root_path

from .fixtures.workflows import crit, named
from .test_gate_back import A_DONE, _state_file, script_call  # noqa: F401  (the autouse state file)
from .test_run import go, judge, records

MARKER = re.compile(r"⟨… (\d+) chars omitted …⟩")
SHAPED = "a" * 3980 + "⟨… 888 chars omitted …⟩" + "b" * 3980  # 7,983 characters, within the limit
LONG = "c" * 15_000


def shaped_check(ctx: Any) -> CheckResult:
    return CheckResult(result="PASS", evidence=SHAPED, findings=[CheckFinding(status="pass", criterion="c-a")])


def long_check(ctx: Any) -> CheckResult:
    return CheckResult(result="PASS", evidence=LONG, findings=[CheckFinding(status="pass", criterion="c-a")])


def wf(check: Any) -> Any:
    units = {"a": Step(prompt="Do {request}", tools=["read"],
                       gate=Gate(judge=Judge(stance="V."), criteria=[crit("c-a")], check=check))}
    return named(Workflow(order=["a"], units=units, issue_repository="acme/x",
                          routing=Routing(description="A step whose gate has a check")))


def numbers(text: str) -> list[str]:
    return MARKER.findall(text)


def test_cev_ac4_cev_ac5_the_cut_sets_the_count_on_the_result_AC1_AC2() -> None:
    # CEV-AC4, CEV-AC5, AC 1, AC 2, AC 6
    shaped, _ = normalise(CheckResult(result="PASS", evidence=SHAPED))
    assert shaped.evidence == SHAPED and shaped.evidence_omitted == 0
    cut, _ = normalise(CheckResult(result="PASS", evidence=LONG))
    assert cut.evidence_omitted == 7040 and numbers(cut.evidence) == ["7040"]
    own, _ = normalise(CheckResult(result="PASS", evidence=SHAPED, evidence_omitted=99))
    assert own.evidence_omitted == 0  # a count a check sets is replaced by the cut's
    own, _ = normalise(CheckResult(result="PASS", evidence=LONG, evidence_omitted=99))
    assert own.evidence_omitted == 7040


def test_cev_ac4_cev_ac5_show_evidence_takes_the_count_from_its_argument_AC1_AC2() -> None:
    # CEV-AC4, CEV-AC5, AC 1, AC 2, AC 6
    assert numbers(show_evidence(SHAPED, 4000, 0)) == ["4023"]
    assert numbers(show_evidence(SHAPED, 2000, 0)) == ["6023"]
    assert "888" not in numbers(show_evidence(SHAPED, 4000, 0))
    stored = normalise(CheckResult(result="PASS", evidence=LONG))[0].evidence
    assert numbers(show_evidence(stored, 4000, 7040)) == ["11040"]
    assert numbers(show_evidence(stored, 2000, 7040)) == ["13040"]


def _judge_prompt(evidence: str, omitted: int) -> str:
    check = CheckResult(result="PASS", evidence=evidence, evidence_omitted=omitted)
    return render_judge(JudgeInputs(gate=GateSpec(criteria=(Criterion(text="file written", id="c-file"),)),
                                    stance="", brief="", request="r", check=check))


def test_cev_ac4_cev_ac5_the_judge_and_retry_prompts_take_the_count_from_the_result_AC1_AC2() -> None:
    # CEV-AC4, CEV-AC5, AC 1, AC 2, AC 6
    assert numbers(_judge_prompt(SHAPED, 0)) == ["4023"]
    stored = normalise(CheckResult(result="PASS", evidence=LONG))[0]
    assert numbers(_judge_prompt(stored.evidence, stored.evidence_omitted)) == ["11040"]
    shaped = _retry_block(AttemptContext(template="t", fields={}, retry=True, check_evidence=SHAPED,
                                         check_evidence_omitted=0))
    assert numbers(shaped) == ["6023"]
    cut = _retry_block(AttemptContext(template="t", fields={}, retry=True, check_evidence=stored.evidence,
                                      check_evidence_omitted=stored.evidence_omitted))
    assert numbers(cut) == ["13040"]


def _in_process(monkeypatch: Any) -> None:
    """The check runs in this process, so these cases decide the record write and not the worker's hand-over (row 2.1)."""
    from tempergraph.run import nodes
    from tempergraph.run.checks import run_check

    monkeypatch.setattr(nodes, "run_in_worker", lambda gate, ctx, **_kw: run_check(gate, ctx))


def test_cev_ac4_a_run_with_marker_shaped_evidence_shows_nothing_left_out_AC2(repo: Path, monkeypatch: Any) -> None:
    # CEV-AC4, CEV-AC5, AC 2, AC 6
    _in_process(monkeypatch)
    spec = wf(shaped_check)
    ex = standin("claude", steps=[A_DONE], judges=[judge()])
    out = go(repo, ex, spec)
    assert out.exit_code is ExitCode.FINISHED, out.message
    (rec,) = [r for r in records(repo) if r["kind"] == "check" and r["unit"] == "a"]
    assert "evidence_omitted" not in rec
    (prompt,) = [c.request.prompt for c in ex.calls if c.kind == "judge"]
    assert numbers(prompt) == ["4023"]
    doc = detail(state_root_path(repo), spec, "demo/T-1")
    assert doc is not None
    check = [a for u in doc["units"] for v in u["visits"] for a in v["attempts"]][-1]["check"]
    assert "evidence_omitted" not in check


def test_cev_ac5_a_run_with_evidence_over_the_limit_shows_the_true_count_once_AC1(repo: Path, monkeypatch: Any) -> None:
    # CEV-AC5, AC 1, AC 6
    _in_process(monkeypatch)
    spec = wf(long_check)
    ex = standin("claude", steps=[A_DONE], judges=[judge()])
    out = go(repo, ex, spec)
    assert out.exit_code is ExitCode.FINISHED, out.message
    (rec,) = [r for r in records(repo) if r["kind"] == "check" and r["unit"] == "a"]
    assert rec["evidence_omitted"] == 7040
    (prompt,) = [c.request.prompt for c in ex.calls if c.kind == "judge"]
    assert numbers(prompt) == ["11040"]
    doc = detail(state_root_path(repo), spec, "demo/T-1")
    assert doc is not None
    check = [a for u in doc["units"] for v in u["visits"] for a in v["attempts"]][-1]["check"]
    assert check["evidence_omitted"] == 7040
