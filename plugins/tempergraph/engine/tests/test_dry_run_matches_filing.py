"""A dry run records exactly what a filing publishes (LFS-AC9, LFS-AC10, LFS-AC14, ICAP-AC11), through
`child.process`: the loop child runs the same findings twice, once dry and once filing, each against a memory code
host in the same state, and the dry run's records and draft file are compared with the write the filing sent (or
kept in the outbox), member by member and byte for byte."""

from __future__ import annotations

import json
import shutil
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest

from tempergraph.improve import filing, record, running_comment
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.store.layout import run_dir

from . import test_cause_bindings_run as bnd
from .test_cause_bindings_run import CANARY, DAY, REPO, rows_of, run_one, seed
from .test_cause_prebinding import _person
from .test_loop_child import friction_ticket

CAUSE = "slow_step"


@dataclass
class Sent(MemoryCodeHost):
    """A memory code host that keeps what each write carried."""

    sent: list[dict[str, Any]] = field(default_factory=list)

    def create(self, repo: str, title: str, body: str, labels: list[str]) -> str:
        self.sent.append({"op": "create", "repo": repo, "title": title, "labels": list(labels), "body": body})
        return super().create(repo, title, body, labels)

    def comment(self, repo: str, number: int, body: str) -> str:
        self.sent.append({"op": "comment", "repo": repo, "number": number, "body": body})
        return super().comment(repo, number, body)

    def reopen(self, repo: str, number: int) -> None:
        self.sent.append({"op": "reopen", "repo": repo, "number": number})
        super().reopen(repo, number)


def _new(host: Sent, root: Path) -> None:
    """No issue holds the cause: a filing opens one."""


def _open_loop_issue(host: Sent, root: Path) -> None:
    seed(host, [], closed_days_ago=None, people=0)


def _person_issue(host: Sent, root: Path) -> None:
    _person(host, f"bug: {CAUSE}", f"it is slow\ntempergraph:bind=demo/{CAUSE}")  # the one open issue that holds the bind line (PBD-B4)


def _token_issue(host: Sent, root: Path) -> None:
    """A person's open issue shares a field (the failed criterion) with the cause, and holds a canary and a mention
    in its text (PBD-B7)."""
    _person(host, f"bug: {CAUSE} {CANARY}", f"it is slow, c-fixture fails, ask @someone {CANARY}")


def _two_token_issues(host: Sent, root: Path) -> None:
    _token_issue(host, root)
    _person(host, f"{CAUSE} again {CANARY}", f"c-fixture @someone {CANARY}")


def _running_comment(host: Sent, root: Path) -> None:
    """The open loop issue holds the loop's running comment, recorded in the state root: a filing edits it."""
    n = seed(host, [], closed_days_ago=None, people=0)
    host.add_comment(REPO, n, "Sightings: 1", "other", DAY.isoformat())
    path = root / "improve" / "seen-again-comments.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({REPO: {str(n): {"number": n, "comment_id": host.thread[-1]["id"], "count": 1,
                                                "units": ["draft"],
                                                "digest": running_comment.digest_of("Sightings: 1")}}}),
                    encoding="utf-8")  # SAC-B12: the text is what the loop wrote


def _closed_duplicate(host: Sent, root: Path) -> None:
    seed(host, [("person", "Duplicate of #1")], closed_days_ago=10)  # BND-B1: the comment goes to issue 1


def _not_planned(host: Sent, root: Path) -> None:
    seed(host, [], closed_days_ago=1, reason="not_planned", people=0)  # ISS-B3: the cause is muted


Case = tuple[Callable[[Sent, Path], None], dict[str, Any], str, str]
CASES: dict[str, Case] = {
    # name: (the host's and the state root's state, ticket members, the dry run's op, the filing's op)
    "new_issue": (_new, {}, "would_file", "filed"),
    "comment_on_open_loop_issue": (_open_loop_issue, {}, "would_comment", "commented"),
    "pre_bind_comment": (_person_issue, {}, "would_bind", "commented"),
    "token_candidate_is_listed": (_token_issue, {}, "would_file", "filed"),
    "two_token_candidates_are_listed": (_two_token_issues, {}, "would_file", "filed"),
    "edit_of_the_running_comment": (_running_comment, {}, "would_comment", "comment_edited"),
    "closed_duplicate_binding": (_closed_duplicate, {}, "would_comment", "commented"),
    "muted_by_not_planned": (_not_planned, {}, "would_file", "muted"),
    "issue_capped_create": (_new, {"issue_cap": 0}, "would_file", "capped"),
}


def _both(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str) -> tuple[
        list[dict[str, Any]], list[dict[str, Any]], Sent, Sent, Path, Path]:
    """Runs the case dry and filing on the same findings. Returns the dry run's records, the filing's records, the
    two hosts and the two state roots."""
    state, ticket, _, _ = CASES[name]
    roots = [tmp_path / "dry" / ".tempergraph", tmp_path / "real" / ".tempergraph"]
    hosts = [Sent(), Sent()]
    friction_ticket(roots[0], 1, (CAUSE,), second_run=True)  # HLF-B1: a second thread recorded it, so it is not held
    for thread in ("F-1", "F-prior"):
        source = record.findings_path(roots[0], "demo", thread)
        target = record.findings_path(roots[1], "demo", thread)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)  # the same findings, to the byte
    out: list[list[dict[str, Any]]] = []
    for root, host, dry in zip(roots, hosts, (True, False), strict=True):
        state(host, root)
        host.sent.clear()
        monkeypatch.setattr(bnd, "friction_ticket", lambda r, n, causes, d=dry, **kw: {**_ticket(r), "dry_run": d})
        results, _ = run_one(tmp_path, monkeypatch, host, 1, root=root, causes=(CAUSE,), ticket=ticket)
        out.append(results)
    return out[0], out[1], hosts[0], hosts[1], roots[0], roots[1]


def _ticket(root: Path) -> dict[str, Any]:
    """The ticket `friction_ticket` gives, for the findings file the root already holds."""
    fp = record.fingerprint("workflow", "demo", CAUSE, "draft")
    return {"ticket_id": "f1", "thread": "demo/F-1", "workflow": "demo", "task_id": "F-1", "state_root": str(root),
            "issue_repository": REPO, "dry_run": False, "executor": "claude", "fingerprints": [fp],
            "lenses": {"friction": True, "outcome": False}}


def _drafts(root: Path) -> list[dict[str, Any]]:
    folder = run_dir(root, "demo", "F-1") / "loop" / "drafts"
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*.json"))] if folder.is_dir() else []


@pytest.mark.parametrize("name", list(CASES))
def test_lfs_ac14_a_dry_run_records_what_a_filing_of_the_same_findings_publishes(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str) -> None:  # LFS-AC9, LFS-AC10, LFS-AC14, ICAP-AC11, PBD-AC8
    _, _, dry_op, real_op = CASES[name]
    dry, real, dry_host, real_host, dry_root, real_root = _both(tmp_path, monkeypatch, name)
    bound = [r for r in real if r["op"] == "prebound"]  # PBD-B5: the filing's own record of a pre-bind
    real = [r for r in real if r["op"] != "prebound"]
    assert [r["op"] for r in dry] == [dry_op] and [r["op"] for r in real] == [real_op], (dry, real)
    if dry_op == "would_bind":
        assert [{k: dry[0][k] for k in ("cause_key", "repo", "number", "rule")}] == [
            {k: r[k] for k in ("cause_key", "repo", "number", "rule")} for r in bound]
    else:
        assert not bound
    assert not dry_host.sent, "a dry run wrote to the code host"
    assert not filing.Outbox.at(dry_root).entries(), "a dry run wrote to the outbox"
    (rec,), (pub,) = dry, real
    logged = [r for r in rows_of(dry_root, 1) if r.get("op") == dry_op]
    assert len(logged) == 1 and {k: v for k, v in logged[0].items() if k in rec} == rec  # the log holds the record
    drafts = _drafts(dry_root)
    assert not _drafts(real_root)  # a filing keeps no draft

    if real_op == "muted":  # a filing publishes nothing: no draft, and the record says why
        assert not real_host.sent and not filing.Outbox.at(real_root).entries()
        assert not drafts and "draft" not in rec
        return

    (draft,) = drafts
    assert json.loads((run_dir(dry_root, "demo", "F-1") / rec["draft"]).read_text(encoding="utf-8")) == draft
    if real_op == "capped":  # the create waits in the outbox: the draft is what a later delivery sends
        assert not real_host.sent and rec.get("capped") is True
        (kept,) = filing.Outbox.at(real_root).entries()
        published = {"op": kept["op"], "repo": kept["repo"], "title": kept["title"], "labels": kept["labels"],
                     "body": kept["body"]}
        assert pub["title"] == rec["title"] and pub["repo"] == rec["repo"]
    elif real_op == "comment_edited":  # the draft's text is the text the filing sent as the edit
        published = {"op": "comment", "repo": REPO, "number": pub["number"], "body": real_host.thread[-1]["text"]}
        assert "capped" not in rec
    else:
        (published,) = real_host.sent
        assert "capped" not in rec
    assert list(draft) == list(published) and draft == published  # the same members, the same bytes
    for member in ("title", "body"):
        if member in published:
            assert draft[member].encode("utf-8") == published[member].encode("utf-8")
    assert rec["repo"] == published["repo"]
    if published["op"] == "comment":
        assert rec["number"] == published["number"] == pub["number"]
    else:
        assert rec["title"] == published["title"]


def _without_failed(root: Path) -> None:
    path = record.findings_path(root, "demo", "F-1")
    doc = json.loads(path.read_text(encoding="utf-8"))
    for row in doc["findings"]:
        row.pop("failed", None)
    path.write_text(json.dumps(doc), encoding="utf-8")


def test_ffd_ac19_a_held_back_finding_is_decided_alike_in_a_dry_run_and_a_filing(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # FFD-AC19
    roots = [tmp_path / "dry" / ".tempergraph", tmp_path / "real" / ".tempergraph"]
    out: list[tuple[list[dict[str, Any]], Sent]] = []
    for root, dry in zip(roots, (True, False), strict=True):
        host = Sent()
        _open_loop_issue(host, root)
        host.sent.clear()
        friction_ticket(root, 1, (CAUSE,))
        _without_failed(root)
        monkeypatch.setattr(bnd, "friction_ticket", lambda r, n, causes, d=dry, **kw: {**_ticket(r), "dry_run": d})
        results, _ = run_one(tmp_path, monkeypatch, host, 1, root=root, causes=(CAUSE,))
        out.append((results, host))
    for (results, host), root in zip(out, roots, strict=True):
        assert [(r["op"], r["reason"]) for r in results] == [("recorded", "no_failing_thing")]
        assert not host.sent and not host.comments and len(host.issues) == 1
        assert not filing.Outbox.at(root).entries()
        assert not _drafts(root)
        assert not rows_of(root, 1, kind="issue_commented")
        for op in ("would_file", "would_comment", "would_bind"):
            assert not rows_of(root, 1, op)
        (row,) = rows_of(root, 1, "recorded")
        assert row["reason"] == "no_failing_thing"
        (kept,) = json.loads(record.findings_path(root, "demo", "F-1").read_text(encoding="utf-8"))["findings"]
        assert kept["class"] == "fault" and kept["count"] == 1


@pytest.mark.parametrize(("name", "numbers"), [("token_candidate_is_listed", [1]), ("two_token_candidates_are_listed", [1, 2])])
def test_pbd_ac7_a_token_candidate_is_listed_by_number_and_never_written_on(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str, numbers: list[int]) -> None:  # PBD-AC7, PBD-AC8
    """Through the loop child, dry and filing: a person's open issue that names the cause by a word only gets no
    comment, and the new issue lists it as `#<n>` with no word of its text and no mention."""
    dry, real, dry_host, real_host, dry_root, real_root = _both(tmp_path, monkeypatch, name)
    assert [r["op"] for r in dry] == ["would_file"] and [r["op"] for r in real] == ["filed"]
    assert not dry_host.sent and not dry_host.comments and not real_host.comments
    assert [w["op"] for w in real_host.sent] == ["create"] and [
        (r["ref"], r["source"], r["fields"]) for r in real[0]["related"]] == [(f"#{n}", "open_issue", ["criterion"]) for n in numbers]
    (draft,) = _drafts(dry_root)
    logs = "".join(p.read_text(encoding="utf-8") for root in (dry_root, real_root) for p in root.rglob("loop.jsonl"))
    for body in (draft["body"], real_host.sent[0]["body"]):
        section = body.split("## Possibly related\n", 1)[1].split("\n## ", 1)[0].strip().splitlines()
        assert section == [f"- #{n} (open_issue): criterion" for n in numbers]
        assert CANARY not in body and "@" not in body
    assert CANARY not in logs and "@someone" not in logs
    assert not any(r.get("op") in ("would_bind", "prebound") for r in [*rows_of(dry_root, 1), *rows_of(real_root, 1)])
