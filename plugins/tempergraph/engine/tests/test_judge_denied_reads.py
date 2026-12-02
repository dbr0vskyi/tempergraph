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
    # GRD-AC8 (GRD-B12)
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
