"""A string planted in a text setting or in a command's arguments is in no report (specs loop-report-conditions
LRC-B13, security SEC-B9; task l3 AC 5). Engine fixture workflows that name no workflow (EWB)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from tempergraph.improve import filing
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.filing import Outbox

from .test_filing import NOW
from .test_loop_report_conditions import DECLARED, _cand, _records, _row
from .test_loop_report_fields import REPO

SETTING_TEXT, ARGUMENTS, ARGV_ENTRY = (f"zq9canary{w}" for w in ("SETTING", "ARGS", "ARGV"))
KILLED: dict[str, Any] = {"prefix": "make test", "cwd": "/tmp/zq9canaryCWD", "at_base": False, "limit_s": 100,
                          "elapsed_s": 100.2, "last_finished_s": 40, "waited_s": 4, "overlapped": True,
                          "output_path": f"/tmp/{ARGV_ENTRY}.log", "argv": ["make", "test", ARGUMENTS],
                          "arguments": ARGUMENTS, "reported_failure": False}


def _everything(tmp_path: Path) -> str:
    rows = [_row("settings.title_text", SETTING_TEXT, "user:overrides"), _row("settings.depth", 5)]
    assert SETTING_TEXT not in str(rows)  # the resolution itself keeps no text of a text setting in its rows
    pause = {"kind": "pause", "unit": "draft", "pause_kind": "escalation", "reason": "command_killed",
             "command_killed": [KILLED]}
    cand = _cand(_records(rows, "worktree", [pause]), {**DECLARED, "prefixes": ["make test"]})
    d = filing.decide(cand, [], REPO, now=NOW)
    assert d.action == "file"
    host = MemoryCodeHost(clock=lambda: NOW)
    box = Outbox.at(tmp_path)
    assert [r["op"] for r in filing.file([d], host, box, now=NOW)] == ["filed"]
    assert [r["op"] for r in filing.file([d], host, box, now=NOW)] == ["commented"]
    parts: list[str] = []
    for issue in host.issues:
        parts += [issue["title"], issue["body"], *map(str, issue.get("labels", []))]
    parts += [c["body"] for c in host.comments]
    return "\n".join(parts)


def _filed(tmp_path: Path, cand: Any) -> str:
    d = filing.decide(cand, [], REPO, now=NOW)
    host = MemoryCodeHost(clock=lambda: NOW)
    box = Outbox.at(tmp_path)
    assert [r["op"] for r in filing.file([d], host, box, now=NOW)] == ["filed"]
    assert [r["op"] for r in filing.file([d], host, box, now=NOW)] == ["commented"]
    parts: list[str] = []
    for issue in host.issues:
        parts += [issue["title"], issue["body"], *map(str, issue.get("labels", []))]
    return "\n".join(parts + [c["body"] for c in host.comments])


def test_lrc_ac7_a_canary_in_a_values_content_is_in_no_report_while_its_key_and_characters_are(tmp_path: Path) -> None:  # LRC-AC7, AC 5
    content = "zq9canaryCONTENT"
    records = [{"kind": "run_started", "ts": "2026-11-24T10:00:00+00:00"},
               {"kind": "attempt_start", "unit": "draft", "attempt": 1, "session_kind": "step", "input_chars": {"a": 16},
                "prompt": content, "content": {"a": content}, "session_key": "draft.1.step"},
               {"kind": "value_overflow", "unit": "draft", "attempt": 1, "key": "a", "chars": 16, "max_chars": 8,
                "outcome": "failed", "text": content, "value": content},
               {"kind": "gate", "unit": "draft", "verdict": "ESCALATE"}]
    got = _filed(tmp_path, _cand(records, {**DECLARED, "outputs": ["a"]}))
    assert "zq9canary" not in got
    assert "step `a` 16" in got  # the key and the characters of the value are written
    assert "`a` size 8, went over 1, refused 1, kept whole 0" in got


def test_lrc_ac7_the_size_and_rate_rows_hold_no_thread_name(tmp_path: Path) -> None:  # LRC-AC7, AC 5
    from .test_loop_report_rates import WF, _runs
    from .test_loop_report_rates import _cand as rate_cand

    root = tmp_path / "state"
    _runs(root, "1.0.0", 12, 2, "0.10.0", "03-01")
    got = _filed(tmp_path / "out", rate_cand(root, "1.0.0"))
    rows = [ln for ln in got.splitlines() if ln.startswith(("- `a` rate", "- `a` input", "- `a` values over"))]
    assert rows and not any(f"{WF}/" in ln for ln in rows)


def test_lrc_ac7_a_canary_in_a_text_setting_and_in_a_commands_arguments_is_in_no_report(tmp_path: Path) -> None:  # LRC-AC7, AC 5
    got = _everything(tmp_path)
    assert "zq9canary" not in got
    assert "`settings.title_text`" in got  # the key of the setting stands alone
    assert "prefix `make test`" in got  # the declared prefix is shown


def test_lrc_ac7_a_setting_key_the_ticket_does_not_declare_is_in_no_report(tmp_path: Path) -> None:  # LRC-AC7, AC 5
    # a key named after a private unit or criterion and set by an operator: only keys of the ticket's own list pass
    rows = [_row("settings.depth", 5), {"key": "zq9canaryUNIT.depth", "value": 7, "layer": "flag"},
            {"key": "run.zq9canaryKEY", "value": "zq9canaryVALUE", "layer": "flag"}]
    got = _filed(tmp_path, _cand(_records(rows, "worktree"), DECLARED))
    assert "zq9canary" not in got
    assert "`settings.depth` 5" in got  # a declared key of the same record is written
