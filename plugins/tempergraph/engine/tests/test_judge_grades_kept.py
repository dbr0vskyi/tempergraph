"""A run keeps every grade that is not met and both passes of a re-read (GJF-AC1, GJF-AC6, JDG-AC15; task jm1 AC 1, AC 2)."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

from tempergraph.catalog import Catalog
from tempergraph.constants import ExitCode
from tempergraph.contracts import InfraCause
from tempergraph.executors.standins import ScriptedExecutor, answer, standin
from tempergraph.run.runner import resume
from tempergraph.store.layout import run_dir, state_root_path

from .fixtures.workflows import crit, two_step
from .test_cli import cli
from .test_run import DRAFT, NO_SLEEP, REVIEW, go, judge, records, registry

LONG = "e" * 500


def three() -> Any:
    """The draft gate grades two blockers, `c-file` and `c-two`, and one warning, `w1`."""
    spec = two_step()
    units = dict(spec.units)
    gate = units["draft"].gate
    units["draft"] = dataclasses.replace(units["draft"], gate=dataclasses.replace(
        gate, criteria=(gate.criteria[0], crit("c-two"), crit("w1", severity="warning"))))
    return dataclasses.replace(spec, units=units)


def block(rows: list[dict[str, Any]], gap: bool = False, gap_unread: bool = False) -> str:
    crits = [{"n": i, "evidence": "", "place": "", "fix": "", "unread": False, **r} for i, r in enumerate(rows, 1)]
    return "Reviewed.\n```json\n" + json.dumps({"criteria": crits, "gap": gap, "gap_unread": gap_unread,
                                                "confidence": 0.8, "summary": "one line"}) + "\n```"


def met() -> dict[str, Any]:
    return {"status": "MET", "evidence": "notes.md:1 shows it"}


CLEAN = block([met(), met(), met()])  # noqa: E305


def drive(repo: Path, judges: list[str], steps: int = 3) -> tuple[Any, ScriptedExecutor]:
    ex = standin("claude", steps=[DRAFT] * steps + [REVIEW] * 2,
                 judges=[judge(t) for t in judges] + [judge(CLEAN)] * 4)
    return go(repo, ex, three()), ex


def kept(repo: Path, visit: int = 1, attempt: int = 1) -> dict[str, Any] | None:
    p = (run_dir(state_root_path(repo), "demo", "T-1") / "evidence" / "judgements" / "draft"
         / f"{visit}.{attempt}.json")
    return json.loads(p.read_text()) if p.exists() else None


def grades_of(doc: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    out: dict[str, list[dict[str, Any]]] = {}
    for g in doc["grades"]:
        out.setdefault(g["criterion"], []).append(g)
    return out


def test_gjf_ac1_every_grade_not_met_is_kept(repo: Path) -> None:  # GJF-AC1
    first = block([
        {"status": "PARTIAL", "unread": True, "evidence": "not opened", "place": "notes.md:3", "fix": "open notes.md"},
        {"status": "UNMET", "evidence": LONG, "place": "notes.md:9", "fix": "write it"},
        {"status": "UNMET", "evidence": "the heading is missing"}])
    out, _ = drive(repo, [first, CLEAN], steps=2)
    assert out.exit_code is not ExitCode.PAUSED
    doc = kept(repo)
    assert doc is not None
    got = grades_of(doc)
    assert set(got) == {"c-file", "c-two", "w1"}
    a, b, w = got["c-file"][0], got["c-two"][0], got["w1"][0]
    assert (a["severity"], a["status"], a["place"], a["fix"]) == ("blocker", "PARTIAL", "notes.md:3", "open notes.md")
    assert a["marks"] == {"unread": True}
    assert (b["severity"], b["status"]) == ("blocker", "UNMET") and len(b["evidence"]) <= 400 and b["clipped"]
    assert (w["severity"], w["status"], w["evidence"]) == ("warning", "UNMET", "the heading is missing")
    assert w["given"] == {"evidence": True, "place": False, "fix": False}
    assert [r["criterion"] for r in doc["blockers"]] == ["c-file", "c-two"]  # the key of the earlier files stays
    assert kept(repo, 1, 2) is None  # the passing attempt keeps nothing


def test_gjf_ac6_a_reread_keeps_the_first_grades_it_replaced(repo: Path) -> None:  # GJF-AC6, JDG-AC15, AC 2
    unread = {"status": "PARTIAL", "unread": True, "evidence": "not opened", "place": "notes.md", "fix": "open notes.md"}
    # (1) the re-read grades the criterion MET: the first grade is kept, replaced, and nothing for the MET one
    out, _ = drive(repo, [block([unread, met(), met()]), CLEAN], steps=2)
    assert out.exit_code is ExitCode.FINISHED, out.message
    doc = kept(repo)
    assert doc is not None and [(g["criterion"], g.get("replaced")) for g in doc["grades"]] == [("c-file", True)]
    assert doc["grades"][0]["place"] == "notes.md" and doc["grades"][0]["fix"] == "open notes.md"
    rec = [r for r in records(repo) if r["kind"] == "judgement"][0]
    assert rec["reread"]["first"] == {"c-file": "PARTIAL", "c-two": "MET", "w1": "MET"}
    assert rec["blockers"] == []


def test_gjf_ac6_a_reread_that_grades_the_same_again_keeps_the_criterion_twice(repo: Path) -> None:  # GJF-AC6
    unread = {"status": "PARTIAL", "unread": True, "evidence": "not opened", "place": "notes.md", "fix": "open notes.md"}
    again = {"status": "PARTIAL", "unread": True, "evidence": "still not opened", "place": "notes.md", "fix": "open it"}
    out, _ = drive(repo, [block([unread, met(), met()]), block([again, met(), met()])], steps=1)
    assert out.exit_code is ExitCode.PAUSED
    doc = kept(repo)
    assert doc is not None
    rows = grades_of(doc)["c-file"]
    assert len(rows) == 2
    assert sorted(bool(r.get("replaced")) for r in rows) == [False, True]
    assert next(r for r in rows if r.get("replaced"))["evidence"] == "not opened"
    assert next(r for r in rows if not r.get("replaced"))["evidence"] == "still not opened"


def test_gjf_ac6_a_marked_gap_with_every_grade_met_keeps_nothing(repo: Path) -> None:  # GJF-AC6
    out, _ = drive(repo, [block([met(), met(), met()], gap=True, gap_unread=True), CLEAN], steps=2)
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert kept(repo) is None
    rec = [r for r in records(repo) if r["kind"] == "judgement"][0]
    assert set(rec["reread"]["first"].values()) == {"MET"}


def test_gjf_ac6_a_reread_that_failed_on_infrastructure_keeps_the_first_grades(repo: Path) -> None:  # GJF-AC6
    """The re-read ran and gave no judgement: the first grades are kept, and `status --detail` shows them on that
    attempt and none on the next one, which grades every criterion MET."""
    unread = {"status": "PARTIAL", "unread": True, "evidence": "not opened", "place": "notes.md", "fix": "open it"}
    lost = answer("", infra_cause=InfraCause.CONNECTION)
    ex = standin("claude", steps=[DRAFT] * 3 + [REVIEW] * 2,
                 judges=[judge(block([unread, met(), met()]))] + [lost] * 8)
    out = go(repo, ex, three())
    assert out.exit_code is ExitCode.BUDGET_OR_INFRA, out.message
    doc = kept(repo)
    assert doc is not None
    assert [(g["criterion"], g["evidence"], g.get("replaced")) for g in doc["grades"]] == [("c-file", "not opened", True)]
    ex.judges[:] = [judge(CLEAN)] * 4
    out = resume(three(), "T-1", repo, registry(ex), decision="retry",
                 settings=dataclasses.replace(NO_SLEEP, operator_reason="environment"))
    assert out.exit_code is ExitCode.FINISHED, out.message
    cat = Catalog(specs={"demo": three()})
    code, shown, err = cli(repo, None, "status", "demo/T-1", "--detail", "--json", "--unit", "draft", catalog=cat)
    assert code == 0, err
    attempts = [a for v in shown["units"][0]["visits"] for a in v["attempts"]]
    last = attempts[-1]["judge"]
    assert [(g["criterion"], g.get("replaced")) for g in attempts[0]["judge"]["grades"]] == [("c-file", True)]
    assert len(attempts) == 2 and last["met"] == last["total"] == 3 and "grades" not in last, last


def test_jdg_ac15_a_judgement_with_no_reread_holds_no_first_statuses(repo: Path) -> None:  # JDG-AC15
    out, _ = drive(repo, [CLEAN], steps=2)
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert all("reread" not in r for r in records(repo) if r["kind"] == "judgement")
