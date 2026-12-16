"""Causes of the environment: when a finding of one files and when it is only recorded (ENC-B1 to ENC-B4). The finding
of a check marked environmental is made by a fixture run; the decisions run against the fake code host over fixture
findings and history lines of several machines."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from tempergraph.constants import ExitCode
from tempergraph.executors.standins import standin
from tempergraph.improve import filing, hold, params
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.filing import Candidate, Outbox, decide
from tempergraph.improve.record import read_findings
from tempergraph.store.layout import state_root_path

from .test_answered_records import pause_env, run_s
from .test_gate_back import A_DONE, _state_file, fail, finding, fixture, plan  # noqa: F401  (the autouse state file)
from .test_run import go, judge

NOW = datetime(2026, 11, 24, 12, 0, tzinfo=UTC)
REPO = "team/notes"


def made(**kw: Any) -> dict[str, Any]:
    base = {"thread": "demo/T-1", "workflow": "demo", "workflow_version": "v1", "machine": "m1", "unit": "draft",
            "cause": "infra:connection", "class": "infra", "side": "engine", "count": 1,
            "fingerprint": "ee12cd34ef56ab78", "remedy": "Recorded", "at": "2026-11-20T10:00:00+00:00"}
    return {**base, **kw}


def cand(attributed: bool = True, **kw: Any) -> Candidate:
    return Candidate(finding=made(**kw), confidence=0.9, attributed=attributed, request_digest="r-now")


def earlier(*machines: str, **kw: Any) -> list[dict[str, Any]]:
    return [made(thread=f"demo/T-{n + 2}", machine=m, request_digest=f"r-{n}", **kw) for n, m in enumerate(machines)]


def test_enc_ac1_a_check_marked_environmental_leaves_a_finding_of_the_workflows_side(repo: Path) -> None:
    # ENC-AC1
    pause_env(finding("a", "no git"), finding("b", "no net"))
    run_s(repo)
    (f,) = [x for x in read_findings(state_root_path(repo), "demo", "T-1") if x["cause"] == "environmental"]
    assert (f["class"], f["side"], f["unit"]) == ("infra", "workflow", "s")
    assert f["failed"] == ["a", "b"]
    text = f["remedy"].lower()
    assert "check" in text and "environment" in text and "prompt" not in text and "step" not in text


def test_enc_ac1_a_check_failure_that_is_not_marked_leaves_no_environmental_finding(repo: Path) -> None:  # ENC-AC1
    plan(fail(finding("c-a", "first")), fail(finding("c-b", "second")))
    ex = standin("claude", steps=[A_DONE, A_DONE], judges=[judge(), judge()])
    assert go(repo, ex, fixture()).exit_code is ExitCode.PAUSED
    assert "environmental" not in {x["cause"] for x in read_findings(state_root_path(repo), "demo", "T-1")}


def test_enc_ac2_a_cause_of_one_machine_is_recorded_local_and_files_nothing(tmp_path: Path) -> None:  # ENC-AC2
    host = MemoryCodeHost()
    box = Outbox.at(tmp_path)
    cases = [(cand(), earlier("m1", "m1")),
             (cand(cause="answer_overrode:environment", side="workflow", criteria={"a": 1}), [])]
    for c, hist in cases:
        d = decide(c, hist, REPO, now=NOW)
        assert (d.action, d.reason, d.counted["machines"]) == ("record", "local", 1), c.finding["cause"]
        assert [(r["op"], r["reason"]) for r in filing.file([d], host, box)] == [("recorded", "local")]
    assert not host.issues and not host.comments


def test_enc_ac2_an_earlier_finding_31_days_old_leaves_its_machine_out(tmp_path: Path) -> None:  # ENC-AC2, ENC-B4
    old = earlier("m2", at="2026-10-24T11:00:00+00:00")
    d = decide(cand(), old, REPO, now=NOW)
    assert (d.reason, d.counted["machines"]) == ("local", 1)
    recent = earlier("m2", at="2026-10-26T11:00:00+00:00")
    assert decide(cand(), recent, REPO, now=NOW).reason == "recurring"


def test_enc_ac3_a_cause_on_two_machines_files_to_the_repository_of_its_side(tmp_path: Path) -> None:  # ENC-AC3
    cases = [(cand(cause="infra:spawn_failed"), filing.ENGINE_REPOSITORY),
             (cand(cause="environmental", side="workflow", failed=["a"]), REPO),
             (cand(attributed=False, cause="environmental", side="workflow", failed=["b"]), REPO)]  # HLF-B5: no answer cause
    for c, repo in cases:
        hist = [{**h, "cause": c.finding["cause"]} for h in earlier("m1", "m2")]
        d = decide(c, hist, REPO, now=NOW)
        assert (d.action, d.reason, d.repo) == ("file", "recurring", repo), c.finding["cause"]
        assert d.counted["machines"] == 2
        host = MemoryCodeHost()
        assert [r["op"] for r in filing.file([d], host, Outbox.at(tmp_path / c.finding["cause"]))] == ["filed"]
        assert [i["repo"] for i in host.issues] == [repo]


def test_enc_ac3_two_threads_on_two_machines_file_recurring_and_one_thread_on_two_machines_is_held() -> None:
    # ENC-AC3, HLF-AC4
    c = cand(cause="infra:spawn_failed")
    two = earlier("m2")
    d = decide(c, two, REPO, now=NOW)
    assert (d.action, d.reason) == ("file", "recurring")
    assert hold.apply(d, two, {}, NOW).action == "file"  # two threads saw it
    same_thread = [made(thread="demo/T-1", machine="m2", cause="infra:spawn_failed")]
    d = decide(c, same_thread, REPO, now=NOW)
    assert (d.action, d.reason, d.counted["machines"]) == ("file", "recurring", 2)
    held = hold.apply(d, same_thread, {}, NOW)
    assert (held.action, held.reason) == ("record", "one_run")


def test_enc_ac3_an_earlier_finding_of_class_designed_counts_its_machine() -> None:  # ENC-AC3, ENC-B4
    hist = earlier("m2", **{"class": "designed"})
    d = decide(cand(cause="infra:spawn_failed"), hist, REPO, now=NOW)
    assert (d.action, d.reason, d.counted["machines"]) == ("file", "recurring", 2)
    same = earlier("m1", **{"class": "infra"})  # the exit's own machine counts once
    assert decide(cand(), same, REPO, now=NOW).reason == "local"


def test_enc_ac3_an_environmental_finding_with_no_failed_is_no_failing_thing() -> None:  # ENC-AC3, ENC-B3
    c = cand(cause="environmental", side="workflow")
    d = decide(c, [{**h, "cause": "environmental"} for h in earlier("m2")], REPO, now=NOW)
    assert (d.action, d.reason) == ("record", "no_failing_thing")


def test_enc_ac2_the_causes_of_the_host_stay_recorded_host() -> None:  # ENC-AC2
    for cause in ("usage_limit", "auth", "slow_host"):
        d = decide(cand(cause=cause, side="host"), earlier("m2", cause=cause), REPO, now=NOW)
        assert (d.action, d.reason) == ("record", "host"), cause


def _no_machine(h: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in h.items() if k != "machine"}


def test_enc_ac2_earlier_lines_that_record_no_machine_count_none(tmp_path: Path) -> None:  # ENC-AC2, ENC-B4
    hist = [_no_machine(h) for h in earlier("m1", "m1", **{"class": "designed"})]
    hist.append({**_no_machine(made(thread="demo/T-9")), "machine": None})
    c = Candidate(finding=_no_machine(made(machine="m1")) | {"machine": "m1"}, confidence=0.9, attributed=True,
                  request_digest="r-now")
    d = decide(c, hist, REPO, now=NOW)
    assert (d.action, d.reason, d.counted["machines"]) == ("record", "local", 1)
    host = MemoryCodeHost()
    assert [r["op"] for r in filing.file([d], host, Outbox.at(tmp_path))] == ["recorded"]
    assert not host.issues and not host.comments


def test_enc_ac3_a_second_recorded_machine_among_lines_with_none_files_recurring(tmp_path: Path) -> None:
    # ENC-AC3, ENC-B4
    hist = [_no_machine(h) for h in earlier("m1")] + earlier("m2")
    d = decide(cand(), hist, REPO, now=NOW)
    assert (d.action, d.reason, d.counted["machines"]) == ("file", "recurring", 2)
    host = MemoryCodeHost()
    assert [r["op"] for r in filing.file([d], host, Outbox.at(tmp_path))] == ["filed"]
    assert len(host.issues) == 1


def test_enc_ac3_min_machines_is_a_parameter_record_of_two() -> None:  # ENC-AC3, ENC-B4
    p = params.PARAMS["environment.min_machines"]
    assert (p.value, p.provenance) == (2, "default_no_data")
