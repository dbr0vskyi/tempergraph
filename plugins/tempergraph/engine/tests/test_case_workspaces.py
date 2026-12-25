"""The files a package installs, held by the workspace of a calibration case, a seed and a step case (CWS, PKG-B13,
JCL-B32). Stand-in executors only: each records what its session finds in its folder."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph import git as gitmod
from tempergraph.author import trial
from tempergraph.contracts import SessionRequest, SessionResult
from tempergraph.executors.registry import Registry
from tempergraph.executors.standins import answer, standin
from tempergraph.improve import calibration as cal
from tempergraph.improve import suites
from tempergraph.package.loader import load
from tempergraph.package.manifest import read_manifest
from tempergraph.run import judging

from .fixtures.packages import DECLARATION, OUTCOME, minimal_package, write
from .test_run import judge, verdict_block

NOTES = "# Added\n\n# Changed\n\n# Fixed\n\n# Removed\n"
ENTRIES = [{"files": "rules/*.md", "into": "conventions"},
           {"files": "other/*.md", "into": "conventions"},  # second files for `a.md` and `b.md`: the first entry wins
           {"files": "nothing/*.md", "into": "nowhere"},  # matches nothing
           {"files": "rules/b.md", "into": "blocked"}]  # the case holds a file called `blocked`
RULES = {"rules/a.md": "package a\n", "rules/b.md": "package b\n", "other/a.md": "other a\n", "other/b.md": "other b\n"}
CASE_FILES = {"notes.md": NOTES, "conventions/a.md": "the case's own a\n", "blocked": "a file\n"}


def held(folder: Path) -> dict[str, str]:
    return {p.relative_to(folder).as_posix(): p.read_text(encoding="utf-8") for p in sorted(folder.rglob("*"))
            if p.is_file() and not {".git", ".tempergraph"} & set(p.relative_to(folder).parts)}


def declare(pkg: Path, entries: list[Any] | None) -> None:
    doc = json.loads((pkg / "tempergraph.json").read_text(encoding="utf-8"))
    doc.pop("installed_files", None)
    if entries is not None:
        doc["installed_files"] = entries
    write(pkg, "tempergraph.json", doc)


def package(base: Path, entries: list[Any] | None = ENTRIES, **kw: Any) -> Path:
    """The minimal package with rule files and one reviewed calibration case of its draft gate."""
    pkg = minimal_package(base, **kw)
    declare(pkg, entries)
    for rel, text in RULES.items():
        write(pkg, rel, text)
    calibration_case(pkg, "c1", "UNMET", CASE_FILES)
    return pkg


def calibration_case(pkg: Path, case_id: str, expected: str, files: dict[str, str]) -> None:
    folder = pkg / "evals" / "calibration" / "draft" / case_id
    for rel, text in files.items():
        write(folder, f"fixture/workspace/{rel}", text)
    write(folder, "case.json", {"schema_version": 1, "case_id": case_id, "gate": "draft", "state": "reviewed",
                                "labels": [{"criterion_id": "rn-faithful", "expected": expected, "reason": "r",
                                            "reviewer": "owner", "by_person": True}]})


class Seen:
    """A stand-in judge's reply that records the folder it was given, then answers."""

    def __init__(self, text: str | None = None) -> None:
        self.files: dict[str, str] = {}
        self.changed: list[str] = []
        self.text = text or verdict_block("MET", "MET")

    def __call__(self, req: SessionRequest) -> SessionResult:
        self.files = held(req.workdir)
        self.changed = gitmod.changed_paths(req.workdir)
        return judge(self.text)


def score(pkg: Path, reply: Any, **kw: Any) -> tuple[dict[str, Any], Any]:
    ex = standin("claude", judges=[reply])
    kw.setdefault("repeats", 1)
    return cal.score(load(pkg), "draft", ex, variants=(), **kw), ex


def test_a_calibration_case_holds_the_installed_files(tmp_path: Path) -> None:
    # CWS-AC1, AC 7: placed, the case's own file kept, the first entry wins, no placed file is a change
    seen = Seen()
    score(package(tmp_path), seen)
    assert seen.files == {**CASE_FILES, "conventions/b.md": "package b\n"}
    assert seen.changed == []


def test_a_step_trial_holds_the_installed_files_and_names_none_as_changed(tmp_path: Path) -> None:
    # CWS-AC1, AC 7
    pkg = package(tmp_path / "market")
    case = pkg / "evals" / "steps" / "draft" / "basic"
    for rel, text in CASE_FILES.items():
        if rel != "notes.md":
            write(case, f"workspace/{rel}", text)
    write(case, "case.json", {"case_id": "basic", "inputs": {"request": "v1.2"}, "trials": 1})
    found: dict[str, str] = {}

    def step(req: SessionRequest) -> SessionResult:
        found.update(held(req.workdir))
        (req.workdir / "notes.md").write_text(NOTES, encoding="utf-8")
        return answer("Wrote notes.md\nARTIFACT notes: notes.md", session_id="s")

    seen = Seen()
    ex = standin("claude", steps=[step], judges=[seen])
    registry = Registry()
    registry.register(ex)
    doc = suites.run(load(pkg), "step", tmp_path / "state", registry=registry, executor=ex,
                     judge_state=lambda unit: "accepted")
    assert [r["status"] for r in doc["results"]] == ["passed"]
    assert found["conventions/a.md"] == "the case's own a\n" and found["conventions/b.md"] == "package b\n"
    assert seen.changed == ["notes.md"]


def test_a_package_that_installs_nothing_gives_the_case_its_own_files_only(tmp_path: Path) -> None:
    # CWS-AC2, AC 7
    seen = Seen()
    score(package(tmp_path, entries=None), seen)
    assert seen.files == CASE_FILES


@pytest.mark.parametrize(("entry", "marker"), [
    ({"files": 5, "into": "marker-dir"}, "marker-dir"),
    ({"files": "rules/*.md", "into": 7}, "rules/*.md"),
    ({"files": "/abs/*.md", "into": "conventions"}, "/abs/*.md"),
    ({"files": "../out/*.md", "into": "conventions"}, "../out/*.md"),
    ({"files": "rules/*.md", "into": "/abs-into"}, "/abs-into"),
    ({"files": "rules/*.md", "into": "../up"}, "../up"),
    ({"files": "rules/*.md", "into": ".git"}, ".git"),
    ({"files": "rules/*.md", "into": ".tempergraph/x"}, ".tempergraph/x"),
    ({"files": "rules/*.md", "into": "./.git/hooks"}, ".git/hooks"),
])
def test_an_entry_that_leads_outside_is_refused(tmp_path: Path, entry: dict[str, Any], marker: str) -> None:
    # CWS-AC3, AC 7
    pkg = package(tmp_path, entries=[entry])
    got = read_manifest(pkg)
    assert isinstance(got, list)
    assert any(f.code == "manifest" and marker in f.message for f in got), [f.message for f in got]


def test_an_entry_inside_the_repository_is_accepted(tmp_path: Path) -> None:
    # CWS-AC3, AC 7
    got = read_manifest(package(tmp_path, entries=[{"files": "rules/*.md", "into": ".claude/rules/pkg"}]))
    assert not isinstance(got, list)
    assert [(e.files, e.into) for e in got.installed_files] == [("rules/*.md", ".claude/rules/pkg")]


def test_a_judge_of_a_case_reads_no_package_and_runs_at_the_level_scored(tmp_path: Path) -> None:
    # CWS-AC4 (CWS-B5, CWS-B6, CWS-B7, CWS-B8), AC 7
    declaration = DECLARATION.replace("references=[\"notes\"])", "references=[\"notes\"], model=\"medium\", "
                                      "risk=Risk(levels=[Level(\"base\"), Level(\"code\", model=\"large\", "
                                      "effort=\"high\")], rule=base_level, mode=\"route\"))")
    declaration = declaration.replace("Gate, Judge,", "Gate, Judge, Level, Risk,")
    declaration = declaration.replace("def workflow():", "def base_level(ctx):\n    return \"base\"\n\n\ndef workflow():")
    # the draft gate declares readers of an earlier unit's list: a run would give its judge their lines
    declaration = declaration.replace("Gate, Judge,", "Gate, Judge, Readers,")
    declaration = declaration.replace("order=[\"draft\"]", "order=[\"plan\", \"draft\"]")
    declaration = declaration.replace("units={", "units={\"plan\": Step(prompt=\"Plan {request}\", "
                                      "tools=[\"read\", \"write\"], produces={\"phases\": \"file\"}, "
                                          "gate=Gate(check=draft_check)), ")
    declaration = declaration.replace("gate=Gate(check=draft_check,", "gate=Gate(readers=Readers("
                                      "items_from=(\"plan\", \"phases\"), instruction=\"Read the item.\"), "
                                      "check=draft_check,")
    pkg = package(tmp_path, declaration=declaration)
    assert load(pkg).units["draft"].gate.readers is not None
    ex = standin("claude", judges=[judge("not a verdict block"), judge("not a verdict block")])
    rec = cal.score(load(pkg), "draft", ex, variants=(), repeats=2, level="code")
    assert len(ex.calls) == 2  # one session per round, the unreadable answer asked no second time
    assert [r["statuses"]["rn-faithful"] for r in rec["results"]] == [cal.DISCARDED] * 2
    for call in ex.calls:
        req = call.request
        assert req.plugin_dir is None and not req.read_roots
        assert not req.workdir.resolve().is_relative_to(pkg.resolve())
        assert (req.alias, req.options.effort) == ("large", "high")
        assert str(pkg) not in req.prompt
        # CWS-B6: no facts of a workspace, direction or rulings, reason for a visit, earlier blockers or reader lines
        for part in ("## Workspace facts", judging.DIRECTION_HEADING, judging.SENT_BACK_LEAD, judging.RECHECK_HEADING,
                     judging.READER_HEADING):
            assert part not in req.prompt


def seeded_package(base: Path, entries: list[Any] | None) -> Path:
    pkg = package(base, entries)
    outcome = copy.deepcopy(OUTCOME)
    outcome["intermediate"]["draft"]["criteria"][1]["verifier"]["scale"]["seeds"] = ["good", "bad"]
    write(pkg, "outcome.json", outcome)
    calibration_case(pkg, "good", "MET", {"notes.md": NOTES})
    calibration_case(pkg, "bad", "UNMET", {"notes.md": "# Added\n"})
    return pkg


def grade_seeds(pkg: Path, passed: Any = None) -> trial.SeedResult:
    ex = standin("claude", judges=[judge(verdict_block("MET", s)) for s in ("UNMET", "UNMET", "MET", "MET")])
    return trial.seeds(load(pkg), lambda gate: ex, None, passed=passed)


@pytest.mark.parametrize(("entries", "sessions"), [(ENTRIES, 4), (None, 0)])
def test_a_seed_pass_holds_for_the_installed_files_it_saw(tmp_path: Path, entries: Any, sessions: int) -> None:
    # CWS-AC5 (CWS-B9), AC 7
    pkg = seeded_package(tmp_path, entries)
    first = grade_seeds(pkg)
    assert sorted(first.passed["draft"]) == ["bad", "good"] and first.sessions == 4
    write(pkg, "rules/a.md", "edited\n")
    again = grade_seeds(pkg, first.passed)
    assert again.sessions == sessions
    assert len(again.carried) == (0 if sessions else 2)


def test_a_score_binds_the_installed_files_and_reads_stale_without_them(tmp_path: Path) -> None:
    # JCL-AC26 (JCL-B32, JCL-B26), AC 7
    pkg = package(tmp_path)
    rec, _ = score(pkg, judge())
    assert rec["binding"]["files_digest"]
    assert cal.state(load(pkg), "draft").state != "stale"
    write(pkg, "rules/a.md", "edited\n")
    st = cal.state(load(pkg), "draft")
    assert st.state == "stale" and st.changed == ["files_digest"]
    assert "installed files" in " ".join(cal.reasons(st.changed))


def test_a_score_holds_the_digest_of_the_files_it_started_with(tmp_path: Path) -> None:
    # JCL-AC26 (JCL-B32), AC 7: an edit between two sessions leaves the score stale
    pkg = package(tmp_path)

    def edits(req: SessionRequest) -> SessionResult:
        write(pkg, "rules/a.md", "edited during the score\n")
        return judge()

    score(pkg, edits)
    assert cal.state(load(pkg), "draft").changed == ["files_digest"]


def test_a_package_that_declares_nothing_keeps_the_state_of_its_score(tmp_path: Path) -> None:
    # JCL-AC26 (JCL-B32, JCL-B26), AC 7
    pkg = package(tmp_path, entries=None)
    rec, _ = score(pkg, judge())
    assert "files_digest" not in rec["binding"]
    write(pkg, "rules/a.md", "edited\n")
    assert cal.state(load(pkg), "draft").state == "below_bar"
    declare(pkg, ENTRIES)  # a score that holds no digest, on a package that now installs files
    assert cal.state(load(pkg), "draft").changed == ["files_digest"]


class Killed(BaseException):
    """The suite process dies inside a session."""


@pytest.mark.parametrize(("entries", "refused"), [(ENTRIES, True), (None, False)], ids=["declared", "none"])
def test_a_run_is_not_continued_after_an_installed_file_changed(tmp_path: Path, entries: Any, refused: bool) -> None:
    # LVM-AC3 (LVM-B11), CWS-B1
    pkg = package(tmp_path / "market", entries)
    case = pkg / "evals" / "steps" / "draft" / "basic"
    write(case, "workspace/README.md", "base\n")
    write(case, "case.json", {"case_id": "basic", "inputs": {"request": "v1.2"}, "trials": 2, "covered": True})

    def step(req: SessionRequest) -> SessionResult:
        (req.workdir / "notes.md").write_text(NOTES, encoding="utf-8")
        return answer("Wrote notes.md\nARTIFACT notes: notes.md", session_id="s")

    def killed(req: SessionRequest) -> SessionResult:
        raise Killed

    registry = Registry()
    ex = standin("claude", steps=[step, killed], judges=[judge(verdict_block("MET", "MET"))])
    registry.register(ex)
    spec, root = load(pkg), tmp_path / "state"
    with pytest.raises(Killed):
        suites.run(spec, "step", root, registry=registry, executor=ex, judge_state=lambda unit: "accepted")
    from tempergraph.improve import measurements

    (run,) = measurements.recorded_runs(root, spec.name)
    write(pkg, "rules/a.md", "edited\n")
    ex2 = standin("claude", steps=[step], judges=[judge(verdict_block("MET", "MET"))])
    registry2 = Registry()
    registry2.register(ex2)
    if refused:
        with pytest.raises(suites.SuiteRefused, match="installed files"):
            suites.continue_run(load(pkg), root, run.run_id, registry=registry2, executor=ex2,
                                judge_state=lambda unit: "accepted")
        assert ex2.calls == []
    else:
        doc = suites.continue_run(load(pkg), root, run.run_id, registry=registry2, executor=ex2,
                                  judge_state=lambda unit: "accepted")
        assert [r["status"] for r in doc["results"]] == ["passed", "passed"]


@pytest.mark.parametrize("kind", ["file", "folder", "broken"])
def test_a_link_out_of_the_package_is_refused_by_validation_and_never_placed(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kind: str) -> None:
    # CWS-B2: a package installs its own files only
    from tempergraph.contracts import InstalledFiles
    from tempergraph.package import installed

    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "secret.md").write_text("secret\n", encoding="utf-8")
    pkg = package(tmp_path / "market", [{"files": "linked/*.md", "into": "conventions"}])
    link = pkg / "linked"
    if kind == "file":
        link.mkdir()
        (link / "leak.md").symlink_to(outside / "secret.md")
    elif kind == "folder":
        link.symlink_to(outside, target_is_directory=True)
    else:
        link.mkdir()
        (link / "gone.md").symlink_to(outside / "missing.md")
    found = read_manifest(pkg)
    assert isinstance(found, list) and any("linked/" in f.message for f in found)  # validation names the path
    entries = (InstalledFiles(files="linked/*.md", into="conventions"),)  # where validation did not run
    monkeypatch.setattr(installed, "_declared", lambda package_path: entries)
    assert installed.targets(pkg) == {} and installed.refused(pkg)
    into = tmp_path / "case"
    into.mkdir()
    installed.place(pkg, into)
    assert not list(into.rglob("*.md"))
    assert installed.digest(pkg) is not None
