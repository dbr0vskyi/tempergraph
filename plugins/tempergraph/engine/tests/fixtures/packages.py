"""Fixture workflow packages written to disk (PKG-B11, PKG-B12, PKG-B25), one builder per shape the tests need."""

from __future__ import annotations

import json
import textwrap
from pathlib import Path
from typing import Any

OUTCOME: dict[str, Any] = {
    "schema_version": 1, "revision": 1,
    "statement": "Release notes that cover every merged change since the last tag, faithfully.",
    "deliverables": [{"key": "notes", "kind": "file", "where": "the run's branch"}],
    "final": [{"id": "rn-complete", "severity": "blocker", "verified_by": "judge",
               "text": "Every merged change since the last tag is in the notes or listed as excluded with a reason",
               "check_method": "Compare the notes with the merged changes",
               "verifier": {"references": ["notes"], "scale": {
                   "met": "every change is listed or excluded with a reason", "partial": "no partial: any gap is UNMET",
                   "unmet": "a merged change is missing", "evidence": "the list of changes and where each is"}}}],
    "intermediate": {"draft": {
        "statement": "A draft with the template's headings whose entries match the changes",
        "criteria": [
            {"id": "rn-sections", "severity": "blocker", "verified_by": "check", "serves": ["rn-complete"],
             "text": "The notes have the template's four headings in order", "verifier": {"check": "draft_check"}},
            {"id": "rn-faithful", "severity": "blocker", "verified_by": "judge", "serves": ["rn-complete"],
             "text": "Every entry matches what its merged change did", "check_method": "Read each entry and its change",
             "verifier": {"references": ["notes"], "scale": {
                 "met": "each entry matches its change", "partial": "no partial: any gap is UNMET",
                 "unmet": "an entry misstates its change", "evidence": "entry and change pairs"}}}]}},
    "assumptions": [], "revisions": [],
}

DECLARATION = '''
from tempergraph.api import Gate, Judge, Routing, Step, Workflow, text

from .checks import draft_check


def workflow():
    return Workflow(
        order=["draft"],
        routing=Routing(description="Write release notes for the changes since the last tag"),
        issue_repository="acme/release-notes",
        units={"draft": Step(prompt=text("prompts/draft.md"), tools=["read", "write"], produces={"notes": "file"},
                             gate=Gate(check=draft_check, judge=Judge(file="judges/draft.md", references=["notes"])))},
    )
'''

INLINE_CRITERIA = '''

INLINE = [Criterion(id="rn-sections", text="The notes have the template's four headings in order", mechanical=True),
          Criterion(id="rn-faithful", text="Every entry matches what its merged change did",
                    check_method="Read each entry and its change")]
'''

CHECKS = '''
from tempergraph.api import CheckFinding, CheckResult


def draft_check(ctx):
    path = ctx.workdir / str((ctx.artifacts.get("draft") or {}).get("notes") or "notes.md")
    text = path.read_text(encoding="utf-8") if path.is_file() else None
    bad = text is not None and text.lstrip().startswith("# Added") and "# Removed" not in text
    return CheckResult(result="FAIL" if bad else "PASS", evidence="four headings",
                       findings=[CheckFinding(status="fail" if bad else "pass", criterion="rn-sections",
                                              message="the four headings")])
'''

OVERVIEW = """# Release notes

## 1. Overview

{statement}

## 6. Acceptance criteria

- [ ] rn-complete Every merged change since the last tag is in the notes or listed as excluded with a reason
"""

UNIT_SPEC = """# draft

## 1. Overview

Writes the notes. See the [overview](overview.spec.md).

## 6. Acceptance criteria

- [ ] rn-sections The notes have the template's four headings in order
- [ ] rn-faithful Every entry matches what its merged change did
"""


def blueprint(name: str = "release-notes", outcome: dict[str, Any] | None = None) -> dict[str, Any]:
    """The approved blueprint of the minimal package (SCF-B9, SCF-B11)."""
    from tempergraph.author.blueprint import outcome_digest

    o = outcome or OUTCOME
    return {"schema_version": 1, "name": name,
            "units": [{"name": "draft", "kind": "step", "summary": "Write the release notes", "produces": ["notes"],
                       "reads": [], "gate": {"check": True, "judge": True, "signoff": False},
                       "sizing": {"model": "medium", "effort": "medium",
                                  "why": "One document written from a short list of changes"},
                       "judge_sizing": {"model": "medium", "effort": "medium",
                                        "why": "Reads one file against three criteria"}}],
            "outcome_ref": {"revision": o["revision"], "digest": outcome_digest(o)},
            "input": {"kind": "text", "parameters": []}}


def write(root: Path, rel: str, content: str | dict[str, Any] | list[Any]) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content if isinstance(content, str) else json.dumps(content, indent=2), encoding="utf-8")
    return path


def change_notes(version: str) -> dict[str, Any]:
    """`changes/<version>.json` of a fixture package (PKG-B27): one entry that is not breaking, no `draft` marker.
    ARC-AC7: this file with no marker is the fixture for which `change-notes-incomplete` gives nothing."""
    return {"schema_version": 1, "version": version, "entries": [
        {"id": f"E{version}-1", "audience": "workflow", "kind": "changed", "breaking": False,
         "surface": "declaration", "subject": "the draft step", "detect": [],
         "migrate": {"action": "none", "reason": "informational"}, "proof": [], "note": "A fixture change."}]}


def minimal_package(parent: Path, name: str = "release-notes", version: str = "0.1.0", *,
                    declaration: str = DECLARATION, checks: str = CHECKS, inline_criteria: bool = False) -> Path:
    """The minimal package of PKG-B25. `inline_criteria` also declares the draft gate's criteria inline
    (the older form, WFM-B5), which with `outcome.json` is `criterion-declared-twice`."""
    root = parent / name
    mod = name.replace("-", "_")
    write(root, ".claude-plugin/plugin.json", {"name": f"{name}-tgraph", "version": version, "description": "Release notes", "author": {"name": "Example Owner"}, "license": "MIT",
                                               "dependencies": ["tempergraph"]})
    write(root, "tempergraph.json", {"schema_version": 1, "name": name, "entry": f"{mod}:workflow",
                                     "workflow_api": 1, "docs": "provisional"})
    write(root, f"changes/{version}.json", change_notes(version))
    write(root, "outcome.json", OUTCOME)
    write(root, "workflow/pyproject.toml", textwrap.dedent(f'''
        [project]
        name = "tgwf-{name}"
        requires-python = ">=3.11"
        dependencies = []
    '''))
    decl = declaration
    if inline_criteria:
        decl = decl.replace("from tempergraph.api import Gate,", "from tempergraph.api import Criterion, Gate,")
        decl = decl.replace('references=["notes"]))', 'references=["notes"]), criteria=INLINE)')
        decl += INLINE_CRITERIA
    write(root, f"workflow/{mod}/__init__.py", textwrap.dedent(decl))
    write(root, f"workflow/{mod}/checks.py", textwrap.dedent(checks))
    write(root, "prompts/draft.md", "Write release notes for {request} into notes.md.\n")
    write(root, "judges/draft.md", "# Stance\n\nVerify the notes against the changes.\n\n# Brief\n\nRead notes.md.\n")
    write(root, "evals/cases.json", {"schema_version": 1, "cases": [{"id": "case-1", "request": "v1.2"}]})
    write(root, "evals/checks/draft/must-pass/notes.md", "# Added\n# Changed\n# Fixed\n# Removed\n")
    write(root, "evals/checks/draft/must-fail/notes.md", "# Added\n")
    write(root, "blueprint.json", blueprint(name))
    write(root, "authoring.json", {"schema_version": 1, "entry_path": "scratch"})
    write(root, "diagram/workflow.md", "draft -> outcome -> finalizer\n")
    write(root, "tests/test_release_notes.py", "def test_placeholder():\n    assert True\n")
    write(root, "docs/README.md", "# Docs\n\nRules: provisional (the engine's docs README).\n")
    write(root, "docs/specs/overview.spec.md", OVERVIEW.format(statement=OUTCOME["statement"]))
    write(root, "docs/specs/draft.spec.md", UNIT_SPEC)
    write(root, "README.md", f"# {name}\n\nWrites release notes. Start: `tempergraph run {name} v1.2`.\n")
    return root


def package_parts(root: Path, name: str, outcome: dict[str, Any] | None = None, units: tuple[str, ...] = ()) -> Path:
    """The non-declaration parts every package carries (PKG-B11, PKG-B12), for a test that writes its own declaration."""
    write(root, "workflow/pyproject.toml", f'[project]\nname = "tgwf-{name}"\ndependencies = []\n')
    write(root, "outcome.json", outcome or {"schema_version": 1, "revision": 1, "statement": "Done well.",
                                            "deliverables": [], "intermediate": {
                                                u: {"statement": f"{u} done", "criteria": []} for u in units},
                                            "final": [
                                                {"id": "done", "text": "The work is done", "verified_by": "judge",
                                                 "check_method": "Read the result"}]})
    write(root, "evals/cases.json", {"schema_version": 1, "cases": [{"id": "case-1", "request": "x"}]})
    write(root, "diagram/workflow.md", "generated\n")
    write(root, "tests/test_placeholder.py", "def test_placeholder():\n    assert True\n")
    write(root, "README.md", f"# {name}\n")
    write(root, "docs/README.md", "# Docs\n")
    return root
