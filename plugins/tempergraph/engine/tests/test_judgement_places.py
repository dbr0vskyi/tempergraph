"""The `judgement` record holds a digest and a place for its blockers (JBP-B6, JBP-AC6, JDG-B29, JDG-AC20; AC 2, AC 5)."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tempergraph import git as gitmod
from tempergraph.executors.standins import standin

from .test_judge_block_place import block, row
from .test_judge_reread import CLEAN, two_blockers
from .test_run import DRAFT, REVIEW, go, judge, records

CANARY = "zq-canary-7731"
LONG = f"the finding says {CANARY} on  a   line that is well over forty characters long"


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-c", "user.email=t@example.invalid", "-c", "user.name=t", *args], cwd=root, check=True,
                   capture_output=True)


def tracked(repo: Path, rel: str = "src/a.py") -> None:
    (repo / rel).parent.mkdir(parents=True, exist_ok=True)
    (repo / rel).write_text("".join(f"line {i}\n" for i in range(1, 30)))
    _git(repo, "add", rel)
    _git(repo, "commit", "-q", "-m", "add " + rel)


def first_judgement(repo: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
    ans = block(rows, confidence=0.8)
    ex = standin("claude", steps=[DRAFT] * 2 + [REVIEW] * 2, judges=[judge(ans)] + [judge(CLEAN)] * 4)
    go(repo, ex, two_blockers())
    return [r for r in records(repo) if r["kind"] == "judgement"][0]


def expected(text: str) -> tuple[str, int]:
    one = re.sub(r"\s+", " ", text).strip()
    return hashlib.sha256(one.encode()).hexdigest()[:16], len(one)


def test_jbp_ac6_a_tracked_file_with_a_line_range_is_a_place(repo: Path) -> None:  # AC 2, JBP-AC6
    tracked(repo)
    rec = first_judgement(repo, [row(1, "UNMET", place="src/a.py:12-18"), row(2, "UNMET", place="README.md")])
    digest, chars = expected("src/a.py")
    assert rec["places"] == {"c-file": {"path": "src/a.py", "line": 12, "digest": digest, "chars": chars}}


def test_jbp_ac6_a_single_line_is_a_place(repo: Path) -> None:  # AC 2, JBP-AC6
    tracked(repo)
    rec = first_judgement(repo, [row(1, "UNMET", place="src/a.py:7"), row(2, "MET")])
    assert rec["places"]["c-file"]["line"] == 7


@pytest.mark.parametrize("place", ["/etc/passwd:3", "../b.py:3", "src/a.py", "src/new.py:3", "see src/a.py:3",
                                   "src/missing.py:4", ""])
def test_jbp_ac6_any_other_place_has_no_entry(repo: Path, place: str) -> None:  # AC 2, JBP-AC6
    tracked(repo)
    (repo / "src" / "new.py").write_text("x = 1\n")  # on disk and not tracked
    rec = first_judgement(repo, [row(1, "UNMET", place=place), row(2, "MET")])
    assert rec["places"] == {}


def test_jbp_ac6_a_folder_that_is_no_repository_holds_an_empty_places(tmp_path: Path) -> None:  # AC 2, JBP-AC6
    plain = tmp_path / "plain"
    (plain / "src").mkdir(parents=True)
    (plain / "src" / "a.py").write_text("x\n" * 30)
    rec = first_judgement(plain, [row(1, "UNMET", place="src/a.py:12-18"), row(2, "MET")])
    assert rec["places"] == {}


def test_jbp_ac6_a_folder_of_a_repository_gives_the_path_from_the_top_folder(repo: Path) -> None:  # AC 2, JBP-AC6
    tracked(repo, "pkg/src/a.py")
    assert gitmod.tracked_place(repo / "pkg", "src/a.py:5") == ("pkg/src/a.py", 5)
    assert gitmod.tracked_place(repo, "pkg/src/a.py:5-9") == ("pkg/src/a.py", 5)
    assert gitmod.tracked_place(repo / "pkg", "../README.md:1") is None


def test_jbp_ac6_the_helper_refuses_a_place_it_cannot_read(tmp_path: Path) -> None:  # AC 2, JBP-AC6
    assert gitmod.tracked_place(tmp_path, "a.py:1") is None


def test_jdg_ac20_each_blocker_has_a_digest_of_its_scrubbed_collapsed_text(repo: Path) -> None:  # AC 5, JDG-AC20
    rec = first_judgement(repo, [row(1, "UNMET", evidence=LONG, place="x"), row(2, "UNMET", evidence="short")])
    for cid, text in (("c-file", LONG), ("c-two", "short")):  # the evidence the judge gave, not its grade word
        digest, chars = expected(text)
        assert rec["digests"][cid] == {"digest": digest, "chars": chars}
    assert re.fullmatch(r"[0-9a-f]{16}", rec["digests"]["c-file"]["digest"])


def test_jdg_ac20_one_evidence_under_two_grades_has_one_digest(repo: Path) -> None:  # AC 5, JDG-AC20
    rec = first_judgement(repo, [row(1, "PARTIAL", evidence=LONG, place="x"), row(2, "UNMET", evidence=LONG, place="x")])
    assert rec["digests"]["c-file"] == rec["digests"]["c-two"] == dict(zip(("digest", "chars"), expected(LONG), strict=True))


def test_jdg_ac20_an_evidence_of_39_characters_counts_39_though_its_graded_text_reaches_40(repo: Path) -> None:  # AC 5, JDG-AC20
    text = "x" * 39
    rec = first_judgement(repo, [row(1, "UNMET", evidence=text, place="x"), row(2, "MET")])
    assert rec["digests"]["c-file"]["chars"] == 39  # "UNMET: " plus the text is 46 characters
    assert rec["digests"]["c-file"]["digest"] == expected(text)[0]


def test_jdg_ac20_blanks_between_words_do_not_change_the_digest(repo: Path) -> None:  # AC 5, JDG-AC20
    a, b = "alpha beta gamma delta " * 3, "alpha  beta\tgamma\n delta   " * 3
    rec = first_judgement(repo, [row(1, "UNMET", evidence=a, place="x"), row(2, "UNMET", evidence=b, place="x")])
    assert rec["digests"]["c-file"] == rec["digests"]["c-two"]


def test_jdg_ac20_a_judgement_that_blocks_nothing_has_empty_digests(repo: Path) -> None:  # AC 5, JDG-AC20
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(CLEAN)] * 4)
    go(repo, ex, two_blockers())
    rec = [r for r in records(repo) if r["kind"] == "judgement"][0]
    assert rec["digests"] == {} and rec["places"] == {}


def test_jdg_ac20_an_empty_text_hashes_with_zero_chars() -> None:  # AC 5, JDG-AC20
    from tempergraph.run.judging import text_digest

    digest, chars = text_digest("")
    assert chars == 0 and digest == hashlib.sha256(b"").hexdigest()[:16]
    assert text_digest(" a \n b ") == text_digest("a b")


def test_jdg_ac20_a_secret_is_scrubbed_before_it_is_hashed() -> None:  # AC 5, JDG-AC20
    from tempergraph.run.judging import text_digest
    from tempergraph.security.scrub import scrub

    raw = "token sk-ant-api03-" + "A1b2C3d4" * 6
    assert text_digest(raw) == text_digest(scrub(raw))


def test_jbp_ac6_the_record_holds_no_text_of_the_run(repo: Path) -> None:  # AC 5, JDG-AC20
    tracked(repo)
    rec = first_judgement(repo, [row(1, "UNMET", evidence=LONG, place="src/a.py:3", fix=f"fix {CANARY}"),
                                 row(2, "UNMET", evidence=LONG, place=f"{CANARY}.py:2")])
    dumped = {k: rec[k] for k in ("digests", "places")}
    assert CANARY not in json.dumps(dumped)
