"""A dry run keeps a draft of each write a filing would send (LFS-AC8 to LFS-AC10, LFS-AC12, LFS-AC13, PBD-AC8)."""

from __future__ import annotations

import json
import os
import stat
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from tempergraph.improve import filing, prebinding
from tempergraph.improve.codehost import LOOP_LABEL, MemoryCodeHost
from tempergraph.improve.filing import Outbox, decide

from .test_filing import friction
from .test_loop_issue_cap import causes

REPO = "team/notes"
NOW = datetime(2026, 11, 24, 12, 0, tzinfo=UTC)


@dataclass
class Recorder(MemoryCodeHost):
    writes: list[str] = field(default_factory=list)
    sent: list[dict[str, Any]] = field(default_factory=list)  # what a write carried, for the comparison with a draft

    def create(self, repo: str, title: str, body: str, labels: list[str]) -> str:
        self.writes.append("create")
        self.sent.append({"op": "create", "repo": repo, "title": title, "labels": labels, "body": body})
        return super().create(repo, title, body, labels)

    def comment(self, repo: str, number: int, body: str) -> str:
        self.writes.append("comment")
        self.sent.append({"op": "comment", "repo": repo, "number": number, "body": body})
        return super().comment(repo, number, body)

    def reopen(self, repo: str, number: int) -> None:
        self.writes.append("reopen")
        super().reopen(repo, number)


def dry(ds: list[Any], host: MemoryCodeHost, tmp_path: Path, cap: int = 10, stem: str = "t1",
        keeper: bool = True, comments_today: dict[tuple[str, int], int] | None = None) -> list[dict[str, Any]]:
    drafts = filing.Drafts(tmp_path / "run", stem) if keeper else None
    return filing.file(ds, host, Outbox.at(tmp_path / "box"), dry_run=True, issue_cap=cap, now=NOW, drafts=drafts,
                       comments_today=comments_today)


def real(ds: list[Any], host: MemoryCodeHost, tmp_path: Path, cap: int = 10) -> list[dict[str, Any]]:
    return filing.file(ds, host, Outbox.at(tmp_path / "realbox"), issue_cap=cap, now=NOW, home=tmp_path / "home")


def draft_of(tmp_path: Path, rec: dict[str, Any]) -> dict[str, Any]:
    return json.loads((tmp_path / "run" / rec["draft"]).read_text(encoding="utf-8"))


def seeded(ds: list[Any]) -> Recorder:
    host = Recorder(clock=lambda: NOW)
    host.create(REPO, "old", filing.body([ds[0]], None, []), [LOOP_LABEL])
    host.writes.clear()
    host.sent.clear()
    return host


def prebind_host() -> Recorder:
    host = Recorder(clock=lambda: NOW)
    host.create(REPO, "slow_step", "x\ntempergraph:bind=demo/slow_step", ["bug"])
    host.add_comment(REPO, 1, "hello", "person", "2026-01-01T00:00:00Z")
    host.writes.clear()
    host.sent.clear()
    return host


def duplicate_host(ds: list[Any], closed_days_ago: float = 10) -> Recorder:
    """A person's issue 1, the cause's loop issue 2 closed as a duplicate of it (BND-B1): a filing comments on 1."""
    host = Recorder(clock=lambda: NOW)
    host.create(REPO, "a person's issue", "b", ["bug"])
    host.create(REPO, "old", filing.body([ds[0]], None, []), [LOOP_LABEL])
    host.add_comment(REPO, 2, "duplicate of #1", "person", (NOW - timedelta(days=20)).isoformat())
    host.close(REPO, 2, "duplicate", (NOW - timedelta(days=closed_days_ago)).isoformat())
    host.writes.clear()
    host.sent.clear()
    return host


def what_a_filing_sends(ds: list[Any], host: Recorder, tmp_path: Path,
                        comments_today: dict[tuple[str, int], int] | None = None
                        ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """The records and the writes of the real filing of `ds` against `host` (a second host in the state the dry
    run read), on the same inputs."""
    res = filing.file(ds, host, Outbox.at(tmp_path / "realbox"), issue_cap=10, now=NOW, home=tmp_path / "home",
                      comments_today=comments_today)
    return res, host.sent


def drafts_of(tmp_path: Path, res: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The distinct drafts the records of a dry run name, in order."""
    paths = list(dict.fromkeys(r["draft"] for r in res if "draft" in r))
    return [json.loads((tmp_path / "run" / p).read_text(encoding="utf-8")) for p in paths]


def same_as_a_filing(ds: list[Any], make: Any, tmp_path: Path,
                     comments_today: dict[tuple[str, int], int] | None = None
                     ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """LFS-B9: the drafts of a dry run are, in order and byte for byte, the writes a filing of the same findings
    sends to a host in the same state. Returns the records of the dry run and of the filing."""
    res = dry(ds, make(), tmp_path, comments_today=comments_today)
    real_res, sent = what_a_filing_sends(ds, make(), tmp_path, comments_today)
    assert drafts_of(tmp_path, res) == sent
    return res, [r for r in real_res if r["op"] != "bound"]  # a dry run learns no binding, so it records none


def test_lfs_ac8_a_new_issue_group_leaves_would_file_records_and_a_create_draft(tmp_path: Path) -> None:  # LFS-AC8
    host = Recorder(clock=lambda: NOW)
    ds = causes(2)
    res = dry(ds, host, tmp_path)
    assert [r["op"] for r in res] == ["would_file", "would_file"]
    d = draft_of(tmp_path, res[0])
    assert d["op"] == "create" and d["repo"] == REPO
    assert d["title"] == filing.title(ds[0].candidate.finding)
    assert d["labels"] and d["body"]
    assert not host.writes and not host.issues


def test_lfs_ac8_a_matched_group_leaves_would_comment_records_and_a_comment_draft(tmp_path: Path) -> None:  # LFS-AC8
    two_units = [decide(friction(cause="same", fingerprint=f"{i:016x}", unit=f"u{i}"), [], REPO) for i in range(2)]
    host = seeded(two_units)
    res = dry(two_units, host, tmp_path)
    assert [r["op"] for r in res] == ["would_comment", "would_comment"]
    for r, d in zip(res, two_units, strict=True):
        assert r["repo"] == REPO and r["number"] == 1 and r["reason"] == d.reason
        assert r["fingerprint"] == str(d.candidate.finding["fingerprint"]) and "title" not in r
    assert res[0]["draft"] == res[1]["draft"]
    c = draft_of(tmp_path, res[0])
    assert c["op"] == "comment" and c["repo"] == REPO and c["number"] == 1
    assert c["body"] == filing.comment_body(two_units)
    assert not host.writes


def test_pbd_ac8_a_pre_bind_leaves_would_bind_and_a_draft_of_its_comment(tmp_path: Path) -> None:  # PBD-AC8
    host = prebind_host()
    ds = [decide(friction(cause="slow_step", fingerprint="0" * 16), [], REPO)]
    res = dry(ds, host, tmp_path)
    assert [r["op"] for r in res] == ["would_bind"] and res[0]["number"] == 1
    c = draft_of(tmp_path, res[0])
    assert c["op"] == "comment" and c["number"] == 1 and c["repo"] == REPO
    line, sentence, rest = c["body"].split("\n", 2)
    assert line == filing.first_line() and sentence == prebinding.opening_sentence("demo", "slow_step", ["draft"])
    assert c["body"] == "\n".join([line, sentence, filing.comment_body(ds).split("\n", 1)[1]])
    assert not host.writes


def test_lfs_ac9_the_create_draft_begins_with_the_line_and_holds_the_machine_label(tmp_path: Path) -> None:
    # LFS-AC9, LIT-B1
    res = dry(causes(1), Recorder(clock=lambda: NOW), tmp_path)
    d = draft_of(tmp_path, res[0])
    assert d["body"].splitlines()[0] == "Filed by tempergraph's improvement loop, sent with no confirmation."
    assert "machine-filed" in d["labels"]


def test_lfs_ac9_the_create_draft_equals_what_a_filing_sends(tmp_path: Path) -> None:  # LFS-AC9
    ds = causes(2)
    old = Recorder(clock=lambda: NOW)
    old.create(REPO, "old", "b", [LOOP_LABEL])
    old.close(REPO, 1, "completed", (NOW - timedelta(days=2)).isoformat())
    old.issues[0]["body"] = filing.body([ds[0]], None, [])
    ds_dry = dry(ds, old, tmp_path)
    sent = Recorder(clock=lambda: NOW)
    sent.create(REPO, "old", old.issues[0]["body"], [LOOP_LABEL])
    sent.close(REPO, 1, "completed", (NOW - timedelta(days=2)).isoformat())
    real(ds, sent, tmp_path)
    created = [i for i in sent.issues if i["number"] > 1]
    assert len(created) == 2
    for r, i in zip(ds_dry, created, strict=True):
        d = draft_of(tmp_path, r)
        assert (d["repo"], d["title"], d["labels"], d["body"]) == (i["repo"], i["title"], i["labels"], i["body"])
    assert created[0]["body"] == filing.body([ds[0]], 1, [])  # the regression link of the closed completed issue


def test_lfs_ac10_the_comment_drafts_equal_what_a_filing_sends(tmp_path: Path) -> None:  # LFS-AC10
    matched = [decide(friction(cause="same", fingerprint="a" * 16), [], REPO)]
    bound = [decide(friction(cause="slow_step", fingerprint="0" * 16), [], REPO)]
    for ds, make in ((matched, lambda: seeded(matched)), (bound, prebind_host)):
        res = dry(ds, make(), tmp_path)
        d = draft_of(tmp_path, res[0])
        host = make()
        real(ds, host, tmp_path)
        assert [c["body"] for c in host.comments] == [d["body"]]
        assert (host.comments[0]["repo"], host.comments[0]["number"]) == (d["repo"], d["number"])


def test_lfs_ac9_a_capped_create_and_a_noted_would_file_have_drafts(tmp_path: Path) -> None:  # LFS-AC9
    res = dry(causes(3), Recorder(clock=lambda: NOW), tmp_path, cap=1)
    assert [r.get("capped") for r in res] == [None, True, True]
    assert all(draft_of(tmp_path, r)["op"] == "create" for r in res)
    res = dry(causes(2), Recorder(clock=lambda: NOW, fail_closed=2), tmp_path, stem="t2")
    assert all("count_unreadable" in r["note"] and draft_of(tmp_path, r)["op"] == "create" for r in res)
    res = dry(causes(2), Recorder(clock=lambda: NOW, fail_search=2), tmp_path, stem="t3")
    assert all(draft_of(tmp_path, r)["op"] == "create" for r in res)
    res = dry(causes(1), Recorder(clock=lambda: NOW, fail_open_issues=2), tmp_path, stem="t4")
    assert "prebind_search_failed" in res[0]["note"] and draft_of(tmp_path, res[0])["op"] == "create"


def test_lfs_ac9_a_cause_a_filing_would_mute_has_no_draft(tmp_path: Path) -> None:  # LFS-AC9
    ds = causes(2)
    host = Recorder(clock=lambda: NOW)
    host.create(REPO, "old", filing.body([ds[0]], None, []), [LOOP_LABEL])
    host.close(REPO, 1, "not_planned", (NOW - timedelta(days=1)).isoformat())
    res = dry(ds, host, tmp_path)
    assert "draft" not in res[0] and "draft" in res[1]
    assert sorted(p.name for p in (tmp_path / "run" / "loop" / "drafts").iterdir()) == ["t1-1.json"]


def test_lfs_ac9_a_muted_cause_with_one_candidate_issue_is_not_pre_bound_and_has_no_draft(
        tmp_path: Path) -> None:  # LFS-AC9, PBD-AC8
    ds = [decide(friction(cause="slow_step", fingerprint="0" * 16), [], REPO)]

    def muted_host() -> Recorder:
        host = prebind_host()
        host.create(REPO, "old", filing.body(ds, None, []), [LOOP_LABEL])
        host.close(REPO, 2, "not_planned", (NOW - timedelta(days=1)).isoformat())
        host.writes.clear()
        return host

    res = dry(ds, muted_host(), tmp_path)
    assert [r["op"] for r in res] == ["would_file"] and "draft" not in res[0]
    assert not (tmp_path / "run" / "loop" / "drafts").exists()
    sent = muted_host()
    real(ds, sent, tmp_path)
    assert not sent.comments and len(sent.issues) == 2  # a filing mutes the cause: no comment, no create


def test_lfs_ac12_a_draft_is_an_owner_only_file_in_owner_only_folders(tmp_path: Path) -> None:  # LFS-AC12
    host = Recorder(clock=lambda: NOW)
    res = dry(causes(1), host, tmp_path)
    assert res[0]["draft"] == "loop/drafts/t1-1.json"
    path = tmp_path / "run" / res[0]["draft"]
    if os.name == "posix":
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
        for folder in (tmp_path / "run", tmp_path / "run" / "loop", path.parent):
            assert stat.S_IMODE(folder.stat().st_mode) == 0o700
    assert list(draft_of(tmp_path, res[0])) == ["op", "repo", "title", "labels", "body"]
    assert not host.writes


def test_lfs_ac12_findings_of_one_cause_name_the_same_file(tmp_path: Path) -> None:  # LFS-AC12
    ds = [decide(friction(cause="same", fingerprint=f"{i:016x}", unit=f"u{i}"), [], REPO) for i in range(3)]
    res = dry(ds, Recorder(clock=lambda: NOW), tmp_path)
    assert len({r["draft"] for r in res}) == 1 and len(list((tmp_path / "run" / "loop" / "drafts").iterdir())) == 1


def test_lfs_ac13_a_later_exit_leaves_earlier_drafts_as_they_were(tmp_path: Path) -> None:  # LFS-AC13
    first = dry(causes(1), Recorder(clock=lambda: NOW), tmp_path)
    path = tmp_path / "run" / first[0]["draft"]
    before = path.read_bytes()
    second = dry(causes(2), Recorder(clock=lambda: NOW), tmp_path)
    assert first[0]["draft"] == "loop/drafts/t1-1.json"
    assert [r["draft"] for r in second] == ["loop/drafts/t1-2.json", "loop/drafts/t1-3.json"]
    assert path.read_bytes() == before


def test_lfs_ac12_with_no_keeper_nothing_is_written_and_no_record_holds_draft(tmp_path: Path) -> None:  # LFS-AC12
    res = dry(causes(2), Recorder(clock=lambda: NOW), tmp_path, keeper=False)
    assert all("draft" not in r for r in res) and not (tmp_path / "run").exists()


def test_lfs_ac13_an_unwritable_draft_leaves_no_draft_and_stops_no_later_group(tmp_path: Path) -> None:  # LFS-AC13
    (tmp_path / "run").write_text("a file where the run folder should be", encoding="utf-8")
    res = dry(causes(2), Recorder(clock=lambda: NOW), tmp_path)
    assert [r["op"] for r in res] == ["would_file", "would_file"]  # SIL-B1: the records stay, with no `draft`
    assert all("draft" not in r and r["draft_failed"] is True for r in res)  # LFS-AC11: and each says so
    ds = [decide(friction(cause="same", fingerprint="a" * 16), [], REPO)]
    assert [(r["op"], r.get("draft_failed")) for r in dry(ds, seeded(ds), tmp_path)] == [("would_comment", True)]
    one = [decide(friction(cause="slow_step", fingerprint="0" * 16), [], REPO)]
    assert [(r["op"], r.get("draft_failed")) for r in dry(one, prebind_host(), tmp_path)] == [("would_bind", True)]


def test_lfs_ac11_a_record_with_a_draft_or_with_no_write_to_draft_says_no_failure(tmp_path: Path) -> None:  # LFS-AC11
    ds = causes(2)
    host = Recorder(clock=lambda: NOW)
    host.create(REPO, "old", filing.body([ds[0]], None, []), [LOOP_LABEL])
    host.close(REPO, 1, "not_planned", (NOW - timedelta(days=1)).isoformat())
    muted, drafted = dry(ds, host, tmp_path)
    assert "draft" not in muted and "draft" in drafted and "draft_failed" not in muted and "draft_failed" not in drafted
    assert all("draft_failed" not in r for r in dry(causes(1), Recorder(clock=lambda: NOW), tmp_path, keeper=False))


def test_lfs_ac14_a_dry_run_leaves_the_outbox_and_does_not_count_what_waits_there(tmp_path: Path) -> None:  # LFS-AC14
    first, second = causes(2)
    box = Outbox.at(tmp_path / "box")
    filing.file([first], Recorder(clock=lambda: NOW), box, issue_cap=0, now=NOW, home=tmp_path / "home")
    waiting = box.entries()
    assert [e["op"] for e in waiting] == ["create"]  # the first cause's create waits, kept by a cap of 0
    res = dry([second], Recorder(clock=lambda: NOW), tmp_path, cap=1)
    assert box.entries() == waiting  # the dry run neither takes nor sends what waits
    assert [(r["op"], r.get("capped")) for r in res] == [("would_file", None)]
    host = Recorder(clock=lambda: NOW)
    real_res = filing.file([second], host, box, issue_cap=1, now=NOW, home=tmp_path / "home")
    # a filing sends the waiting create first, so the day's count is at the cap and the new create is kept
    assert [s["title"] for s in host.sent] == [waiting[0]["title"]]
    assert [r["op"] for r in real_res if r["op"] == "capped"] == ["capped"] and len(host.sent) == 1


def test_lfs_ac12_a_missing_run_folder_is_made_with_owner_only_folders(tmp_path: Path) -> None:  # LFS-AC12
    run = tmp_path / "state" / "runs" / "wf" / "t1"
    drafts = filing.Drafts(run, "t1")
    res = filing.file(causes(1), Recorder(clock=lambda: NOW), Outbox.at(tmp_path / "box"), dry_run=True, now=NOW,
                      drafts=drafts)
    assert res[0]["draft"] == "loop/drafts/t1-1.json" and (run / res[0]["draft"]).is_file()
    if os.name == "posix":
        for made in (tmp_path / "state", tmp_path / "state" / "runs", run, run / "loop", run / "loop" / "drafts"):
            assert stat.S_IMODE(made.stat().st_mode) == 0o700, made


def test_lfs_ac13_a_draft_never_replaces_a_file_that_appeared_after_the_check(tmp_path: Path) -> None:  # LFS-AC13
    keeper = filing.Drafts(tmp_path / "run", "t1")
    first = keeper.keep({"op": "comment", "repo": REPO, "number": 1, "body": "first"})
    path = tmp_path / "run" / str(first)
    before = path.read_bytes()
    # the file of another writer holds the first name: the exclusive create fails there and takes the next name
    second = filing.Drafts(tmp_path / "run", "t1").keep({"op": "comment", "repo": REPO, "number": 2, "body": "second"})
    assert first == "loop/drafts/t1-1.json" and second == "loop/drafts/t1-2.json" and path.read_bytes() == before
    if os.name == "posix":
        assert stat.S_IMODE((tmp_path / "run" / str(second)).stat().st_mode) == 0o600


def test_lfs_ac9_a_matched_cause_over_the_comment_bound_sends_nothing_and_has_no_draft(
        tmp_path: Path) -> None:  # LFS-AC14, LFS-AC9, LFS-AC8
    ds = [decide(friction(cause="same", fingerprint="a" * 16), [], REPO)]
    today = {(REPO, 1): 9}
    res, real_res = same_as_a_filing(ds, lambda: seeded(ds), tmp_path, today)
    assert [r["op"] for r in real_res] == ["comment_capped"]
    assert res == real_res  # the record a filing writes, the same number, repository and fingerprint
    assert not (tmp_path / "run" / "loop" / "drafts").exists()


def test_lfs_ac9_a_second_cause_for_the_same_issue_is_over_the_days_bound_as_in_a_filing(
        tmp_path: Path) -> None:  # LFS-AC14, LFS-AC9
    a = decide(friction(cause="same", fingerprint="a" * 16), [], REPO)
    b = decide(friction(cause="other", fingerprint="b" * 16), [], REPO)

    def make() -> Recorder:
        host = Recorder(clock=lambda: NOW)
        host.create(REPO, "old", filing.body([a], None, []) + "\n" + filing._cause_line(
            filing.cause_key(b.candidate.finding)), [LOOP_LABEL])
        host.writes.clear()
        host.sent.clear()
        return host

    res, real_res = same_as_a_filing([a, b], make, tmp_path)
    assert [r["op"] for r in real_res] == ["commented", "comment_capped"]
    assert [r["op"] for r in res] == ["would_comment", "comment_capped"] and "draft" not in res[1]


def test_lfs_ac10_a_cause_closed_as_a_duplicate_has_the_comment_on_its_target_as_draft(
        tmp_path: Path) -> None:  # LFS-AC14, LFS-AC10
    ds = [decide(friction(cause="same", fingerprint="a" * 16), [], REPO)]
    res, real_res = same_as_a_filing(ds, lambda: duplicate_host(ds), tmp_path)
    assert [r["op"] for r in real_res] == ["commented"] and real_res[0]["number"] == 1
    assert [r["op"] for r in res] == ["would_comment"] and res[0]["number"] == 1
    (draft,) = drafts_of(tmp_path, res)
    assert draft["number"] == 1 and "#2" in draft["body"]  # the opening sentence of a comment on a target (BND-B4)
    assert not list((tmp_path / "box").rglob("filing-bindings.json"))  # the dry run learned nothing for later
    assert list((tmp_path / "realbox").rglob("filing-bindings.json"))  # a filing does


def test_lfs_ac10_a_duplicate_close_over_the_comment_bound_sends_nothing(tmp_path: Path) -> None:  # LFS-AC14, LFS-AC10, LFS-AC9
    ds = [decide(friction(cause="same", fingerprint="a" * 16), [], REPO)]
    res, real_res = same_as_a_filing(ds, lambda: duplicate_host(ds), tmp_path, {(REPO, 1): 9})
    assert [r["op"] for r in real_res] == ["comment_capped"] and res == real_res


def test_lfs_ac10_a_binding_that_cannot_be_read_leaves_the_record_a_filing_writes(tmp_path: Path) -> None:  # LFS-AC14, LFS-AC10
    ds = [decide(friction(cause="same", fingerprint="a" * 16), [], REPO)]

    def make() -> Recorder:
        host = duplicate_host(ds)
        host.fail_comments = 2
        return host

    res, real_res = same_as_a_filing(ds, make, tmp_path)
    assert [r["op"] for r in real_res] == ["binding_unreadable"] and res == real_res
    assert not (tmp_path / "run" / "loop" / "drafts").exists()


def test_lfs_ac9_a_cause_a_filing_mutes_through_its_closed_duplicate_target_has_no_draft(
        tmp_path: Path) -> None:  # LFS-AC14, LFS-AC9
    ds = [decide(friction(cause="same", fingerprint="a" * 16), [], REPO)]

    def make() -> Recorder:
        host = duplicate_host(ds)
        host.close(REPO, 1, "not_planned", (NOW - timedelta(days=3)).isoformat())  # the target is closed, not planned
        host.sent.clear()
        return host

    res, real_res = same_as_a_filing(ds, make, tmp_path)
    assert [r["op"] for r in real_res] == ["muted"] and [r["op"] for r in res] == ["would_file"]
    assert "draft" not in res[0] and not (tmp_path / "run" / "loop" / "drafts").exists()
