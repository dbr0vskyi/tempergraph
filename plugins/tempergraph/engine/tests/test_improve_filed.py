"""`improve filed [--json]` lists every fingerprint the loop filed an issue for, with its issue, sightings, threads,
state and what came after a recorded fix, from the state root alone (FFR-AC4, FFR-AC5, FFR-AC6; task lr1 AC 1, AC 3,
AC 4, AC 7, AC 8)."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from tempergraph.store.layout import run_dir, state_root_path

from .conftest import hash_tree
from .test_cli import cli
from .test_improve_fix import COMMIT, fix, fixes_file, write_fix
from .test_improve_held import CANARY, ago, fp, log, put

NOW = datetime.now(UTC)


def issue(repo: Path, task: str, n: int, at: float, number: int = 7, where: str = "o/r") -> None:
    log(repo, task, {"kind": "issue_filed", "fingerprint": fp(n), "repo": where,
                     "url": f"https://github.com/{where}/issues/{number}"}, at)


def ran(repo: Path, task: str, ended: float, *, exit_code: int = 0, origin: str = "cli") -> None:
    """A run log of thread `demo/<task>` that started a day before `ended` days ago and ended then."""
    d = run_dir(state_root_path(repo), "demo", task)
    d.mkdir(parents=True, exist_ok=True)
    recs = [("run_started", {"ts": ago(ended + 1), "origin": origin, "workflow_version": "0.1.0"}),
            ("run_exit", {"ts": ago(ended), "exit_code": exit_code})]
    lines = [json.dumps({"kind": "schema", "schema": 1})]
    for i, (kind, f) in enumerate(recs, 1):
        lines.append(json.dumps({**f, "kind": kind, "seq": i, "thread_id": f"demo/{task}", "segment": 0}))
    (d / "run.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")


def filed(repo: Path, *argv: str) -> Any:
    code, doc, err = cli(repo, None, "improve", "filed", *argv)
    assert code == 0, err
    return doc


def at(days: float) -> datetime:
    return NOW - timedelta(days=days)


def test_ffr_ac4_the_count_comes_first_and_the_later_filing_first(repo: Path) -> None:  # FFR-AC4; AC 1
    put(repo, "T-1", 1, at=9)
    issue(repo, "T-1", 1, 8, number=7)
    put(repo, "T-2", 2, at=5)
    issue(repo, "T-2", 2, 3, number=9, where="o/s")
    put(repo, "T-3", 3, at=5)
    log(repo, "T-3", {"kind": "issue_commented", "fingerprint": fp(3)}, 2)  # commented only: not filed
    lines = filed(repo).strip().splitlines()
    assert lines[0] == "2 filed" and len(lines) == 3
    assert fp(2) in lines[1] and fp(1) in lines[2] and "no_fix_recorded" in lines[1]
    doc = filed(repo, "--json")
    assert list(doc)[:3] == ["schema_version", "count", "filed"] and doc["schema_version"] == 1 and doc["count"] == 2
    first, second = doc["filed"]
    assert first["fingerprint"] == fp(2) and first["issue"] == {"repo": "o/s", "number": 9}
    assert first["workflow"] == "demo" and first["first_filed"] == ago(3) and first["first_seen"] == ago(5)
    assert second["issue"] == {"repo": "o/r", "number": 7} and second["first_filed"] == ago(8)
    assert all({"workflow", "fingerprint", "issue", "first_seen", "first_filed", "sightings", "threads",
                "state"} <= set(r) for r in doc["filed"])


def test_ffr_ac4_a_tie_goes_to_the_fingerprint_and_two_filings_count_once_with_the_earliest_issue(
        repo: Path) -> None:  # FFR-AC4
    for n in (2, 1):
        put(repo, "T-1", n, at=9)
        issue(repo, "T-1", n, 4)
    put(repo, "T-2", 1, at=9)
    issue(repo, "T-2", 1, 2, number=9)  # a later filing of the same fingerprint in another thread
    doc = filed(repo, "--json")
    assert doc["count"] == 2 and [r["fingerprint"] for r in doc["filed"]] == [fp(1), fp(2)]
    assert doc["filed"][0]["issue"]["number"] == 7 and doc["filed"][0]["first_filed"] == ago(4)


def test_ffr_ac4_sightings_count_threads_once_and_a_designed_finding_for_none(repo: Path) -> None:  # FFR-AC4
    put(repo, "T-1", 1, at=6)
    put(repo, "T-1", 1, at=5)  # a second exit of the same thread
    put(repo, "T-2", 1, at=7)  # another thread (a rerun is a thread of its own), the earliest sighting
    put(repo, "T-3", 1, at=4, **{"class": "designed"})
    issue(repo, "T-1", 1, 3)
    put(repo, "T-4", 2, at=4, **{"class": "designed"})
    issue(repo, "T-4", 2, 3)
    doc = filed(repo, "--json")
    by = {r["fingerprint"]: r for r in doc["filed"]}
    assert (by[fp(1)]["sightings"], by[fp(1)]["threads"], by[fp(1)]["first_seen"]) == (3, 2, ago(7))
    assert (by[fp(2)]["sightings"], by[fp(2)]["threads"], by[fp(2)]["first_seen"]) == (0, 0, None)


def test_ffr_ac4_no_filing_says_zero_and_a_finding_less_fingerprint_and_a_bad_file_are_listed_or_skipped(
        repo: Path) -> None:  # FFR-AC4
    before = hash_tree(state_root_path(repo))
    assert filed(repo).strip() == "0 filed" and hash_tree(state_root_path(repo)) == before  # FFR-B14
    assert filed(repo, "--json")["filed"] == []
    issue(repo, "T-1", 5, 2)  # filed, and no finding of it on this machine
    broken = run_dir(state_root_path(repo), "demo", "T-9")
    broken.mkdir(parents=True)
    (broken / "findings.json").write_text("{not json", encoding="utf-8")
    fixes_file(repo).parent.mkdir(parents=True, exist_ok=True)
    fixes_file(repo).write_text("not a record\n", encoding="utf-8")
    (rec,) = filed(repo, "--json")["filed"]
    assert (rec["first_seen"], rec["sightings"], rec["threads"], rec["state"]) == (None, 0, 0, "no_fix_recorded")


def test_ffr_ac5_a_fix_counts_only_the_real_runs_that_ended_strictly_after_it(repo: Path) -> None:  # FFR-AC5; AC 3
    put(repo, "T-1", 1, at=10)
    issue(repo, "T-1", 1, 9)
    put(repo, "T-2", 2, at=10)
    issue(repo, "T-2", 2, 9)
    write_fix(repo, 1, at(5))
    ran(repo, "R-1", 6)  # ended before the record
    ran(repo, "R-2", 5)  # ended at the record: not after it
    ran(repo, "R-3", 3)
    ran(repo, "R-4", 2, origin="trial")
    ran(repo, "R-5", 1, exit_code=3)  # paused
    doc = filed(repo, "--json")
    one, two = ({r["fingerprint"]: r for r in doc["filed"]}[fp(n)] for n in (1, 2))
    assert one["runs_since"] == 1 and one["state"] == "fix_recorded"
    assert one["fix"] == {"recorded_at": at(5).isoformat(timespec="seconds"), "commit": COMMIT, "version": None}
    assert (one["sightings_since"], one["threads_since"]) == (0, 0)
    assert two["state"] == "no_fix_recorded"
    assert all(two[k] is None for k in ("fix", "runs_since", "sightings_since", "threads_since"))


def test_ffr_ac5_no_run_since_is_said_in_text_and_is_not_a_rate(repo: Path) -> None:  # FFR-AC5
    put(repo, "T-1", 1, at=10)
    issue(repo, "T-1", 1, 9)
    ran(repo, "R-1", 6)
    code, _, err = fix(repo, 1, "--commit", COMMIT)  # recorded now: nothing ended after it
    assert code == 0, err
    line = filed(repo).strip().splitlines()[1]
    assert "no run since" in line and "fix_recorded" in line
    assert filed(repo, "--json")["filed"][0]["runs_since"] == 0


def test_ffr_ac5_a_sighting_after_the_fix_by_a_real_run_is_a_recurrence(repo: Path) -> None:  # FFR-AC5
    put(repo, "T-1", 1, at=10)
    issue(repo, "T-1", 1, 9)
    put(repo, "T-1", 1, at=8)  # before the fix
    write_fix(repo, 1, at(5))
    for task, ended in (("R-1", 4), ("R-2", 3), ("R-3", 2)):
        ran(repo, task, ended)
    put(repo, "R-2", 1, at=3.5)
    put(repo, "R-2", 1, at=3.2)  # one real run saw it twice
    ran(repo, "X-1", 1, origin="trial")
    put(repo, "X-1", 1, at=1.5)  # a trial run saw it too: counted in `sightings`, not after the fix
    (rec,) = filed(repo, "--json")["filed"]
    assert rec["state"] == "seen_again_after_fix" and rec["runs_since"] == 3
    assert (rec["sightings_since"], rec["threads_since"], rec["sightings"], rec["threads"]) == (2, 1, 5, 3)
    assert "seen_again_after_fix" in filed(repo)


def test_ffr_ac6_no_host_no_canary_and_the_listing_writes_nothing(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # FFR-AC6; AC 7
    from tempergraph.cli import improve as cli_improve
    from tempergraph.improve import codehost

    calls: list[str] = []

    def host() -> Any:
        calls.append("host")
        raise AssertionError("no code host is built")

    monkeypatch.setattr(cli_improve, "_host", host)
    monkeypatch.setattr(codehost, "GhCodeHost", host)
    put(repo, "T-1", 1, at=10, request=CANARY, feedback=CANARY, notes=CANARY)
    issue(repo, "T-1", 1, 9)
    evidence = run_dir(state_root_path(repo), "demo", "T-1") / "evidence" / "record.json"
    evidence.parent.mkdir(parents=True, exist_ok=True)
    evidence.write_text(json.dumps({"request": CANARY, "feedback": CANARY, "notes": CANARY}))
    code, _, err = fix(repo, 1, "--commit", COMMIT, "--json")
    assert code == 0 and CANARY not in err
    assert CANARY not in fixes_file(repo).read_text(encoding="utf-8")
    code, text, err = fix(repo, 1, "--version", "1.2.3")
    assert code == 0 and CANARY not in str(text) + err
    before = hash_tree(state_root_path(repo))
    for argv in ((), ("--json",)):
        code, out, err = cli(repo, None, "improve", "filed", *argv)
        assert code == 0 and CANARY not in json.dumps(out) + err
    assert not calls and hash_tree(state_root_path(repo)) == before
