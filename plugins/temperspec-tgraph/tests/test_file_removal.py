"""Task i166e: the workflow removes the file of each marked removal row after the session (file-removal spec,
FRM-B1 to FRM-B6): the script `remove_marked` of the `after` list of the code step and of a phase. The file builds
its own scratch repositories."""

from __future__ import annotations

import importlib
import json
import subprocess
import time
from pathlib import Path
from typing import Any

import pytest
from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts, run_check

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
removal = importlib.import_module("tgwf_temperspec.removal")
PLAN = "docs/plans/t.plan.md"
MARK = "✓ 2026-11-28"
FORBIDDEN = {"delete", "remove", "move", "rm", "mv", "git"}


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=cwd,
                          capture_output=True, text=True, check=True).stdout


def _plan(rows: list[tuple[str, str, str]], unit_marks: bool = True) -> str:
    out = ["---\ntask: t\ncomplexity: simple\nstatus: in-progress\nspecs: []\n---\n", "# Plan: t\n",
           "## 2. Phases\n\n### Phase 1: part\n\nGoal: g.\nWeight: light\n",
           "| Row | Kind | Req | File | Proves | Change | Completed |", "|---|---|---|---|---|---|---|"]
    out += [f"| {i} | remove | R1 | `{f}` | | Remove it | {m} |" for i, f, m in rows]
    return "\n".join(out) + "\n"


def _repo(tmp_path: Path, files: dict[str, str]) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    for rel, text in {"keep.txt": "k\n", **files}.items():
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text(text, encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "base")
    return repo


def _put_plan(repo: Path, rows: list[tuple[str, str, str]], unit: str = "plan") -> None:
    (repo / PLAN).parent.mkdir(parents=True, exist_ok=True)
    (repo / PLAN).write_text(_plan(rows), encoding="utf-8")


def _ctx(repo: Path, unit: str = "code", artifacts: dict[str, Any] | None = None) -> Any:
    return CheckContext(unit=unit, workdir=repo, request={"task_id": "t"},
                        artifacts=artifacts if artifacts is not None else {"plan": {"plan": PLAN}})


def _report(repo: Path) -> list[dict[str, Any]]:
    return removal.refused(repo)


def test_frm_ac1_no_session_tool_deletes_or_moves_a_file_and_the_removal_comes_before_the_commit() -> None:
    # FRM-AC1, AC 2
    for unit in (SPEC.units["code"].step, SPEC.units["phase"].step):
        tools = set(unit.tools)
        assert {"read", "search", "list", "edit", "write", "shell"} <= tools
        assert not tools & FORBIDDEN
        names = [s.name for s in unit.after]
        assert names.index("removal") < names.index("commit")


def test_frm_ac3_a_marked_row_removes_its_file_and_an_unmarked_row_keeps_it(tmp_path: Path) -> None:
    # FRM-AC3, AC 2
    repo = _repo(tmp_path, {"src/old.py": "x\n", "src/other.py": "y\n"})
    _put_plan(repo, [("1.1", "src/old.py", MARK), ("1.2", "src/other.py", "")])
    assert removal.remove_marked(_ctx(repo)) == {}
    assert not (repo / "src/old.py").exists()
    assert (repo / "src/other.py").exists()
    assert _report(repo) == []


def test_frm_ac3_a_plan_with_no_removal_row_removes_nothing(tmp_path: Path) -> None:
    # FRM-AC3, AC 2
    repo = _repo(tmp_path, {"src/old.py": "x\n"})
    (repo / PLAN).parent.mkdir(parents=True)
    (repo / PLAN).write_text(_plan([]).replace("| remove |", "| code |"), encoding="utf-8")
    removal.remove_marked(_ctx(repo))
    assert (repo / "src/old.py").exists()


def test_frm_ac3_the_expanded_plan_is_read_when_the_run_has_one(tmp_path: Path) -> None:
    # FRM-AC3, AC 2
    repo = _repo(tmp_path, {"src/old.py": "x\n"})
    _put_plan(repo, [("1.1", "src/old.py", MARK)])
    removal.remove_marked(_ctx(repo, artifacts={"plan": {"plan": "missing.md"}, "expand": {"phases": PLAN}}))
    assert not (repo / "src/old.py").exists()


def test_frm_ac5_the_commit_holds_the_session_file_the_marks_and_the_deletion(tmp_path: Path) -> None:
    # FRM-AC5, AC 2
    routing = importlib.import_module("tgwf_temperspec.routing")
    repo = _repo(tmp_path, {"src/old.py": "x\n"})
    (repo / "src/new.py").write_text("n\n", encoding="utf-8")
    _put_plan(repo, [("1.1", "src/old.py", MARK)])
    ctx = _ctx(repo)
    removal.remove_marked(ctx)
    routing.commit_step(ctx)
    assert _git(repo, "status", "--porcelain") == ""
    shown = _git(repo, "show", "--name-status", "--format=", "HEAD").split("\n")
    assert "D\tsrc/old.py" in shown and "A\tsrc/new.py" in shown and f"A\t{PLAN}" in shown
    assert int(_git(repo, "rev-list", "--count", "HEAD").strip()) == 2


def test_frm_ac6_a_file_already_gone_passes_and_records_no_refusal(tmp_path: Path) -> None:
    # FRM-AC6, AC 2
    repo = _repo(tmp_path, {"src/old.py": "x\n"})
    _put_plan(repo, [("1.1", "src/old.py", MARK)])
    removal.remove_marked(_ctx(repo))
    assert removal.remove_marked(_ctx(repo)) == {}
    assert not (repo / "src/old.py").exists() and _report(repo) == []


def test_frm_ac3_the_script_starts_no_command_and_no_session(tmp_path: Path) -> None:
    # FRM-AC3, AC 2
    repo = _repo(tmp_path, {"src/old.py": "x\n"})
    _put_plan(repo, [("1.1", "src/old.py", MARK)])
    ctx = _ctx(repo)

    def boom(*a: Any, **k: Any) -> Any:
        raise AssertionError("a command was started")

    ctx.run = boom
    removal.remove_marked(ctx)
    assert not (repo / "src/old.py").exists()


def test_frm_ac7_a_folder_is_refused_with_its_row_path_and_reason(tmp_path: Path) -> None:
    # FRM-AC7 (the script's part), AC 2
    repo = _repo(tmp_path, {"src/pkg/a.py": "x\n"})
    _put_plan(repo, [("1.1", "src/pkg", MARK)])
    assert removal.remove_marked(_ctx(repo)) == {}
    assert (repo / "src/pkg/a.py").exists()
    got = _report(repo)
    assert [(r["row"], r["path"]) for r in got] == [("1.1", "src/pkg")] and got[0]["reason"]
    assert json.loads((repo / ".tempergraph/removal/report.json").read_text())


def test_frm_ac7_a_path_outside_the_workspace_is_refused(tmp_path: Path) -> None:
    # FRM-AC7 (the script's part), AC 2
    repo = _repo(tmp_path, {})
    (tmp_path / "outside.txt").write_text("o\n", encoding="utf-8")
    _put_plan(repo, [("1.1", "../outside.txt", MARK)])
    removal.remove_marked(_ctx(repo))
    assert (tmp_path / "outside.txt").exists()
    got = _report(repo)
    assert [(r["row"], r["path"]) for r in got] == [("1.1", "../outside.txt")] and got[0]["reason"]


def test_frm_ac7_a_refusal_of_the_file_system_is_recorded_and_raises_nothing(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # FRM-AC7 (the script's part), AC 2
    repo = _repo(tmp_path, {"src/old.py": "x\n"})
    _put_plan(repo, [("1.1", "src/old.py", MARK)])

    def refuse(self: Path, *a: Any, **k: Any) -> None:
        raise PermissionError("Operation not permitted")

    monkeypatch.setattr(Path, "unlink", refuse)
    assert removal.remove_marked(_ctx(repo)) == {}
    assert (repo / "src/old.py").exists()
    got = _report(repo)
    assert [(r["row"], r["path"]) for r in got] == [("1.1", "src/old.py")]
    assert "Operation not permitted" in got[0]["reason"]


# -- FRM-B6, FRM-B7: the gates read a removal -----------------------------------------------------------------

DONE = ROOT / "evals" / "checks" / "code" / "must-pass" / "1-done"
CHANGED = ("tests/test_config.py", "src/tool/config.py", "README.md")


def _gate_ctx(tmp_path: Path, unit: str, rows: list[tuple[str, str, str]], changed: tuple[str, ...] = CHANGED,
              refused: list[dict[str, str]] | None = None, preview: bool = False) -> Any:
    """The fixture of a finished code step, with a phase 5 of removal rows added."""
    for f in sorted(p for p in DONE.rglob("*") if p.is_file()):
        (tmp_path / f.relative_to(DONE)).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / f.relative_to(DONE)).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")
    text = (tmp_path / "phases.md").read_text(encoding="utf-8")
    block = ("### Phase 5: Removal\n\nGoal: removal is in place.\nWeight: light\n\n"
             "| Row | Kind | Req | File | Proves | Change | Completed |\n|---|---|---|---|---|---|---|\n"
             + "".join(f"| {i} | remove | R1 | `{f}` | | Remove it | {m} |\n" for i, f, m in rows) + "\n")
    (tmp_path / "phases.md").write_text(text.replace("## 3. Verification", block + "## 3. Verification"),
                                        encoding="utf-8")
    if refused is not None:
        (tmp_path / ".tempergraph/removal").mkdir(parents=True)
        (tmp_path / ".tempergraph/removal/report.json").write_text(json.dumps({"refused": refused}), encoding="utf-8")
    artifacts = {"code": {"code_report": "code_report.md"}, "expand": {"phases": "phases.md"}}
    return CheckContext(unit=unit, workdir=tmp_path, request={}, artifacts=artifacts, item=None,
                        git=GitFacts(base="abc123", changed_paths=changed), values={"triage": {"route": "plan"}},
                        allow=SPEC.allow_commands, preview=preview,
                        out_dir=tmp_path.parent / f"{tmp_path.name}.out", deadline_at=time.monotonic() + 60)


def _findings(ctx: Any, criterion: str) -> list[Any]:
    res, _ = run_check(SPEC.units[ctx.unit].gate, ctx)
    return [f for f in res.findings if f.criterion == criterion]


@pytest.mark.parametrize(("unit", "criterion"), [("code", "ts-code-changed"), ("phase", "ts-phs-changed")])
def test_frm_ac7_a_refused_removal_is_an_environmental_finding_naming_the_path(
        tmp_path: Path, unit: str, criterion: str) -> None:
    # FRM-AC7 (the check side), AC 2, AC 3
    refused = [{"row": "5.1", "path": "src/pkg", "reason": "the path is a folder"}]
    ctx = _gate_ctx(tmp_path, unit, [("5.1", "src/pkg", MARK)], refused=refused)
    res, _ = run_check(SPEC.units[unit].gate, ctx)
    failing = [f for f in res.findings if f.criterion == criterion and f.status == "fail"]
    assert len(failing) == 1 and "src/pkg" in failing[0].message and "the path is a folder" in failing[0].message
    assert "row `5.1`" in failing[0].message and res.environmental is True


def test_frm_ac8_the_preview_fails_no_marked_removal_row_whose_file_is_still_there(tmp_path: Path) -> None:
    # FRM-AC8, AC 3
    (tmp_path / "src").mkdir()
    (tmp_path / "src/old.py").write_text("x\n", encoding="utf-8")
    rows = [("5.1", "src/old.py", MARK)]
    preview = _findings(_gate_ctx(tmp_path, "code", rows, preview=True), "ts-code-changed")
    assert [f for f in preview if f.status == "fail"] == []


def test_frm_ac8_the_gate_fails_a_marked_removal_row_whose_file_is_still_there(tmp_path: Path) -> None:
    # FRM-AC8, AC 3
    (tmp_path / "src").mkdir()
    (tmp_path / "src/old.py").write_text("x\n", encoding="utf-8")
    gate = _findings(_gate_ctx(tmp_path, "code", [("5.1", "src/old.py", MARK)]), "ts-code-changed")
    assert any(f.status == "fail" and "5.1" in f.message for f in gate)


def test_frm_ac8_the_gate_passes_a_removal_row_whose_file_is_gone_and_listed_as_changed(tmp_path: Path) -> None:
    # FRM-AC8, AC 3
    ctx = _gate_ctx(tmp_path, "code", [("5.1", "src/old.py", MARK)], changed=(*CHANGED, "src/old.py"))
    gate = _findings(ctx, "ts-code-changed")
    assert [f.status for f in gate] == ["pass"]


# -- FRM-B10: the script checks each row itself ----------------------------------------------------------------


def test_frm_ac11_a_file_under_a_folder_the_workflow_keeps_is_refused_and_left(tmp_path: Path) -> None:
    # FRM-AC11
    repo = _repo(tmp_path, {".claude/settings.json": "{}\n", "src/old.py": "x\n"})
    (repo / ".tempergraph").mkdir()
    (repo / ".tempergraph/state.json").write_text("{}\n", encoding="utf-8")
    kept = [".git/config", ".tempergraph/state.json", ".claude/settings.json", "./.git/HEAD", "src/../.git/description"]
    _put_plan(repo, [(f"1.{n}", path, MARK) for n, path in enumerate(kept, start=1)])
    assert removal.remove_marked(_ctx(repo)) == {}
    for path in kept:
        assert (repo / path).is_file(), path
    got = _report(repo)
    assert [r["path"] for r in got] == kept and all(r["reason"] for r in got)
    assert "`.git/`" in got[0]["reason"] and "`.tempergraph/`" in got[1]["reason"] and "`.claude/`" in got[2]["reason"]


def test_frm_ac11_a_file_no_commit_holds_is_refused_and_left(tmp_path: Path) -> None:
    # FRM-AC11
    repo = _repo(tmp_path, {})
    (repo / "notes.txt").write_text("mine\n", encoding="utf-8")
    _put_plan(repo, [("1.1", "notes.txt", MARK)])
    removal.remove_marked(_ctx(repo))
    assert (repo / "notes.txt").read_text(encoding="utf-8") == "mine\n"
    got = _report(repo)
    assert [(r["row"], r["path"]) for r in got] == [("1.1", "notes.txt")]
    assert "no file of the run's base commit" in got[0]["reason"]


def test_frm_ac11_a_file_the_run_added_after_its_base_commit_is_refused(tmp_path: Path) -> None:
    # FRM-AC11: the base commit is the one the engine recorded for the run
    repo = _repo(tmp_path, {"src/old.py": "x\n"})
    base = _git(repo, "rev-parse", "HEAD").strip()
    (repo / "src/later.py").write_text("l\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "later")
    _put_plan(repo, [("1.1", "src/later.py", MARK), ("1.2", "src/old.py", MARK)])
    ctx = _ctx(repo)
    ctx.git = GitFacts(base=base)
    removal.remove_marked(ctx)
    assert (repo / "src/later.py").is_file() and not (repo / "src/old.py").exists()
    assert [r["row"] for r in _report(repo)] == ["1.1"]


def test_frm_ac11_a_path_through_a_link_to_a_kept_folder_or_out_of_the_workspace_is_refused(tmp_path: Path) -> None:
    # FRM-AC11
    repo = _repo(tmp_path, {})
    (tmp_path / "far").mkdir()
    (tmp_path / "far/outside.txt").write_text("o\n", encoding="utf-8")
    (repo / "link").symlink_to(repo / ".git", target_is_directory=True)
    (repo / "away").symlink_to(tmp_path / "far", target_is_directory=True)
    _put_plan(repo, [("1.1", "link/config", MARK), ("1.2", "away/outside.txt", MARK)])
    removal.remove_marked(_ctx(repo))
    assert (repo / ".git/config").is_file() and (tmp_path / "far/outside.txt").is_file()
    assert [r["row"] for r in _report(repo)] == ["1.1", "1.2"]


def test_frm_ac11_a_path_written_with_a_leading_dot_folder_is_removed_when_the_base_holds_it(tmp_path: Path) -> None:
    # FRM-AC11
    repo = _repo(tmp_path, {"src/old.py": "x\n", "docs/old notes.md": "n\n"})
    _put_plan(repo, [("1.1", "./src/old.py", MARK), ("1.2", "docs/old notes.md", MARK)])
    removal.remove_marked(_ctx(repo))
    assert not (repo / "src/old.py").exists() and not (repo / "docs/old notes.md").exists()
    assert _report(repo) == []


def test_prw_ac4_a_removal_row_for_a_file_whose_name_holds_a_space_is_read_at_the_base(tmp_path: Path) -> None:
    # PRW-AC4: the path is one argument of the command, so the row is not refused for its space
    checks = importlib.import_module("tgwf_temperspec.checks")
    fmt = importlib.import_module("tgwf_temperspec.specfmt")
    repo = _repo(tmp_path, {"docs/old notes.md": "n\n"})
    base = _git(repo, "rev-parse", "HEAD").strip()
    plan = fmt.parse_plan(_plan([("1.1", "docs/old notes.md", ""), ("1.2", "docs/no such.md", "")]))
    ctx = CheckContext(unit="plan", workdir=repo, request={}, git=GitFacts(base=base), allow=SPEC.allow_commands,
                       out_dir=tmp_path / "out", deadline_at=time.monotonic() + 60)
    found = checks._removal_refusals(ctx, plan, "ts-plan-form")
    assert len(found) == 1 and "`1.2`" in found[0].message and "no file of the run's base commit" in found[0].message


# -- FRM-B11: a removed file counts as changed by its row ---------------------------------------------------------


def _moved(tmp_path: Path) -> tuple[Path, str]:
    """A repository whose base holds `src/old.py`, moved to `src/moved.py` with the same content after the base."""
    repo = _repo(tmp_path, {"src/old.py": "".join(f"line {n}\n" for n in range(20))})
    base = _git(repo, "rev-parse", "HEAD").strip()
    (repo / "src/moved.py").write_text((repo / "src/old.py").read_text(encoding="utf-8"), encoding="utf-8")
    (repo / "src/old.py").unlink()
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "moved")
    return repo, base


@pytest.mark.parametrize(("unit", "criterion"), [("code", "ts-code-changed"), ("phase", "ts-phs-changed")])
def test_frm_ac12_a_moved_files_removal_row_passes_though_the_changed_paths_name_the_new_path_only(
        tmp_path: Path, unit: str, criterion: str) -> None:
    # FRM-AC12
    from tempergraph.run.checks import git_facts

    repo, base = _moved(tmp_path)
    facts = git_facts(repo, base)
    assert facts is not None and "src/moved.py" in facts.changed_paths and "src/old.py" not in facts.changed_paths
    ctx = _gate_ctx(repo, unit, [("5.1", "src/old.py", MARK)], changed=(*CHANGED, *facts.changed_paths))
    ctx.git = GitFacts(base=base, changed_paths=(*CHANGED, *facts.changed_paths))
    failing = [f for f in _findings(ctx, criterion) if f.status == "fail"]
    assert failing == [], [f.message for f in failing]


def test_frm_ac12_an_absent_path_the_base_does_not_hold_fails_naming_the_row(tmp_path: Path) -> None:
    # FRM-AC12
    repo, base = _moved(tmp_path)
    ctx = _gate_ctx(repo, "code", [("5.1", "src/never.py", MARK)])
    ctx.git = GitFacts(base=base, changed_paths=CHANGED)
    assert any(f.status == "fail" and "5.1" in f.message for f in _findings(ctx, "ts-code-changed"))


def _said(*parts: str) -> str:
    return " ".join(ROOT.joinpath(*parts).read_text(encoding="utf-8").split()).lower()


def test_frm_ac9_prompts_and_rule_say_when_to_mark_a_removal_row() -> None:
    # FRM-AC9, AC 2
    for parts in (("prompts", "code.md"), ("prompts", "phase.md"), ("rules", "plan.rule.md")):
        assert "mark a removal row once no other row of the plan needs its file" in _said(*parts), parts
    for parts in (("prompts", "code.md"), ("prompts", "phase.md")):
        text = _said(*parts)
        assert "the session deletes and moves no file" in text, parts
        assert "the workflow removes the file of a marked removal row after the session ends" in text, parts


def test_frm_ac10_triage_rule_and_code_prompt_keep_a_removal_out_of_the_quick_lane() -> None:
    # FRM-AC10, AC 2
    for parts in (("prompts", "triage.md"), ("rules", "task-notes.rule.md")):
        assert ("a task whose change removes or moves a file takes the route `plan`" in _said(*parts)), parts
    code = _said("prompts", "code.md")
    assert ("a quick-lane change that needs a file removed or moved ends with "
            "`upstream triage: the task is larger than the quick lane`") in code


def test_frm_ac2_the_judges_say_the_change_of_a_removal_row_is_the_files_absence() -> None:
    # AC 2
    for name in ("code.md", "phase.md"):
        assert "the change of a removal row is the file's absence" in _said("judges", name), name


def test_outcome_json_mirrors_the_three_edited_criteria_with_a_new_revision() -> None:
    # AC 1, AC 2, AC 3, GCR-AC1
    import re

    outcome = json.loads((ROOT / "outcome.json").read_text(encoding="utf-8"))
    rows = {c["id"]: c for io in outcome["intermediate"].values() for c in io["criteria"]}
    for cid, spec in (("ts-plan-form", "plan.spec.md"), ("ts-exp-tests", "expand.spec.md")):
        text = (ROOT / "docs" / "specs" / spec).read_text(encoding="utf-8")
        found = re.search(rf"^- \[ \] {cid} (.+)$", text, re.MULTILINE)
        assert found is not None and rows[cid]["text"] == found.group(1), cid
    code = (ROOT / "docs" / "specs" / "code.spec.md").read_text(encoding="utf-8")
    assert "- [ ] ts-code-previewed " in code.split("## 7. Package facts")[1]  # ts-code-previewed
    assert "ts-code-previewed" not in rows
    assert ("a completed mark only on a row that kept its mark through a trip back (KMK-B1 to KMK-B4)"
            in rows["ts-plan-form"]["text"])
    entry = next(e for e in outcome["revisions"] if "issue 166" in e.get("note", ""))
    assert outcome["revision"] == outcome["revisions"][-1]["revision"] >= entry["revision"]
    assert all(cid in entry["note"] for cid in ("ts-plan-form", "ts-exp-tests", "ts-code-previewed"))
