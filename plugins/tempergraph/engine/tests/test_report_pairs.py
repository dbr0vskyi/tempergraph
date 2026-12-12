"""Each pair of consecutive judgements shows what differed (spec loop-failure-facts, LFF-B14 to LFF-B21; task l2 AC 3,
AC 4). Engine fixture workflows that name no workflow (EWB): the units, criteria and outputs are the fixture's own."""

from __future__ import annotations

import dataclasses
import difflib
import re
from pathlib import Path
from typing import Any

from tempergraph.improve import filing
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.filing import Candidate, Outbox

from .test_filing import NOW, declared_names
from .test_loop_report_fields import NR, REPO, _candidate, _finding_for

D1, D2 = "0123456789abcdef", "fedcba9876543210"
LONG = 60  # characters of a finding text: 40 or more shows the digest
PAIR = "- judgement pair"


def _judgement(attempt: int, *, digest: str | None = D1, chars: int = LONG, blockers: tuple[str, ...] = ("c1",),
               statuses: dict[str, str] | None = None, head: str | None = "h1", dirty: bool | None = False,
               marks: dict[str, Any] | None = None, confidence: float | None = 0.8, visit: int | None = None,
               **extra: Any) -> dict[str, Any]:
    r: dict[str, Any] = {"kind": "judgement", "unit": "draft", "attempt": attempt, "blockers": list(blockers)}
    if visit is not None:
        r["visit"] = visit
    if statuses is not None:
        r["statuses"] = [{"id": k, "status": v} for k, v in statuses.items()]
    if head is not None:
        r["head_commit"] = head
    if dirty is not None:
        r["dirty"] = dirty
    if marks is not None:
        r["marks"] = marks
    if confidence is not None:
        r["confidence"] = confidence
    if digest is not None:
        r["digests"] = {b: {"digest": digest, "chars": chars} for b in blockers}
    return {**r, **extra}


def _judge_run(attempt: int, files: int | None) -> dict[str, Any]:
    r: dict[str, Any] = {"kind": "agent_run", "unit": "draft", "session_key": f"draft.{attempt}.judge",
                         "executor": "claude"}
    if files is not None:
        r.update(changed_base="base0", changed_paths=[f"f{n}.txt" for n in range(files)])
    return r


def _records(judgements: list[dict[str, Any]], files: dict[int, int | None] | None = None,
             entered: dict[int, str] | None = None) -> list[dict[str, Any]]:
    """A segment of one unit: before each judgement its judge's `agent_run` (when `files` names the attempt) and, for
    a visit of `entered`, the `unit_entered` record; a gate verdict after it."""
    out: list[dict[str, Any]] = [{"kind": "run_started", "ts": "2026-11-24T10:00:00+00:00", "engine_version": "1.4.0"}]
    seen: set[int] = set()
    for j in judgements:
        v = j.get("visit")
        if v is not None and v not in seen and entered is not None and v in entered:
            seen.add(v)
            out.append({"kind": "unit_entered", "unit": "draft", "visit": v, "head_commit": entered[v]})
        if files is not None and j["attempt"] in files:
            out.append(_judge_run(j["attempt"], files[j["attempt"]]))
        out.append(j)
        out.append({"kind": "gate", "unit": "draft", "verdict": "RETRY"})
    out.append({"kind": "run_exit", "exit_code": 3, "cost_so_far": 1.0, "ts": "2026-11-24T10:30:00+00:00"})
    return out


def _cand(records: list[dict[str, Any]], outputs: tuple[str, ...] = ("report",)) -> Candidate:
    f = _finding_for("judge_blocked:c1", failed=[])
    declared = declared_names(f)
    return dataclasses.replace(_candidate(f, records=records),
                               declared={**declared, "criteria": [*declared.get("criteria", []), "c2"],
                                         "outputs": list(outputs)})


def _both(tmp_path: Path, cand: Candidate) -> tuple[str, str]:
    d = filing.decide(cand, [], REPO, now=NOW)
    assert d.action == "file"
    host = MemoryCodeHost(clock=lambda: NOW)
    box = Outbox.at(tmp_path)
    assert [r["op"] for r in filing.file([d], host, box, now=NOW)] == ["filed"]
    assert [r["op"] for r in filing.file([d], host, box, now=NOW)] == ["commented"]
    return host.issues[0]["body"], host.comments[0]["body"]


def _evidence(body: str) -> list[str]:
    return body.split("## Evidence\n", 1)[1].split("\n## ", 1)[0].splitlines()


def _pairs(tmp_path: Path, cand: Candidate) -> list[str]:
    """The pair lines of the issue; the "seen again" comment must hold the same ones."""
    issue, comment = _both(tmp_path, cand)
    got = [ln for ln in _evidence(issue) if ln.startswith(PAIR)]
    assert got == [ln for ln in _evidence(comment) if ln.startswith(PAIR)]  # LFF-AC14: the same lines
    return got


def _one(tmp_path: Path, judgements: list[dict[str, Any]], **kw: Any) -> str:
    (line,) = _pairs(tmp_path, _cand(_records(judgements, **kw)))
    return line


def test_lff_ac14_a_pair_names_the_attempt_and_visit_of_both_and_a_repeated_finding_is_same(tmp_path: Path) -> None:  # LFF-AC14, AC 3
    line = _one(tmp_path, [_judgement(1, visit=1), _judgement(2, visit=1)])
    assert "`draft`" in line and "attempt 1 visit 1" in line and "attempt 2 visit 1" in line
    assert "finding same" in line and D1 in line and "finding digest" in line


def test_lff_ac14_a_pair_across_visits_names_both_visits(tmp_path: Path) -> None:  # LFF-AC14, AC 3
    js = [_judgement(1, visit=1), _judgement(1, visit=2)]
    line = _one(tmp_path, js, entered={1: "h1", 2: "h1"})
    assert "attempt 1 visit 1" in line and "attempt 1 visit 2" in line


def test_lff_ac14_the_visit_of_a_judgement_is_the_visit_its_unit_was_in(tmp_path: Path) -> None:  # LFF-AC14, AC 3
    js = [_judgement(1), _judgement(2)]  # the engine writes no `visit` on a judgement
    recs = [{"kind": "run_started", "ts": "t"}, {"kind": "unit_entered", "unit": "draft", "visit": 3}, *js]
    (line,) = _pairs(tmp_path, _cand(recs))
    assert "attempt 1 visit 3" in line and "attempt 2 visit 3" in line


def test_lff_ac14_a_different_finding_and_an_earlier_judgement_without_the_criterion(tmp_path: Path) -> None:  # LFF-AC14, AC 3
    line = _one(tmp_path, [_judgement(1, visit=1), _judgement(2, visit=1, digest=D2)])
    assert "finding different" in line and D2 in line and D1 not in line
    other = _one(tmp_path / "o", [_judgement(1, visit=1, blockers=("c2",)), _judgement(2, visit=1)])
    assert "finding no earlier finding" in other


def test_lff_ac14_a_digest_of_a_text_under_40_characters_reads_too_short(tmp_path: Path) -> None:  # LFF-AC14, JDG-AC20, AC 3
    line = _one(tmp_path, [_judgement(1, visit=1, chars=39), _judgement(2, visit=1, chars=39)])
    assert "finding same" in line and "too short" in line and D1 not in line


def test_lff_ac14_a_line_shows_the_digest_part_whatever_the_comparison_is(tmp_path: Path) -> None:  # LFF-AC14, AC 3
    earlier = _judgement(1, visit=1, blockers=("c2",), digest=D2)  # LFF-B16: `no earlier finding` shows it too
    line = _one(tmp_path / "a", [earlier, _judgement(2, visit=1)])
    assert "finding no earlier finding" in line and f"finding digest `{D1}`" in line
    short = _one(tmp_path / "b", [earlier, _judgement(2, visit=1, chars=39)])
    assert "finding no earlier finding" in short and "finding digest too short" in short and D1 not in short
    bare = _one(tmp_path / "c", [earlier, _judgement(2, visit=1, digest=None)])
    assert f"finding digest {NR}" in bare  # LFF-B7: the later record holds no digest
    unknown = _one(tmp_path / "d", [_judgement(1, visit=1, digest=None), _judgement(2, visit=1)])
    assert f"finding {NR}" in unknown and f"finding digest `{D1}`" in unknown  # the later record holds one


def test_lff_ac14_only_a_pair_whose_later_judgement_blocked_on_the_cause_criterion_is_shown(tmp_path: Path) -> None:  # LFF-AC14, AC 3
    js = [_judgement(1, visit=1), _judgement(2, visit=1, blockers=("c2",), digest=D2), _judgement(3, visit=1)]
    got = _pairs(tmp_path, _cand(_records(js)))
    assert len(got) == 1 and "attempt 3 visit 1" in got[0] and "no earlier finding" in got[0]


def test_lff_ac14_at_most_the_latest_20_pairs_are_shown(tmp_path: Path) -> None:  # LFF-AC14, AC 3
    got = _pairs(tmp_path, _cand(_records([_judgement(n, visit=1) for n in range(1, 27)])))
    assert len(got) == 20
    assert "attempt 26 visit 1" in got[-1] and "attempt 6 visit 1" in got[0] and "attempt 5 visit 1" not in got[0]


def test_lff_ac15_the_judged_artifact_is_same_different_or_not_recorded(tmp_path: Path) -> None:  # LFF-AC15, AC 3
    same = _one(tmp_path / "a", [_judgement(1, visit=1), _judgement(2, visit=1)])
    assert "artifact same" in same
    head = _one(tmp_path / "b", [_judgement(1, visit=1), _judgement(2, visit=1, head="h2")])
    assert "artifact different" in head
    dirty = _one(tmp_path / "c", [_judgement(1, visit=1), _judgement(2, visit=1, dirty=True)])
    assert f"artifact {NR}" in dirty  # LFF-B17: one commit, a later dirty judgement
    both_dirty = _one(tmp_path / "e", [_judgement(1, visit=1, dirty=True), _judgement(2, visit=1, dirty=True)])
    assert f"artifact {NR}" in both_dirty
    missing = _one(tmp_path / "d", [_judgement(1, visit=1, head=None), _judgement(2, visit=1)])
    assert f"artifact {NR}" in missing


def test_lff_ac15_the_criteria_whose_status_changed_name_both_statuses_or_none(tmp_path: Path) -> None:  # LFF-AC15, AC 3
    changed = _one(tmp_path / "a", [_judgement(1, visit=1, statuses={"c1": "UNMET", "c2": "PARTIAL"}),
                                     _judgement(2, visit=1, statuses={"c1": "PARTIAL", "c2": "MET"})])
    assert "`c1` UNMET to PARTIAL" in changed and "`c2` PARTIAL to MET" in changed
    none = _one(tmp_path / "b", [_judgement(1, visit=1, statuses={"c1": "UNMET"}),
                                  _judgement(2, visit=1, statuses={"c1": "UNMET"})])
    assert "statuses changed none" in none
    missing = _one(tmp_path / "c", [_judgement(1, visit=1), _judgement(2, visit=1, statuses={"c1": "UNMET"})])
    assert f"statuses changed {NR}" in missing


def test_lff_ac15_the_files_the_judge_was_given_come_from_its_agent_run_by_session_key(tmp_path: Path) -> None:  # LFF-AC15, AC 3
    js = [_judgement(1, visit=1), _judgement(2, visit=1)]
    assert "files 3" in _one(tmp_path / "a", js, files={1: 9, 2: 3})
    assert f"files {NR}" in _one(tmp_path / "b", js, files={1: 9})  # no judge record of the later attempt
    assert f"files {NR}" in _one(tmp_path / "c", js, files={1: 9, 2: None})  # `changed_base` absent
    assert f"files {NR}" in _one(tmp_path / "d", js)


def test_lff_ac16_the_marks_of_the_later_judgement_admit_a_defect_in_only_as_a_declared_output(tmp_path: Path) -> None:  # LFF-AC16, AC 3
    first = _judgement(1, visit=1)
    got = _one(tmp_path / "a", [first, _judgement(2, visit=1, marks={"c1": {"defect_in": "report"}})])
    assert "defect_in `report`" in got
    got = _one(tmp_path / "b", [first, _judgement(2, visit=1, marks={"c1": {"defect_in": "elsewhere"}})])
    assert "elsewhere" not in got and f"defect_in {NR}" in got and "marks none" not in got
    got = _one(tmp_path / "c", [first, _judgement(2, visit=1, marks={"c1": {"no_change": True, "unread": True}})])
    assert "no change" in got and "unread" in got
    got = _one(tmp_path / "d", [first, _judgement(2, visit=1, marks={})])
    assert "marks none" in got
    got = _one(tmp_path / "e", [first, _judgement(2, visit=1, marks=None)])
    assert f"marks {NR}" in got


def test_lff_ac16_the_confidence_of_the_later_judgement_is_a_number_or_not_recorded(tmp_path: Path) -> None:  # LFF-AC16, AC 3
    assert "confidence 0.65" in _one(tmp_path / "a", [_judgement(1, visit=1), _judgement(2, visit=1, confidence=0.65)])
    assert f"confidence {NR}" in _one(tmp_path / "b", [_judgement(1, visit=1), _judgement(2, visit=1, confidence=None)])


def test_lrf_ac12_the_output_a_defect_in_names_is_written_only_when_a_unit_declares_it(tmp_path: Path) -> None:
    # LRF-AC12, AC 3
    def run(name: str, output: str) -> tuple[MemoryCodeHost, str, str]:
        js = [_judgement(1, visit=1), _judgement(2, visit=1, marks={"c1": {"defect_in": output}})]
        cand = _cand(_records(js), outputs=("report",))
        d = filing.decide(cand, [], REPO, now=NOW)
        assert d.action == "file"
        host = MemoryCodeHost(clock=lambda: NOW)
        box = Outbox.at(tmp_path / name)
        assert [r["op"] for r in filing.file([d], host, box, now=NOW)] == ["filed"]
        assert [r["op"] for r in filing.file([d], host, box, now=NOW)] == ["commented"]
        return host, host.issues[0]["body"], host.comments[0]["body"]

    _, issue, comment = run("declared", "report")
    assert "defect_in `report`" in issue and "defect_in `report`" in comment
    host, _, _ = run("undeclared", "elsewhere")
    texts = [str(i["title"]) for i in host.issues] + [str(i["body"]) for i in host.issues]
    texts += [str(lb) for i in host.issues for lb in i.get("labels") or []] + [str(c["body"]) for c in host.comments]
    assert texts and all("elsewhere" not in t for t in texts)


def test_lff_ac17_a_record_without_the_new_keys_gives_not_recorded_and_the_report_is_still_filed(tmp_path: Path) -> None:  # LFF-AC17, AC 3
    bare = [{"kind": "judgement", "unit": "draft", "attempt": n, "visit": 1, "blockers": ["c1"]} for n in (1, 2)]
    (line,) = _pairs(tmp_path, _cand([{"kind": "run_started", "ts": "t"}, *bare]))
    for part in ("finding", "finding digest", "artifact", "statuses changed", "files", "marks", "confidence"):
        assert f"{part} {NR}" in line, (part, line)
    assert "files 0" not in line and "confidence 0" not in line and "[]" not in line  # never zero, never empty


def test_lff_ac17_a_thread_with_one_judgement_files_with_no_pair_line(tmp_path: Path) -> None:  # LFF-AC17, AC 3
    assert _pairs(tmp_path, _cand(_records([_judgement(1, visit=1)]))) == []


def test_lff_ac18_two_runs_of_one_verdict_sequence_differ_in_the_comparison_and_the_digest_only(tmp_path: Path) -> None:  # LFF-AC18, AC 4
    def run(name: str, second: str) -> tuple[str, str]:
        js = [_judgement(1, visit=1, statuses={"c1": "UNMET"}), _judgement(2, visit=1, digest=second,
                                                                            statuses={"c1": "UNMET"})]
        return _both(tmp_path / name, _cand(_records(js, files={1: 2, 2: 2})))

    repeated, changed = run("repeat", D1), run("change", D2)
    for a, b in zip(repeated, changed, strict=True):
        diff = [ln for ln in difflib.unified_diff(a.splitlines(), b.splitlines(), lineterm="", n=0)
                if ln[:1] in "+-" and not ln.startswith(("+++", "---"))]
        assert diff and all(ln[1:].startswith(PAIR) for ln in diff), diff
        norm = [re.sub(r"finding (same|different)", "finding X", re.sub(r"`[0-9a-f]{16}`", "`D`", ln[1:]))
                for ln in diff]
        assert len(set(norm)) == 1, norm  # the lines differ in the comparison and the digest only
        assert "finding same" in diff[0] + diff[1] and "finding different" in diff[0] + diff[1]
