"""`improve reports [--json] [--all-roots]` lists the reports of a state root, newest first, read-only (task AC 2)."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import pytest

from tempergraph.improve import reports
from tempergraph.store.layout import state_root_path

from .conftest import hash_tree
from .test_cli import cli

SENT = {"state": "sent", "kind": "new issue", "repo": "acme/notes", "cause": "slow_gate", "at": "2026-12-01T10:00:00+00:00",
        "key": "acme/notes|fp1", "number": 41, "url": "https://example.test/acme/notes/issues/41", "fingerprint": "fp1"}
WITHHELD = {"state": "withheld", "kind": "new issue", "repo": "acme/notes", "cause": "flaky_check",
            "at": "2026-12-01T11:00:00+00:00", "key": "acme/notes|fp2", "reason": "muted", "fingerprint": "fp2"}
WAITING_ENTRY = {"op": "create", "repo": "acme/other", "title": "[loop] c", "body": "body\n<!-- tempergraph:cause=big_diff -->",
                 "fingerprint": "fp3", "queued_at": "2026-12-01T09:00:00+00:00"}


def write_ledger(root: Path, rows: list[Any], raw: str = "") -> None:
    root.mkdir(parents=True, exist_ok=True)
    (root / "reports.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows) + raw, encoding="utf-8")


def write_outbox(root: Path, entries: list[dict]) -> None:
    root.mkdir(parents=True, exist_ok=True)
    (root / "filing-outbox.jsonl").write_text("".join(json.dumps(e) + "\n" for e in entries), encoding="utf-8")


def listing(repo: Path, *argv: str) -> list[dict]:
    code, doc, err = cli(repo, None, "improve", "reports", "--json", *argv)
    assert code == 0, err
    assert doc["schema_version"] == 1
    return doc["reports"]


def test_sil_ac70_lists_withheld_sent_waiting_newest_first_in_text_and_json(repo: Path) -> None:  # SIL-AC70, AC 2
    root = state_root_path(repo)
    write_ledger(root, [SENT, WITHHELD], raw="not json at all\n")  # a line that cannot be read is skipped
    write_outbox(root, [WAITING_ENTRY])
    got = listing(repo)
    assert [r["state"] for r in got] == ["withheld", "sent", "waiting"]
    withheld, sent, waiting = got
    assert withheld["reason"] == "muted" and withheld["cause"] == "flaky_check" and withheld["at"] == WITHHELD["at"]
    assert (sent["kind"], sent["repo"], sent["cause"], sent["at"]) == ("new issue", "acme/notes", "slow_gate", SENT["at"])
    assert sent["number"] == 41 and sent["url"] == SENT["url"]
    assert (waiting["kind"], waiting["repo"], waiting["cause"], waiting["at"]) == (
        "new issue", "acme/other", "big_diff", WAITING_ENTRY["queued_at"])
    code, text, err = cli(repo, None, "improve", "reports")
    assert code == 0, err
    head, *lines, foot = [x for x in str(text).splitlines() if x.strip()]
    assert head == "  ".join(reports.COLUMNS) and foot == "1 sent, 1 waiting, 1 withheld"
    assert len(lines) == 3 and "  waiting  " in lines[2]  # a new issue that waits has no number yet
    assert lines[0].startswith("withheld") and "muted" in lines[0] and "flaky_check" in lines[0]
    assert lines[1].startswith("sent") and "#41" in lines[1] and SENT["url"] in lines[1] and "slow_gate" in lines[1]
    assert lines[2].startswith("waiting") and "acme/other" in lines[2] and "big_diff" in lines[2]


def test_sil_ac70_a_create_that_waited_and_was_sent_is_listed_once(repo: Path) -> None:  # SIL-AC70, AC 2
    root = state_root_path(repo)
    waited = {**SENT, "state": "waiting", "at": "2026-12-01T09:00:00+00:00"}
    waited.pop("number"), waited.pop("url")
    write_ledger(root, [waited, SENT])  # the send took the entry out of the outbox
    got = listing(repo)
    assert [(r["state"], r["number"]) for r in got] == [("sent", 41)]


def test_sil_ac70_a_report_that_waits_again_after_its_fingerprint_was_sent_is_listed_as_waiting(
        repo: Path) -> None:  # SIL-AC70, AC 2: the outbox holds it, so the summary's `waiting` counts it too
    root = state_root_path(repo)
    again = {**SENT, "state": "waiting", "at": "2026-12-01T12:00:00+00:00"}
    again.pop("number"), again.pop("url")
    write_ledger(root, [SENT, again])
    write_outbox(root, [{"op": "create", "repo": "acme/notes", "title": "t", "body": "b", "fingerprint": "fp1",
                         "queued_at": again["at"]}])
    got = listing(repo)
    assert [(r["state"], r.get("number")) for r in got] == [("waiting", None), ("sent", 41)]
    assert len([r for r in got if r["state"] == "waiting"]) == len(reports.waiting_reports(root))


def test_sil_ac70_a_waiting_report_the_outbox_no_longer_holds_is_not_listed(repo: Path) -> None:  # SIL-AC70, AC 2
    root = state_root_path(repo)
    gone = {**SENT, "state": "waiting", "key": "acme/notes|gone", "fingerprint": "gone", "cause": "gone_cause"}
    gone.pop("number"), gone.pop("url")
    kept = {**gone, "key": "acme/other|fp3", "fingerprint": "fp3", "repo": "acme/other", "cause": "big_diff"}
    write_ledger(root, [gone, kept])
    write_outbox(root, [WAITING_ENTRY])  # the entry of `gone` was cleared; the one of `kept` is still there
    got = listing(repo)
    assert [(r["state"], r["cause"]) for r in got] == [("waiting", "big_diff")]


def test_sil_ac70_all_roots_lists_both_roots_and_without_it_the_current_root_only(
        repo: Path, tmp_path: Path) -> None:  # SIL-AC70, AC 2
    here = state_root_path(repo)
    other = tmp_path / "elsewhere" / ".tempergraph-state"
    write_ledger(here, [SENT])
    write_ledger(other, [{**WITHHELD, "at": "2026-12-02T08:00:00+00:00"}])
    home = Path(os.environ["TEMPERGRAPH_HOME"])
    home.mkdir(parents=True, exist_ok=True)
    (home / "index.json").write_text(json.dumps({"schema_version": 1, "roots": [
        {"path": str(here)}, {"path": str(other)}]}), encoding="utf-8")
    assert [r["state"] for r in listing(repo)] == ["sent"]
    assert [r["state"] for r in listing(repo, "--all-roots")] == ["withheld", "sent"]


def test_sil_ac70_an_empty_machine_prints_one_line_and_an_empty_list(repo: Path) -> None:  # SIL-AC70, AC 2
    assert listing(repo) == []
    code, text, err = cli(repo, None, "improve", "reports")
    assert code == 0, err
    assert len([x for x in str(text).splitlines() if x.strip()]) == 1


@pytest.mark.parametrize("flags", [(), ("--json",)])
def test_sil_ac71_the_listing_asks_no_code_host_and_leaves_the_state_root_unchanged(
        repo: Path, monkeypatch: pytest.MonkeyPatch, flags: tuple[str, ...]) -> None:  # SIL-AC71, AC 2
    requests: list[str] = []

    def host() -> Any:
        requests.append("host")
        raise AssertionError("improve reports asked for a code host")

    monkeypatch.setattr("tempergraph.cli.improve._host", host)
    root = state_root_path(repo)
    write_ledger(root, [SENT, WITHHELD])
    write_outbox(root, [WAITING_ENTRY])
    before = hash_tree(root)
    code, _, err = cli(repo, None, "improve", "reports", *flags)
    assert code == 0, err
    assert requests == [] and hash_tree(root) == before


def test_sil_ac70_the_listing_orders_by_the_moment_and_a_filing_writes_one_form_of_time(repo: Path) -> None:
    # SIL-AC70, AC 2: a row written with another offset, or with a fraction and `Z`, sorts by its moment
    from datetime import datetime, timedelta, timezone

    from tempergraph.improve import filing
    from tempergraph.improve.filing import Outbox, decide

    from .test_filing import friction

    root = state_root_path(repo)
    write_ledger(root, [{**SENT, "at": "2026-12-01T12:30:00+02:00", "cause": "second"},  # 10:30 UTC
                        {**SENT, "at": "2026-12-01T11:00:00.250Z", "cause": "first", "key": "acme/notes|fp9"},
                        {**SENT, "at": "not a time", "cause": "last", "key": "acme/notes|fp8"}])
    write_outbox(root, [{**WAITING_ENTRY, "queued_at": "2026-12-01T10:45:00+00:00"}])
    assert [r["cause"] for r in listing(repo)] == ["first", "big_diff", "second", "last"]
    other = repo / "other-root"
    local = datetime(2026, 12, 1, 14, 0, 0, 123456, tzinfo=timezone(timedelta(hours=3)))
    d = decide(friction(), [], "acme/notes")
    (row,) = reports.record_filing(other, [d], [{"op": "muted", "fingerprint": d.candidate.finding["fingerprint"]}],
                                   [], local)
    Outbox.at(other).add({"op": "comment", "repo": "acme/notes", "number": 3, "body": "b", "fingerprint": "x"})
    queued = filing.Outbox.at(other).entries()[0]["queued_at"]
    assert row["at"] == "2026-12-01T11:00:00+00:00" and len(queued) == len(row["at"]) and queued.endswith("+00:00")
