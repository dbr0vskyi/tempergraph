"""A report that is neither sent nor kept waiting is withheld with its reason (LFS-B17, LFS-AC17)."""

from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest

from tempergraph.improve import filing, reports
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.filing import Outbox, decide

from .test_cause_bindings_run import run_one
from .test_cause_bindings_run import seed as seed_cause
from .test_filing import NOW, friction

REPO = "team/notes"


def decision(**kw: Any) -> filing.Decision:
    return decide(friction(**kw), [], REPO)


def seed(host: MemoryCodeHost, d: filing.Decision, **extra: Any) -> int:
    n = len(host.issues) + 1
    host.issues.append({"repo": REPO, "number": n, "title": "t", "body": filing.body(d), "labels": ["tempergraph-loop"],
                        "state": "open", "url": f"https://example.test/{REPO}/issues/{n}", **extra})
    return n


def withheld(root: Path) -> list[dict[str, Any]]:
    return [r for r in reports.ledger_rows(root) if r["state"] == "withheld"]


def test_a_held_exit_withholds_each_cause_once_as_autonomy_record(tmp_path: Path) -> None:  # LFS-AC17, AC 1
    a = decision(unit="a", fingerprint="aaaa000000000001")
    b = decision(unit="b", fingerprint="aaaa000000000002")  # same cause, other unit
    recorded = decide(friction(cause="retry_burst", count=1, **{"class": "infra"}), [], REPO)
    results = [{"op": "recorded", "fingerprint": x.candidate.finding["fingerprint"], "reason": "autonomy_record"}
               for x in (a, b, recorded)]
    reports.record_filing(tmp_path, [a, b, recorded], results, [], NOW, held=True, dry_run=False)
    rows = withheld(tmp_path)
    assert [(r["reason"], r["repo"], r["cause"]) for r in rows] == [("autonomy_record", REPO, "retry_burst")]


def test_a_dry_run_withholds_each_cause_once_as_dry_run(tmp_path: Path) -> None:  # LFS-AC17
    a = decision(unit="a", fingerprint="aaaa000000000001")
    b = decision(unit="b", fingerprint="aaaa000000000002")
    host = MemoryCodeHost(clock=lambda: NOW)
    drafts = filing.Drafts(tmp_path / "run", "stem")
    results = filing.file([a, b], host, Outbox.at(tmp_path / "s"), dry_run=True, now=NOW, drafts=drafts)
    assert [r["op"] for r in results] == ["would_file", "would_file"]
    reports.record_filing(tmp_path / "s", [a, b], results, [], NOW, held=False, dry_run=True)
    assert [r["reason"] for r in withheld(tmp_path / "s")] == ["dry_run"]


def test_a_cause_a_closed_issue_mutes_is_withheld_as_muted_in_a_filing_and_a_dry_run(tmp_path: Path) -> None:
    # LFS-AC17
    d = decision()
    host = MemoryCodeHost(clock=lambda: NOW)
    n = seed(host, d)
    host.close(REPO, n, "not_planned", (NOW - timedelta(days=1)).isoformat())
    results = filing.file([d], host, Outbox.at(tmp_path / "f"), now=NOW, home=tmp_path / "home")
    assert [r["op"] for r in results] == ["muted"]
    reports.record_filing(tmp_path / "f", [d], results, [], NOW, held=False, dry_run=False)
    assert [r["reason"] for r in withheld(tmp_path / "f")] == ["muted"]

    other = decision(cause="other_cause", fingerprint="9999888877776666")
    drafts = filing.Drafts(tmp_path / "run", "stem")
    dry = filing.file([d, other], host, Outbox.at(tmp_path / "d"), dry_run=True, now=NOW, drafts=drafts)
    assert [("draft" in r or "draft_failed" in r) for r in dry] == [False, True]
    reports.record_filing(tmp_path / "d", [d, other], dry, [], NOW, held=False, dry_run=True)
    got = {r["cause"]: r["reason"] for r in withheld(tmp_path / "d")}
    assert got == {"retry_burst": "muted", "other_cause": "dry_run"}


def test_a_dry_run_exit_whose_only_cause_is_muted_is_withheld_as_muted(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # LFS-AC17
    host = MemoryCodeHost()
    seed_cause(host, [], closed_days_ago=1, reason="not_planned")
    results, root = run_one(tmp_path, monkeypatch, host, ticket={"dry_run": True})
    assert [r["op"] for r in results] == ["would_file"] and "draft" not in results[0]  # no draft: a muted cause
    assert [(r["reason"], r["cause"]) for r in withheld(root)] == [("muted", "slow_step")]


def test_no_filing_writes_comment_capped_and_an_old_row_with_it_is_still_listed(tmp_path: Path) -> None:  # LFS-AC17
    d = decision()
    host = MemoryCodeHost(clock=lambda: NOW)
    n = seed(host, d)
    ops = [filing.file([d], host, Outbox.at(tmp_path), now=NOW, home=tmp_path / "home")[0]["op"] for _ in range(3)]
    assert ops == ["commented", "comment_edited", "comment_edited"]
    reports.record_filing(tmp_path, [d], [{"op": "comment_capped", "repo": REPO, "number": n,
                                           "fingerprint": d.candidate.finding["fingerprint"]}], [], NOW,
                          held=False, dry_run=False)
    assert withheld(tmp_path) == []  # no new row gets the reason
    old = {"state": "withheld", "kind": "comment", "repo": REPO, "cause": "retry_burst", "at": NOW.isoformat(),
           "key": f"{REPO}|old", "reason": "comment_capped", "number": n}
    with open(tmp_path / "reports.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps(old) + "\n")
    assert [(r["reason"], r["number"]) for r in withheld(tmp_path)] == [("comment_capped", n)]


def test_a_waiting_entry_past_the_age_bound_is_withheld_as_expired(tmp_path: Path) -> None:  # LFS-AC17
    d = decision()
    box = Outbox.at(tmp_path)
    box.add({"op": "create", "repo": REPO, "title": "t", "body": filing.body(d), "labels": [],
             "fingerprint": str(d.candidate.finding["fingerprint"]),
             "queued_at": (NOW - timedelta(days=400)).isoformat()})
    before = box.entries()
    results = filing.file([], MemoryCodeHost(clock=lambda: NOW), box, now=NOW, home=tmp_path / "home")
    assert [r["op"] for r in results] == ["outbox_dropped"]
    reports.record_filing(tmp_path, [], results, before, NOW, held=False, dry_run=False)
    rows = withheld(tmp_path)
    assert [(r["reason"], r["kind"], r["repo"]) for r in rows] == [("expired", "new issue", REPO)]


def test_a_create_kept_for_the_cap_is_waiting_and_a_below_count_finding_leaves_no_row(tmp_path: Path) -> None:
    # LFS-AC17
    d = decision()
    low = decide(friction(cause="retry_passed_unchanged:blocked", fingerprint="7777000011112222"), [], REPO)  # FFD-B7: by count
    assert low.action == "record"
    host = MemoryCodeHost(clock=lambda: NOW)
    box = Outbox.at(tmp_path)
    results = filing.file([d, low], host, box, now=NOW, issue_cap=0, home=tmp_path / "home")
    assert sorted(r["op"] for r in results) == ["capped", "recorded"]
    reports.record_filing(tmp_path, [d, low], results, [], NOW, held=False, dry_run=False)
    rows = reports.ledger_rows(tmp_path)
    assert [r["state"] for r in rows] == ["waiting"] and not withheld(tmp_path)


def test_a_dry_run_reads_muted_from_the_recorded_reason_and_not_from_a_missing_draft(tmp_path: Path) -> None:
    # LFS-AC17: a dry run that keeps no draft leaves every `would_file` without one; only the muted cause is `muted`
    d = decision()
    host = MemoryCodeHost(clock=lambda: NOW)
    n = seed(host, d)
    host.close(REPO, n, "not_planned", (NOW - timedelta(days=1)).isoformat())
    other = decision(cause="other_cause", fingerprint="9999888877776666")
    dry = filing.file([d, other], host, Outbox.at(tmp_path), dry_run=True, now=NOW)  # no drafts are kept
    assert [r.get("muted") for r in dry] == [True, None] and not any("draft" in r for r in dry)
    reports.record_filing(tmp_path, [d, other], dry, [], NOW, held=False, dry_run=True)
    assert {r["cause"]: r["reason"] for r in withheld(tmp_path)} == {"retry_burst": "muted", "other_cause": "dry_run"}
    bare = [{k: v for k, v in r.items() if k != "muted"} for r in dry]  # a `would_file` with no draft and no reason
    reports.record_filing(tmp_path / "bare", [d, other], bare, [], NOW, held=False, dry_run=True)
    assert {r["reason"] for r in withheld(tmp_path / "bare")} == {"dry_run"}


def test_an_undeclared_field_report_is_withheld_once_in_a_filing_and_a_dry_run(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # LFS-AC17
    from tempergraph.improve import report_fields

    assert reports.REASONS[-1] == "undeclared_field"
    monkeypatch.delitem(report_fields.FIELDS, ("summary", "lens"))
    a = decision(unit="a", fingerprint="aaaa000000000001")
    b = decision(unit="b", fingerprint="aaaa000000000002")  # one cause, two units: one report
    host = MemoryCodeHost(clock=lambda: NOW)
    results = filing.file([a, b], host, Outbox.at(tmp_path / "f"), now=NOW, home=tmp_path / "home")
    assert [r["op"] for r in results] == ["undeclared_field"]
    reports.record_filing(tmp_path / "f", [a, b], results, [], NOW, held=False, dry_run=False)
    rows = withheld(tmp_path / "f")
    assert [(r["reason"], r["kind"], r["repo"], r["cause"]) for r in rows] == \
        [("undeclared_field", "new issue", REPO, "retry_burst")]
    assert [r["state"] for r in reports.ledger_rows(tmp_path / "f")] == ["withheld"]

    drafts = filing.Drafts(tmp_path / "run", "stem")
    dry = filing.file([a, b], host, Outbox.at(tmp_path / "d"), dry_run=True, now=NOW, drafts=drafts)
    assert [r["op"] for r in dry] == ["undeclared_field"]
    reports.record_filing(tmp_path / "d", [a, b], dry, [], NOW, held=False, dry_run=True)
    assert [r["reason"] for r in withheld(tmp_path / "d")] == ["undeclared_field"]
    assert not any(r["reason"] == "dry_run" for r in reports.ledger_rows(tmp_path / "d"))


def test_refused_value_and_undeclared_field_are_two_withheld_rows_of_one_cause(tmp_path: Path) -> None:  # LFS-AC19
    a = decision(unit="a", fingerprint="aaaa000000000001")
    b = decision(unit="b", fingerprint="aaaa000000000002")  # one cause and repository
    fp = lambda d: d.candidate.finding["fingerprint"]  # noqa: E731
    mixed = [{"op": "refused_value", "fingerprint": fp(a)}, {"op": "undeclared_field", "fingerprint": fp(b)}]
    reports.record_filing(tmp_path / "m", [a, b], mixed, [], NOW, held=False, dry_run=False)
    assert sorted(r["reason"] for r in withheld(tmp_path / "m")) == ["refused_value", "undeclared_field"]
    same = [{"op": "refused_value", "fingerprint": fp(a)}, {"op": "refused_value", "fingerprint": fp(b)}]
    reports.record_filing(tmp_path / "s", [a, b], same, [], NOW, held=False, dry_run=False)
    assert [r["reason"] for r in withheld(tmp_path / "s")] == ["refused_value"]


def test_a_report_with_a_refused_value_is_withheld_once_in_a_filing_and_a_dry_run(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # LFS-AC17
    assert "refused_value" in reports.REASONS and reports.REASONS[-1] == "undeclared_field"
    real = filing.body

    def refusing(*args: Any, collector: Any = None, **kw: Any) -> str:
        out = real(*args, collector=collector, **kw)
        if collector is not None:
            collector.emit("run log", "record_kind", "two words")
        return out

    monkeypatch.setattr(filing, "body", refusing)
    a = decision(unit="a", fingerprint="aaaa000000000001")
    b = decision(unit="b", fingerprint="aaaa000000000002")  # one cause, two units: one report
    host = MemoryCodeHost(clock=lambda: NOW)
    results = filing.file([a, b], host, Outbox.at(tmp_path / "f"), now=NOW, home=tmp_path / "home")
    assert [r["op"] for r in results] == ["refused_value"]
    reports.record_filing(tmp_path / "f", [a, b], results, [], NOW, held=False, dry_run=False)
    assert [(r["reason"], r["kind"], r["repo"], r["cause"]) for r in withheld(tmp_path / "f")] == \
        [("refused_value", "new issue", REPO, "retry_burst")]
    assert [r["state"] for r in reports.ledger_rows(tmp_path / "f")] == ["withheld"]

    drafts = filing.Drafts(tmp_path / "run", "stem")
    dry = filing.file([a, b], host, Outbox.at(tmp_path / "d"), dry_run=True, now=NOW, drafts=drafts)
    assert [r["op"] for r in dry] == ["refused_value"]
    reports.record_filing(tmp_path / "d", [a, b], dry, [], NOW, held=False, dry_run=True)
    assert [r["reason"] for r in withheld(tmp_path / "d")] == ["refused_value"]
    assert not any(r["reason"] == "dry_run" for r in reports.ledger_rows(tmp_path / "d"))
