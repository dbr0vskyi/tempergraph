"""`run --detach` and `resume --detach`: the report, the refusals, the failures and the reads (DTR-AC2, DTR-AC3,
DTR-AC4, DTR-AC7, CLI-AC7, CLI-AC22). The starter seam runs the process entry in this interpreter."""

from __future__ import annotations

import io
import json
import re
import subprocess
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tempergraph.catalog import Catalog
from tempergraph.cli import detached, detached_ticket
from tempergraph.cli.main import UsageError, _parse, command_tree, main
from tempergraph.durability.lock import RunLock
from tempergraph.executors.registry import Registry
from tempergraph.executors.standins import ScriptedExecutor, standin
from tempergraph.run.runner import ledger_rows
from tempergraph.store.layout import lock_path, run_dir, state_root_path
from tempergraph.workspace import run_branch

from .conftest import hash_tree
from .fixtures.workflows import two_step
from .test_ask_wait import _expire, asking_wf, waiting_wf
from .test_ask_wait import ex as ask_ex
from .test_cli import PERSON, cli, settings
from .test_run import DRAFT, judge
from .test_wait_runner_frees_lock import pausing

RUN = ("run", "demo", "Release", "1.2", "notes", "--task-id", "T-1")


class Starter:
    """The launch seam: runs the process entry in this interpreter and records each call."""

    def __init__(self, repo: Path, ex: ScriptedExecutor | None, ok: bool = True, spec: Any = None) -> None:
        self.repo, self.ex, self.ok, self.spec, self.calls = repo, ex, ok, spec, 0

    def __call__(self, ticket_id: str, home: Path, *, cwd: Path) -> bool:
        self.calls += 1
        if not self.ok:
            return False
        reg = Registry()
        if self.ex is not None:
            reg.register(self.ex)
        detached.main([ticket_id], catalog=Catalog(specs={"demo": self.spec or two_step()}), registry=reg,
                      run_settings=settings, signals=PERSON)
        return True


def det(repo: Path, ex: ScriptedExecutor | None, *argv: str, starter: Callable[..., bool] | None = None,
        monkeypatch: pytest.MonkeyPatch, signals: tuple[dict[str, str], bool] = PERSON,
        spec: Any = None) -> tuple[int, str, str]:
    monkeypatch.chdir(repo)
    out, err = io.StringIO(), io.StringIO()
    reg = Registry()
    if ex is not None:
        reg.register(ex)
    code = main(list(argv), catalog=Catalog(specs={"demo": spec or two_step()}), registry=reg, cwd=repo, out=out, err=err,
                run_settings=settings, signals=signals, starter=starter or Starter(repo, ex, spec=spec))
    return code, out.getvalue(), err.getvalue()


def tickets(repo: Path) -> list[Path]:
    folder = state_root_path(repo) / "tickets"
    return sorted(folder.glob("*")) if folder.exists() else []


def test_json_report_of_a_detached_run_DTR_AC2(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # DTR-AC2
    code, out, err = det(repo, pausing(), *RUN, "--detach", "--json", monkeypatch=monkeypatch)
    assert code == 0, err
    assert err == ""  # DTR-B3: the lines on standard error are the report without `--json`
    doc = json.loads(out)
    assert next(iter(doc)) == "schema_version" and doc["thread_id"] == "demo/T-1" and doc["detached"] is True
    assert doc["wait"] == "tempergraph wait demo/T-1"
    assert "tempergraph status demo/T-1 --detail" in doc["read"] and "tempergraph logs demo/T-1 --kind process" in doc["read"]
    assert tickets(repo) == []  # the process removed its ticket


def test_text_report_of_a_detached_resume_DTR_AC2(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # DTR-AC2
    assert cli(repo, pausing(), *RUN)[0] == 3
    ex = standin("claude", steps=[DRAFT], judges=[judge()])
    code, out, err = det(repo, ex, "resume", "demo", "T-1", "--decision", "proceed", "--detach", monkeypatch=monkeypatch)
    assert code == 0, err
    assert out == ""
    assert "demo/T-1" in err and "tempergraph wait demo/T-1" in err
    assert "tempergraph status demo/T-1 --detail" in err and "tempergraph logs demo/T-1 --kind process" in err


def refused_alike(repo: Path, monkeypatch: pytest.MonkeyPatch, argv: tuple[str, ...], ex: ScriptedExecutor | None = None,
                  signals: tuple[dict[str, str], bool] = PERSON, spec: Any = None, plain_writes: bool = False) -> None:
    """The detached form is refused first, with nothing written and no process started, and gives the exit code and
    message of the same call without `--detach`. `plain_writes` is for a call whose plain form writes before it refuses."""
    before = hash_tree(state_root_path(repo))
    starter = Starter(repo, ex, spec=spec)
    code, out, err = det(repo, ex, *argv, "--detach", starter=starter, monkeypatch=monkeypatch, signals=signals, spec=spec)
    assert code == 2, (code, err)
    assert starter.calls == 0 and tickets(repo) == []
    assert hash_tree(state_root_path(repo)) == before
    plain = cli(repo, ex, *argv, signals=signals, catalog=Catalog(specs={"demo": spec or two_step()}))
    assert plain[0] == 2, plain
    assert (code, err) == (plain[0], plain[2])
    assert (json.loads(out) if out.strip() else None) == plain[1]
    if not plain_writes:
        assert hash_tree(state_root_path(repo)) == before


def test_refused_runs_are_refused_first_DTR_AC3(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # DTR-AC3
    assert cli(repo, pausing(), *RUN)[0] == 3
    refused_alike(repo, monkeypatch, RUN)  # an existing thread
    refused_alike(repo, monkeypatch, ("run", "nope", "notes", "--task-id", "T-2"))  # an unknown workflow
    refused_alike(repo, monkeypatch, ("run", "demo", "--task-id", "T-3"))  # an empty request


def test_refused_resumes_are_refused_first_DTR_AC3(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # DTR-AC3
    assert cli(repo, pausing(), *RUN)[0] == 3
    agent = ({"CLAUDECODE": "1"}, False)
    refused_alike(repo, monkeypatch, ("resume", "demo", "T-1", "--decision", "proceed", "--as-agent"), signals=agent)
    holder = RunLock(lock_path(state_root_path(repo), "demo", "T-1")).acquire()  # a running thread
    try:
        refused_alike(repo, monkeypatch, ("resume", "demo", "T-1", "--decision", "proceed"))
    finally:
        holder.release()


def test_a_resume_at_a_breakpoint_is_refused_first_after_its_own_step_DTR_AC3(  # DTR-AC3
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    assert cli(repo, pausing(), *RUN, "--pause-before", "draft")[0] == 3
    refused_alike(repo, monkeypatch, ("resume", "demo", "T-1", "--decision", "proceed", "--carry"), plain_writes=True)


def test_a_resume_of_an_input_gate_is_refused_first_after_its_answers_step_DTR_AC3(  # DTR-AC3
        repo: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    spec = asking_wf()
    assert cli(repo, ask_ex(), "run", "demo", "x", "--task-id", "A-1", catalog=Catalog(specs={"demo": spec}))[0] == 3
    answers = tmp_path / "answers.json"
    answers.write_text(json.dumps({"env": "prod", "ticket": "PRJ-1"}))
    argv = ("resume", "demo", "A-1", "--answers", str(answers), "--carry")
    refused_alike(repo, monkeypatch, argv, ask_ex(), spec=spec, plain_writes=True)


def test_a_resume_that_applies_a_deadline_is_refused_first_after_its_own_step_DTR_AC3(  # DTR-AC3
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    spec = waiting_wf(deadline_s=60, on_deadline="stop")
    assert cli(repo, ask_ex(), "run", "demo", "x", "--task-id", "A-1", catalog=Catalog(specs={"demo": spec}))[0] == 3
    _expire(repo)
    refused_alike(repo, monkeypatch, ("resume", "demo", "A-1", "--apply-deadline", "--carry"), ask_ex(), spec=spec)


def test_an_abbreviated_option_is_not_replayed_by_the_process_DTR_AC1(  # DTR-AC1, DTR-B7
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """`--det` is `--detach` to the parser; the ticket must not carry it, or the process would detach again."""
    spawned: list[str] = []

    def spawn(ticket_id: str, home: Path, *, cwd: Path) -> bool:  # what the process would start a second time
        spawned.append(ticket_id)
        return False

    monkeypatch.setattr("tempergraph.detach.start_detached", spawn)
    for short in ("--det", "--deta", "--detac"):
        starter = Starter(repo, pausing())
        task = f"T-{len(short)}"
        code, _, err = det(repo, pausing(), "run", "demo", "Release", "notes", "--task-id", task, short,
                           starter=starter, monkeypatch=monkeypatch)
        assert code == 0 and starter.calls == 1 and spawned == [], (short, err)
        assert tickets(repo) == []


class Spy(Starter):
    """A starter that keeps what each ticket held when the process was started."""

    def __init__(self, repo: Path, ex: ScriptedExecutor | None) -> None:
        super().__init__(repo, ex)
        self.tickets: list[dict[str, Any]] = []

    def __call__(self, ticket_id: str, home: Path, *, cwd: Path) -> bool:
        self.tickets.append(detached_ticket.read(state_root_path(self.repo), ticket_id, remove=False) or {})
        return super().__call__(ticket_id, home, cwd=cwd)


def test_a_bare_double_dash_ends_the_options_of_a_ticket_DTR_AC5(  # DTR-AC5, DTR-B7
        repo: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    (tmp_path / "x").write_text("never read")
    spy = Spy(repo, pausing())
    code, _, err = det(repo, pausing(), "run", "demo", "--task-id", "T-9", "--detach", "--", "--answers", "x",
                       starter=spy, monkeypatch=monkeypatch)
    assert code == 0, err
    [ticket] = spy.tickets
    assert ticket["files"] == {} and ticket["words"] == ["demo", "--task-id", "T-9", "--", "--answers", "x"]
    assert ticket["thread"] == "demo/T-9"


@pytest.mark.parametrize(("given", "request_words"), [
    (["run", "demo", "--task-id", "T-9", "--detach", "--", "--answers", "x"], ["--answers", "x"]),
    (["run", "demo", "fix", "it", "--task-id", "T-9", "--detach", "--", "--answers", "x"], ["fix", "it", "--answers", "x"]),
    (["run", "demo", "fix", "--task-id", "T-9", "--", "a", "--", "-b"], ["fix", "a", "--", "-b"]),
    (["run", "demo", "--", "--answers", "x", "--task-id", "T-9"], ["--answers", "x", "--task-id", "T-9"]),
])
def test_the_words_after_a_bare_double_dash_join_the_request_on_every_python(  # DTR-B7
        given: list[str], request_words: list[str]) -> None:
    """Python 3.11's argparse fills the request before the first option and then leaves `-- …` unparsed, and every
    version does when request words came before the option."""
    a = _parse(given)
    assert a.request == request_words
    assert a.task_id == ("T-9" if "T-9" not in request_words else None)


def test_an_option_like_word_before_the_double_dash_is_still_refused() -> None:
    with pytest.raises(UsageError, match="unrecognized arguments: --nope -- x"):
        _parse(["run", "demo", "fix", "--task-id", "T-9", "--nope", "--", "x"])


def test_a_request_before_the_option_and_a_bare_double_dash_start_one_ticket_DTR_AC5(  # DTR-AC5, DTR-B7
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    spy = Spy(repo, pausing())
    code, _, err = det(repo, pausing(), "run", "demo", "fix", "it", "--task-id", "T-9", "--detach", "--", "--answers", "x",
                       starter=spy, monkeypatch=monkeypatch)
    assert code == 0, err
    [ticket] = spy.tickets
    assert ticket["files"] == {} and ticket["words"] == ["demo", "fix", "it", "--task-id", "T-9", "--", "--answers", "x"]


def test_an_abbreviated_file_option_is_snapshotted_in_the_ticket_DTR_AC5(  # DTR-AC5, DTR-B7
        repo: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    assert cli(repo, pausing(), *RUN)[0] == 3
    note = tmp_path / "fb.md"
    note.write_text("use the short form")
    ex = standin("claude", steps=[DRAFT], judges=[judge()])
    spy = Spy(repo, ex)
    code, _, err = det(repo, ex, "resume", "demo", "T-1", "--decision", "proceed", "--feedback-f", str(note), "--detach",
                       starter=spy, monkeypatch=monkeypatch)
    assert code == 0, err
    [ticket] = spy.tickets
    assert ticket["files"] == {"--feedback-file": "use the short form"}
    assert ticket["words"][-2:] == ["--feedback-f", str(note)]  # the words stay as given; the process names the option in full


def test_a_process_that_ended_before_it_wrote_anything_is_reported_at_once_DTR_AC4(  # DTR-AC4
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("tempergraph.detach.ended", lambda ticket: 3)  # the process is gone and left no result
    started = time.monotonic()
    code, out, err = det(repo, pausing(), *RUN, "--detach", "--json", starter=lambda t, h, *, cwd: True,
                         monkeypatch=monkeypatch)
    assert time.monotonic() - started < 30  # not the silence limit
    assert code == 5 and json.loads(out)["reason"] == "launch_failed" and "exit 3" in json.loads(out)["message"], err
    assert tickets(repo) == [] and not run_dir(state_root_path(repo), "demo", "T-1").exists()


def test_a_real_process_that_dies_at_import_is_reported_at_once_DTR_AC4(  # DTR-AC4
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("tempergraph.detach.DETACHED_RUN", "tempergraph_no_such_module")
    monkeypatch.chdir(repo)
    out, err = io.StringIO(), io.StringIO()
    reg = Registry()
    reg.register(pausing())
    started = time.monotonic()
    code = main([*RUN, "--detach"], catalog=Catalog(specs={"demo": two_step()}), registry=reg, cwd=repo, out=out,
                err=err, run_settings=settings, signals=PERSON)  # no starter seam: the launcher starts a real process
    assert code == 5, err.getvalue()
    assert "ended" in err.getvalue() + out.getvalue()
    assert time.monotonic() - started < 60
    assert tickets(repo) == []


def test_an_alias_and_a_workspace_that_are_refused_are_refused_first_DTR_AC3(  # DTR-AC3
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    assert cli(repo, pausing(), *RUN, "--alias", "nick")[0] == 3
    refused_alike(repo, monkeypatch, ("run", "demo", "Release", "notes", "--task-id", "T-2", "--alias", "nick"))
    refused_alike(repo, monkeypatch, ("run", "demo", "Release", "notes", "--task-id", "T-3", "--alias", "not valid!"))
    subprocess.run(["git", "branch", run_branch("demo", "T-4")], cwd=repo, check=True, capture_output=True)
    refused_alike(repo, monkeypatch, ("run", "demo", "Release", "notes", "--task-id", "T-4"))


def test_one_report_and_one_refusal_for_one_new_thread_DTR_AC4(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # DTR-AC4
    first = det(repo, pausing(), *RUN, "--detach", monkeypatch=monkeypatch)
    second = det(repo, pausing(), *RUN, "--detach", monkeypatch=monkeypatch)
    assert sorted((first[0], second[0])) == [0, 2]


def test_a_stop_before_the_run_starts_reports_the_process_text_DTR_AC4(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # DTR-AC4
    assert cli(repo, pausing(), *RUN, "--pause-before", "draft")[0] == 3  # an operator breakpoint
    code, out, err = det(repo, pausing(), "resume", "demo", "T-1", "--decision", "stop", "--detach", monkeypatch=monkeypatch)
    assert code == 4, err
    assert out == "" and "demo/T-1" in err and "stopped" in err
    assert tickets(repo) == []


def test_a_start_the_system_refuses_exits_5_and_leaves_no_thread_DTR_AC4(  # DTR-AC4
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    starter = Starter(repo, None, ok=False)
    code, out, err = det(repo, pausing(), *RUN, "--detach", "--json", starter=starter, monkeypatch=monkeypatch)
    assert code == 5 and starter.calls == 1, err
    assert json.loads(out)["reason"] == "launch_failed"
    assert tickets(repo) == [] and not run_dir(state_root_path(repo), "demo", "T-1").exists()


def test_a_live_detached_run_is_read_as_any_run_DTR_AC7(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # DTR-AC7
    code, _, err = det(repo, pausing(), *RUN, "--detach", monkeypatch=monkeypatch)
    assert code == 0, err
    assert cli(repo, None, "wait", "demo/T-1", "--timeout", "5")[0] == 3
    assert "demo/T-1" in str(cli(repo, None, "attention")[1])
    holder = RunLock(lock_path(state_root_path(repo), "demo", "T-1")).acquire()  # the process is alive
    try:
        assert cli(repo, None, *RUN)[0] == 2
        assert det(repo, None, *RUN, "--detach", monkeypatch=monkeypatch)[0] == 2
    finally:
        holder.release()


def test_a_detached_run_whose_process_is_gone_is_a_lost_runner_DTR_AC7(  # DTR-AC7
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    dying = standin("claude", steps=[DRAFT], judges=[])  # the judge call raises: no `run_exit` is written
    code, _, err = det(repo, dying, *RUN, "--detach", monkeypatch=monkeypatch)
    assert code == 0, err
    assert cli(repo, None, "status", "demo/T-1")[0] == 0
    assert [r for r in ledger_rows(state_root_path(repo)) if r.get("reason") == "runner_lost"] == []  # `status` adds none
    assert cli(repo, None, "handover", "demo/T-1")[0] == 0
    rows = [r for r in ledger_rows(state_root_path(repo)) if r.get("reason") == "runner_lost"]
    assert rows and rows[0]["thread_id"] == "demo/T-1"
    code, _, err = cli(repo, None, "stop", "demo/T-1")
    assert code == 2 and "not running" in err


def test_the_option_is_on_run_and_resume_only_and_names_no_id_DTR_AC3(  # CLI-AC7, CLI-AC22
        repo: Path) -> None:
    holders: list[str] = []

    def walk(node: dict[str, Any], path: str) -> None:
        for opt in node.get("arguments", []):
            if "--detach" in opt["flags"]:
                holders.append(path)
                assert not re.search(r"\b[A-Z]{2,4}-(B|AC)\d+\b", str(opt["help"] or ""))
        for child in node.get("verbs", []):
            walk(child, f"{path} {child['name']}".strip())

    walk(command_tree(), "")
    assert sorted(holders) == ["resume", "run", "schedule loop"]  # the loop's own `--detach` is older (TCK-B14)
