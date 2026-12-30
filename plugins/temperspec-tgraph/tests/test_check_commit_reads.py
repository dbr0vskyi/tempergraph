"""A check reads the base commit's documents a bounded number of times (spec check-commit-reads, CMR-B1, CMR-B2). The
fixtures are real git repositories with hundreds of specs and decision records; each check's record of the commands it
asked for (`command_count`) is held against the formulas of the spec, and the verdicts, findings and evidence text are
the text the same fixtures gave when each record of the base was read by a command of its own. `AC <n>` are the task's."""

from __future__ import annotations

import importlib
import os
import time
from pathlib import Path
from typing import Any

import pytest
import test_decision_accepted as acc
from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts, command_entries, git_facts, run_check
from tempergraph.run.outcome import outcome_unit

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
checks = importlib.import_module("tgwf_temperspec.checks")
fmt = importlib.import_module("tgwf_temperspec.specfmt")
PLAN = "docs/plans/t.plan.md"
TRIAGE = "docs/tasks/t.triage.md"
OWNERS = 20
FIXED = 10  # CMR-B2: the commands a plan check asks for besides one for each distinct file the rows name


def _record(title: str, context: str = "Some history of the choice.") -> str:
    return f"# {title}\n\n## Context\n\n{context}\n\n## Decision\n\nUse it.\n"


def _owner_spec(k: int) -> str:
    return (f"# Owner {k}\n\n## Purpose\n\nWhat owner {k} does.\n\n## Behaviours\n\n"
            f"### OW{k}-B1 Idle sessions end\n\nWHEN a session has been idle THE service SHALL end it. Decision: "
            f"[the record](../adr/rec{k}.adr.md).\n\n- GIVEN idle WHEN a request arrives THEN it is refused\n\n"
            f"## Acceptance criteria\n\n- OW{k}-AC1 (OW{k}-B1): A request on an idle session is refused\n")


def _files(scale: int) -> dict[str, str]:
    """300 specs and 150 records at scale 1 (20 owner specs that each name a record; the even ones are replaced by
    another record), twice that at scale 2."""
    files = {"tempergraph.commands.json": '{"schema_version": 1, "commands": ["pytest", "ruff check"]}\n',
             "src/tool/__init__.py": "", TRIAGE: "# Triage: t\n\n## Acceptance criteria\n\n1. A request is refused\n"}
    for k in range(OWNERS):
        files[f"docs/specs/own{k}.spec.md"] = _owner_spec(k)
        files[f"docs/adr/rec{k}.adr.md"] = _record(f"Record {k}")
        files[f"src/tool/m{k}.py"] = f"VALUE = {k}\n"
        files[f"tests/test_m{k}.py"] = (f'"""OW{k}-AC1."""\nfrom tool import m{k}\n\n\ndef test_m{k}():  # OW{k}-AC1\n'
                                       f"    assert m{k}.VALUE >= 0\n")
        if k % 2 == 0:
            files[f"docs/adr/new{k}.adr.md"] = _record(f"New {k}", f"This replaces [the old one](rec{k}.adr.md).")
    for i in range(300 * scale - OWNERS):
        files[f"docs/specs/fill{i}.spec.md"] = _owner_spec(OWNERS + i).replace(f"../adr/rec{OWNERS + i}", "../adr/rec0")
    for i in range(150 * scale - OWNERS - OWNERS // 2):
        files[f"docs/adr/fill{i}.adr.md"] = _record(f"Filler {i}")
    return files


def _rows(owners: int) -> list[tuple[str, str]]:
    return [(f"src/tool/m{k}.py", "code") for k in range(owners)]


def _plan_text(owners: int) -> str:
    rows = [f"| 1.{k + 1} | code | R1 | `{f}` | | Change it | |" for k, (f, _) in enumerate(_rows(owners))]
    return "\n".join([
        "---\ntask: t\ncomplexity: simple\nstatus: planned\nspecs: []\n---\n", "# Plan: t\n",
        f"## 0. Hand-off\n\n- Triage note: `{TRIAGE}`\n",
        "## 1. Requirements\n\n| Req | Criteria | Statement | Spec ids |\n|---|---|---|---|\n| R1 | AC 1 | x | |\n",
        "## 2. Phases\n", "### Phase 1: part\n\nGoal: part is in place.\nWeight: light\n",
        "| Row | Kind | Req | File | Proves | Change | Completed |\n|---|---|---|---|---|---|---|",
        *rows, "\n## 3. Verification\n\n- `pytest tests`\n\n| Criterion | Test | Command |\n|---|---|---|\n"
        "| AC 1 | `tests/test_m0.py` | `pytest tests` |\n\n## 4. Docs to update\n\n- None\n"])


def _plan_repo(root: Path, scale: int) -> str:
    """A base commit with the fixture files, then the run's commit with the plan; returns the base."""
    root.mkdir(parents=True)
    acc._git(root, "init", "-q", "-b", "main")
    for rel, text in _files(scale).items():
        acc._write(root, rel, text)
    acc._git(root, "add", "-A")
    acc._git(root, "commit", "-q", "-m", "base")
    base = acc._git(root, "rev-parse", "HEAD")
    acc._write(root, PLAN, _plan_text(OWNERS))
    acc._git(root, "add", "-A")
    acc._git(root, "commit", "-q", "-m", "docs(temperspec): plan for t")
    return base


def _plan_check(root: Path, base: str, unit: str = "plan") -> Any:
    key = {"plan": {"plan": PLAN}, "expand": {"phases": PLAN}}[unit]
    ctx = CheckContext(unit=unit, workdir=root, request={}, artifacts={unit: key, "triage": {"triage_note": TRIAGE}},
                       values={}, git=git_facts(root, base), allow=SPEC.allow_commands,
                       out_dir=root.parent / f"{root.name}.out", deadline_at=time.monotonic() + 120)
    return run_check(SPEC.units[unit].gate, ctx)[0]


def _count(res: Any) -> int:
    return command_entries(res.runs)[1]


def _seen(res: Any) -> list[str]:
    """The verdict, every finding and the evidence lines of the architecture block, as text."""
    lines = res.evidence.splitlines()
    start = next((i for i, ln in enumerate(lines) if ln.startswith("Architecture of the files")), len(lines))
    arch = [ln for ln in lines[start:start + 1 + OWNERS]]
    found = [f"{f.criterion}|{f.status}|{f.place}|{f.message}" for f in res.findings]
    return [res.result, *found, *arch]


# The text the plan check gave on the base commit (each record of the base read by a command of its own).
_OWNED = ((0, ""), (1, " (accepted)"), (10, ""), (11, " (accepted)"), (12, ""), (13, " (accepted)"), (14, ""),
          (15, " (accepted)"), (16, ""), (17, " (accepted)"), (18, ""), (19, " (accepted)"), (2, ""), (3, " (accepted)"),
          (4, ""))
PLAN_SEEN: list[str] = [
    "FAIL",
    *[f"ts-plan-form|fail|2. Phases|code row `1.{n}` has no test row before it in `Phase 1: part`" for n in range(1, 9)],
    "ts-plan-links|pass|docs/plans/t.plan.md|",
    "ts-plan-trace|fail|3. Verification|the test `tests/test_m0.py` of AC 1 is the file of no test row",
    "ts-plan-size|fail|docs/plans/t.plan.md|the plan says `simple` but measures over the limit: rows 20 > 12; files 20 > 10",
    "ts-plan-scope|pass|docs/plans/t.plan.md|",
    "ts-plan-ruleread|n_a||the rule files are not in the repository (`.claude/rules/temperspec/`)",
    "ts-plan-commit|pass|git|",
    "ts-plan-pins|pass|docs/plans/t.plan.md|",
    "ts-plan-budget|n_a|docs/plans/t.plan.md|the plan edits no spec that exists yet",
    "Architecture of the files the plan's rows change (ts-plan-arch; open each spec and record before you grade):",
    *[f"- `docs/specs/own{k}.spec.md` owns row 1.{k + 1} `src/tool/m{k}.py`. records: `docs/adr/rec{k}.adr.md`{acc}"
      for k, acc in _OWNED],
    "- `docs/specs/o...",
    "File-to-spec index of the files the plan's rows name (FSI-B8; dependent specs are context, never to edit):",
    "`src/tool/m0.py`: owners `docs/specs/own0.spec.md` (tests/test_m0.py)",
    "`src/tool/m1.py`: owners `docs/specs/own1.spec.md` (tests/test_m1.py)",
    "`src/tool/m2.py`: owners `docs/specs/own2.spec.md` (tests/test_m2.py)",
]


@pytest.mark.parametrize("scale", [1, 2])
def test_cmr_ac3_the_plan_check_asks_for_ten_commands_and_one_for_each_file_whatever_the_repository_holds(
        tmp_path: Path, scale: int) -> None:
    # CMR-AC3, AC 1, AC 5
    base = _plan_repo(tmp_path / "r", scale)
    res = _plan_check(tmp_path / "r", base)
    files = len({f for f, _ in _rows(OWNERS)})
    assert _seen(res) == PLAN_SEEN
    assert _count(res) <= FIXED + files, _count(res)


# -- the discovery check -----------------------------------------------------------------------------------------

OLD = "docs/adr/rec3.adr.md"
NEW = "docs/adr/rec-new.adr.md"
SPEC_FILE = "docs/specs/own3.spec.md"


def _discovery_repo(work: Path, others: int) -> str:
    records = {f"docs/adr/other{i}.adr.md": _record(f"Other {i}") for i in range(others)}
    records[OLD] = _record("Record 3")
    records[SPEC_FILE] = _owner_spec(3)
    records.update({f"docs/specs/other{i}.spec.md": _owner_spec(100 + i).replace(f"rec{100 + i}", "other0")
                    for i in range(others * 2)})
    return acc._repo(work, records)


def _discovery(work: Path, base: str, *changed: str) -> Any:
    facts = GitFacts(base=base, own_base="", changed_paths=(acc.HAND, *changed))
    ctx = CheckContext(unit="discovery", workdir=work, request={"task_id": "i1"}, artifacts={"discovery": {"handoff": acc.HAND}},
                       git=facts, allow=SPEC.allow_commands, out_dir=work.parent / f"{work.name}.out",
                       deadline_at=time.monotonic() + 120)
    return run_check(SPEC.units["discovery"].gate, ctx)[0]


def _found(res: Any) -> list[str]:
    return [f"{f.criterion}|{f.status}|{f.place}|{f.message}" for f in res.findings
            if f.criterion.startswith(("ts-dis-adr",))]


# The decision-record findings the discovery check gave on the base commit for the two runs below.
POINTER_SEEN: list[str] = [
    "ts-dis-adrbody|pass||",
    "ts-dis-adrform|n_a||the step created or changed no decision record",
    "ts-dis-adrlead|n_a||the step created or changed no decision record",
    "ts-dis-adrspecs|n_a||the run wrote no decision record that replaces another record",
    "ts-dis-adrpair|pass||",
    "ts-dis-adrunread|pass||",
]
REPLACE_SEEN: list[str] = [
    "ts-dis-adrbody|n_a||the step changed no decision record the base commit holds as accepted",
    *[f"ts-dis-adrform|fail|docs/adr/rec-new.adr.md:1|section `## {s}` is missing" for s in (
        "Current state", "Forces", "Options considered", "Decision rationale", "Consequences", "Risks",
        "Assumptions", "Revisit when")],
    f"ts-dis-adrlead|pass|{NEW}|"
    f"{len(_record('New', 'This replaces [the old one](rec3.adr.md).').encode('utf-8'))} bytes within 10,240",
    "ts-dis-adrspecs|pass||",
    "ts-dis-adrpair|pass||",
    "ts-dis-adrunread|pass||",
]


@pytest.mark.parametrize("others", [50, 100, 150])
def test_cmr_ac1_a_run_that_changes_one_record_asks_for_ten_commands_and_one_for_each_changed_file(
        tmp_path: Path, others: int) -> None:
    # CMR-AC1, AC 3: the count is the same whatever the number of records the run left alone
    base = _discovery_repo(tmp_path / "w", others)
    acc._write(tmp_path / "w", OLD, acc._under_title(_record("Record 3"), acc.POINTER))
    res = _discovery(tmp_path / "w", base, OLD)
    assert _found(res) == POINTER_SEEN
    assert _count(res) <= 10 + 2


def test_cmr_ac1_a_record_whose_path_git_quotes_does_not_change_the_text_of_the_record_before_it(tmp_path: Path) -> None:
    # CMR-AC1: git prints the header of a path with a double quote in quotes; the file is skipped, as a read of
    # each record by its own command skipped it, and its text is not added to the record listed before it
    work = tmp_path / "w"
    records = {OLD: _record("Record 3"), SPEC_FILE: _owner_spec(3),
               'docs/adr/rec3x"quoted.adr.md': _record("Quoted", "Text of a record that is not rec3.")}
    base = acc._repo(work, records)
    acc._write(work, OLD, acc._under_title(_record("Record 3"), acc.POINTER))
    res = _discovery(work, base, OLD)
    assert _found(res) == POINTER_SEEN


def _empty_tree_asked(res: Any) -> list[str]:
    """The tree each command that printed the base's documents named as the empty side of its diff: the id before the
    base commit, which is the last one before the pathspec."""
    out = []
    for r in res.runs:
        argv = list(r["argv"])
        if "diff" in argv and "--" in argv and argv[argv.index("--") + 1].startswith("*"):
            out.append(argv[argv.index("--") - 2])
    return out


def test_cmr_ac2_the_empty_tree_the_check_diffs_from_is_the_one_git_gives_the_repository(tmp_path: Path) -> None:
    # CMR-AC2, AC 5: no object id is written into the check; the id it names is the one git hashes an empty tree to
    work = tmp_path / "w"
    base = _discovery_repo(work, 5)
    acc._write(work, OLD, acc._under_title(_record("Record 3"), acc.POINTER))
    res = _discovery(work, base, OLD)
    assert _found(res) == POINTER_SEEN
    assert set(_empty_tree_asked(res)) == {acc._git(work, "hash-object", "-t", "tree", "/dev/null")}


def test_the_check_reads_the_base_of_a_repository_with_the_other_object_format(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # the same run on a repository of 64-hex ids: the base's records are listed and read as on a 40-hex one
    monkeypatch.setenv("GIT_DEFAULT_HASH", "sha256")
    work = tmp_path / "w"
    base = _discovery_repo(work, 5)
    if len(base) != 64:
        pytest.skip("this git cannot make a repository with 64-hex object ids")
    acc._write(work, OLD, acc._under_title(_record("Record 3"), acc.POINTER))
    res = _discovery(work, base, OLD)
    assert _found(res) == POINTER_SEEN
    assert set(_empty_tree_asked(res)) == {acc._git(work, "hash-object", "-t", "tree", "/dev/null")}
    assert _empty_tree_asked(res) and len(_empty_tree_asked(res)[0]) == 64


@pytest.mark.parametrize("others", [50, 100, 150])
def test_cmr_ac2_a_run_that_writes_a_replacing_record_reads_the_base_documents_once(tmp_path: Path, others: int) -> None:
    # CMR-AC2, AC 3: also with a replacing record the run wrote, the count does not follow the repository
    # DIS-AC7, AC 1, AC 4: the record the run created gives a passing `ts-dis-adrlead` size line (bytes within 10,240)
    work = tmp_path / "w"
    base = _discovery_repo(work, others)
    acc._write(work, NEW, _record("New", "This replaces [the old one](rec3.adr.md)."))
    acc._write(work, SPEC_FILE, _owner_spec(3).replace("rec3", "rec-new"))
    res = _discovery(work, base, NEW, SPEC_FILE)
    assert _found(res) == REPLACE_SEEN
    assert _count(res) <= 10 + 3


# -- the other checks that read a commit --------------------------------------------------------------------------


def _alike(tmp_path: Path, build: Any) -> tuple[int, int]:
    """The count of a check on two repositories that differ only in the specs and records the run left alone."""
    return build(tmp_path / "small", 1), build(tmp_path / "big", 2)


def _marked_repo(root: Path, scale: int) -> tuple[str, str]:
    """The plan repository, then a commit of the run that builds row 1.1, then the plan with the row marked."""
    base = _plan_repo(root, scale)
    acc._write(root, "src/tool/m0.py", "VALUE = 100\n")
    acc._git(root, "add", "-A")
    acc._git(root, "commit", "-q", "-m", "feat: row 1.1")
    marked = _plan_text(OWNERS).replace("| Change it | |", "| Change it | ✓ 2026-12-14 |", 1)
    acc._write(root, PLAN, marked)
    acc._git(root, "add", "-A")
    acc._git(root, "commit", "-q", "-m", "feat: mark row 1.1")
    return base, marked


def _context(root: Path, base: str, unit: str = "outcome") -> CheckContext:
    facts = git_facts(root, base, "main")
    assert facts is not None
    ctx = CheckContext(unit=unit, workdir=root, request={}, artifacts={}, values={}, git=facts,
                       allow=SPEC.allow_commands, out_dir=root.parent / f"{root.name}.out",
                       deadline_at=time.monotonic() + 120)
    ctx.settings = {"deliverables": [], "outcome_check": SPEC.outcome.check.ref}  # type: ignore[union-attr]
    return ctx


def test_cmr_ac1_the_expand_check_asks_for_the_same_number_on_a_small_and_a_big_repository(tmp_path: Path) -> None:
    # CMR-AC1, AC 3
    def build(root: Path, scale: int) -> int:
        return _count(_plan_check(root, _plan_repo(root, scale), "expand"))
    small, big = _alike(tmp_path, build)
    assert small == big


def test_cmr_ac1_the_outcome_check_asks_for_the_same_number_on_a_small_and_a_big_repository(tmp_path: Path) -> None:
    # CMR-AC1, AC 3
    def build(root: Path, scale: int) -> int:
        _marked_repo(root, scale)
        base = acc._git(root, "rev-list", "--max-parents=0", "HEAD")
        ctx = _context(root, base)
        run_check(outcome_unit(SPEC).gate, ctx)  # type: ignore[union-attr]
        return len(ctx.runs)
    small, big = _alike(tmp_path, build)
    assert small == big


def test_cmr_ac1_the_readers_of_kept_marks_traced_and_fresh_ask_for_the_same_number_on_two_repositories(
        tmp_path: Path) -> None:
    # CMR-AC1, AC 3
    def build(root: Path, scale: int) -> int:
        base, marked = _marked_repo(root, scale)
        ctx = _context(root, base)
        checks._kept_marks(ctx, fmt.parse_plan(marked), PLAN)
        specs = [f"docs/specs/own{k}.spec.md" for k in range(3)]
        checks._traced(ctx, specs, checks._walk(ctx))
        checks._fresh(ctx, specs)
        return len(ctx.runs)
    small, big = _alike(tmp_path, build)
    assert small == big and small > 0


def test_a_read_at_the_base_that_cannot_start_is_read_by_a_plain_run_and_changes_no_verdict(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # CMR-B3, CRO-AC8, AC 5: the engine refuses a run at the base while its own `PYTHONPATH` holds a symbolic link
    # that loops (a path into the workspace is cleaned and starts); a read that did not start must not read as "the
    # base holds no such file", which fails a removal row and drops the accepted records
    root = tmp_path / "r"
    base = _plan_repo(root, 1)
    removal = "\n| 1.99 | remove | R1 | `src/tool/__init__.py` | | Remove it | |\n\n## 3. Verification"
    acc._write(root, PLAN, _plan_text(OWNERS).replace("\n\n## 3. Verification", removal))
    acc._git(root, "add", "-A")
    acc._git(root, "commit", "-q", "-m", "docs(temperspec): plan for t")
    normal = _plan_check(root, base)
    loop = tmp_path / "looping-link"
    loop.symlink_to("looping-link")
    monkeypatch.setenv("PYTHONPATH", f"{loop}{os.pathsep}{os.environ.get('PYTHONPATH', '')}")
    refused = _plan_check(root, base)
    assert any(r.get("not_started") for r in refused.runs), "the engine did not refuse a run at the base"
    assert _seen(refused) == _seen(normal)
    assert [f.message for f in refused.findings] == [f.message for f in normal.findings]
    assert not any("no file of the run's base commit" in f.message for f in refused.findings)
