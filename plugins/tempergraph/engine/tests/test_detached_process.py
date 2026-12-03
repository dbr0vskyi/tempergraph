"""The detached run's process replays its ticket and keeps what it writes in `process.log` (DTR-AC5, DTR-AC6)."""

from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.catalog import Catalog
from tempergraph.cli import detached, detached_ticket
from tempergraph.executors.registry import Registry
from tempergraph.executors.standins import ScriptedExecutor
from tempergraph.store.layout import run_dir, state_root_path

from .fixtures.workflows import two_step
from .test_cli import cli, happy, settings
from .test_run import records
from .test_wait_runner_frees_lock import failing, pausing

AGENT = ({"CLAUDE_CODE_CHILD_SESSION": "1", "CLAUDE_CODE_SESSION_ID": "sess-1"}, False)  # a tool call of an agent host
CALLER = {"kind": "agent", "confidence": "marked", "decided_by": None, "relay": None, "host": "claude-code",
          "host_session": "sess-1", "caller_app": None, "parent": None, "schedule": None, "trace_id": None,
          "evidence": [{"signal": "S2", "value": "set"}, {"signal": "S5", "value": "unset"}], "call_id": "call-77"}
"""The block the command of such a call writes in its ticket (`provenance.classify` of `AGENT`)."""
KEY = "sk-ant-CANARY0123456789abcdef"


def process(repo: Path, ex: ScriptedExecutor | None, verb: str, words: list[str], *, caller: dict[str, Any] | None = None,
            monkeypatch: pytest.MonkeyPatch, signals: tuple[dict[str, str], bool] = AGENT) -> tuple[int, str]:
    """One ticket, one process entry in this interpreter; returns its exit code and the ticket id."""
    monkeypatch.chdir(repo)
    root = state_root_path(repo)
    task = words[words.index("--task-id") + 1] if verb == "run" else words[1]
    tid = detached_ticket.write(root, {"verb": verb, "words": words, "caller": caller or CALLER, "cwd": str(repo),
                                       "thread": f"{words[0]}/{task}", "files": {}})
    reg = Registry()
    if ex is not None:
        reg.register(ex)
    code = detached.main([tid], catalog=Catalog(specs={"demo": two_step()}), registry=reg, run_settings=settings,
                         signals=signals)
    return code, tid


def log_of(repo: Path, task: str = "T-1") -> str:
    path = run_dir(state_root_path(repo), "demo", task) / "process.log"
    return path.read_text() if path.exists() else ""


def run_words(task: str = "T-1", *extra: str) -> list[str]:
    return ["demo", "Release", "1.2", "notes", "--task-id", task, *extra]


def test_finished_run_is_kept_and_readable_DTR_AC6(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # DTR-AC6, LOS-AC7
    code, _ = process(repo, happy(), "run", run_words(), monkeypatch=monkeypatch)
    assert code == 0
    text = log_of(repo)
    assert "demo/T-1" in text and "finished" in text
    code, out, _ = cli(repo, None, "logs", "demo/T-1", "--kind", "process")
    assert code == 0 and "demo/T-1" in str(out)


def test_paused_run_keeps_the_resume_command_DTR_AC6(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # DTR-AC6
    code, _ = process(repo, pausing(), "run", run_words(), monkeypatch=monkeypatch)
    assert code == 3
    assert "tempergraph resume" in log_of(repo)
    assert "tempergraph resume" in str(cli(repo, None, "logs", "demo/T-1", "--kind", "process")[1])


def test_failed_run_is_kept_DTR_AC6(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # DTR-AC6
    code, _ = process(repo, failing(), "run", run_words(), monkeypatch=monkeypatch)
    assert code != 0 and "demo/T-1" in log_of(repo)
    assert cli(repo, None, "logs", "demo/T-1", "--kind", "process")[0] == 0


def test_a_second_process_adds_after_the_first_and_a_stop_is_kept_DTR_AC6(  # DTR-AC6
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    code, _ = process(repo, pausing(), "run", run_words(), monkeypatch=monkeypatch)
    assert code == 3
    first = log_of(repo)
    code, _ = process(repo, pausing(), "resume", ["demo", "T-1", "--decision", "stop", "--reason", "request"],
                      monkeypatch=monkeypatch)
    assert code == 4, log_of(repo)
    both = log_of(repo)
    assert both.startswith(first) and len(both) > len(first)
    assert "demo/T-1" in both[len(first):]


def test_what_the_process_writes_is_scrubbed_DTR_AC6(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # DTR-AC6, SEC-B8
    process(repo, happy(), "run", run_words(), monkeypatch=monkeypatch)
    folder = run_dir(state_root_path(repo), "demo", "T-1")
    writer = detached.Writer(lambda: folder / "process.log")
    writer.write(f"leak {KEY}\n")
    text = (folder / "process.log").read_text()
    assert KEY not in text and "leak" in text


def test_a_secret_written_in_two_parts_is_scrubbed_as_one_DTR_AC6(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # DTR-AC6, SEC-B8
    """A stream is written in pieces: the key pattern is matched in the whole line, never in each piece alone."""
    process(repo, happy(), "run", run_words(), monkeypatch=monkeypatch)
    log = run_dir(state_root_path(repo), "demo", "T-1") / "process.log"
    before = log.read_text()
    writer = detached.Writer(lambda: log)
    writer.write(f"leak {KEY[:9]}")
    writer.write(f"{KEY[9:]} done\n")
    writer.write("no line end")
    text = log.read_text()[len(before):]
    assert KEY[9:] not in text and "leak" in text and "done" in text
    assert "no line end" not in text  # held until its line ends
    writer.append_to(log, last=True)  # the process's end writes what is held
    assert log.read_text().endswith("no line end")


def test_refused_start_writes_nothing_to_a_run_folder_DTR_AC6(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # DTR-AC6, DTR-AC4
    code, tid = process(repo, happy(), "run", run_words("T-5", "--pause-before", "nope"), monkeypatch=monkeypatch)
    assert code == 2
    assert not run_dir(state_root_path(repo), "demo", "T-5").exists()
    result = json.loads(detached_ticket.result_path(state_root_path(repo), tid).read_text())
    assert result["exit_code"] == 2 and "nope" in result["text"]


def test_run_started_holds_the_tickets_caller_DTR_AC5(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # DTR-AC5, DTR-B8
    code, _ = process(repo, pausing(), "run", run_words(), monkeypatch=monkeypatch)
    assert code == 3
    started = [r for r in records(repo) if r["kind"] == "run_started"]
    assert started and started[0]["caller"] == CALLER  # the command's block, its `call_id` too: not classified again


def test_a_ticket_whose_caller_the_process_environment_contradicts_is_refused_DTR_AC8(  # DTR-AC8, SEC-AC10, PRV-B5
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A ticket written by hand in an agent host's tool call says a person at a terminal decided: the process refuses
    it as the command refuses `--caller person` there, and the pause stays unanswered."""
    assert process(repo, pausing(), "run", run_words(), monkeypatch=monkeypatch)[0] == 3
    before = records(repo)
    forged = {"kind": "person", "confidence": "observed", "decided_by": "person", "relay": "direct", "host": "terminal",
              "host_session": None, "caller_app": None, "schedule": None,
              "evidence": [{"signal": "S5", "value": "set"}], "call_id": "call-forged"}
    code, tid = process(repo, happy(), "resume", ["demo", "T-1", "--decision", "proceed"], caller=forged,
                        monkeypatch=monkeypatch)
    assert code == 2
    assert records(repo) == before  # no `human` record, no `run_started`: nothing was decided
    result = json.loads(detached_ticket.result_path(state_root_path(repo), tid).read_text())
    assert result["exit_code"] == 2 and "caller_conflict" in result["text"]
    for wrong in ({"confidence": "attested"}, {"host_session": "another-session"}, {"kind": "pipeline"}):
        code, _ = process(repo, happy(), "resume", ["demo", "T-1", "--decision", "proceed", "--reason", "plan"],
                          caller={**CALLER, **wrong, "call_id": "call-wrong"}, monkeypatch=monkeypatch)
        assert code == 2 and records(repo) == before, wrong
    code, _ = process(repo, happy(), "resume", ["demo", "T-1", "--decision", "proceed", "--reason", "plan"],
                      caller={**CALLER, "call_id": "call-79"}, monkeypatch=monkeypatch)  # the command's own block
    assert code != 2 and [r["caller"]["call_id"] for r in records(repo) if r["kind"] == "human"] == ["call-79"]


def test_a_missing_ticket_exits_2_and_tells_the_command_DTR_AC5(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # DTR-AC5, DTR-B5
    monkeypatch.chdir(repo)
    err = io.StringIO()
    assert detached.main(["no-such-ticket"], err=err) == 2
    assert "ticket" in err.getvalue()
    result = json.loads(detached_ticket.result_path(state_root_path(repo), "no-such-ticket").read_text())
    assert result["exit_code"] == 2 and "ticket" in result["text"]  # the command need not wait for a silence limit


def test_a_start_that_lost_the_race_writes_nothing_into_the_winners_log_DTR_AC6(  # DTR-AC6, DTR-AC4
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    code, _ = process(repo, pausing(), "run", run_words(), monkeypatch=monkeypatch)  # the winner
    assert code == 3
    winner = log_of(repo)
    code, tid = process(repo, pausing(), "run", run_words(), caller={**CALLER, "call_id": "call-78"},
                        monkeypatch=monkeypatch)  # the loser: the thread exists
    assert code == 2
    assert log_of(repo) == winner  # its refusal went to its own result file only
    result = json.loads(detached_ticket.result_path(state_root_path(repo), tid).read_text())
    assert result["exit_code"] == 2 and "demo/T-1" in result["text"] and result["text"] not in winner


def test_the_log_is_found_from_the_resolved_thread_never_from_raw_words_DTR_AC6(  # DTR-AC6
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A request word such as `../..` is not a workflow: the folder comes from the ticket's checked thread."""
    code, _ = process(repo, pausing(), "run", ["demo", "../..", "--task-id", "T-8"], monkeypatch=monkeypatch)
    assert code == 3
    assert "demo/T-8" in log_of(repo, "T-8")
    assert not (state_root_path(repo).parent / "process.log").exists()
    assert not (state_root_path(repo) / "process.log").exists()


def test_a_file_option_is_found_by_its_parser_spelling_and_not_after_a_bare_double_dash_DTR_AC5() -> None:  # DTR-AC5, DTR-B7
    run = ["demo", "--settings", "s.json", "--", "--settings", "x", "--answers=a.json"]
    assert [(i, n) for i, n, _, _ in detached.file_words(run, "run")] == [(1, "--settings")]
    resume = ["demo", "T-1", "--feedback-f", "fb.md", "--answ=a.json", "--feedback", "plain", "--feedback-file=g.md"]
    assert detached.file_words(resume, "resume") == [(2, "--feedback-file", "", "fb.md"), (4, "--answers", "=", "a.json"),
                                                     (7, "--feedback-file", "=", "g.md")]
    assert detached.file_words(["demo", "T-1", "--f", "x"], "resume") == []  # ambiguous: the parser refuses it, no file


def test_the_replay_names_each_file_by_its_full_option_DTR_AC5(  # DTR-AC5
        repo: Path, tmp_path: Path) -> None:
    root = state_root_path(repo)
    (root / "tickets").mkdir(parents=True)
    words = ["demo", "T-1", "--feedback-f", "fb.md", "--", "--answers", "after"]
    got, made = detached._replace_files(words, {"--feedback-file": "kept"}, root, "tkt1", "resume")
    try:
        assert got[:3] == ["demo", "T-1", "--feedback-file"] and got[3] == str(made[0]) and got[4:] == ["--", "--answers", "after"]
        assert made[0].read_text() == "kept" and len(made) == 1
    finally:
        for path in made:
            path.unlink()
