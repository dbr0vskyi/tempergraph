"""What the exit of `run` and `resume` says of a loop that files after the exit has printed, and where a person reads
the reports afterwards (SIL-B64, SIL-B65, SIL-AC75 to SIL-AC77; the request's criterion 3 as amended)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph import detach
from tempergraph.catalog import Catalog
from tempergraph.constants import ExitCode
from tempergraph.executors.standins import standin
from tempergraph.improve import filing, reports

from .fixtures.workflows import two_step
from .test_cli import cli
from .test_loop_child import tickets
from .test_loop_filing_state import declare_record, drained, settings_file
from .test_run import DRAFT, REVIEW, judge, verdict_block


def exits(repo: Path, monkeypatch: pytest.MonkeyPatch, task: str, *, spec: Any = None, argv: tuple[str, ...] = (),
          mode: str | None = "detached", as_json: bool = True) -> tuple[tuple[int, Any, str], tuple[int, Any, str]]:
    """A thread through the real CLI: a `run` that pauses at a judge, then the `resume` that ends it; both outputs."""
    if mode is None:
        monkeypatch.delenv("TEMPERGRAPH_LOOP", raising=False)
    else:
        monkeypatch.setenv("TEMPERGRAPH_LOOP", mode)
    monkeypatch.setattr(detach, "start", lambda *a, **k: True)  # the detached child is not started by the test
    for old in tickets():
        old.unlink()
    cat = Catalog(specs={"demo": spec or two_step()})
    form = ("--json",) if as_json else ()
    ex = standin("claude", steps=[DRAFT, DRAFT], judges=[judge(verdict_block("UNMET")),
                                                         judge(verdict_block("UNVERIFIABLE"))])
    paused = cli(repo, ex, "run", "demo", "notes", "--task-id", task, *argv, *form, catalog=cat)
    assert paused[0] == ExitCode.PAUSED, paused[2]
    ex.steps, ex.judges = [REVIEW], [judge()]
    ended = cli(repo, ex, "resume", "demo", task, "--decision", "proceed", *form, catalog=cat)
    assert ended[0] == 0, ended[2]
    return paused, ended


def targets() -> list[str]:
    return sorted({filing.ENGINE_REPOSITORY, two_step().issue_repository} - {""})


def test_sil_ac75_a_final_exit_that_files_says_in_one_line_that_the_loop_runs_after_it(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # SIL-AC75 (AC 1, AC 3)
    line = reports.exit_line(targets())
    assert "\n" not in line and all(t in line for t in targets())
    for word in ("after this exit", "account signed in on this machine", "`--dry-run`", "`TEMPERGRAPH_LOOP=off`",
                 "`tempergraph improve reports`"):
        assert word in line
    for mode in (None, "detached"):  # the default, and the same value given
        paused, (code, doc, err) = exits(repo, monkeypatch, f"E-{mode}", mode=mode)
        assert doc["loop"] == {"after_exit": True, "repositories": targets(), "notice": line}
        assert err.count(line) == 1 and doc["exit_code"] == 0
        assert "loop" not in paused[1] and "improve reports" not in paused[2]  # a pause is no final exit
    _, (code, text, err) = exits(repo, monkeypatch, "E-text", as_json=False)
    assert code == 0 and err.count(line) == 1  # the text form holds it too


def test_sil_ac76_an_exit_whose_filing_is_off_or_dry_says_nothing_of_reports(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # SIL-AC76 (AC 1): each switch the notice names
    def quiet(task: str, **kw: Any) -> None:
        _, (code, doc, err) = exits(repo, monkeypatch, task, **kw)
        assert code == 0 and "loop" not in doc and "improve reports" not in err, task

    quiet("Q-flag", argv=("--dry-run",))
    quiet("Q-declared", spec=two_step(loop_dry_run=True))
    quiet("Q-off", mode="off")
    settings_file(loop_dry_run=True)
    quiet("Q-settings-dry")
    settings_file(loop_autonomy="record")
    quiet("Q-settings-hold")
    settings_file()
    monkeypatch.setenv("TEMPERGRAPH_AUTONOMY", "record")
    quiet("Q-env-hold")
    monkeypatch.delenv("TEMPERGRAPH_AUTONOMY")
    declare_record(repo, monkeypatch)
    quiet("Q-declared-record")


def test_sil_ac75_a_line_that_cannot_be_made_or_printed_leaves_the_exit_as_it_was(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # SIL-AC75, SIL-AC68 (AC 1): never blocks
    def boom(*a: Any, **k: Any) -> str:
        raise OSError("no line")

    monkeypatch.setattr(reports, "exit_line", boom)
    _, (code, doc, err) = exits(repo, monkeypatch, "B-1")
    assert code == 0 and doc["exit_code"] == 0 and "loop" not in doc and "demo/B-1" in err


def test_sil_ac77_after_the_child_has_ended_attention_status_and_the_listing_name_the_report(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # SIL-AC77, SIL-AC72, SIL-AC70 (AC 2, AC 3)
    _, (code, doc, _err) = exits(repo, monkeypatch, "R-1")
    assert doc["loop"]["after_exit"] is True and "sent" not in doc["loop"]  # nothing is filed yet
    (path,) = tickets()
    _ticket, out, host = drained(path)  # the loop child, against the memory code host
    assert [r["op"] for r in out["results"] if r["op"] in ("filed", "commented")] == ["filed"]
    url = host.issues[0]["url"]
    listed = cli(repo, None, "improve", "reports", "--json")[1]
    (row,) = listed["reports"]
    assert (row["state"], row["kind"], row["repo"], row["url"], row["thread"]) == (
        "sent", "new issue", "team/notes", url, "demo/R-1")
    assert listed["counts"] == {"sent": 1, "waiting": 0, "withheld": 0}
    (thread,) = [t for t in cli(repo, None, "status", "demo/R-1")[1]["threads"] if t["thread_id"] == "demo/R-1"]
    assert thread["reports"] == {"sent": [{"kind": "new issue", "repo": "team/notes", "number": row["number"],
                                           "url": url}], "waiting": 0, "withheld": 0}
    text = str(cli(repo, None, "attention")[1])
    assert url in text and "0 waiting, 0 withheld" in text and reports.notice(["team/notes"]) in text
    detail = cli(repo, None, "status", "demo/R-1", "--detail", "--json")[1]
    assert detail["loop"]["sent"][0]["url"] == url and detail["loop"]["notice"] == reports.notice(["team/notes"])
    assert json.dumps(listed)  # the listing is one document
