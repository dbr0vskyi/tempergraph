"""One refused call is one refusal, in the events of a session and in the counts read back from its logs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.contracts import EventSink, SessionRequest
from tempergraph.executors.binding import BindingTable
from tempergraph.executors.claude import ClaudeExecutor
from tempergraph.improve import digest, review
from tempergraph.store.layout import run_dir

from .fixtures import streams as S


def _line_report(name: str, call_id: str) -> dict[str, Any]:
    return {**S.denied(name), "tool_use_id": call_id}


def _result_report(*calls: tuple[str, str]) -> dict[str, Any]:
    return S.result(permission_denials=[{"tool_name": name, "tool_use_id": cid} for name, cid in calls])


@pytest.mark.parametrize(("msgs", "names"), [
    pytest.param([_line_report("Bash", "c1"), _result_report(("Bash", "c1"))], ["Bash"], id="both places"),
    pytest.param([_result_report(("Write", "c1"))], ["Write"], id="result only"),
    pytest.param([_line_report("Bash", "c1"), _line_report("Bash", "c2"),
                  _result_report(("Bash", "c1"), ("Bash", "c2"))], ["Bash", "Bash"], id="two calls of one tool"),
])
# SSN-AC11 (SSN-B14), AC 7
def test_ssn_ac11_one_denied_event_per_refused_call(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, msgs: list[dict[str, Any]], names: list[str]) -> None:
    S.fake_claude(tmp_path, monkeypatch, {"lines": [S.init(), *msgs]})
    executor = ClaudeExecutor(bindings=BindingTable())
    request = SessionRequest(kind="step", prompt="Write notes.", workdir=tmp_path, alias="medium",
                             session_key="draft.1.step", tools=("read",), session_dir=tmp_path / "s")
    for _ in range(2):  # what one session reported is not held against the next one
        sink = EventSink()
        res = executor.run_step(request, sink)
        assert [e.data["name"] for e in sink.events if e.kind == "denied"] == names
        assert list(res.denied) == names


def _jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def _refused(tmp_path: Path, journal_rows: int, raw: list[dict[str, Any]] | None) -> int:
    session = tmp_path / "draft.1.step"
    session.mkdir()
    _jsonl(session / "activity.jsonl", [{"ev": "denied", "name": "Bash"}] * journal_rows)
    if raw is not None:
        _jsonl(session / "raw.jsonl", raw)
    doc = digest.build(session, {"session_key": "draft.1.step", "ok": True})
    return int(doc["tools"]["Bash"]["refused"])


@pytest.mark.parametrize(("journal_rows", "raw", "counted"), [
    pytest.param(2, [_line_report("Bash", "c1"), _result_report(("Bash", "c1"))], 1, id="one call doubled"),
    pytest.param(4, [_line_report("Bash", "c1"), _line_report("Bash", "c2"),
                     _result_report(("Bash", "c1"), ("Bash", "c2"))], 2, id="two calls doubled"),
    pytest.param(2, None, 2, id="no raw stream"),
])
# SRV-AC65 (SRV-B56), AC 7
def test_srv_ac65_a_digest_counts_a_refused_call_once(
        tmp_path: Path, journal_rows: int, raw: list[dict[str, Any]] | None, counted: int) -> None:
    assert _refused(tmp_path, journal_rows, raw) == counted


# SRV-AC65 (SRV-B56), AC 1, AC 7
def test_srv_ac65_a_view_counts_a_stored_doubled_refusal_once(tmp_path: Path) -> None:
    session = run_dir(tmp_path, "demo", "T-1") / "sessions" / "draft.1.step"
    session.mkdir(parents=True)
    _jsonl(session / "activity.jsonl", [{"ev": "denied", "name": "Bash"}] * 2)
    _jsonl(session / "raw.jsonl", [_line_report("Bash", "c1"), _result_report(("Bash", "c1"))])
    stored = digest.build(session, {"session_key": "draft.1.step", "ok": True})
    stored["tools"]["Bash"]["refused"] = 2
    digest_file = session / "digest.json"
    digest_file.write_text(json.dumps(stored), encoding="utf-8")

    def shown() -> int:
        d = digest.read(tmp_path, "demo", "T-1", "draft.1.step")
        assert d is not None
        text, _, _ = review.view(tmp_path, "demo", "T-1", d, None, "tok")
        return int(json.loads(text.split("## Digest\n")[1].splitlines()[0])["tools"]["Bash"]["refused"])

    assert shown() == 1
    assert json.loads(digest_file.read_text(encoding="utf-8")) == stored
    (session / "activity.jsonl").unlink()
    (session / "raw.jsonl").unlink()
    assert shown() == 2
