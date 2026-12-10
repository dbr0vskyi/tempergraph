"""`why` and `status --detail` give the question and the files not opened of a thread paused with `unread_place`
(JUO-B10, JUO-B11; JUO-AC10, JUO-AC11; task j2b AC 4)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from tempergraph.catalog import Catalog
from tempergraph.executors.standins import standin

from .test_cli import cli
from .test_judge_block_place import block, row
from .test_judge_reread import CLEAN, two_blockers
from .test_run import REVIEW, go, judge
from .test_unread_place_run import one, partial, search, session, writes

QUESTION = "no retry was started: the judge did not open the places its grades rest on"


def paused_unread(repo: Path) -> None:
    """Blocker c-file cites src/a.py and src/b.py; the judge only searched, in the first answer and the re-read."""
    cited = row(1, "PARTIAL", place="src/a.py", fix="and src/b.py")
    first = session(block([cited, row(2, "MET")], confidence=0.8), search())
    again = session(block([cited, row(2, "MET")], confidence=0.8), search(2))
    ex = standin("claude", steps=[writes("src/a.py", "src/b.py")] * 2 + [REVIEW] * 2,
                 judges=[first, again, *[judge(CLEAN)] * 4])
    out = go(repo, ex, two_blockers())
    assert out.payload["reason"] == "unread_place"


def paused_no_place(repo: Path) -> None:
    ex = standin("claude", steps=[writes("notes.md")] * 2 + [REVIEW] * 2,
                 judges=[one([partial(owner_unknown=True)], search()), *[judge(CLEAN)] * 4])
    assert go(repo, ex, two_blockers()).payload["reason"] == "no_place"


def catalog() -> Catalog:
    return Catalog(specs={"demo": two_blockers()})


def why(repo: Path, *extra: str) -> Any:
    code, doc, err = cli(repo, None, "why", "demo/T-1", *extra, catalog=catalog())
    assert code == 0, err
    return doc


def test_juo_ac10_why_gives_the_question_and_the_files_not_opened_in_both_forms(repo: Path) -> None:
    # JUO-AC10; task AC 4
    paused_unread(repo)
    pause = why(repo, "--json")["pause"]
    assert pause["question"] == QUESTION
    entries = {e["criterion"]: e["files"] for e in pause["not_opened"]}
    assert set(entries["c-file"]) == {"src/a.py", "src/b.py"}
    text = why(repo)
    assert QUESTION in text
    for fact in ("c-file", "src/a.py", "src/b.py"):
        assert fact in text


def test_juo_ac10_why_of_a_no_place_pause_has_neither_key_nor_line(repo: Path) -> None:
    # JUO-AC10; task AC 4
    paused_no_place(repo)
    pause = why(repo, "--json")["pause"]
    assert "question" not in pause and "not_opened" not in pause
    assert "not opened" not in why(repo) and QUESTION not in why(repo)


def test_juo_ac11_detail_holds_the_question_the_blockers_and_the_files_not_opened(repo: Path) -> None:
    # JUO-AC11; task AC 4
    paused_unread(repo)
    code, doc, err = cli(repo, None, "status", "demo/T-1", "--detail", "--json", catalog=catalog())
    assert code == 0, err
    pause = doc["pause"]
    assert pause["question"] == QUESTION and pause["blockers"]
    entries = {e["criterion"]: e["files"] for e in pause["not_opened"]}
    assert set(entries["c-file"]) == {"src/a.py", "src/b.py"}
    assert any("src/a.py" in ln for ln in pause["lines"])


def test_juo_ac11_the_pause_block_of_an_approval_holds_no_not_opened() -> None:
    # JUO-AC11; task AC 4
    from .test_detail_pause_block import block as pause_block
    from .test_detail_pause_block import interrupt, payload
    from .test_detail_pause_block import row as status_row

    got = pause_block(interrupt(payload(kind="approval", reason="approval")), status_row({"unit": "review"}))
    assert got is not None and "not_opened" not in got


def test_juo_ac11_the_pause_block_of_a_no_place_pause_holds_no_not_opened(repo: Path) -> None:
    # JUO-AC11; task AC 4
    paused_no_place(repo)
    code, doc, err = cli(repo, None, "status", "demo/T-1", "--detail", "--json", catalog=catalog())
    assert code == 0, err
    assert "not_opened" not in doc["pause"]
