"""A cause named by what failed: key ids, the issue of a finding with key ids, and no issue closed or rewritten.

Against a memory code host; no live session."""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from tempergraph import git as gitmod
from tempergraph.improve import artifact, filing, record
from tempergraph.improve.codehost import LOOP_LABEL, MemoryCodeHost
from tempergraph.improve.filing import Candidate, Outbox, decide

REPO = "team/notes"
NOW = datetime.now(UTC)


def at(days: float) -> str:
    return (NOW - timedelta(days=days)).isoformat(timespec="seconds")


def plain_key(cause: str) -> str:
    """The key of a cause with no key id: its side, workflow and cause alone."""
    return hashlib.sha256(f"workflow|demo|{cause}".encode()).hexdigest()[:16]


def plain_line(cause: str) -> str:
    return f"<!-- tempergraph:cause={plain_key(cause)} -->"


def finding(failed: list[str] | None = None, *, cause: str = "check_fail:draft", unit: str = "draft",
            **kw: Any) -> dict[str, Any]:
    return {"thread": "demo/T-1", "workflow": "demo", "workflow_version": "v1", "machine": "m1", "unit": unit,
            "cause": cause, "class": "fault", "side": "workflow", "count": 1, "remedy": "r",
            "fingerprint": record.fingerprint("workflow", "demo", cause, unit), "at": at(0),
            **({"failed": failed} if failed is not None else {}), **kw}


def send(host: MemoryCodeHost, root: Path, f: dict[str, Any], lens: str = "friction") -> list[dict[str, Any]]:
    c = Candidate(finding=f, confidence=0.9, attributed=True, lens=lens)
    return filing.file([decide(c, [], REPO)], host, Outbox.at(root))


def issue(host: MemoryCodeHost, *lines: str) -> int:
    host.create(REPO, "t", "\n".join([*lines, "body"]), [LOOP_LABEL])
    return int(host.issues[-1]["number"])


def marker(f: dict[str, Any]) -> str:
    return f"<!-- {filing.marker(f['fingerprint'])} -->"


def test_cid_ac1_two_failed_checks_are_two_issues_that_mute_alone(tmp_path: Path) -> None:
    # AC 2, CID-AC1 (CID-B1, CID-B2)
    host = MemoryCodeHost()
    send(host, tmp_path, finding(["a"]))
    send(host, tmp_path, finding(["b"], thread="demo/T-2"))
    assert len(host.issues) == 2
    host.close(REPO, 1, "not_planned", at(5))
    assert [r["op"] for r in send(host, tmp_path, finding(["a"], thread="demo/T-3"))] == ["muted"]
    assert "muted" not in [r["op"] for r in send(host, tmp_path, finding(["b"], thread="demo/T-4"))]
    assert len(host.issues) == 2


@pytest.mark.parametrize("source", [
    lambda i: {"check_id": i},
    lambda i: {"criteria": {i: "failed"}},
    lambda i: {"named": [i]},
    lambda i: {"criterion": i},
], ids=["check_id", "criteria", "named", "criterion"])
def test_cid_ac1_a_key_id_of_each_source_keeps_two_causes_apart(
        tmp_path: Path, source: Callable[[str], dict[str, Any]]) -> None:
    # CID-AC1 (CID-B1, CID-B2)
    host = MemoryCodeHost()
    for n, key_id in enumerate(("a", "b")):  # the artifact lens: friction would hold these back (FFD-B17)
        send(host, tmp_path, finding(thread=f"demo/T-{n}", lens="artifact", **source(key_id)), lens="artifact")
    assert len(host.issues) == 2
    assert not any(plain_line("check_fail:draft") in i["body"].splitlines() for i in host.issues)


def test_cid_ac1_a_cause_that_names_its_criterion_and_a_finding_with_no_id_have_no_key_id(tmp_path: Path) -> None:
    # CID-AC1 (CID-B1)
    host = MemoryCodeHost()
    send(host, tmp_path, finding(["c1"], cause="judge_blocked:c1"))
    send(host, tmp_path, finding(cause="engine_error", errors=["Boom"]))
    assert plain_line("judge_blocked:c1") in host.issues[0]["body"].splitlines()
    assert plain_line("engine_error") in host.issues[-1]["body"].splitlines() and len(host.issues) == 2


def test_cid_ac1_standard_lines_of_different_text_open_two_issues_and_a_moved_line_keeps_its_id(
        tmp_path: Path) -> None:
    # CID-AC1 (CID-B1)
    def standard_id(text: str, line: int) -> str:
        obs = {"category": "output_below_standard", "remedy_class": "prompt", "confidence": 0.9,
               "diff": [{"file": "out/a.txt", "line": 1}], "standard": {"file": "docs/s.md", "line": line},
               "criterion": None, "note": "n"}
        (got,) = artifact.observations({"observations": [obs]}, held=[gitmod.FileDiff("out/a.txt", "added", ((1, "x"),))],
                                       standards={"docs/s.md": text}, statuses={}, criteria=[])
        return str(got["standard_id"])

    first, second = standard_id("one\ntwo", 1), standard_id("one\ntwo", 2)
    assert first != second and standard_id("zero\nnew\none", 3) == first
    host = MemoryCodeHost()
    cause = "artifact_observation:output_below_standard"
    for std in (first, second):
        send(host, tmp_path, finding(cause=cause, standard=std, lens="artifact"), lens="artifact")
    assert len(host.issues) == 2


def test_cid_ac2_an_open_issue_without_key_ids_takes_the_sighting_at_any_unit(tmp_path: Path) -> None:
    # CID-AC2 (CID-B3), CID-AC5 (CID-B5): no close, reopen or body edit of it
    host = MemoryCodeHost()
    n = issue(host, plain_line("check_fail:draft"))
    before = (host.issues[0]["body"], host.issues[0].get("state"))
    send(host, tmp_path, finding(["a"], unit="other"))
    send(host, tmp_path, finding(["b"], unit="third", thread="demo/T-2"))
    assert len(host.issues) == 1 and {c["number"] for c in host.comments} == {n}
    assert (host.issues[0]["body"], host.issues[0].get("state")) == before


def test_cid_ac2_an_issue_of_other_key_ids_does_not_take_it_though_it_holds_the_fingerprint_line(
        tmp_path: Path) -> None:
    # CID-AC2 (CID-B3)
    host = MemoryCodeHost()
    send(host, tmp_path, finding(["a"]))
    send(host, tmp_path, finding(["b"], thread="demo/T-2"))
    assert len(host.issues) == 2 and not host.comments


def test_cid_ac2_the_fingerprint_line_is_taken_before_the_cause_line_of_the_finding(tmp_path: Path) -> None:
    # CID-AC2 (CID-B3)
    f = finding(["a"])
    host = MemoryCodeHost()
    send(host, tmp_path / "seed", f)
    cause_line = next(ln for ln in host.issues[0]["body"].splitlines() if ln.startswith("<!-- tempergraph:cause="))
    host = MemoryCodeHost()
    issue(host, cause_line)
    fp_only = issue(host, marker(f))
    send(host, tmp_path, f)
    assert [c["number"] for c in host.comments] == [fp_only]


def test_cid_ac3_a_close_as_not_planned_of_the_cause_without_key_ids_mutes(tmp_path: Path) -> None:
    # CID-AC3 (CID-B3)
    host = MemoryCodeHost()
    n = issue(host, plain_line("check_fail:draft"))
    host.close(REPO, n, "not_planned", at(10))
    assert [r["op"] for r in send(host, tmp_path, finding(["a"]))] == ["muted"]
    assert len(host.issues) == 1


def test_cid_ac3_a_duplicate_close_of_the_cause_without_key_ids_binds_the_keyed_cause_on_its_own(
        tmp_path: Path) -> None:
    # CID-AC3 (CID-B3, BND-B8)
    host = MemoryCodeHost()
    named_later = issue(host, "person's")
    named_first = issue(host, "person's")
    old = issue(host, plain_line("check_fail:draft"))
    host.add_comment(REPO, old, f"duplicate of #{named_first}", "person", at(20))
    host.close(REPO, old, "duplicate", at(19))
    send(host, tmp_path, finding(cause="check_fail:draft"))  # keeps a binding under the cause without key ids
    host.add_comment(REPO, old, f"duplicate of #{named_later}", "person", at(18))
    host.comments.clear()
    send(host, tmp_path, finding(["a"], thread="demo/T-2"))
    assert [c["number"] for c in host.comments] == [named_later]
    assert len(host.issues) == 3


def test_a_finding_with_no_key_id_keeps_the_fingerprint_line_before_any_cause_line(tmp_path: Path) -> None:
    # CID-AC1: unchanged behaviour of a keyless finding (ISS-B7)
    f = finding(cause="engine_error", errors=["Boom"])
    host = MemoryCodeHost()
    issue(host, plain_line("engine_error"))
    mine = issue(host, marker(f), "<!-- tempergraph:cause=ffffffffffffffff -->")
    send(host, tmp_path, f)
    assert [c["number"] for c in host.comments] == [mine]
