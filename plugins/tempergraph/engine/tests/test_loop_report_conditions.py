"""The settings that differ from their default and the workspace mode in `## Environment` of an issue and of a "seen
again" comment (specs loop-report-conditions LRC-B1 to LRC-B3, LRC-B11, LRC-B12; task l3 AC 1). Engine fixture
workflows that name no workflow (EWB)."""

from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Any

from tempergraph.improve import filing
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.filing import Candidate, Outbox

from .test_filing import NOW, declared_names
from .test_loop_report_fields import REPO, _candidate, _finding_for

NR = "not recorded"
DECLARED = {"settings": ["depth", "tone", "title_text", "limit_a", "worktree.root", "keep"],
            "setting_defaults": {"depth": 3, "tone": "plain", "limit_a": 2, "keep": True},
            "setting_choices": {"tone": ["plain", "terse"]}}


def _row(key: str, value: Any, layer: str = "flag") -> dict[str, Any]:
    return {"key": key, "value": value, "layer": layer, "ref": None, "shadowed": []}


def _records(rows: list[dict[str, Any]] | None, mode: str | None = None, extra: list[dict[str, Any]] | None = None
             ) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = [{"kind": "run_started", "ts": "2026-11-24T10:00:00+00:00", "engine_version": "1.4.0"}]
    if rows is not None:
        out.append({"kind": "settings_resolved", "rows": rows, "changed_keys": [], "stage": "run"})
    if mode is not None:
        out.append({"kind": "workspace", "mode": mode, "action": "created"})
    out += [{"kind": "attempt_start", "unit": "draft", "attempt": 1, "visit": 1},
            {"kind": "gate", "unit": "draft", "verdict": "ESCALATE"}, *(extra or [])]
    return out


def _cand(records: list[dict[str, Any]], declared: dict[str, Any] | None = None) -> Candidate:
    f = _finding_for("judge_blocked:c1", failed=[])
    return dataclasses.replace(_candidate(f, records=records),
                               declared={**declared_names(f), **(DECLARED if declared is None else declared)},
                               own_repository=REPO)


def _both(tmp_path: Path, cand: Candidate) -> tuple[str, str]:
    d = filing.decide(cand, [], REPO, now=NOW)
    assert d.action == "file"
    host = MemoryCodeHost(clock=lambda: NOW)
    box = Outbox.at(tmp_path)
    assert [r["op"] for r in filing.file([d], host, box, now=NOW)] == ["filed"]
    assert [r["op"] for r in filing.file([d], host, box, now=NOW)] == ["commented"]  # LRC-B12: filed, not withheld
    return host.issues[0]["body"], host.comments[0]["body"]


def _environment(body: str) -> list[str]:
    return body.split("## Environment\n", 1)[1].split("\n## ", 1)[0].splitlines()


def _line(body: str, label: str) -> str:
    (got,) = [ln for ln in _environment(body) if ln.startswith(f"- {label}:")]
    return got


def test_lrc_ac1_a_differing_setting_is_listed_with_its_value_where_the_type_admits_one(tmp_path: Path) -> None:  # LRC-AC1, AC 1
    rows = [_row("depth", 5), _row("keep", False, "profile"), _row("tone", "terse", "project:overrides"),
            _row("title_text", "zq9canaryTEXT", "user:overrides"), _row("limit_a", 2),  # equal to its default
            _row("worktree.root", ["zq9canaryLIST"], "flag"), _row("depth", 3, "engine")]
    for body in _both(tmp_path, _cand(_records(rows, "worktree"))):
        line = _line(body, "Settings that differ from the default")
        assert "`depth` 5" in line and "`keep` false" in line and "`tone` `terse`" in line
        assert "`title_text`" in line and "`worktree.root`" in line
        assert "zq9canary" not in body
        assert "limit_a" not in line  # the declared value: not listed
        assert "title_text` `" not in line and "worktree.root` `" not in line  # a text and a list: the key alone


def test_lrc_ac1_at_most_20_keys_are_listed_and_the_count_left_out_is_written(tmp_path: Path) -> None:  # LRC-AC1
    keys = [f"k{n:02d}" for n in range(25)]
    rows = [_row(k, n + 1) for n, k in enumerate(keys)]
    declared = {"settings": keys, "setting_defaults": {k: 0 for k in keys}}
    for body in _both(tmp_path, _cand(_records(rows), declared)):
        line = _line(body, "Settings that differ from the default")
        assert sum(f"`{k}`" in line for k in keys) == 20
        assert _line(body, "Settings left out") == "- Settings left out: `5`"


def test_lrc_ac2_the_workspace_mode_is_the_mode_of_the_latest_workspace_record(tmp_path: Path) -> None:  # LRC-AC2
    for mode in ("worktree", "in_place"):
        other = "in_place" if mode == "worktree" else "worktree"
        records = _records([], other, [{"kind": "workspace", "mode": mode, "action": "kept"}])  # the later one wins
        for body in _both(tmp_path / mode, _cand(records)):
            assert _line(body, "Workspace mode") == f"- Workspace mode: `{mode}`"


def test_lrc_ac6_a_thread_with_neither_record_reads_not_recorded_and_still_files(tmp_path: Path) -> None:  # LRC-AC6
    for body in _both(tmp_path, _cand(_records(None))):
        assert _line(body, "Settings that differ from the default") == f"- Settings that differ from the default: {NR}"
        assert _line(body, "Workspace mode") == f"- Workspace mode: {NR}"


def test_lrc_ac6_a_record_with_no_differing_setting_reads_none(tmp_path: Path) -> None:  # LRC-AC6
    rows = [_row("depth", 3), _row("tone", "plain", "profile"), _row("depth", 9, "engine")]
    for body in _both(tmp_path, _cand(_records(rows, "in_place"))):
        assert _line(body, "Settings that differ from the default") == "- Settings that differ from the default: none"


def test_lrc_ac6_a_mode_the_closed_list_refuses_reads_not_recorded_and_the_report_is_filed(tmp_path: Path) -> None:  # LRC-AC6
    for body in _both(tmp_path, _cand(_records([], "zq9canaryMODE"))):
        assert _line(body, "Workspace mode") == f"- Workspace mode: {NR}"
        assert "zq9canary" not in body


def test_lrc_ac1_a_ticket_of_an_earlier_engine_declares_no_key_and_every_key_is_left_out(tmp_path: Path) -> None:  # LRC-AC1
    for body in _both(tmp_path, _cand(_records([_row("depth", 5)]), {})):
        assert "`depth`" not in _line(body, "Settings that differ from the default")
