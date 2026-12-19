"""Scaffold, `--update`, the check helpers and the generated tests (SCF-B14, SCF-B15, SCF-B16, SCF-B17; plan T8.6)."""

from __future__ import annotations

import copy
import io
import json
import random
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from tempergraph.author.blueprint import digest, outcome_digest
from tempergraph.author.scaffold import ScaffoldRefused, read_session, scaffold
from tempergraph.cli.main import main
from tempergraph.executors.registry import Registry
from tempergraph.executors.standins import standin
from tempergraph.package import selftest
from tempergraph.package.loader import load_package

from .fixtures.packages import OUTCOME, blueprint, write

GOOD_NOTES = "# Added\n\n- a change\n\n# Changed\n\n# Fixed\n\n# Removed\n"


def outcome() -> dict[str, Any]:
    o = copy.deepcopy(OUTCOME)
    o["intermediate"]["draft"]["criteria"][0]["verifier"] = {
        "primitive": "headings_in_order", "artifact": "notes", "headings": ["Added", "Changed", "Fixed", "Removed"]}
    return o


def session(root: Path, *, approved: bool = True, o: dict[str, Any] | None = None,
            bp: dict[str, Any] | None = None) -> Path:
    o = o or outcome()
    bp = bp or blueprint(outcome=o)
    folder = root / "session"
    write(folder, "blueprint.json", bp)
    write(folder, "outcome.json", o)
    write(folder, "authoring.json", {
        "schema_version": 1, "id": "a1", "name": bp["name"], "path": "sources", "mode": "new",
        "phases": [{"phase": 7, "approved_at": "2026-11-20T10:00:00Z"}] if approved else [],
        "blueprint_digest": digest(bp), "outcome_revision": o["revision"], "issue_repository": "acme/release-notes",
        "author": "Example Owner",
        "sources": [{"id": "s1", "kind": "example_good", "locator": "saved:notes.md", "artifact": "notes",
                     "digest": "0" * 64}],
        "decisions": [{"id": "d1", "phase": 4, "subject": "One judge", "choice": "One judge reads the notes",
                       "alternatives": ["two judges"], "consequence": "cheaper"}]})
    write(folder, "sources/notes.md", GOOD_NOTES)
    write(folder, "cases.json", {"schema_version": 1, "cases": [{"id": "case-1", "request": "v1.2"}]})
    return folder


@pytest.fixture
def pkg(tmp_path: Path) -> Path:
    scaffold(read_session(session(tmp_path)), tmp_path / "out" / "release-notes")
    return tmp_path / "out" / "release-notes"


def test_minimal_workflow_scaffolds_and_its_generated_tests_pass(pkg: Path, tmp_path: Path) -> None:
    """SCF-B3 / SCF-AC2: the package of PKG-B25 is written and its own generated tests pass."""
    for rel in (".claude-plugin/plugin.json", "tempergraph.json", "outcome.json", "blueprint.json", "authoring.json",
                "workflow/pyproject.toml", "workflow/release_notes/__init__.py", "workflow/release_notes/checks.py",
                "prompts/draft.md", "judges/draft.md", "evals/cases.json", "evals/checks/draft/must-pass/notes.md",
                "evals/checks/draft/must-fail/notes.md", "docs/specs/overview.spec.md",
                "docs/specs/draft.spec.md", "docs/adr/one-judge.adr.md", "diagram/model.json",
                "tests/test_release_notes_generated.py"):
        assert (pkg / rel).is_file(), rel
    assert json.loads((pkg / "outcome.json").read_text())["revisions"][0]["origin"] == "authored"
    assert json.loads((pkg / ".claude-plugin/plugin.json").read_text())["name"] == "release-notes-tgraph"
    assert json.loads((pkg / "tempergraph.json").read_text())["name"] == "release-notes"  # PKG-AC8, ADR `a-workflow-plugin-name-is-the-workflow-name-plus-tgraph`
    lp = load_package(pkg)
    draft = lp.spec.units["draft"]
    assert draft.gate.check is not None
    # SCF-B10: the blueprint's sizing becomes the step's and the judge's model, effort and reason
    assert draft.step is not None and draft.gate.judge is not None
    assert (draft.step.model, draft.step.session_options.effort) == ("medium", "medium")  # type: ignore[union-attr]
    assert draft.step.sizing == "One document written from a short list of changes"
    assert (draft.gate.judge.model, draft.gate.judge.session_options.effort) == ("medium", "medium")  # type: ignore[union-attr]
    assert draft.gate.judge.sizing == "Reads one file against three criteria"
    for name in selftest.NAMES:
        work = tmp_path / f"t-{name}"
        work.mkdir()
        assert selftest.run(name, pkg, work) == [], name


def test_scaffold_writes_the_first_change_notes_and_verify_passes(pkg: Path, tmp_path: Path) -> None:  # SCF-AC11, SCF-B26
    from tempergraph.audit import AuditContext, audit
    from tempergraph.executors.capabilities import DECLARED
    from tempergraph.model.validate import validate
    from tempergraph.package.changelog import entry_problems

    doc = json.loads((pkg / "changes" / "0.1.0.json").read_text())
    assert doc["version"] == "0.1.0" and "draft" not in doc and len(doc["entries"]) == 1
    assert entry_problems(doc["entries"][0]) == [] and doc["entries"][0]["breaking"] is False
    lp = load_package(pkg)
    assert "changes-version" not in {f.code for f in validate(lp.spec, {"claude": DECLARED["claude"]})}
    ctx = AuditContext(target=tmp_path, caps={"claude": DECLARED["claude"]}, probe=lambda n: "2.1.329",
                       which=lambda p: f"/usr/bin/{p}", plugin_cache=tmp_path / "no-cache")
    found = audit(lp.spec, {"definition"}, ctx, manifest=lp.manifests.engine)
    assert "change-notes-incomplete" not in {f.rule for f in found.findings}
    code, verify, _ = _verify(pkg, tmp_path)
    assert code == 0, json.dumps([r for r in verify["rungs"] if r["state"] != "passed"], indent=1)
    assert [_states(verify)[n] for n in ("load", "compare", "literals", "generated_tests", "coverage", "audit",
                                         "register")] == ["passed"] * 7


def test_update_gives_an_older_package_its_first_change_notes(pkg: Path, tmp_path: Path) -> None:  # SCF-AC11, SCF-B26
    import shutil

    plugin = pkg / ".claude-plugin" / "plugin.json"
    plugin.write_text(plugin.read_text().replace('"0.1.0"', '"0.4.0"'))
    shutil.rmtree(pkg / "changes")
    rep = scaffold(read_session(session(tmp_path / "again")), pkg, update=True)
    assert "changes/0.1.0.json" in rep.written
    assert [p.name for p in (pkg / "changes").iterdir()] == ["0.1.0.json"]
    assert json.loads((pkg / "changes" / "0.1.0.json").read_text())["version"] == "0.1.0"
    assert json.loads(plugin.read_text())["version"] == "0.4.0"  # the person's edit stays


def test_generated_test_file_runs_under_pytest(pkg: Path) -> None:
    got = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(pkg / "tests")],
                         capture_output=True, text=True, cwd=pkg, timeout=300, check=False)
    assert got.returncode == 0, got.stdout[-2000:] + got.stderr[-2000:]
    assert "7 passed" in got.stdout


def test_check_helpers_name_their_criterion(pkg: Path, tmp_path: Path) -> None:
    from tempergraph.api import checks
    from tempergraph.run.checks import CheckContext

    (tmp_path / "notes.md").write_text("# Added\n# Fixed\n")
    ctx = CheckContext(unit="draft", workdir=tmp_path, request={}, artifacts={"draft": {"notes": "notes.md"}},
                       values={"review": {"verdict": "ok"}})
    f = checks.headings_in_order(ctx, "notes", ["Added", "Changed"], "c1")
    assert f.status == "fail" and f.criterion == "c1" and "changed" in f.message
    assert checks.file_present(ctx, "notes", "c2").status == "pass"
    assert checks.pattern_absent(ctx, "notes", r"TODO", "c3").status == "pass"
    assert checks.pattern_present(ctx, "notes", r"^# Fixed", "c4").status == "pass"
    assert checks.value_in_choices(ctx, "verdict", ["ok", "redo"], "c5").status == "pass"
    assert checks.result([f]).result == "FAIL"


def test_refusals(tmp_path: Path, pkg: Path) -> None:
    with pytest.raises(ScaffoldRefused) as info:
        read_session(session(tmp_path / "x", approved=False))
    assert info.value.code == "blueprint_not_approved"
    s = session(tmp_path / "y")
    o = json.loads((s / "outcome.json").read_text())
    o["statement"] = "Changed after approval."
    write(s, "outcome.json", {**o, "revision": 2})
    with pytest.raises(ScaffoldRefused) as info:
        read_session(s)
    assert info.value.code == "blueprint_not_approved"
    with pytest.raises(ScaffoldRefused) as info:
        scaffold(read_session(session(tmp_path / "z")), pkg)
    assert info.value.code == "out-not-empty"
    reg = Registry()
    reg.register(standin("claude"))
    err = io.StringIO()
    code = main(["scaffold", str(tmp_path / "z" / "session"), "--out", str(pkg)], registry=reg, cwd=tmp_path,
                out=io.StringIO(), err=err)
    assert code == 2 and "out-not-empty" in err.getvalue()


def test_update_keeps_person_edits(pkg: Path, tmp_path: Path) -> None:
    """SCF-B7: a rewritten prompt is not touched and is listed; data-generated docs sections and the
    diagram are regenerated."""
    (pkg / "prompts" / "draft.md").write_text("My own prompt for {request}; write notes.\n")
    spec_file = pkg / "docs" / "specs" / "draft.spec.md"
    spec_file.write_text(spec_file.read_text().replace("Part of the", "My prose.\n\nPart of the"))
    s = session(tmp_path / "again")
    o = json.loads((s / "outcome.json").read_text())
    o["intermediate"]["draft"]["criteria"][1]["text"] = "Every entry matches its merged change exactly"
    o["revision"] = 2
    write(s, "outcome.json", o)
    rec = json.loads((s / "authoring.json").read_text())
    rec["outcome_revision"] = 2
    bp = json.loads((s / "blueprint.json").read_text())
    bp["outcome_ref"] = {"revision": 2, "digest": outcome_digest(o)}
    write(s, "blueprint.json", bp)
    rec["blueprint_digest"] = digest(bp)
    write(s, "authoring.json", rec)
    rep = scaffold(read_session(s), pkg, update=True)
    assert "prompts/draft.md" in rep.person_edited
    assert (pkg / "prompts" / "draft.md").read_text().startswith("My own prompt")
    text = spec_file.read_text()
    assert "My prose." in text and "rn-faithful Every entry matches its merged change exactly" in text
    assert "outcome.json" in rep.written and "diagram/model.json" in rep.written


def test_update_never_changes_an_edited_file(pkg: Path, tmp_path: Path) -> None:
    """SCF-AC4 as a property test over random edits (docs specs keep their prose; only their acceptance
    section is data)."""
    rng = random.Random(20261120)
    candidates = sorted(p.relative_to(pkg).as_posix() for p in pkg.rglob("*") if p.is_file()
                        and not p.relative_to(pkg).as_posix().startswith(("docs/specs/", "diagram/", "outcome.json",
                                                                          "authoring.json", "blueprint.json",
                                                                          "tempergraph.json")))  # JSON the update reads
    for round_ in range(5):
        edited = rng.sample(candidates, 3)
        before = {}
        for rel in edited:
            p = pkg / rel
            p.write_bytes(p.read_bytes() + f"\n# edit {round_}\n".encode())
            before[rel] = p.read_bytes()
        rep = scaffold(read_session(session(tmp_path / f"s{round_}")), pkg, update=True)
        for rel in edited:
            assert (pkg / rel).read_bytes() == before[rel], rel
            assert rel in rep.person_edited, rel


def test_update_docs_only(pkg: Path, tmp_path: Path) -> None:
    (pkg / "evals" / "cases.json").unlink()
    rep = scaffold(read_session(session(tmp_path / "d")), pkg, update=True, docs_only=True)
    assert not (pkg / "evals" / "cases.json").exists()
    assert all(r.startswith("docs/") or r in ("outcome.json", "blueprint.json") for r in rep.written)


def test_custom_check_is_left_to_write(tmp_path: Path) -> None:
    o = outcome()
    o["intermediate"]["draft"]["criteria"][0]["verifier"] = {"check": "draft_check"}
    out = tmp_path / "out"
    rep = scaffold(read_session(session(tmp_path, o=o, bp=blueprint(outcome=o))), out)
    assert rep.to_write == ["rn-sections"]
    work = tmp_path / "w"
    work.mkdir()
    problems = selftest.run("check_fixtures", out, work)
    assert problems and "expected PASS, got MAYBE" in problems[0]


def test_selftest_reports_drift(pkg: Path, tmp_path: Path) -> None:
    decl = pkg / "workflow/release_notes/__init__.py"
    decl.write_text(decl.read_text().replace("summary='Write the release notes'", "summary=''"))
    assert selftest.run("summaries", pkg, tmp_path)
    (pkg / "diagram" / "model.json").write_text(json.dumps({"digest": "stale"}))
    assert "regenerate" in selftest.run("diagram_current", pkg, tmp_path)[0]
    (pkg / "docs" / "specs" / "draft.spec.md").unlink()
    assert selftest.run("docs", pkg, tmp_path)


def _snapshot(root: Path) -> dict[str, bytes]:
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def _break_diagram(pkg: Path, how: str) -> None:
    if how == "stale":
        (pkg / "diagram" / "model.json").write_text(json.dumps({"digest": "stale"}))
    elif how == "no-model":
        (pkg / "diagram" / "model.json").unlink()
    else:
        (pkg / "diagram" / "workflow.md").unlink()


@pytest.mark.parametrize("how", ["stale", "no-model", "no-workflow-md"])
def test_diagram_current_fails_read_only(pkg: Path, tmp_path: Path, how: str) -> None:
    """LIF-AC15: the check fails on a stale or missing diagram and writes no file; its finding names the remedy."""
    _break_diagram(pkg, how)
    before = _snapshot(pkg)
    problems = selftest.run("diagram_current", pkg, tmp_path)
    assert _snapshot(pkg) == before
    assert len(problems) == 1
    text = problems[0]
    assert f"tempergraph author verify {pkg}" in text
    assert "regeneration" in text and "regenerate" in text
    if how == "stale":
        assert "does not match the spec" in text
    for word in ("upgrade-check", "scaffold --update"):
        assert word not in text


def _verify(pkg: Path, tmp_path: Path, *extra: str) -> tuple[int, dict[str, Any], Registry]:
    reg = Registry()
    reg.register(standin("claude"))
    out = io.StringIO()
    code = main(["author", "verify", str(pkg), "--json", *extra], registry=reg, cwd=tmp_path, out=out,
                err=io.StringIO())
    return code, json.loads(out.getvalue()), reg


def _states(doc: dict[str, Any]) -> dict[str, str]:
    return {r["name"]: r["state"] for r in doc["rungs"]}


def test_author_verify_passes_the_minimal_workflow(pkg: Path, tmp_path: Path) -> None:
    """SCF-B3 / SCF-AC2: rungs 1 to 7 pass with no edit; rung 10 stamps; 8 and 9 were not asked."""
    from tempergraph.package import registry as reg_mod

    code, doc, reg = _verify(pkg, tmp_path)
    assert code == 0, json.dumps([r for r in doc["rungs"] if r["state"] != "passed"], indent=1)
    states = _states(doc)
    assert [states[n] for n in ("load", "compare", "literals", "generated_tests", "coverage", "audit",
                                "register", "stamp")] == ["passed"] * 8
    assert states["judge_seeds"] == states["trial"] == "skipped"
    assert (pkg / "stamp.json").is_file()
    assert any(e["name"] == "release-notes" for e in reg_mod.read_entries())
    rec = json.loads((pkg / "authoring.json").read_text())
    assert rec["verify"]["ok"] is True and rec["verify"]["rungs"]["stamp"] == "passed"
    assert reg.get("claude").calls == []  # type: ignore[attr-defined]  # SCF-AC5: no executor session


def test_author_verify_stops_at_the_comparison(pkg: Path, tmp_path: Path) -> None:
    """SCF-B4: a person added approval to draft; rung 2 names it and the ladder stops."""
    decl = pkg / "workflow/release_notes/__init__.py"
    text = decl.read_text()
    assert "gate=Gate(check=draft_check," in text
    decl.write_text(text.replace("gate=Gate(check=draft_check,", "gate=Gate(check=draft_check, approval=True,", 1))
    code, doc, _ = _verify(pkg, tmp_path)
    assert code == 2
    states = _states(doc)
    assert states["load"] == "passed" and states["compare"] == "failed" and states["stamp"] == "skipped"
    msgs = [f["message"] for r in doc["rungs"] for f in r["findings"]]
    assert any("draft now pauses for approval after a pass; the blueprint does not" in m for m in msgs)


def test_author_verify_audit_rung_takes_the_repository_entry(pkg: Path, tmp_path: Path) -> None:
    """SCF-AC8 (SCF-B18, AUD-B17): an allow-list of `git status` and `@repository` passes rung 6 with no commands file."""
    decl = pkg / "workflow/release_notes/__init__.py"
    text = decl.read_text()
    assert "    return Workflow(\n" in text
    decl.write_text(text.replace("    return Workflow(\n",
                                 "    return Workflow(\n        allow_commands=['git status', '@repository'],\n", 1))
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    code, doc, reg = _verify(pkg, scratch)
    assert _states(doc)["audit"] == "passed", json.dumps([r for r in doc["rungs"] if r["state"] != "passed"], indent=1)
    assert reg.get("claude").calls == []  # type: ignore[attr-defined]


def test_author_verify_seeds_need_seeds_and_trial_a_case(pkg: Path, tmp_path: Path) -> None:
    """Rung 8 on a package with no seeds fails `criterion-no-seed` before any session; rungs 1 to 7 still ran
    and nothing is stamped. `--trial` without a case is refused (SCF-B11, SCF-B13, SCF-B15, SCF-B16, SCF-B17, SCF-B18, SCF-B19, SCF-B20, SCF-B22; more in test_author_trial.py)."""
    code, doc, reg = _verify(pkg, tmp_path, "--judge-seeds")
    assert code == 2
    states = _states(doc)
    assert states["register"] == "passed" and states["judge_seeds"] == "failed" and states["stamp"] == "skipped"
    assert {f["code"] for f in doc["rungs"][7]["findings"]} == {"criterion-no-seed"}
    assert reg.get("claude").calls == []  # type: ignore[attr-defined]
    code, doc, _ = _verify(pkg, tmp_path, "--trial")
    assert code == 2 and doc["refused"] == "trial-needs-case"


def test_verify_coverage_rung_and_decisions(pkg: Path) -> None:
    """Rung 5: without check fixtures nothing is trusted, so the final criteria are uncovered; a recorded
    decision on a criterion clears it (SCF-B18, SCF-B19, SCF-B20, SCF-B21, SCF-B22, AUT-B22)."""
    import shutil

    from tempergraph.author.verify import Rung, _coverage

    shutil.rmtree(pkg / "evals" / "checks")
    spec = load_package(pkg).spec
    assert spec.outcome is not None
    rung = Rung(n=5, name="coverage")
    _coverage(spec, set(), rung)
    ids = {c.id for c in spec.outcome.final}
    assert {f["code"] for f in rung.findings} == {"outcome-uncovered"} and len(rung.findings) == len(ids)
    rung = Rung(n=5, name="coverage")
    _coverage(spec, {str(i) for i in ids}, rung)
    assert rung.findings == []


def test_diagram_currency_by_digest(pkg: Path, tmp_path: Path) -> None:
    """LIF-B3 / LIF-AC2 / CMP-AC4: a CRLF checkout of the committed diagram still passes; a shape change makes the
    committed diagram differ from the compiled graph and fails."""
    for rel in ("diagram/model.json", "diagram/workflow.md"):
        p = pkg / rel
        p.write_bytes(p.read_bytes().replace(b"\n", b"\r\n"))
    assert selftest.run("diagram_current", pkg, tmp_path) == []
    decl = pkg / "workflow/release_notes/__init__.py"
    text = decl.read_text().replace("order=['draft']", "order=['draft', 'polish']")
    decl.write_text(text.replace("        },\n    )", "        \"polish\": Step(prompt='Polish the notes for {request}.', "
                                 "summary='Polish', tools=['read', 'write'], gate=Gate()),\n        },\n    )"))
    assert "does not match the spec" in selftest.run("diagram_current", pkg, tmp_path)[0]


def test_standin_scenario_names_every_executor(pkg: Path, tmp_path: Path) -> None:
    """LIF-B4, release 1: the stand-in run plays `claude`, the reference; a step on an executor of a later
    release is reported by name instead of passing silently (SCF-B11, SCF-B13, SCF-B15, SCF-B16, SCF-B17, SCF-B18, SCF-B19, SCF-B20, SCF-B22)."""
    assert selftest.run("standin_run", pkg, tmp_path / "a") == []
    decl = pkg / "workflow/release_notes/__init__.py"
    text = decl.read_text()
    assert "Step(" in text
    decl.write_text(text.replace("Step(", "Step(executor='antigravity', ", 1))
    got = selftest.run("standin_run", pkg, tmp_path / "b")
    assert got and "antigravity" in got[0], got


def test_standin_run_answers_each_unit_by_name_when_a_route_skips_one(pkg: Path, tmp_path: Path) -> None:
    """SCF-B16, SCF-AC2: the stand-in run answers each session by the unit that asks, so a unit the routes skip on the
    stand-in path takes no reply meant for a later unit."""
    decl = pkg / "workflow/release_notes/__init__.py"
    text = decl.read_text().replace("order=['draft']", "order=['draft', 'polish', 'final']")
    text = text.replace("gate=Gate(check=draft_check", "route=pick, route_targets=['polish', 'final'], "
                        "gate=Gate(check=draft_check")
    judge = ("Judge(file='judges/draft.md', references=['notes'], model='medium', effort='medium', "
             "sizing='Reads one file')")
    extra = "".join(
        f"        \"{name}\": Step(prompt='{name} {{request}}.', summary='{name}', tools=['read', 'write'], "
        f"produces={{'{key}': 'file'}}, model='medium', effort='medium', sizing='Short', gate=Gate(judge={judge})),\n"
        for name, key in (("polish", "extra"), ("final", "summary")))
    decl.write_text(text.replace("        },\n    )", extra + "        },\n    )")
                    + "\n\ndef pick(view):\n    return 'final'\n")
    o = json.loads((pkg / "outcome.json").read_text())
    judged = next(c for c in o["intermediate"]["draft"]["criteria"] if c.get("verified_by") == "judge")
    for name in ("polish", "final"):
        o["intermediate"][name] = {**o["intermediate"]["draft"], "criteria": [{**judged, "id": f"{name}-1"}]}
    (pkg / "outcome.json").write_text(json.dumps(o))
    assert selftest.run("standin_run", pkg, tmp_path / "a") == []
    written = {f.name for f in (tmp_path / "a").rglob("*.md") if ".worktrees" in f.parts[-3]}
    assert "summary.md" in written and "extra.md" not in written  # `final` was given its own reply


def test_standin_run_answers_every_item_of_a_map(pkg: Path, tmp_path: Path) -> None:
    """SCF-B16, SCF-AC2: a map unit has one session for each item, so the stand-in run answers each of them with the
    map's reply instead of ending the run when the second item asks."""
    decl = pkg / "workflow/release_notes/__init__.py"
    text = decl.read_text().replace("order=['draft']", "order=['draft', 'polish']")
    text = text.replace("from tempergraph.api import ", "from tempergraph.api import Map, ")
    judge = ("Judge(file='judges/draft.md', references=['notes'], model='medium', effort='medium', "
             "sizing='Reads one file')")
    extra = ("        \"polish\": Map(items_from=('draft', 'notes'), extract=two, mode='sequential', "
             "step=Step(prompt='Polish {item} of {request}.', summary='Polish one part', tools=['read', 'write'], "
             "produces={'extra': 'file'}, model='medium', effort='medium', sizing='Short', "
             f"gate=Gate(judge={judge}))),\n")
    decl.write_text(text.replace("        },\n    )", extra + "        },\n    )")
                    + "\n\ndef two(ctx):\n    return [{'id': 'a', 'text': 'part a'}, {'id': 'b', 'text': 'part b'}]\n")
    o = json.loads((pkg / "outcome.json").read_text())
    judged = next(c for c in o["intermediate"]["draft"]["criteria"] if c.get("verified_by") == "judge")
    o["intermediate"]["polish"] = {**o["intermediate"]["draft"], "criteria": [{**judged, "id": "polish-1"}]}
    (pkg / "outcome.json").write_text(json.dumps(o))
    assert selftest.run("standin_run", pkg, tmp_path / "a") == []


def test_a_fixture_file_belongs_to_the_unit_under_test_when_two_units_produce_its_key(tmp_path: Path) -> None:
    """SCF-B16, SCF-AC2: two visits of one kind may produce the same artifact key; each one's check fixtures are
    its own artifacts, not the other unit's."""
    from types import SimpleNamespace

    def step(*keys: str) -> Any:
        return SimpleNamespace(step=SimpleNamespace(produces={k: "file" for k in keys}), script=None)

    spec = SimpleNamespace(order=("note", "short", "full"),
                           units={"note": step("note"), "short": step("handoff"), "full": step("handoff")})
    files = [tmp_path / "handoff.md", tmp_path / "note.md"]
    for name in ("short", "full"):
        got = selftest._artifacts(spec, name, files, tmp_path)  # type: ignore[arg-type]
        assert got == {name: {"handoff": "handoff.md"}, "note": {"note": "note.md"}}, name


def _git_fixture_spec(seen: list[dict[str, Any]]) -> Any:
    """An engine fixture spec with no workflow: one unit whose check records its git facts, changed paths,
    artifacts and the files of its workspace."""
    from types import SimpleNamespace

    from tempergraph.contracts import CheckResult

    def check(ctx: Any) -> CheckResult:
        seen.append({"git": ctx.git, "changed": ctx.changed_paths, "artifacts": dict(ctx.artifacts),
                     "files": sorted(p.name for p in ctx.workdir.rglob("*") if p.is_file())})
        return CheckResult(result="PASS", evidence="")

    gate = SimpleNamespace(check=SimpleNamespace(resolve=lambda: check), criteria=[], check_timeout_s=30,
                         judge=None, on_fail="retry", back_targets=())  # what the engine reads a result against
    unit = SimpleNamespace(gate=gate, step=SimpleNamespace(produces={"notes": "file"}), script=None)
    return SimpleNamespace(order=("u",), units={"u": unit}, allow_commands=())


def _git_fixture_root(tmp_path: Path, git_json: str | None) -> Path:
    root = tmp_path / "pkg"
    for which in ("must-pass", "must-fail"):
        folder = root / "evals" / "checks" / "u" / which / "case"
        folder.mkdir(parents=True)
        (folder / "notes.md").write_text("# notes\n", encoding="utf-8")
        if git_json is not None:
            (folder / "git.json").write_text(git_json, encoding="utf-8")
    return root


def test_fixture_git_json_gives_the_check_its_git_facts(tmp_path: Path) -> None:
    """EVS-AC7 (EVS-B9): `git.json` at the top of a fixture folder is the check's git facts and changed paths, under
    LF and CRLF, and is neither an artifact nor a file of the workspace."""
    seen: list[dict[str, Any]] = []
    root = _git_fixture_root(tmp_path, json.dumps({"base": "abc123", "changed_paths": ["a.py", "b.md"]}))
    rows = selftest.fixture_runs(root, tmp_path / "work", _git_fixture_spec(seen))  # type: ignore[arg-type]
    assert {r["crlf"] for r in rows} == {False, True} and len(seen) == 4
    for s in seen:
        assert s["git"].base == "abc123"
        assert s["changed"] == ("a.py", "b.md")
        assert s["files"] == ["notes.md"]
        assert s["artifacts"] == {"u": {"notes": "notes.md"}}


def test_fixture_without_git_json_keeps_the_default_facts(tmp_path: Path) -> None:
    """EVS-AC7 (EVS-B9): a fixture with no `git.json` gets the default git facts and no changed path."""
    from tempergraph.run.checks import GitFacts

    seen: list[dict[str, Any]] = []
    root = _git_fixture_root(tmp_path, None)
    selftest.fixture_runs(root, tmp_path / "work", _git_fixture_spec(seen))  # type: ignore[arg-type]
    assert seen and all(s["git"] == GitFacts() and s["changed"] == () for s in seen)


@pytest.mark.parametrize("text", ["[1, 2]", "not json", json.dumps({"nope": 1})])
def test_a_bad_fixture_git_json_is_an_error_naming_the_file(tmp_path: Path, text: str) -> None:
    """EVS-AC7 (EVS-B9): a `git.json` that is not a JSON object of `GitFacts` fields raises an error naming it."""
    root = _git_fixture_root(tmp_path, text)
    with pytest.raises(ValueError, match=r"git\.json"):
        selftest.fixture_runs(root, tmp_path / "work", _git_fixture_spec([]))  # type: ignore[arg-type]


def test_standin_files_leave_git_json_out_of_the_workspace(tmp_path: Path) -> None:
    """EVS-AC7 (EVS-B9): the stand-in run does not write `git.json` into the workspace."""
    root = _git_fixture_root(tmp_path, json.dumps({"base": "abc123"}))
    work = tmp_path / "ws"
    work.mkdir()
    selftest._standin_files(root, "u", {"notes": "file"}, work)
    assert sorted(p.name for p in work.rglob("*") if p.is_file()) == ["notes.md"]


def test_standin_files_leave_the_runs_own_record_folder_out_of_the_workspace(tmp_path: Path) -> None:
    """EVS-AC7 (EVS-B9), SCF-B16: a fixture's `.tempergraph/` folder is the check's input record, never a step's output;
    the stand-in step does not overwrite what the run wrote there, and the check fixture run still copies it."""
    root = _git_fixture_root(tmp_path, None)
    case = root / "evals" / "checks" / "u" / "must-pass" / "case" / ".tempergraph" / "record"
    case.mkdir(parents=True)
    (case / "base.txt").write_text("fixture-base\n", encoding="utf-8")
    work = tmp_path / "ws"
    work.mkdir()
    selftest._standin_files(root, "u", {"notes": "file"}, work)
    assert sorted(p.name for p in work.rglob("*") if p.is_file()) == ["notes.md"]
    seen: list[dict[str, Any]] = []
    selftest.fixture_runs(root, tmp_path / "work", _git_fixture_spec(seen))  # type: ignore[arg-type]
    assert any("base.txt" in s["files"] for s in seen)


def test_verify_rung_1_runs_the_criteria_lint(pkg: Path, tmp_path: Path) -> None:
    """SCF-B18, SCF-B19, SCF-B20, SCF-B21, SCF-B22 rung 1 with AUT-B19, AUT-B20, AUT-B21: a vague final criterion fails the ladder before the comparison."""
    o = json.loads((pkg / "outcome.json").read_text())
    o["final"][0]["text"] = "The notes are good"
    (pkg / "outcome.json").write_text(json.dumps(o))
    code, doc, _ = _verify(pkg, tmp_path)
    assert code == 2
    assert doc["rungs"][0]["state"] == "failed"
    assert "criterion-vague" in {f["code"] for f in doc["rungs"][0]["findings"]}


@pytest.mark.parametrize("n", [21, 30])
def test_scaffold_of_a_wide_blueprint_compares_equal(tmp_path: Path, n: int) -> None:
    """SCF-B4, SCF-AC3, AC 3: a blueprint of more than 20 units and the workflow scaffolded from it compare equal."""
    o = outcome()
    bp = blueprint(name="wide-flow", outcome=o)
    plain = {"check": False, "judge": False, "signoff": False}
    previous = "notes"
    for i in range(1, n):
        bp["units"].append({"name": f"wide{i}", "kind": "script", "summary": f"Script {i}", "produces": [f"k{i}"],
                            "reads": [previous], "gate": dict(plain)})
        previous = f"k{i}"
    out = tmp_path / "out" / "wide-flow"
    scaffold(read_session(session(tmp_path, o=o, bp=bp)), out)
    reg = Registry()
    reg.register(standin("claude"))
    buf = io.StringIO()
    code = main(["blueprint", "compare", str(out)], registry=reg, cwd=tmp_path, out=buf, err=io.StringIO())
    doc = json.loads(buf.getvalue())
    assert code == 0 and doc["ok"] is True and doc["differences"] == []


def test_release_two_shapes_scaffold_and_compare_clean(tmp_path: Path) -> None:  # SCF-B9, SCF-B11: map, ask and wait
    from tempergraph.author.blueprint import parse
    from tempergraph.author.compare import compare

    o = outcome()
    o["intermediate"]["each"] = {"statement": "Each entry is checked", "criteria": [
        {"id": "rn-each", "severity": "blocker", "verified_by": "judge", "serves": ["rn-complete"],
         "text": "The entry matches its change", "check_method": "Read the entry and its change",
         "verifier": {"references": ["notes"], "scale": {"met": "it matches", "partial": "no partial",
                                                         "unmet": "it does not", "evidence": "the entry"}}}]}
    bp = blueprint(outcome=o)
    sizing = dict(bp["units"][0]["sizing"])
    bp["units"] += [
        {"name": "ok", "kind": "ask", "summary": "Publish these notes?", "reads": ["notes"],
         "gate": {"check": False, "judge": False, "signoff": False}},
        {"name": "each", "kind": "map", "summary": "Check one entry", "produces": ["entry_note"],
         "gate": {"check": False, "judge": True, "signoff": False}, "sizing": sizing, "judge_sizing": sizing},
        {"name": "merged", "kind": "wait", "summary": "Wait for the merge",
         "gate": {"check": False, "judge": False, "signoff": False}}]
    bp["flow"] = {"each": {"map": {"over": "draft.notes"}}, "merged": {"wait": {"event": "notes-merged"}}}
    out = tmp_path / "out"
    scaffold(read_session(session(tmp_path, o=o, bp=bp)), out)
    init = (out / "workflow/release_notes/__init__.py").read_text()
    assert "Map(items_from=('draft', 'notes'), step=Step(" in init and "Ask(questions=[Question(" in init
    assert "Wait(event='notes-merged', check=wait_merged" in init
    assert "{item}" in (out / "prompts/each.md").read_text()
    lp = load_package(out)
    assert [lp.spec.units[n].kind for n in ("draft", "ok", "each", "merged")] == ["step", "ask", "map", "wait"]
    parsed = parse(bp)
    assert not isinstance(parsed, list)
    assert compare(parsed, lp.spec, o) == []
