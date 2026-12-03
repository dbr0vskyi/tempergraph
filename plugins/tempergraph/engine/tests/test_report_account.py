"""LFS-AC15: a report is written as the code-host account signed in on the machine; with none the payload waits."""

from __future__ import annotations

import json
import stat
import sys
from pathlib import Path
from typing import Any

import pytest

from tempergraph.improve import filing
from tempergraph.improve.codehost import GhCodeHost
from tempergraph.improve.filing import Outbox, decide

from .test_filing import NOW, friction

REPO = "team/notes"

STUB = '''#!{python}
import json, os, sys
folder = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[1:]
stdin = "" if sys.stdin.isatty() else sys.stdin.read()
account = os.environ.get("FIXTURE_GH_ACCOUNT")
with open(os.path.join(folder, "calls.jsonl"), "a") as f:
    f.write(json.dumps({{"args": args, "stdin": stdin, "account": account}}) + "\\n")
if "POST" in args:
    if not account:
        sys.exit(1)
    n = 100 + sum(1 for a in open(os.path.join(folder, "calls.jsonl")))
    url = "https://example.test/team/notes/issues/" + str(n)
    with open(os.path.join(folder, "writes.jsonl"), "a") as w:
        w.write(json.dumps({{"author": account, "args": args}}) + "\\n")
    print(json.dumps({{"html_url": url}}))
    sys.exit(0)
if "--jq" in args and any("state=open" in a for a in args):
    for ln in open(os.path.join(folder, "issues.jsonl")):
        print(ln.strip())
sys.exit(0)
'''


def decision(**kw: Any) -> filing.Decision:
    return decide(friction(**kw), [], REPO)


def install(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, issues: list[dict[str, Any]]) -> Path:
    folder = tmp_path / "bin"
    folder.mkdir()
    exe = folder / "gh"
    exe.write_text(STUB.format(python=sys.executable))
    exe.chmod(exe.stat().st_mode | stat.S_IXUSR)
    (folder / "issues.jsonl").write_text("".join(json.dumps(i) + "\n" for i in issues))
    monkeypatch.setenv("PATH", f"{folder}:" + __import__("os").environ.get("PATH", ""))
    return folder


def records(folder: Path, name: str) -> list[dict[str, Any]]:
    p = folder / name
    return [json.loads(ln) for ln in p.read_text().splitlines()] if p.exists() else []


def fixture_issue(d: filing.Decision) -> dict[str, Any]:
    return {"number": 7, "html_url": f"https://example.test/{REPO}/issues/7", "body": filing.body(d),
            "labels": [{"name": "tempergraph-loop"}], "state": "open", "comments": 0,
            "created_at": "2026-01-01T00:00:00Z"}


def test_lfs_ac15_a_report_is_written_as_the_signed_in_account_with_no_credential(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # LFS-AC15
    new = decision()
    other = decision(cause="other_cause", fingerprint="1111222233334444")
    folder = install(tmp_path, monkeypatch, [fixture_issue(other)])
    monkeypatch.setenv("FIXTURE_GH_ACCOUNT", "fixture-account")
    box = Outbox.at(tmp_path / "state")
    results = filing.file([new, other], GhCodeHost(), box, now=NOW, issue_cap=3, home=tmp_path / "home")

    ops = sorted(r["op"] for r in results if r["op"] in ("filed", "commented"))
    assert ops == ["commented", "filed"]
    assert all(str(r["url"]).startswith("https://example.test/") for r in results if r["op"] in ("filed", "commented"))
    writes = records(folder, "writes.jsonl")
    assert len(writes) == 2 and {w["author"] for w in writes} == {"fixture-account"}
    for call in records(folder, "calls.jsonl"):
        text = json.dumps(call["args"]) + call["stdin"]
        assert "token" not in text.lower() and "authorization" not in text.lower()
    assert box.entries() == []


def test_lfs_ac15_with_no_account_signed_in_the_write_is_refused_and_waits_in_the_outbox(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # LFS-AC15
    new = decision()
    other = decision(cause="other_cause", fingerprint="1111222233334444")
    install(tmp_path, monkeypatch, [fixture_issue(other)])
    monkeypatch.delenv("FIXTURE_GH_ACCOUNT", raising=False)
    box = Outbox.at(tmp_path / "state")
    results = filing.file([new, other], GhCodeHost(), box, now=NOW, issue_cap=3, home=tmp_path / "home")

    assert [r["op"] for r in results if r["op"] in ("filed", "commented")] == []
    assert sorted(r["op"] for r in results if r["op"] == "queued") == ["queued", "queued"]
    entries = box.entries()
    assert sorted(e["op"] for e in entries) == ["comment", "create"]
    create = next(e for e in entries if e["op"] == "create")
    comment = next(e for e in entries if e["op"] == "comment")
    assert create["repo"] == REPO and create["title"] and create["body"] and "labels" in create
    assert comment["repo"] == REPO and comment["number"] == 7 and comment["body"]
