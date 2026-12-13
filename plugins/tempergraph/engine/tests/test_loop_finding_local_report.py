"""`improve reports show <thread> <finding> [--json]` prints the recorded facts and the local text of one finding,
refuses what this machine does not hold, and writes and sends nothing (LFR-B1 to LFR-B8)."""

from __future__ import annotations

import dataclasses
import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from tempergraph import identity
from tempergraph.api import CheckResult, callable_ref
from tempergraph.catalog import Catalog
from tempergraph.contracts import CheckFinding, WorkflowSpec
from tempergraph.executors.standins import standin
from tempergraph.improve import record
from tempergraph.store.layout import run_dir, state_root_path

from .conftest import SRC, hash_tree
from .fixtures.workflows import crit, two_step
from .test_cli import cli
from .test_run import DRAFT, REVIEW, go, judge

FP = "fp0123456789abcd"
CANARY = "zebra-canary-91"
LONG = "e" * 600


def two_criteria_spec() -> WorkflowSpec:
    spec = two_step()
    units = dict(spec.units)
    gate = dataclasses.replace(units["draft"].gate, criteria=[crit("c1"), crit("c2")])
    units["draft"] = dataclasses.replace(units["draft"], gate=gate)
    return dataclasses.replace(spec, units=units)


def block(*statuses: str, evidence: str = "missing") -> str:
    rows = [{"n": i, "status": s, "evidence": evidence if s != "MET" else "notes.md:1 shows it", "defect_in": None,
             "no_change": False} for i, s in enumerate(statuses, 1)]
    return "Reviewed.\n```json\n" + json.dumps({"criteria": rows, "gap": False, "confidence": 0.8}) + "\n```"


def failing(ctx: Any) -> CheckResult:
    return CheckResult(result="FAIL", evidence=f"no file {CANARY}", findings=[
        CheckFinding(status="fail", criterion="c-file", place="notes.md", fix="write it", message="nothing written")])


def fails_once(ctx: Any) -> CheckResult:
    if ctx.attempt == 1:
        return failing(ctx)
    return CheckResult(result="PASS", evidence="ok", findings=[CheckFinding(status="pass", criterion="c-file")])


def with_check(spec: WorkflowSpec, fn: Any, retry_budget: int) -> WorkflowSpec:
    units = dict(spec.units)
    gate = dataclasses.replace(units["draft"].gate, check=callable_ref(fn), retry_budget=retry_budget)
    units["draft"] = dataclasses.replace(units["draft"], gate=gate)
    return dataclasses.replace(spec, units=units)


def finding(fp: str = FP, unit: str = "draft", **kw: Any) -> dict[str, Any]:
    row = {"kind": "finding", "thread": "demo/T-1", "workflow": "demo", "machine": identity.machine_id(),
           "unit": unit, "cause": "judge_blocked:c1", "count": 2, "fingerprint": fp, "at": "2026-12-01T10:00:00+00:00"}
    row.update(kw)
    return row


def put(repo: Path, rows: list[dict[str, Any]], task: str = "T-1") -> None:
    record.write_findings(state_root_path(repo), "demo", task, f"demo/{task}", rows)


def show(repo: Path, spec: WorkflowSpec, *argv: str) -> tuple[int, Any, str]:
    return cli(repo, None, "improve", "reports", "show", *argv, catalog=Catalog(specs={"demo": spec}))


def part(text: str, name: str) -> str:
    """The lines of one part: from its heading at column 0 to the next heading."""
    heads = ("facts", "judge", "check")
    out: list[str] = []
    inside = False
    for line in str(text).splitlines():
        if line and not line.startswith(" "):
            inside = line.strip() == name
            continue
        if inside:
            out.append(line)
    assert name in heads
    return "\n".join(out)


def judged_run(repo: Path, spec: WorkflowSpec | None = None, task: str = "T-1", evidence: str = "missing") -> WorkflowSpec:
    spec = spec or two_criteria_spec()
    ex = standin("claude", steps=[DRAFT, DRAFT, REVIEW],
                 judges=[judge(block("UNMET", "UNMET", evidence=evidence)), judge(block("MET", "MET")), judge()])
    assert go(repo, ex, spec, task=task).exit_code == 0
    return spec


def kept(repo: Path, name: str = "draft", task: str = "T-1") -> dict[str, Any]:
    path = run_dir(state_root_path(repo), "demo", task) / "evidence" / "judgements" / name / "1.1.json"
    return {b["criterion"]: b for b in json.loads(path.read_text(encoding="utf-8"))["blockers"]}


def test_lfr_ac1_prints_the_facts_before_any_text_in_text_and_json(repo: Path) -> None:  # LFR-AC1 (LFR-B1, LFR-B2)
    spec = judged_run(repo)
    put(repo, [finding(check_id="k1")])
    code, out, err = show(repo, spec, "demo/T-1", FP)
    assert code == 0, err
    facts = part(out, "facts")
    for want in ("cause: judge_blocked:c1", "unit: draft", "count: 2", f"machine: {identity.machine_id()}",
                 "check_id: k1"):
        assert want in facts
    assert out.index("cause: judge_blocked:c1") < out.index("judge\n") and "evidence:" not in facts
    code, doc, err = show(repo, spec, "demo/T-1", FP, "--json")
    assert code == 0, err
    assert next(iter(doc)) == "schema_version" and doc["schema_version"] == 1
    assert doc["facts"]["cause"] == "judge_blocked:c1" and doc["facts"]["count"] == 2
    assert doc["facts"]["machine"] == identity.machine_id() and doc["facts"]["check_id"] == "k1"
    put(repo, [finding()])  # no check id in the record: none among the facts
    assert "check_id" not in part(show(repo, spec, "demo/T-1", FP)[1], "facts")
    assert "check_id" not in show(repo, spec, "demo/T-1", FP, "--json")[1]["facts"]


def test_lfr_ac1_two_threads_with_one_id_print_their_own_record(repo: Path) -> None:  # LFR-AC1 (LFR-B1)
    spec = judged_run(repo)
    judged_run(repo, spec, task="T-2")
    put(repo, [finding(count=2)])
    put(repo, [finding(count=7, thread="demo/T-2")], task="T-2")
    assert "count: 2" in show(repo, spec, "demo/T-1", FP)[1]
    assert "count: 7" in show(repo, spec, "demo/T-2", FP)[1]


def test_lfr_ac1_the_listing_without_a_verb_still_lists(repo: Path) -> None:  # LFR-AC1, SIL-AC70, SIL-AC71
    code, doc, err = cli(repo, None, "improve", "reports", "--json", "--all-roots")
    assert code == 0, err
    assert doc["schema_version"] == 1 and doc["reports"] == []
    code, _, err = cli(repo, None, "improve", "reports", "--json")
    assert code == 0, err


def test_lfr_ac2_prints_each_blocked_attempt_as_kept_and_nothing_for_the_passing_one(repo: Path) -> None:  # LFR-AC2
    spec = judged_run(repo, evidence=LONG)
    put(repo, [finding()])
    rows = kept(repo)
    assert set(rows) == {"c1", "c2"} and all(len(r["evidence"]) <= 400 for r in rows.values())
    code, out, err = show(repo, spec, "demo/T-1", FP)
    assert code == 0, err
    judged = part(out, "judge")
    assert "attempt 1" in judged and "attempt 2" not in judged
    for cid, row in rows.items():
        assert f"criterion {cid}" in judged and f"evidence: {row['evidence']}" in judged
        assert f"status: {row['status']}" in judged
        for key in ("place", "fix"):
            assert f"{key}: {row.get(key) or 'not recorded'}" in judged
    doc = show(repo, spec, "demo/T-1", FP, "--json")[1]
    assert [a["attempt"] for a in doc["judge"]] == [1] and [c["id"] for c in doc["judge"][0]["criteria"]] == ["c1", "c2"]


def test_lfr_ac2_a_removed_evidence_folder_reads_not_recorded(repo: Path) -> None:  # LFR-AC2 (LFR-B3)
    spec = judged_run(repo)
    put(repo, [finding()])
    shutil.rmtree(run_dir(state_root_path(repo), "demo", "T-1") / "evidence")
    code, out, err = show(repo, spec, "demo/T-1", FP)
    assert code == 0, err
    judged = part(out, "judge")
    assert "attempt 1" in judged and "criterion c1" in judged and "criterion c2" in judged
    assert judged.count("evidence: not recorded") == 2 and judged.count("place: not recorded") == 2
    assert judged.count("fix: not recorded") == 2


def test_lfr_ac2_a_unit_whose_judge_never_blocked_reads_none_and_an_unreadable_log_not_recorded(repo: Path) -> None:
    spec = judged_run(repo)  # LFR-AC2 (LFR-B6)
    put(repo, [finding(unit="review")])
    code, out, err = show(repo, spec, "demo/T-1", FP)
    assert code == 0, err
    assert part(out, "judge").strip() == "none" and part(out, "check").strip() == "none"
    assert "unit: review" in part(out, "facts")
    (run_dir(state_root_path(repo), "demo", "T-1") / "run.jsonl").unlink()
    code, out, err = show(repo, spec, "demo/T-1", FP)
    assert code == 0, err
    assert part(out, "judge").strip() == "not recorded" and part(out, "check").strip() == "not recorded"


def test_lfr_ac3_failed_checks_print_ids_and_evidence_and_the_last_attempts_message(repo: Path) -> None:  # LFR-AC3
    spec = with_check(two_step(), failing, retry_budget=1)
    assert go(repo, standin("claude", steps=[DRAFT, DRAFT]), spec).exit_code == 3
    put(repo, [finding(cause="check_failed")])
    code, out, err = show(repo, spec, "demo/T-1", FP)
    assert code == 0, err
    checked = part(out, "check")
    first, _, second = checked.partition("attempt 2")
    assert "attempt 1" in first and "c-file" in first and f"no file {CANARY}" in first
    assert first.count("message: not recorded") == 1 and first.count("place: not recorded") == 1
    assert "c-file" in second and f"no file {CANARY}" in second
    assert "message: nothing written" in second and "place: notes.md" in second and "fix: write it" in second
    assert part(out, "judge").strip() == "none"
    doc = show(repo, spec, "demo/T-1", FP, "--json")[1]
    assert [a["attempt"] for a in doc["check"]] == [1, 2]
    assert doc["check"][0]["failed"][0]["message"] == "not recorded"
    assert doc["check"][1]["failed"][0]["message"] == "nothing written"


def test_lfr_ac3_a_pass_at_a_later_attempt_leaves_the_earlier_message_not_recorded(repo: Path) -> None:  # LFR-AC3
    spec = with_check(two_step(), fails_once, retry_budget=2)
    assert go(repo, standin("claude", steps=[DRAFT, DRAFT, REVIEW], judges=[judge(), judge()]), spec).exit_code == 0
    put(repo, [finding(cause="check_failed")])
    code, out, err = show(repo, spec, "demo/T-1", FP)
    assert code == 0, err
    checked = part(out, "check")
    assert "attempt 1" in checked and "attempt 2" not in checked and "c-file" in checked
    assert checked.count("not recorded") == 3 and "nothing written" not in checked


def test_lfr_ac3_a_unit_whose_check_never_failed_reads_none(repo: Path) -> None:  # LFR-AC3 (LFR-B6)
    spec = judged_run(repo)
    put(repo, [finding()])
    assert part(show(repo, spec, "demo/T-1", FP)[1], "check").strip() == "none"


def test_lfr_ac3_a_map_unit_reads_the_judgement_folder_of_each_item(repo: Path) -> None:  # LFR-AC3, LFR-AC2
    spec = judged_run(repo)
    root = run_dir(state_root_path(repo), "demo", "T-1")
    log = root / "run.jsonl"
    last = max(json.loads(ln).get("seq", 0) for ln in log.read_text().splitlines())
    extra = [{"seq": last + 1, "kind": "attempt_start", "unit": "draft", "item": "a", "attempt": 1,
              "session_key": "draft/a.1/step", "session_kind": "step", "ts": "2026-12-01T10:00:00+00:00"},
             {"seq": last + 2, "kind": "judgement", "unit": "draft", "item": "a", "attempt": 1, "blockers": ["c1"]}]
    log.write_text(log.read_text() + "".join(json.dumps(r) + "\n" for r in extra), encoding="utf-8")
    folder = root / "evidence" / "judgements" / "draft.a"
    folder.mkdir(parents=True)
    (folder / "1.1.json").write_text(json.dumps({"unit": "draft", "item": "a", "blockers": [
        {"criterion": "c1", "status": "UNMET", "evidence": "item evidence", "place": "p", "fix": "f"}]}))
    put(repo, [finding()])
    out = show(repo, spec, "demo/T-1", FP)[1]
    assert "evidence: item evidence" in part(out, "judge")


def test_lfr_ac4_refuses_an_unknown_finding_another_machine_and_an_unknown_thread(repo: Path) -> None:  # AC 2, LFR-AC4
    spec = judged_run(repo)
    put(repo, [finding(), finding(fp="theirs0000000000", machine="another-machine-id")])
    for argv, words in ((("demo/T-1", "nothere"), "unknown finding"),
                        (("demo/T-1", "theirs0000000000"), "another machine"),
                        (("demo/T-9", FP), "unknown thread")):
        for flags in ((), ("--json",)):
            code, out, err = show(repo, spec, *argv, *flags)
            assert code == 2 and words in err, (argv, err)
            assert out is None and "cause" not in err and "evidence" not in err


def test_lfr_ac4_a_record_with_no_machine_is_shown_and_the_newest_of_an_id_is_printed(repo: Path) -> None:  # LFR-AC4
    spec = judged_run(repo)
    older = finding(count=1)
    del older["machine"]
    put(repo, [older])
    code, out, err = show(repo, spec, "demo/T-1", FP)
    assert code == 0, err
    assert "count: 1" in out
    put(repo, [older, finding(count=9)])
    assert "count: 9" in show(repo, spec, "demo/T-1", FP)[1]


@pytest.mark.parametrize("flags", [(), ("--json",)])
def test_lfr_ac5_the_verb_asks_no_host_writes_nothing_and_keeps_the_canary_on_standard_output(
        repo: Path, monkeypatch: pytest.MonkeyPatch, flags: tuple[str, ...]) -> None:  # AC 2, LFR-AC5 (LFR-B8)
    requests: list[str] = []

    def host() -> Any:
        requests.append("host")
        raise AssertionError("improve reports show asked for a code host")

    monkeypatch.setattr("tempergraph.cli.improve._host", host)
    spec = with_check(two_step(), failing, retry_budget=1)
    assert go(repo, standin("claude", steps=[DRAFT, DRAFT]), spec).exit_code == 3
    put(repo, [finding(cause="check_failed"), finding(fp="theirs0000000000", machine="another-machine-id")])
    root = state_root_path(repo)
    before = hash_tree(root)
    code, out, err = show(repo, spec, "demo/T-1", FP, *flags)
    assert code == 0, err
    assert CANARY in (json.dumps(out) if flags else out)
    assert show(repo, spec, "demo/T-1", "nothere", *flags)[0] == 2
    assert show(repo, spec, "demo/T-1", "theirs0000000000", *flags)[0] == 2
    assert show(repo, spec, "demo/T-9", FP, *flags)[0] == 2
    assert requests == [] and hash_tree(root) == before
    for name in ("filing-outbox.jsonl", "reports.jsonl"):
        assert not (root / name).exists() or CANARY not in (root / name).read_text(encoding="utf-8")


def test_lfr_ac5_no_module_that_builds_or_sends_a_report_imports_the_reader() -> None:  # LFR-AC5 (LFR-B8)
    importers = []
    for p in sorted(Path(SRC).rglob("*.py")):
        text = p.read_text(encoding="utf-8")
        if p.name != "local_report.py" and ("improve.local_report" in text or "improve import local_report" in text
                                            or "from . import local_report" in text or "from .local_report" in text):
            importers.append(p.name)
    assert set(importers) <= {"improve.py"}  # the CLI verb module only
    reader = (Path(SRC) / "improve" / "local_report.py").read_text(encoding="utf-8")
    assert "evidence_path" not in reader and "evidence.json" not in reader and "record.json" not in reader
