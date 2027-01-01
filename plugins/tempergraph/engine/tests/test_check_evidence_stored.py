"""A check result that crosses the check worker, the stored attempt, the persisted retry inputs of a usage-limit stop or
a calibration case keeps the count its cut left out; a result with no count shows nothing left out whatever its text
holds (CEV-B5, CEV-B6, CEV-B7, CEV-AC6, CEV-AC7, CEV-AC8). Model-free; nothing here names a workflow."""

from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import CheckResult, Gate, Judge, Routing, Step, Workflow
from tempergraph.constants import ExitCode
from tempergraph.contracts import CheckFinding
from tempergraph.executors.standins import standin
from tempergraph.improve import calibration as cal
from tempergraph.observe.detail import detail
from tempergraph.run.check_worker import result_from
from tempergraph.run.checks import normalise, to_json
from tempergraph.run.runner import resume
from tempergraph.store.layout import state_root_path

from . import test_calibration as tc
from .fixtures.workflows import crit, named
from .test_gate_back import A_DONE, _state_file, script_call  # noqa: F401  (the autouse state file)
from .test_run import NO_SLEEP, go, judge, records, registry
from .test_usage_limit import refused

MARKER = re.compile(r"⟨… (\d+) chars omitted …⟩")
SHAPED = "a" * 3980 + "⟨… 888 chars omitted …⟩" + "b" * 3980  # within the limit
SHAPED_BIG = "a" * 3980 + "⟨… 12040 chars omitted …⟩" + "b" * 3980  # within the limit, naming 12040
LONG = "c" * 15_000
ENV = "EVIDENCE_STORED_TEXTS"  # a JSON file: the evidence of the check's first, second ... run; the last one repeats


def numbers(text: str) -> list[str]:
    return MARKER.findall(text)


def texts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *evidence: str) -> None:
    path = tmp_path / "texts.json"
    path.write_text(json.dumps({"texts": list(evidence), "n": 0}))
    monkeypatch.setenv(ENV, str(path))


def planned_evidence_check(ctx: Any) -> CheckResult:
    """Fails with the planned evidence until the last one, which passes (it may run in a worker process)."""
    path = Path(os.environ[ENV])
    state = json.loads(path.read_text())
    state["n"] += 1
    path.write_text(json.dumps(state))
    at = min(state["n"], len(state["texts"])) - 1
    if at == len(state["texts"]) - 1:
        return CheckResult(result="PASS", evidence=state["texts"][at], findings=[CheckFinding(status="pass", criterion="c-a")])
    return CheckResult(result="FAIL", evidence=state["texts"][at],
                       findings=[CheckFinding(status="fail", criterion="c-a", message="not yet", place="notes.md")])


def wf() -> Any:
    units = {"a": Step(prompt="Do {request}", tools=["read"],
                       gate=Gate(judge=Judge(stance="V."), criteria=[crit("c-a")], check=planned_evidence_check))}
    return named(Workflow(order=["a"], units=units, issue_repository="acme/x",
                          routing=Routing(description="A step whose gate has a check")))


def last_check(repo: Path, spec: Any) -> dict[str, Any]:
    doc = detail(state_root_path(repo), spec, "demo/T-1")
    assert doc is not None
    return [a for u in doc["units"] for v in u["visits"] for a in v["attempts"]][-1]["check"]  # type: ignore[no-any-return]


def step_prompts(ex: Any) -> list[str]:
    return [c.request.prompt for c in ex.calls if c.kind == "step"]


@pytest.mark.parametrize(("evidence", "omitted", "judge_numbers"), [(SHAPED, None, ["4023"]), (LONG, 7040, ["11040"])])
def test_cev_ac4_cev_ac5_a_result_keeps_its_count_across_the_check_worker_AC1_AC2_AC4_AC6(
        repo: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, evidence: str, omitted: int | None,
        judge_numbers: list[str]) -> None:
    # CEV-AC4, CEV-AC5, AC 1, AC 2, AC 4, AC 6
    texts(tmp_path, monkeypatch, evidence)  # the only run passes
    spec = wf()
    ex = standin("claude", steps=[A_DONE], judges=[judge()])
    out = go(repo, ex, spec)
    assert out.exit_code is ExitCode.FINISHED, out.message
    (rec,) = [r for r in records(repo) if r["kind"] == "check" and r["unit"] == "a"]
    (prompt,) = [c.request.prompt for c in ex.calls if c.kind == "judge"]
    assert numbers(prompt) == judge_numbers
    check = last_check(repo, spec)
    if omitted is None:
        assert "evidence_omitted" not in rec and "evidence_omitted" not in check
    else:
        assert rec["evidence_omitted"] == omitted and check["evidence_omitted"] == omitted


def test_cev_ac6_cev_ac7_a_stored_document_reads_back_with_its_count_or_none_AC3_AC4_AC6() -> None:
    # CEV-AC6, CEV-AC7, AC 3, AC 4, AC 6
    cut, _ = normalise(CheckResult(result="PASS", evidence=LONG))
    assert result_from(to_json(cut)).evidence_omitted == 7040
    doc = to_json(cut)
    doc.pop("evidence_omitted")
    assert result_from(doc).evidence_omitted == 0  # an old document, no key
    for bad in (-5, "7040", True, None, 3.5):
        assert result_from({**to_json(cut), "evidence_omitted": bad}).evidence_omitted == 0, bad


@pytest.mark.parametrize(("first", "numbers_in_retry"), [(LONG, ["13040"]), ("d" * 5000, ["3040"]), ("d" * 2000, [])])
def test_cev_ac8_the_retry_prompt_counts_what_the_first_check_left_out_AC4_AC6(
        repo: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, first: str, numbers_in_retry: list[str]) -> None:
    # CEV-AC5, CEV-AC6, CEV-AC8, AC 4, AC 6
    texts(tmp_path, monkeypatch, first, "ok")
    ex = standin("claude", steps=[A_DONE, A_DONE], judges=[judge(), judge(), judge()])
    out = go(repo, ex, wf())
    assert out.exit_code is ExitCode.FINISHED, out.message
    retry = step_prompts(ex)[1]
    assert "Check evidence:" in retry
    assert numbers(retry) == numbers_in_retry
    if not numbers_in_retry:
        assert first in retry  # all of it


def test_cev_ac6_a_rerun_after_a_usage_limit_keeps_the_count_of_its_retry_inputs_AC4_AC6(
        repo: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    # CEV-AC6, AC 4, AC 6
    texts(tmp_path, monkeypatch, LONG, "ok")
    at = time.time() + 3600
    ex = standin("claude", steps=[A_DONE, refused(at, error_kind="model"), A_DONE], judges=[judge()] * 4)
    assert go(repo, ex, wf()).exit_code is ExitCode.PAUSED
    out = resume(wf(), "T-1", repo, registry(ex), settings=NO_SLEEP)
    assert out.exit_code is ExitCode.FINISHED, out.message
    prompts = step_prompts(ex)
    assert len(prompts) == 3
    assert numbers(prompts[1]) == ["13040"]  # the session the limit ended
    assert numbers(prompts[2]) == ["13040"]  # its rerun, from the persisted inputs


def test_cev_ac7_a_stored_attempt_with_no_count_and_marker_shaped_text_shows_nothing_left_out_AC3_AC6(
        repo: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    # CEV-AC7, AC 3, AC 6
    texts(tmp_path, monkeypatch, SHAPED_BIG, "ok")
    ex = standin("claude", steps=[A_DONE, A_DONE], judges=[judge(), judge(), judge()])
    out = go(repo, ex, wf())
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert numbers(step_prompts(ex)[1]) == ["6025"]  # 7,985 characters cut to 2,000; never the 12040 the text names


def _calibrated(tmp_path: Path, check: dict[str, Any]) -> list[str]:
    tmp_path.mkdir(parents=True)
    spec = tc.spec_at(tmp_path)
    for case_id, bad in (("bad-0", True), ("good-0", False)):
        tc.make_case(spec, case_id, bad)
        folder = cal.calibration_dir(spec.package_root, "review") / case_id / "fixture"
        (folder / "check.json").write_text(json.dumps(check))
        for cid in tc.IDS:  # the fixture changed, so the labels are written again against it
            cal.write_label(spec, "review", case_id, cid, "UNMET" if bad else "MET", "Planted.", "dana", person=True)
    ex = tc.judge_ex(40)
    cal.score(spec, "review", ex, repeats=1, variants=(), write=False)
    return [c.request.prompt for c in ex.calls if c.kind == "judge"]


def test_cev_ac6_cev_ac7_a_calibration_case_keeps_the_count_of_its_recorded_check_AC4_AC6(tmp_path: Path) -> None:
    # CEV-AC6, CEV-AC7, AC 3, AC 4, AC 6
    cut, _ = normalise(CheckResult(result="FAIL", evidence=LONG))
    with_count = _calibrated(tmp_path / "a", {"result": "FAIL", "evidence": cut.evidence, "evidence_omitted": 7040})
    assert with_count and all(numbers(p) == ["11040"] for p in with_count)
    without = _calibrated(tmp_path / "b", {"result": "FAIL", "evidence": SHAPED_BIG})
    assert without and all(numbers(p) == ["4025"] for p in without)  # never the 12040 the text names
