"""The files every thread's runs share in the state root and the home folder (LOS-B19, LOS-B20, LOS-AC6)."""

from __future__ import annotations

import re
from pathlib import Path

from tempergraph.executors.standins import standin
from tempergraph.store.layout import (
    SHARED_HOME_FILES,
    SHARED_STATE_ROOT_FILES,
    ensure_home,
    ensure_state_root,
    home_path,
    lock_path,
    run_dir,
    shared_file_in_home,
    shared_file_in_state_root,
    state_root_path,
)

from .conftest import DOCS, hash_tree
from .test_run import DRAFT, REVIEW, go, judge


def changed(before: dict[str, str], after: dict[str, str]) -> list[str]:
    """The files (not the folders) that differ between two `hash_tree` results."""
    return sorted(k for k in set(before) | set(after) if not k.endswith("/") and before.get(k) != after.get(k))


def own_to_the_thread(rel: str, root: Path, workflow: str = "demo", task: str = "T-1") -> bool:
    """A run folder of the thread and its lock files, which the list does not name."""
    path = root / rel
    lock = lock_path(root, workflow, task)
    return (run_dir(root, workflow, task) in path.parents or path in (lock, lock.with_suffix(".holder.json")))


def run_fixture(repo: Path, task: str = "T-1") -> None:
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge()])
    out = go(repo, ex, task=task)
    assert out.exit_code == 0, out.message


def test_a_fixture_run_writes_outside_its_run_folder_only_what_the_list_names(repo: Path) -> None:
    # LOS-AC6, AC 6
    root, home = ensure_state_root(state_root_path(repo)), ensure_home(home_path())
    before_root, before_home = hash_tree(root), hash_tree(home)
    run_fixture(repo)
    after_root, after_home = hash_tree(root), hash_tree(home)
    outside = [rel for rel in changed(before_root, after_root) if not own_to_the_thread(rel, root)]
    assert outside, "the run wrote nothing shared: the fixture shows nothing"
    assert [rel for rel in outside if not shared_file_in_state_root(rel)] == []
    shared_home = changed(before_home, after_home)
    assert shared_home and [rel for rel in shared_home if not shared_file_in_home(rel)] == []

    mid_root, mid_home = hash_tree(root), hash_tree(home)
    run_fixture(repo, task="T-2")  # a second run in the same folders keeps the result
    again = [rel for rel in changed(mid_root, hash_tree(root)) if not own_to_the_thread(rel, root)
             and not (root / rel).is_relative_to(run_dir(root, "demo", "T-2"))
             and (root / rel) != lock_path(root, "demo", "T-2")
             and (root / rel) != lock_path(root, "demo", "T-2").with_suffix(".holder.json")]
    assert [rel for rel in again if not shared_file_in_state_root(rel)] == []
    assert [rel for rel in changed(mid_home, hash_tree(home)) if not shared_file_in_home(rel)] == []


def test_a_first_run_on_an_empty_machine_writes_only_the_listed_home_files(repo: Path) -> None:  # LOS-AC6, AC 6
    root = ensure_state_root(state_root_path(repo))
    home = home_path()
    assert not home.exists()
    run_fixture(repo)
    written = changed({}, hash_tree(home))
    assert {"manifest.json", "machine.json", "request_key", "index.json"} <= set(written)
    assert [rel for rel in written if rel not in ("manifest.json", "machine.json", "request_key", "index.json")
            and not rel.startswith("stats/")] == []
    assert root.is_dir()


def test_a_step_with_a_check_preview_writes_its_ticket_only_where_the_list_says(repo: Path) -> None:
    # LOS-AC6, AC 6: the ticket file exists only while the attempt runs, so the tree is read from inside the session
    from . import test_self_check as sc

    root, home = ensure_state_root(state_root_path(repo)), ensure_home(home_path())
    before_root = hash_tree(root)
    seen: dict[str, list[str]] = {}

    class Reading(sc.Previewing):
        def run_step(self, req: object, sink: object) -> object:
            inside = changed(before_root, hash_tree(root))
            seen["inside"] = [rel for rel in inside if not own_to_the_thread(rel, root, "demo", "S-1")]
            return super().run_step(req, sink)  # type: ignore[arg-type]

    out = sc.go(repo, Reading(repo, calls=1))
    assert out.exit_code == 0, out.message
    tickets = [rel for rel in seen["inside"] if rel.startswith("tickets/")]
    assert len(tickets) == 1 and re.fullmatch(r"tickets/[0-9a-f]{32}\.json", tickets[0])
    assert [rel for rel in seen["inside"] if not shared_file_in_state_root(rel)] == []
    assert not list((root / "tickets").glob("*.json"))  # the file went with the attempt
    assert home.is_dir()


def test_the_matchers_name_request_key_and_tickets_by_place() -> None:  # LOS-AC6, AC 6
    assert shared_file_in_home("request_key")
    assert not shared_file_in_home("request_key.lock")  # an entry with no suffix has no lock name
    assert not shared_file_in_state_root("request_key")
    assert shared_file_in_state_root("tickets/" + "a" * 32 + ".json")
    assert not shared_file_in_home("tickets/" + "a" * 32 + ".json")


def test_the_matchers_accept_listed_files_and_the_files_beside_them() -> None:  # LOS-AC6, AC 6
    for rel in ("ledger.jsonl", "ledger.lock", ".ledger.jsonl.k3j2h1", "runs/aliases.json", "runs/.aliases.json.x1",
                "checkpoints/demo.sqlite", "checkpoints/demo.sqlite-wal", "locks/repository.lock",
                "locks/pull-request-read/demo.lock", "engine/envs/a/bin/python", "scratch/x", "improve/y/z",
                "filing-outbox.jsonl", "filing-bindings.json", "locks/repository.holder.json",
                "locks/.repository.holder.json.k3j2h1", "outside/demo/T-1/" + "a" * 40 + "/a.txt"):
        assert shared_file_in_state_root(rel), rel
    for rel in ("index.json", "index.lock", ".index.json.ab12", "manifest.json", "machine.json", "request_key",
                "stats/2026-01.jsonl",
                "supervision/a", "improve/tickets/t.json", "hooks/tickets/t.json", "outbox/a.jsonl", "fleet/a"):
        assert shared_file_in_home(rel), rel


def test_the_reports_ledger_is_a_shared_file_and_a_filing_changes_only_listed_files(tmp_path: Path) -> None:
    # LOS-AC6, AC 6
    from datetime import UTC, datetime

    from tempergraph.improve import filing, reports
    from tempergraph.improve.codehost import MemoryCodeHost

    from .test_filing import NOW, friction

    for rel in ("reports.jsonl", "reports.lock", ".reports.jsonl.k3j2h1"):
        assert shared_file_in_state_root(rel), rel
    assert not shared_file_in_state_root("reports.jsonl.bak")

    root = ensure_state_root(tmp_path / "state")
    host = MemoryCodeHost(clock=lambda: NOW)
    box = filing.Outbox.at(root)
    sent = filing.decide(friction(), [], "team/notes")
    before = hash_tree(root)
    results = filing.file([sent], host, box, now=NOW, issue_cap=3, home=tmp_path / "home")
    reports.record_filing(root, [sent], results, [], NOW, held=False, dry_run=False)
    held = filing.decide(friction(cause="other_cause", fingerprint="1111222233334444"), [], "team/notes")
    reports.record_filing(root, [held], [], [], datetime.now(UTC), held=True, dry_run=False)
    touched = changed(before, hash_tree(root))
    assert "reports.jsonl" in touched
    assert [rel for rel in touched if not shared_file_in_state_root(rel)] == []


def test_the_matchers_refuse_what_is_not_on_the_list() -> None:  # LOS-AC6, AC 6
    for rel in ("stray.txt", "runs/other.json", "runs/demo/T-1/run.jsonl", "locks/demo/T-1.lock",
                "locks/demo/T-1.holder.json", "locks/.migrate", "config/x.json", "manifest.json.bak",
                "ledger.jsonl.bak", "locks/repository.lock.d/x", "hooks/tickets/t.json", "request_key"):
        assert not shared_file_in_state_root(rel), rel
    for rel in ("stray.txt", "runs/aliases.json", "hooks/other.json", "improve/other.json", "index.json.bak",
                "stats", "tickets/t.json", "request_key.lock"):
        assert not shared_file_in_home(rel), rel


def test_the_matchers_name_the_files_of_the_machines_turn() -> None:  # LOS-AC6, AC 5
    for rel in ("locks/command-turn/turn.json", "locks/command-turn/turn.lock", "locks/command-turn/turn.tmp"):
        assert shared_file_in_home(rel), rel
    assert not shared_file_in_home("locks/other/turn.json")
    assert not shared_file_in_state_root("locks/command-turn/turn.json")


def test_taking_and_giving_up_the_turn_changes_only_listed_home_files(tmp_path: Path) -> None:  # LOS-AC6, AC 5
    from tempergraph.run import command_turn

    home = ensure_home(tmp_path / "home")
    before = hash_tree(home)
    turn = command_turn.acquire(home, "demo/T-1", tmp_path / "run.lock", "make test", 5)
    assert turn.state == "taken" and turn.token
    command_turn.release(home, turn.token)
    touched = changed(before, hash_tree(home))
    assert touched and [rel for rel in touched if not shared_file_in_home(rel)] == []
    assert any(rel.startswith("locks/command-turn/") for rel in touched)


def test_the_matchers_name_the_queue_file_of_the_machines_turn_and_a_wait_changes_only_listed_files(
        tmp_path: Path) -> None:  # LOS-AC6
    from tempergraph.durability.lock import RunLock
    from tempergraph.run import command_turn

    for rel in ("locks/command-turn/queue.json", "locks/command-turn/queue.tmp"):
        assert shared_file_in_home(rel), rel
    assert not shared_file_in_home("locks/other/queue.json")
    home = ensure_home(tmp_path / "home")
    holder = RunLock(tmp_path / "holder.lock").acquire()
    try:
        held = command_turn.try_acquire(home, "demo/T-0", holder.path, "make test")
        assert held is not None
        before = hash_tree(home)
        spent = command_turn.acquire(home, "demo/T-1", tmp_path / "run.lock", "make test", 1)
        assert spent.state == "spent"
        touched = changed(before, hash_tree(home))
        assert [rel for rel in touched if not shared_file_in_home(rel)] == []
    finally:
        holder.release()


def written_entries(heading: str) -> set[str]:
    """The code-span paths of the `WHEN` sentence of one behaviour of the observability store spec."""
    text = (DOCS / "specs" / "local-observability-store.spec.md").read_text(encoding="utf-8")
    section = text.split(f"### {heading} ", 1)[1].split("\n- GIVEN", 1)[0]
    return set(re.findall(r"`([^`]+)`", section))


def test_the_list_holds_the_entries_the_spec_writes() -> None:  # LOS-AC6, AC 6
    # The checkpoint database is named in words by LOS-B19 ("its workflow's checkpoint database and write-ahead log
    # files"), so its folder is the one entry that no code span carries.
    assert set(SHARED_STATE_ROOT_FILES) == written_entries("LOS-B19") | {"checkpoints/"}
    assert set(SHARED_HOME_FILES) == written_entries("LOS-B20")
    assert len(set(SHARED_STATE_ROOT_FILES)) == len(SHARED_STATE_ROOT_FILES)
    assert len(set(SHARED_HOME_FILES)) == len(SHARED_HOME_FILES)
