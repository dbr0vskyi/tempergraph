"""The share rule of a `rate` cause on the count path (FFD-B10 to FFD-B15): the thread count, the three reasons, the
confidence path and the pattern rule leaving out a recovered line."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from tempergraph.executors.standins import answer, standin
from tempergraph.improve import child, filing, params, record
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.filing import Candidate, decide

from .test_loop_child import friction_ticket, judge_says, loop_rows
from .test_run import registry

NOW = datetime(2026, 11, 29, 12, 0, tzinfo=UTC)
REPO = "team/notes"


def finding(cause: str = "idle_burn", *, thread: str = "demo/T-1", **extra: Any) -> dict[str, Any]:
    return {"kind": "finding", "thread": thread, "workflow": "demo", "unit": "draft", "cause": cause,
            "class": "fault", "side": "workflow", "count": 1, "remedy": "r", "fingerprint": f"fp-{cause}",
            "at": NOW.isoformat(), "request_digest": "r1", "machine": "m", "failed": ["c-fixture"], **extra}


def hist(cause: str, ns: list[int], *, repeat_class: dict[int, str] | None = None) -> list[dict[str, Any]]:
    out = []
    for n in ns:
        extra: dict[str, Any] = {}
        if repeat_class and n in repeat_class:
            extra["repeat_class"] = repeat_class[n]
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

def test_ffd_ac10_ffd_ac12_a_rate_finding_files_under_the_share_and_records_over_it() -> None:  # FFD-AC10, FFD-AC12, AC 4, FFD-AC17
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
    d = decide(cand("check_fail", threads=5, confidence=0.8, repeat_class="avoidable"), hist("check_fail", [2, 3]), REPO,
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


def test_ffd_ac11_a_polish_finding_is_recorded_with_the_numbers() -> None:  # FFD-AC11, AC 8
    h = hist("check_fail", [2, 3])
    d = decide(cand("check_fail", threads=8, repeat_class="polish"), h, REPO, now=NOW)
    assert (d.action, d.reason) == ("record", "polish")
    assert d.counted["runs"] == 3 and d.counted["requests"] == 3
    d = decide(cand("check_fail", threads=8, repeat_class="avoidable"), h, REPO, now=NOW)
    assert (d.action, d.reason) == ("file", "pattern_met")
    d = decide(cand("check_fail", threads=5, repeat_class="undecided"), h, REPO, now=NOW)
    assert d.reason == "undecided"  # before base_rate_unknown
    d = decide(cand("check_fail", threads=5, repeat_class="avoidable"), h, REPO, now=NOW)
    assert (d.action, d.reason) == ("record", "base_rate_unknown")  # the rate reasons stay three


def test_ffd_ac15_the_pattern_rule_leaves_out_earlier_polish_and_undecided_lines() -> None:  # FFD-AC15, AC 8
    c = cand("check_fail")
    for klass in ("polish", "undecided"):
        counts, met = filing._pattern(c, hist("check_fail", [2, 3], repeat_class={2: klass}), NOW)
        assert (counts["runs"], counts["requests"], met) == (2, 2, False)
        counts, met = filing._pattern(c, hist("check_fail", [2, 3, 4], repeat_class={2: klass}), NOW)
        assert (counts["runs"], counts["requests"], met) == (3, 3, True)
    counts, met = filing._pattern(c, hist("check_fail", [2, 3]), NOW)  # no `repeat_class` field: counted
    assert (counts["runs"], met) == (3, True)
    counts, met = filing._pattern(c, hist("check_fail", [2, 3], repeat_class={2: "avoidable"}), NOW)
    assert (counts["runs"], met) == (3, True)


# ---- through the loop child ----

def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _append(root: Path, task: str, *rows: dict[str, Any]) -> None:
    path = child.loop_log(root, "demo", task)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row) + "\n")


def _ticket(root: Path, n: int, cause: str, repeat_class: str | None = None) -> dict[str, Any]:
    t = friction_ticket(root, n, (cause,))
    if repeat_class is not None:
        path = record.findings_path(root, "demo", f"F-{n}")
        doc = json.loads(path.read_text())
        for f in doc["findings"]:
            f["repeat_class"] = repeat_class
            f["signals"] = {"repaired": 1} if repeat_class == "polish" else {"repeated": 1}
        path.write_text(json.dumps(doc))
    return t


def _seed(root: Path, n: int, cause: str, repeat_class: str | None = None) -> None:
    """Run `demo/F-<n>` as an earlier exit left it: the finding, one attributed answer and a summary."""
    t = _ticket(root, n, cause, repeat_class)
    _append(root, f"F-{n}",
            {"ts": _now(), "kind": "loop_judged", "lens": "friction",
             "answers": [{"fingerprint": t["fingerprints"][0], "confidence": 0.5, "attributed": True}]},
            {"ts": _now(), "kind": "loop_summary"})


def _fillers(root: Path, count: int) -> None:
    """Threads that reached a final exit and recorded nothing of the cause."""
    for i in range(count):
        _append(root, f"S-{i}", {"ts": _now(), "kind": "loop_summary"})


def _result(root: Path, task: str) -> dict[str, Any]:
    (row,) = [r for r in loop_rows(root, task) if r["kind"] == "loop_result"]
    return row


def test_ffd_ac16_loop_result_holds_the_numbers_of_a_rate_finding(tmp_path: Path) -> None:  # FFD-AC16, AC 10, PBD-AC8
    root = tmp_path / "a" / ".tempergraph"
    for n in (1, 2, 3):
        _seed(root, n, "idle_burn")
    _fillers(root, 4)
    out = child.process(_ticket(root, 4, "idle_burn"), registry(standin("claude", judges=[judge_says(0.5)])),
                        MemoryCodeHost())
    row = _result(root, "F-4")
    assert out["results"][0]["op"] == "recorded" and row["reason"] == "base_rate"
    assert (row["runs"], row["requests"], row["machines"]) == (4, 4, 1)
    assert (row["threads_with"], row["threads_final"], row["share"]) == (4, 8, 0.5)

    root = tmp_path / "b" / ".tempergraph"
    _seed(root, 1, "idle_burn")
    _fillers(root, 7)
    child.process(_ticket(root, 2, "idle_burn"), registry(standin("claude", judges=[judge_says(0.5)])),
                  MemoryCodeHost())
    row = _result(root, "F-2")
    assert row["reason"] == "below_count"
    assert (row["threads_with"], row["threads_final"], row["share"]) == (2, 9, 0.22)  # two places

    root = tmp_path / "c" / ".tempergraph"  # a dry run: the would_file row holds the reason and the numbers
    for n in (1, 2):
        _seed(root, n, "idle_burn")
    _fillers(root, 4)
    t = {**_ticket(root, 3, "idle_burn"), "dry_run": True}
    host = MemoryCodeHost()
    child.process(t, registry(standin("claude", judges=[judge_says(0.5)])), host)
    row = _result(root, "F-3")
    assert row["op"] == "would_file" and row["reason"] == "pattern_met" and not host.issues
    assert (row["threads_with"], row["threads_final"], row["share"]) == (3, 7, 0.43)

    root = tmp_path / "e" / ".tempergraph"  # a would_bind row names an issue and holds no thread figure
    for n in (1, 2):
        _seed(root, n, "idle_burn")
    _fillers(root, 4)
    host = MemoryCodeHost()
    host.create(REPO, "idle_burn", "x\ntempergraph:bind=demo/idle_burn", ["bug"])
    host.add_comment(REPO, 1, "hello", "person", "2026-01-01T00:00:00Z")
    t = {**_ticket(root, 3, "idle_burn"), "dry_run": True}
    child.process(t, registry(standin("claude", judges=[judge_says(0.5)])), host)
    row = _result(root, "F-3")
    assert row["op"] == "would_bind" and len(host.issues) == 1
    assert not {"threads_with", "threads_final", "share"} & set(row)

    root = tmp_path / "d" / ".tempergraph"  # a cause without the mark holds no thread figure
    _seed(root, 1, "slow_step")
    child.process(_ticket(root, 2, "slow_step"), registry(standin("claude", judges=[judge_says(0.5)])),
                  MemoryCodeHost())
    row = _result(root, "F-2")
    assert row["reason"] == "below_count" and row["runs"] == 2
    assert not {"threads_with", "threads_final", "share"} & set(row)


def test_ffd_ac15_polish_check_failures_file_nothing_and_an_avoidable_one_files_one_issue(
        tmp_path: Path) -> None:  # FFD-AC15, AC 8
    root = tmp_path / "a" / ".tempergraph"
    host = MemoryCodeHost()
    reg = registry(standin("claude", judges=[judge_says(0.5) for _ in range(3)]))
    for n in (1, 2, 3):
        child.process(_ticket(root, n, "check_fail:code", repeat_class="polish"), reg, host)
    assert not host.issues and not host.comments

    root = tmp_path / "b" / ".tempergraph"
    host = MemoryCodeHost()
    for n in (1, 2):
        _seed(root, n, "check_fail:code", repeat_class="avoidable")
    _fillers(root, 5)
    child.process(_ticket(root, 3, "check_fail:code", repeat_class="avoidable"),
                  registry(standin("claude", judges=[judge_says(0.5)])), host)
    assert len(host.issues) == 1


def test_ffd_ac6_the_judge_prompt_and_session_count_do_not_change(tmp_path: Path) -> None:  # FFD-AC6, AC 12
    root = tmp_path / ".tempergraph"
    prompts: list[str] = []

    def reply(req: Any) -> Any:
        prompts.append(req.prompt)
        fps = [ln.split("`")[1] for ln in req.prompt.splitlines() if ln.startswith("- `") and "cause" in ln]
        rows = [{"fingerprint": fp, "attributed": True, "confidence": 0.5} for fp in fps]
        return answer("```json\n" + json.dumps({"findings": rows}) + "\n```", session_id="loop")

    child.process(_ticket(root, 1, "idle_burn"), registry(standin("claude", judges=[reply])), MemoryCodeHost())
    assert len(prompts) == 1
    assert "can file the finding by the count whatever its confidence" in prompts[0]
    assert not {"share", "recovered", "base_rate"} & set(prompts[0].lower().replace("`", " ").split())
    (judged,) = [r for r in loop_rows(root, "F-1") if r["kind"] == "loop_judged"]
    assert all(set(a) == {"fingerprint", "confidence", "attributed"} for a in judged["answers"])
