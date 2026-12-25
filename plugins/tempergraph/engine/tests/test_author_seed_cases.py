"""A scaffolded package holds the judge cases the session has the material for (JCL-B27; JCL-AC18 to JCL-AC20) and
`author verify` says what it did not measure (AVR-B4; AVR-AC7 to AVR-AC9). No model is called: the one rung 8 run
here uses the judge stand-in of `test_author_trial.py`."""

from __future__ import annotations

import copy
import io
import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tempergraph.author import verify as verify_mod
from tempergraph.author.scaffold import read_session, scaffold
from tempergraph.author.trial import SeedResult
from tempergraph.cli.main import main
from tempergraph.executors.registry import Registry
from tempergraph.executors.standins import standin
from tempergraph.improve import calibration as cal
from tempergraph.package.loader import load_package

from .fixtures.packages import write
from .test_author_trial import registry as judge_registry
from .test_author_trial import seed_answers
from .test_scaffold import session

SEEDS = {"outcome": ("out-good", "out-bad"), "draft": ("draft-good", "draft-bad")}
GOOD, BAD = "# Added\n\n- a good change\n\n# Changed\n\n# Fixed\n\n# Removed\n", "# Added\n\n- a wrong entry\n"


def seeded() -> dict[str, Any]:
    from .test_scaffold import outcome

    o = outcome()
    o["final"][0]["verifier"]["scale"]["seeds"] = list(SEEDS["outcome"])
    o["intermediate"]["draft"]["criteria"][1]["verifier"]["scale"]["seeds"] = list(SEEDS["draft"])
    return o


def source(sid: str, kind: str, seed: str | None, *, artifact: str | None = "notes", file: str | None = None) -> dict[str, Any]:
    doc: dict[str, Any] = {"id": sid, "kind": kind, "locator": f"saved:{file or sid + '.md'}", "digest": "0" * 64}
    if artifact:
        doc["artifact"] = artifact
    if seed:
        doc["seed"] = seed
    return doc


def make_session(root: Path, sources: list[dict[str, Any]], o: dict[str, Any] | None = None) -> Path:
    folder = session(root, o=copy.deepcopy(o or seeded()))
    record = json.loads((folder / "authoring.json").read_text())
    record["sources"] += sources
    (folder / "authoring.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    for s in sources:
        name = str(s["locator"]).removeprefix("saved:")
        write(folder, f"sources/{name}", GOOD if s["kind"] == "example_good" else BAD)
    return folder


def all_four() -> list[dict[str, Any]]:
    return [source("g1", "example_good", "out-good"), source("b1", "example_bad", "out-bad"),
            source("g2", "example_good", "draft-good"), source("b2", "example_bad", "draft-bad")]


def case(pkg: Path, gate: str, sid: str) -> dict[str, Any]:
    return json.loads((pkg / "evals" / "calibration" / gate / sid / "case.json").read_text())


def test_scaffold_writes_a_candidate_case_per_seed_the_session_holds_an_example_of(tmp_path: Path) -> None:
    """JCL-AC18: a met and an unmet seed with their examples become four candidate cases, in the engine's form."""
    rep = scaffold(read_session(make_session(tmp_path, all_four())), tmp_path / "out" / "release-notes")
    pkg = tmp_path / "out" / "release-notes"
    assert rep.seeds_not_written == []
    listing = sorted(p.relative_to(pkg).as_posix() for p in (pkg / "evals" / "calibration").rglob("*") if p.is_file())
    assert listing == [f"evals/calibration/{g}/{sid}/{rest}" for g, sid, rest in sorted(
        (g, sid, rest) for g, ids in SEEDS.items() for sid in ids
        for rest in ("case.json", "fixture/subject.json", "fixture/workspace/notes.md"))]
    doc = case(pkg, "draft", "draft-bad")
    assert doc["labels"] == [] and doc["state"] == "candidate" and doc["provenance"] == "synthetic"
    assert doc["split"] == "holdout" and doc["gate"] == "draft" and doc["case_id"] == "draft-bad"
    assert doc["seed"]["criterion_id"] == "rn-faithful" and doc["seed"]["expected"] == "UNMET"
    assert case(pkg, "outcome", "out-good")["seed"]["expected"] == "MET"
    fx = pkg / "evals" / "calibration" / "draft" / "draft-good" / "fixture"
    assert json.loads((fx / "subject.json").read_text()) == {"notes": "notes.md"}
    assert (fx / "workspace" / "notes.md").read_text() == GOOD  # the person's own file, nothing written for them
    assert not (fx / "request.md").exists() and not (fx / "account.md").exists()  # the session holds neither


def test_the_engine_readers_accept_the_cases_and_list_them_as_waiting_for_a_person(tmp_path: Path) -> None:
    """JCL-AC18: `cases`, `load_case` and the gate state read them; each is a candidate, never scored."""
    scaffold(read_session(make_session(tmp_path, all_four())), tmp_path / "out" / "release-notes")
    pkg = tmp_path / "out" / "release-notes"
    spec = load_package(pkg).spec
    got = {c.case_id: c for c in cal.cases(pkg, "draft")}
    assert sorted(got) == ["draft-bad", "draft-good"] and all(c.state == "candidate" and not c.labels for c in got.values())
    st = cal.state(spec, "draft")
    assert st.state == "unscored" and {(x["case"], x["why"]) for x in st.skipped} == {
        ("draft-bad", "candidate"), ("draft-good", "candidate")}
    assert cal.usable(spec, "outcome")[0] == []


def test_scaffold_records_the_new_files_and_the_literal_scan_does_not_read_them(tmp_path: Path) -> None:
    """JCL-AC18: `scaffold.files` holds each file; rung 3 scans prompts, judges, criteria, checks and the cases'
    requests, so a seed's example text is never a literal hit, as with a check fixture."""
    from tempergraph.author.literals import scan

    rep = scaffold(read_session(make_session(tmp_path, all_four())), tmp_path / "out" / "release-notes")
    pkg = tmp_path / "out" / "release-notes"
    recorded = json.loads((pkg / "authoring.json").read_text())["scaffold"]["files"]
    new = [r for r in rep.written if r.startswith("evals/calibration/")]
    assert len(new) == 12 and all(r in recorded for r in new)
    write(pkg, "evals/calibration/draft/draft-bad/fixture/workspace/notes.md", "see https://example.invalid/x ENG-1234\n")
    assert [h for h in scan(load_package(pkg).spec) if h.file.startswith("evals/")] == []


def test_a_seed_with_no_example_is_named_with_why_and_no_case_is_invented(tmp_path: Path) -> None:
    """JCL-AC19: the criterion needs both of a pair; one that cannot be built leaves its partner unwritten too, and
    the report names each seed and the reason."""
    sources = [source("g1", "example_good", "out-good"), source("b1", "example_bad", "out-bad", artifact=None),
               source("g2", "example_good", "draft-good")]
    rep = scaffold(read_session(make_session(tmp_path, sources)), tmp_path / "out" / "release-notes")
    pkg = tmp_path / "out" / "release-notes"
    assert not (pkg / "evals" / "calibration").exists()
    why = {(m["gate"], m["seed"]): m["why"] for m in rep.seeds_not_written}
    assert why[("outcome", "out-bad")] == "its source names no artifact (`author intake --artifact`)"
    assert why[("draft", "draft-bad")] == "no source names this seed (`author intake --seed`)"
    assert why[("outcome", "out-good")] == why[("draft", "draft-good")] == (
        "the criterion has no met and unmet pair the session holds examples of")
    assert rep.to_json()["seeds_not_written"] == rep.seeds_not_written


@pytest.mark.parametrize(("source_edit", "reason"), [
    ({"artifact": "other"}, "its artifact other is not one this gate's judge is given"),
    ({"kind": "reference"}, "its source is of kind reference, not an example_good or example_bad"),
    ({"seed": "../x"}, "no source names this seed (`author intake --seed`)"),
])
def test_each_reason_a_seed_cannot_become_a_case(tmp_path: Path, source_edit: dict[str, Any], reason: str) -> None:
    sources = all_four()
    sources[1] = {**sources[1], **source_edit}
    rep = scaffold(read_session(make_session(tmp_path, sources)), tmp_path / "out" / "release-notes")
    assert reason in {m["why"] for m in rep.seeds_not_written if m["gate"] == "outcome"}
    assert not (tmp_path / "out" / "release-notes" / "evals" / "calibration" / "outcome").exists()


def test_an_unsafe_seed_id_and_a_missing_saved_file_write_nothing(tmp_path: Path) -> None:
    o = seeded()
    o["final"][0]["verifier"]["scale"]["seeds"] = ["../escape", "out-bad"]
    sources = [source("g1", "example_good", "../escape"), source("b1", "example_bad", "out-bad")]
    folder = make_session(tmp_path, sources, o)
    (folder / "sources" / "b1.md").unlink()
    rep = scaffold(read_session(folder), tmp_path / "out" / "release-notes")
    assert {m["why"] for m in rep.seeds_not_written} >= {"the seed id is not usable as a folder name",
                                                         "its saved file is not in the session's sources folder"}
    assert not (tmp_path / "out" / "calibration").exists() and not (tmp_path / "out" / "release-notes" / "evals"
                                                                     / "calibration").exists()


def test_update_leaves_a_case_a_person_labelled(tmp_path: Path) -> None:
    """JCL-AC19: a label makes `case.json` a person's file; `scaffold --update` lists it and keeps its bytes."""
    folder = make_session(tmp_path, all_four())
    out = tmp_path / "out" / "release-notes"
    scaffold(read_session(folder), out)
    path = out / "evals" / "calibration" / "draft" / "draft-good" / "case.json"
    doc = json.loads(path.read_text())
    doc["labels"] = [{"criterion_id": "rn-faithful", "expected": "MET", "reason": "r", "reviewer": "x"}]
    path.write_text(json.dumps(doc, indent=2), encoding="utf-8")
    held = path.read_bytes()
    rep = scaffold(read_session(folder), out, update=True)
    assert "evals/calibration/draft/draft-good/case.json" in rep.person_edited and path.read_bytes() == held
    assert "evals/calibration/draft/draft-bad/case.json" in rep.unchanged


def test_intake_names_a_seed_only_for_one_example_file(tmp_path: Path) -> None:
    """JCL-AC20: `author intake --seed` records the seed id on the source; it refuses a non-example kind."""
    from tempergraph.author import session as ses

    root = tmp_path / "state"
    root.mkdir()
    s = ses.start(root, "demo", ["sources"])
    (tmp_path / "ok.md").write_text(GOOD, encoding="utf-8")
    (tmp_path / "more").mkdir()
    (tmp_path / "more" / "a.md").write_text("a", encoding="utf-8")
    (tmp_path / "more" / "b.md").write_text("b", encoding="utf-8")
    with pytest.raises(ses.AuthorRefused) as e:
        ses.intake(s, [tmp_path / "ok.md"], tmp_path, seed="s1")
    assert e.value.code == "seed-needs-example"
    with pytest.raises(ses.AuthorRefused) as e:
        ses.intake(s, [tmp_path / "more"], tmp_path, kind="example_good", seed="s1")
    assert e.value.code == "seed-needs-one-file"
    got = ses.intake(s, [tmp_path / "ok.md"], tmp_path, kind="example_bad", artifact="notes", seed="s1")
    assert got[0]["seed"] == "s1" and got[0]["artifact"] == "notes"


# -- rung 8 grades what scaffold wrote; the report says what was measured (AVR-B4) ----------------------------------

@pytest.fixture
def repo(tmp_path: Path) -> Path:
    r = tmp_path / "repo"
    r.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=r, check=True)
    subprocess.run(["git", "-c", "user.email=t@example.invalid", "-c", "user.name=t", "commit", "-q", "--allow-empty",
                    "-m", "start"], cwd=r, check=True)
    return r


@pytest.fixture
def pkg(tmp_path: Path) -> Path:
    scaffold(read_session(make_session(tmp_path, all_four())), tmp_path / "out" / "release-notes")
    return tmp_path / "out" / "release-notes"


def run(repo: Path, reg: Registry, *argv: str) -> tuple[int, str]:
    out = io.StringIO()
    code = main(list(argv), registry=reg, cwd=repo, out=out, err=io.StringIO(), signals=({}, True))
    return code, out.getvalue()


def test_rung_8_grades_the_scaffolded_seeds_with_nothing_saved_by_hand(pkg: Path, repo: Path) -> None:
    """JCL-AC18: with no hand-saved case, `--judge-seeds` grades the four seeds against their `seed` blocks."""
    code, text = run(repo, judge_registry([], seed_answers()), "author", "verify", str(pkg), "--judge-seeds", "--json")
    doc = json.loads(text)
    assert code == 0, json.dumps([r for r in doc["rungs"] if r["state"] != "passed"], indent=1)
    assert {(g["seed"], g["expected"]) for g in doc["seeds"]} == {
        ("draft-good", "MET"), ("draft-bad", "UNMET"), ("out-good", "MET"), ("out-bad", "UNMET")}
    assert doc["measured"]["status"] == "partly_measured" and doc["measured"]["judge_seeds"] == "passed"


def standin_registry() -> Registry:
    reg = Registry()
    reg.register(standin("claude"))
    return reg


def test_verify_without_the_spending_rungs_says_the_judges_were_not_measured(pkg: Path, repo: Path) -> None:
    """AVR-AC7: the exit code and `ok` are as before; the report, the record and the text carry the statement."""
    code, text = run(repo, standin_registry(), "author", "verify", str(pkg), "--json")
    doc = json.loads(text)
    assert code == 0 and doc["ok"] is True
    want = {"status": "not_measured", "judge_seeds": "skipped", "trial": "skipped",
            "judges": [{"gate": "draft", "state": "unscored"}, {"gate": "outcome", "state": "unscored"}],
            "measure_with": ["author verify --judge-seeds", "author verify --trial --case <id>"]}
    assert doc["measured"] == want
    assert json.loads((pkg / "authoring.json").read_text())["verify"]["measured"] == want
    code, text = run(repo, standin_registry(), "author", "verify", str(pkg))
    lines = text.splitlines()
    assert code == 0 and lines[-2] == "verify passed"
    assert lines[-1] == ("not measured: the judges were not graded and no trial ran (judge_seeds skipped, trial "
                         "skipped); judge state as `evals bar` says: draft unscored, outcome unscored. Measure with "
                         "`tempergraph author verify release-notes --judge-seeds` and `--trial --case <id>` "
                         "(both spend)")


def test_the_not_measured_field_writes_nothing_when_unchanged(pkg: Path, repo: Path) -> None:
    """AVR-AC9 (AVR-B3): a second verification keeps the bytes and the time of the record that holds the field."""
    run(repo, standin_registry(), "author", "verify", str(pkg), "--json")
    held = (pkg / "authoring.json").read_bytes()
    stamp = (pkg / "stamp.json").read_bytes()
    code, text = run(repo, standin_registry(), "author", "verify", str(pkg), "--json")
    assert code == 0 and json.loads(text)["unchanged"] == ["stamp.json", "authoring.json"]
    assert (pkg / "authoring.json").read_bytes() == held and (pkg / "stamp.json").read_bytes() == stamp
    doc = json.loads(held)
    doc["verify"]["measured"]["status"] = "measured"  # a record whose statement differs is rewritten, with a new time
    (pkg / "authoring.json").write_text(json.dumps(doc, indent=2), encoding="utf-8")
    code, text = run(repo, standin_registry(), "author", "verify", str(pkg), "--json")
    assert json.loads(text)["unchanged"] == ["stamp.json"]
    assert json.loads((pkg / "authoring.json").read_text())["verify"]["measured"]["status"] == "not_measured"


def rung(name: str, state: str) -> verify_mod.Rung:
    return verify_mod.Rung(n=1, name=name, state=state)


def graded(pairs: int = 4) -> SeedResult:
    """A grading that reached every pair and found each at its expected status."""
    return SeedResult(pairs=pairs, pairs_expected=pairs)


@pytest.mark.parametrize(("seeds", "trial", "tally", "status"), [
    ("passed", "passed", graded(), "measured"), ("passed", "skipped", graded(), "partly_measured"),
    ("passed", "waiting", graded(), "partly_measured"), ("failed", "skipped", graded(), "partly_measured"),
    ("skipped", "skipped", None, "not_measured"), ("refused", "refused", None, "not_measured")])
def test_the_status_follows_rungs_8_and_9(seeds: str, trial: str, tally: SeedResult | None, status: str) -> None:
    """AVR-AC8: `measured` only when both ran and passed; the record names what each rung did. A rung 8 failed for
    a criterion with no seed, with every other pair as expected, reads partly measured."""
    got = verify_mod._measured(None, [rung("judge_seeds", seeds), rung("trial", trial)], tally)
    assert got["status"] == status and got["judge_seeds"] == seeds and got["trial"] == trial and got["judges"] == []


def test_the_measured_line_says_so_when_both_rungs_passed(pkg: Path) -> None:
    """AVR-AC8: the closing line of a ladder whose rungs 8 and 9 passed, with the states `evals bar` gives; each
    status has its own line, and none says no trial ran when one did."""
    spec = load_package(pkg).spec

    def line(seeds: str, trial: str, tally: SeedResult | None) -> str:
        m = verify_mod._measured(spec, [rung("judge_seeds", seeds), rung("trial", trial)], tally)
        return verify_mod.measured_line("release-notes", m)

    measured = line("passed", "passed", graded())
    assert measured == (
        "measured: the judge seeds were graded and a trial ran; judge state as `evals bar` says: draft unscored, "
        "outcome unscored. `tempergraph evals score release-notes <gate>` scores a judge against the bar")
    others = [line("passed", "skipped", graded()), line("skipped", "skipped", None),
              line("failed", "skipped", SeedResult(pairs=4, pairs_expected=3, pairs_otherwise=1)),
              line("failed", "skipped", SeedResult(pairs=4, pairs_expected=1))]
    assert len({measured, *others}) == 5
    for trial in ("passed", "waiting", "failed"):
        for seeds, tally in (("passed", graded()), ("failed", graded()), ("passed", None)):
            assert "no trial ran" not in line(seeds, trial, tally)
    m = verify_mod._measured(spec, [rung("judge_seeds", "passed"), rung("trial", "passed")], graded())
    assert verify_mod.measured_line("w", {**m, "judges": []}).count("no judged gate") == 1


# -- the author skill asks for the missing kinds of example (AUT-B26, AUT-AC9) ----------------------------------------

SKILL_DIR = Path(__file__).resolve().parents[2] / "skills" / "author"


def test_the_author_skill_asks_for_refusal_and_awkward_examples_and_the_limit_of_verified() -> None:
    text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    ref = (SKILL_DIR / "references" / "outcome-and-guidance.md").read_text(encoding="utf-8")
    done = (SKILL_DIR / "references" / "approve-scaffold-verify.md").read_text(encoding="utf-8")
    for body in (text, ref):
        assert "refuse, to ask the person back or to do nothing" in body.replace("\n", " ")
        assert "awkward input (empty, oversized or contradictory)" in body or "empty, oversized or contradictory" in body
        assert "no case is written from them yet" in body or "No case yet" in body
    assert "--seed" in text and "seeds_not_written" in text
    assert "not measured" in text and "--judge-seeds" in text and "--trial --case <id>" in text
    assert "Passing never means the judges are right" in done
