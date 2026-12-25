"""A seed grading keeps each pass as it is earned and `measured` says how far it got (AVR-B5 to AVR-B9, LVM-B4,
LVM-B13, LVM-B15, LVM-B16).

Stand-in executors only. Seeds are graded gate by gate, draft-bad, draft-good, out-bad, out-good, twice each, at
$0.01 a session; a kill is an error no handler catches."""

from __future__ import annotations

import copy
import io
import json
import re
import shutil
from pathlib import Path
from typing import Any

import pytest

from tempergraph.author.scaffold import read_session, scaffold
from tempergraph.cli.main import main
from tempergraph.executors.registry import Registry
from tempergraph.executors.scripted import answer

from .test_author_trial import SIGNALS, draft_judge, registry, seed_answers, seed_case, seeded, verdict
from .test_author_trial import repo as repo  # noqa: F401  the fixture
from .test_scaffold import session

MARKER = "zebra-evidence-marker"


class Killed(BaseException):
    """The process dies: nothing in the engine handles it."""


def kill(req: Any) -> Any:
    raise Killed


def make_pkg(tmp_path: Path, o: dict[str, Any] | None = None) -> Path:
    scaffold(read_session(session(tmp_path, o=copy.deepcopy(o or seeded()))), tmp_path / "out" / "release-notes")
    return tmp_path / "out" / "release-notes"


@pytest.fixture
def pkg(tmp_path: Path) -> Path:
    p = make_pkg(tmp_path)
    seed_case(p, "draft", "draft-good", {"rn-faithful": "MET"})
    seed_case(p, "draft", "draft-bad", {"rn-faithful": "UNMET"})
    seed_case(p, "outcome", "out-good", {"rn-complete": "MET"})
    seed_case(p, "outcome", "out-bad", {"rn-complete": "UNMET"})
    return p


def run(repo: Path, reg: Registry, *argv: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    code = main(list(argv), registry=reg, cwd=repo, out=out, err=err, signals=SIGNALS)
    return code, out.getvalue(), err.getvalue()


def grade(repo: Path, pkg: Path, judges: list[Any], *flags: str) -> tuple[int, str, str, Registry]:
    reg = registry([], judges)
    code, out, err = run(repo, reg, "author", "verify", str(pkg), "--judge-seeds", *flags)
    return code, out, err, reg


def killed(repo: Path, pkg: Path, judges: list[Any], *flags: str) -> None:
    with pytest.raises(Killed):
        grade(repo, pkg, [*judges, kill], *flags)


def record(pkg: Path) -> dict[str, Any]:
    return json.loads((pkg / "authoring.json").read_text())


def status(pkg: Path) -> str:
    return record(pkg)["verify"]["measured"]["status"]


def passes(pkg: Path) -> set[str]:
    return {f"{gate}/{sid}" for gate, by in record(pkg)["seeds_passed"].items() for sid in by}


def calls(reg: Registry) -> int:
    return len(reg.get("claude").calls)  # type: ignore[attr-defined]


ALL = {"draft/draft-bad", "draft/draft-good", "outcome/out-bad", "outcome/out-good"}


def edit(pkg: Path, gate: str, sid: str) -> None:
    path = pkg / "evals" / "calibration" / gate / sid / "fixture" / "workspace" / "notes.md"
    path.write_text(path.read_text() + "\n")


def test_one_wrong_pair_reads_misgraded_with_both_counts(pkg: Path, repo: Path) -> None:
    """AVR-AC10, AC 6, AC 8: the report, the record and the closing line hold both counts; a failed rung's exit."""
    code, out, _, _ = grade(repo, pkg, seed_answers(("MET", "MET")), "--json")
    doc = json.loads(out)
    assert code == 2 and doc["ok"] is False
    for measured in (doc["measured"], record(pkg)["verify"]["measured"]):
        assert (measured["status"], measured["pairs_expected"], measured["pairs_otherwise"]) == ("misgraded", 3, 1)
    code, out, _, _ = grade(repo, pkg, [draft_judge("MET"), draft_judge("MET")])
    last = out.splitlines()[-1]
    assert code == 2 and last.startswith("misgraded") and re.search(r"\b3\b", last) and re.search(r"\b1\b", last)


@pytest.mark.parametrize("cap", ["0.02", "0"])
def test_a_grading_stopped_by_its_cap_reads_interrupted(pkg: Path, repo: Path, cap: str) -> None:
    """AVR-AC11, AC 6: a cap after the first seed and one before the first pair."""
    code, out, _, _ = grade(repo, pkg, seed_answers(), "--cap", cap, "--json")
    assert code == 2 and json.loads(out)["measured"]["status"] == "interrupted" and status(pkg) == "interrupted"


def test_a_session_with_no_readable_answer_judges_nothing_and_reads_interrupted(pkg: Path, repo: Path) -> None:
    """AVR-B8: a judge that could not answer (a sign-in that ran out) is no pair graded otherwise."""
    nothing = [answer("no verdict block here", tools=("Read",), session_id="j")] * 8
    code, out, _, _ = grade(repo, pkg, nothing, "--json")
    assert code == 2 and json.loads(out)["measured"]["status"] == "interrupted" and passes(pkg) == set()


def test_a_killed_grading_reads_interrupted(pkg: Path, repo: Path) -> None:
    """AVR-AC11, AC 8."""
    killed(repo, pkg, [])
    assert status(pkg) == "interrupted" and record(pkg)["verify"]["ok"] is False
    assert record(pkg)["verify"]["rungs"]["judge_seeds"] == "failed"


def test_a_grading_with_no_seed_pair_reads_not_measured(tmp_path: Path, repo: Path) -> None:
    """AVR-AC11."""
    p = make_pkg(tmp_path, seeded() | {"final": [dict(seeded()["final"][0])]})
    code, out, _, reg = grade(repo, p, [], "--json")
    assert code == 2 and calls(reg) == 0 and json.loads(out)["measured"]["status"] == "not_measured"
    assert status(p) == "not_measured"


def test_a_kill_during_the_trial_does_not_leave_interrupted(pkg: Path, repo: Path) -> None:
    """AVR-AC11: every pair was reached, so the record says what the grading earned."""
    with pytest.raises(Killed):
        run(repo, registry([kill], seed_answers()), "author", "verify", str(pkg), "--trial", "--case", "case-1")
    assert status(pkg) == "partly_measured" and record(pkg)["verify"]["rungs"]["trial"] == "skipped"


def test_a_grading_that_ends_as_before_keeps_the_file(pkg: Path, repo: Path) -> None:
    """AVR-AC11 (AVR-B3): sessions ran and the record passed through `interrupted`, yet bytes and time are kept."""
    grade(repo, pkg, seed_answers(("MET", "MET")))
    path = pkg / "authoring.json"
    held, mtime = path.read_bytes(), path.stat().st_mtime_ns
    _, out, _, reg = grade(repo, pkg, [draft_judge("MET"), draft_judge("MET")], "--json")
    assert calls(reg) == 2 and "authoring.json" in json.loads(out)["unchanged"]
    assert path.read_bytes() == held and path.stat().st_mtime_ns == mtime


@pytest.mark.parametrize("has_record", [True, False])
def test_a_pass_earned_before_a_kill_is_recorded_and_carried(pkg: Path, repo: Path, has_record: bool) -> None:
    """LVM-AC10, AC 5, AC 8: also on a package with no `authoring.json`."""
    if not has_record:
        (pkg / "authoring.json").unlink()
    killed(repo, pkg, seed_answers()[:2])
    assert passes(pkg) == {"draft/draft-bad"} and status(pkg) == "interrupted"
    code, _, _, reg = grade(repo, pkg, seed_answers()[2:])
    assert code == 0 and calls(reg) == 6 and passes(pkg) == ALL


def test_a_half_wrong_seed_records_no_pass_and_stays_shown_after_a_kill(pkg: Path, repo: Path) -> None:
    """LVM-AC10: one of the two sessions gives another status; the shown seed is not lost."""
    killed(repo, pkg, seed_answers(("PARTIAL", "UNMET"))[:2])
    assert record(pkg)["seeds_passed"] == {}
    assert list(record(pkg)["seeds_shown"]["draft"]) == ["draft-bad"]


def test_a_seed_with_one_criterion_graded_otherwise_records_no_pass(tmp_path: Path, repo: Path) -> None:
    """LVM-AC10: a seed that expects `MET` on two criteria, the second graded `UNMET` in both sessions."""
    o = seeded()
    criteria = o["intermediate"]["draft"]["criteria"]
    criteria.append({**copy.deepcopy(criteria[1]), "id": "rn-dated", "text": "Every entry says when it merged"})
    p = make_pkg(tmp_path, o)
    seed_case(p, "draft", "draft-good", {"rn-faithful": "MET", "rn-dated": "MET"})
    seed_case(p, "draft", "draft-bad", {"rn-faithful": "UNMET", "rn-dated": "UNMET"})
    seed_case(p, "outcome", "out-good", {"rn-complete": "MET"})
    seed_case(p, "outcome", "out-bad", {"rn-complete": "UNMET"})
    bad, good = verdict("MET", "UNMET", "UNMET"), verdict("MET", "MET", "UNMET")  # rn-sections, faithful, dated
    code, _, _, _ = grade(repo, p, [bad, bad, good, good, *seed_answers()[4:]])
    assert code == 2 and passes(p) == ALL - {"draft/draft-good"}


def test_a_cap_removes_no_earlier_pass(pkg: Path, repo: Path) -> None:
    """LVM-AC10: the seeds after the one the cap stopped before keep their passes; the changed seed holds none."""
    grade(repo, pkg, seed_answers())
    edit(pkg, "draft", "draft-bad")
    code, _, _, reg = grade(repo, pkg, [], "--cap", "0")
    assert code == 2 and calls(reg) == 0 and passes(pkg) == ALL - {"draft/draft-bad"}


def test_the_reasons_of_a_killed_grading_can_be_read(pkg: Path, repo: Path) -> None:
    """LVM-AC7, AC 4: the round graded wrong, with the judge's words, and none of them in the package."""
    def said(status: str) -> Any:
        rows = [{"n": n, "status": s, "evidence": MARKER, "defect_in": None, "no_change": False}
                for n, s in ((1, "MET"), (2, status))]
        return answer("```json\n" + json.dumps({"criteria": rows, "gap": False, "confidence": 0.9}) + "\n```",
                      tools=("Read",), session_id="j-draft")

    killed(repo, pkg, [said("MET"), said("UNMET")])
    reg = registry([], [])
    code, out, _ = run(repo, reg, "evals", "reasons", "release-notes", "draft")  # registered by rung 6
    assert code == 0 and calls(reg) == 0
    assert "draft-bad rn-faithful: expected UNMET, given MET" in out and "round 1" in out and "round 2" not in out
    assert MARKER in out
    assert not [p for p in pkg.rglob("*") if p.is_file() and MARKER.encode() in p.read_bytes()]


def test_progress_counts_the_planned_sessions_and_json_has_none(pkg: Path, repo: Path) -> None:
    """LVM-AC8, AC 3: three seeds, two of them carried."""
    grade(repo, pkg, seed_answers())
    shutil.rmtree(pkg / "evals" / "calibration" / "outcome" / "out-good")
    edit(pkg, "draft", "draft-bad")
    _, _, err, _ = grade(repo, pkg, [draft_judge("UNMET"), draft_judge("UNMET")])
    lines = [ln for ln in err.splitlines() if " of " in ln]
    assert len(lines) == 2 and "1 of 2" in lines[0] and "rn-faithful UNMET" in lines[0] and "$0.01" in lines[0]
    edit(pkg, "draft", "draft-bad")
    _, out, err, reg = grade(repo, pkg, [draft_judge("UNMET"), draft_judge("UNMET")], "--json")
    assert calls(reg) == 2 and " of 2" not in err and " of 2" not in out
