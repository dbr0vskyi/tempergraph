"""The run records the two facts a repeat is read from: the marks of a judgement's blockers and whether an attempt
changed files (JDG-B25, JDG-AC16, EVT-B29, EVT-AC14; task m4b AC 3)."""

from __future__ import annotations

import dataclasses
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from tempergraph.contracts import SessionResult
from tempergraph.executors.standins import standin

from .fixtures.workflows import crit, switched, two_step
from .test_run import DRAFT, REVIEW, go, judge, records


def block(rows: list[dict[str, Any]]) -> str:
    crits = [{"n": i, "status": "MET", "evidence": "notes.md:1", "place": "notes.md", "fix": "", **r}
             for i, r in enumerate(rows, 1)]
    return "Reviewed.\n```json\n" + json.dumps({"criteria": crits, "gap": False, "gap_unread": False,
                                                "confidence": 0.8, "summary": "one line"}) + "\n```"


CLEAN = block([{}, {}])


def two_blockers() -> Any:
    spec = two_step()
    units = dict(spec.units)
    gate = units["draft"].gate
    units["draft"] = dataclasses.replace(units["draft"], gate=dataclasses.replace(
        gate, criteria=(gate.criteria[0], crit("c-two"))))
    return dataclasses.replace(spec, units=units)


def first_judgement(repo: Path, first: str) -> dict[str, Any]:
    ex = standin("claude", steps=[DRAFT] * 4 + [REVIEW] * 2, judges=[judge(first)] + [judge(CLEAN)] * 6)
    go(repo, ex, two_blockers())
    return [r for r in records(repo) if r["kind"] == "judgement"][0]


def test_jdg_ac16_the_marks_of_each_blocker_are_ids_and_booleans(repo: Path) -> None:  # JDG-AC16, AC 3
    text = block([{"status": "PARTIAL", "evidence": "x", "unread": True},
                  {"status": "UNMET", "evidence": "x", "defect_in": "notes", "no_change": True}])
    rec = first_judgement(repo, text)
    assert rec["blockers"] == ["c-file", "c-two"]
    assert rec["marks"] == {"c-file": {"unread": True}, "c-two": {"defect_in": "notes", "no_change": True}}


def test_jdg_ac16_unread_on_a_blocker_graded_unmet_is_no_mark(repo: Path) -> None:  # JDG-AC16, JDG-B15, AC 3
    text = block([{"status": "UNMET", "evidence": "x", "unread": True},
                  {"status": "UNMET", "evidence": "x", "unread": True, "no_change": True}])
    rec = first_judgement(repo, text)
    assert rec["blockers"] == ["c-file", "c-two"]
    assert rec["marks"] == {"c-two": {"no_change": True}}  # JDG-B15: the mark counts on PARTIAL or UNVERIFIABLE only


def test_jdg_ac16_a_block_that_gives_no_mark_leaves_an_empty_object(repo: Path) -> None:  # JDG-AC16, AC 3
    rec = first_judgement(repo, block([{"status": "UNMET", "evidence": "x"}, {}]))
    assert rec["blockers"] == ["c-file"] and rec["marks"] == {}


def test_jdg_ac16_a_judgement_that_passes_leaves_an_empty_object(repo: Path) -> None:  # JDG-AC16, AC 3
    rec = first_judgement(repo, CLEAN)
    assert rec["blockers"] == [] and rec["marks"] == {}


def test_jdg_ac16_a_mark_holds_no_text(repo: Path) -> None:  # JDG-AC16, AC 3
    text = block([{"status": "PARTIAL", "evidence": "SECRET-CANARY", "fix": "SECRET-CANARY", "unread": True},
                  {"status": "UNMET", "evidence": "SECRET-CANARY", "fix": "SECRET-CANARY", "no_change": True}])
    rec = first_judgement(repo, text)
    assert "SECRET-CANARY" not in json.dumps(rec["marks"])


def test_jdg_ac16_a_defect_in_that_is_no_id_is_left_out_of_the_marks(repo: Path) -> None:  # JDG-AC16, JDG-B25, AC 3
    said = "SECRET-CANARY the earlier notes forgot a file"  # a judge may write a sentence where a key is asked
    text = block([{"status": "UNMET", "evidence": "x", "defect_in": said},
                  {"status": "UNMET", "evidence": "x", "defect_in": said, "no_change": True}])
    rec = first_judgement(repo, text)
    assert rec["blockers"] == ["c-file", "c-two"]
    assert rec["marks"] == {"c-two": {"no_change": True}}
    assert "SECRET-CANARY" not in json.dumps(rec["marks"])


def writes(name: str) -> Callable[[Any], SessionResult]:
    def reply(req: Any) -> SessionResult:
        (Path(req.workdir) / name).write_text("x\n")
        return DRAFT
    return reply


def idle(_req: Any) -> SessionResult:
    return DRAFT


def gates(repo: Path) -> list[dict[str, Any]]:
    return [r for r in records(repo) if r["kind"] == "gate" and r["unit"] == "draft"]


def test_evt_ac14_a_gate_record_says_the_step_changed_files(repo: Path) -> None:  # EVT-AC14, AC 3
    ex = standin("claude", steps=[writes("e1.txt"), REVIEW], judges=[judge(), judge()])
    go(repo, ex)
    assert gates(repo)[0]["changed"] is True


def test_evt_ac14_a_gate_record_says_the_step_changed_none(repo: Path) -> None:  # EVT-AC14, AC 3
    ex = standin("claude", steps=[idle, REVIEW], judges=[judge(), judge()])
    go(repo, ex)
    assert gates(repo)[0]["changed"] is False


def test_evt_ac14_a_gate_record_of_a_unit_with_no_step_session_holds_no_changed(repo: Path) -> None:  # EVT-AC14, AC 3
    from .test_routing import go as route_go
    from .test_routing import mode, recs
    route_go(repo, switched(), [mode("light")], [judge()])
    rows = [r for r in recs(repo, "gate") if r["unit"] == "mode"]
    assert rows and all("changed" not in r for r in rows)


def test_evt_ac14_a_council_unit_gate_record_holds_no_changed(repo: Path) -> None:  # EVT-AC14, AC 3
    from .test_council_run import Crew, council_wf
    from .test_council_run import go as council_go
    from .test_council_run import recs as council_recs
    council_go(repo, council_wf(rounds=1), Crew())
    rows = council_recs(repo, "gate")
    assert rows and all("changed" not in r for r in rows)


def test_evt_ac14_each_attempt_has_its_own_changed(repo: Path) -> None:  # EVT-AC14, AC 3
    ex = standin("claude", steps=[writes("f1.txt"), idle, REVIEW],
                 judges=[judge(block([{"status": "UNMET", "evidence": "x"}, {}])), judge(CLEAN), judge()])
    go(repo, ex, two_blockers())
    assert [g["changed"] for g in gates(repo)][:2] == [True, False]
