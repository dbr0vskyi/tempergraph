"""Task q8: which lines of a plan's Docs to update section list a document, and what the plan and expand checks say of
a listed document that no `docs` row changes (plan-document-list spec, PDL-B1 to PDL-B3). The file builds its own
scratch repository."""

from __future__ import annotations

import importlib
import re
import subprocess
import time
from pathlib import Path
from typing import Any

from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, git_facts, run_check

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
fmt = importlib.import_module("tgwf_temperspec.specfmt")
PLAN = "docs/plans/t.plan.md"
UNITS = ("plan", "expand")
LINKS = {"plan": "ts-plan-links", "expand": "ts-exp-links"}
KEY = {"plan": {"plan": PLAN}, "expand": {"phases": PLAN}}

# (id, kind, file, proves, change)
Row = tuple[str, str, str, str, str]
TEST_ROW: Row = ("1.1", "test", "tests/test_a.py", "AC 1", "Assert it")


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=cwd,
                          capture_output=True, text=True, check=True).stdout


def _write(root: Path, path: str, text: str) -> None:
    (root / path).parent.mkdir(parents=True, exist_ok=True)
    (root / path).write_text(text, encoding="utf-8")


def _plan_text(rows: list[Row], docs: str) -> str:
    out = ["---\ntask: t\ncomplexity: simple\nstatus: planned\nspecs: []\n---\n", "# Plan: t\n",
           "## 0. Hand-off\n\n- Triage note: `docs/tasks/t.triage.md`\n",
           "## 1. Requirements\n\n| Req | Criteria | Statement | Spec ids |\n|---|---|---|---|\n| R1 | AC 1 | x | |\n",
           "## 2. Phases\n",
           "### Phase 1: part\n\nGoal: part is in place.\nWeight: light\n\n"
           "| Row | Kind | Req | File | Proves | Change | Completed |\n|---|---|---|---|---|---|---|"]
    out += [f"| {i} | {k} | R1 | `{f}` | {p} | {c} | |" for i, k, f, p, c in rows]
    out.append("\n## 3. Verification\n\n- `git --version`\n\n| Criterion | Test | Command |\n|---|---|---|\n"
               "| AC 1 | `tests/test_a.py` | `git --version` |\n\n## 4. Docs to update\n\n" + docs + "\n")
    return "\n".join(out)


def _repo(root: Path, rows: list[Row], docs: str) -> str:
    """A base commit that holds the files the rows name, and the plan as the last commit. Returns the base commit."""
    root.mkdir(parents=True)
    _git(root, "init", "-q", "-b", "main")
    for f in ("src/a.py", "tests/test_a.py"):
        _write(root, f, "base\n")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "base")
    base = _git(root, "rev-parse", "HEAD").strip()
    _write(root, PLAN, _plan_text(rows, docs))
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "docs(temperspec): plan for t")
    return base


def _links(tmp: Path, name: str, docs: str, unit: str, rows: list[Row] | None = None) -> list[Any]:
    """The failing findings of the links criterion of `unit`'s gate for a plan whose section is `docs`."""
    root = tmp / f"{name}-{unit}"
    base = _repo(root, rows or [TEST_ROW], docs)
    ctx = CheckContext(unit=unit, workdir=root, request={}, artifacts={unit: KEY[unit]}, values={},
                       git=git_facts(root, base), allow=SPEC.allow_commands,
                       out_dir=root.parent / f"{root.name}.out", deadline_at=time.monotonic() + 60)
    res, _ = run_check(SPEC.units[unit].gate, ctx)
    return [f for f in res.findings if f.status == "fail" and f.criterion == LINKS[unit]]


# -- PDL-B1: a listed item that begins with a path, and no docs row for it, fails ---------------------------------

# (label, section text, the listed path, the other paths the item or the section names)
LISTED = [
    ("code span with a reason", "- `docs/guide.md`: the install steps change", "docs/guide.md", ()),
    ("code span, reason and a second path", "- `docs/guide.md`: the install steps change, see also `docs/other.md`",
     "docs/guide.md", ("docs/other.md",)),
    ("bare .md file name", "- README.md: the install steps change", "README.md", ()),
    ("numbered", "1. `docs/guide.md`: the install steps change", "docs/guide.md", ()),
    ("nested under a None item", "- None.\n  - `docs/guide.md`: the install steps change", "docs/guide.md", ()),
    ("beside a None item", "- None. The generated file `out/report.md` is not updated.\n"
     "- `docs/guide.md`: the install steps change", "docs/guide.md", ("out/report.md",)),
    ("numbered beside a None item", "- none: nothing else changes\n1. `docs/guide.md`: the install steps change",
     "docs/guide.md", ()),
]


def test_pdl_ac1_a_listed_item_with_no_docs_row_fails_and_names_its_path(tmp_path: Path) -> None:
    # PDL-AC1, PDL-B1
    for n, (label, docs, path, others) in enumerate(LISTED):
        for unit in UNITS:
            hits = _links(tmp_path, f"listed{n}", docs, unit)
            assert [f for f in hits if f"`{path}`" in f.message], (label, unit, [f.message for f in hits])
            assert not [f for f in hits if any(f"`{o}`" in f.message for o in others)], (label, unit)


def test_pdl_ac1_a_second_path_inside_a_listed_item_is_never_read(tmp_path: Path) -> None:
    # PDL-AC1, PDL-B1
    rows = [TEST_ROW, ("1.2", "docs", "docs/a.md", "", "Rename the document")]
    for unit in UNITS:
        docs = "- `docs/a.md`: renamed, see also `docs/b.md`"
        hits = _links(tmp_path, "renamed", docs, unit, rows)
        assert not [f for f in hits if "`docs/b.md`" in f.message], (unit, [f.message for f in hits])


# -- PDL-B2: a line that is not a listed item beginning with a path lists nothing ----------------------------------

QUIET = [
    ("a None item with a sentence", "- None. The generated file `out/report.md` is not updated."),
    ("a lower-case none with a reason", "- none: nothing else changes"),
    ("NONE with a reference after a dash", "- NONE - see `docs/guide.md`"),
    ("a paragraph", "The file `docs/guide.md` is not updated."),
    ("a table row", "| File | Reason |\n|---|---|\n| `docs/guide.md` | not updated |"),
    ("an item that opens with other words", "- Not updated: `docs/guide.md`"),
    ("the recorded form", "- None.\n\nThe guide `docs/guide.md` is not updated."),
]


def test_pdl_ac2_a_line_that_is_not_a_listed_item_makes_no_finding(tmp_path: Path) -> None:
    # PDL-AC2, PDL-B2
    for n, (label, docs) in enumerate(QUIET):
        for unit in UNITS:
            hits = _links(tmp_path, f"quiet{n}", docs, unit)
            assert not hits, (label, unit, [f.message for f in hits])


def test_pdl_ac2_the_plan_rule_example_passes_the_link_check() -> None:
    # PDL-AC2, PDL-B2
    text = (ROOT / "rules" / "plan.rule.md").read_text(encoding="utf-8")
    example = re.search(r"```markdown\n(.*?)\n```", text, re.S)
    assert example, "the plan rule holds no example"
    plan = fmt.parse_plan(example.group(1))
    assert not fmt.link_problems(plan), fmt.link_problems(plan)


# -- PDL-B3: the finding says what the plan would leave false ----------------------------------------------------


def test_pdl_ac3_the_finding_names_the_path_and_the_harm_and_its_fix_says_what_to_do(tmp_path: Path) -> None:
    # PDL-AC3, PDL-B3
    for unit in UNITS:
        hits = [f for f in _links(tmp_path, "harm", "- `docs/guide.md`: the install steps change", unit)
                if "`docs/guide.md`" in f.message]
        assert hits, unit
        for f in hits:
            assert "would be left as it was although the change makes it false" in f.message, f.message
            assert "a `docs` row" in f.fix and "take the item out of the list" in f.fix, f.fix
