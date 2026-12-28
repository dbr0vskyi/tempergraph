"""The Antigravity gatekeeper hook: what it answers, what it logs, what it loads and how fast it ends
(AGK-AC1 to AGK-AC10; AC 1 to AC 6 of task ag7).

Each test starts the module as a process with `python -m`, as `agy` would, and gives it a hook call of the shape that
research A28 records. No test starts `agy` or a model session.
"""

from __future__ import annotations

import importlib.util
import io
import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from tempergraph.executors import antigravity_gatekeeper as gatekeeper
from tempergraph.executors import capabilities

from .conftest import within_calibration

MODULE = "tempergraph.executors.antigravity_gatekeeper"
CANARY = "canary-7f3a91"


def hook_call(name: Any = "read_file", *, canary: str = CANARY, with_name: bool = True) -> dict[str, Any]:
    """A hook input of the shape research A28 records, with a planted string in every field that holds content."""
    tool_call: dict[str, Any] = {"args": {"AbsolutePath": f"/work/{canary}.txt", "note": canary}, "id": "call-1"}
    if with_name:
        tool_call["name"] = name
    return {"toolCall": tool_call, "cwd": f"/work/{canary}", "conversationId": "conv-1", "modelName": "a-model",
            "stepIdx": 4, "lastUserInput": f"please read {canary}", "transcriptPath": f"/work/{canary}.jsonl"}


def encode(call: Any) -> bytes:
    return json.dumps(call).encode("utf-8")


def allow_file(tmp_path: Path, content: Any, name: str = "allow.json") -> Path:
    path = tmp_path / name
    path.write_bytes(content if isinstance(content, bytes) else json.dumps(content).encode("utf-8"))
    return path


def run_gate(stdin: bytes, *, allow: Path | None, log: Path | None, extra: list[str] | None = None,
             flags: list[str] | None = None) -> subprocess.CompletedProcess[bytes]:
    argv = [sys.executable, *(flags or []), "-m", MODULE]
    if allow is not None:
        argv += ["--allow-list", str(allow)]
    if log is not None:
        argv += ["--log", str(log)]
    return subprocess.run(argv + (extra or []), input=stdin, capture_output=True, timeout=60, check=False)


def decide(tmp_path: Path, call: Any, allow_list: Any) -> subprocess.CompletedProcess[bytes]:
    stdin = call if isinstance(call, bytes) else encode(call)
    return run_gate(stdin, allow=allow_file(tmp_path, allow_list), log=tmp_path / "decisions.log")


def assert_allowed(done: subprocess.CompletedProcess[bytes]) -> None:
    assert done.returncode == 0
    assert done.stdout == b""
    assert done.stderr == b""


def assert_denied(done: subprocess.CompletedProcess[bytes]) -> str:
    """One JSON object and nothing else on standard output, exit code 0, no traceback; returns the reason."""
    assert done.returncode == 0, done.stderr
    assert done.stderr == b""
    answer = json.loads(done.stdout.decode("utf-8"))
    assert isinstance(answer, dict) and set(answer) == {"decision", "reason"}
    assert answer["decision"] == "deny"
    assert isinstance(answer["reason"], str) and answer["reason"]
    assert CANARY not in done.stdout.decode("utf-8")
    return answer["reason"]


@pytest.mark.parametrize(("allow_list", "name"), [
    (["view_file"], "view_file"),  # an entry of the list
    (["view_file"], "read_file"),  # the step name paired with an entry
    (["write_to_file"], "write_file"),
    (["run_command"], "run_command"),
    (["grep_search"], "grep_search"),  # a tool with no pair, allowed by the name the call carries
])
def test_agk_ac1_a_listed_name_or_its_paired_step_name_is_answered_with_nothing(tmp_path, allow_list, name):
    # AGK-AC1, AGK-AC6; AC 1 of task ag7
    assert_allowed(decide(tmp_path, hook_call(name), allow_list))


def test_agk_ac2_a_name_the_list_does_not_hold_is_denied_with_one_fixed_reason(tmp_path):
    # AGK-AC2; AC 1 of task ag7
    cases = [
        (["view_file", "run_command"], "write_file"),
        ([], "view_file"),  # an empty allow-list denies every call
        ([], "grep_search"),
        (["view_*"], "view_file"),  # an entry is never a pattern
        (["view_file"], "write_file"),
        (["grep_search"], "read_file"),  # a pair is read from the list name to the step name only
    ]
    reasons = {assert_denied(decide(tmp_path, hook_call(name), allow_list)) for allow_list, name in cases}
    assert len(reasons) == 1


def test_agk_ac3_a_never_granted_name_is_denied_though_the_list_holds_it(tmp_path):
    # AGK-AC3; AC 2 of task ag7
    names = []
    for key in capabilities.ANTIGRAVITY_NEVER_GRANTED:
        names.append(key)
        if key.endswith("*"):
            names.append(key[:-1] + "click")  # a name that begins with the text before the `*`
    assert "run_workflow" in names and any(n.startswith("browser_") for n in names)
    for name in names:
        assert_denied(decide(tmp_path, hook_call(name), [name, "view_file"]))


@pytest.mark.parametrize("stdin", [
    b"",
    b"\xff\xfe\x00 not utf-8",
    b"not json",
    b"[]",
    b'"read_file"',
    json.dumps({}).encode(),
    json.dumps({"toolCall": "read_file"}).encode(),
    json.dumps({"toolCall": {}}).encode(),
    json.dumps({"toolCall": {"name": 7}}).encode(),
    json.dumps({"toolCall": {"name": ""}}).encode(),
    json.dumps({"toolCall": {"name": "-"}}).encode(),
    json.dumps({"toolCall": {"name": "read file"}}).encode(),
    json.dumps({"toolCall": {"name": "read\tfile"}}).encode(),
    json.dumps({"toolCall": {"name": "read_file\n"}}).encode(),
    json.dumps({"toolCall": {"name": "read\x07file"}}).encode(),
])
def test_agk_ac4_a_call_that_cannot_be_read_is_denied(tmp_path, stdin):
    # AGK-AC4, AGK-AC6; AC 3 of task ag7: the allow-list holds every name the inputs carry
    holding = ["view_file", "read_file", "-", "", "read file", "read\tfile", "read_file\n", "read\x07file", "7"]
    assert_denied(decide(tmp_path, stdin, holding))


def test_agk_ac4_a_name_over_128_characters_is_denied_and_logged_as_a_hyphen(tmp_path):
    # AGK-AC4, AGK-AC7: the log never holds a name of unbounded length
    long, edge = "a" * 129, "a" * 128
    log = tmp_path / "decisions.log"
    allow = allow_file(tmp_path, [long, edge])
    assert_denied(run_gate(encode(hook_call(long)), allow=allow, log=log))
    assert_allowed(run_gate(encode(hook_call(edge)), allow=allow, log=log))
    assert log.read_bytes() == b"- deny\n" + edge.encode() + b" allow\n"


def test_agk_ac7_concurrent_decisions_leave_whole_lines(tmp_path):
    # AGK-AC7: one line per decision, no two interleaved
    log = tmp_path / "decisions.log"
    argv = [sys.executable, "-m", MODULE, "--allow-list", str(allow_file(tmp_path, ["view_file"])), "--log", str(log)]
    stdin = encode(hook_call("read_file"))
    procs = [subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
             for _ in range(24)]
    for proc in procs:
        assert proc.stdin is not None
        proc.stdin.write(stdin)
        proc.stdin.close()
    assert [proc.wait(timeout=60) for proc in procs] == [0] * 24
    assert log.read_bytes() == b"read_file allow\n" * 24


def test_agk_ac4_an_object_with_only_a_tool_call_that_holds_a_name_is_read(tmp_path):
    # AGK-AC4 boundary: the other fields of the call are not needed
    assert_allowed(decide(tmp_path, {"toolCall": {"name": "read_file"}}, ["view_file"]))


@pytest.mark.parametrize("content", [
    b"\xff\xfe\x00",  # not UTF-8
    b"view_file",  # not JSON
    json.dumps({"view_file": True}).encode(),  # not an array
    json.dumps("view_file").encode(),
    json.dumps(["view_file", 1]).encode(),  # an entry that is not a string
    json.dumps([["view_file"]]).encode(),
])
def test_agk_ac5_an_allow_list_file_that_cannot_be_read_denies_a_listed_call(tmp_path, content):
    # AGK-AC5; AC 3 of task ag7
    assert_denied(decide(tmp_path, hook_call("read_file"), content))


def test_agk_ac5_a_missing_allow_list_file_or_argument_denies_a_call(tmp_path):
    # AGK-AC5; AC 3 of task ag7
    log = tmp_path / "decisions.log"
    stdin = encode(hook_call("read_file"))
    assert_denied(run_gate(stdin, allow=tmp_path / "absent.json", log=log))
    assert_denied(run_gate(stdin, allow=None, log=log))
    assert_denied(run_gate(stdin, allow=tmp_path, log=log))  # a folder is not a file


def test_agk_ac5_the_reason_of_every_failure_is_the_one_reason_of_a_denial(tmp_path):
    # AGK-B2, AGK-B5: the reason holds no part of the call or of the failure
    stdin = encode(hook_call("read_file"))
    log = tmp_path / "decisions.log"
    reasons = {
        assert_denied(run_gate(stdin, allow=tmp_path / "absent.json", log=log)),
        assert_denied(run_gate(b"", allow=allow_file(tmp_path, ["view_file"]), log=log)),
        assert_denied(decide(tmp_path, hook_call("write_file"), ["view_file"])),
    }
    assert len(reasons) == 1


class _Raises:
    """A table whose read raises, as a table that is damaged would."""

    def __iter__(self):
        raise RuntimeError("table unreadable")

    def __contains__(self, item):
        raise RuntimeError("table unreadable")

    def get(self, *args):
        raise RuntimeError("table unreadable")


def _stdin(data: bytes) -> Any:
    return SimpleNamespace(buffer=io.BytesIO(data))


@pytest.mark.parametrize("table", ["ANTIGRAVITY_TOOL_PAIRS", "ANTIGRAVITY_NEVER_GRANTED"])
def test_agk_ac5_an_error_raised_inside_the_decision_is_a_deny(tmp_path, monkeypatch, table):
    # AGK-AC5; AC 3 of task ag7
    allow = allow_file(tmp_path, ["view_file"])
    monkeypatch.setattr(capabilities, table, _Raises())
    out = io.StringIO()
    code = gatekeeper.main(["--allow-list", str(allow), "--log", str(tmp_path / "d.log")],
                           _stdin(encode(hook_call("read_file"))), out)
    assert code == 0
    assert json.loads(out.getvalue())["decision"] == "deny"


def test_agk_ac5_a_table_that_cannot_be_imported_is_a_deny(tmp_path, monkeypatch):
    # AGK-AC5; AC 3 of task ag7
    allow = allow_file(tmp_path, ["view_file"])
    monkeypatch.setitem(sys.modules, "tempergraph.executors.capabilities", None)
    out = io.StringIO()
    code = gatekeeper.main(["--allow-list", str(allow), "--log", str(tmp_path / "d.log")],
                           _stdin(encode(hook_call("read_file"))), out)
    assert code == 0
    assert json.loads(out.getvalue())["decision"] == "deny"


def test_agk_ac6_the_same_call_is_allowed_or_denied_by_the_file_after_allow_list(tmp_path):
    # AGK-AC6; AC 1 of task ag7: the module is run with `python -m` and both arguments on a hook input of A28's shape
    call = hook_call("read_file")
    assert_allowed(decide(tmp_path, call, ["view_file"]))
    assert_denied(decide(tmp_path, call, ["run_command"]))


def _log_lines(path: Path) -> bytes:
    return path.read_bytes() if path.exists() else b""


@pytest.mark.parametrize(("stdin", "allow_list", "expected"), [
    (encode(hook_call("read_file")), ["view_file"], b"read_file allow\n"),
    (encode(hook_call("write_file")), ["view_file"], b"write_file deny\n"),
    (encode(hook_call(with_name=False)), ["view_file"], b"- deny\n"),
    (b"not json " + CANARY.encode(), ["view_file"], b"- deny\n"),
])
def test_agk_ac7_a_decision_leaves_one_line_with_the_name_and_the_word_and_no_content(
        tmp_path, stdin, allow_list, expected):
    # AGK-AC7; AC 4 of task ag7
    log = tmp_path / "decisions.log"
    log.write_bytes(b"earlier allow\n")
    run_gate(stdin, allow=allow_file(tmp_path, allow_list), log=log)
    assert _log_lines(log) == b"earlier allow\n" + expected
    assert CANARY.encode() not in log.read_bytes()


def test_agk_ac7_two_decisions_append_two_whole_lines_to_a_log_that_does_not_exist_yet(tmp_path):
    # AGK-AC7; AC 4 of task ag7
    log = tmp_path / "decisions.log"
    allow = allow_file(tmp_path, ["view_file"])
    run_gate(encode(hook_call("read_file")), allow=allow, log=log)
    run_gate(encode(hook_call("read_file")), allow=allow, log=log)
    assert log.read_bytes() == b"read_file allow\nread_file allow\n"


def test_agk_ac8_a_log_that_cannot_be_written_denies_a_call_the_list_holds(tmp_path):
    # AGK-AC8; AC 4 of task ag7
    stdin = encode(hook_call("read_file"))
    allow = allow_file(tmp_path, ["view_file"])
    missing = tmp_path / "no-such-folder"
    assert_denied(run_gate(stdin, allow=allow, log=None))
    assert_denied(run_gate(stdin, allow=allow, log=missing / "decisions.log"))
    assert not missing.exists()
    folder = tmp_path / "a-folder"
    folder.mkdir()
    assert_denied(run_gate(stdin, allow=allow, log=folder))


def _modules(done: subprocess.CompletedProcess[bytes]) -> set[str]:
    names = set()
    for line in done.stderr.decode("utf-8", "replace").splitlines():
        if line.startswith("import time:") and "|" in line:
            name = line.rsplit("|", 1)[1].strip()
            if name and name != "imported package":
                names.add(name)
    return names


def test_agk_ac9_only_standard_library_and_engine_modules_are_loaded_beyond_a_bare_start(tmp_path):
    # AGK-AC9; AC 5 of task ag7
    allow = allow_file(tmp_path, ["view_file"])
    gate = run_gate(encode(hook_call("read_file")), allow=allow, log=tmp_path / "decisions.log",
                    flags=["-X", "importtime"])
    bare = subprocess.run([sys.executable, "-X", "importtime", "-c", "pass"], capture_output=True, timeout=60,
                          check=False)
    assert gate.stdout == b""
    gate_modules, bare_modules = _modules(gate), _modules(bare)
    assert bare_modules, "the bare interpreter printed no import times"
    extra = gate_modules - bare_modules
    assert any(n.split(".")[0] == "tempergraph" for n in extra), "the engine's own package was not loaded"
    for name in extra:
        top = name.split(".")[0]
        if top not in sys.stdlib_module_names and top != "tempergraph" and importlib.util.find_spec(top) is None:
            continue  # `-X importtime` also lists a try that failed (Python 3.11's `copy` tries `org.python.core`)
        assert top in sys.stdlib_module_names or top == "tempergraph", f"{name} is loaded by the gatekeeper"
    # a package outside the standard library that this environment holds is not loaded
    assert "pytest" in sys.modules
    assert not [n for n in gate_modules if n.split(".")[0] in {"pytest", "_pytest", "pluggy"}]


def test_agk_ac10_the_gatekeeper_ends_within_twenty_starts_of_a_bare_interpreter(tmp_path):
    # AGK-AC10; AC 5 of task ag7
    stdin = encode(hook_call("read_file"))
    allow = allow_file(tmp_path, ["view_file"])
    log = tmp_path / "decisions.log"

    def work() -> None:
        done = run_gate(stdin, allow=allow, log=log)
        assert done.returncode == 0 and done.stdout == b""

    def bare() -> None:
        subprocess.run([sys.executable, "-c", "pass"], capture_output=True, timeout=60, check=False,
                       env=dict(os.environ))

    within_calibration(work, bare, k=20.0)
