"""The reports of real loop exits, through `child.process` and the CLI against the memory code host: what the listing
shows for each (kind, target, issue number or `waiting`, cause, unit, thread, time) and that its numbers agree with
the exit's summary (SIL-B56, SIL-B60, LFS-B16)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.improve import reports
from tempergraph.improve.codehost import CodeHostError, MemoryCodeHost
from tempergraph.store.layout import run_dir, state_root_path

from .test_cause_bindings_run import run_one, seed
from .test_cause_prebinding import _person
from .test_cli import cli

OWN = {"own_repository": "acme/self"}


def summary(root: Path, n: int) -> dict[str, Any]:
    rows = [json.loads(x) for x in (run_dir(root, "demo", f"F-{n}") / "loop.jsonl").read_text().splitlines()]
    return [r for r in rows if r["kind"] == "loop_summary"][-1]


class RefusingCreates(MemoryCodeHost):
    def create(self, repo: str, title: str, body: str, labels: Any) -> str:
        raise CodeHostError("refused")


def test_sil_ac70_each_report_of_real_exits_is_listed_with_its_unit_and_thread_and_the_numbers_agree(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # SIL-AC70, SIL-AC66, LFS-AC16 (AC 1, AC 2)
    root = state_root_path(repo)
    host = MemoryCodeHost()
    run_one(repo, monkeypatch, host, 1, root=root, ticket=OWN)  # a new issue in another repository
    run_one(repo, monkeypatch, host, 2, root=root, ticket=OWN)  # a comment on it
    run_one(repo, monkeypatch, host, 3, root=root, causes=("big_diff",), ticket={**OWN, "issue_cap": 0})  # kept
    run_one(repo, monkeypatch, RefusingCreates(), 4, root=root, causes=("flaky_check",), ticket=OWN)  # refused
    run_one(repo, monkeypatch, host, 5, root=root, causes=("odd_exit",), ticket={**OWN, "dry_run": True})
    code, doc, err = cli(repo, None, "improve", "reports", "--json")
    assert code == 0, err
    got = {(r["state"], r["kind"], r["cause"]): r for r in doc["reports"]}
    assert set(got) == {("sent", "new issue", "slow_step"), ("sent", "comment", "slow_step"),
                        ("waiting", "new issue", "big_diff"), ("waiting", "new issue", "flaky_check"),
                        ("withheld", "new issue", "odd_exit")}
    new, com = got[("sent", "new issue", "slow_step")], got[("sent", "comment", "slow_step")]
    assert (new["repo"], new["number"], new["unit"], new["thread"]) == ("team/notes", 1, "draft", "demo/F-1")
    assert (com["number"], com["unit"], com["thread"]) == (1, "draft", "demo/F-2") and com["url"].endswith("#c1")
    kept = got[("waiting", "new issue", "big_diff")]
    assert "number" not in kept and (kept["unit"], kept["thread"]) == ("draft", "demo/F-3")
    assert got[("waiting", "new issue", "flaky_check")]["thread"] == "demo/F-4"
    held = got[("withheld", "new issue", "odd_exit")]
    assert (held["reason"], held["unit"], held["thread"]) == ("dry_run", "draft", "demo/F-5")
    assert all(r["at"].endswith("+00:00") and len(r["at"]) == 25 for r in doc["reports"])
    assert doc["counts"] == {"sent": 2, "waiting": 2, "withheld": 1}
    last = summary(root, 5)  # the newest exit's summary counts the same waiting reports
    assert last["waiting"] == doc["counts"]["waiting"] and last["withheld"] == 1
    assert "notice" in summary(root, 1) and "notice" in summary(root, 2)  # each send to another repository
    assert all("notice" not in summary(root, n) for n in (3, 4, 5))  # nothing was sent: no notice
    text = str(cli(repo, None, "improve", "reports")[1])
    line = next(x for x in text.splitlines() if "big_diff" in x)
    assert line.split("  ")[:7] == ["waiting", "new issue", "team/notes", "waiting", "big_diff", "draft", "demo/F-3"]
    assert "2 sent, 2 waiting, 1 withheld" in text

    run_one(repo, monkeypatch, host, 6, root=root, causes=("late",), ticket={**OWN, "issue_cap": 9})  # the next exit
    rows = cli(repo, None, "improve", "reports", "--json")[1]["reports"]
    sent = {r["cause"]: r for r in rows if r["state"] == "sent" and r["kind"] == "new issue"}
    assert {"big_diff", "flaky_check", "late"} <= set(sent)  # the two that waited were sent with the new one
    assert (sent["big_diff"]["unit"], sent["big_diff"]["thread"]) == ("draft", "demo/F-3")  # where it came from
    assert sent["big_diff"]["number"] and sent["big_diff"]["url"]
    assert not [r for r in rows if r["state"] == "waiting"] and summary(root, 6)["waiting"] == 0
    assert "team/notes" in summary(root, 6)["notice"]


def test_sil_ac70_a_pre_bound_comment_and_a_muted_cause_are_listed_as_what_they_are(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # SIL-AC70, LFS-AC17 (AC 1, AC 2)
    host = MemoryCodeHost()
    n = _person(host, "bug: slow", "it is slow\ntempergraph:bind=demo/slow_step", kind="bot")
    results, root = run_one(tmp_path / "bind", monkeypatch, host, ticket=OWN)
    assert [r["op"] for r in results] == ["prebound", "commented"]
    (row,) = reports.listing([root])  # the pre-bind is one report: the comment on the person's issue
    assert (row["state"], row["kind"], row["number"], row["thread"]) == ("sent", "comment", n, "demo/F-1")
    assert "team/notes" in summary(root, 1)["notice"]
    host = MemoryCodeHost()
    seed(host, [], closed_days_ago=2, reason="not_planned", people=0)
    _results, root = run_one(tmp_path / "mute", monkeypatch, host, ticket=OWN)
    (row,) = reports.listing([root])
    assert (row["state"], row["reason"], row["unit"]) == ("withheld", "muted", "draft")
    assert "notice" not in summary(root, 1) and summary(root, 1)["withheld"] == 1


def test_sil_ac70_a_send_made_before_the_ledger_existed_is_listed_from_the_threads_loop_log(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # SIL-AC70 (AC 2)
    from .conftest import hash_tree

    host = MemoryCodeHost()
    _results, root = run_one(tmp_path, monkeypatch, host, ticket=OWN)
    run_one(tmp_path, monkeypatch, host, 2, root=root, ticket=OWN)
    with_ledger = reports.listing([root])
    assert [r["kind"] for r in with_ledger] == ["comment", "new issue"]  # each send once, though the log holds it too
    (root / reports.FILE).unlink()  # a state root whose sends were made before the ledger existed
    before = hash_tree(root)
    got = reports.listing([root])
    assert [(r["state"], r["kind"], r["repo"], r["number"], r["cause"], r["unit"], r["thread"]) for r in got] == [
        ("sent", "comment", "team/notes", 1, "slow_step", "draft", "demo/F-2"),
        ("sent", "new issue", "team/notes", 1, "slow_step", "draft", "demo/F-1")]
    assert [r["url"] for r in got] == [r["url"] for r in with_ledger] and all(r["at"] for r in got)
    assert hash_tree(root) == before
    log = run_dir(root, "demo", "F-1") / "loop.jsonl"  # an older log names no repository: it is read from the link
    rows = [json.loads(x) for x in log.read_text().splitlines()]
    log.write_text("".join(json.dumps({k: v for k, v in r.items() if k != "repo"}) + "\n" for r in rows))
    assert [r["repo"] for r in reports.listing([root])] == ["team/notes", "team/notes"]
