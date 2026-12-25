"""What a mute holds back: sightings kept, listed by `improve mutes` and `report --loop` (MUT-AC1 to MUT-AC4; task dc1 AC 6).

Every test drives the filing against a memory code host over a scratch state root; the listings are read back through
the verbs, never through a private name.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from tempergraph.cli import improve as cli_improve
from tempergraph.improve import filing, mutes
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.store.layout import state_root_path

from .test_loop_event_reports import CANARY, REPO, d, file_all, seed_closed
from .test_loop_report_reads import run

SIGHTINGS = ("improve", "muted-sightings.jsonl")


def sightings(root: Path) -> list[dict[str, Any]]:
    path = root.joinpath(*SIGHTINGS)
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines()] if path.is_file() else []


def key_of(cause: str) -> str:
    return filing.cause_key(d(cause, 1, None).candidate.finding)


def seen_findings(root: Path, versions: dict[str, str]) -> None:
    """The findings the workflow recorded before the close, by thread and version (the versions of MUT-B4)."""
    for task, version in versions.items():
        folder = root / "runs" / "demo" / task
        folder.mkdir(parents=True, exist_ok=True)
        f = {"kind": "finding", "thread": f"demo/{task}", "workflow": "demo", "workflow_version": version,
             "unit": "u", "cause": "retry_burst", "class": "fault", "side": "workflow", "count": 1,
             "fingerprint": f"{task:0>16}", "at": "2020-01-01T00:00:00+00:00"}
        (folder / "findings.json").write_text(json.dumps({"schema_version": 1, "thread": f"demo/{task}",
                                                          "findings": [f]}), encoding="utf-8")


def test_mut_ac1_each_muted_filing_keeps_a_sighting_of_ids_and_times_only(tmp_path: Path) -> None:  # MUT-AC1; AC 6
    host = MemoryCodeHost()
    seed_closed(host, d("judge_blocked:c1", 1, None), days=5)
    for _ in range(3):
        file_all(host, tmp_path, d("judge_blocked:c1", 1, None))
    kept = sightings(tmp_path)
    assert len(kept) == 3 and len(host.issues) == 1 and not host.comments
    for s in kept:
        assert s["cause_key"] == key_of("judge_blocked:c1") and s["repo"] == REPO and s["issue"] == 1
        assert s["workflow"] == "demo" and s["workflow_version"] == "v1" and s["units"] == ["u"]
        assert s["closed_at"] and s["at"]
    assert CANARY not in tmp_path.joinpath(*SIGHTINGS).read_text(encoding="utf-8")


def test_mut_ac1_a_dry_run_keeps_no_sighting(tmp_path: Path) -> None:  # MUT-AC1; AC 6
    host = MemoryCodeHost()
    seed_closed(host, d("judge_blocked:c1", 1, None), days=5)
    file_all(host, tmp_path, d("judge_blocked:c1", 1, None), dry_run=True)
    assert sightings(tmp_path) == []


def test_mut_ac1_a_muted_group_keeps_one_sighting_under_the_leading_cause_with_every_unit(tmp_path: Path) -> None:
    # MUT-AC1; AC 6
    host = MemoryCodeHost()
    seed_closed(host, d("judge_blocked:c1", 1, None), days=5)
    file_all(host, tmp_path, d("judge_blocked:c1", 1, [9], unit="u1"), d("trip_back:a", 2, [9], unit="u2"),
             d("no_change", 3, [9], unit="u3"))
    (one,) = sightings(tmp_path)
    assert one["cause_key"] == key_of("judge_blocked:c1") and sorted(one["units"]) == ["u1", "u2", "u3"]


def test_mut_ac1_a_waiting_create_dropped_as_muted_keeps_its_sighting(tmp_path: Path) -> None:  # MUT-AC1; AC 6
    file_all(MemoryCodeHost(down=True), tmp_path, d("judge_blocked:c1", 1, None))  # the create waits
    host = MemoryCodeHost()
    seed_closed(host, d("judge_blocked:c1", 1, None), days=5)
    got = file_all(host, tmp_path)
    assert [r["op"] for r in got] == ["outbox_dropped"] and got[0]["reason"] == "muted"
    (one,) = sightings(tmp_path)
    assert one["cause_key"] == key_of("judge_blocked:c1") and one["issue"] == 1 and one["units"] == ["u"]


def two_mutes(root: Path) -> None:
    host = MemoryCodeHost()
    seed_closed(host, d("judge_blocked:c1", 1, None), days=5)
    seed_closed(host, d("judge_blocked:c2", 2, None), days=25)
    for n, cause in ((1, "judge_blocked:c1"), (2, "judge_blocked:c2")):
        file_all(host, root, d(cause, n, None))
    file_all(host, root, d("judge_blocked:c1", 1, None))


def test_mut_ac2_the_listing_has_each_running_mute_and_omits_an_ended_one(tmp_path: Path) -> None:  # MUT-AC2; AC 6
    two_mutes(tmp_path)
    now = datetime.now(UTC)
    rows = mutes.listing(tmp_path, now)
    assert {r["cause_key"]: (r["issue"], r["sightings"]) for r in rows} == {
        key_of("judge_blocked:c1"): (1, 2), key_of("judge_blocked:c2"): (2, 1)}
    assert all(r["since"] and r["versions"] == ["v1"] for r in rows)
    later = mutes.listing(tmp_path, now + timedelta(days=10))  # the second close is 35 days old: its mute ended
    assert [r["cause_key"] for r in later] == [key_of("judge_blocked:c1")]
    assert mutes.listing(tmp_path / "none", now) == []


def test_mut_ac2_the_verb_prints_the_rows_and_asks_no_code_host(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # MUT-AC2; AC 6
    def no_host() -> Any:
        raise AssertionError("the verb called the code host")

    monkeypatch.setattr(cli_improve, "_host", no_host)
    code, out, err = run(repo, "improve", "mutes", "--json")
    assert code == 0 and json.loads(out)["mutes"] == [], err
    code, text, err = run(repo, "improve", "mutes")
    assert code == 0, err
    two_mutes(state_root_path(repo))
    code, out, err = run(repo, "improve", "mutes", "--json")
    assert code == 0, err
    assert sorted(r["cause_key"] for r in json.loads(out)["mutes"]) == sorted(
        [key_of("judge_blocked:c1"), key_of("judge_blocked:c2")])
    code, text, err = run(repo, "improve", "mutes")
    assert code == 0 and key_of("judge_blocked:c1") in text, err


def test_mut_ac3_the_loop_report_lists_the_same_rows_under_their_workflow(repo: Path) -> None:  # MUT-AC3; AC 6
    root = state_root_path(repo)
    seen_findings(root, {"T-1": "v1"})
    two_mutes(root)
    code, out, err = run(repo, "report", "--loop", "all", "--json")
    assert code == 0, err
    (w,) = [w for w in json.loads(out)["workflows"] if w["workflow"] == "demo"]
    code, listed, err = run(repo, "improve", "mutes", "--json")
    assert w["mutes"] == json.loads(listed)["mutes"] and len(w["mutes"]) == 2
    code, text, err = run(repo, "report", "--loop", "all")
    assert code == 0 and key_of("judge_blocked:c2") in text, err


def test_mut_ac4_a_version_first_seen_after_the_close_is_marked_and_named(tmp_path: Path) -> None:  # MUT-AC4; AC 6
    seen_findings(tmp_path, {"T-1": "v1"})
    host = MemoryCodeHost()
    seed_closed(host, d("judge_blocked:c1", 1, None), days=5)
    seed_closed(host, d("judge_blocked:c2", 2, None), days=5)
    file_all(host, tmp_path, d("judge_blocked:c1", 1, None))  # in v1, which the workflow held before the close
    newer = d("judge_blocked:c2", 2, None)
    newer.candidate.finding["workflow_version"] = "v2"  # type: ignore[index]
    file_all(host, tmp_path, newer)
    by = {r["cause_key"]: r for r in mutes.listing(tmp_path, datetime.now(UTC))}
    assert by[key_of("judge_blocked:c1")]["newer_version"] is None
    assert by[key_of("judge_blocked:c2")]["newer_version"] == "v2"


def test_mut_ac5_a_mute_only_the_loop_logs_know_is_listed_as_not_recorded(tmp_path: Path) -> None:  # MUT-AC5
    now = datetime.now(UTC)
    log = tmp_path / "runs" / "demo" / "T-1"
    log.mkdir(parents=True)
    url = "https://github.com/team/notes/issues/7"
    old = {"ts": (now - timedelta(days=60)).isoformat(), "kind": "loop_result", "op": "muted", "url": url,
           "cause_key": "c" * 16}
    rows = [{**old, "ts": (now - timedelta(days=2)).isoformat()}, {**old, "ts": (now - timedelta(days=1)).isoformat()},
            old, {**old, "url": "https://github.com/team/notes/issues/8", "ts": (now - timedelta(days=60)).isoformat()}]
    (log / "loop.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    (row,) = mutes.listing(tmp_path, now)
    assert (row["issue"], row["sightings"], row["since"], row["versions"]) == (7, 2, "not recorded", [])
    assert "closed not recorded" in mutes.line(row)
