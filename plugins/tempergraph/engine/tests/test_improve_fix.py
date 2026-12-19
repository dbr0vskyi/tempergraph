"""`improve fix <fingerprint> --commit/--version` records a fix in the state root, adds nothing for the same fix and
refuses what is not a fix, with no echo of a value (FFR-AC1, FFR-AC2, FFR-AC3; task lr1 AC 2, AC 8)."""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from tempergraph.store.layout import state_root_path

from .conftest import hash_tree
from .test_cli import cli
from .test_improve_held import fp, log, put

COMMIT = "a" * 40
OTHER = "b" * 40
RECORD_KEYS = {"kind", "schema_version", "workflow", "fingerprint", "recorded_at", "commit", "version"}


def fixes_file(repo: Path) -> Path:
    return state_root_path(repo) / "improve" / "fixes.jsonl"


def stored(repo: Path) -> list[dict[str, Any]]:
    path = fixes_file(repo)
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


def write_fix(repo: Path, n: int, at: datetime, commit: str | None = COMMIT, version: str | None = None) -> None:
    """A fix record as the verb writes it, recorded at the time the test gives."""
    path = fixes_file(repo)
    path.parent.mkdir(parents=True, exist_ok=True)
    row = {"kind": "fix_recorded", "schema_version": 1, "workflow": "demo", "fingerprint": fp(n),
           "recorded_at": at.isoformat(timespec="seconds"), "commit": commit, "version": version}
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row) + "\n")


def fix(repo: Path, n: int, *argv: str) -> tuple[int, Any, str]:
    return cli(repo, None, "improve", "fix", fp(n), *argv)


def test_ffr_ac1_a_commit_a_version_or_both_append_one_record_that_holds_no_text(repo: Path) -> None:  # FFR-AC1; AC 2
    put(repo, "T-1", 1)
    for n, argv, want in ((1, ("--commit", COMMIT), (COMMIT, None)),
                          (1, ("--version", "1.2.3"), (None, "1.2.3")),
                          (1, ("--commit", OTHER, "--version", "1.2.3+0123456789ab"), (OTHER, "1.2.3+0123456789ab"))):
        code, doc, err = fix(repo, n, *argv, "--json")
        assert code == 0, err
        assert doc["added"] is True and doc["schema_version"] == 1 and "caller" in doc
        assert (doc["fix"]["commit"], doc["fix"]["version"]) == want
        assert doc["fix"]["fingerprint"] == fp(1) and doc["fix"]["workflow"] == "demo"
    rows = stored(repo)
    assert len(rows) == 3 and all(set(r) == RECORD_KEYS for r in rows)
    assert all(r["kind"] == "fix_recorded" and r["schema_version"] == 1 for r in rows)
    assert [(r["commit"], r["version"]) for r in rows] == [(COMMIT, None), (None, "1.2.3"),
                                                          (OTHER, "1.2.3+0123456789ab")]
    code, text, err = fix(repo, 1, "--commit", "c" * 64)  # the text form is one line
    assert code == 0 and isinstance(text, str) and len(text.strip().splitlines()) == 1, err


@pytest.mark.parametrize("argv", [(), ("--commit", "abcdef1"), ("--commit", "A" * 40), ("--version", "1.2"),
                                  ("--version", "1.2.3+ABC"), ("--commit", COMMIT, "--version", "1.2")])
def test_ffr_ac2_a_missing_option_or_a_form_that_is_not_a_fix_exits_2_and_writes_nothing(
        repo: Path, argv: tuple[str, ...]) -> None:  # FFR-AC2; AC 8
    put(repo, "T-1", 1)
    before = hash_tree(state_root_path(repo))
    code, doc, err = fix(repo, 1, *argv)
    assert code == 2 and hash_tree(state_root_path(repo)) == before
    if not argv:
        assert "--commit" in err and "--version" in err
    for value in (v for v in argv if not v.startswith("--") and v != COMMIT):
        assert value not in err and value not in json.dumps(doc)
    named = [a for a in argv if a in ("--commit", "--version")]
    assert all(a in err for a in named[-1:])


def test_ffr_ac2_a_fingerprint_no_finding_holds_is_refused_and_not_echoed(repo: Path) -> None:  # FFR-AC2
    code, doc, err = fix(repo, 2, "--commit", COMMIT)  # a state root with no finding
    assert code == 2 and not fixes_file(repo).exists() and fp(2) not in err and "no finding" in err
    put(repo, "T-1", 1)
    before = hash_tree(state_root_path(repo))
    code, doc, err = fix(repo, 2, "--commit", COMMIT, "--json")
    assert code == 2 and hash_tree(state_root_path(repo)) == before
    assert fp(2) not in err and fp(2) not in json.dumps(doc) and "no finding" in err


def test_ffr_ac3_the_same_fix_twice_is_one_record_and_a_repeated_commit_adds_none(repo: Path) -> None:  # FFR-AC3
    put(repo, "T-1", 1)
    _, first, _ = fix(repo, 1, "--commit", COMMIT, "--json")
    before = hash_tree(state_root_path(repo))
    code, again, err = fix(repo, 1, "--commit", COMMIT, "--json")
    assert code == 0, err
    assert again["added"] is False and again["fix"] == first["fix"] and hash_tree(state_root_path(repo)) == before
    code, plus, _ = fix(repo, 1, "--commit", COMMIT, "--version", "1.2.3", "--json")  # a version too: a new fix
    assert code == 0 and plus["added"] is True and len(stored(repo)) == 2
    assert fix(repo, 1, "--commit", OTHER)[0] == 0 and len(stored(repo)) == 3
    again_c = fix(repo, 1, "--commit", COMMIT, "--json")  # an earlier record names `COMMIT` with no version
    assert again_c[1]["added"] is False and len(stored(repo)) == 3


def test_ffr_ac3_the_fix_written_last_is_the_fingerprints_fix(repo: Path) -> None:  # FFR-AC3
    now = datetime.now(UTC)
    put(repo, "T-1", 1, at=10)
    log(repo, "T-1", {"kind": "issue_filed", "fingerprint": fp(1), "repo": "o/r",
                      "url": "https://github.com/o/r/issues/7"}, at=9)
    write_fix(repo, 1, now - timedelta(days=5), COMMIT)
    put(repo, "T-2", 1, at=4)  # seen after the first fix
    write_fix(repo, 1, now - timedelta(days=2), OTHER)
    code, doc, err = cli(repo, None, "improve", "filed", "--json")
    assert code == 0, err
    (rec,) = doc["filed"]
    assert rec["fix"]["commit"] == OTHER and rec["state"] == "fix_recorded"


def test_ffr_ac3_two_calls_at_once_give_one_record(repo: Path) -> None:  # FFR-AC3
    put(repo, "T-1", 1)
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda _: fix(repo, 1, "--commit", COMMIT, "--json"), range(2)))
    assert all(code == 0 for code, _, _ in results)
    assert sorted(doc["added"] for _, doc, _ in results) == [False, True]
    assert len(stored(repo)) == 1


def test_ffr_ac3_a_torn_last_line_does_not_swallow_the_next_record(repo: Path) -> None:  # FFR-AC3
    put(repo, "T-1", 1)
    assert fix(repo, 1, "--commit", COMMIT)[0] == 0
    path = fixes_file(repo)
    path.write_text(path.read_text(encoding="utf-8") + '{"kind": "fix_recorded", "fing', encoding="utf-8")
    assert fix(repo, 1, "--commit", OTHER)[0] == 0
    last = [r for r in stored_lenient(path)][-1]
    assert last["commit"] == OTHER and last["fingerprint"] == fp(1)


def stored_lenient(path: Path) -> list[dict[str, Any]]:
    out = []
    for ln in path.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(ln))
        except ValueError:
            continue
    return out
