"""The last gate decisions of a thread, `why <thread> --decisions [--last n]` (LGD-B1 to LGD-B7; LGD-AC1 to LGD-AC4)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.executors.standins import standin
from tempergraph.store.layout import run_dir, state_root_path

from .test_cli import cli
from .test_run import DRAFT, REVIEW, go, judge, verdict_block


def _hashes(root: Path) -> dict[str, str]:
    return {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(root.rglob("*")) if p.is_file()}


def _written(repo: Path, task: str, recs: list[dict[str, Any]]) -> str:
    d = run_dir(state_root_path(repo), "demo", task)
    d.mkdir(parents=True, exist_ok=True)
    (d / "run.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs), encoding="utf-8")
    return f"demo/{task}"


def _attempts(n: int) -> list[dict[str, Any]]:
    """`n` attempts of unit `draft`, each failing its check on `c1`, judged with a blocker on `c3` and retried."""
    recs: list[dict[str, Any]] = [{"seq": 1, "kind": "run_started", "ts": "2026-12-01T10:00:00Z", "segment": 0}]
    seq = 2
    for i in range(1, n + 1):
        ts = f"2026-12-01T10:{i:02d}:00Z"
        recs += [
            {"seq": seq, "kind": "attempt_start", "ts": ts, "unit": "draft", "attempt": i, "session_key": f"s{i}",
             "session_kind": "step"},
            {"seq": seq + 1, "kind": "check", "ts": ts, "unit": "draft", "attempt": i, "result": "FAIL",
             "failed": ["c1"]},
            {"seq": seq + 2, "kind": "judgement", "ts": ts, "unit": "draft", "attempt": i,
             "statuses": [{"n": 1, "id": "c3", "status": "UNMET"}], "blockers": ["c3"]},
            {"seq": seq + 3, "kind": "gate", "ts": ts, "unit": "draft", "verdict": "RETRY", "token": "RETRY",
             "route_target": "draft"}]
        seq += 4
    return recs


def _gates_of_detail(repo: Path, thread: str) -> list[tuple[str, Any, str, str | None]]:
    code, doc, err = cli(repo, None, "status", "--detail", thread, "--json")
    assert code == 0, err
    found = []
    for unit in doc["units"]:
        for visit in unit["visits"]:
            for att in visit["attempts"]:
                if att.get("gate"):
                    found.append((unit["name"], att["attempt"], att["gate"]["verdict"], att["gate"]["route_target"]))
    return found


def test_lgd_ac1_decisions_of_a_real_run_come_newest_first_as_status_detail_gives_them(repo: Path) -> None:  # LGD-AC1
    ex = standin("claude", steps=[DRAFT, DRAFT, REVIEW, DRAFT, REVIEW],
                 judges=[judge(verdict_block("UNMET")), judge(), judge(verdict_block("UNMET", defect_in="notes")),
                         judge(), judge(verdict_block("UNVERIFIABLE"))])
    assert go(repo, ex).exit_code == 3
    code, doc, err = cli(repo, None, "why", "demo/T-1", "--decisions", "--json", "--last", "10")
    assert code == 0, err
    got = [(d["unit"], d["attempt"], d["verdict"], d["went_to"]) for d in doc["decisions"]]
    assert len(got) == 5 and got[0][0] == "review"  # the pause at review first
    assert {v for _, _, v, _ in got} >= {"RETRY", "BACK"}
    assert sorted(got, key=str) == sorted(_gates_of_detail(repo, "demo/T-1"), key=str)
    code, text, err = cli(repo, None, "why", "demo/T-1", "--decisions", "--last", "10")
    assert code == 0, err
    assert str(text).index("review") < str(text).index("draft")


def test_lgd_ac1_a_blocker_without_a_recorded_text_is_its_id_alone_and_failed_ids_come_from_check_and_judge(
        repo: Path) -> None:  # LGD-AC1
    thread = _written(repo, "T-3", _attempts(1))
    code, doc, err = cli(repo, None, "why", thread, "--decisions", "--json")
    assert code == 0, err
    (only,) = doc["decisions"]
    assert only["failed"] == ["c1", "c3"] and only["blockers"] == ["c3"]
    assert only["unit"] == "draft" and only["attempt"] == 1 and only["verdict"] == "RETRY"


def test_lgd_ac1_a_thread_with_no_decision_says_so_and_exits_0(repo: Path) -> None:  # LGD-AC1
    thread = _written(repo, "T-0", _attempts(0))
    code, text, err = cli(repo, None, "why", thread, "--decisions")
    assert code == 0, err
    assert "no gate decision" in str(text) and "--full" not in str(text)
    code, doc, _ = cli(repo, None, "why", thread, "--decisions", "--json")
    assert code == 0 and doc["decisions"] == [] and doc["left_out"] == 0


def test_lgd_ac2_five_of_seven_decisions_a_left_out_line_and_the_full_command_last(repo: Path) -> None:  # LGD-AC2, AC 5
    thread = _written(repo, "T-7", _attempts(7))
    code, text, err = cli(repo, None, "why", thread, "--decisions")
    assert code == 0, err
    lines = [ln for ln in str(text).splitlines() if ln.strip()]
    left = [i for i, ln in enumerate(lines) if "--last" in ln]
    assert len(left) == 1 and "2" in lines[left[0]]
    assert f"tempergraph why {thread} --full" in lines[-1] and left[0] < len(lines) - 1
    assert str(text).count("#") == 5 or sum(1 for ln in lines if "draft" in ln) == 5
    code, text7, _ = cli(repo, None, "why", thread, "--decisions", "--last", "7")
    assert code == 0
    assert not [ln for ln in str(text7).splitlines() if "--last" in ln]
    assert str(text7).splitlines()[-1].count(f"tempergraph why {thread} --full") == 1
    code, two, _ = cli(repo, None, "why", thread, "--decisions", "--last", "2", "--json")
    assert [d["attempt"] for d in two["decisions"]] == [7, 6] and two["left_out"] == 5


def test_lgd_ac3_the_json_document_has_schema_version_first_and_the_stated_names(repo: Path) -> None:  # LGD-AC3
    thread = _written(repo, "T-7", _attempts(7))
    code, doc, err = cli(repo, None, "why", thread, "--decisions", "--json")
    assert code == 0, err
    assert list(doc)[0] == "schema_version" and doc["thread_id"] == thread
    assert len(doc["decisions"]) == 5 and doc["left_out"] == 2
    assert [d["attempt"] for d in doc["decisions"]] == [7, 6, 5, 4, 3]
    assert set(doc["decisions"][0]) == {"unit", "attempt", "verdict", "failed", "blockers", "went_to"}


@pytest.mark.parametrize(("argv", "named"), [
    (("--last", "3"), ("--last",)),
    (("--decisions", "--full"), ("--decisions", "--full")),
    (("--decisions", "--last", "0"), ("--last",)),
    (("--decisions", "--last", "two"), ("--last",)),
    (("--decisions", "--last", "-1"), ("--last",)),
])
def test_lgd_ac4_options_that_do_not_fit_exit_2_naming_them_and_change_nothing(
        repo: Path, argv: tuple[str, ...], named: tuple[str, ...]) -> None:  # LGD-AC4
    thread = _written(repo, "T-7", _attempts(7))
    before = _hashes(state_root_path(repo))
    code, _, err = cli(repo, None, "why", thread, *argv)
    assert code == 2
    assert all(name in err for name in named), err
    assert _hashes(state_root_path(repo)) == before


def test_lgd_ac5_a_thread_that_does_not_exist_is_refused_not_told_it_made_no_decision(repo: Path) -> None:  # LGD-AC5
    _written(repo, "T-1", _attempts(1))
    before = _hashes(state_root_path(repo))
    code, out, err = cli(repo, None, "why", "demo/T-9", "--decisions")
    assert code == 2 and "demo/T-9" in err and "no gate decision" not in str(out)
    assert _hashes(state_root_path(repo)) == before
