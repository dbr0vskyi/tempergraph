"""A run keeps the one fact "a file a grade cites changed" (JBC-AC3, JBC-AC8; task jm1 AC 3, AC 6)."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from tempergraph.executors.standins import answer, standin
from tempergraph.store.layout import run_dir, state_root_path

from .fixtures.workflows import two_step
from .test_judge_grades_kept import kept
from .test_run import DRAFT, REVIEW, go, judge, records


def verdict(place: str, status: str = "PARTIAL") -> str:
    row = {"n": 1, "status": status, "evidence": "seen" if status == "MET" else "wrong", "place": place,
           "fix": "", "unread": False}
    return "Reviewed.\n```json\n" + json.dumps({"criteria": [row], "gap": False, "gap_unread": False,
                                                "confidence": 0.8, "summary": "one line"}) + "\n```"


def second_step(effect: Callable[[Path], None]) -> Any:
    def reply(req: Any) -> Any:
        effect(Path(req.workdir))
        return answer("Wrote notes.md\nARTIFACT notes: notes.md", session_id="s-draft-2")
    return reply


def run(repo: Path, place: str, effect: Callable[[Path], None]) -> list[dict[str, Any]]:
    ex = standin("claude", steps=[DRAFT, second_step(effect), REVIEW],
                 judges=[judge(verdict(place)), judge(verdict("", "MET")), judge(verdict("", "MET"))])
    go(repo, ex, two_step())
    return [r for r in records(repo) if r["kind"] == "judgement" and r["unit"] == "draft"]


def touch(work: Path) -> None:
    (work / "README.md").write_text("changed between the attempts\n")


def test_jbc_ac3_an_unchanged_cited_file_is_recorded_as_unchanged(repo: Path) -> None:  # JBC-AC3
    recs = run(repo, "README.md:1", lambda w: None)
    doc = kept(repo)
    assert doc is not None
    digests = doc["grades"][0]["files"]
    assert list(digests) == ["README.md"] and len(digests["README.md"]) == 16
    assert recs[1]["files_since"] == {"c-file": {"cited": 1, "changed": 0}}


def test_jbc_ac3_a_cited_file_the_step_edited_is_recorded_as_changed(repo: Path) -> None:  # JBC-AC3
    recs = run(repo, "README.md:1", touch)
    assert recs[1]["files_since"] == {"c-file": {"cited": 1, "changed": 1}}


def test_jbc_ac3_a_grade_that_cites_no_file_records_none(repo: Path) -> None:  # JBC-AC3
    recs = run(repo, "somewhere in the text", lambda w: None)
    doc = kept(repo)
    assert doc is not None and doc["grades"][0]["files"] == {}
    assert recs[1]["files_since"] == {"c-file": {"cited": 0, "changed": 0}}


def test_jbc_ac8_a_kept_file_with_no_digests_leaves_the_fact_absent(repo: Path) -> None:  # JBC-AC8
    def old_file(work: Path) -> None:  # the first attempt's file as an earlier release wrote it
        p = run_dir(state_root_path(repo), "demo", "T-1") / "evidence" / "judgements" / "draft" / "1.1.json"
        doc = json.loads(p.read_text())
        doc["schema_version"] = 1
        doc.pop("grades")
        p.write_text(json.dumps(doc))

    recs = run(repo, "README.md:1", old_file)
    assert "files_since" not in recs[1]
