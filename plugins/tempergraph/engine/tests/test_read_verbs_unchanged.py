"""Every read verb, with each new option, writes nothing and keeps its documents, fields and exit codes (AC 8)."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from tempergraph.executors.standins import standin
from tempergraph.store.layout import home_path, state_root_path

from .test_cli import cli
from .test_run import DRAFT, REVIEW, go, judge, verdict_block

THREAD = "demo/T-1"


def _hashes(*roots: Path) -> dict[str, tuple[int, str]]:
    return {
        str(p): (p.stat().st_size, hashlib.sha256(p.read_bytes()).hexdigest())
        for root in roots if root.exists() for p in sorted(root.rglob("*")) if p.is_file()
    }


@pytest.fixture
def paused(repo: Path) -> Path:
    ex = standin("claude", steps=[DRAFT, DRAFT, REVIEW, DRAFT, REVIEW],
                 judges=[judge(verdict_block("UNMET")), judge(), judge(verdict_block("UNMET", defect_in="notes")),
                         judge(), judge(verdict_block("UNVERIFIABLE"))])
    assert go(repo, ex).exit_code == 3
    return repo


READS = [
    ("status",), ("status", THREAD), ("status", THREAD, "--detail"), ("status", THREAD, THREAD),
    ("status", "--short"), ("status", "--full"), ("status", "--finished"), ("status", "--turn"),
    ("status", "--turn", "--json"), ("why", THREAD), ("why", THREAD, "--decisions"),
    ("why", THREAD, "--decisions", "--last", "1"), ("facts", THREAD), ("attention",),
    ("events", THREAD), ("events", THREAD, "--record", "gate"), ("events", THREAD, "--unit", "draft"),
    ("events", THREAD, "--last", "2"), ("logs", THREAD, "--kind", "run", "--last", "2"),
    ("logs", THREAD, "--kind", "run", "--record", "gate", "--unit", "draft"),
]


@pytest.mark.parametrize("argv", READS, ids=[" ".join(a) for a in READS])
def test_a_read_verb_writes_nothing(paused: Path, argv: tuple[str, ...]) -> None:  # AC 8
    before = _hashes(state_root_path(paused), home_path())
    code, _, err = cli(paused, None, *argv)
    assert code == 0, err  # an option the verb does not know would exit 2 and leave the state root as it was
    assert _hashes(state_root_path(paused), home_path()) == before


def test_the_old_documents_keep_their_fields_and_exit_codes(paused: Path) -> None:  # AC 8
    code, rows, err = cli(paused, None, "status", "--json")
    assert code == 0, err
    row = rows[0] if isinstance(rows, list) else rows["threads"][0]
    assert {"workflow", "thread_id", "state"} <= set(row) or {"thread_id", "state"} <= set(row)
    code, doc, err = cli(paused, None, "status", "--detail", THREAD, "--json")
    assert code == 0, err
    assert "units" in doc
    code, doc, err = cli(paused, None, "why", THREAD, "--json")
    assert code == 0, err
    assert isinstance(doc, dict)
    code, _, _ = cli(paused, None, "status", "no-such-thread")
    assert code == 2
