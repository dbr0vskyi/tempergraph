"""CID-AC6: the title of an issue tells causes that differ by key ids apart. Memory code host; no live session."""

from __future__ import annotations

import itertools
import re
from pathlib import Path
from typing import Any

import pytest

from tempergraph.improve import filing
from tempergraph.improve.codehost import MemoryCodeHost

from .test_loop_cause_identity import finding, send


def bare(title: str) -> str:
    """The title with the key ids that CID-B8 ends it with taken off."""
    return re.sub(r" \([^()]*\)$", "", title)


def mk(kind: dict[str, Any], **kw: Any) -> dict[str, Any]:
    return finding(kind.get("failed"), **{k: v for k, v in kind.items() if k != "failed"}, **kw)


def titles(tmp: Path, fs: list[dict[str, Any]]) -> list[str]:
    host = MemoryCodeHost()
    for n, f in enumerate(fs):
        send(host, tmp / str(n), f)
    return [i["title"] for i in host.issues]


KINDS = [
    {"failed": ["a"]}, {"failed": ["b"]}, {"failed": ["a", "b"]}, {"criterion": "c-1"}, {"criterion": "c-2"},
    {"check_id": "k-1"}, {"check_id": "k-2"}, {"standard": "s.md#x"}, {"standard": "s.md#y"},
    {"failed": ["bad id"]}, {"failed": ["other bad"]},  # the type refuses both
]


def test_each_kind_of_key_id_gives_its_own_title(tmp_path: Path) -> None:
    got = [filing.title(mk(k)) for k in KINDS]
    assert len(set(got)) == len(got)
    assert all("@" not in t and len(t) <= 200 for t in got)
    # through a filing: the findings that name a failed id each open an issue of their own title
    filed = titles(tmp_path, [mk(k, thread=f"demo/T-{n}") for n, k in enumerate(KINDS) if "failed" in k])
    assert len(filed) == 5 and len(set(filed)) == 5 and all(" (~" in t for t in filed)


def test_ids_cut_at_the_same_place_still_differ(tmp_path: Path) -> None:
    base = [f"criterion-number-{n:02d}" for n in range(8)]
    a, b = base + ["tail-one"], base + ["tail-two"]
    got = titles(tmp_path, [finding(a), finding(b, thread="demo/T-2")])
    assert len(set(got)) == 2 and "+" in got[0]
    assert len(got[0].split(" (", 1)[1]) < 100


def test_a_finding_with_no_key_id_keeps_its_title() -> None:
    assert filing.title(finding(None)) == "[loop] demo: check_fail:draft"


@pytest.mark.parametrize("pair", list(itertools.combinations(range(len(KINDS)), 2)))
def test_no_two_kinds_share_a_title(pair: tuple[int, int]) -> None:
    f1, f2 = (mk(KINDS[i]) for i in pair)
    assert filing.title(f1) != filing.title(f2) or filing.cause_key(f1) == filing.cause_key(f2)


def test_a_declared_id_is_shown_as_it_is() -> None:
    names = frozenset({"a", "b", "draft", "demo"})
    assert filing.title(finding(["a"]), names).endswith("check_fail:draft (a)")
    assert filing.title(finding(["a", "b"]), names).endswith("(a, b)")
    assert filing.title(finding(["a", "x@y"]), names).count("@") == 0


def test_a_queued_create_is_delivered_under_the_title_of_a_direct_filing(tmp_path: Path) -> None:  # CID-AC6
    from tempergraph.improve.filing import Candidate, Outbox, decide

    fs = [finding(["a", "b"], thread="demo/T-1"), finding(["a", "c"], thread="demo/T-2")]
    direct = MemoryCodeHost()
    for n, f in enumerate(fs):
        send(direct, tmp_path / f"d{n}", f)
    host = MemoryCodeHost()
    box = Outbox.at(tmp_path / "q")
    for f in fs:
        c = Candidate(finding=f, confidence=0.9, attributed=True, lens="friction")
        filing.file([decide(c, [], "team/notes")], host, box, issue_cap=0)
    assert not host.issues and len(box.entries()) == 2
    filing.file([], host, box, issue_cap=None)
    got = sorted(i["title"] for i in host.issues)
    assert got == sorted(i["title"] for i in direct.issues) and len(set(got)) == 2 and all("~" in t for t in got)
    old = {"op": "create", "repo": "team/notes", "title": "[loop] demo: check_fail:draft", "body": "x", "labels": []}
    assert filing._old_title(old["title"]) == "[loop] demo: check_fail:draft"
    assert filing._old_title("[loop] demo: check_fail:draft (a, ~12345678)") == "[loop] demo: check_fail:draft (a, ~12345678)"
