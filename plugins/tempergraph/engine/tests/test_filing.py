"""Filing findings: de-duplication, the pattern rule, uncalibrated stays local, dry run, outbox (SIL-B2, B3, B6,
B7, SIL-B19, SIL-B20, AC-3, AC-4)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from tempergraph.executors.standins import standin
from tempergraph.improve import filing
from tempergraph.improve.codehost import GhCodeHost, MemoryCodeHost
from tempergraph.improve.filing import Candidate, Outbox, decide

from .test_improve import SRC

CANARY = "zebra-canary-91"


def finding(**kw: Any) -> dict[str, Any]:
    base = {"thread": "demo/T-1", "workflow": "demo", "workflow_version": "v1", "machine": "m1", "unit": "draft",
            "cause": "retry_burst", "class": "fault", "side": "workflow", "count": 3, "fingerprint": "ab12cd34ef56ab78",
            "remedy": "Three or more retries", "failed": ["c-fixture"], "at": "2026-11-20T10:00:00+00:00"}
    return {**base, **kw}


def declared_names(f: dict[str, Any]) -> dict[str, Any]:  # LRF-AC2
    """The names a run declares for a fixture finding: its workflow, unit, failed ids and criteria (the failed ids
    and the cause's detail), as the ticket's `declared` holds them."""
    detail = str(f.get("cause") or "").partition(":")[2]
    names = {"workflow": f.get("workflow"), "units": [f.get("unit")],
             "criteria": [*(f.get("failed") or ()), *(f.get("criteria") or ()), detail],
             "checks": [], "aliases": []}
    return {k: ([x for x in v if x] if isinstance(v, list) else v) for k, v in names.items() if v}


def friction(**kw: Any) -> Candidate:
    return Candidate(finding=finding(**kw), confidence=0.9, attributed=True)


def test_filing_rules() -> None:  # SIL-B11, SIL-B12 to SIL-B16, B7, AC 1
    assert decide(friction(), [], "team/notes").action == "file"
    assert decide(friction(side="host", cause="slow_host"), [], "team/notes").reason == "host"
    assert decide(friction(**{"class": "infra"}), [], "team/notes").action == "record"
    low = Candidate(finding=finding(), confidence=0.6, attributed=True)
    assert decide(low, [], "team/notes").reason == "below_count"  # FFD-AC3
    out = Candidate(finding=finding(), lens="outcome", calibrated=False, request_digest="r1")
    assert decide(out, [], "team/notes").reason == "uncalibrated"
    eng = decide(friction(side="executor:claude", cause="unknown_tool_name:Foo"), [], "team/notes")
    assert eng.repo == filing.ENGINE_REPOSITORY  # SIL-AC4: executor causes go to the engine


def test_pattern_rule() -> None:  # SIL-B3, IMD-B1 local scope
    out = Candidate(finding=finding(), lens="outcome", calibrated=True, request_digest="r1")
    hist = [finding(thread="demo/T-2", request_digest="r2"), finding(thread="demo/T-3", request_digest="r2")]
    d = decide(out, hist, "team/notes", now=NOW)
    assert d.action == "record" and d.reason == "pattern_not_met" and d.counts["requests"] == 2
    hist.append(finding(thread="demo/T-4", request_digest="r3"))
    assert decide(out, hist, "team/notes", now=NOW).action == "file"
    old = [finding(thread=f"demo/O-{n}", request_digest=f"o{n}", at="2026-01-01T00:00:00+00:00") for n in range(5)]
    assert decide(out, old, "team/notes", now=NOW).reason == "pattern_not_met"  # outside 30 days
    eng = Candidate(finding=finding(side="engine", cause="engine_error"), lens="outcome", calibrated=True)
    assert decide(eng, [], "team/notes").action == "file"  # one clear engine fault is enough


NOW = datetime(2026, 11, 24, 12, 0, tzinfo=UTC)


def seen(*threads: str, **kw: Any) -> list[dict[str, Any]]:
    """The fingerprint recorded in other runs: one finding per thread, each with its own request digest."""
    return [finding(thread=f"demo/{t}", request_digest=f"r-{t}", **kw) for t in threads]


def attributed(conf: float | None, ok: bool = True, earlier: tuple[bool, ...] = (), **kw: Any) -> Candidate:
    return Candidate(finding=finding(**kw), confidence=conf, attributed=ok, request_digest="r-now",
                     earlier_answers=earlier)


def test_friction_files_by_the_pattern_count_or_by_confidence() -> None:  # FFD-AC1, SIL-AC36, SIL-AC34, SIL-AC35, FFD-AC17
    hist = seen("T-2", "T-3")
    d = decide(attributed(0.5, earlier=(True, False)), hist, "team/notes", now=NOW)  # (true, false, true) files
    assert d.action == "file" and d.reason == "pattern_met" and d.counts["runs"] == 3 and d.counts["requests"] == 3
    assert d.repo == "team/notes"
    assert decide(attributed(0.5, earlier=(True,)), hist, "team/notes", now=NOW).action == "file"  # (true, true)
    assert decide(attributed(0.5, ok=True, earlier=(False,)), hist, "team/notes", now=NOW).action == "record"  # tie
    assert decide(attributed(0.5, ok=False, earlier=(True,)), hist, "team/notes", now=NOW).action == "record"
    assert decide(attributed(0.5, earlier=(False, False)), hist, "team/notes", now=NOW).reason == "not_attributed"
    one = decide(attributed(0.5), hist, "team/notes", now=NOW)  # one recorded answer, count met, below the floor
    assert one.action == "record" and one.reason == "few_answers"
    assert decide(attributed(0.8), [], "team/notes", now=NOW).action == "file"  # one answer at the floor files
    assert decide(attributed(0.5), [], "team/notes", now=NOW).action == "record"
    by_conf = decide(attributed(0.9), [], "team/notes", now=NOW)  # by confidence, with no pattern figure
    assert by_conf.action == "file" and by_conf.reason == "fault" and by_conf.counts == {}


def test_the_pattern_count_takes_only_fault_lines() -> None:  # SIL-AC56, AC 6
    designed = seen("T-2", "T-3", "T-4", **{"class": "designed"})
    d = decide(attributed(0.5, earlier=(True,)), designed, "team/notes", now=NOW)
    assert d.action == "record" and d.reason == "below_count" and d.counted["runs"] == 1
    faults = seen("T-2", "T-3", "T-4", **{"class": "fault"})
    f = decide(attributed(0.5, earlier=(True,)), faults, "team/notes", now=NOW)
    assert f.action == "file" and f.reason == "pattern_met"


def test_recorded_answers_reads_loop_judged_inside_the_window(tmp_path: Path) -> None:  # FFD-AC1, SIL-AC36
    import json

    def put(task: str, ts: str, *flags: bool) -> None:
        d = tmp_path / "runs" / "demo" / task
        d.mkdir(parents=True, exist_ok=True)
        rows = [{"ts": ts, "kind": "loop_judged", "answers": [
            {"fingerprint": "fp1", "attributed": f, "confidence": 0.5} for f in flags]},
                {"ts": ts, "kind": "loop_started"}]
        with open(d / "loop.jsonl", "a", encoding="utf-8") as fh:
            fh.write("not json\n" + "".join(json.dumps(r) + "\n" for r in rows))

    put("T-1", "2026-11-20T10:00:00+00:00", True)
    put("T-2", "2026-11-22T10:00:00+00:00", False)
    put("T-3", "2026-01-01T10:00:00+00:00", True)  # older than `pattern_rule.window_days`
    got = filing.recorded_answers(tmp_path, "demo", now=NOW)
    assert got == {"fp1": [True, False]}
    assert filing.recorded_answers(tmp_path / "none", "demo", now=NOW) == {}


def test_each_unfiled_friction_finding_has_one_reason() -> None:  # FFD-AC2, FFD-AC3, SIL-AC35
    hist = seen("T-2", "T-3")
    assert decide(attributed(None, ok=False), hist, "team/notes", now=NOW).reason == "not_judged"  # SIL-B35
    for conf in (0.1, 0.9):  # this exit's answer not attributed: at any confidence and any count
        assert decide(attributed(conf, ok=False), hist, "team/notes", now=NOW).reason == "not_attributed"
        assert decide(attributed(conf, ok=False), [], "team/notes", now=NOW).reason == "not_attributed"
    assert decide(attributed(0.5), hist, "team/notes", now=NOW).reason == "few_answers"
    assert decide(attributed(0.5, earlier=(False,)), hist, "team/notes", now=NOW).reason == "not_attributed"
    assert decide(attributed(0.5, earlier=(False, False)), hist, "team/notes", now=NOW).reason == "not_attributed"
    assert decide(attributed(0.5), [], "team/notes", now=NOW).reason == "below_count"
    same_request = [finding(thread=f"demo/T-{n}", request_digest="r-now") for n in (2, 3)]  # three runs, one request
    assert decide(attributed(0.5), same_request, "team/notes", now=NOW).reason == "below_count"
    old = seen("T-2", "T-3", at="2026-01-01T00:00:00+00:00")  # outside `pattern_rule.window_days`
    assert decide(attributed(0.5), old, "team/notes", now=NOW).reason == "below_count"
    reasons = {decide(attributed(c, ok=ok, earlier=e), h, "team/notes", now=NOW).reason
               for c in (None, 0.1, 0.5, 0.9) for ok in (True, False) for e in ((), (True,), (False,), (True, False))
               for h in ([], hist)}
    assert "below_floor" not in reasons


def test_a_request_counts_once_per_thread() -> None:  # SIL-AC47, SIL-AC9
    out = Candidate(finding=finding(), lens="outcome", calibrated=True, request_digest="r1")
    # two runs share a request and one holds two digests: the thread counts by the first it recorded
    hist = [finding(thread="demo/T-2", request_digest="r2"), finding(thread="demo/T-3", request_digest="r2"),
            finding(thread="demo/T-3", request_digest="r3", at="2026-11-21T10:00:00+00:00")]
    d = decide(out, hist, "team/notes", now=NOW)
    assert d.action == "record" and d.reason == "pattern_not_met" and d.counts["requests"] == 2
    three = [finding(thread=f"demo/T-{n}", request_digest=f"r{n}") for n in (2, 3)]
    assert decide(out, three, "team/notes", now=NOW).action == "file"  # three runs, three requests
    fr = attributed(0.5)
    two = [finding(thread="demo/T-2", request_digest="r-now"), finding(thread="demo/T-3", request_digest="r3"),
           finding(thread="demo/T-3", request_digest="r4", at="2026-11-21T10:00:00+00:00")]
    assert decide(fr, two, "team/notes", now=NOW).reason == "below_count"  # friction lens: 2 requests, not 4


def test_a_judged_fault_carries_the_counted_figures() -> None:  # FFD-AC4, FFD-AC5
    hist = seen("T-2", "T-3")
    cases = [attributed(0.5, earlier=(True,)), attributed(0.9), attributed(0.5), attributed(0.5, earlier=(False,)),
             attributed(0.5, ok=False), attributed(0.2)]
    for c in cases:
        d = decide(c, hist, "team/notes", now=NOW)
        assert {*d.counted} == {"runs", "requests", "machines"} and all(type(v) is int for v in d.counted.values())
    assert decide(attributed(0.9), hist, "team/notes", now=NOW).counts == {}  # by confidence: no pattern figures
    by_conf = decide(attributed(0.9), hist, "team/notes", now=NOW)
    assert "pattern " not in filing.body(by_conf)
    met = decide(attributed(0.5, earlier=(True,)), hist, "team/notes", now=NOW)
    assert met.counts and "runs 3" in filing.body(met) and "pattern " in filing.body(met)
    assert decide(attributed(None, ok=False), hist, "team/notes", now=NOW).counted == {}  # not_judged
    assert decide(attributed(0.9, **{"class": "designed"}), hist, "team/notes", now=NOW).counted == {}
    assert decide(attributed(0.9, **{"class": "infra"}), hist, "team/notes", now=NOW).counted == {"machines": 1}


def test_a_count_met_friction_finding_follows_dry_run_sides_and_dedup(tmp_path: Path) -> None:
    # SIL-AC36, SIL-AC37, SIL-AC34, AC 6
    hist = seen("T-2", "T-3")
    d = decide(attributed(0.5, earlier=(True,)), hist, "team/notes", now=NOW)
    host = MemoryCodeHost()
    res = filing.file([d], host, Outbox.at(tmp_path), dry_run=True)  # SIL-AC36
    assert [r["op"] for r in res] == ["would_file"] and not host.issues and not host.comments
    eng = decide(attributed(0.5, earlier=(True,), side="engine", cause="engine_error"),
                 seen("T-2", "T-3", side="engine", cause="engine_error"), "team/notes", now=NOW)
    ex = decide(attributed(0.5, earlier=(True,), side="executor:claude", cause="unknown_tool_name:Foo"),
                seen("T-2", "T-3", side="executor:claude", cause="unknown_tool_name:Foo"), "team/notes", now=NOW)
    assert eng.action == ex.action == "file" and eng.repo == ex.repo == filing.ENGINE_REPOSITORY  # SIL-AC37
    assert d.repo == "team/notes"
    host_side = decide(attributed(0.5, side="host", cause="slow_host"),
                       seen("T-2", "T-3", side="host", cause="slow_host"), "team/notes", now=NOW)
    assert host_side.action == "record" and host_side.reason == "host" and host_side.repo is None
    box = Outbox.at(tmp_path)
    assert filing.file([d], host, box)[0]["op"] == "filed"
    assert filing.file([d], host, box)[0]["op"] == "commented" and len(host.issues) == 1 and len(host.comments) == 1


def test_a_filed_or_commented_result_names_the_repository_and_number(tmp_path: Path) -> None:  # FFD-AC5, ISS-AC11
    d = decide(attributed(0.5, earlier=(True,)), seen("T-2", "T-3"), "team/notes", now=NOW)
    host = MemoryCodeHost()
    box = Outbox.at(tmp_path)
    (filed,) = filing.file([d], host, box)
    assert filed["op"] == "filed" and filed["repo"] == "team/notes"
    (commented,) = filing.file([d], host, box)
    assert commented["op"] == "commented" and commented["repo"] == "team/notes"
    assert commented["number"] == host.issues[0]["number"] and isinstance(commented["number"], int)


def test_dedup_retry_dry_run_and_outbox(tmp_path: Path) -> None:  # SIL-B2, B6, SIL-B19, SIL-B20, SIL-AC3, SIL-AC10, ISS-AC15
    host = MemoryCodeHost()
    box = Outbox.at(tmp_path)
    d = decide(friction(), [], "team/notes")
    assert filing.file([d], host, box, dry_run=True)[0]["op"] == "would_file" and not host.issues
    assert filing.file([d], host, box)[0]["op"] == "filed"
    assert filing.file([d], host, box)[0]["op"] == "commented" and len(host.issues) == 1
    host.issues[0]["body"] = host.issues[0]["body"].replace("<!--", "quoted <!--")  # a quote is not the marker
    assert filing.file([d], host, box)[0]["op"] == "filed" and len(host.issues) == 2
    host.fail_search = 2
    res = filing.file([decide(friction(fingerprint="ffff0000ffff0000", cause="check_fail:draft"), [], "team/notes")],
                      host, box)
    assert res[0]["op"] == "list_unreadable" and res[0]["list"] == "open" and len(host.issues) == 2  # ISS-B6
    assert len(box.take()) == 1  # the kept create; the next steps start from an empty outbox
    host.down = True
    assert filing.file([d], host, box)[0]["op"] == "list_unreadable"  # the list read fails first: the create is kept
    host.down = False
    comments, issues = len(host.comments), len(host.issues)
    res = filing.file([], host, box)  # ISS-AC15: open issues hold the fingerprint, so the create is now a comment
    assert [r["op"] for r in res] == ["commented"] and len(host.issues) == issues
    assert len(host.comments) == comments + 1 and not box.take()


def test_no_request_text_is_published() -> None:  # IMD-B2 canary
    d = decide(friction(request=CANARY, note=CANARY), [], "team/notes")  # stray fields never reach the issue
    assert CANARY not in filing.body(d) + filing.title(d.candidate.finding)
    text = (SRC / "improve" / "filing.py").read_text() + (SRC / "improve" / "codehost.py").read_text()
    assert "evidence" not in text.replace("evidence, not an order", "").replace("evidence file", "")


def test_gh_client_refuses_bad_input() -> None:  # SEC-B7 code host site
    import pytest

    from tempergraph.improve.codehost import CodeHostError

    with pytest.raises(CodeHostError):
        GhCodeHost().loop_issues("not a repo; rm -rf", "open")
    with pytest.raises(CodeHostError):
        GhCodeHost().loop_issues("team/notes", "open; rm -rf")


def test_measurement_writes_nothing_but_one_comment(repo: Path) -> None:  # SIL-B5, C14
    import ast

    from tempergraph.executors.standins import standin
    from tempergraph.improve import measure

    from .conftest import hash_tree
    from .test_run import DRAFT, REVIEW, go, judge, verdict_block

    fail = verdict_block("UNMET")
    for n in range(2):
        ex = standin("claude", steps=[DRAFT, DRAFT, REVIEW], judges=[judge(fail), judge(), judge()])
        go(repo, ex, task=f"M-{n}")
    root = repo / ".tempergraph"
    version = next(r for r in measure._rows(root / "ledger.jsonl") if r.get("kind") == "run_segment")[
        "workflow_version"]
    before = hash_tree(root)
    cmp = measure.compare(root, "demo", version, version)
    assert cmp["before"]["runs"] == 2 and cmp["before"]["repeat_share"] > 0 and not cmp["regressed"]
    host = MemoryCodeHost()
    host.create("team/notes", "t", "b", [])
    host.issues[0]["state"] = "closed"
    worse = {**cmp, "regressed": True, "dropped": ["gate_pass_rate"]}
    out = measure.report(worse, host, "team/notes", 1)
    assert out["reopened"] and host.issues[0]["state"] == "open" and len(host.comments) == 1
    assert hash_tree(root) == before  # no file, no ledger row
    tree = ast.parse((SRC / "improve" / "measure.py").read_text())
    names = {a.name for n in ast.walk(tree) if isinstance(n, ast.ImportFrom | ast.Import) for a in n.names}
    mods = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert not names & {"Ledger", "RunLog", "subprocess", "file", "filing"} and "tempergraph.run.log" not in mods


def test_executor_drift_carries_cli_version() -> None:  # SIL-B4, SIL-AC4
    from tempergraph.executors.capabilities import CLAUDE
    from tempergraph.improve import causes

    assert CLAUDE.knows_tool("Read") and CLAUDE.knows_tool("mcp__x__y") and not CLAUDE.knows_tool("Teleport")
    rec = [{"kind": "agent_run", "session_key": "draft.step.1", "executor": "claude", "cli_version": "2.1.0",
            "unknown_tools": ["Teleport"]}]
    (f,) = causes.derive(rec)
    assert f["executor_version"] == "2.1.0" and f["cause"] == "unknown_tool_name:Teleport"
    fnd = finding(side="executor:claude", cause=f["cause"], executor_version="2.1.0")
    d = decide(Candidate(finding=fnd, confidence=0.9, attributed=True), [], "team/notes")
    assert d.repo == filing.ENGINE_REPOSITORY and "`2.1.0`" in filing.body(d)
    assert "executor:claude" in filing._labels(fnd)


def test_ffd_ac17_a_finding_files_only_when_it_names_a_unit_and_a_failing_thing() -> None:  # FFD-AC17
    def d(c: Candidate, hist: list[dict[str, Any]] | None = None) -> Any:
        return decide(c, hist or [], "team/notes", now=NOW)

    nothing = d(attributed(0.9, failed=[]))
    assert nothing.action == "record" and nothing.reason == "no_failing_thing" and nothing.repo is None
    assert not nothing.counts
    no_unit = d(attributed(0.9, unit=""))
    assert no_unit.action == "record" and no_unit.reason == "no_failing_thing"
    assert d(attributed(0.9, failed=["c-1"])).action == "file"
    assert d(attributed(0.9, failed=[], criteria={"c-1": 1})).action == "file"
    for cause, side in (("judge_blocked:c-1", "workflow"), ("tool_access:undeclared_tool", "executor:claude"),
                        ("unknown_tool_name:Foo", "executor:claude"), ("grant_missing:shell", "workflow")):
        assert d(attributed(0.9, failed=[], cause=cause, side=side)).action == "file", cause
    assert d(attributed(0.9, failed=[], cause="judge_blocked")).reason == "no_failing_thing"
    hist = seen("T-2", "T-3")
    bare_hist = seen("T-2", "T-3", failed=[])  # a count takes the findings of the same key ids or none (CID-B4)
    for cand, reason in ((attributed(None, ok=False, failed=[]), "not_judged"),
                         (attributed(0.9, ok=False, failed=[]), "not_attributed"),
                         (attributed(0.5, failed=[]), "few_answers"),
                         (attributed(0.5, failed=[], earlier=(False,)), "not_attributed")):
        assert d(cand, bare_hist).reason == reason
        named = Candidate(finding=finding(), confidence=cand.confidence, attributed=cand.attributed,
                          request_digest="r-now", earlier_answers=cand.earlier_answers)
        assert d(named, hist).reason == reason
    assert d(attributed(0.5, failed=[])).reason == "below_count"
    count_cause = {"cause": "retry_passed_unchanged:blocked", "failed": [], "criteria": {"c-1": 1}}  # files by the count alone
    cnt = d(attributed(0.5, **count_cause), seen("T-2", "T-3", **count_cause))
    assert cnt.action == "file" and cnt.reason == "pattern_met"
    bare = {"cause": "retry_passed_unchanged:blocked", "failed": [], "criteria": {}}  # the count is met, no id is held
    held = d(attributed(0.5, **bare), seen("T-2", "T-3", **bare))
    assert held.action == "record" and held.reason == "no_failing_thing" and held.repo is None
    assert d(attributed(0.5, **bare), seen("T-2", **bare)).reason == "below_count"  # a count not met keeps its reason
    cause = "retry_passed_unchanged:budget"  # FFD-B7: the one cause that files by its count with no judge answer
    assert d(attributed(0.5, cause=cause, failed=[]), seen("T-2", "T-3", cause=cause, failed=[])).reason == \
        "no_failing_thing", cause
    assert d(attributed(0.5, cause=cause), seen("T-2", "T-3", cause=cause)).reason == "pattern_met", cause
    for cause in ("retry_same_failure", "upstream_confirmed:draft", "answer_overrode:check"):  # decided by the judge
        assert d(attributed(0.5, cause=cause), seen("T-2", "T-3", cause=cause)).reason == "few_answers", cause
        assert d(attributed(None, cause=cause), seen("T-2", "T-3", cause=cause)).reason == "not_judged", cause
    one = d(attributed(0.9, failed=[], cause="resume_no_progress", count=2))
    assert one.action == "record" and one.reason == "no_failing_thing"  # a count of two names no failing thing
    assert d(attributed(0.9, cause="resume_no_progress", count=2)).action == "file"  # one that holds an id files
    assert d(attributed(0.9, failed=[], cause="resume_no_progress", count=1)).reason == "below_count"
    err = d(attributed(0.9, failed=[], cause="engine_error", errors=["workspace_refused"]))
    assert err.action == "file"  # a held error class is a failing thing at a unit
    assert d(attributed(0.9, failed=[], cause="engine_error")).reason == "no_failing_thing"
    assert d(attributed(0.9, failed=[], cause="engine_error", errors=["workspace_refused"], unit="")).reason == \
        "no_failing_thing"


def test_ffd_ac18_a_designed_finding_is_recorded_designed_and_files_nothing(tmp_path: Path) -> None:  # FFD-AC18
    for cause in ("input", "agent_decided:escalation"):
        hist = seen("T-2", "T-3", "T-4", cause=cause, **{"class": "designed"})
        for conf in (0.9, None):
            c = attributed(conf, cause=cause, **{"class": "designed"})
            dec = decide(c, hist, "team/notes", now=NOW)
            assert dec.action == "record" and dec.reason == "designed"
            host = MemoryCodeHost()
            box = Outbox.at(tmp_path / cause.replace(":", "_") / str(conf))
            res = filing.file([dec], host, box)
            assert [r["op"] for r in res] == ["recorded"] and res[0]["reason"] == "designed"
            assert not host.issues and not host.comments and not box.entries()
    faults = seen("T-2", "T-3", cause="retry_passed_unchanged:blocked")
    f = decide(attributed(0.9, cause="retry_passed_unchanged:blocked"), faults, "team/notes", now=NOW)
    assert f.action == "file" and f.reason == "pattern_met"


def test_ffd_ac18_a_trip_back_and_an_environment_override_are_no_longer_designed() -> None:  # FFD-AC18 (FFD-B18 third)
    tb = {"cause": "trip_back:a", "class": "fault", "repeat_class": "avoidable", "signals": {"defect_elsewhere": 1}}
    d = decide(attributed(0.9, **tb), seen("T-2", "T-3", **tb), "team/notes", now=NOW)
    assert d.action == "file" and d.reason != "designed"
    env = {"cause": "answer_overrode:environment", "class": "infra", "criteria": {"c-a": 1}}
    d = decide(attributed(0.9, **env), seen("T-2", "T-3", **env), "team/notes", now=NOW)
    assert d.action == "record" and d.reason == "local" and d.reason != "designed"


REPEAT = {"cause": "check_fail:draft", "signals": {"repeated": 1}}


def test_ffd_ac11_ffd_ac19_a_polish_or_undecided_finding_is_recorded_whatever_its_count_and_judge(
        tmp_path: Path) -> None:  # FFD-AC11, FFD-AC19, RPC-AC8
    for klass in ("polish", "undecided"):
        kw = {**REPEAT, "repeat_class": klass}
        hist = seen("T-2", "T-3", "T-4", **kw)
        for dry in (False, True):
            dec = decide(attributed(0.9, earlier=(True, True), **kw), hist, "team/notes", now=NOW)
            assert dec.action == "record" and dec.reason == klass and dec.repo is None
            host = MemoryCodeHost()
            box = Outbox.at(tmp_path / klass / str(dry))
            res = filing.file([dec], host, box, dry_run=dry)
            assert [r["op"] for r in res] == ["recorded"] and res[0]["reason"] == klass
            assert not host.issues and not host.comments and not box.entries()
        count = decide(attributed(0.9, cause="retry_passed_unchanged:blocked", repeat_class=klass), seen(
            "T-2", "T-3", cause="retry_passed_unchanged:blocked"), "team/notes", now=NOW)
        assert count.reason == klass  # a cause that files by its count is recorded too
    kw = {**REPEAT, "repeat_class": "avoidable"}
    ok = decide(attributed(0.9, **kw), [], "team/notes", now=NOW)
    assert ok.action == "file"
    assert filing.file([ok], MemoryCodeHost(), Outbox.at(tmp_path / "a"))[0]["op"] == "filed"


def test_ffd_ac15_the_pattern_rule_leaves_out_earlier_polish_and_undecided_lines() -> None:  # FFD-AC15
    for klass in ("polish", "undecided"):
        hist = seen("T-2", "T-3", "T-4", repeat_class=klass)
        d = decide(attributed(0.5, earlier=(True,)), hist, "team/notes", now=NOW)
        assert d.action == "record" and d.reason == "below_count" and d.counted["runs"] == 1
    for kw in ({}, {"repeat_class": "avoidable"}):  # a line with no repeat_class counts
        d = decide(attributed(0.5, earlier=(True,)), seen("T-2", "T-3", **kw), "team/notes", now=NOW)
        assert d.action == "file" and d.reason == "pattern_met"
    old = seen("T-2", "T-3", recovered=True)  # `recovered` is no longer read (FFD-B15)
    assert decide(attributed(0.5, earlier=(True,)), old, "team/notes", now=NOW).action == "file"


def _ticket_with(root: Path, n: int, **over: Any) -> dict[str, Any]:
    from tempergraph.improve import record

    from .test_loop_child import friction_ticket

    t = friction_ticket(root, n, causes=("check_fail:draft", "judge_blocked:c-a"), second_run=True)  # HLF-B1
    path = record.findings_path(root, "demo", f"F-{n}")
    doc = json.loads(path.read_text())
    for f in doc["findings"]:
        f.update(over.get(f["cause"], {}))
    path.write_text(json.dumps(doc))
    return t


def test_rpc_ac8_ffd_ac19_the_records_of_a_decision_hold_the_class_and_signals(tmp_path: Path) -> None:  # RPC-AC8, FFD-AC19
    from tempergraph.improve import child

    from .test_loop_child import judge_says, loop_rows
    from .test_run import registry

    root = tmp_path / ".tempergraph"
    over = {"check_fail:draft": {"repeat_class": "avoidable", "signals": {"repeated": 1}},
            "judge_blocked:c-a": {"repeat_class": "polish", "signals": {"repaired": 2}}}
    reg = registry(standin("claude", judges=[judge_says(0.9) for _ in range(4)]))
    host = MemoryCodeHost()
    dry = _ticket_with(root, 1, **over)
    dry["dry_run"] = True
    child.process(dry, reg, host)
    rows = loop_rows(root, "F-1")
    would = [r for r in rows if r.get("op") == "would_file"]
    assert len(would) == 1 and would[0]["repeat_class"] == "avoidable" and would[0]["signals"] == {"repeated": 1}
    held = [r for r in rows if r.get("op") == "recorded"]
    assert len(held) == 1 and held[0]["reason"] == "polish" and held[0]["repeat_class"] == "polish"
    assert held[0]["signals"] == {"repaired": 2} and not host.issues
    child.process(_ticket_with(root, 2, **over), reg, host)
    (filed,) = [r for r in loop_rows(root, "F-2") if r["kind"] == "issue_filed"]
    assert filed["repeat_class"] == "avoidable" and filed["signals"] == {"repeated": 1}
    child.process(_ticket_with(root, 3, **over), reg, host)
    (seen_again,) = [r for r in loop_rows(root, "F-3") if r["kind"] == "issue_commented"]
    assert seen_again["repeat_class"] == "avoidable" and seen_again["signals"] == {"repeated": 1}


def test_ffd_ac5_the_issue_filed_record_of_an_environment_finding_holds_recurring_and_machines(tmp_path: Path) -> None:  # FFD-AC5
    from tempergraph.improve import child

    from .test_loop_child import judge_says, loop_rows
    from .test_run import registry

    root = tmp_path / ".tempergraph"
    env = {"cause": "infra:spawn_failed", "class": "infra", "side": "engine"}
    reg = registry(standin("claude", judges=[judge_says(0.9) for _ in range(4)]))
    host = MemoryCodeHost()

    def ticket(n: int, machine: str) -> dict[str, Any]:
        from tempergraph.improve import record

        from .test_loop_child import friction_ticket

        t = friction_ticket(root, n, causes=("slow_step",))
        path = record.findings_path(root, "demo", f"F-{n}")
        doc = json.loads(path.read_text())
        fp = record.fingerprint("engine", "demo", "infra:spawn_failed", "draft")
        doc["findings"] = [{**doc["findings"][0], **env, "machine": machine, "fingerprint": fp}]
        path.write_text(json.dumps(doc))
        t["fingerprints"] = [fp]
        return t

    child.process(ticket(1, "m-one"), reg, host)
    (first,) = [r for r in loop_rows(root, "F-1") if r.get("op") == "recorded"]
    assert first["reason"] == "local" and first["machines"] == 1 and not host.issues
    child.process(ticket(2, "m-two"), reg, host)
    (filed,) = [r for r in loop_rows(root, "F-2") if r["kind"] == "issue_filed"]
    assert filed["reason"] == "recurring" and filed["machines"] == 2
    assert "repeat_class" not in filed and "signals" not in filed
