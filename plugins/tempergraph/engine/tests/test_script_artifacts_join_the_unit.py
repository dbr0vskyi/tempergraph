"""A hybrid step's `before` and `after` scripts add their artifacts to the unit's, where the gate's check reads them
(SCR-B14, SCR-AC10). The fixture workflow names no workflow package (ADR `the-engine-names-no-workflow`)."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import CheckResult, Gate, Judge, Routing, Script, Step, Workflow
from tempergraph.constants import ExitCode
from tempergraph.executors.standins import answer, standin
from tempergraph.run.runner import start

from .fixtures.workflows import crit, named
from .test_run import NO_SLEEP, judge, registry


def after_report_script(ctx: Any) -> dict[str, str]:
    (ctx.workdir / "report.md").write_text("report\n", encoding="utf-8")
    return {"report": "report.md"}


def before_notes_script(ctx: Any) -> dict[str, str]:
    (ctx.workdir / "from-script.md").write_text("script\n", encoding="utf-8")
    return {"notes": "from-script.md"}


def reading_check(ctx: Any) -> CheckResult:
    # a check runs in a worker, so it reports what it read of the unit's artifacts through a file
    held = dict((ctx.artifacts or {}).get("writer") or {})
    Path(os.environ["TEMPERGRAPH_TEST_SCRIPT_ARTIFACTS"]).write_text(json.dumps(held), encoding="utf-8")
    return CheckResult(result="PASS", evidence="read")


def _spec(produces: dict[str, str], before: list[Any], after: list[Any]) -> Any:
    return named(Workflow(order=["writer"], issue_repository="acme/x", routing=Routing(description="Context"), units={
        "writer": Step(prompt="Write for {request}", tools=["read", "write"], produces=produces,
                       gate=Gate(check=reading_check, judge=Judge(stance="Verify.", brief="Read the notes"),
                                 criteria=[crit("c-file")]),
                       before=before, after=after)}))


def _run(folder: Path, report: Path, monkeypatch: pytest.MonkeyPatch, wf: Any, answer_text: str) -> dict[str, Any]:
    monkeypatch.setenv("TEMPERGRAPH_TEST_SCRIPT_ARTIFACTS", str(report))
    ex = standin("claude", steps=[answer(answer_text, session_id="s-1")], judges=[judge()])
    out = start(wf, "T-1", {"request": "notes"}, folder, registry(ex), NO_SLEEP)
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert report.is_file(), "the check did not run"
    return json.loads(report.read_text(encoding="utf-8"))


def test_scr_ac10_an_after_script_file_artifact_is_in_the_unit_artifacts_the_check_reads(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # SCR-AC10, SCR-B14
    (repo / "notes.md").write_text("notes\n", encoding="utf-8")
    wf = _spec({"notes": "file", "report": "file"}, [],
               [Script(call=after_report_script, produces={"report": "file"}, side_effects="workspace")])
    got = _run(repo, tmp_path / "seen.json", monkeypatch, wf, "Wrote\nARTIFACT notes: notes.md")
    assert got["report"] == "report.md", got  # SCR-AC10: the script's file, which the session did not publish
    assert got["notes"] == "notes.md", got


def test_scr_ac10_a_key_both_a_before_script_and_the_session_publish_holds_the_sessions_value(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # SCR-AC10, SCR-B14
    (repo / "notes.md").write_text("notes\n", encoding="utf-8")
    wf = _spec({"notes": "file"},
               [Script(call=before_notes_script, produces={"notes": "file"}, side_effects="workspace")], [])
    got = _run(repo, tmp_path / "seen.json", monkeypatch, wf, "Wrote\nARTIFACT notes: notes.md")
    assert got["notes"] == "notes.md", got  # SCR-AC10: the session's value, not "from-script.md"
