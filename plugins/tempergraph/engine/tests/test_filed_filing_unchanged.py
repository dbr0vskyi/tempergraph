"""A recorded fix changes no filing result: a finding seen after it files, comments or is muted as with no record, and
the code host sees the same calls (FFR-AC7; task lr1 AC 4)."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from tempergraph.improve import fixes, record
from tempergraph.improve.codehost import MemoryCodeHost

from .test_filing import finding
from .test_loop_issues import FP, again, closed_issue, filed


def with_record(tmp_path: Path) -> Path:
    """A state root that holds the finding of `FP` and a fix record for it; returns the folder the outbox uses."""
    root = tmp_path / "state"
    record.write_findings(root, "demo", "T-1", "demo/T-1", [finding(fingerprint=FP)])
    _, added = fixes.record(root, FP, "a" * 40, None, datetime.now(UTC))
    assert added
    return root


def seen(host: MemoryCodeHost, results: list[dict[str, Any]]) -> dict[str, Any]:
    """What a filing left: its ops, the issues and comments the host holds, with times and ids dropped."""
    return {"ops": [r["op"] for r in results],
            "issues": [(i["title"], i["body"], i["state"], sorted(i["labels"])) for i in host.issues],
            "comments": [(c["number"], c["body"]) for c in host.comments]}


def scenario(kind: str, tmp_path: Path) -> dict[str, Any]:
    if kind == "completed":  # a possible regression: a new issue that names the closed one (ISS-B4)
        host = closed_issue(tmp_path, "completed", 40)
    elif kind == "muted":  # closed as not planned ten days ago (ISS-B3)
        host = closed_issue(tmp_path, "not_planned", 10)
    else:  # an open loop issue: the seen-again comment (SAC-B2)
        host = MemoryCodeHost()
        filed(host, tmp_path)
    results = again(host, tmp_path)
    return seen(host, [results])


def test_ffr_ac7_a_finding_files_comments_or_is_muted_as_with_no_fix_record(tmp_path: Path) -> None:  # FFR-AC7
    expected = {"completed": "filed", "muted": "muted", "open": "commented"}
    for kind, op in expected.items():
        (tmp_path / "plain" / kind).mkdir(parents=True)
        (tmp_path / "fix" / kind).mkdir(parents=True)
        plain = scenario(kind, tmp_path / "plain" / kind)
        with_record(tmp_path / "fix" / kind)
        with_fix = scenario(kind, tmp_path / "fix" / kind)
        assert plain["ops"] == [op] and with_fix == plain
