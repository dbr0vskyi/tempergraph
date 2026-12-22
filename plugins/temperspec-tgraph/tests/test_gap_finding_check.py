"""The check of the gate of a gap's reading (spec gap-finding-check, GFC-*): what it reads as a citation, what it fails,
and fixture runs of the package in which a failed check starts no judge session and the retry's brief names the place."""

from __future__ import annotations

import dataclasses
import json
import shutil
import time
from pathlib import Path
from typing import Any

import pytest
import test_parallel_reading as pr
from tempergraph.constants import ExitCode
from tempergraph.contracts import SessionRequest, SessionResult
from tempergraph.executors.registry import Registry
from tempergraph.executors.standins import answer
from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts, run_check
from tempergraph.run.runner import RunSettings, resume, start

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
OUTCOME = json.loads((ROOT / "outcome.json").read_text(encoding="utf-8"))
WIDE = ("The findings name each file they rest on with its line ranges or ids, and list no file that exists in the "
        "workspace as not read")


# -- the check on a hand-built context -----------------------------------------------------------------------------


def _result(work: Path, finding: str | None = None, *, artifacts: dict[str, Any] | None = None,
            item: str | None = None) -> Any:
    values = {} if finding is None else {"read_gap": {"gap_finding": finding}}
    ctx = CheckContext(unit="read_gap", workdir=work, request={}, artifacts=artifacts or {}, values=values, item=item,
                       git=GitFacts(), allow=SPEC.allow_commands, out_dir=work.parent / f"{work.name}.out",
                       deadline_at=time.monotonic() + 60)
    return run_check(SPEC.units["read_gap"].gate, ctx)[0]


def _check(work: Path, finding: str | None = None, *, artifacts: dict[str, Any] | None = None,
           item: str | None = None) -> list[Any]:
    return list(_result(work, finding, artifacts=artifacts, item=item).findings)


def _cited(found: list[Any]) -> list[Any]:
    return [f for f in found if f.criterion == "ts-rdg-cited"]


def _fails(found: list[Any]) -> list[Any]:
    return [f for f in _cited(found) if f.status == "fail"]


def _says(found: list[Any]) -> str:
    return " ".join(f"{f.place} {f.message} {f.fix}" for f in _fails(found))


def _repo(root: Path) -> Path:
    (root / "src").mkdir(parents=True)
    (root / "docs").mkdir()
    (root / "src" / "a.py").write_text("".join(f"line {n}\n" for n in range(1, 41)), encoding="utf-8")
    spec = ["# Spec", ""] + ["filler"] * 37  # line 40 holds GFC-B1, line 41 holds GFC-B11
    spec[39:39] = ["### GFC-B1 x"]
    spec += ["### GFC-B11 y", "criterion ts-dis-form"] + ["tail"] * 25
    (root / "docs" / "a.spec.md").write_text("\n".join(spec) + "\n", encoding="utf-8")
    return root


def test_gfc_ac1_citations_are_code_spans_with_lines_and_ids(tmp_path: Path) -> None:  # GFC-AC1, AC 1
    work = _repo(tmp_path)
    ok = ["`src/a.py:3-9` holds it.", "`docs/a.spec.md` (lines 40-41, GFC-B1) holds it.", "`src/a.py:3`",
          "`src/a.py:1-2, 5 and 9`", "`src/a.py` (line 4)", "`src/a.py` (lines 3-9)"]
    for text in ok:
        assert _fails(_check(work, text)) == [], text
    assert [f.status for f in _cited(_check(work, "`src/a.py:3-9` holds it."))] == ["pass"]
    # a path outside a code span, a name with no folder and a web address are no citation
    for text in ("src/gone.py (lines 1-5) holds it", "`gone.py:3` holds it", "`https://example.com/gone.html` (lines 1-5)",
                 "Searched the workspace and found nothing."):
        assert [f.status for f in _cited(_check(work, text))] == ["pass"], text


def test_gfc_ac1_the_grammar_of_a_range_and_of_an_id(tmp_path: Path) -> None:  # GFC-AC1, AC 1
    work = _repo(tmp_path)
    for text, named in (("`src/a.py:9-3`", "9-3"), ("`src/a.py:0`", "0"), ("`src/a.py` (lines 0-4)", "0-4")):
        found = _fails(_check(work, text))
        assert found and "src/a.py" in _says(found) and named in _says(found), text
    # a lower-case spec id is no id; in a slash list the first id is read
    assert _fails(_check(work, "`docs/a.spec.md` (gfc-b99)")) == []
    assert _fails(_check(work, "`docs/a.spec.md` (GFC-B1/99)")) == []
    assert "GFC-B99" in _says(_check(work, "`docs/a.spec.md` (GFC-B99/1)"))


def test_gfc_ac1_the_value_of_the_step_is_read_else_its_artifact_and_none_fails(tmp_path: Path) -> None:  # GFC-AC1
    work = _repo(tmp_path)
    (work / "gap_finding.md").write_text("`src/gone.py:3` is cited as `src/missing.py:3`", encoding="utf-8")
    from_file = _check(work, artifacts={"read_gap": {"gap_finding": "gap_finding.md"}})
    assert "src/missing.py" in _says(from_file)
    assert "gap_finding" in _says(_check(work))  # neither readable
    assert _fails(_check(work, "`src/a.py:1`")) == []


def test_gfc_ac1_a_pattern_names_no_file_and_a_missing_file_is_told_how_to_be_written(tmp_path: Path) -> None:  # GFC-AC1
    work = _repo(tmp_path)
    for text in ("All specs in `docs/specs/*.spec.md` say so.", "See `src/{a,b}.py`.", "The form `docs/<name>.spec.md`.",
                 "Not read: `src/*.py`"):
        assert _fails(_check(work, text)) == [], text
    said = _says(_check(work, "Searched `src/cache/store.py`: no such file."))
    assert "src/cache/store.py" in said and "plain text, not in a code span" in said


def test_gfc_ac1_a_file_that_cannot_be_read_as_text_passes(tmp_path: Path) -> None:  # GFC-AC1
    work = _repo(tmp_path)
    (work / "src" / "blob.bin").write_bytes(b"\xff\xfe\x00\x80" * 50)
    assert _fails(_check(work, "`src/blob.bin:900` (GFC-B1)")) == []


def test_gfc_ac3_a_file_over_the_read_limit_is_checked_whole(tmp_path: Path) -> None:  # GFC-AC3, GFC-AC4, AC 1
    work = _repo(tmp_path)
    rows = ["x" * 19] * 60_000  # 1,200,000 bytes: more than a check's read of a file keeps
    rows[59_989] = "### GFC-B9 held far down the file"
    (work / "src" / "big.md").write_text("\n".join(rows) + "\n", encoding="utf-8")
    assert _fails(_check(work, "`src/big.md:59000-59990` (GFC-B9)")) == []
    assert _fails(_check(work, "`src/big.md` (line 59999, GFC-B9)")) == []
    assert "60000" in _says(_check(work, "`src/big.md:59000-60001`"))
    assert "GFC-B8" in _says(_check(work, "`src/big.md` (GFC-B8)"))


def test_gfc_ac3_a_range_ends_inside_its_file_and_an_id_is_held(tmp_path: Path) -> None:  # GFC-AC3, GFC-AC4, AC 1
    work = _repo(tmp_path)
    found = _fails(_check(work, "`src/a.py:30-45` holds it"))
    assert "src/a.py" in _says(found) and "30-45" in _says(found) and "40" in _says(found)
    assert _fails(_check(work, "`src/a.py:30-40`")) == []
    assert "41" in _says(_check(work, "`src/a.py` (line 41)"))
    assert _fails(_check(work, "`src/a.py:1-2`, `src/a.py:50`")) != []
    # ids: the file holds GFC-B11, not GFC-B1 beyond line 40; ts-dis-form is held
    work2 = _repo(tmp_path / "w2")
    only = work2 / "docs" / "only.spec.md"
    only.write_text("### GFC-B11 y\n", encoding="utf-8")
    bad = _check(work2, "`docs/only.spec.md` (GFC-B1)")
    assert "docs/only.spec.md" in _says(bad) and "GFC-B1" in _says(bad)
    assert _fails(_check(work2, "`docs/a.spec.md` (ts-dis-form)")) == []
    assert _fails(_check(work2, "`docs/only.spec.md` (GFC-B11)")) == []
    assert "GFC-B2" in _says(_check(work2, "`docs/a.spec.md` (lines 3-9, GFC-B2)"))


def test_gfc_ac5_an_id_beside_its_lines_is_ten_lines_away_at_most(tmp_path: Path) -> None:  # GFC-AC4, GFC-AC5, AC 1
    work = _repo(tmp_path)  # GFC-B1 on line 40
    assert _fails(_check(work, "`docs/a.spec.md` (GFC-B1, lines 50-60)")) == []
    found = _check(work, "`docs/a.spec.md` (GFC-B1, lines 51-60)")
    assert all(s in _says(found) for s in ("docs/a.spec.md", "GFC-B1", "51-60"))
    assert _fails(_check(work, "`docs/a.spec.md` (GFC-B1)")) == []  # no lines, wherever it is held
    assert _fails(_check(work, "`docs/a.spec.md` (GFC-B1, lines 30-31)")) == []  # ten lines before
    # an id held on two lines is near its lines when either line is: lines 40 and 200 hold it
    twice = ["filler"] * 210
    twice[39] = twice[199] = "### GFC-B5 z"
    (work / "docs" / "twice.spec.md").write_text("\n".join(twice) + "\n", encoding="utf-8")
    assert _fails(_check(work, "`docs/twice.spec.md` (GFC-B5, lines 195-205)")) == []
    assert _fails(_check(work, "`docs/twice.spec.md` (GFC-B5, lines 38-42)")) == []
    assert "GFC-B5" in _says(_check(work, "`docs/twice.spec.md` (GFC-B5, lines 100-110)"))


def test_gfc_ac3_at_most_six_places_are_listed_each_with_its_fix(tmp_path: Path) -> None:  # GFC-AC3
    work = _repo(tmp_path)
    text = " ".join(f"`src/gone{n}.py:1`" for n in range(9)) + " `src/a.py:99`"
    found = _fails(_check(work, text))
    assert len(found) == 6 and all(f.fix for f in found)
    assert "cite lines inside the file" in _says(_check(work, "`src/a.py:99`"))
    assert "name only files that exist in the workspace" in _says(_check(work, "`src/gone.py:1`"))
    assert "cite an id the file holds" in _says(_check(work, "`docs/a.spec.md` (GFC-B77)"))


# -- fixture runs of the package ------------------------------------------------------------------------------------


class Script(pr.Stand):
    """The stand-in executor of the reading tests whose reading replies are scripted: item -> replies in order, the
    last one repeated."""

    def __init__(self, replies: dict[str, list[str]], **kw: Any) -> None:
        super().__init__(**kw)
        self.replies = replies

    def run_step(self, req: SessionRequest, sink: Any) -> SessionResult:
        unit, item = self.whose(req)
        if unit == "read_gap" and item in self.replies:
            row = self._enter("step", req)
            try:
                n = self.count("step", "read_gap", item)
                line = self.replies[item][min(n, len(self.replies[item])) - 1]
                return answer(f"Read.\nARTIFACT gap_finding: {line}", session_id=f"s-{item}-{n}")
            finally:
                self._leave(row)
        return super().run_step(req, sink)


FILES = {"src/a.py": "".join(f"line {n}\n" for n in range(1, 41)),
         "docs/a.spec.md": "### GFC-B1 x\n\ntext\n"}


def _spec() -> Any:
    """The package's spec with the check of every gate but that of `read_gap` swapped for one that passes."""
    base = pr._spec()
    units = dict(base.units)
    units["read_gap"] = dataclasses.replace(units["read_gap"], gate=SPEC.units["read_gap"].gate)
    return dataclasses.replace(base, units=units)


def _run(tmp_path: Path, ex: pr.Stand) -> Any:
    repo = pr._repo(tmp_path / "repo", FILES)
    reg = Registry()
    reg.register(ex)
    try:
        settings = RunSettings(sleep=lambda s: None, flags={"code_mode.arm": "single"})
        return start(_spec(), pr.TASK, {"request": "x"}, repo, reg, settings)
    except pr.Stop:
        return None


@pytest.mark.parametrize("bad,place", [
    ("`docs/gone.spec.md:3-9` holds it", "docs/gone.spec.md"),  # GFC-AC2: a file that does not exist
    ("`../other/a.md` (lines 1-2) holds it", "../other/a.md"),  # GFC-AC2: a path outside the workspace
    ("`src/a.py:35-50` holds it", "35-50"),  # GFC-AC3: a range past the end
    ("`docs/a.spec.md` (GFC-B7) holds it", "GFC-B7"),  # GFC-AC4: an id the file does not hold
])
def test_gfc_ac2_a_citation_the_workspace_does_not_hold_fails_before_the_judge(
        tmp_path: Path, bad: str, place: str) -> None:  # GFC-AC2, GFC-AC3, GFC-AC4, AC 1
    good = "`src/a.py:30-40` and `docs/a.spec.md` (GFC-B1) hold it"
    ex = Script({"G1": [bad, good]}, gaps=2)
    out = _run(tmp_path, ex)
    assert out is not None and out.exit_code is ExitCode.FINISHED, getattr(out, "message", None)
    reads = [s for s in ex.sessions if (s["kind"], s["unit"], s["item"]) == ("step", "read_gap", "G1")]
    assert len(reads) == 2
    assert place in str(reads[1]["prompt"])  # the retry's brief names the place
    assert place not in str(reads[0]["prompt"])
    judged = [s for s in ex.sessions if (s["kind"], s["unit"], s["item"]) == ("judge", "read_gap", "G1")]
    assert len(judged) == 1  # none for the failed attempt, one for the retry that cites what exists
    assert good in str(judged[0]["prompt"]) and bad not in str(judged[0]["prompt"])
    assert judged[0]["start"] >= reads[1]["end"]  # the judge came after the retry, not after the first reply


# -- places listed as not read (R2) ----------------------------------------------------------------------------------

FIX_UNREAD = "read it and answer from it, or say what stops you from reading it"


def test_gfc_ac6_an_existing_file_listed_as_not_read_fails_with_the_fix(tmp_path: Path) -> None:  # GFC-AC6, AC 2, AC 3
    work = _repo(tmp_path)
    found = _fails(_check(work, "Searched. Not read: `src/a.py:10-40`"))
    assert found and "src/a.py" in _says(found) and FIX_UNREAD in _says(found)
    assert "src/a.py" in _says(_check(work, "Not read: `src/a.py`, `src/gone.py` Reach: `docs/a.spec.md`"))
    # a place that does not exist, a stated search, a file after Reach: and an uncertainty row with no place pass
    for text in ("Not read: `src/gone.py:900`", "I searched src and found nothing.",
                 "`src/a.py:1-3` holds it. Not read: `src/gone.py` Reach: `src/a.py` and `docs/a.spec.md`",
                 "Not answered: the rows do not say; I searched `src/a.py:1-3` and found no rule."):
        assert _fails(_check(work, text)) == [], text
    # the places listed as not read share the 6 places of the other fixes
    many = " ".join(f"`src/gone{n}.py:1`" for n in range(5)) + " Not read: `src/a.py`, `docs/a.spec.md`, `src/a.py:1`"
    assert len(_fails(_check(work, many))) <= 6


def test_gfc_ac6_a_listed_unread_file_is_retried_and_the_others_pass(tmp_path: Path) -> None:  # GFC-AC6, AC 2
    # a reply ends with text after its last code span: the engine drops a backtick that ends the marker line
    ex = Script({"G1": ["Searched src. Not read: `src/a.py:10-40` is too long.",
                        "`src/a.py:1-3` holds it. Not read: `src/gone.py` is not in the workspace."],
                 "G2": ["Not answered: the rows say nothing; searched `docs/a.spec.md`, found no rule."]}, gaps=3)
    out = _run(tmp_path, ex)
    assert out is not None and out.exit_code is ExitCode.FINISHED, getattr(out, "message", None)

    def sessions(kind: str, item: str) -> list[Any]:
        return [s for s in ex.sessions if (s["kind"], s["unit"], s["item"]) == (kind, "read_gap", item)]

    assert len(sessions("step", "G1")) == 2 and FIX_UNREAD in str(sessions("step", "G1")[1]["prompt"])
    assert len(sessions("judge", "G1")) == 1
    assert len(sessions("step", "G2")) == 1 and len(sessions("judge", "G2")) == 1  # reaches its judge


def test_gfc_ac6_the_check_fixtures_pass_and_fail_as_their_folders_say(tmp_path: Path) -> None:  # GFC-AC6, AC 2
    folders = sorted((ROOT / "evals" / "checks" / "read_gap").glob("must-*/*"))
    assert {f.parent.name for f in folders} == {"must-pass", "must-fail"}
    for n, folder in enumerate(folders):
        work = tmp_path / f"case{n}" / "work"  # a copy: the check writes beside its folder
        shutil.copytree(folder, work)
        found = _check(work, artifacts={"read_gap": {"gap_finding": "gap_finding.md"}})
        if folder.parent.name == "must-pass":
            assert _fails(found) == [] and _cited(found), folder
        else:
            assert _fails(found), folder  # each must-fail finding names ts-rdg-cited


# -- what the step and the judge are told (R3, R4) -------------------------------------------------------------------

OBEY = "`src/a.py:30-40` and `docs/a.spec.md` (GFC-B1) hold it. Not read: `src/gone.py`"


def _first_prompt_and_judge(tmp_path: Path) -> tuple[ExitCode, str, list[Any], str]:
    ex = Script({"G1": [OBEY]}, gaps=2)
    out = _run(tmp_path, ex)
    assert out is not None
    reads = [s for s in ex.sessions if (s["kind"], s["unit"], s["item"]) == ("step", "read_gap", "G1")]
    judged = [s for s in ex.sessions if (s["kind"], s["unit"], s["item"]) == ("judge", "read_gap", "G1")]
    return out.exit_code, " ".join(str(reads[0]["prompt"]).split()), reads, str(judged[0]["prompt"]) if judged else ""


def test_gfc_ac8_the_first_prompt_names_what_the_check_fails(tmp_path: Path) -> None:  # GFC-AC8, AC 4
    _code, prompt, _reads, _judge = _first_prompt_and_judge(tmp_path)
    low = prompt.lower()
    for phrase in ("file the workspace does not hold", "past the end", "id its file does not hold",
                   "existing file listed as not read"):
        assert phrase in low, phrase


def test_gfc_ac9_the_first_prompt_shows_the_citation_and_the_unread_list(tmp_path: Path) -> None:  # GFC-AC9, AC 4
    _code, prompt, _reads, _judge = _first_prompt_and_judge(tmp_path)
    for shown in ("`src/a.py:30-45`", "`docs/a.spec.md` (lines 3-9, GFC-B2)", "root of the workspace",
                  "Not read: `", "`Answered:`", "`Not answered:`", "at most 2,400 characters", "one line"):
        assert shown in prompt, shown
    assert "ending of the path of one file" in prompt.lower()  # GFC-AC9: a path may be a short ending


def test_gfc_ac10_a_reply_that_obeys_the_marker_rule_passes_on_its_first_attempt(tmp_path: Path) -> None:
    # GFC-AC10, AC 4
    code, prompt, reads, judge = _first_prompt_and_judge(tmp_path)
    assert "ARTIFACT gap_finding:" in prompt and "start of its line" in prompt and "no markup" in prompt
    assert "no line break" in prompt
    assert code is ExitCode.FINISHED and len(reads) == 1 and judge


def test_gfc_ac7_the_judge_input_of_a_passing_finding_holds_the_checks_result(tmp_path: Path) -> None:
    # GFC-AC7, AC 3
    _code, _prompt, _reads, judge = _first_prompt_and_judge(tmp_path)
    # the engine writes this line into the judge's input only from the result of the check it ran on the finding
    assert "Check result: PASS" in judge and "- finding pass ts-rdg-cited gap_finding" in judge
    assert OBEY in judge


# -- what stays (R5) ---------------------------------------------------------------------------------------------------


def test_gfc_ac7_a_judge_block_runs_the_retry_once_and_the_gate_behaviour_stays(tmp_path: Path) -> None:
    # GFC-AC7, AC 5: G1 cites a place that exists, its judge blocks ts-rdg-answers once; G2 is over the size and cites
    # nothing; G3 says what it searched; G4 is an uncertainty row
    big = "x" * 3000
    ex = Script({"G1": ["`src/a.py:30-40` holds it"], "G2": [big], "G3": ["I searched src and found nothing."],
                 "G4": ["Not answered: the rows say nothing; searched `docs/a.spec.md`, found no rule."]},
                gaps=4, unmet={"G1": 1})
    out = _run(tmp_path, ex)
    assert out is not None and out.exit_code is ExitCode.FINISHED, getattr(out, "message", None)

    def sessions(kind: str, item: str) -> list[Any]:
        return [s for s in ex.sessions if (s["kind"], s["unit"], s["item"]) == (kind, "read_gap", item)]

    assert len(sessions("step", "G1")) == 2 and len(sessions("judge", "G1")) == 2  # one retry, then it passes
    for item in ("G2", "G3", "G4"):
        assert len(sessions("step", item)) == 1, item
    (prompt,) = ex.prompts("discovery")
    assert "G2: " + big in prompt  # kept whole
    assert "Not answered: the rows say nothing" in prompt  # the uncertainty row's finding reaches the next steps
    log = next(tmp_path.rglob("run.jsonl"))
    records = [json.loads(ln) for ln in log.read_text().splitlines() if '"value_overflow"' in ln]
    assert [(r["item"], r["chars"], r["outcome"]) for r in records] == [("G2", 3000, "kept")]


# -- the records ---------------------------------------------------------------------------------------------------


def _criterion(cid: str) -> dict[str, Any]:
    return next(c for c in OUTCOME["intermediate"]["read_gap"]["criteria"] if c["id"] == cid)


def test_gfc_ac7_the_check_verifies_cited_and_the_judge_answers(tmp_path: Path) -> None:  # GFC-AC7, AC 3
    cited = _criterion("ts-rdg-cited")
    assert cited["verified_by"] == "check" and cited["verifier"] == {"check": "tgwf_temperspec.checks:read_gap_check"}
    assert cited["text"] == WIDE and "scale" not in cited["verifier"]
    assert cited["check_method"] == "Open each file the findings cite and each place listed after Not read:"
    assert _criterion("ts-rdg-answers")["verified_by"] == "judge"
    page = (ROOT / "docs" / "specs" / "read-gap.spec.md").read_text(encoding="utf-8")
    assert f"ts-rdg-cited {WIDE}" in page


# -- a file the gap's own text says the task creates (GFC-B12) --------------------------------------------------------

NOTE = ("# Triage: I-1\n\n## Gaps\n\n"
        "- G1 spec gap: the task creates `docs/new.spec.md` and adds `src/b.py`. Findable\n"
        "- G2 spec gap: `docs/new.spec.md` is cited by the request. The task adds a test. Findable\n"
        "- G3 spec gap: the new module `src/c.py`, a file `../out/x.py` is also written. Findable\n")


def _noted(work: Path) -> dict[str, Any]:
    (work / "note.md").write_text(NOTE, encoding="utf-8")
    return {"triage": {"triage_note": "note.md"}}


def test_gfc_ac11_a_path_the_gap_names_as_to_be_created_is_not_checked_and_is_in_the_evidence(tmp_path: Path) -> None:
    work = _repo(tmp_path)  # GFC-AC11, AC 3
    arts = _noted(work)
    for finding in ("`docs/new.spec.md:1-9` will hold it.", "`src/b.py` (lines 1-3) is added, see `src/a.py:1-4`"):
        res = _result(work, finding, artifacts=arts, item="G1")
        assert _fails(res.findings) == [] and res.result == "PASS", finding
        assert "named as to be created: not checked" in res.evidence
    assert "docs/new.spec.md" in _result(work, "`docs/new.spec.md:1-9`", artifacts=arts, item="G1").evidence
    assert "src/c.py" in _result(work, "`src/c.py`", artifacts=arts, item="G3").evidence  # `new` names it


def test_gfc_ac11_every_other_missing_path_and_every_other_refusal_still_fails(tmp_path: Path) -> None:
    work = _repo(tmp_path)  # GFC-AC11
    arts = _noted(work)
    # the row of G2 names the path, but its creation words are in another sentence; G1 does not name `src/gone.py`
    assert "docs/new.spec.md" in _says(_check(work, "`docs/new.spec.md:1-9`", artifacts=arts, item="G2"))
    assert "src/gone.py" in _says(_check(work, "`src/gone.py:1`", artifacts=arts, item="G1"))
    # no item, no note, an item the note lacks: nothing is guessed
    assert "docs/new.spec.md" in _says(_check(work, "`docs/new.spec.md:1-9`", artifacts=arts))
    assert "docs/new.spec.md" in _says(_check(work, "`docs/new.spec.md:1-9`", item="G1"))
    assert "docs/new.spec.md" in _says(_check(work, "`docs/new.spec.md:1-9`", artifacts=arts, item="G9"))
    # a path that leads outside the workspace, a range past the end, a missing id and a listed-unread file that
    # exists fail even when a created file is cited beside them
    assert "../out/x.py" in _says(_check(work, "`../out/x.py`", artifacts=arts, item="G3"))
    both = _check(work, "`docs/new.spec.md` and `src/a.py:30-45`; `docs/a.spec.md` (GFC-B77). Not read: `src/a.py`",
                  artifacts=arts, item="G1")
    said = _says(both)
    assert "30-45" in said and "GFC-B77" in said and FIX_UNREAD in said and "docs/new.spec.md" not in said
    assert len(_fails(both)) == 3


# -- a short path that ends the path of one tracked file (GFC-B15 to GFC-B17) --------------------------------------------


def _tracked(root: Path, files: dict[str, int], *, untracked: tuple[str, ...] = (), lacking: tuple[str, ...] = ()) -> Path:
    """A throwaway repository: each file of `files` has that many lines and is added to the index; a file of
    `untracked` is only in the workspace, a file of `lacking` is added and then deleted."""
    import subprocess
    root.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    for rel, n in {**files, **dict.fromkeys(lacking, 3)}.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text("".join(f"line {i}\n" for i in range(1, n + 1)), encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    for rel in lacking:
        (root / rel).unlink()
    for rel in untracked:
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text("one\ntwo\nthree\n", encoding="utf-8")
    return root


def test_gfc_ac14_a_short_path_that_ends_one_tracked_file_is_read_as_that_file(tmp_path: Path) -> None:  # GFC-AC14, AC 1
    work = _tracked(tmp_path / "w", {"lib/cli/run.py": 20})
    res = _result(work, "`cli/run.py:3-9` holds it.")
    assert _fails(res.findings) == [] and res.result == "PASS"
    assert "lib/cli/run.py" in res.evidence
    late = _result(work, "`cli/run.py:15-25` holds it.")
    said = _says(late.findings)
    assert late.result != "PASS" and "lib/cli/run.py" in said and "15-25" in said and "20" in said
    assert "lib/cli/run.py" in late.evidence


def test_gfc_ac15_a_short_path_that_ends_no_usable_file_fails_naming_the_cited_path(tmp_path: Path) -> None:
    work = _tracked(tmp_path / "w", {"lib/cli/run.py": 20}, untracked=("other/cli/new.py",),
                    lacking=("gone/cli/old.py",))  # GFC-AC15, AC 1, AC 6
    for cited in ("ib/cli/run.py", "gone/cli/old.py", "cli/new.py", "../run.py", "cli/old.py"):
        assert cited in _says(_check(work, f"`{cited}` holds it.")), cited
    plain = _repo(tmp_path / "plain")  # a workspace git does not track
    (plain / "lib" / "cli").mkdir(parents=True)
    (plain / "lib" / "cli" / "run.py").write_text("x\n", encoding="utf-8")
    assert "cli/run.py" in _says(_check(plain, "`cli/run.py` holds it."))


def test_gfc_ac15_the_old_failing_forms_fail_in_both_workspaces(tmp_path: Path) -> None:  # GFC-AC15, AC 3, AC 6
    # also GFC-AC2, GFC-AC3, GFC-AC4, GFC-AC6, GFC-AC11: each old failing form fails as before
    tracked = _tracked(tmp_path / "t", {"src/a.py": 40, "docs/a.spec.md": 45})
    plain = _repo(tmp_path / "p")
    for work in (tracked, plain):
        assert "src/gone.py" in _says(_check(work, "`src/gone.py:1`"))
        assert "../out/x.py" in _says(_check(work, "`../out/x.py`"))
        assert "30-45" in _says(_check(work, "`src/a.py:30-45`"))
        assert "GFC-B77" in _says(_check(work, "`docs/a.spec.md` (GFC-B77)"))
        assert FIX_UNREAD in _says(_check(work, "Not read: `src/a.py`"))
        assert "src/b.py" in _says(_check(work, "`src/b.py` (lines 1-3) holds it"))


def test_gfc_ac16_several_files_ending_alike_fail_naming_at_most_five_sorted(tmp_path: Path) -> None:  # GFC-AC16, AC 1
    two = _tracked(tmp_path / "two", {"a/cli/run.py": 5, "b/cli/run.py": 5})
    said = _says(_check(two, "`cli/run.py` holds it."))
    assert "a/cli/run.py" in said and "b/cli/run.py" in said
    names = [f"{c}/cli/run.py" for c in "gfedcba"]
    seven = _tracked(tmp_path / "seven", dict.fromkeys(names, 5))
    said = _says(_check(seven, "`cli/run.py` holds it."))
    for c in "abcde":
        assert f"{c}/cli/run.py" in said
    assert "f/cli/run.py" not in said and "g/cli/run.py" not in said
    root_wins = _tracked(tmp_path / "root", {"src/a.py": 5, "lib/src/a.py": 5})
    assert _fails(_check(root_wins, "`src/a.py` holds it.")) == []


# -- a reading whose retries are spent asks a person (GFC-B13) and its retry shows the findings first (GFC-B14) ---------

BAD_ID = "`docs/a.spec.md` (GFC-B7) holds it"  # the file holds GFC-B1 only
GOOD = "`src/a.py:30-40` and `docs/a.spec.md` (GFC-B1) hold it"


def _start(tmp_path: Path, ex: Script) -> tuple[Any, Path, Registry]:
    repo = pr._repo(tmp_path / "repo", FILES)
    reg = Registry()
    reg.register(ex)
    settings = RunSettings(sleep=lambda s: None, flags={"code_mode.arm": "single"})
    return start(_spec(), pr.TASK, {"request": "x"}, repo, reg, settings), repo, reg


def _resume(repo: Path, reg: Registry, decision: str) -> Any:
    return resume(_spec(), pr.TASK, repo, reg, decision=decision,
                  settings=RunSettings(sleep=lambda s: None, flags={"code_mode.arm": "single"}))


def test_gfc_ac12_an_item_with_its_retries_spent_pauses_the_run_and_a_decision_resumes_it(tmp_path: Path) -> None:
    ex = Script({"G1": [BAD_ID, BAD_ID, BAD_ID, GOOD]}, gaps=2)  # GFC-AC12
    out, repo, reg = _start(tmp_path, ex)
    assert out.exit_code is ExitCode.PAUSED, getattr(out, "message", None)  # not 5: the run is not ended
    assert ex.count("step", "read_gap", "G1") == 3 and ex.count("step", "read_gap", "G2") == 1
    assert ex.count("judge", "read_gap", "G1") == 0  # the check failed each attempt before any judge
    out = _resume(repo, reg, "retry")
    assert out.exit_code is ExitCode.FINISHED, getattr(out, "message", None)
    assert ex.count("step", "read_gap", "G1") == 4 and ex.count("step", "read_gap", "G2") == 1  # only G1 ran again


def test_gfc_ac12_a_rewind_to_the_reading_works_after_the_pause(tmp_path: Path) -> None:
    ex = Script({"G1": [BAD_ID, BAD_ID, BAD_ID, GOOD]}, gaps=2)  # GFC-AC12
    out, repo, reg = _start(tmp_path, ex)
    assert out.exit_code is ExitCode.PAUSED
    out = _resume(repo, reg, "rewind:read_gap")
    assert out.exit_code is ExitCode.FINISHED, getattr(out, "message", None)
    assert ex.count("step", "read_gap", "G1") == 4 and ex.count("step", "read_gap", "G2") == 2  # a new visit of both


def test_gfc_ac13_the_retry_shows_the_check_finding_with_its_place_and_fix_after_the_brief(tmp_path: Path) -> None:
    ex = Script({"G1": [BAD_ID, GOOD]}, gaps=2)  # GFC-AC13
    out, _, _ = _start(tmp_path, ex)
    assert out.exit_code is ExitCode.FINISHED, getattr(out, "message", None)
    first, retry = [str(s["prompt"]) for s in ex.sessions if (s["kind"], s["unit"], s["item"]) == ("step", "read_gap", "G1")]
    assert "## The previous attempt was not accepted" not in first
    head, shown = retry.split("## The previous attempt was not accepted")
    assert "- ts-rdg-cited \u2014 at docs/a.spec.md: the finding cites GFC-B7 but the file does not hold it" in shown
    assert "Fix: cite an id the file holds, or cite its lines without an id" in shown
    # the brief tells the step to read that section first and to act on each of its lines
    assert head.index("When a previous attempt was not accepted") < head.index("## What is yours")
    brief = _said_prompt(head)
    assert "read it before anything else" in brief and "act on every line" in brief and "fix:" in brief
    assert "plain text without a code span" in brief and "will create" in brief


def _said_prompt(text: str) -> str:
    return " ".join(text.split()).lower()


def test_gfc_ac17_a_short_path_that_ends_a_link_leading_outside_the_workspace_fails(tmp_path: Path) -> None:  # GFC-AC17, AC 1
    import os
    outside = tmp_path / "outside.txt"
    outside.write_text("a\nb\n", encoding="utf-8")
    work = _tracked(tmp_path / "w", {"a/b.py": 3})
    (work / "lib" / "lnk").mkdir(parents=True)
    os.symlink(outside, work / "lib" / "lnk" / "esc.txt")
    import subprocess
    subprocess.run(["git", "add", "-A"], cwd=work, check=True)
    for cited in ("lnk/esc.txt:1-2", "lib/lnk/esc.txt"):
        res = _result(work, f"`{cited}` holds it.")
        assert res.result != "PASS" and cited.split(":")[0] in _says(res.findings), cited


def test_gfc_ac18_the_words_not_read_in_a_code_span_or_in_prose_start_no_list(tmp_path: Path) -> None:  # GFC-AC18, AC 3
    work = _repo(tmp_path)
    for text in ("The brief names `Not read:` as the list. `src/a.py:1-3` holds it.",
                 "`src/a.py:1-3` holds it, and the brief says Not read: lists places. `docs/a.spec.md` (lines 3-9)",
                 'It says "Not read:" is a marker. `src/a.py:1-3` holds it.'):
        assert _fails(_check(work, text)) == [], text
    for text in ("The brief names `Not read:` as the list. Not read: `src/a.py`",
                 "`src/a.py:1-3` holds it. Not read: `src/gone.py`, `docs/a.spec.md`",
                 "Not read: `src/a.py`", "`docs/a.spec.md:1-2` Not read: `src/a.py`"):
        said = _says(_check(work, text))
        assert "src/a.py" in said or "docs/a.spec.md" in said, text
