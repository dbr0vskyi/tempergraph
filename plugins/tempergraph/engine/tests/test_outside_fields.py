"""The fields of a source's run and what reads them (OCR-B14 to OCR-B17, TRN-B25, CLRD-B2)."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from tempergraph import git as gitmod
from tempergraph.run import checks as checkmod
from tempergraph.run import recorded
from tempergraph.run.commands import CommandRun, ResolvedCommand

ARGV = ("make", "check")
WORDS = {"answered", "no base commit", "source program changed", "no base layout", "not asked", "unavailable", "unreadable", "other command", "not finished", "commit unknown",
         "tree differs", "other commit", "changed while asked"}


def _answered() -> CommandRun:
    return CommandRun(argv=ARGV, exit_code=1, finished=True, reused=True, duration_s=12.0, source="elsewhere",
                      outside_result="answered", commit_asked="a" * 40, reported_s=11.5)


def test_ocr_ac11_a_run_writes_and_reads_its_source_fields_only_when_it_has_them() -> None:  # OCR-AC11 (OCR-B17)
    doc = _answered().to_json()
    assert (doc["source"], doc["outside_result"], doc["commit_asked"], doc["reported_s"]) == (
        "elsewhere", "answered", "a" * 40, 11.5)
    back = checkmod.command_run_from(json.loads(json.dumps(doc)))
    assert (back.source, back.outside_result, back.commit_asked, back.reported_s) == (
        "elsewhere", "answered", "a" * 40, 11.5)
    plain = CommandRun(argv=ARGV, exit_code=0, finished=True).to_json()
    assert not {"source", "outside_result", "commit_asked", "reported_s"} & plain.keys()  # OCR-AC2: no new field
    again = checkmod.command_run_from(plain)
    assert again.source is None and again.outside_result == "" and again.reported_s is None


def test_ocr_ac11_the_check_entry_holds_the_fields_of_a_call_left_to_a_source() -> None:  # OCR-AC11 (OCR-B17), AC 8
    answered = _answered().to_json()
    fell = CommandRun(argv=ARGV, exit_code=1, finished=True, source="elsewhere", outside_result="tree differs",
                      commit_asked="b" * 40).to_json()
    unasked = CommandRun(argv=ARGV, exit_code=1, finished=True, source="elsewhere",
                         outside_result="not asked").to_json()
    none = CommandRun(argv=ARGV, exit_code=1, finished=True).to_json()
    entries, count, _ = checkmod.command_entries([answered, fell, unasked, none])
    assert count == 4
    a, f, u, n = entries
    assert a["state"] == "reused" and (a["source"], a["outside_result"], a["commit_asked"], a["reported_s"]) == (
        "elsewhere", "answered", "a" * 40, 11.5)
    assert f["state"] == "run" and (f["source"], f["commit_asked"], f["outside_result"]) == (
        "elsewhere", "b" * 40, "tree differs") and "reported_s" not in f
    assert u["state"] == "run" and u["source"] == "elsewhere" and u["outside_result"] == "not asked"
    assert "commit_asked" not in u
    assert not {"source", "outside_result", "commit_asked", "reported_s"} & n.keys()
    assert all(e["outside_result"] in WORDS for e in entries if "outside_result" in e)
    assert "tail" not in json.dumps(entries) and "output" not in json.dumps(entries)


def test_oss_ac3_the_reason_no_room_is_written_only_when_set_read_back_and_shown_by_the_entry() -> None:
    # OSS-AC3 (OSS-B2, OCR-B17)
    cut = CommandRun(argv=ARGV, exit_code=1, finished=True, source="elsewhere", outside_result="not asked",
                     outside_reason="no room").to_json()
    assert cut["outside_reason"] == "no room"
    assert checkmod.command_run_from(json.loads(json.dumps(cut))).outside_reason == "no room"
    plain = CommandRun(argv=ARGV, exit_code=1, finished=True).to_json()
    answered = _answered().to_json()
    assert "outside_reason" not in plain and "outside_reason" not in answered
    assert checkmod.command_run_from(plain).outside_reason == ""
    c, p, a = checkmod.command_entries([cut, plain, answered])[0]
    assert (c["outside_result"], c["outside_reason"]) == ("not asked", "no room") and "commit_asked" not in c
    assert "outside_reason" not in p and "outside_reason" not in a


def test_oss_ac4_the_three_numbers_of_a_cut_call_are_written_only_when_set_read_back_and_shown_by_the_entry() -> None:
    # OSS-AC4 (OSS-B3, OCR-B17), AC 3
    known = CommandRun(argv=ARGV, exit_code=1, finished=True, source="elsewhere", outside_result="unavailable",
                       commit_asked="b" * 40, bound_s=300.0, usual_s=300.0, used_s=301.0).to_json()
    unknown = CommandRun(argv=ARGV, exit_code=1, finished=True, source="elsewhere", outside_result="unavailable",
                         commit_asked="b" * 40, bound_s=60.0, usual_s=None, used_s=61.5).to_json()
    assert (known["bound_s"], known["usual_s"], known["used_s"]) == (300.0, 300.0, 301.0)
    assert (unknown["bound_s"], unknown["used_s"]) == (60.0, 61.5) and "usual_s" in unknown
    assert unknown["usual_s"] is None  # null is kept
    back = checkmod.command_run_from(json.loads(json.dumps(unknown)))
    assert (back.bound_s, back.usual_s, back.used_s) == (60.0, None, 61.5)
    assert checkmod.command_run_from(json.loads(json.dumps(known))).usual_s == 300.0
    answered = _answered().to_json()
    unasked = CommandRun(argv=ARGV, exit_code=1, finished=True, source="elsewhere", outside_result="not asked",
                         outside_reason="no room").to_json()
    plain = CommandRun(argv=ARGV, exit_code=1, finished=True).to_json()
    for doc in (answered, unasked, plain):
        assert not {"bound_s", "usual_s", "used_s"} & doc.keys()
    assert (checkmod.command_run_from(plain).bound_s, checkmod.command_run_from(plain).used_s) == (None, None)
    k, u, a, s, p = checkmod.command_entries([known, unknown, answered, unasked, plain])[0]
    assert (k["bound_s"], k["usual_s"], k["used_s"]) == (300.0, 300.0, 301.0)
    assert (u["bound_s"], u["usual_s"], u["used_s"]) == (60.0, None, 61.5)
    for entry in (a, s, p):
        assert not {"bound_s", "usual_s", "used_s"} & entry.keys()


def test_osoac15_isolation_is_written_only_when_set_read_back_and_shown_by_the_entry() -> None:  # OSO-AC15, AC 7
    started = CommandRun(argv=ARGV, exit_code=1, finished=True, source="elsewhere", outside_result="unavailable",
                         commit_asked="b" * 40, isolation="base layout").to_json()
    assert started["isolation"] == "base layout"
    assert checkmod.command_run_from(json.loads(json.dumps(started))).isolation == "base layout"
    answered = CommandRun(**{**_answered().__dict__, "isolation": "base layout"}).to_json()
    plain = CommandRun(argv=ARGV, exit_code=1, finished=True).to_json()
    fell = CommandRun(argv=ARGV, exit_code=1, finished=True, source="elsewhere",
                      outside_result="no base layout").to_json()
    assert "isolation" not in plain and "isolation" not in fell
    assert checkmod.command_run_from(plain).isolation == ""
    a, s, p, f = checkmod.command_entries([answered, started, plain, fell])[0]
    assert a["isolation"] == s["isolation"] == "base layout"
    assert "isolation" not in p and "isolation" not in f and f["outside_result"] == "no base layout"
    assert "commit_asked" not in f
    assert all(e["isolation"] == "base layout" for e in (a, s))
    assert "/" not in json.dumps([a, s, p, f])  # no path, no line of a file


def test_oso_ac3_declaration_differs_is_written_only_when_true_and_read_back() -> None:  # OSO-AC3 (OSO-B3)
    marked = CommandRun(argv=ARGV, exit_code=1, finished=True, source="elsewhere", outside_result="answered",
                        declaration_differs=True).to_json()
    assert marked["declaration_differs"] is True
    assert checkmod.command_run_from(json.loads(json.dumps(marked))).declaration_differs is True
    plain = CommandRun(argv=ARGV, exit_code=1, finished=True).to_json()
    assert "declaration_differs" not in plain
    assert checkmod.command_run_from(plain).declaration_differs is False
    # a call with no source still shows the mark: the entry's own gate, not the `source` gate
    bare = CommandRun(argv=ARGV, exit_code=1, finished=True, declaration_differs=True).to_json()
    a, b, c = checkmod.command_entries([marked, bare, plain])[0]
    assert a["declaration_differs"] is True and b["declaration_differs"] is True
    assert "declaration_differs" not in c


def _declare(repo: Path) -> None:
    (repo / "tempergraph.commands.json").write_text(json.dumps({"schema_version": 1, "outside_sources": [
        {"prefix": "git --version", "command": "make outside", "name": "elsewhere", "bound_s": 60}]}),
        encoding="utf-8")
    _commit_declaration(repo)  # the fixture now commits the declaration at the base


def _commit_declaration(repo: Path) -> None:
    gitmod.git(["add", "-A", "--", "tempergraph.commands.json"], repo, check=False)  # absent and untracked: nothing
    gitmod.git(["commit", "--quiet", "--allow-empty", "-m", "declaration"], repo)


def _context(repo: Path, store: Path, outside: bool) -> checkmod.CheckContext:
    base = gitmod.git(["rev-parse", "HEAD"], repo).strip()
    ctx = checkmod.CheckContext(unit="draft", workdir=repo, request={}, out_dir=repo / ".tempergraph" / "out",
                                allow=("git --version",), reuse_store=store, outside_results=outside,
                                git=checkmod.GitFacts(base=base))
    ctx.deadline_at = time.monotonic() + 60
    return ctx


def test_ocr_ac2_a_stored_answer_is_returned_only_with_the_setting_on_and_a_source_declared(
        repo: Path) -> None:  # OCR-AC2, OCR-AC11 (OCR-B3, OCR-B12)
    (repo / "notes.md").write_text("one")
    for name, outside in (("off", False), ("undeclared", True)):  # setting off; setting on with no declaration
        got = _context(repo, _seeded(repo, name), outside).run("git --version", reuse=True)
        assert not got.reused and got.source is None, name
    _declare(repo)
    got = _context(repo, _seeded(repo, "declared-off"), False).run("git --version", reuse=True)
    assert not got.reused and got.source is None  # declared, setting off
    on = _context(repo, _seeded(repo, "declared-on"), True).run("git --version", reuse=True)
    assert on.reused and on.source == "elsewhere" and on.outside_result == "answered"
    assert on.commit_asked == "a" * 40 and on.reported_s == 3.0


def test_ocr_ac13_a_run_the_machine_made_after_a_fallback_is_reused_whatever_the_setting(
        repo: Path) -> None:  # OCR-AC13 (OCR-B19, OCR-B3), AC 1 and AC 6
    (repo / "notes.md").write_text("one")
    for word in ("unavailable", "tree differs", "other commit", "not asked"):
        for declared in (False, True):
            for outside in (False, True):
                if declared:
                    _declare(repo)
                else:
                    (repo / "tempergraph.commands.json").unlink(missing_ok=True)
                    _commit_declaration(repo)
                store = _seeded(repo, f"{word}-{declared}-{outside}", result=word)
                got = _context(repo, store, outside).run("git --version", reuse=True)
                where = (word, declared, outside)
                assert got.reused and got.finished, where
                assert got.source is None and got.outside_result == "" and got.reported_s is None, where
                assert got.commit_asked == "", where


def test_ocr_ac13_the_preview_reads_a_fallback_run_as_heavy_and_an_answer_as_none(tmp_path: Path) -> None:
    # OCR-AC13, OCR-AC10 (LTG-B8, OCR-B15): a duration a source reported makes no command heavy for a preview
    cmd = ResolvedCommand(argv=ARGV, prefix="make check")

    def heavy(name: str, seconds: float, *, source: str | None = None, result: str = "answered",
              killed: bool = False) -> bool:
        store = _seed(tmp_path / name / "runs" / "demo", "T-1", seconds, source=source, result=result, killed=killed)
        ctx = checkmod.CheckContext(unit="gate", workdir=tmp_path, request={}, allow=("make",), reuse_store=store,
                                    preview=True)
        return ctx._recorded_heavy(cmd, 60.0) is not None

    assert heavy("answered", 900.0, source="elsewhere") is False
    assert heavy("fell", 900.0, source="elsewhere", result="unavailable") is True
    assert heavy("machine", 900.0) is True
    assert heavy("killed", 60.0, killed=True) is True


def _seeded(repo: Path, name: str, result: str = "answered") -> Path:
    """A store holding the machine's run of `git --version` for this tree, rewritten to name a source."""
    store = repo / ".tempergraph" / f"{name}.jsonl"
    store.unlink(missing_ok=True)
    assert _context(repo, store, False).run("git --version", reuse=True).finished
    rows = [json.loads(ln) for ln in store.read_text(encoding="utf-8").splitlines()]
    for row in rows:  # the stored row now names a source, as a stored answer's row does
        row["run"].update(source="elsewhere", outside_result=result, commit_asked="a" * 40, reported_s=3.0)
    store.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return store


def _seed(root: Path, thread: str, seconds: float, *, source: str | None = None, unit: str | None = "gate",
          result: str = "answered", killed: bool = False) -> Path:
    run: dict[str, Any] = {"argv": list(ARGV), "cwd": None, "finished": not killed,
                           "outcome": "killed" if killed else "finished", "duration_s": seconds, "at_base": False}
    if source:
        run.update(source=source, outside_result=result)
    folder = root / thread
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / "command_runs.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"key": "k", "at_base": False, "run": run, "unit": unit}) + "\n")
    return folder / "command_runs.jsonl"


def test_ocr_ac10_a_run_a_source_answered_makes_no_command_long(tmp_path: Path) -> None:  # OCR-AC10 (OCR-B14, TRN-B25)
    cmd = ResolvedCommand(argv=ARGV, prefix="make check")

    def long_with(source: str | None) -> bool:
        root = tmp_path / ("src" if source else "mach") / "runs" / "demo"
        store = _seed(root, "T-1", 100.0, source=source)  # 100 s: far over a quarter of 60 s
        ctx = checkmod.CheckContext(unit="gate", workdir=tmp_path, request={}, allow=("make",), reuse_store=store,
                                    turn_home=tmp_path / "home", turn_lock=tmp_path / "lock")
        return ctx._long(cmd, 60.0)

    assert long_with(None) is True  # the machine's own run of that length makes it long
    assert long_with("elsewhere") is False  # a source's run of that length does not


def test_ocr_ac10_a_run_a_source_answered_gives_no_recorded_duration(tmp_path: Path) -> None:  # OCR-AC10 (OCR-B15, CLRD-B2)
    root = tmp_path / "runs" / "demo"
    _seed(root, "T-1", 40.0)
    _seed(root, "T-2", 900.0, source="elsewhere")
    assert recorded.recorded_duration(root, ARGV, None) == 40.0
    assert recorded.recorded_by_unit(root) == {"gate": 40.0}
    only = tmp_path / "other" / "runs" / "demo"
    _seed(only, "T-1", 900.0, source="elsewhere")
    assert recorded.recorded_duration(only, ARGV, None) is None
    assert recorded.recorded_by_unit(only) == {}


def test_ocr_ac10_the_machines_own_run_after_a_source_fallback_is_still_a_record(tmp_path: Path) -> None:
    # OCR-AC10 (OCR-B15, CLRD-B2, TRN-B25): the run names the source, but the machine ran it, so it counts
    cmd = ResolvedCommand(argv=ARGV, prefix="make check")
    for word in ("unavailable", "unreadable", "not asked", "tree differs"):
        fell = tmp_path / word / "runs" / "demo"
        _seed(fell, "T-1", 3000.0, source="elsewhere", result=word)
        assert recorded.recorded_duration(fell, ARGV, None) == 3000.0, word
        assert recorded.recorded_by_unit(fell) == {"gate": 3000.0}, word
        store = fell / "T-1" / "command_runs.jsonl"
        ctx = checkmod.CheckContext(unit="gate", workdir=tmp_path, request={}, allow=("make",), reuse_store=store,
                                    turn_home=tmp_path / "home", turn_lock=tmp_path / "lock")
        assert ctx._long(cmd, 60.0) is True, word
    cut = tmp_path / "killed" / "runs" / "demo"
    _seed(cut, "T-1", 60.0, source="elsewhere", result="unavailable", killed=True)
    ctx = checkmod.CheckContext(unit="gate", workdir=tmp_path, request={}, allow=("make",),
                                reuse_store=cut / "T-1" / "command_runs.jsonl",
                                turn_home=tmp_path / "home", turn_lock=tmp_path / "lock")
    assert ctx._long(cmd, 60.0) is True  # killed at its limit after a fallback: the next call still waits its turn
