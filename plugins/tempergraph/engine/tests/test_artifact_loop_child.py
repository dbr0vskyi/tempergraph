"""The artifact review in the loop child (ALN-B1, ALN-B2, ALN-B13 to ALN-B19; ALN-AC1, AC7 to AC11)."""

from __future__ import annotations

import contextlib
import dataclasses
import json
import shutil
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from tempergraph.contracts import SessionResult
from tempergraph.executors.standins import answer, standin
from tempergraph.improve import causes, child, record, review
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.record import findings_path, read_findings, write_findings
from tempergraph.store.layout import run_dir

from .fixtures.workflows import two_step
from .test_run import registry
from .test_session_review import fixture_run

SRC = Path(__file__).resolve().parents[1] / "src" / "tempergraph"
CANARY = "ZEBRA-4412"
NOTEWORD = "NOTEWORD-91"
SESSION = '```json\n{"observations": [], "conformance": [], "none_found": true}\n```'


def _g(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-c", "user.email=t@t.invalid", "-c", "user.name=t", "-c", "commit.gpgsign=false", *args],
        cwd=repo, capture_output=True, text=True, check=True,
    ).stdout.strip()


def _jsonl(path: Path) -> list[dict[str, Any]]:
    try:
        return [json.loads(ln) for ln in path.read_text().splitlines() if ln.strip()]
    except OSError:
        return []


def kept_obs(**kw: Any) -> dict[str, Any]:
    base: dict[str, Any] = {"category": "output_below_standard", "remedy_class": "prompt", "confidence": 0.8,
                            "diff": [{"file": "out/a.txt", "line": 2}],
                            "standard": {"file": "docs/style.md", "line": 1}, "criterion": None,
                            "note": f"{NOTEWORD} breaks rule one"}
    base.update(kw)
    return base


def reply(*obs: dict[str, Any], none_found: bool = False, cost: float = 0.05) -> SessionResult:
    block = {"observations": list(obs), "none_found": none_found}
    return answer("```json\n" + json.dumps(block) + "\n```", cost=cost, session_id="art")


def not_ok(**kw: Any) -> SessionResult:
    return SessionResult(ok=False, **kw)


DELIVERIES = ("pull_request", "push", "branch", "none")


class World:
    """A finished run's records and repository. `delivered_by` is how the run delivered its commits: `pull_request` (the
    ledger row holds the end commit), `push` (the run's branch is on a bare remote and only its remote-tracking ref
    names it), `branch` (commits on the branch, never pushed) or `none` (no recorded commit and no branch named).
    `base=False` leaves the base commit out of the workspace record, as a run in place does; `named_branch` names
    another branch in the workspace record than the run's own."""

    def __init__(self, tmp_path: Path, task: str, *, review_setting: str = "off", delivered_by: str = "pull_request",
                 base: bool = True, named_branch: str | None = None) -> None:
        assert delivered_by in DELIVERIES
        repo = tmp_path / "repo"
        repo.mkdir(parents=True, exist_ok=True)
        _g(repo, "init", "-q")
        (repo / "out").mkdir()
        (repo / "out" / "a.txt").write_text("one\n")
        _g(repo, "add", "-A")
        _g(repo, "commit", "-q", "-m", "base")
        self.base = _g(repo, "rev-parse", "HEAD")
        self.branch = f"tg/demo/{task}"
        _g(repo, "checkout", "-q", "-b", self.branch)
        (repo / "out" / "a.txt").write_text(f"one\ntwo {CANARY}\nthree\n")
        _g(repo, "add", "-A")
        _g(repo, "commit", "-q", "-m", "end")
        self.end = _g(repo, "rev-parse", "HEAD")
        if delivered_by == "push":
            bare = tmp_path / "remote.git"
            subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True, capture_output=True)
            _g(repo, "remote", "add", "origin", str(bare))
            _g(repo, "push", "-q", "origin", self.branch)
            _g(repo, "checkout", "-q", "--detach")
            _g(repo, "branch", "-q", "-D", self.branch)  # the run's own branch is gone, the remote holds it
        self.root = repo / ".tempergraph"
        self.task = task
        self.pkg = tmp_path / "pkg"
        (self.pkg / "docs").mkdir(parents=True)
        (self.pkg / "docs" / "style.md").write_text(f"rule one {CANARY}\nrule two\n")
        if review_setting != "off":
            fixture_run(self.root, task)
        rd = run_dir(self.root, "demo", task)
        rd.mkdir(parents=True, exist_ok=True)
        with open(rd / "run.jsonl", "a") as fh:
            workspace: dict[str, Any] = {"kind": "workspace"}
            if base:
                workspace["base_commit"] = self.base
            if delivered_by != "none":
                workspace.update(branch=named_branch or self.branch, path=str(tmp_path / "removed-worktree"))
            for r in (workspace,
                      {"kind": "judgement", "unit": "draft", "statuses": [{"id": "c-file", "status": "MET"}]}):
                fh.write(json.dumps(r) + "\n")
        (rd / "evidence").mkdir(exist_ok=True)
        (rd / "evidence" / "record.json").write_text(json.dumps({"request": {"request": f"Write notes {CANARY}"}}))
        row: dict[str, Any] = {"kind": "run_segment", "workflow": "demo", "workflow_version": "1.0.0",
                               "thread_id": f"demo/{task}", "exit_code": 0, "cost": {"reported": 0.0}}
        if delivered_by == "pull_request":
            row["pull_request"] = {"commit": self.end}
        self.add_ledger(row)
        self.ticket: dict[str, Any] = {
            "state_root": str(self.root), "workflow": "demo", "task_id": task, "thread": f"demo/{task}",
            "ticket_id": "tk1", "review": review_setting, "review_reason": "dev", "mode": "dev",
            "executor": "claude", "units": {"draft": {"tools": ["shell"], "criteria": [], "brief": ""}},
            "run_cost_usd": 4.0, "package_root": str(self.pkg),
            "artifact": {"setting": "full", "mode_ok": True, "statement": "good notes", "step_files": ["docs/*.md"],
                         "criteria": [{"unit": "draft", "id": "c-file", "text": "the file is ok"}]}}

    def add_ledger(self, row: dict[str, Any]) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        with open(self.root / "ledger.jsonl", "a") as fh:
            fh.write(json.dumps(row) + "\n")

    @property
    def loop(self) -> Path:
        return child.loop_log(self.root, "demo", self.task)

    def records(self, *kinds: str) -> list[dict[str, Any]]:
        return [r for r in _jsonl(self.loop) if not kinds or r.get("kind") in kinds]

    def artifact_records(self) -> list[dict[str, Any]]:
        return [r for r in self.records() if str(r.get("kind")).startswith("artifact_review_")]

    @property
    def evidence(self) -> Path:
        return run_dir(self.root, "demo", self.task) / "evidence" / "artifact-review.json"

    def run(self, ex: Any, host: Any = None) -> dict[str, Any]:
        return child.process(self.ticket, registry(ex), host or MemoryCodeHost())

    def loop_row(self) -> dict[str, Any]:
        return [r for r in _jsonl(self.root / "ledger.jsonl") if r.get("kind") == "loop"][-1]


@pytest.fixture(autouse=True)
def _inline(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TEMPERGRAPH_LOOP", "inline")  # no waiting for a reset


# -- the ticket (ALN-AC1) ------------------------------------------------------------------------------------


def _outcome_spec() -> Any:
    from .test_run import with_outcome_spec

    return with_outcome_spec()


def _final(**kw: Any) -> dict[str, Any]:
    return {"lenses": {"friction": False}, "fingerprints": [], "fault_fingerprints": [], **kw}


def _ticket_of(path: Path | None) -> dict[str, Any]:
    assert path is not None
    return json.loads(path.read_text())


def test_aln_ac1_a_final_exit_ticket_carries_the_artifact_block(tmp_path: Path) -> None:
    spec = _outcome_spec()
    path = child.hand_off(tmp_path / ".tempergraph", spec, "T-1", "demo/T-1", _final(), dry_run=False,
                          judge_executor="claude", home=tmp_path / "home")
    t = _ticket_of(path)
    a = t["artifact"]
    assert set(a) == {"setting", "mode_ok", "statement", "step_files", "criteria", "base_branch", "prompts"}
    assert a["base_branch"] == ""
    assert a["setting"] == "full" and a["mode_ok"] is True and a["statement"] == spec.outcome.statement
    assert a["step_files"] == []
    units = {c["unit"] for c in a["criteria"]}
    assert {"draft", "review", "outcome"} <= units
    assert {"unit", "id", "text"} <= set(a["criteria"][0]) <= {"unit", "id", "text", "serves"}  # ALN-B33
    assert "request" not in json.dumps(a).lower() or "request" not in set(a)


def test_aln_ac16_the_ticket_carries_each_units_prompt_as_text_default_or_unreadable(tmp_path: Path) -> None:
    # ALN-AC16
    from tempergraph.contracts import TextRef

    base = _outcome_spec()
    pkg = tmp_path / "pkg"
    (pkg / "prompts").mkdir(parents=True)
    (pkg / "prompts" / "draft.md").write_text("from a file\n")
    spec = dataclasses.replace(base, package_root=pkg)
    assert spec.units["draft"].step is not None and spec.units["review"].step is not None

    def with_prompt(prompt: Any) -> Any:
        draft = spec.units["draft"]
        assert draft.step is not None
        units = {**spec.units, "draft": dataclasses.replace(draft, step=dataclasses.replace(draft.step, prompt=prompt)),
                 "review": dataclasses.replace(spec.units["review"], step=None)}
        return dataclasses.replace(spec, units=units)

    for kind, prompt, text in (("text", "inline words", "inline words"), ("default", "default", None),
                               ("text", TextRef(path="prompts/draft.md"), "from a file\n"),
                               ("unreadable", TextRef(path="prompts/none.md"), None)):
        got = child.hand_off(tmp_path / ".tempergraph", with_prompt(prompt), "T-9", "demo/T-9",
                             _final(), dry_run=False, judge_executor="claude", home=tmp_path / "home")
        prompts = _ticket_of(got)["artifact"]["prompts"]
        assert prompts["draft"]["kind"] == kind and prompts["draft"].get("text") == text, (kind, prompts)
        assert "review" not in prompts  # a unit with no step has no entry


def test_aln_ac17_the_runs_base_branch_reaches_the_artifact_block(tmp_path: Path,
                                                                  monkeypatch: pytest.MonkeyPatch) -> None:
    # ALN-AC17
    from tempergraph.run import runner

    spec = _outcome_spec()
    path = child.hand_off(tmp_path / ".tempergraph", spec, "T-7", "demo/T-7", _final(), dry_run=False,
                          judge_executor="claude", home=tmp_path / "home", base_branch="main")
    assert _ticket_of(path)["artifact"]["base_branch"] == "main"
    seen: dict[str, Any] = {}

    def capture(*args: Any, **kw: Any) -> None:
        seen.update(kw)

    monkeypatch.setattr(child, "hand_off", capture)
    runner.hand_to_loop(tmp_path / ".tempergraph", two_step(), "T-8", "demo/T-8", _final(), None, registry(standin("claude")),
                        {}, base_branch="main")
    assert seen["base_branch"] == "main"


def test_aln_ac17_the_diff_starts_at_the_own_base_when_the_base_branch_was_merged(tmp_path: Path) -> None:
    # ALN-AC17
    w = World(tmp_path, "M-1")
    repo = tmp_path / "repo"
    run_branch = _g(repo, "rev-parse", "--abbrev-ref", "HEAD")
    _g(repo, "checkout", "-q", "-b", "basebr", w.base)
    (repo / "basefile.txt").write_text("BASEFILE-CONTENT\n")
    _g(repo, "add", "-A")
    _g(repo, "commit", "-q", "-m", "base moved")
    moved = _g(repo, "rev-parse", "HEAD")
    _g(repo, "checkout", "-q", run_branch)
    _g(repo, "merge", "-q", "--no-ff", "-m", "merge base", "basebr")
    merged = _g(repo, "rev-parse", "HEAD")
    _g(repo, "checkout", "-q", "basebr")  # the repository's own HEAD is not the run's branch
    (w.root / "ledger.jsonl").write_text(json.dumps({
        "kind": "run_segment", "workflow": "demo", "thread_id": "demo/M-1", "workflow_version": "1.0.0",
        "exit_code": 0, "pull_request": {"commit": merged}}) + "\n")
    w.ticket["artifact"]["base_branch"] = "basebr"
    ex = standin("claude", judges=[reply(kept_obs())])
    w.run(ex)
    prompt = ex.calls[0].request.prompt
    assert "basefile.txt" not in prompt and "BASEFILE-CONTENT" not in prompt and "out/a.txt" in prompt
    doc = json.loads(w.evidence.read_text())
    assert doc["base_commit"] == moved != w.base and doc["end_commit"] == merged


def test_aln_ac17_with_nothing_merged_the_diff_and_base_commit_are_the_start_commits(tmp_path: Path) -> None:
    # ALN-AC17
    w = World(tmp_path, "M-2")
    _g(tmp_path / "repo", "branch", "basebr", w.base)  # the base branch exists, nothing merged
    w.ticket["artifact"]["base_branch"] = "basebr"
    ex = standin("claude", judges=[reply(kept_obs())])
    w.run(ex)
    assert "out/a.txt" in ex.calls[0].request.prompt
    doc = json.loads(w.evidence.read_text())
    assert doc["base_commit"] == w.base and doc["end_commit"] == w.end


def test_aln_ac1_a_non_final_exit_and_a_watch_only_ticket_carry_none(tmp_path: Path,
                                                                     monkeypatch: pytest.MonkeyPatch) -> None:
    spec = _outcome_spec()
    path = child.hand_off(tmp_path / ".tempergraph", spec, "T-2", "demo/T-2", {"outcome_fingerprints": ["x"],
                          "fingerprints": ["x"]}, dry_run=False, judge_executor="claude", home=tmp_path / "home")
    assert "artifact" not in _ticket_of(path)
    from tempergraph.improve import pr_later

    monkeypatch.setattr(pr_later, "pending", lambda root, wf: [{"thread_id": "demo/T-0"}])
    quiet = dataclasses.replace(two_step(), session_review="off")
    path = child.hand_off(tmp_path / ".tempergraph", quiet, "T-3", "demo/T-3", _final(), dry_run=False,
                          judge_executor="claude", home=tmp_path / "home")
    t = _ticket_of(path)
    assert t["watch_only"] is True and "artifact" not in t
    # ALN-AC15: hand_off writes no skipped record for a ticket, a watch-only one included
    for task in ("T-2", "T-3"):
        assert not child.loop_log(tmp_path / ".tempergraph", "demo", task).exists()


def test_aln_ac1_a_signals_plan_with_no_depth_and_no_other_lens_writes_no_ticket(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(review, "probation", lambda *a, **k: False)
    monkeypatch.setattr(review, "plan_for", lambda *a, **k: {"depth": "none"})
    spec = dataclasses.replace(two_step(), improvement_mode="stable", version="1.0.0")
    assert child.hand_off(tmp_path / ".tempergraph", spec, "T-4", "demo/T-4", _final(), dry_run=False,
                          judge_executor="claude", home=tmp_path / "home") is None
    assert not (tmp_path / "home" / "improve" / "tickets").exists()
    # ALN-AC15: one skipped record with the reason no_ticket
    recs = _jsonl(child.loop_log(tmp_path / ".tempergraph", "demo", "T-4"))
    assert [(r["kind"], r["reason"]) for r in recs] == [("artifact_review_skipped", "no_ticket")]


def test_aln_ac15_a_pause_leaves_no_skipped_record(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(review, "probation", lambda *a, **k: False)
    monkeypatch.setattr(review, "plan_for", lambda *a, **k: {"depth": "none"})
    spec = dataclasses.replace(two_step(), improvement_mode="stable", version="1.0.0")
    pause = {"fingerprints": [], "fault_fingerprints": []}  # no `lenses` key: a pause, not a final exit
    assert child.hand_off(tmp_path / ".tempergraph", spec, "T-5", "demo/T-5", pause, dry_run=False,
                          judge_executor="claude", home=tmp_path / "home") is None
    assert not child.loop_log(tmp_path / ".tempergraph", "demo", "T-5").exists()


def test_aln_ac15_a_watch_only_ticket_leaves_one_skipped_record_and_starts_no_session(tmp_path: Path) -> None:
    w = World(tmp_path, "W-1")
    w.ticket.update(watch_only=True, autonomy="record")
    ex = standin("claude")
    w.run(ex)
    assert ex.calls == []
    assert [(r["kind"], r["reason"]) for r in w.records("artifact_review_skipped")] == [
        ("artifact_review_skipped", "watch_only")]


def test_aln_ac15_a_watch_only_ticket_whose_read_recorded_an_escape_leaves_one_skipped_record(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from tempergraph.improve import escape, pr_later

    w = World(tmp_path, "W-2")
    w.ticket.update(watch_only=True)
    monkeypatch.setattr(pr_later, "read", lambda root, wf, host: [
        {"thread_id": "demo/E-0", "number": 1, "changed": [], "task": "E-0"}])
    monkeypatch.setattr(escape, "record", lambda root, wf, thread, changed: [{"class": "fault", "lens": "escape"}])
    ex = standin("claude")
    with contextlib.suppress(Exception):  # the later judge steps of the stand-in are not under test
        w.run(ex)
    assert [r["reason"] for r in w.records("artifact_review_skipped")] == ["watch_only"]
    assert not w.records("artifact_review_done")


# -- decided and skipped (ALN-AC1) ---------------------------------------------------------------------------


def test_aln_ac1_a_dev_run_with_a_changed_file_runs_one_reviewer_session(tmp_path: Path) -> None:
    w = World(tmp_path, "D-1")
    ex = standin("claude", judges=[reply(kept_obs())])
    w.run(ex)
    assert len(ex.calls) == 1
    (rec,) = w.artifact_records()
    assert rec["kind"] == "artifact_review_done" and rec["kept"] == 1


@pytest.mark.parametrize(("n", "runs"), [(5, True), (6, False)])
def test_aln_ac1_probation_is_the_first_five_final_exits_of_a_version(tmp_path: Path, n: int, runs: bool) -> None:
    w = World(tmp_path, f"P-{n}")
    for _ in range(n - 1):  # the run's own row is the first
        w.add_ledger({"kind": "run_segment", "workflow": "demo", "workflow_version": "1.0.0", "exit_code": 0})
    spec = dataclasses.replace(two_step(), improvement_mode="stable", version="1.0.0")
    summary = _final(lenses={"friction": True}, fingerprints=["fp"], fault_fingerprints=["fp"])
    path = child.hand_off(w.root, spec, w.task, w.ticket["thread"], summary, dry_run=False, judge_executor="claude",
                          home=tmp_path / "home")
    t = _ticket_of(path)
    assert t["artifact"]["mode_ok"] is runs
    t.update(package_root=str(w.pkg))
    t["artifact"]["step_files"] = ["docs/*.md"]
    w.ticket = t
    ex = standin("claude", judges=[reply(kept_obs())])
    w.run(ex)
    (rec,) = w.artifact_records()
    if runs:
        assert rec["kind"] == "artifact_review_done" and len(ex.calls) == 1
    else:
        assert rec["kind"] == "artifact_review_skipped" and rec["reason"] == "mode" and ex.calls == []


def test_aln_ac1_each_skip_writes_one_record_and_starts_no_session(tmp_path: Path) -> None:
    cases: list[tuple[str, dict[str, Any]]] = [("mode", {"mode_ok": False}), ("setting_off", {"setting": "off"})]
    for i, (reason, over) in enumerate(cases):
        w = World(tmp_path / f"w{i}", f"S-{i}")
        w.ticket["artifact"].update(over)
        ex = standin("claude")
        w.run(ex)
        (rec,) = w.artifact_records()
        assert rec["kind"] == "artifact_review_skipped" and rec["reason"] == reason and ex.calls == []
        assert "unknown" not in rec  # ALN-AC22: only a no_commit record names the unknown commits
    w = World(tmp_path / "nc", "S-nc", delivered_by="none")  # no recorded commit and no branch: the end is unknown
    ex = standin("claude")
    w.run(ex)
    (rec,) = w.artifact_records()
    assert rec["reason"] == "no_commit" and rec["unknown"] == ["end"] and ex.calls == []
    w = World(tmp_path / "ch", "S-ch")
    (w.root / "ledger.jsonl").write_text(json.dumps({
        "kind": "run_segment", "workflow": "demo", "thread_id": "demo/S-ch", "workflow_version": "1.0.0",
        "exit_code": 0, "pull_request": {"commit": w.base}}) + "\n")  # equal commits
    ex = standin("claude")
    w.run(ex)
    (rec,) = w.artifact_records()
    assert rec["reason"] == "no_change" and ex.calls == [] and "unknown" not in rec


# -- the end of a run's branch at any delivery level (AC 1, AC 2; ALN-AC20 to ALN-AC22) ------------------------


@pytest.mark.parametrize("delivered_by", ["pull_request", "push", "branch"])
def test_aln_ac20_a_run_that_delivered_commits_at_any_level_is_reviewed_and_files_nothing(
        tmp_path: Path, delivered_by: str) -> None:
    # AC 1, ALN-AC20 (ALN-B1, ALN-B30), ALN-AC11: a pull request, a pushed branch or commits on the branch alone
    w = World(tmp_path, "L-1", delivered_by=delivered_by)
    ex = standin("claude", judges=[reply(kept_obs())])
    host = Recording()
    w.run(ex, host)
    (rec,) = w.artifact_records()
    assert rec["kind"] == "artifact_review_done" and len(ex.calls) == 1
    doc = json.loads(w.evidence.read_text())
    assert doc["base_commit"] == w.base and doc["end_commit"] == w.end
    assert not findings_path(w.root, "demo", "L-1").exists()
    assert not {"create", "comment", "reopen", "create_draft_pr"} & set(host.calls)


def test_aln_ac21_a_run_whose_worktree_was_removed_and_whose_branch_is_kept_is_reviewed(tmp_path: Path) -> None:
    # AC 1, ALN-AC21 (ALN-B31): the workspace record names a folder that is gone, the branch is still named
    w = World(tmp_path, "L-2", delivered_by="branch")
    assert not (tmp_path / "removed-worktree").exists()
    ex = standin("claude", judges=[reply(kept_obs())])
    w.run(ex)
    (rec,) = w.artifact_records()
    assert rec["kind"] == "artifact_review_done" and len(ex.calls) == 1


@pytest.mark.parametrize(("kw", "unknown"), [
    ({"base": False}, ["base"]),
    ({"delivered_by": "none"}, ["end"]),
    ({"delivered_by": "none", "base": False}, ["base", "end"]),  # a run in place
    ({"delivered_by": "branch", "named_branch": "tg/no/ref"}, ["end"]),  # no ref of the repository names the branch
])
def test_aln_ac22_a_base_or_an_end_that_is_unknown_is_named_and_no_session_starts(
        tmp_path: Path, kw: dict[str, Any], unknown: list[str]) -> None:
    # AC 2, ALN-AC22 (ALN-B32), ALN-AC21 (ALN-B31)
    w = World(tmp_path, "L-3", **kw)
    ex = standin("claude")
    w.run(ex)
    (rec,) = w.artifact_records()
    assert rec["kind"] == "artifact_review_skipped" and rec["reason"] == "no_commit" and rec["unknown"] == unknown
    assert ex.calls == [] and not w.evidence.exists()


def test_aln_ac21_a_recorded_end_the_repository_does_not_hold_leaves_the_end_unknown(tmp_path: Path) -> None:
    # AC 2, ALN-AC21 (ALN-B31), ALN-AC22: the base is known
    w = World(tmp_path, "L-4")
    (w.root / "ledger.jsonl").write_text(json.dumps({
        "kind": "run_segment", "workflow": "demo", "thread_id": "demo/L-4", "workflow_version": "1.0.0",
        "exit_code": 0, "pull_request": {"commit": "0" * 40}}) + "\n")
    ex = standin("claude")
    w.run(ex)
    (rec,) = w.artifact_records()
    assert rec["reason"] == "no_commit" and rec["unknown"] == ["end"] and ex.calls == []


def test_aln_ac21_a_folder_that_is_not_a_readable_repository_leaves_both_unknown(tmp_path: Path) -> None:
    # AC 2, ALN-AC21 (ALN-B31), ALN-AC22: the commits are named, the repository cannot read them
    w = World(tmp_path, "L-5")
    shutil.rmtree(tmp_path / "repo" / ".git")
    ex = standin("claude")
    w.run(ex)
    (rec,) = w.artifact_records()
    assert rec["reason"] == "no_commit" and rec["unknown"] == ["base", "end"] and ex.calls == []


def test_aln_ac22_a_diff_git_cannot_take_with_both_commits_readable_leaves_both_unknown(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # AC 2, ALN-AC22 (ALN-B32)
    from tempergraph import git as gitmod

    w = World(tmp_path, "L-6")
    monkeypatch.setattr(gitmod, "diff_added", lambda *a, **k: None)
    ex = standin("claude")
    w.run(ex)
    (rec,) = w.artifact_records()
    assert rec["reason"] == "no_commit" and rec["unknown"] == ["base", "end"] and ex.calls == []


def test_aln_ac1_a_branch_at_the_base_commit_with_no_recorded_end_is_no_change_not_no_commit(
        tmp_path: Path) -> None:
    # AC 2, ALN-AC1 (ALN-B2): equal commits are `no_change`, which carries no `unknown`
    w = World(tmp_path, "L-7", delivered_by="branch")
    _g(tmp_path / "repo", "reset", "-q", "--hard", w.base)
    ex = standin("claude")
    w.run(ex)
    (rec,) = w.artifact_records()
    assert rec["reason"] == "no_change" and "unknown" not in rec and ex.calls == []


def test_aln_ac1_a_ticket_with_no_artifact_block_writes_no_record(tmp_path: Path) -> None:
    w = World(tmp_path, "N-1")
    del w.ticket["artifact"]
    ex = standin("claude")
    w.run(ex)
    assert ex.calls == [] and w.artifact_records() == [] and not w.evidence.exists()


# -- ALN-AC7: a failed review --------------------------------------------------------------------------------


@pytest.mark.parametrize(("replies", "cls", "sessions"), [
    ([answer("no block"), answer("still none")], "unparsed", 2),
    ([not_ok(timed_out=True)] * 2, "timed_out", 2),
    ([not_ok(usage_limit=True, usage_limit_resets_at=1795317000.0, error_kind="model")], "usage_limit", 1),
])
def test_aln_ac7_a_failed_review_is_recorded_and_the_child_goes_on(tmp_path: Path, replies: list[SessionResult],
                                                                   cls: str, sessions: int) -> None:
    w = World(tmp_path, "F-1")
    ex = standin("claude", judges=list(replies))
    w.run(ex)
    assert len(ex.calls) == sessions
    (rec,) = w.artifact_records()
    assert rec["kind"] == "artifact_review_failed" and rec["error_class"] == cls
    if cls == "usage_limit":
        assert rec["resets_at"] == 1795317000.0
    assert not w.evidence.exists()
    assert w.records("loop_summary") and w.loop_row()["thread_id"] == "demo/F-1"


def test_aln_ac7_a_usage_limit_is_never_retried(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TEMPERGRAPH_LOOP", "detached")
    monkeypatch.setattr(child, "sleep", lambda s: pytest.fail("waited"))
    w = World(tmp_path, "F-2")
    ex = standin("claude", judges=[not_ok(usage_limit=True, usage_limit_resets_at=child.clock() + 60)])
    w.run(ex)
    assert len(ex.calls) == 1 and [r["kind"] for r in w.artifact_records()] == ["artifact_review_failed"]


def test_aln_ac7_a_second_answer_with_a_block_leaves_no_failed_record(tmp_path: Path) -> None:
    w = World(tmp_path, "F-3")
    ex = standin("claude", judges=[answer("no block"), reply(kept_obs())])
    w.run(ex)
    assert [r["kind"] for r in w.artifact_records()] == ["artifact_review_done"]


def test_aln_ac7_a_raising_review_is_class_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from tempergraph.improve import artifact

    def boom(*a: Any, **k: Any) -> Any:
        raise RuntimeError("boom")

    monkeypatch.setattr(artifact, "run", boom)
    w = World(tmp_path, "F-4")
    w.run(standin("claude"))
    (rec,) = w.artifact_records()
    assert rec["kind"] == "artifact_review_failed" and rec["error_class"] == "error"
    assert w.records("loop_summary")


# -- ALN-AC8: the money --------------------------------------------------------------------------------------


def _seed(w: World, *costs: float) -> None:
    w.loop.parent.mkdir(parents=True, exist_ok=True)
    with open(w.loop, "a") as fh:
        for c in costs:
            fh.write(json.dumps({"kind": "review_done", "session_key": "x.1.step", "cost_usd": c,
                                 "reported": True}) + "\n")


def test_aln_ac8_an_estimate_that_does_not_fit_skips_as_budget(tmp_path: Path) -> None:
    w = World(tmp_path / "a", "B-1")
    w.ticket["limits"] = {"review_run_share": 0.25}  # a given share: 25% of a 4.00 run = 1.00
    _seed(w, 0.30, 0.30, 0.30)  # spent 0.90, estimate 0.30
    ex = standin("claude", judges=[reply(kept_obs())])
    w.run(ex)
    (rec,) = w.artifact_records()
    assert rec["kind"] == "artifact_review_skipped" and rec["reason"] == "budget" and ex.calls == []
    assert "unknown" not in rec  # ALN-AC22
    w = World(tmp_path / "b", "B-2")
    w.ticket["limits"] = {"review_run_share": 0.25}
    _seed(w, 0.40)
    ex = standin("claude", judges=[reply(kept_obs())])
    w.run(ex)
    assert len(ex.calls) == 1 and [r["kind"] for r in w.artifact_records()] == ["artifact_review_done"]


def test_aln_ac8_the_cost_joins_the_loop_row_and_never_the_runs_own(tmp_path: Path) -> None:
    w = World(tmp_path, "B-3", review_setting="full")
    before = [r for r in _jsonl(w.root / "ledger.jsonl") if r.get("kind") == "run_segment"]
    ex = standin("claude", judges=[answer(SESSION, cost=0.20, session_id="s"), reply(kept_obs(), cost=0.30)])
    w.run(ex)
    assert len(ex.calls) == 2
    (rec,) = w.artifact_records()
    assert rec["cost_usd"] == pytest.approx(0.30) and rec["reported"] is True
    assert w.loop_row()["cost"]["reported"] == pytest.approx(0.50)
    assert [r for r in _jsonl(w.root / "ledger.jsonl") if r.get("kind") == "run_segment"] == before
    spent, mean = review._spend(w.loop)
    assert spent == pytest.approx(0.50) and mean == pytest.approx(0.20)  # the mean is the session reviews' only


def test_aln_ac8_spend_counts_an_artifact_record_so_a_later_retry_is_decided_against_it(tmp_path: Path) -> None:
    log = tmp_path / "loop.jsonl"
    log.write_text("".join(json.dumps(r) + "\n" for r in (
        {"kind": "review_done", "cost_usd": 0.1, "reported": True},
        {"kind": "artifact_review_done", "cost_usd": 0.2, "reported": True},
        {"kind": "artifact_review_failed", "cost_usd": 0.3},
        {"kind": "artifact_review_skipped", "reason": "budget", "cost_usd": 9.0})))
    spent, mean = review._spend(log)
    assert spent == pytest.approx(0.6) and mean == pytest.approx(0.1)


def test_aln_ac8_a_stable_probation_run_takes_the_room_the_child_has_left(tmp_path: Path) -> None:
    w = World(tmp_path / "a", "R-1")
    w.ticket.update(mode="stable", review_reason="probation", daily_cap_usd=0.25)  # room 0.25
    _seed(w, 0.30)  # estimate 0.30
    ex = standin("claude", judges=[reply(kept_obs())])
    w.run(ex)
    (rec,) = w.artifact_records()
    assert rec["reason"] == "budget" and ex.calls == []
    w = World(tmp_path / "b", "R-2")
    w.ticket.update(mode="stable", review_reason="probation", daily_cap_usd=5.0)
    _seed(w, 0.30)
    ex = standin("claude", judges=[reply(kept_obs())])
    w.run(ex)
    assert len(ex.calls) == 1


# -- ALN-AC9: the record and the evidence file ---------------------------------------------------------------


def test_aln_ac9_the_record_holds_no_note_and_the_evidence_file_holds_it(tmp_path: Path) -> None:
    w = World(tmp_path, "E-1")
    bad = kept_obs(standard={"file": "other.md", "line": 1}, note="x")
    ex = standin("claude", judges=[reply(kept_obs(), bad, cost=0.07)])
    w.run(ex)
    (rec,) = w.artifact_records()
    assert rec["kind"] == "artifact_review_done" and rec["kept"] == 1 and rec["none_found"] is False
    assert rec["cost_usd"] == pytest.approx(0.07) and rec["reported"] is True
    assert [o["check"] for o in rec["observations"]] == ["kept", "unsupported"]
    for o in rec["observations"]:
        assert set(o) == {"category", "remedy_class", "confidence", "check", "files", "criterion", "unit", "units"}
        assert o["unit"] is None and o["units"] == []  # no session of the run recorded writing the cited file
    assert rec["observations"][0]["files"] == ["docs/style.md", "out/a.txt"]
    doc = json.loads(w.evidence.read_text())
    assert doc["schema_version"] == 1 and doc["thread"] == "demo/E-1"
    assert doc["base_commit"] == w.base and doc["end_commit"] == w.end
    assert doc["view_chars"] > 0 and doc["left_out"] == {"diff": [], "prompts": [], "prompts_cut": [], "standards": []}
    assert doc["none_found"] is False
    assert doc["observations"][0]["note"].startswith(NOTEWORD) and doc["observations"][0]["diff"] == [
        {"file": "out/a.txt", "line": 2}]
    assert doc["observations"][0]["standard"] == {"file": "docs/style.md", "line": 1}
    assert doc["observations"][0]["prompt"] is None and doc["observations"][0]["request"] is None
    for f in (w.loop, w.root / "ledger.jsonl", findings_path(w.root, "demo", "E-1")):
        assert not f.exists() or NOTEWORD not in f.read_text()
    assert NOTEWORD not in json.dumps(w.loop_row())


def _wrote(w: World, unit: str = "draft", paths: tuple[str, ...] = ("out/a.txt",)) -> None:
    with open(run_dir(w.root, "demo", w.task) / "run.jsonl", "a") as fh:
        fh.write(json.dumps({"kind": "agent_run", "unit": unit, "session_kind": "step",
                             "wrote_paths": list(paths)}) + "\n")


def test_aln_ac18_the_writers_are_found_over_the_whole_diff_and_each_part_left_out_is_named(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # ALN-AC18, ALN-AC2: a prompt gives way before the diff, and the writer of a diff file that is left out is
    # still named among the prompts
    from tempergraph.improve import params

    w = World(tmp_path, "P-1")
    _wrote(w)
    w.ticket["artifact"]["prompts"] = {"draft": {"kind": "text", "text": "write the notes\nbe brief"}}
    ex = standin("claude", judges=[reply(kept_obs()), reply(kept_obs())])
    w.run(ex)
    prompt = ex.calls[0].request.prompt
    assert "## Prompt of unit `draft`" in prompt and "1: write the notes" in prompt and "2: be brief" in prompt
    full = json.loads(w.evidence.read_text())
    assert full["left_out"] == {"diff": [], "prompts": [], "prompts_cut": [], "standards": []}
    real = params.value
    tokens = (full["view_chars"] - 40) // 4
    monkeypatch.setattr(params, "value", lambda n: tokens if n == "review.max_input_tokens" else real(n))
    w.run(ex)
    prompt = ex.calls[1].request.prompt
    assert "## Prompt of unit `draft`" not in prompt and "## Prompt parts left out" in prompt
    doc = json.loads(w.evidence.read_text())
    assert doc["left_out"] == {"diff": [], "prompts": ["draft"], "prompts_cut": [], "standards": []}
    assert "## Diff files left out" not in prompt and "out/a.txt" in prompt
    monkeypatch.setattr(params, "value", lambda n: 10 if n == "review.max_input_tokens" else real(n))
    ex2 = standin("claude", judges=[reply(kept_obs())])
    w.run(ex2)
    doc = json.loads(w.evidence.read_text())
    assert doc["left_out"] == {"diff": ["out/a.txt"], "prompts": ["draft"], "prompts_cut": [],
                               "standards": ["docs/style.md"]}


def gap_obs(**kw: Any) -> dict[str, Any]:
    base: dict[str, Any] = {"category": "prompt_gap", "remedy_class": "prompt", "confidence": 0.7, "diff": [],
                            "prompt": {"unit": "draft", "line": 2},
                            "standard": {"file": "docs/style.md", "line": 2}, "request": None, "criterion": None,
                            "note": f"{NOTEWORD} the prompt never asks for rule two"}
    base.update(kw)
    return base


def test_aln_ac14_a_prompt_gap_is_kept_once_and_the_bad_ones_are_unsupported_and_nothing_is_filed(
        tmp_path: Path) -> None:
    # ALN-AC14, ALN-AC9 (the record), ALN-AC11 (files nothing), ALN-AC8 (one session)
    w = World(tmp_path, "P-2")
    _wrote(w)
    w.ticket["artifact"]["prompts"] = {"draft": {"kind": "text", "text": "write the notes\nbe brief\nsign off"}}
    scripted = [gap_obs(), gap_obs(prompt={"unit": "draft", "line": 4}), gap_obs(prompt={"unit": "ghost", "line": 1}),
                gap_obs(remedy_class="lessons"), gap_obs(standard=None, request={"line": 1})]
    host = Recording()
    ex = standin("claude", judges=[reply(*scripted)])
    w.run(ex, host)
    assert len(ex.calls) == 1
    (rec,) = w.artifact_records()
    assert rec["kind"] == "artifact_review_done" and rec["kept"] == 2
    assert [o["check"] for o in rec["observations"]] == ["kept", "unsupported", "unsupported", "unsupported", "kept"]
    first = rec["observations"][0]
    assert first["category"] == "prompt_gap" and first["remedy_class"] == "prompt" and first["unit"] == "draft"
    assert first["files"] == ["docs/style.md"] and "note" not in first
    assert rec["observations"][2]["unit"] == "ghost"
    doc = json.loads(w.evidence.read_text())
    assert doc["observations"][0]["note"].startswith(NOTEWORD)
    assert doc["observations"][0]["prompt"] == {"unit": "draft", "line": 2} and doc["observations"][0]["request"] is None
    assert doc["observations"][4]["request"] == {"line": 1}
    assert NOTEWORD not in w.loop.read_text()
    assert not {"create", "comment", "reopen", "create_draft_pr"} & set(host.calls)


def test_aln_ac9_a_canary_in_the_request_a_standard_and_a_diff_stays_out_of_the_four_files(tmp_path: Path) -> None:
    w = World(tmp_path, "E-2")
    ex = standin("claude", judges=[reply(kept_obs())])
    w.run(ex)
    assert CANARY in ex.calls[0].request.prompt  # the reviewer read the request, the standard and the diff
    assert ex.calls[0].request.prompt.count(CANARY) == 3
    for f in (w.loop, w.root / "ledger.jsonl", findings_path(w.root, "demo", "E-2"), w.evidence):
        assert not f.exists() or CANARY not in f.read_text()


def test_aln_ac9_none_found_and_an_empty_list_are_a_readable_block(tmp_path: Path) -> None:
    w = World(tmp_path, "E-3")
    w.run(standin("claude", judges=[reply(none_found=True)]))
    (rec,) = w.artifact_records()
    assert rec["kind"] == "artifact_review_done" and rec["none_found"] is True and rec["observations"] == []
    doc = json.loads(w.evidence.read_text())
    assert doc["none_found"] is True and doc["observations"] == []
    w.run(standin("claude", judges=[reply()]))  # a second final exit: an empty list, the file replaced whole
    assert json.loads(w.evidence.read_text())["none_found"] is False
    assert [r["kind"] for r in w.artifact_records()] == ["artifact_review_done"] * 2


def test_aln_ac9_a_second_final_exit_replaces_the_evidence_file_whole(tmp_path: Path) -> None:
    w = World(tmp_path, "E-4")
    w.run(standin("claude", judges=[reply(kept_obs())]))
    assert len(json.loads(w.evidence.read_text())["observations"]) == 1
    w.run(standin("claude", judges=[reply(none_found=True)]))
    assert json.loads(w.evidence.read_text())["observations"] == []


# -- ALN-AC10: only the artifact module and the review report name the file ----------------------------------


def test_aln_ac10_only_the_artifact_module_and_the_review_report_name_the_evidence_file() -> None:
    for f in SRC.rglob("*.py"):
        if f.relative_to(SRC).as_posix() not in ("improve/artifact.py", "improve/review.py"):
            assert "artifact-review.json" not in f.read_text(), f
    for name in ("filing.py", "child.py"):
        assert "artifact-review" not in (SRC / "improve" / name).read_text()


# -- ALN-AC11: it files nothing ------------------------------------------------------------------------------


class Recording:
    """A code host that records the name of each call it gets."""

    def __init__(self) -> None:
        self.inner = MemoryCodeHost()
        self.calls: list[str] = []

    def __getattr__(self, name: str) -> Any:
        got = getattr(self.inner, name)
        if not callable(got):
            return got

        def call(*a: Any, **k: Any) -> Any:
            self.calls.append(name)
            return got(*a, **k)

        return call


def _finding() -> dict[str, Any]:
    return {"fingerprint": "fp1", "lens": "friction", "class": "fault", "unit": "draft", "cause": "tool_repeat",
            "side": "workflow", "count": 3}


def test_aln_ac11_a_kept_observation_alone_files_nothing_and_changes_no_finding(tmp_path: Path) -> None:
    three = [kept_obs(),
             kept_obs(category="standard_ungraded", remedy_class="criterion", diff=[],
                      standard={"file": "docs/style.md", "line": 2}),
             kept_obs(category="criterion_met_goal_unmet", remedy_class="brief", criterion="c-file",
                      standard=None, diff=[{"file": "out/a.txt", "line": 3}])]
    control = World(tmp_path / "c", "G-0")
    del control.ticket["artifact"]
    control_host = Recording()
    control.run(standin("claude"), control_host)
    w = World(tmp_path / "w", "G-1")
    w.ticket["issue_repository"] = "acme/notes"
    before = read_findings(w.root, "demo", "G-1")  # no other finding corroborates them (ALN-B19)
    host = Recording()
    w.run(standin("claude", judges=[reply(*three)]), host)
    (rec,) = w.artifact_records()
    assert rec["kept"] == 3
    assert host.calls == control_host.calls  # no issue, no comment, no read the review caused
    assert not {"create", "comment", "reopen", "create_draft_pr"} & set(host.calls)
    after = read_findings(w.root, "demo", "G-1")
    assert after == before and not any(f.get("review") or f.get("review_weight") for f in after)


def test_aln_ac24_an_observation_corroborated_by_a_model_free_fault_files(tmp_path: Path) -> None:
    # ALN-AC24 (ALN-B34, ALN-B17)
    w = World(tmp_path, "K-1")
    w.ticket["issue_repository"] = "acme/notes"
    _wrote(w)  # the unit `draft` wrote the cited file
    write_findings(w.root, "demo", "K-1", "demo/K-1", [_finding()])  # a model-free fault of the run on `draft`
    cause = "artifact_observation:output_below_standard"  # HLF-B1: an earlier run of the workflow recorded it too
    write_findings(w.root, "demo", "K-0", "demo/K-0", [{
        **_finding(), "cause": cause, "lens": "artifact", "thread": "demo/K-0", "at": datetime.now(UTC).isoformat(),
        "fingerprint": record.fingerprint(causes.cause_of(cause).side, "demo", cause, "draft")}])
    host = MemoryCodeHost()
    out = w.run(standin("claude", judges=[reply(kept_obs())]), host)
    (rec,) = w.artifact_records()
    assert rec["observations"][0]["units"] == ["draft"]
    (f,) = [x for x in read_findings(w.root, "demo", "K-1") if x.get("lens") == "artifact"]
    assert f["cause"] == "artifact_observation:output_below_standard" and f["unit"] == "draft"
    assert f["corroborated_by"] == "finding:tool_repeat" and f["category"] == "output_below_standard"
    (issue,) = host.issues
    assert "artifact_observation:output_below_standard" in issue["title"] and NOTEWORD not in issue["body"]
    assert "corroborated by `finding:tool_repeat`" in issue["body"]
    assert {"op": "filed"}.items() <= next(r for r in out["results"] if r["fingerprint"] == f["fingerprint"]).items()


def test_aln_ac24_the_finding_of_a_defect_record_corroborates_no_observation(tmp_path: Path) -> None:
    # ALN-AC24 (ALN-B34): a defect record holds what a review read, so it is no model-free fault
    w = World(tmp_path, "K-2")
    w.ticket["issue_repository"] = "acme/notes"
    _wrote(w)
    write_findings(w.root, "demo", "K-2", "demo/K-2",
                   [{**_finding(), "lens": "defect", "cause": "defect:built_defect:none"}])
    w.run(standin("claude", judges=[reply(kept_obs())]), MemoryCodeHost())
    (rec,) = w.artifact_records()
    assert rec["kept"] == 1 and rec["observations"][0]["units"] == ["draft"]
    assert not [x for x in read_findings(w.root, "demo", "K-2") if x.get("lens") == "artifact"]


def test_aln_ac24_the_same_category_kept_on_a_unit_in_three_runs_files_from_the_third(tmp_path: Path) -> None:
    # ALN-AC24 (ALN-B34)
    import shutil

    host = MemoryCodeHost()
    earlier: list[Path] = []
    for n in range(4):
        w = World(tmp_path / str(n), f"M-{n}")
        for d in earlier:  # the workflow's earlier runs, as their loop children left them
            shutil.copytree(d, run_dir(w.root, "demo", d.name))
        w.ticket["issue_repository"] = "acme/notes"
        _wrote(w)
        w.run(standin("claude", judges=[reply(kept_obs())]), host)
        mine = [x for x in read_findings(w.root, "demo", w.task) if x.get("lens") == "artifact"]
        assert len(mine) == (1 if n >= 2 else 0)
        # HLF-B1, ALN-B34: the third run records it and one run saw it, so it is held; the fourth run files it
        assert len(host.issues) == (1 if n == 3 else 0)
        earlier.append(run_dir(w.root, "demo", w.task))
    assert mine[0]["runs"] == ["M-0", "M-1", "M-2", "M-3"] and mine[0]["corroborated_by"] == "repeat"


def test_aln_ac11_a_none_found_answer_leaves_every_finding_in_place(tmp_path: Path) -> None:
    w = World(tmp_path, "G-2")
    write_findings(w.root, "demo", "G-2", "demo/G-2", [_finding()])
    before = findings_path(w.root, "demo", "G-2").read_bytes()
    w.run(standin("claude", judges=[reply(none_found=True)]))
    assert findings_path(w.root, "demo", "G-2").read_bytes() == before


# -- ALN-AC12: `improve review show` lists the artifact review ------------------------------------------------


def _shown_thread(repo: Path, task: str) -> tuple[Path, Path]:
    """A finished two-step run in `repo`, and the loop log of its thread."""
    from .test_run import DRAFT, REVIEW, go, judge

    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge()])
    assert go(repo, ex, spec=dataclasses.replace(two_step(), session_review="off"), task=task).exit_code == 0
    root = repo / ".tempergraph"
    return root, child.loop_log(root, "demo", task)


def _append(path: Path, *recs: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a") as fh:
        for r in recs:
            fh.write(json.dumps(r) + "\n")


def _done(public: list[dict[str, Any]]) -> dict[str, Any]:
    return {"ts": "2026-01-01T00:00:00Z", "kind": "artifact_review_done", "observations": public,
            "kept": sum(1 for o in public if o["check"] == "kept"), "none_found": False, "cost_usd": 0.1,
            "reported": True}


def _evidence(root: Path, task: str, observations: list[dict[str, Any]]) -> None:
    from tempergraph.improve import artifact

    p = artifact.review_file(root, "demo", task)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"schema_version": 1, "thread": f"demo/{task}", "base_commit": "a", "end_commit": "b",
                             "view_chars": 10, "left_out": [], "none_found": False, "observations": observations}))


def _full(**kw: Any) -> dict[str, Any]:
    base: dict[str, Any] = {"category": "output_below_standard", "remedy_class": "prompt", "confidence": 0.8,
                            "check": "kept", "diff": [{"file": "out/a.txt", "line": 2}],
                            "standard": {"file": "docs/style.md", "line": 1}, "criterion": None,
                            "note": f"{NOTEWORD} breaks rule one"}
    base.update(kw)
    return base


def test_aln_ac12_show_lists_the_kept_observations_and_the_unsupported_count(repo: Path) -> None:
    from tempergraph.improve import review as rv

    from .test_cli import cli

    root, log = _shown_thread(repo, "V-1")
    kept2 = _full(category="criterion_met_goal_unmet", remedy_class="brief", criterion="c-file", standard=None,
                  diff=[{"file": "out/a.txt", "line": 3}], note="second note")
    bad = _full(check="unsupported", note="dropped note")
    _evidence(root, "V-1", [_full(), kept2, bad])
    _append(log, _done([{"category": o["category"], "remedy_class": o["remedy_class"], "confidence": 0.8,
                         "check": o["check"], "files": [], "criterion": o["criterion"]}
                        for o in (_full(), kept2, bad)]))
    got = rv.show(root, "demo", "V-1")["artifact"]
    assert got["kind"] == "artifact_review_done" and got["unsupported"] == 1
    assert [o["note"] for o in got["observations"]] == [f"{NOTEWORD} breaks rule one", "second note"]
    assert got["observations"][0]["diff"] == [{"file": "out/a.txt", "line": 2}]
    assert got["observations"][0]["standard"] == {"file": "docs/style.md", "line": 1}
    assert got["observations"][1]["criterion"] == "c-file"
    code, doc, _ = cli(repo, None, "improve", "review", "show", "demo/V-1", "--json")
    assert code == 0 and doc["artifact"]["unsupported"] == 1 and len(doc["artifact"]["observations"]) == 2
    assert doc["sessions"] == [] and "plan" in doc
    code, text, _ = cli(repo, None, "improve", "review", "show", "demo/V-1")
    assert code == 0 and "artifact review" in text and "second note" in text and "1 unsupported" in text
    assert "output_below_standard" in text and "docs/style.md:1" in text and "c-file" in text
    assert "out/a.txt:2" in text


def test_aln_ac12_show_prints_a_kept_prompt_gaps_unit_and_lines_with_the_other_citations(repo: Path) -> None:
    from .test_cli import cli

    root, log = _shown_thread(repo, "V-6")
    gap = _full(category="prompt_gap", diff=[], prompt={"unit": "draft", "line": 2}, request={"line": 1},
                note="gap note")
    _evidence(root, "V-6", [gap])
    _append(log, _done([{"category": "prompt_gap", "remedy_class": "prompt", "confidence": 0.8, "check": "kept",
                         "files": ["docs/style.md"], "criterion": None, "unit": "draft"}]))
    code, doc, _ = cli(repo, None, "improve", "review", "show", "demo/V-6", "--json")
    (o,) = doc["artifact"]["observations"]
    assert code == 0 and o["prompt"] == {"unit": "draft", "line": 2} and o["request"] == {"line": 1}
    code, text, _ = cli(repo, None, "improve", "review", "show", "demo/V-6")
    assert code == 0 and "prompt_gap" in text and "draft:2" in text and "request:1" in text
    assert "docs/style.md:1" in text and "gap note" in text


def test_aln_ac12_show_lists_a_skipped_or_a_failed_record(repo: Path) -> None:
    from .test_cli import cli

    root, log = _shown_thread(repo, "V-2")
    _append(log, {"ts": "t", "kind": "artifact_review_skipped", "reason": "budget"})
    code, doc, _ = cli(repo, None, "improve", "review", "show", "demo/V-2", "--json")
    assert code == 0 and doc["artifact"]["kind"] == "artifact_review_skipped" and doc["artifact"]["reason"] == "budget"
    code, text, _ = cli(repo, None, "improve", "review", "show", "demo/V-2")
    assert code == 0 and "artifact review skipped: budget" in text
    root, log = _shown_thread(repo, "V-3")
    _append(log, {"ts": "t", "kind": "artifact_review_failed", "error_class": "unparsed", "cost_usd": 0.0,
                  "reported": False})
    code, doc, _ = cli(repo, None, "improve", "review", "show", "demo/V-3", "--json")
    assert code == 0 and doc["artifact"]["kind"] == "artifact_review_failed"
    assert doc["artifact"]["error_class"] == "unparsed"
    code, text, _ = cli(repo, None, "improve", "review", "show", "demo/V-3")
    assert code == 0 and "artifact review failed: unparsed" in text


def test_aln_ac12_show_lists_the_unknown_commits_of_a_no_commit_record(repo: Path) -> None:
    # AC 2, ALN-AC12 (ALN-B20), ALN-AC22 (ALN-B32): in the text and in the JSON document
    from .test_cli import cli

    root, log = _shown_thread(repo, "V-7")
    _append(log, {"ts": "t", "kind": "artifact_review_skipped", "reason": "no_commit", "unknown": ["base", "end"]})
    code, doc, _ = cli(repo, None, "improve", "review", "show", "demo/V-7", "--json")
    assert code == 0 and doc["artifact"]["reason"] == "no_commit" and doc["artifact"]["unknown"] == ["base", "end"]
    code, text, _ = cli(repo, None, "improve", "review", "show", "demo/V-7")
    assert code == 0 and "artifact review skipped: no_commit (unknown: base, end)" in text


def test_aln_ac12_a_thread_with_no_artifact_record_lists_none(repo: Path) -> None:
    from .test_cli import cli

    root, log = _shown_thread(repo, "V-4")
    # ALN-AC15: the final exit made no ticket, so it left one skipped record; with that record removed, none is listed
    assert [r["reason"] for r in _jsonl(log) if r.get("kind") == "artifact_review_skipped"] == ["no_ticket"]
    log.unlink()
    code, doc, _ = cli(repo, None, "improve", "review", "show", "demo/V-4", "--json")
    assert code == 0 and doc["artifact"] is None
    code, text, _ = cli(repo, None, "improve", "review", "show", "demo/V-4")
    assert code == 0 and "artifact" not in text


def test_aln_ac12_with_two_final_exits_the_latest_record_is_shown(repo: Path) -> None:
    from tempergraph.improve import review as rv

    root, log = _shown_thread(repo, "V-5")
    _append(log, {"ts": "t1", "kind": "artifact_review_skipped", "reason": "mode"},
            {"ts": "t2", "kind": "artifact_review_failed", "error_class": "timed_out", "cost_usd": 0.0,
             "reported": False})
    got = rv.show(root, "demo", "V-5")["artifact"]
    assert got["kind"] == "artifact_review_failed" and got["error_class"] == "timed_out"
