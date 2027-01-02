"""The `antigravity` executor against a stand-in `agy` (EAG-AC24, AGO-AC1, AGO-AC4, AGO-AC5, AGO-AC10, EAD-AC9, EAD-AC10,
EAG-AC19; AC 2, AC 4, AC 6, AC 7).

Every session runs the stand-in `tests/fixtures/agy/standin_agy.py`, which replays a recorded stream; no test starts the
real tool and none holds a credential.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from tempergraph.contracts import EventSink, InfraCause, SessionRequest
from tempergraph.executors import antigravity_models as models
from tempergraph.executors.antigravity_command import antigravity_command
from tempergraph.executors.antigravity_executor import AntigravityExecutor

FIXTURES = Path(__file__).parent / "fixtures" / "agy"
STANDIN = FIXTURES / "standin_agy.py"
LISTING = FIXTURES / "listing" / "models.txt"
CLEAN = FIXTURES / "observed" / "s01-init-text.jsonl"
SOFT_DENIAL = FIXTURES / "observed" / "s05-soft-denial.jsonl"
ERROR = FIXTURES / "observed" / "s08-error-empty-conversation.jsonl"
NO_RESULT = FIXTURES / "observed" / "s11-no-result.jsonl"
QUOTA = FIXTURES / "observed" / "s15-quota-at-once.jsonl"


def git(work: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=work, check=True, capture_output=True,
                   env={**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
                        "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"})


class Rig:
    def __init__(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        self.tmp = tmp_path
        self.mp = monkeypatch
        self.binary = tmp_path / "bin" / "agy"
        self.binary.parent.mkdir()
        self.binary.write_text(f"#!{sys.executable}\n" + STANDIN.read_text(encoding="utf-8"), encoding="utf-8")
        self.binary.chmod(0o755)
        self.work = tmp_path / "work"
        self.work.mkdir()
        (self.work / "a.txt").write_text("one\n", encoding="utf-8")
        git(self.work, "init", "-q")
        git(self.work, "add", "a.txt")
        git(self.work, "commit", "-q", "-m", "first")
        self.log = tmp_path / "standin.log.json"
        self.sessions = tmp_path / "sessions"
        self.mp.setenv("STANDIN_AGY_MODELS", str(LISTING))
        self.mp.setenv("STANDIN_AGY_LOG", str(self.log))
        self.stream(CLEAN)

    def stream(self, path: Path) -> None:
        self.mp.setenv("STANDIN_AGY_STREAM", str(path))

    def executor(self, **more: Any) -> AntigravityExecutor:
        ex = AntigravityExecutor(binary=str(self.binary), grace_s=1.0, **more)
        assert ex.probe().ok
        return ex

    def request(self, **over: Any) -> SessionRequest:
        fields: dict[str, Any] = {"kind": "step", "prompt": "Read a.txt and say what it holds.\n", "workdir": self.work,
                                  "alias": "small", "session_key": "k1", "tools": ("read",), "timeout_s": 30,
                                  "session_dir": self.sessions / "k1"}
        fields.update(over)
        return SessionRequest(**fields)

    def run(self, **over: Any) -> tuple[Any, AntigravityExecutor]:
        ex = self.executor()
        return ex.run_step(self.request(**over), EventSink()), ex

    def logged(self) -> dict[str, Any]:
        return json.loads(self.log.read_text(encoding="utf-8"))


@pytest.fixture
def rig(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Rig:
    return Rig(tmp_path, monkeypatch)


def test_probe_reads_the_version_and_the_listing_and_names_a_missing_or_signed_out_tool(rig: Rig):
    # EAG-AC24 (probe through the non-interactive listing); EAD-AC3
    ok = AntigravityExecutor(binary=str(rig.binary)).probe()
    assert (ok.ok, ok.version) == (True, "1.6.0")
    assert "gemini-helium-low" in ok.facts["listing"]
    rig.mp.setenv("STANDIN_AGY_SIGNED_OUT", "1")
    assert AntigravityExecutor(binary=str(rig.binary)).probe().reason == "signed_out"
    rig.mp.delenv("STANDIN_AGY_SIGNED_OUT")
    assert AntigravityExecutor(binary=str(rig.tmp / "none" / "agy")).probe().reason == "missing"


def test_a_clean_read_only_step_runs_with_the_builders_arguments_and_the_prompt_on_stdin(rig: Rig):
    # EAG-AC24, AGO-AC1, EAD-AC9, EAD-AC10: arguments, settings and working folder of the builder; the prompt on
    # stdin only; the usage of the one session; a cost the tool does not report is null; a session that changes no
    # file is no workspace change (the class word is `success`)
    res, ex = rig.run()
    assert (res.ok, res.error_kind, res.infra_cause, res.timed_out, res.partial) == (True, None, None, False, False)
    assert ex.last_outcome.class_word == "success"
    seen = rig.logged()
    bound = models.default_binding("small")
    built = antigravity_command(capabilities=("read",), in_worktree=False, read_only=True, requires_confinement=False,
                                workspace=str(rig.work), model=bound, effort=None, print_timeout=60)
    assert seen["argv"] == list(built.arguments)
    # EAG-B12: the request's limit is 30 s, so the tool's own bound is 30 s above it
    assert seen["argv"][seen["argv"].index("--print-timeout") + 1] == "60s"
    assert "--effort" not in seen["argv"]
    assert Path(seen["cwd"]).resolve() == rig.work.resolve()
    assert json.loads(seen["stdin"]) == {"event": "user", "message": {"content": "Read a.txt and say what it holds.\n"}}
    assert not any("Read a.txt" in a for a in seen["argv"])
    assert (res.usage.input_tokens, res.usage.output_tokens) == (10670, 10)
    assert res.usage.reported_cost_usd is None and res.usage.estimated_cost_usd is None
    # the usage line is incomplete: a session with neither a reported nor an estimated cost is one the run's cost
    # line counts as unmeasured (EAD-AC9)
    figures = res.usage.to_json()
    assert not any(isinstance(figures[k], int | float) for k in ("reported_cost_usd", "estimated_cost_usd"))
    assert (rig.sessions / "k1" / "raw.jsonl").is_file()


def test_a_session_and_its_retry_each_record_their_own_usage_and_the_total_is_the_sum_EAD_AC9(
        rig: Rig, tmp_path: Path):
    # EAD-AC9: 100 tokens for the session, 40 for its retry, a total of 140; a result with no usage records null
    def stream(name: str, tokens: int | None) -> Path:
        body = ""
        for line in CLEAN.read_text(encoding="utf-8").splitlines():
            if line.startswith("{") and '"usage"' in line:
                doc = json.loads(line)
                holder = doc["result"] if "result" in doc else doc["step_update"]
                if tokens is None:
                    del holder["usage"]
                else:
                    holder["usage"] = {"input_tokens": tokens, "output_tokens": 0}
                line = json.dumps(doc)
            body += line + "\n"
        path = tmp_path / name
        path.write_text(body, encoding="utf-8")
        return path

    ex = rig.executor()
    rig.stream(stream("first.jsonl", 100))
    first = ex.run_step(rig.request(session_key="k1", session_dir=rig.sessions / "k1"), EventSink())
    rig.stream(stream("retry.jsonl", 40))
    retry = ex.run_step(rig.request(session_key="k1.retry", session_dir=rig.sessions / "k1.retry"), EventSink())
    assert (first.usage.input_tokens, retry.usage.input_tokens) == (100, 40)  # the thread's total is read in the run test
    rig.stream(stream("none.jsonl", None))
    bare = ex.run_step(rig.request(session_key="k2", session_dir=rig.sessions / "k2"), EventSink())
    figures = bare.usage.to_json()
    assert figures["reported_cost_usd"] is None and figures["estimated_cost_usd"] is None
    assert not any(v == 0 for v in figures.values() if isinstance(v, int | float) and not isinstance(v, bool)), figures


def test_the_effort_is_part_of_the_model_name_passed(rig: Rig):
    # EAG-AC24, EAM-AC3
    from tempergraph.contracts import SessionOptions

    rig.run(options=SessionOptions(effort="high"))
    argv = rig.logged()["argv"]
    assert argv[argv.index("--model") + 1] == "gemini-helium-high" and "--effort" not in argv


def test_a_soft_denial_is_a_denied_session(rig: Rig):
    # AGO-AC4
    rig.stream(SOFT_DENIAL)
    res, ex = rig.run()
    assert (res.ok, res.error_kind, res.denied) == (False, "denied", ("run_command",))
    assert ex.last_outcome.class_word == "soft_denial"


def test_an_error_result_is_a_model_failure(rig: Rig):
    # AGO-AC4 (error result), AGO-AC1
    rig.stream(ERROR)
    res, ex = rig.run()
    assert (res.ok, res.error_kind, res.infra_cause) == (False, "model", None)
    assert ex.last_outcome.class_word == "unknown_model"


def test_the_standin_prints_the_first_error_line_then_the_structured_line_of_a_fixture(rig: Rig):
    # AGU-AC1, AC 1, AC 6: the stand-in replays both error lines of the quota fixture, in that order; the fixture holds
    # no exit code, so the test gives 3
    rig.stream(QUOTA)
    rig.mp.setenv("STANDIN_AGY_EXIT", "3")
    expected_exit = 3
    first = structured = None
    for raw in QUOTA.read_text(encoding="utf-8").split("\n"):
        if raw.startswith("STDERR first line:"):
            first = raw[len("STDERR first line:"):].strip()
        elif raw.startswith("STDERR structured line:"):
            structured = raw[len("STDERR structured line:"):].strip()
    assert first and structured and structured.startswith("AGY_ERROR:")
    _, ex = rig.run()
    assert ex.last_outcome.exit_code == expected_exit
    lines = (rig.sessions / "k1" / "stderr.log").read_text(encoding="utf-8").splitlines()
    assert lines[:2] == [first, structured]


def test_a_session_on_the_quota_error_is_a_usage_limit_with_its_reset_AGU_AC4_AC1_AC2(rig: Rig):
    # AGU-AC4, AGU-B1, AGO-B18; AC 1, AC 2, AC 6: both signs are read from the session's error output, the reset is
    # counted from the instant the process ended (1h19m46s = 4,786 seconds)
    import time

    rig.stream(QUOTA)
    rig.mp.setenv("STANDIN_AGY_EXIT", "3")  # the fixture records no exit code; the test chooses one
    before = time.time()
    res, ex = rig.run()
    after = time.time()
    assert (res.ok, res.usage_limit, res.error_kind, res.infra_cause) == (False, True, "model", None)
    assert ex.last_outcome.class_word == "allowance_spent"
    assert res.usage_limit_resets_at is not None
    assert before + 4786 <= res.usage_limit_resets_at <= after + 4786


@pytest.mark.parametrize("code", [1, 3])
def test_a_quota_result_with_no_error_output_is_not_a_usage_limit_AGU_AC2_AC1(rig: Rig, code: int):
    # AGU-AC2, AGO-B18; AC 1, AC 4, AC 6: a request with no session folder has no `stderr.log`, so one sign is missing
    rig.stream(QUOTA)
    rig.mp.setenv("STANDIN_AGY_EXIT", str(code))
    res, ex = rig.run(session_dir=None)
    assert res.usage_limit is False
    assert ex.last_outcome.class_word == ("unlisted_error" if code == 1 else "unrecognised")


def test_a_stream_that_breaks_off_is_no_result(rig: Rig):
    # AGO-AC5
    rig.stream(NO_RESULT)
    res, _ = rig.run()
    assert (res.ok, res.infra_cause) == (False, InfraCause.NO_RESULT)


def test_the_engine_stops_a_session_past_its_time_limit_or_idle_limit(rig: Rig):
    # AGO-AC10
    rig.mp.setenv("STANDIN_AGY_HANG", "30")
    timed, ex = rig.run(timeout_s=1)
    assert (timed.ok, timed.timed_out, timed.partial) == (False, True, True)
    assert ex.last_outcome.class_word == "engine_stop"
    # EAG-AC24: the tool's own bound (the limit plus 30 s) was not reached; the engine's stop came first
    assert timed.argv[timed.argv.index("--print-timeout") + 1] == "31s"
    assert timed.duration_s is not None and timed.duration_s < 31
    idle, _ = rig.run(timeout_s=60, idle_s=1)
    assert (idle.ok, idle.stalled, idle.partial, idle.timed_out) == (False, True, True, False)


@pytest.mark.parametrize("mode", ["worktree", "in place"])
def test_a_file_changed_by_a_read_only_session_is_a_workspace_change(rig: Rig, mode: str):
    # EAD-AC10, AGO-AC20: a created file in a worktree, a changed tracked file in place
    if mode == "worktree":
        rig.mp.setenv("STANDIN_AGY_TOUCH", str(rig.work / "new.txt"))
    else:
        rig.mp.setenv("STANDIN_AGY_APPEND", str(rig.work / "a.txt"))
    res, ex = rig.run(in_engine_worktree=mode == "worktree")
    assert (res.ok, res.error_kind, res.infra_cause) == (False, "unknown", None)
    assert ex.last_outcome.class_word == "workspace_changed"
    # the marks of the other behaviours stay
    git(rig.work, "checkout", "-q", "a.txt")
    (rig.work / "new.txt").unlink(missing_ok=True)
    rig.mp.setenv("STANDIN_AGY_HANG", "30")
    stopped, ex = rig.run(timeout_s=1, in_engine_worktree=mode == "worktree")
    assert (stopped.ok, stopped.timed_out) == (False, True)
    assert ex.last_outcome.class_word == "workspace_changed" and ex.last_outcome.timed_out


@pytest.mark.parametrize("state", ["modified tracked", "untracked"])
def test_a_session_that_edits_a_file_already_changed_before_it_is_a_workspace_change(rig: Rig, state: str):
    # EAD-AC10, EAD-AC12, AC 4: the status line of a file changed before the session is the same after it, so the compare reads
    # the content; a session that leaves such a file as it was is no change
    target = rig.work / ("a.txt" if state == "modified tracked" else "pre.txt")
    target.write_text("already changed\n", encoding="utf-8")
    ex = rig.executor()
    res = ex.run_step(rig.request(), EventSink())
    assert res.ok and ex.last_outcome.class_word == "success"
    rig.mp.setenv("STANDIN_AGY_APPEND", str(target))
    res = ex.run_step(rig.request(session_key="k2", session_dir=rig.sessions / "k2"), EventSink())
    assert (res.ok, res.error_kind) == (False, "unknown")
    assert ex.last_outcome.class_word == "workspace_changed"
    assert target.read_text(encoding="utf-8").endswith("changed by the session\n")


def test_a_file_under_a_launcher_owned_path_is_left_out_of_the_comparison(rig: Rig):
    # EAD-AC10: the executor declares `.agy/` launcher-owned; a file the session writes there is no workspace change,
    # while the same write beside it is
    (rig.work / ".agy").mkdir()
    rig.mp.setenv("STANDIN_AGY_TOUCH", str(rig.work / ".agy" / "state.json"))
    ex = rig.executor(launcher_owned_paths=(".agy/",))
    assert ex.capabilities().launcher_owned_paths == (".agy/",)
    res = ex.run_step(rig.request(), EventSink())
    assert res.ok and ex.last_outcome.class_word == "success"
    assert (rig.work / ".agy" / "state.json").is_file()
    rig.mp.setenv("STANDIN_AGY_TOUCH", str(rig.work / "other.txt"))
    res = ex.run_step(rig.request(session_key="k2", session_dir=rig.sessions / "k2"), EventSink())
    assert not res.ok and ex.last_outcome.class_word == "workspace_changed"


def test_a_planted_sign_in_is_neither_read_nor_copied_and_no_credential_variable_is_added(rig: Rig):
    # EAG-AC19, AGC-AC7
    home = rig.tmp / "home"
    home.mkdir()
    canary = "canary-" + "7f3a9c"
    (home / "signin.json").write_text(canary, encoding="utf-8")
    keychain = home / "Library" / "Keychains"  # the folder the tool signs in from on macOS (research row A27)
    keychain.mkdir(parents=True)
    (keychain / "login.keychain-db").write_text(canary, encoding="utf-8")
    before = (home / "signin.json").stat().st_mtime_ns
    tree = sorted(p.relative_to(home).as_posix() for p in home.rglob("*"))
    rig.mp.setenv("HOME", str(home))  # a launch that wrote under HOME would change the planted directory
    res, _ = rig.run()
    assert res.ok
    seen = rig.logged()
    assert set(seen["env"]) <= set(os.environ) | {"TEMPERGRAPH_SESSION_KEY"}
    assert canary not in json.dumps(seen)
    assert sorted(p.relative_to(home).as_posix() for p in home.rglob("*")) == tree  # no file made, copied or linked
    assert not any(p.is_symlink() for p in home.rglob("*"))
    assert (home / "signin.json").stat().st_mtime_ns == before
    assert (keychain / "login.keychain-db").read_text(encoding="utf-8") == canary
    for p in rig.sessions.rglob("*"):
        if p.is_file():
            assert canary not in p.read_text(encoding="utf-8", errors="replace")


@pytest.mark.parametrize("over", [{"tools": ("read", "edit")}, {"tools": ("subagent",)}, {"alias": "antigravity:none"}])
def test_a_refused_session_record_holds_the_weaker_line_too_EAD_AC5(rig: Rig, over: dict[str, Any]):
    # EAD-AC5 (EAD-B8): the session record of a unit on `antigravity` holds the line, a refused session's as well
    ex = rig.executor()
    refused = ex.run_step(rig.request(**over), EventSink())
    assert (refused.ok, refused.error_kind) == (False, "refused")
    ran = ex.run_step(rig.request(session_key="k2", session_dir=rig.sessions / "k2"), EventSink())
    assert ran.ok
    marks = ex.session_marks(refused)
    assert marks["not_shipped"] is True and "antigravity" in marks["weaker"]
    assert marks["weaker"] == ex.session_marks(ran)["weaker"] == ex.admit(tools=("read",)).weaker


def test_a_judge_is_refused(rig: Rig):
    # EAG-B3 (the executor runs no judge)
    from tempergraph.contracts import ViewSet

    res = rig.executor().run_judge(rig.request(kind="judge"), ViewSet(), EventSink())
    assert (res.ok, res.error_kind) == (False, "refused")
