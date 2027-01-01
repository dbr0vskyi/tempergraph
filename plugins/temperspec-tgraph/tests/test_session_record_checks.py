"""Task i72: the checks of the temperspec steps read the session record the engine gives them (SRC-B1 to SRC-B9).

A context here carries `ctx.session`, the calls the attempt's session made, as `{name, capability, target, ok}` dicts;
every other test of the package builds its context without one and still passes (SRC-B8).
"""

from __future__ import annotations

import importlib
import json
import re
import time
from pathlib import Path
from typing import Any

import pytest
from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts, run_check

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
checks = importlib.import_module("tgwf_temperspec.checks")
OWNER = {key: unit for unit in SPEC.order for key in (SPEC.units[unit].step.produces if SPEC.units[unit].step else {})}
RULES = ".claude/rules/temperspec"
FIXTURES = {
    "setup": "setup/must-pass/1-single", "triage": "triage/must-pass/1-gap",
    "discovery_short": "discovery_short/must-pass/1-settled", "discovery": "discovery/must-pass/2-new-spec",
    "plan": "plan/must-pass/1-complex", "expand": "expand/must-pass/1-expanded", "code": "code/must-pass/1-done"}
CRITERION = {"setup": "ts-set-ruleread", "triage": "ts-tri-ruleread", "discovery_short": "ts-dsh-ruleread",
             "discovery": "ts-dis-ruleread", "plan": "ts-plan-ruleread", "expand": "ts-exp-ruleread",
             "code": "ts-code-ruleread"}
UNITS = list(FIXTURES)
PROMPTS = ROOT / "prompts"


def _copy(src: Path, dst: Path) -> list[Path]:
    out = []
    for f in sorted(p for p in src.rglob("*") if p.is_file()):
        target = dst / f.relative_to(src)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(f.read_bytes())
        out.append(target)
    return out


def call(capability: str, target: str | None, ok: bool = True, name: str | None = None) -> dict[str, Any]:
    names = {"read": "Read", "search": "Grep", "edit": "Edit", "write": "Write", "shell": "Bash"}
    return {"name": name or names[capability], "capability": capability, "target": target, "ok": ok}


def reads(*names: str) -> list[dict[str, Any]]:
    return [call("read", f"{RULES}/{n}") for n in names]


def _rule_text(name: str) -> str:
    """The rule's own text, so its `paths` front matter is the one the CLI reads (SRC-B13)."""
    src = ROOT / "rules" / name
    return src.read_text(encoding="utf-8") if src.is_file() else "# rule\n"


def scoped(unit: str) -> list[str]:
    """The rule files the unit's prompt names that carry `paths`: a rule without one is attached to every session."""
    return [n for n in checks._rule_names(unit) if checks.rule_paths(_rule_text(n)) is not None]


def ctx_for(unit: str, work: Path, session: list[dict[str, Any]] | None, *, rules: bool | list[str] = True,
            preview: bool = False, fixture: Path | None = None,
            visit_session: Any = "same") -> CheckContext:
    """A context on the passing fixture of the unit's gate, with the rule files its prompt names in the workspace.
    `visit_session` defaults to the same calls as `session` (the calls of the whole visit, VSR-B1)."""
    if isinstance(visit_session, str):
        visit_session = session
    files = _copy(fixture or ROOT / "evals" / "checks" / FIXTURES[unit], work)
    artifacts: dict[str, dict[str, str]] = {}
    for f in files:
        if f.stem in OWNER:
            artifacts.setdefault(OWNER[f.stem], {})[f.stem] = f.relative_to(work).as_posix()
    held = checks._rule_names(unit) if rules is True else (rules or [])
    for name in held:
        (work / RULES).mkdir(parents=True, exist_ok=True)
        (work / RULES / name).write_text(_rule_text(name))
    ctx = CheckContext(unit=unit, workdir=work, request={}, artifacts=artifacts,
                       values={"triage": {"route": "plan"}} if unit == "code" else {}, git=GitFacts(),
                       allow=SPEC.allow_commands, out_dir=work.parent / f"{work.name}.out",
                       deadline_at=time.monotonic() + 60, preview=preview,
                       session=None if session is None else tuple(session),
                       visit_session=None if visit_session is None else tuple(visit_session))
    return ctx


def run(unit: str, ctx: CheckContext) -> tuple[Any, list[Any]]:
    res, _ = run_check(SPEC.units[unit].gate, ctx)
    return res, [f for f in res.findings if f.criterion == CRITERION[unit]]


def fails(found: list[Any]) -> list[str]:
    return [f.place.rsplit("/", 1)[-1] for f in found if f.status == "fail"]


# -- the rule file a prompt names is opened (SRC-B1, SRC-AC1 to SRC-AC3) ------------------------------------------


@pytest.mark.parametrize("unit", UNITS)
def test_a_record_that_opens_every_held_rule_file_gives_no_failure(unit: str, tmp_path: Path) -> None:
    # AC 1, SRC-AC1 (SRC-B1)
    names = checks._rule_names(unit)
    assert names
    _, found = run(unit, ctx_for(unit, tmp_path, reads(*names)))
    assert [f.status for f in found] == ["pass"]


@pytest.mark.parametrize("unit", UNITS)
def test_a_rule_file_the_record_never_opens_fails_the_check_naming_it(unit: str, tmp_path: Path) -> None:
    # AC 1, SRC-AC1 (SRC-B1)
    names = checks._rule_names(unit)
    for i, missing in enumerate(scoped(unit)):
        res, found = run(unit, ctx_for(unit, tmp_path / str(i), reads(*[n for n in names if n != missing])))
        assert fails(found) == [missing] and res.result == "FAIL"
        assert missing in found[0].message and found[0].fix


def test_the_triage_case_a_searched_rule_file_is_not_opened(tmp_path: Path) -> None:  # AC 1, SRC-AC1 (SRC-B1)
    session = [*reads("documents.rule.md"), call("search", f"{RULES}/task-notes.rule.md")]
    _, found = run("triage", ctx_for("triage", tmp_path, session))
    assert fails(found) == ["task-notes.rule.md"]


def test_a_search_a_failed_read_a_path_form_and_a_missing_rule_file(tmp_path: Path) -> None:
    # AC 1, SRC-AC2 (SRC-B1)
    session = [call("search", f"{RULES}/plan.rule.md"), call("read", f"{RULES}/plan.rule.md", ok=False),
               *reads("documents.rule.md")]
    _, found = run("plan", ctx_for("plan", tmp_path / "a", session))
    assert fails(found) == ["plan.rule.md"]
    session = [call("read", "plugins/x/rules/spec.rule.md"), *reads("extraction.rule.md", "decision.rule.md", "research.rule.md",
                                                                     "task-notes.rule.md", "documents.rule.md")]
    _, found = run("discovery", ctx_for("discovery", tmp_path / "b", session))
    assert [f.status for f in found] == ["pass"]  # the last segment of the target is the file's name
    # the prompt names two files and the repository holds one: only the held one is asked for
    _, found = run("triage", ctx_for("triage", tmp_path / "c", [call("read", "src/x.py")],
                                     rules=["task-notes.rule.md"]))
    assert fails(found) == ["task-notes.rule.md"]


def test_a_visit_list_with_no_opening_of_a_scoped_rule_file_fails_naming_it(tmp_path: Path) -> None:
    # AC 1, SRC-AC3 (SRC-B1)
    first_attempt = reads(*checks._rule_names("plan"))  # opened them all; never handed to the check
    retry = [call("read", "src/x.py"), call("edit", "plan.md")]
    assert first_attempt
    _, found = run("plan", ctx_for("plan", tmp_path, retry))
    assert fails(found) == scoped("plan")


@pytest.mark.parametrize("unit", UNITS)
def test_a_retry_that_opens_nothing_passes_when_the_first_attempt_opened_every_rule_file(unit: str,
                                                                                         tmp_path: Path) -> None:
    # AC 1, SRC-AC3 (SRC-B1)
    first = reads(*checks._rule_names(unit))
    retry = [call("read", "src/x.py"), call("edit", "plan.md")]
    _, found = run(unit, ctx_for(unit, tmp_path, retry, visit_session=[*first, *retry]))
    assert [f.status for f in found] == ["pass"]


@pytest.mark.parametrize("unit", UNITS)
def test_a_rule_file_no_session_of_the_visit_opened_fails_naming_it(unit: str, tmp_path: Path) -> None:
    # AC 1, SRC-AC3 (SRC-B1)
    names = checks._rule_names(unit)
    for i, missing in enumerate(scoped(unit)):
        first = reads(*[n for n in names if n != missing])
        retry = [call("read", "src/x.py")]
        _, found = run(unit, ctx_for(unit, tmp_path / str(i), retry, visit_session=[*first, *retry]))
        assert fails(found) == [missing] and found[0].fix


def test_a_failed_read_in_the_first_attempt_counts_as_no_opening(tmp_path: Path) -> None:
    # AC 1, SRC-AC3 (SRC-B1)
    first = [call("read", f"{RULES}/plan.rule.md", ok=False), *reads("documents.rule.md")]
    retry = [call("read", "src/x.py")]
    _, found = run("plan", ctx_for("plan", tmp_path, retry, visit_session=[*first, *retry]))
    assert fails(found) == ["plan.rule.md"]


@pytest.mark.parametrize("unit", UNITS)
def test_a_visit_list_with_no_record_or_a_call_with_no_target_is_not_applicable(unit: str, tmp_path: Path) -> None:
    # AC 2, SRC-AC11 (SRC-B8)
    own = reads(*checks._rule_names(unit))
    cases = [None, [*own, call("read", None)], [*own, call("edit", None)]]
    for i, visit in enumerate(cases):
        _, found = run(unit, ctx_for(unit, tmp_path / str(i), own, visit_session=visit))
        assert [f.status for f in found] == ["n_a"] and "no session record to read" in found[0].message


@pytest.mark.parametrize("unit", UNITS)
def test_without_rule_files_in_the_repository_the_criterion_is_not_applicable(unit: str, tmp_path: Path) -> None:
    # AC 1, SRC-AC5 (SRC-B3)
    res, found = run(unit, ctx_for(unit, tmp_path, [call("read", "src/x.py")], rules=False))
    assert [f.status for f in found] == ["n_a"] and "rule files are not in the repository" in found[0].message
    assert res.result != "FAIL" or not fails(found)


@pytest.mark.parametrize("unit", UNITS)
def test_the_prompts_tell_the_session_to_open_each_rule_file_with_the_read_tool(unit: str) -> None:
    # AC 1, AC 2, SRC-AC4, SRC-AC13 (SRC-B2, SRC-B10)
    text = " ".join((PROMPTS / f"{unit}.md").read_text(encoding="utf-8").split()).lower()
    assert "open each rule file named here that this repository holds with the read tool" in text
    assert "whole machine" not in text and "already in your instructions" not in text  # the rule files are in the repository
    assert "outside this working directory" not in text
    assert "a search of a rule file is not opening it" in text
    if unit == "discovery_short":
        assert "the rule files do not count in that limit of 10 files" in text
        assert "read at most 10 files" in text  # the phrase ts-dsh-limit reads


# -- no record, no verdict (SRC-B8, SRC-AC11) -----------------------------------------------------------------------


@pytest.mark.parametrize("unit", UNITS)
def test_with_no_session_record_the_rule_file_criterion_is_not_applicable(unit: str, tmp_path: Path) -> None:
    # AC 5, SRC-AC11 (SRC-B8)
    cases = {"stand-in": (None, False), "preview": (None, True),
             "tool inputs off": ([call("read", None), call("edit", None)], False)}
    for i, (session, preview) in enumerate(cases.values()):
        _, found = run(unit, ctx_for(unit, tmp_path / str(i), session, preview=preview))
        assert [f.status for f in found] == ["n_a"] and "no session record to read" in found[0].message


# -- a rule the CLI attaches by its `paths` counts as opened (SRC-B13, SRC-AC17) --------------------------------------


def test_src_ac17_a_rule_attached_by_path_before_the_write_passes(tmp_path: Path) -> None:  # SRC-AC17 (SRC-B13)
    # documents.rule.md has no `paths` and is attached from the start; plan.rule.md arrives with the read of a plan
    session = [call("read", "docs/plans/old.plan.md"), call("write", "docs/plans/new.plan.md")]
    res, found = run("plan", ctx_for("plan", tmp_path / "a", session, rules=["documents.rule.md", "plan.rule.md"]))
    assert [f.status for f in found] == ["pass"]
    assert found[0].place.endswith("attached by path: plan.rule.md, documents.rule.md")


def test_src_ac17_a_write_before_the_rule_arrived_fails(tmp_path: Path) -> None:  # SRC-AC17 (SRC-B13)
    # the first write of a new plan is the call that attaches the rule: the file was written without it
    session = [call("write", "docs/plans/new.plan.md"), call("read", "docs/plans/new.plan.md")]
    _, found = run("plan", ctx_for("plan", tmp_path, session, rules=["documents.rule.md", "plan.rule.md"]))
    assert fails(found) == ["plan.rule.md"] and "before `plan.rule.md` had arrived" in found[0].message
    # a failed read of a governed file attaches nothing
    session = [call("read", "docs/plans/gone.plan.md", ok=False), call("write", "docs/plans/new.plan.md")]
    _, found = run("plan", ctx_for("plan", tmp_path / "b", session, rules=["plan.rule.md"]))
    assert fails(found) == ["plan.rule.md"]


def test_src_ac18_attachment_is_judged_on_the_attempts_own_session(tmp_path: Path) -> None:
    # SRC-AC18 (SRC-B13)
    rules = ["documents.rule.md", "plan.rule.md"]
    first = [call("read", "docs/plans/old.plan.md"), *reads("documents.rule.md")]
    # the retry's own session reads a governed file before it writes: attached by path
    own = [call("read", "docs/plans/old.plan.md"), call("write", "docs/plans/new.plan.md")]
    _, found = run("plan", ctx_for("plan", tmp_path / "a", own, rules=rules, visit_session=[*first, *own]))
    assert [f.status for f in found] == ["pass"] and "attached by path: plan.rule.md" in found[0].place
    # only an earlier session attached it: the retry's own session neither read nor attached nor opened it
    own = [call("read", "src/x.py"), call("edit", "plan.md")]
    _, found = run("plan", ctx_for("plan", tmp_path / "b", own, rules=rules, visit_session=[*first, *own]))
    assert fails(found) == ["plan.rule.md"]
    # a first attempt that wrote before the rule arrived does not fail a retry that opens the rule
    first = [call("write", "docs/plans/new.plan.md"), *reads("documents.rule.md")]
    own = [*reads("plan.rule.md")]
    _, found = run("plan", ctx_for("plan", tmp_path / "c", own, rules=rules, visit_session=[*first, *own]))
    assert [f.status for f in found] == ["pass"]


def test_src_ac17_rule_paths_reads_the_front_matter() -> None:  # SRC-AC17 (SRC-B13)
    assert checks.rule_paths(_rule_text("task-notes.rule.md")) == ["**/*.triage.md", "**/*.handoff.md",
                                                                    "**/*.report.md", "**/*.setup.md"]
    assert checks.rule_paths(_rule_text("documents.rule.md")) is None
    assert checks.rule_paths("---\nname: x\n---\nbody\n") is None


# -- a finding quotes no call of the session (SRC-B9, SRC-AC12) -----------------------------------------------------


@pytest.mark.parametrize("unit", ["plan", "code"])
def test_a_finding_and_the_evidence_quote_no_call_of_the_session(unit: str, tmp_path: Path) -> None:
    # AC 1, SRC-AC12 (SRC-B9)
    session = [call("shell", "echo zanzibar"), call("read", "zanzibar/notes.md"), call("search", "zanzibar")]
    res, found = run(unit, ctx_for(unit, tmp_path, session))
    assert fails(found) == scoped(unit)
    blob = json.dumps([[f.criterion, f.place, f.message, f.fix] for f in res.findings]) + res.evidence
    assert "zanzibar" not in blob


# -- the expand step opens each file a row names (SRC-B4, SRC-B5, SRC-B14, SRC-B15; SRC-AC6, SRC-AC7, SRC-AC19,
# -- SRC-AC20) ----------------------------------------------------------------------------------------------------


def _expand_prompt() -> str:
    return " ".join((PROMPTS / "expand.md").read_text(encoding="utf-8").split()).lower()


def test_the_expand_prompt_tells_the_session_to_open_each_file_a_row_names() -> None:  # AC 1, AC 2, SRC-AC6 (SRC-B4)
    text = _expand_prompt()
    assert "open, with the read tool, each existing file that a task row you write names, before you write that row" in text
    assert "each existing file named by a task row you leave as it is, when that row's completed cell is empty" in text
    assert "whether or not the reason of your visit names a row" in text
    step_2 = text[text.index("2. for each phase"):text.index("3. write the phase's task table")]
    assert "completed mark" not in step_2  # no file of a row left with a completed mark is asked for


def test_the_expand_prompt_says_what_counts_as_opening_a_file() -> None:  # AC 2, SRC-AC19 (SRC-B14)
    text = _expand_prompt()
    assert "a read of part of a file counts as opening it, in any session of this visit" in text
    assert "a search of a file never does" in text
    assert text.count("a search of a file never does") == 1


def test_the_expand_prompt_tells_the_session_to_read_the_lines_a_row_needs() -> None:  # AC 2, SRC-AC20 (SRC-B15)
    text = _expand_prompt()
    assert "find the lines a task row needs with a search and read those lines with the read tool" in text
    assert "a file read whole for one row can leave no room in the session for the files of the rows after it" in text
    # the sentences the prompt keeps stay in it once (KMK-B10 and the rule-file sentence)
    for kept in ("a search of a rule file is not opening it",
                 "keep the completed mark of each row you leave exactly as it was",
                 "empty the completed cell of each row you change or add",
                 "when the reason of your visit names a row, change only that row",
                 "leave every other row with its mark as it was",
                 "empty the completed cell of the row you change"):
        assert text.count(kept) == 1, kept


def _expand(work: Path, session: list[dict[str, Any]] | None, files: tuple[str, ...] = (),
            visit_session: Any = "same", plan_edit: Any = None) -> tuple[Any, list[Any]]:
    ctx = ctx_for("expand", work, session, visit_session=visit_session)
    for rel in files:
        (work / rel).parent.mkdir(parents=True, exist_ok=True)
        (work / rel).write_text("x\n")
    if plan_edit is not None:
        plan_edit(work / "phases.md")
    res, _ = run_check(SPEC.units["expand"].gate, ctx)
    return res, [f for f in res.findings if f.criterion == "ts-exp-opened"]


ROW_PATH = re.compile(r"(\d+\.\d+)\D+?`([^`]+)`")


def _unread(found: list[Any]) -> list[tuple[str, str]]:
    """The rows and paths of the one failing finding of `ts-exp-opened`."""
    fails_ = [f for f in found if f.status == "fail"]
    assert len(fails_) <= 1, "one finding for all unopened rows"
    return sorted(ROW_PATH.findall(fails_[0].message)) if fails_ else []


def test_a_row_that_names_an_existing_file_the_session_never_opened_fails_naming_row_and_path(tmp_path: Path) -> None:
    # AC 3, AC 9, SRC-AC7 (SRC-B5)
    rules = reads("plan.rule.md")
    searched = [*rules, call("search", "src/tool/config.py")]
    res, found = _expand(tmp_path / "a", searched, ("src/tool/config.py", "README.md"))
    assert res.result == "FAIL"
    # rows 1.2, 2.2 and 3.2 name the one unread file: each is named; the docs row names an unread README.md; the
    # test file does not exist, so no row names a failure for it
    assert _unread(found) == [("1.2", "src/tool/config.py"), ("2.2", "src/tool/config.py"),
                              ("3.2", "src/tool/config.py"), ("4.1", "README.md")]
    assert found[0].fix
    opened = [*rules, call("read", "src/tool/config.py"), call("read", "./README.md")]
    _, found = _expand(tmp_path / "b", opened, ("src/tool/config.py", "README.md"))
    assert [f.status for f in found] == ["pass"]
    errored = [*rules, call("read", "src/tool/config.py"), call("read", "README.md", ok=False)]
    _, found = _expand(tmp_path / "c", errored, ("src/tool/config.py", "tests/test_config.py", "README.md"))
    assert _unread(found) == [("1.1", "tests/test_config.py"), ("2.1", "tests/test_config.py"),
                              ("3.1", "tests/test_config.py"), ("4.1", "README.md")]  # an error is no opening


def test_the_expand_check_counts_a_read_of_any_part_in_any_session_and_never_a_search(tmp_path: Path) -> None:
    # AC 3, SRC-AC7, SRC-AC14 (SRC-B5)
    files = ("src/tool/config.py", "README.md")
    first = [*reads("plan.rule.md"), call("read", "src/tool/config.py")]  # the record keeps the path alone
    searched = [call("search", "README.md")]
    res, found = _expand(tmp_path / "a", searched, files, visit_session=[*first, *searched])
    assert res.result == "FAIL" and [f.status for f in found] == ["fail"]
    assert _unread(found) == [("4.1", "README.md")]
    assert "src/tool/config.py" not in found[0].message
    retry = [call("read", "README.md")]
    _, found = _expand(tmp_path / "b", retry, files, visit_session=[*first, *retry])
    assert [f.status for f in found] == ["pass"]
    assert "ts-exp-opened" in {f.criterion for f in res.findings}  # the criterion is still in the expand gate


def test_the_session_record_checks_spec_defines_the_expand_prompt_rule_within_its_budget() -> None:
    # AC 4, SRC-AC6, SRC-AC19, SRC-AC20
    path = ROOT / "docs" / "specs" / "session-record-checks.spec.md"
    text = path.read_text(encoding="utf-8")
    for behaviour in ("SRC-B4", "SRC-B14", "SRC-B15"):
        assert len(re.findall(rf"^### {behaviour} ", text, re.M)) == 1, behaviour
    for criterion, behaviour in (("SRC-AC6", "SRC-B4"), ("SRC-AC19", "SRC-B14"), ("SRC-AC20", "SRC-B15")):
        assert re.search(rf"^- {criterion} \({behaviour}\):", text, re.M), criterion
    assert len(text.splitlines()) <= 400 and len(text.encode("utf-8")) <= 30_720


def test_with_no_record_the_opened_criterion_is_not_applicable_and_quotes_no_call(tmp_path: Path) -> None:
    # AC 7, SRC-AC11, SRC-AC12
    for i, session in enumerate([None, [call("read", None)]]):
        _, found = _expand(tmp_path / str(i), session, ("src/tool/config.py",))
        assert [f.status for f in found] == ["n_a"] and "no session record to read" in found[0].message
    # the record of the visit is the one read: none, or a call with no target, makes the criterion not applicable
    held = [*reads("plan.rule.md"), call("read", "src/tool/config.py")]
    for i, visit in enumerate([None, [*held, call("edit", None)]]):
        _, found = _expand(tmp_path / f"v{i}", held, ("src/tool/config.py",), visit_session=visit)
        assert [f.status for f in found] == ["n_a"] and "no session record to read" in found[0].message
    # the last session alone with no record or no target does not decide when the visit's record is whole
    for i, last in enumerate([None, [call("read", None)]]):
        _, found = _expand(tmp_path / f"l{i}", last, ("src/tool/config.py",), visit_session=held)
        assert [f.status for f in found] == ["pass"]
    session = [*reads("plan.rule.md"), call("shell", "echo zanzibar"), call("search", "zanzibar")]
    res, found = _expand(tmp_path / "z", session, ("src/tool/config.py",))
    assert any(f.status == "fail" for f in found)
    blob = json.dumps([[f.criterion, f.place, f.message, f.fix] for f in res.findings]) + res.evidence
    assert "zanzibar" not in blob


def test_a_retry_that_opens_only_the_file_the_first_session_missed_passes(tmp_path: Path) -> None:
    # AC 10, SRC-AC14 (SRC-B5)
    files = ("src/tool/config.py", "README.md")
    first = [*reads("plan.rule.md"), call("read", "src/tool/config.py")]
    retry = [call("read", "README.md")]
    _, found = _expand(tmp_path / "a", retry, files, visit_session=[*first, *retry])
    assert [f.status for f in found] == ["pass"]
    _, found = _expand(tmp_path / "b", retry, files, visit_session=first)
    assert _unread(found) == [("4.1", "README.md")]


def test_one_finding_names_every_unopened_row_and_the_evidence_lists_them_in_full(tmp_path: Path) -> None:
    # AC 9, SRC-AC15 (SRC-B11)
    files = ("src/tool/config.py", "README.md", "tests/test_config.py")
    res, found = _expand(tmp_path / "a", reads("plan.rule.md"), files)
    assert [f.status for f in found] == ["fail"]
    assert _unread(found) == [("1.1", "tests/test_config.py"), ("1.2", "src/tool/config.py"),
                              ("2.1", "tests/test_config.py"), ("2.2", "src/tool/config.py"),
                              ("3.1", "tests/test_config.py"), ("3.2", "src/tool/config.py"),
                              ("4.1", "README.md")][:len(_unread(found))]
    for row, path in [("1.1", "tests/test_config.py"), ("1.2", "src/tool/config.py"), ("4.1", "README.md")]:
        assert f"{row}: {path}" in res.evidence
    # a plan with many unopened rows: the message is clipped, the evidence is not
    def many(plan: Path) -> None:
        text = plan.read_text()
        extra = "".join(f"| 9.{i} | docs | R1 | `docs/long/dir/name{i:03d}.md` | | change | |\n" for i in range(40))
        anchor = "| 4.1 | docs | R1 | `README.md` | | Describe the missing-file message | |\n"
        assert anchor in text
        plan.write_text(text.replace(anchor, anchor + extra, 1))
    big = [f"docs/long/dir/name{i:03d}.md" for i in range(40)]
    res, found = _expand(tmp_path / "b", reads("plan.rule.md"), tuple(big), plan_edit=many)
    assert [f.status for f in found] == ["fail"]
    for i, path in enumerate(big):
        assert f"9.{i}: {path}" in res.evidence


def test_a_row_whose_mark_is_kept_asks_for_no_opening(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # AC 8, SRC-AC16 (SRC-B12)
    def kept(ctx: Any, plan: Any, path: str) -> dict[str, str]:
        return {"1.2": "", "2.2": "the row differs from the row in its marking commit", "3.2": "no commit"}

    monkeypatch.setattr(checks, "_kept_marks", kept)
    _, found = _expand(tmp_path / "a", reads("plan.rule.md"), ("src/tool/config.py",))
    named = _unread(found)
    assert ("1.2", "src/tool/config.py") not in named  # kept: no new opening
    assert ("2.2", "src/tool/config.py") in named  # rewritten and its mark emptied or unbacked
    assert ("3.2", "src/tool/config.py") in named  # a mark the history does not back


# -- the code step writes a phase's tests before its source (SRC-B6, SRC-B7; SRC-AC8 to SRC-AC10) ----------------------


def _code(work: Path, session: list[dict[str, Any]] | None, edit: dict[str, str] | None = None,
          preview: bool = False, visit_session: Any = "same") -> tuple[Any, list[Any]]:
    ctx = ctx_for("code", work, session, preview=preview, visit_session=visit_session)
    plan = work / "phases.md"
    text = plan.read_text()
    for old, new in (edit or {}).items():
        assert old in text, old
        text = text.replace(old, new)
    plan.write_text(text)
    res, _ = run_check(SPEC.units["code"].gate, ctx)
    return res, [f for f in res.findings if f.criterion == "ts-code-order"]


RULES_READ = reads(*checks._rule_names("code"))
OWN_FILES = {"| 2.1 | test | R1 | `tests/test_config.py`": "| 2.1 | test | R1 | `tests/test_b.py`",
             "| 2.2 | code | R1 | `src/tool/config.py`": "| 2.2 | code | R1 | `src/b.py`"}
OWN_FILES_TEST_KEY = "| 2.1 | test | R1 | `tests/test_config.py`"
TEST_1, CODE_1 = "tests/test_config.py", "src/tool/config.py"


def test_a_phase_whose_source_is_changed_before_its_test_is_written_fails_naming_the_phase(tmp_path: Path) -> None:
    # AC 4, SRC-AC8 (SRC-B6)
    good = [*RULES_READ, call("write", TEST_1), call("edit", CODE_1), call("write", "tests/test_b.py"),
            call("edit", "src/b.py")]
    _, found = _code(tmp_path / "a", good, OWN_FILES)
    assert [f.status for f in found] == ["pass"]
    bad = [*RULES_READ, call("write", TEST_1), call("edit", CODE_1), call("edit", "src/b.py"),
           call("write", "tests/test_b.py")]
    res, found = _code(tmp_path / "b", bad, OWN_FILES)
    assert [(f.status, f.place) for f in found] == [("fail", "phase 2")] and res.result == "FAIL"
    # AC 5: the finding names the first source file changed before the test file
    assert "src/b.py" in found[0].message or "src/b.py" in found[0].fix
    assert "phase 2" in found[0].message


def test_the_order_finding_names_the_first_of_two_source_files_changed_before_the_test(tmp_path: Path) -> None:
    # AC 5, SRC-AC8 (SRC-B6 scenario 3): a phase whose code rows name `src/b.py` and `src/c.py`
    row = "| {} | code | R1 | `{}` | | The phase's change | ✓ 2026-11-21 |"
    two_sources = {OWN_FILES_TEST_KEY: OWN_FILES[OWN_FILES_TEST_KEY],
                   row.format("2.2", CODE_1): row.format("2.2", "src/b.py") + "\n" + row.format("2.3", "src/c.py")}

    def named(order: list[str], work: str) -> tuple[str, str]:
        session = [*RULES_READ, *(call("edit", path) for path in order), call("write", "tests/test_b.py")]
        res, found = _code(tmp_path / work, session, two_sources)
        assert [(f.status, f.place) for f in found] == [("fail", "phase 2")] and res.result == "FAIL"
        return found[0].message, found[0].fix

    # the later-named file first, then the other, then the test: the first one changed is named, and only it
    message, fix = named(["src/c.py", "src/b.py"], "a")
    assert "src/c.py" in message and "src/c.py" in fix
    assert "src/b.py" not in message and "src/b.py" not in fix
    # the reverse order names the other file, so naming the last or a fixed file of the phase fails one case
    message, fix = named(["src/b.py", "src/c.py"], "b")
    assert "src/b.py" in message and "src/b.py" in fix
    assert "src/c.py" not in message and "src/c.py" not in fix


def test_a_retry_attempt_that_edits_the_test_before_the_source_passes(tmp_path: Path) -> None:
    # SRC-AC21, AC 2 (SRC-B16, SRC-B6): an earlier attempt of the visit wrote the phase's test file
    earlier = [*RULES_READ, call("write", "tests/test_b.py"), call("edit", "src/b.py")]
    good = [*RULES_READ, call("edit", "tests/test_b.py"), call("edit", "src/b.py")]
    _, found = _code(tmp_path / "a", good, OWN_FILES, visit_session=[*earlier, *good])
    assert [f.status for f in found] == ["pass"]
    bad = [*RULES_READ, call("edit", "src/b.py"), call("edit", "tests/test_b.py")]
    _, found = _code(tmp_path / "b", bad, OWN_FILES, visit_session=[*earlier, *bad])
    assert [(f.status, f.place) for f in found] == [("fail", "phase 2")]
    assert "src/b.py" in found[0].message or "src/b.py" in found[0].fix


def test_what_counts_for_a_phase_and_what_does_not(tmp_path: Path) -> None:  # AC 4, SRC-AC9 (SRC-B6)
    # a file counts for the first phase that names it: phase 3 shares phase 1's files, so its writes after phase 1's
    # source are no failure, and a phase whose test file is never written is not measured
    shared = [*RULES_READ, call("write", TEST_1), call("edit", CODE_1), call("write", TEST_1), call("edit", CODE_1)]
    _, found = _code(tmp_path / "a", shared)
    assert [f.status for f in found] == ["pass"]
    _, found = _code(tmp_path / "b", [*RULES_READ, call("edit", "src/b.py")], OWN_FILES)
    assert [f.status for f in found] == ["pass"]
    # a `docs` row's or a `chore` row's file counts for no phase
    for kind, work in (("docs", "c"), ("chore", "d")):
        session = [*RULES_READ, call("edit", "README.md"), call("write", TEST_1), call("edit", CODE_1)]
        _, found = _code(tmp_path / work, session, {"| 4.1 | docs |": f"| 4.1 | {kind} |"})
        assert [f.status for f in found] == ["pass"], kind
    # a call that ended with an error is not a change
    session = [*RULES_READ, call("edit", CODE_1, ok=False), call("write", TEST_1), call("edit", CODE_1)]
    _, found = _code(tmp_path / "e", session)
    assert [f.status for f in found] == ["pass"]
    # and the same record with the first edit succeeding is the failure
    session = [*RULES_READ, call("edit", CODE_1), call("write", TEST_1), call("edit", CODE_1)]
    _, found = _code(tmp_path / "f", session)
    assert [(f.status, f.place) for f in found] == [("fail", "phase 1")]


def test_a_read_first_is_no_failure_and_an_edit_restored_later_still_fails(tmp_path: Path) -> None:
    # AC 4, SRC-AC8, SRC-AC9 (SRC-B6): reads and searches of the source may come first; a restored edit still counts
    seen = [*RULES_READ, call("read", "src/b.py"), call("search", "src/b.py"), call("write", "tests/test_b.py"),
            call("edit", "src/b.py")]
    _, found = _code(tmp_path / "a", seen, OWN_FILES)
    assert [f.status for f in found] == ["pass"]
    undone = [*RULES_READ, call("write", TEST_1), call("edit", CODE_1), call("edit", "src/b.py"),
              call("edit", "src/b.py"), call("write", "tests/test_b.py")]
    _, found = _code(tmp_path / "b", undone, OWN_FILES)
    assert [(f.status, f.place) for f in found] == [("fail", "phase 2")]


def test_the_quick_lane_has_no_phases(tmp_path: Path) -> None:  # AC 4, SRC-AC10 (SRC-B7)
    _copy(ROOT / "evals" / "checks" / "code" / "must-pass" / "3-quick", tmp_path)
    artifacts = {"triage": {"triage_note": "triage_note.md"}, "code": {"code_report": "code_report.md"}}
    session = [call("edit", "src/tool/config.py"), call("write", "tests/test_config.py")]
    ctx = CheckContext(unit="code", workdir=tmp_path, request={}, artifacts=artifacts,
                       values={"triage": {"route": "quick", "gaps": "none"}}, allow=SPEC.allow_commands,
                       git=GitFacts(changed_paths=("src/tool/config.py", "tests/test_config.py")),
                       out_dir=tmp_path.parent / f"{tmp_path.name}.out", deadline_at=time.monotonic() + 60,
                       session=tuple(session))
    res, _ = run_check(SPEC.units["code"].gate, ctx)
    found = [f for f in res.findings if f.criterion == "ts-code-order"]
    assert [f.status for f in found] == ["n_a"] and "quick lane has no phases" in found[0].message


def test_the_code_gate_with_no_record_is_not_applicable_and_quotes_no_call(tmp_path: Path) -> None:
    # AC 5, SRC-AC11, SRC-AC12
    cases = {"none": (None, False), "preview": (None, True), "null target": ([call("write", None)], False)}
    for i, (session, preview) in enumerate(cases.values()):
        res, order = _code(tmp_path / str(i), session, preview=preview)
        ruleread = [f for f in res.findings if f.criterion == "ts-code-ruleread"]
        for found in (order, ruleread):
            assert [f.status for f in found] == ["n_a"] and "no session record to read" in found[0].message
    session = [call("shell", "echo zanzibar"), call("edit", CODE_1), call("write", TEST_1)]
    res, order = _code(tmp_path / "z", session)
    assert [f.status for f in order] == ["fail"]
    blob = json.dumps([[f.criterion, f.place, f.message, f.fix] for f in res.findings]) + res.evidence
    assert "zanzibar" not in blob
