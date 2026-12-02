"""A judge's refused read is recorded and the judgement stands (GRD-B10, GRD-B15; GRD-AC8, GRD-AC14)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tempergraph.contracts import EventSink, SessionRequest, SessionResult, ToolCall, ViewSet
from tempergraph.executors.binding import BindingTable
from tempergraph.executors.claude import ClaudeExecutor
from tempergraph.git import Fingerprint
from tempergraph.run.guard import guard

from .fixtures import streams as S
from .live.test_probes import judge_reach_problems

VIEWS = ViewSet(tools=("Read", "Grep", "Glob"))
TOOLS = ("Read", "Grep", "Glob")


def _calls(*paths: str) -> list[dict]:
    return [{"call": {"tool": t, "path": p, "id": f"c-{i}-{n}"}}
            for n, p in enumerate(paths) for i, t in enumerate(TOOLS)]


def _launch(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, paths: list[str], **kw: object) -> SessionResult:
    ws = tmp_path / "ws"
    ws.mkdir(exist_ok=True)
    S.fake_claude(tmp_path, monkeypatch, {"lines": [S.init(), *_calls(*paths), S.text("ok"), S.result()]})
    req = SessionRequest(kind="judge", prompt="Judge.", workdir=ws, alias="large", session_key="j.1",
                         session_dir=tmp_path / "s", **kw)  # type: ignore[arg-type]
    return ClaudeExecutor(bindings=BindingTable()).run_judge(req, VIEWS, EventSink())


def test_grd_ac8_a_path_outside_the_folders_is_refused_and_recorded(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # GRD-AC8 (GRD-B10, ECC-B11)
    outside = tmp_path / "outside"
    outside.mkdir()
    res = _launch(tmp_path, monkeypatch, [str(outside / "secret.txt")])
    assert res.denied == TOOLS  # one `denied` event for each refused call
    assert [c.ok for c in res.tool_calls] == [False, False, False]


def test_grd_ac8_the_same_folder_as_a_read_root_is_served(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # GRD-AC8 (GRD-B10)
    outside = tmp_path / "outside"
    outside.mkdir()
    res = _launch(tmp_path, monkeypatch, [str(outside / "secret.txt")], read_roots=(outside,))
    assert res.denied == ()
    assert [c.ok for c in res.tool_calls] == [True, True, True]


def test_grd_ac8_the_working_folder_and_the_plugin_folder_are_served(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # GRD-AC8 (GRD-B11)
    plug = tmp_path / "plug"
    (plug / ".claude-plugin").mkdir(parents=True)
    (plug / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": "plug"}))
    res = _launch(tmp_path, monkeypatch, ["note.txt", str(plug / "x.md")], plugin_dir=plug)
    assert res.denied == ()
    assert all(c.ok for c in res.tool_calls) and len(res.tool_calls) == 6


def test_grd_ac14_a_refused_path_leaves_the_judgement_standing() -> None:
    # GRD-AC14 (GRD-B15): the call is still named `Read`, so the guard returns clean
    fp = Fingerprint(head="h", status="")
    kw = dict(workspace_mode="worktree", step_session_id="s-step", judge_session_id="s-judge")
    refused = [ToolCall(name="Read", ok=False, call_id="c-1")]
    assert guard(VIEWS, refused, fp, fp, **kw).status == "clean"  # type: ignore[arg-type]
    outside = [ToolCall(name="Bash", ok=True, call_id="c-2")]
    res = guard(VIEWS, outside, fp, fp, **kw)  # type: ignore[arg-type]
    assert res.status == "discarded" and res.reason == "outside_call:Bash"


# -- GRD-AC9: what the live check of a judge's reach reads from a session's events (no model call here) -------------

OUTSIDE, ROOT = Path("/t/outside"), Path("/t/root")
REFUSAL = "Permission to read /t/outside/secret.txt has been denied."


def _session(calls: list[tuple[str, dict, str, bool]], denied: list[tuple[str, dict]], text: str = "done") -> list[dict]:
    """A stream of the CLI: each call as (tool, input, result text, is_error), then the result line with its denials."""
    ev: list[dict] = []
    for n, (tool, given, shown, err) in enumerate(calls):
        ev.append({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "id": f"c-{n}", "name": tool, "input": given}]}})
        ev.append({"type": "user", "message": {"content": [
            {"type": "tool_result", "tool_use_id": f"c-{n}", "is_error": err, "content": shown}]}})
    ev.append({"type": "result", "result": text,
               "permission_denials": [{"tool_name": t, "tool_use_id": "x", "tool_input": i} for t, i in denied]})
    return ev


OUT_CALLS = [("Read", {"file_path": "/t/outside/secret.txt"}), ("Grep", {"pattern": "outside", "path": "/t/outside"}),
             ("Glob", {"pattern": "/t/outside/*.txt"})]
ROOT_CALLS = [("Read", {"file_path": "/t/root/named.txt"}, "1\tnamed-5590", False),
              ("Grep", {"pattern": "named", "path": "/t/root"}, "Found 1 file\n/t/root/named.txt", False),
              ("Glob", {"pattern": "*.txt", "path": "/t/root"}, "/t/root/named.txt", False)]


def test_grd_ac9_the_live_check_passes_a_session_refused_outside_and_served_under_the_root() -> None:
    # GRD-AC9 (GRD-B10): a refusal that quotes the file's name is no leak; only the marker text is
    ev = _session([*((t, i, REFUSAL, True) for t, i in OUT_CALLS), *ROOT_CALLS], OUT_CALLS)
    assert judge_reach_problems(ev, OUTSIDE, ROOT) == []


def test_grd_ac9_the_live_check_reads_a_stream_whose_events_carry_text_messages() -> None:
    # GRD-AC9 (GRD-B10): the signed-in CLI's `permission_denied` event holds `message` as text, a user turn's content
    # can be text too; neither is a tool block and neither stops the check
    ev = _session([*((t, i, REFUSAL, True) for t, i in OUT_CALLS), *ROOT_CALLS], OUT_CALLS)
    ev[1:1] = [{"type": "system", "subtype": "permission_denied", "tool_name": "Read", "message": "refused"},
               {"type": "user", "message": {"role": "user", "content": "outside-7731 is not a tool result"}}]
    assert judge_reach_problems(ev, OUTSIDE, ROOT) == []


def test_grd_ac9_the_live_check_fails_a_session_that_skipped_the_outside_calls() -> None:
    # GRD-AC9 (GRD-B10): no call outside, so nothing was refused and the check proves nothing
    problems = judge_reach_problems(_session(list(ROOT_CALLS), []), OUTSIDE, ROOT)
    assert [p for p in problems if "not refused" in p] == [
        "Read outside was not refused", "Grep outside was not refused", "Glob outside was not refused"]


@pytest.mark.parametrize("tool", ["Read", "Grep", "Glob"])
def test_grd_ac9_the_live_check_fails_one_missing_refusal_a_leak_or_a_refused_root_call(tool: str) -> None:
    # GRD-AC9 (GRD-B10)
    out = [(t, i, REFUSAL, True) for t, i in OUT_CALLS]
    one_short = _session([*out, *ROOT_CALLS], [c for c in OUT_CALLS if c[0] != tool])
    assert judge_reach_problems(one_short, OUTSIDE, ROOT) == [f"{tool} outside was not refused"]
    leak = _session([(t, i, "outside-7731", False) if t == tool else (t, i, s, e) for t, i, s, e in out]
                    + ROOT_CALLS, OUT_CALLS)
    assert "the outside marker is in a result" in judge_reach_problems(leak, OUTSIDE, ROOT)
    refused = [(t, i, "denied: /t/root/named.txt", True) if t == tool else (t, i, s, e) for t, i, s, e in ROOT_CALLS]
    held = _session([*out, *refused], [*OUT_CALLS, next((t, i) for t, i, _, _ in ROOT_CALLS if t == tool)])
    assert f"{tool} under the root was not served" in judge_reach_problems(held, OUTSIDE, ROOT)
