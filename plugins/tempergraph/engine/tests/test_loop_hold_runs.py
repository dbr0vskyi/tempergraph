"""The runs that saw a finding are counted by thread, a rerun with the thread it reran (HLF-AC4)."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from tempergraph.improve import filing, hold

NOW = datetime(2026, 12, 15, tzinfo=UTC)


def line(thread: str, *, days: float = 0, cls: str = "fault", fp: str = "fp1", **kw: Any) -> dict[str, Any]:
    at = (NOW - timedelta(days=days)).isoformat(timespec="seconds")
    return {"kind": "finding", "thread": thread, "workflow": "demo", "unit": "draft", "cause": "judge_blocked:c1",
            "class": cls, "side": "workflow", "fingerprint": fp, "at": at, "machine": "m", "failed": ["c1"], **kw}


def runs(own: dict[str, Any], history: list[dict[str, Any]], reruns: dict[str, str] | None = None) -> int:
    return hold.runs_seen(filing.Candidate(finding=own), history, reruns or {}, NOW)


def test_hlf_ac4_a_thread_of_two_segments_counts_one_run() -> None:  # HLF-AC4
    own = line("demo/a")
    assert runs(own, [line("demo/a"), line("demo/a")]) == 1


def test_hlf_ac4_another_thread_inside_the_window_makes_two_and_one_outside_adds_none() -> None:  # HLF-AC4
    own = line("demo/a")
    assert runs(own, [line("demo/b", days=10)]) == 2
    assert runs(own, [line("demo/b", days=10), line("demo/c", days=31)]) == 2
    assert runs(own, [line("demo/c", days=31)]) == 1
    assert runs(own, [line("demo/b", fp="other")]) == 1


def test_hlf_ac4_designed_polish_and_undecided_findings_add_none_to_a_fault() -> None:  # HLF-AC4
    own = line("demo/a")
    assert runs(own, [line("demo/b", cls="designed"), line("demo/c", repeat_class="polish"),
                      line("demo/d", repeat_class="undecided")]) == 1
    assert runs(own, [line("demo/e", repeat_class="fault")]) == 2


def test_hlf_ac4_an_infra_finding_counts_for_an_infra_finding() -> None:  # HLF-AC4
    own = line("demo/a", cls="infra")
    assert runs(own, [line("demo/b", cls="infra")]) == 2
    assert runs(line("demo/a"), [line("demo/b", cls="infra")]) == 1


def test_hlf_ac4_a_rerun_counts_with_the_thread_it_reran_also_a_rerun_of_a_rerun() -> None:  # HLF-AC4
    reruns = {"demo/b": "demo/a", "demo/c": "demo/b"}
    assert runs(line("demo/b"), [line("demo/a")], reruns) == 1
    assert runs(line("demo/c"), [line("demo/a"), line("demo/b")], reruns) == 1
    assert runs(line("demo/z"), [line("demo/a"), line("demo/b")], reruns) == 2


def test_hlf_ac4_the_rerun_map_reads_the_run_started_records(tmp_path: Path) -> None:  # HLF-AC4
    for task, start in (("a", {"kind": "run_started"}),
                        ("b", {"kind": "run_started", "rerun_of": {"thread": "demo/a"}}),
                        ("c", {"kind": "run_started"})):
        d = tmp_path / "runs" / "demo" / task
        d.mkdir(parents=True)
        (d / "run.jsonl").write_text(json.dumps(start) + "\n")
    assert hold.rerun_map(tmp_path, "demo") == {"demo/b": "demo/a"}


def test_hlf_ac4_one_resumed_thread_on_two_machines_is_one_run_and_is_held() -> None:  # HLF-AC4
    own = line("demo/a", cls="infra", cause="infra:x", machine="m1")
    prior = line("demo/a", cls="infra", cause="infra:x", machine="m2")
    c = filing.Candidate(finding=own)
    d = filing.decide(c, [prior], "team/notes", NOW)
    assert (d.action, d.counted["machines"]) == ("file", 2)
    held = hold.apply(d, [prior], {}, NOW)
    assert (held.action, held.reason, held.counted["runs"]) == ("record", "one_run", 1)
