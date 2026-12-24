"""The reading verb `improve defects` and the per-run figure of `report --loop` (PPD-AC6, PPD-AC7; task le1 AC 2,
AC 7)."""

from __future__ import annotations

import json
import time
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from tempergraph.executors.standins import standin
from tempergraph.improve import defect_figures, defects
from tempergraph.store.layout import state_root_path

from .conftest import hash_tree
from .test_cli import cli
from .test_improve_filed import ran

NOW = datetime.now(UTC)


def put(repo: Path, thread: str, criterion: str = "c-file", *, writer: str = "person", severity: str = "noted",
        decidable: str = "yes", kind: str = "stray_file", minutes: int = 0, withdrawn: bool = False) -> str:
    """One record line written straight into the store (a thread need not exist)."""
    root = state_root_path(repo)
    rid = uuid.uuid4().hex[:12]
    at = (NOW - timedelta(minutes=minutes)).isoformat(timespec="seconds")
    rows = [{"kind": defects.KIND, "schema_version": 1, "id": rid, "thread": thread, "workflow": "demo",
             "unit": "draft", "criterion": criterion, "defect_kind": kind, "severity": severity,
             "decidable": decidable, "fix_commit": None, "writer": writer, "recorded_at": at}]
    if withdrawn:
        rows.append({"kind": defects.WITHDRAWN, "schema_version": 1, "record": rid, "recorded_at": at})
    path = root / defects.STORE
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write("".join(json.dumps(r) + "\n" for r in rows))
    return rid


def read(repo: Path, *argv: str) -> Any:
    code, doc, err = cli(repo, None, "improve", "defects", *argv)
    assert code == 0, err
    return doc


def figure(repo: Path) -> dict[str, Any]:
    code, doc, err = cli(repo, None, "report", "--loop", "--json")
    assert code == 0, err
    return next(w for w in doc["workflows"] if w["workflow"] == "demo")["defect_records"]  # type: ignore[no-any-return]


@pytest.fixture(autouse=True)
def finished(repo: Path) -> None:
    ran(repo, "T-1", 2)


def test_ppd_ac6_the_listing_shows_a_thread_oldest_first_with_marks_and_notes(repo: Path) -> None:  # PPD-AC6, AC 2
    root = state_root_path(repo)
    first = put(repo, "demo/T-1", minutes=30, withdrawn=True)
    second = put(repo, "demo/T-1", writer="agent", minutes=10)
    put(repo, "demo/T-2", minutes=5)
    notes = root / defects.NOTES
    notes.write_text(json.dumps({"kind": "defect_note", "id": second, "note": "NOTE-TEXT"}) + "\n", encoding="utf-8")
    doc = read(repo, "demo/T-1", "--json")
    assert doc["schema_version"] == 1 and doc["count"] == 2
    assert doc["writer"] == {"person": 1, "agent": 1}  # the withdrawn record is counted
    assert read(repo, "demo/T-1").splitlines()[0] == "demo/T-1: 2 records (person 1, agent 1)"
    assert [r["id"] for r in doc["records"]] == [first, second]
    assert [r["withdrawn"] for r in doc["records"]] == [True, False]
    rec = doc["records"][1]
    assert (rec["unit"], rec["criterion"], rec["defect_kind"], rec["severity"], rec["decidable"], rec["writer"],
            rec["fix_commit"], rec["note"]) == ("draft", "c-file", "stray_file", "noted", "yes", "agent", None,
                                                "NOTE-TEXT")
    assert rec["recorded_at"] and doc["records"][0]["note"] is None
    text = read(repo, "demo/T-1")
    assert isinstance(text, str) and first in text and second in text and "withdrawn" in text and "NOTE-TEXT" in text
    ran(repo, "T-9", 2)  # a thread with no record
    none = read(repo, "demo/T-9", "--json")
    assert none["count"] == 0 and none["records"] == [] and none["writer"] == {"person": 0, "agent": 0}
    assert "0 records (person 0, agent 0)" in read(repo, "demo/T-9")
    code, _, err = cli(repo, None, "improve", "defects", "demo/zz-none")
    assert code == 2 and "zz-none" in err


def test_ppd_ac6_the_table_orders_criteria_and_splits_the_counts(repo: Path) -> None:  # PPD-AC6, AC 2
    for _ in range(3):
        put(repo, "demo/T-1", "c1")
    put(repo, "demo/T-1", "c1", writer="agent", severity="blocked_merge", decidable="no")
    put(repo, "demo/T-1", "c2")
    put(repo, "demo/T-1", "c2", withdrawn=True)  # not counted
    put(repo, "demo/removed", "c3")  # its thread is not in the state root
    put(repo, "demo/T-1", "none", minutes=1)
    put(repo, "demo/T-1", "a-first", minutes=1)
    doc = read(repo, "--workflow", "demo", "--json")
    assert doc["schema_version"] == 1 and doc["workflow"] == "demo"
    rows = doc["criteria"]
    assert [r["criterion"] for r in rows] == ["c1", "a-first", "c2", "c3", "none"]
    assert [r["count"] for r in rows] == [4, 1, 1, 1, 1]
    c1 = rows[0]
    assert c1["writer"] == {"person": 3, "agent": 1}
    assert c1["severity"]["noted"] == 3 and c1["severity"]["blocked_merge"] == 1
    assert c1["decidable"]["yes"] == 3 and c1["decidable"]["no"] == 1
    text = read(repo, "--workflow", "demo")
    assert text.index("c1") < text.index("c2") < text.index("c3")


def test_ppd_ac7_the_per_run_figure_counts_records_of_runs_inside_the_window(repo: Path) -> None:  # PPD-AC7, AC 7
    for i in range(2, 41):
        ran(repo, f"R-{i}", 2)  # with T-1 that is 40 real runs finished inside the window
    ran(repo, "T-old", 90)
    for i in range(12):
        put(repo, f"demo/R-{i + 2}" if i else "demo/T-1", writer="person" if i < 7 else "agent")
    put(repo, "demo/T-old")  # names a run finished before the window
    put(repo, "demo/R-3", withdrawn=True)  # withdrawn
    fig = figure(repo)
    assert fig == {"value": 0.3, "records": 12, "person": 7, "agent": 5, "runs": 40, "not_derived": None}
    code, out, err = cli(repo, None, "report", "--loop")
    assert code == 0, err
    assert "defect records: 0.3 per run (12 records, 7 person, 5 agent, 40 runs)" in out


def test_ppd_ac7_no_real_run_inside_the_window_is_not_enough_runs(repo: Path) -> None:  # PPD-AC7, AC 7
    ran(repo, "T-old", 90)
    (state_root_path(repo) / "runs" / "demo" / "T-1" / "run.jsonl").unlink()
    put(repo, "demo/T-old")
    fig = figure(repo)
    assert fig["value"] is None and fig["not_derived"] == "not enough runs"
    code, out, _ = cli(repo, None, "report", "--loop")
    assert code == 0 and "not enough runs (0 records, 0 person, 0 agent)" in out


def test_ppd_ac7_reading_asks_no_host_starts_no_session_and_writes_nothing(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # PPD-AC7, AC 7
    from tempergraph.improve import child

    def refuse(*_a: Any, **_k: Any) -> None:
        raise AssertionError("a code host was asked")

    monkeypatch.setattr(child, "GhCodeHost", refuse)
    put(repo, "demo/T-1")
    put(repo, "demo/T-1", "c2", writer="agent")
    root = state_root_path(repo)
    before = hash_tree(root)
    ex = standin("claude", steps=[], judges=[])  # fails on any call
    for argv in (("improve", "defects", "demo/T-1"), ("improve", "defects", "demo/T-1", "--json"),
                 ("improve", "defects", "--workflow", "demo"), ("improve", "defects", "--workflow", "demo", "--json"),
                 ("report", "--loop"), ("report", "--loop", "--json")):
        code, _, err = cli(repo, ex, *argv)
        assert code == 0, err
    assert hash_tree(root) == before


def test_ppd_ac7_each_reading_ends_within_five_seconds_on_a_full_store(repo: Path) -> None:  # PPD-AC7, AC 7
    for i in range(600):
        ran(repo, f"B-{i}", 2)
    root = state_root_path(repo)
    store = root / defects.STORE
    store.parent.mkdir(parents=True, exist_ok=True)
    at = NOW.isoformat(timespec="seconds")
    lines = [json.dumps({"kind": defects.KIND, "schema_version": 1, "id": f"id{i:05d}", "thread": f"demo/B-{i % 600}",
                         "workflow": "demo", "unit": "draft", "criterion": f"c{i % 25}", "defect_kind": "stray_file",
                         "severity": "noted", "decidable": "yes", "fix_commit": None,
                         "writer": "person" if i % 2 else "agent", "recorded_at": at}) for i in range(400)]
    store.write_text("\n".join(lines) + "\n", encoding="utf-8")
    since = NOW - timedelta(days=30)
    for run in (lambda: defect_figures.table(root, "demo"), lambda: defect_figures.listing(root, "demo/B-1"),
                lambda: defect_figures.per_run(root, "demo", since)):
        start = time.monotonic()
        run()
        assert time.monotonic() - start < 5
    fig = defect_figures.per_run(root, "demo", since)
    assert fig["records"] == 400 and fig["runs"] == 601


def test_ppd_ac6_a_thread_whose_folder_was_removed_still_lists_its_records(repo: Path) -> None:  # PPD-AC6, PPD-B10
    import shutil

    from tempergraph.store.layout import run_dir, state_root_path

    put(repo, "demo/T-1", minutes=5)
    shutil.rmtree(run_dir(state_root_path(repo), "demo", "T-1"))
    code, doc, err = cli(repo, None, "improve", "defects", "demo/T-1", "--json")
    assert code == 0, err
    assert doc["count"] == 1 and doc["writer"] == {"person": 1, "agent": 0}
    code, _, err = cli(repo, None, "improve", "defects", "demo/zz-never")  # no folder and no record: refused
    assert code == 2


def test_ppd_ac7_a_record_of_a_trial_run_is_counted_in_no_per_run_figure(repo: Path) -> None:  # PPD-AC7, PPD-B12
    ran(repo, "T-trial", 2, origin="trial")  # no real run: not in the figure's runs, nor its records
    put(repo, "demo/T-trial")
    put(repo, "demo/T-1")
    fig = figure(repo)
    assert fig["runs"] == 1 and fig["records"] == 1 and fig["value"] == 1.0
