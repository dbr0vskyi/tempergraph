"""`improve defect` and `improve defect-withdraw` write the record store of defects found after a run passed, with no
model call (PPD-AC1, PPD-AC2, PPD-AC3, PPD-AC5; task le1 AC 1, AC 2, AC 4)."""

from __future__ import annotations

import json
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from tempergraph.executors.standins import standin
from tempergraph.improve import defects
from tempergraph.store.layout import run_dir, state_root_path

from .conftest import hash_tree
from .fixtures.workflows import two_step
from .test_cli import cli, happy
from .test_improve_filed import ran

COMMIT = "a" * 40
AGENT = ({"CLAUDE_CODE_CHILD_SESSION": "1"}, False)
PIPELINE = ({"CI": "true"}, False)
NOSIGNAL = ({}, False)
PERSON = ({}, True)
FIELDS = ["--unit", "draft", "--criterion", "c-file", "--kind", "stray_file", "--severity", "noted",
          "--decidable", "yes"]


def store(repo: Path) -> Path:
    return state_root_path(repo) / "improve" / "defects.jsonl"


def stored(repo: Path) -> bytes:
    return store(repo).read_bytes() if store(repo).is_file() else b""


def call(repo: Path, *argv: str, signals: Any = PERSON) -> tuple[int, Any, str]:
    return cli(repo, None, "improve", "defect", *argv, "--json", signals=signals)


def one(repo: Path, *extra: str, signals: Any = PERSON, thread: str = "demo/T-1") -> dict[str, Any]:
    code, doc, err = call(repo, thread, *FIELDS, *extra, signals=signals)
    assert code == 0, err
    (rec,) = doc["records"]
    return rec  # type: ignore[no-any-return]


def line(**over: Any) -> str:
    row = {"thread": "demo/T-1", "unit": "draft", "criterion": "c-file", "kind": "stray_file",
           "severity": "noted", "decidable": "yes", **over}
    return json.dumps(row)


def importing(repo: Path, tmp_path: Path, text: str, signals: Any = PERSON) -> tuple[int, Any, str]:
    f = tmp_path / "records.jsonl"
    f.write_text(text, encoding="utf-8")
    return call(repo, "--file", str(f), signals=signals)


@pytest.fixture(autouse=True)
def finished(repo: Path) -> None:
    ran(repo, "T-1", 2)  # demo/T-1 finished with exit 0
    ran(repo, "T-2", 2)
    ran(repo, "T-3", 1, exit_code=3)  # a paused thread


def test_ppd_ac1_one_call_stores_one_record_and_starts_no_session(repo: Path) -> None:  # PPD-AC1, AC 1
    ex = standin("claude", steps=[], judges=[])  # fails on any call
    code, doc, err = cli(repo, ex, "improve", "defect", "demo/T-1", *FIELDS, "--fix-commit", COMMIT, "--json")
    assert code == 0, err
    (rec,) = doc["records"]
    assert (rec["thread"], rec["unit"], rec["criterion"], rec["defect_kind"], rec["severity"], rec["decidable"],
            rec["fix_commit"], rec["workflow"]) == ("demo/T-1", "draft", "c-file", "stray_file", "noted", "yes",
                                                    COMMIT, "demo")
    assert rec["id"] and rec["schema_version"] == 1
    assert len(stored(repo).splitlines()) == 1
    none = one(repo, thread="demo/T-2")  # the id of a criterion is optional only as the word none
    assert none["fix_commit"] is None
    code, doc, _ = call(repo, "demo/T-2", "--unit", "review", "--criterion", "none", "--kind", "document_gap",
                        "--severity", "blocked_merge", "--decidable", "no")
    assert code == 0 and doc["records"][0]["criterion"] == "none"


@pytest.mark.parametrize("argv, option, secret", [
    (["demo/T-1", "--unit", "draft", "--criterion", "c-file", "--kind", "zz-kind", "--severity", "noted",
      "--decidable", "yes"], "--kind", "zz-kind"),
    (["demo/T-1", "--unit", "draft", "--criterion", "c-file", "--kind", "stray_file", "--severity", "zz-sev",
      "--decidable", "yes"], "--severity", "zz-sev"),
    (["demo/T-1", "--unit", "draft", "--criterion", "c-file", "--kind", "stray_file", "--severity", "noted",
      "--decidable", "zz-dec"], "--decidable", "zz-dec"),
    (["demo/zz-none", "--unit", "draft", "--criterion", "c-file", "--kind", "stray_file", "--severity", "noted",
      "--decidable", "yes"], "--thread", "zz-none"),
    (["demo/T-3", "--unit", "draft", "--criterion", "c-file", "--kind", "stray_file", "--severity", "noted",
      "--decidable", "yes"], "--thread", "T-3"),
    (["demo/T-1", "--unit", "zz-unit", "--criterion", "c-file", "--kind", "stray_file", "--severity", "noted",
      "--decidable", "yes"], "--unit", "zz-unit"),
    (["demo/T-1", "--unit", "draft", "--criterion", "zz-crit", "--kind", "stray_file", "--severity", "noted",
      "--decidable", "yes"], "--criterion", "zz-crit"),
    (["demo/T-1", "--unit", "draft", "--criterion", "c-file", "--kind", "stray_file", "--severity", "noted",
      "--decidable", "yes", "--fix-commit", "zzcommit"], "--fix-commit", "zzcommit"),
    (["demo/T-1", "--criterion", "c-file", "--kind", "stray_file", "--severity", "noted", "--decidable", "yes"],
     "--unit", ""),
])
def test_ppd_ac1_a_refusal_exits_2_names_the_option_and_writes_nothing(
        repo: Path, argv: list[str], option: str, secret: str) -> None:  # PPD-AC1, AC 1
    one(repo, thread="demo/T-2")  # a store that already holds a line
    before, tree = stored(repo), hash_tree(state_root_path(repo))
    code, out, err = call(repo, *argv)
    assert code == 2 and option in err
    if secret:
        assert secret not in err and secret not in str(out)
    assert stored(repo) == before and hash_tree(state_root_path(repo)) == tree


HELD_CODE = '''from tempergraph.api import Criterion, Gate, Judge, Step, Workflow, text


def check(ctx):
    return None


def workflow():
    return Workflow(
        order=["held-unit"],
        units={"held-unit": Step(prompt=text("prompts/draft.md"), tools=["read", "write"], produces={"notes": "file"},
                                 summary="Write", timeout_s=60, model="medium",
                                 gate=Gate(check=check, judge=Judge(stance="Verify.", brief="Read notes.md"),
                                           criteria=[Criterion(id="c-held", text="Held", check_method="Read it")]))},
    )
'''


def test_ppd_ac1_the_names_are_those_of_the_version_the_thread_holds(repo: Path, tmp_path: Path) -> None:  # PPD-AC1, AC 1
    from tempergraph.package import held
    from tempergraph.store.layout import run_dir

    from .test_thread_package_content import write_package

    root = write_package(tmp_path, "demo")  # a package named like the registered workflow, declaring other names
    (root / "workflow" / "demo" / "__init__.py").write_text(HELD_CODE, encoding="utf-8")
    held.hold(root, run_dir(state_root_path(repo), "demo", "T-1"), "demo")  # demo/T-1 ran on this version
    argv = ["--kind", "stray_file", "--severity", "noted", "--decidable", "yes"]
    for unit, crit, option in (("draft", "c-held", "--unit"), ("held-unit", "c-file", "--criterion")):
        code, _, err = call(repo, "demo/T-1", "--unit", unit, "--criterion", crit, *argv)  # the registered version's
        assert code == 2 and option in err and stored(repo) == b""
    code, doc, err = call(repo, "demo/T-1", "--unit", "held-unit", "--criterion", "c-held", *argv)
    assert code == 0, err
    assert doc["records"][0]["unit"] == "held-unit"
    code, _, err = call(repo, "demo/T-2", "--unit", "held-unit", "--criterion", "c-held", *argv)  # holds no copy
    assert code == 2 and "--unit" in err


def test_ppd_ac1_a_childs_units_are_those_of_the_copy_the_thread_holds(repo: Path, tmp_path: Path) -> None:  # PPD-AC1, AC 1
    from tempergraph.catalog import Catalog
    from tempergraph.package import held
    from tempergraph.store.layout import run_dir

    from .fixtures.subworkflows import home_dir, parent_spec, register_workflow, remove_registry

    old = register_workflow(home_dir(), tmp_path / "old", "kid", person="ask")  # its child has the unit `details`
    held.hold(old, run_dir(state_root_path(repo), "demo", "T-1"), "kid")  # demo/T-1 ran on this child
    register_workflow(home_dir(), tmp_path / "new", "kid")  # the child registered now has no unit `details`
    catalog = Catalog(specs={"demo": parent_spec("demo", workflow="kid")})
    argv = ["--unit", "setup/details", "--criterion", "c-work", "--kind", "stray_file", "--severity", "noted",
            "--decidable", "yes"]
    code, doc, err = cli(repo, None, "improve", "defect", "demo/T-1", *argv, "--json", catalog=catalog)
    assert code == 0, err
    (rec,) = doc["records"]  # its run started no child in the log: the held parent names the child, with no version
    assert (rec["unit"], rec["child"], rec["child_workflow"], rec["child_version"]) == (
        "setup/details", "setup", "kid", None)
    log = run_dir(state_root_path(repo), "demo", "T-1") / "run.jsonl"
    with log.open("a", encoding="utf-8") as fh:  # a later segment that names the child it started
        for row in ({"kind": "run_started", "seq": 3, "workflow_version": "0.1.0",
                     "children": {"setup": {"workflow": "kid", "workflow_version": "0.3.1"}}},
                    {"kind": "run_exit", "seq": 4, "exit_code": 0}):
            fh.write(json.dumps({"ts": datetime.now(UTC).isoformat(), **row}) + "\n")
    code, doc, err = cli(repo, None, "improve", "defect", "demo/T-1", *argv, "--json", catalog=catalog)
    assert code == 0, err
    assert (doc["records"][0]["child_workflow"], doc["records"][0]["child_version"]) == ("kid", "0.3.1")
    code, _, err = cli(repo, None, "improve", "defect", "demo/T-2", *argv, catalog=catalog)  # holds no copy
    assert code == 2 and "--unit" in err
    remove_registry(home_dir())  # no registry entry names the child: the thread still declares what it holds
    code, _, err = cli(repo, None, "improve", "defect", "demo/T-1", *argv, catalog=catalog)
    assert code == 0, err
    code, _, err = cli(repo, None, "improve", "defect", "demo/T-2", *argv, catalog=catalog)
    assert code == 2 and "--unit" in err


def test_ppd_ac1_a_thread_running_again_is_not_finished(repo: Path) -> None:  # PPD-AC1, AC 1
    log = run_dir(state_root_path(repo), "demo", "T-1") / "run.jsonl"
    with log.open("a", encoding="utf-8") as fh:
        for seq, kind, extra in ((3, "run_exit", {"exit_code": 5}), (4, "run_started", {"workflow_version": "0.2.0"})):
            fh.write(json.dumps({"kind": kind, "seq": seq, "ts": datetime.now(UTC).isoformat(), **extra}) + "\n")
    code, _, err = call(repo, "demo/T-1", *FIELDS)
    assert code == 2 and "--thread" in err and stored(repo) == b""


def test_ppd_ac1_a_thread_argument_and_a_different_thread_option_are_refused(repo: Path) -> None:  # PPD-AC1, AC 1
    tree = hash_tree(state_root_path(repo))
    code, out, err = call(repo, "demo/T-1", "--thread", "demo/T-2", *FIELDS)
    assert code == 2 and "thread argument" in err and "--thread" in err
    for value in ("T-1", "T-2"):
        assert value not in err and value not in str(out)
    assert stored(repo) == b"" and hash_tree(state_root_path(repo)) == tree
    code, doc, err = call(repo, "demo/T-1", "--thread", "demo/T-1", *FIELDS)
    assert code == 0, err
    assert doc["records"][0]["thread"] == "demo/T-1"


def test_ppd_ac1_a_record_keeps_when_the_run_ended_and_the_version_it_ran(repo: Path) -> None:  # PPD-AC1, AC 1
    log = run_dir(state_root_path(repo), "demo", "T-1") / "run.jsonl"
    ended = [json.loads(ln) for ln in log.read_text(encoding="utf-8").splitlines()][-1]["ts"]
    rec = one(repo)
    assert (rec["run_ended_at"], rec["workflow_version"]) == (ended, "0.1.0")
    assert rec["recorded_at"] != ended and "child" not in rec


def test_ppd_ac1_a_workflow_name_is_not_a_thread(repo: Path) -> None:  # PPD-AC1, AC 1
    code, _, err = cli(repo, happy(), "run", "demo", "Release", "1.2", "notes", "--task-id", "T-9", "--json")
    assert code == 0, err  # `demo` now has exactly one thread a selector of the workflow finds
    code, _, err = call(repo, "demo", *FIELDS)
    assert code == 2 and "--thread" in err and stored(repo) == b""


def test_ppd_ac2_the_writer_is_person_only_for_a_person_and_no_option_sets_it(repo: Path) -> None:  # PPD-AC2, AC 2
    assert one(repo, signals=PERSON)["writer"] == "person"
    for signals in (AGENT, PIPELINE, NOSIGNAL):
        assert one(repo, signals=signals)["writer"] == "agent"
    assert one(repo, "--as-agent")["writer"] == "agent"
    assert one(repo, "--as-agent", "--relayed")["writer"] == "agent"  # the writer depends on the kind only
    assert one(repo, "--relayed")["writer"] == "person"
    code, _, err = call(repo, "demo/T-1", *FIELDS, "--writer", "person")  # no option sets the writer
    assert code == 2 and "--writer" in err


def test_ppd_ac3_lines_are_only_appended_and_a_withdrawal_is_a_line_after_them(
        repo: Path) -> None:  # PPD-AC3, AC 4
    first = one(repo)
    after_first = stored(repo)
    second = one(repo, thread="demo/T-2")
    after_second = stored(repo)
    assert after_second.startswith(after_first) and first["id"] != second["id"]
    code, doc, err = cli(repo, None, "improve", "defect-withdraw", first["id"], "--json")
    assert code == 0, err
    after_withdraw = stored(repo)
    assert after_withdraw.startswith(after_second) and len(after_withdraw.splitlines()) == 3
    read = {r["id"]: r for r in defects.read(state_root_path(repo))}
    assert read[first["id"]]["withdrawn"] is True and read[second["id"]]["withdrawn"] is False
    for argv in (["defect-withdraw", first["id"]], ["defect-withdraw", "zz-no-such-id"]):  # twice, and unknown
        code, _, err = cli(repo, None, "improve", *argv)
        assert code == 2 and stored(repo) == after_withdraw
    assert "zz-no-such-id" not in err


def test_ppd_ac5_a_bad_line_refuses_the_whole_file_naming_its_number(repo: Path, tmp_path: Path) -> None:  # PPD-AC5, AC 4
    bad = {
        "blank": line() + "\n\n" + line() + "\n",
        "not an object": line() + "\n[1]\n",
        "not json": line() + "\nnot json\n",
        "missing member": line() + "\n" + json.dumps({"thread": "demo/T-1"}) + "\n",
        "unknown member": line() + "\n" + line(writer="person") + "\n",
        "unknown criterion": line() + "\n" + line(criterion="zz-crit") + "\n",
        "unknown thread": line() + "\n" + line(thread="demo/zz-none") + "\n",
        "bad word": line() + "\n" + line(kind="typo") + "\n",
    }
    for name, text in bad.items():
        code, _, err = importing(repo, tmp_path, text)
        assert code == 2 and "line 2" in err, name
        assert stored(repo) == b"", name
    code, _, err = call(repo, "--file", str(tmp_path / "missing.jsonl"))  # unreadable
    assert code == 2 and "--file" in err and stored(repo) == b""
    for text in ((line() + "\n") * 5001, line(note="x" * 1_100_000) + "\n"):  # over 5,000 lines, over 1 MiB
        code, _, err = importing(repo, tmp_path, text)
        assert code == 2 and "--file" in err and stored(repo) == b""


def test_ppd_ac5_a_second_import_adds_nothing_and_identical_lines_count(repo: Path, tmp_path: Path) -> None:  # PPD-AC5, AC 4
    text = line() + "\n" + line(thread="demo/T-2", note="n") + "\n"
    code, doc, err = importing(repo, tmp_path, text, signals=AGENT)
    assert code == 0, err
    assert [r["writer"] for r in doc["records"]] == ["agent", "agent"] and doc["added"] == 2
    kept = stored(repo)
    code, doc, _ = importing(repo, tmp_path, text.replace('"n"', '"another note"'))  # the note is not compared
    assert code == 0 and doc["added"] == 0 and stored(repo) == kept
    twin = line(unit="review", criterion="c-review")
    code, doc, _ = importing(repo, tmp_path, twin + "\n" + twin + "\n")  # two identical lines are two records
    assert doc["added"] == 2
    code, doc, _ = importing(repo, tmp_path, twin + "\n" + twin + "\n")
    assert doc["added"] == 0
    code, doc, _ = importing(repo, tmp_path, twin + "\n" + twin + "\n" + twin + "\n")  # only the line beyond them
    assert doc["added"] == 1
    # a record withdrawn after its import is not added by a second import
    first = defects.read(state_root_path(repo))[0]
    assert cli(repo, None, "improve", "defect-withdraw", first["id"])[0] == 0
    count = len(stored(repo).splitlines())
    code, doc, _ = importing(repo, tmp_path, text)
    assert doc["added"] == 0 and len(stored(repo).splitlines()) == count


def test_ppd_ac5_two_imports_at_once_add_each_line_once(repo: Path, tmp_path: Path) -> None:  # PPD-AC5, AC 4
    f = tmp_path / "records.jsonl"
    f.write_text(line() + "\n" + line(thread="demo/T-2") + "\n", encoding="utf-8")
    root = state_root_path(repo)
    specs = {"demo": two_step()}
    results: list[Any] = []

    def work() -> None:
        results.append(defects.import_lines(root, specs, f, "person", datetime.now(UTC)))

    threads = [threading.Thread(target=work) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(stored(repo).splitlines()) == 2


def test_ppd_ac15_a_record_whose_finding_was_lost_gets_it_again_and_a_withdrawn_one_gets_none(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # PPD-AC15, PPD-B27
    from tempergraph.improve.record import read_findings

    root = state_root_path(repo)

    def found(task: str) -> list[Any]:
        return [f for f in read_findings(root, "demo", task) if f.get("lens") == "defect"]

    real = defects._keep_findings
    monkeypatch.setattr(defects, "_keep_findings", lambda *a, **k: (_ for _ in ()).throw(OSError("stopped")))
    text = line() + "\n" + line(thread="demo/T-2") + "\n"
    assert importing(repo, tmp_path, text)[0] != 0  # the store was written, the findings were not
    monkeypatch.setattr(defects, "_keep_findings", real)
    assert len(stored(repo).splitlines()) == 2 and found("T-1") == [] and found("T-2") == []
    second = defects.read(root)[1]
    assert cli(repo, None, "improve", "defect-withdraw", second["id"])[0] == 0
    code, doc, err = importing(repo, tmp_path, text)  # a second import adds nothing and mends the first
    assert code == 0 and doc["added"] == 0, err
    assert len(found("T-1")) == 1 and found("T-2") == []
    assert importing(repo, tmp_path, text)[1]["added"] == 0 and len(found("T-1")) == 1  # and does it once
    assert len(stored(repo).splitlines()) == 3  # two records and the withdrawal


def test_ppd_ac15_a_pass_that_writes_the_findings_meanwhile_loses_none(repo: Path) -> None:  # PPD-AC15, PPD-B27
    import threading

    from tempergraph.improve.record import append_findings, read_findings

    root = state_root_path(repo)
    other = {"kind": "finding", "thread": "demo/T-1", "unit": "draft", "cause": "judge_blocked:c1", "class": "fault",
             "side": "workflow", "count": 1, "fingerprint": "ff", "at": "2026-01-01T00:00:00+00:00"}
    ids: list[str] = []

    def loop_pass() -> None:
        for i in range(25):
            append_findings(root, "demo", "T-1", "demo/T-1", [{**other, "fingerprint": f"loop{i}"}])

    t = threading.Thread(target=loop_pass)
    t.start()
    for _ in range(10):
        ids.append(one(repo)["id"])
    t.join()
    mine = {f.get("defect_id") for f in read_findings(root, "demo", "T-1")}
    assert set(ids) <= mine
    assert len([f for f in read_findings(root, "demo", "T-1") if str(f["fingerprint"]).startswith("loop")]) == 25


def test_ppd_ac15_an_import_of_many_threads_starts_the_loop_once(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # PPD-AC15, PPD-B27
    import dataclasses

    from tempergraph.catalog import Catalog
    from tempergraph.improve import child

    started: list[int] = []
    monkeypatch.setenv("TEMPERGRAPH_LOOP", "detached")
    monkeypatch.setattr(child, "launch", lambda *a, **k: started.append(1) or False)  # no process starts
    spec = dataclasses.replace(two_step(), issue_repository="team/notes")
    f = tmp_path / "records.jsonl"
    f.write_text(line() + "\n" + line(thread="demo/T-2") + "\n" + line(unit="review", criterion="none") + "\n",
                 encoding="utf-8")
    code, doc, err = cli(repo, None, "improve", "defect", "--file", str(f), "--json", signals=PERSON,
                         catalog=Catalog(specs={"demo": spec}))
    assert code == 0 and doc["added"] == 3, err
    assert len(list(child.tickets_dir(child.home_path()).glob("*.json"))) == 2  # a ticket for each thread
    assert started == [1], "one start of the loop for the whole import"
