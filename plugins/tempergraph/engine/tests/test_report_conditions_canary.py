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
    rows = [_row("title_text", SETTING_TEXT, "user:overrides"), _row("depth", 5)]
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


def test_lrc_ac7_a_canary_in_a_text_setting_and_in_a_commands_arguments_is_in_no_report(tmp_path: Path) -> None:  # LRC-AC7, AC 5
    got = _everything(tmp_path)
    assert "zq9canary" not in got
    assert "`title_text`" in got  # the key of the setting stands alone
    assert "prefix `make test`" in got  # the declared prefix is shown
