"""The share rule of a `rate` cause on the count path (FFD-B10 to FFD-B15): the thread count, the three reasons, the
confidence path and the pattern rule leaving out a recovered line."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from tempergraph.improve import filing, params
from tempergraph.improve.filing import Candidate, decide

NOW = datetime(2026, 11, 29, 12, 0, tzinfo=UTC)
REPO = "team/notes"


def finding(cause: str = "idle_burn", *, thread: str = "demo/T-1", **extra: Any) -> dict[str, Any]:
    return {"kind": "finding", "thread": thread, "workflow": "demo", "unit": "draft", "cause": cause,
            "class": "fault", "side": "workflow", "count": 1, "remedy": "r", "fingerprint": f"fp-{cause}",
            "at": NOW.isoformat(), "request_digest": "r1", "machine": "m", **extra}


def hist(cause: str, ns: list[int], *, recovered: dict[int, bool] | None = None) -> list[dict[str, Any]]:
    out = []
    for n in ns:
        extra: dict[str, Any] = {}
        if recovered and n in recovered:
            extra["recovered"] = recovered[n]
        out.append(finding(cause, thread=f"demo/T-{n}", request_digest=f"r{n}",
                           at=(NOW - timedelta(days=1)).isoformat(), **extra))
    return out


def cand(cause: str = "idle_burn", *, threads: int | None = 8, confidence: float | None = 0.5,
         attributed: bool = True, answers: tuple[bool, ...] = (True, True), **extra: Any) -> Candidate:
    return Candidate(finding=finding(cause, **extra), confidence=confidence, attributed=attributed,
                     request_digest="r1", earlier_answers=answers, threads_final=threads)


def test_ffd_ac10_the_two_parameters_hold_their_defaults_and_sources() -> None:  # FFD-AC10, AC 2
    for name, value in (("base_rate.min_threads", 6), ("base_rate.max_share", 0.5)):
        p = params.PARAMS[name]
        assert p.value == value and p.provenance == "default_no_data"
        assert "FFD-B10" in p.source and "FFD-B12" in p.source


# ---- the thread count ----

def _loop(root: Path, task: str, *rows: dict[str, Any] | str) -> None:
    d = root / "runs" / "demo" / task
    d.mkdir(parents=True, exist_ok=True)
    (d / "loop.jsonl").write_text("\n".join(r if isinstance(r, str) else json.dumps(r) for r in rows) + "\n")


def _run(root: Path, task: str, *origins: str) -> None:
    d = root / "runs" / "demo" / task
    d.mkdir(parents=True, exist_ok=True)
    (d / "run.jsonl").write_text("\n".join(json.dumps({"kind": "run_started", "origin": o}) for o in origins) + "\n")


def _summary(days_ago: float) -> dict[str, Any]:
    return {"kind": "loop_summary", "ts": (NOW - timedelta(days=days_ago)).isoformat()}


def test_ffd_ac14_the_threads_that_reached_a_final_exit_are_counted_once_each(tmp_path: Path) -> None:  # FFD-AC14, AC 3
    assert filing.final_threads(tmp_path, "demo", "own", now=NOW) == 1  # no summary: the exit's own thread
    _loop(tmp_path, "a", _summary(1), _summary(2))  # two summaries, one thread
    assert filing.final_threads(tmp_path, "demo", "own", now=NOW) == 2
    _loop(tmp_path, "old", _summary(31))  # outside the window
    _loop(tmp_path, "trial", _summary(1))
    _run(tmp_path, "trial", "trial")
    _loop(tmp_path, "scen", _summary(1))
    _run(tmp_path, "scen", "scenario", "evals")
    assert filing.final_threads(tmp_path, "demo", "own", now=NOW) == 2
    _loop(tmp_path, "mixed", _summary(1))
    _run(tmp_path, "mixed", "trial", "cli")  # one segment that was not a trial
    _loop(tmp_path, "norun", _summary(1))  # no run.jsonl: not a trial
    _loop(tmp_path, "bad", "{not json", _summary(1))  # a malformed line is skipped
    assert filing.final_threads(tmp_path, "demo", "own", now=NOW) == 5
    _loop(tmp_path, "own", _summary(1))  # the exit's own thread counts once
    assert filing.final_threads(tmp_path, "demo", "own", now=NOW) == 5


# ---- the share rule ----

def test_ffd_ac10_ffd_ac12_a_rate_finding_files_under_the_share_and_records_over_it() -> None:  # FFD-AC10, FFD-AC12, AC 4
    h = hist("idle_burn", [2, 3])  # with the exit: 3 runs of 8 threads
    d = decide(cand(threads=8), h, REPO, now=NOW)
    assert (d.action, d.reason) == ("file", "pattern_met")
    h4 = hist("idle_burn", [2, 3, 4])  # 4 of 8
    d = decide(cand(threads=8), h4, REPO, now=NOW)
    assert (d.action, d.reason) == ("record", "base_rate")
    assert d.counted["threads_with"] == 4 and d.counted["threads_final"] == 8 and d.counted["share"] == 0.5
    d = decide(cand(threads=5), h4, REPO, now=NOW)
    assert (d.action, d.reason) == ("record", "base_rate_unknown")
    d = decide(cand(threads=None), h, REPO, now=NOW)
    assert (d.action, d.reason) == ("record", "base_rate_unknown")


def test_ffd_ac10_the_exact_ratio_decides_and_the_decision_does_not_round() -> None:  # FFD-AC10
    h = hist("idle_burn", [2, 3])
    d = decide(cand(threads=6), h, REPO, now=NOW)  # 3 of 6 = 0.5
    assert (d.action, d.reason) == ("record", "base_rate")
    d = decide(cand(threads=7), h, REPO, now=NOW)  # 3/7 = 0.4286
    assert (d.action, d.reason) == ("file", "pattern_met") and d.counted["share"] == 3 / 7
    h250 = hist("idle_burn", list(range(2, 249)))  # 248 runs of 500: 0.496
    d = decide(cand(threads=500), h250, REPO, now=NOW)
    assert (d.action, d.reason) == ("file", "pattern_met") and d.counted["share"] == 0.496


def test_ffd_ac10_not_attributed_and_below_count_come_before_the_share() -> None:  # FFD-AC10
    d = decide(cand(threads=8, answers=(False,)), hist("idle_burn", [2, 3]), REPO, now=NOW)
    assert d.reason == "not_attributed"  # one of two answers is attributed: no majority
    d = decide(cand(threads=8, answers=(False, False)), hist("idle_burn", [2, 3]), REPO, now=NOW)
    assert d.reason == "not_attributed"
    d = decide(cand(threads=8), hist("idle_burn", [2]), REPO, now=NOW)
    assert (d.action, d.reason) == ("record", "below_count")
    d = decide(cand(threads=3), hist("idle_burn", [2]), REPO, now=NOW)
    assert d.reason == "below_count"


def test_ffd_ac13_a_confident_rate_finding_files_by_fault_whatever_its_share() -> None:  # FFD-AC13, AC 5
    h = hist("context_bloat", [2, 3, 4, 5, 6, 7, 8])  # 8 of 8
    d = decide(cand("context_bloat", threads=8, confidence=0.8), h, REPO, now=NOW)
    assert (d.action, d.reason) == ("file", "fault") and d.counted["share"] == 1.0
    d = decide(cand("context_bloat", threads=8, confidence=0.7), h, REPO, now=NOW)
    assert (d.action, d.reason) == ("record", "base_rate")
    d = decide(cand("check_fail", threads=5, confidence=0.8, recovered=True), hist("check_fail", [2, 3]), REPO,
               now=NOW)
    assert (d.action, d.reason) == ("file", "fault")
    d = decide(cand("context_bloat", threads=8, confidence=0.8), [], REPO, now=NOW)  # pattern rule not met
    assert (d.action, d.reason) == ("file", "fault")


def test_ffd_ac10_causes_without_the_mark_are_decided_as_before() -> None:  # FFD-AC10, AC 6, AC 9
    h = hist("retry_burst", [2, 3, 4, 5, 6, 7, 8])
    d = decide(cand("retry_burst", threads=8), h, REPO, now=NOW)
    assert (d.action, d.reason) == ("file", "pattern_met") and "threads_final" not in d.counted
    ho = hist("answer_overrode:check", [2, 3, 4, 5, 6, 7, 8])
    d = decide(cand("answer_overrode:check", threads=8), ho, REPO, now=NOW)
    assert (d.action, d.reason) == ("file", "pattern_met") and "threads_with" not in d.counted
    d = decide(cand("answer_overrode:check", threads=8), ho[:1], REPO, now=NOW)
    assert d.reason == "below_count" and "threads_final" not in d.counted
    d = decide(Candidate(finding=finding("resume_no_progress", count=2, side="engine")), [], REPO, now=NOW)
    assert (d.reason, d.counted) == ("fault", {"count": 2})
    d = decide(cand("idle_burn", confidence=None), hist("idle_burn", [2, 3]), REPO, now=NOW)
    assert (d.reason, d.counted) == ("not_judged", {})


def test_ffd_ac11_a_recovered_finding_is_recorded_with_the_numbers() -> None:  # FFD-AC11, AC 8
    h = hist("check_fail", [2, 3])
    d = decide(cand("check_fail", threads=8, recovered=True), h, REPO, now=NOW)
    assert (d.action, d.reason) == ("record", "recovered")
    assert d.counted["threads_final"] == 8 and d.counted["threads_with"] == 3
    d = decide(cand("check_fail", threads=8), h, REPO, now=NOW)
    assert (d.action, d.reason) == ("file", "pattern_met")
    d = decide(cand("check_fail", threads=5, recovered=True), h, REPO, now=NOW)
    assert d.reason == "recovered"  # before base_rate_unknown


def test_ffd_ac15_the_pattern_rule_leaves_out_a_recovered_earlier_line() -> None:  # FFD-AC15, AC 8
    c = cand("check_fail")
    counts, met = filing._pattern(c, hist("check_fail", [2, 3], recovered={2: True}), NOW)
    assert (counts["runs"], counts["requests"], met) == (2, 2, False)
    counts, met = filing._pattern(c, hist("check_fail", [2, 3, 4], recovered={2: True}), NOW)
    assert (counts["runs"], counts["requests"], met) == (3, 3, True)
    counts, met = filing._pattern(c, hist("check_fail", [2, 3]), NOW)  # no `recovered` field: counted
    assert (counts["runs"], met) == (3, True)
