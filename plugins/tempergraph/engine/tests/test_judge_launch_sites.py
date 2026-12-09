"""Each judge launch site names the right folders (GRD-AC10 to GRD-AC13, ECC-AC4, SIL-AC5; task i300 AC 2, 3, 4, 6).

A request is built by each site's own code from a fixture, passed to `ClaudeExecutor.run_judge` on the stand-in CLI,
and the recorded argv is pinned."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.contracts import EventSink, SessionRequest, ViewSet
from tempergraph.executors.binding import BindingTable
from tempergraph.executors.claude import ClaudeExecutor
from tempergraph.executors.standins import standin
from tempergraph.improve import child
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.package.loader import load
from tempergraph.run.nodes import _judge_plugin_dir
from tempergraph.run.runner import start
from tempergraph.store.layout import run_dir, state_root_path

from .conftest import _git
from .fixtures import streams as S
from .fixtures.packages import minimal_package, write
from .test_loop_child import friction_ticket, judge_says
from .test_package import writes_notes
from .test_proposals import CLUSTER, PROMPT, proposer_ex
from .test_run import NO_SLEEP, judge, registry, verdict_block

RULES = ("Read", "Grep", "Glob")


def argv_of(req: SessionRequest, views: ViewSet, tmp: Path, monkeypatch: pytest.MonkeyPatch,
            workdir: Path | None = None) -> list[str]:
    """The argv `claude` was launched with for this judge request."""
    tmp.mkdir(parents=True, exist_ok=True)
    rec = tmp / "rec.json"
    rec.unlink(missing_ok=True)
    S.fake_claude(tmp, monkeypatch, {"record": str(rec), "lines": [S.init(), S.text("ok"), S.result()]})
    ws = workdir or req.workdir
    ws.mkdir(parents=True, exist_ok=True)
    sent = dataclasses.replace(req, workdir=ws, session_dir=tmp / "sess")
    ClaudeExecutor(bindings=BindingTable()).run_judge(sent, views, EventSink())
    return list(json.loads(rec.read_text())["argv"])


def flag(argv: list[str], name: str) -> str | None:
    return argv[argv.index(name) + 1] if name in argv else None


def allowed(argv: list[str]) -> list[str]:
    value = flag(argv, "--allowedTools")
    return value.split(",") if value else []


def read_rule(folder: Path) -> str:
    return f"Read(/{folder.resolve().as_posix()}/**)"


def no_pathless(argv: list[str]) -> None:
    assert not [r for r in allowed(argv) if r in RULES]


def held_of(repo: Path, task: str = "R-2", name: str = "release-notes") -> Path:
    """The folder a thread of the fixture package holds its content in (TPC-B2): the gate judge reads this folder."""
    return (run_dir(state_root_path(repo), name, task) / "content" / name).resolve()


def gate_calls(tmp_path: Path, repo: Path) -> tuple[Path, Path, list[Any]]:
    pkg = minimal_package(tmp_path / "market")
    dep = pkg.parent / "tempergraph"  # found beside the package: the package declares it (ECC-B16)
    write(dep, ".claude-plugin/plugin.json", {"name": "tempergraph"})
    ex = standin("claude", steps=[writes_notes],
                 judges=[judge("not a verdict block"), judge(verdict_block("MET", "MET")),
                         judge(verdict_block("MET"), sid="j-outcome")])
    start(load(pkg), "R-2", {"request": "v1.2"}, repo, registry(ex), NO_SLEEP)
    return pkg, dep, [c for c in ex.calls if c.kind != "step"]


def test_grd_ac10_the_gate_judge_and_its_reask_name_the_package_folder_and_its_dependency(
        tmp_path: Path, repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # GRD-AC10, GRD-AC12, ECC-AC4, task AC 2, AC 3, AC 6
    pkg, dep, calls = gate_calls(tmp_path, repo)
    gate = [c for c in calls if c.request.kind in ("judge", "judge_reask", "judge_reread")]
    assert {"judge", "judge_reask"} <= {c.request.kind for c in gate}
    state = state_root_path(repo).resolve()
    run = run_dir(state_root_path(repo), "release-notes", "R-2").resolve()
    held = held_of(repo)
    for n, call in enumerate(gate):
        req = call.request
        assert req.plugin_dir == held and not req.read_roots, req.kind  # the content the thread holds (TPC-B2)
        for named in (req.plugin_dir, *req.read_roots):  # GRD-B13: never the state root, a run's folder or above
            assert Path(named).resolve() not in (state, run, *state.parents), req.kind
        argv = argv_of(req, call.views, tmp_path / f"g{n}", monkeypatch)
        no_pathless(argv)
        assert allowed(argv)[:3] == ["Read(./**)", read_rule(held), read_rule(dep)], req.kind  # the dependency beside the registered folder
        assert "--plugin-dir" not in argv


def test_grd_ac10_the_reread_of_a_gate_judge_names_the_package_folder_and_its_dependency(
        tmp_path: Path, repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # GRD-AC10 (GRD-B11; JDG-B18): a judgement that marks a gap as not read starts one re-read, launched as its judge is
    from .test_judge_reread import CLEAN, block

    pkg = minimal_package(tmp_path / "market")
    dep = pkg.parent / "tempergraph"
    write(dep, ".claude-plugin/plugin.json", {"name": "tempergraph"})
    marked = block([("MET", False, ""), ("MET", False, "")], gap=True, gap_unread=True, summary="open notes.md")
    ex = standin("claude", steps=[writes_notes],
                 judges=[judge(marked), judge(CLEAN), judge(verdict_block("MET"), sid="j-outcome")])
    start(load(pkg), "R-2", {"request": "v1.2"}, repo, registry(ex), NO_SLEEP)
    (reread,) = [c for c in ex.calls if c.request.kind == "judge_reread"]
    assert reread.request.plugin_dir == held_of(repo) and not reread.request.read_roots
    argv = argv_of(reread.request, reread.views, tmp_path / "rr", monkeypatch)
    assert allowed(argv) == ["Read(./**)", read_rule(held_of(repo)), read_rule(dep)] and "--plugin-dir" not in argv


def test_grd_ac10_the_audit_request_keeps_the_plugin_folder_of_its_judge(tmp_path: Path, repo: Path) -> None:
    # GRD-AC10 (a dataclasses.replace of the gate judge's request)
    _, _, calls = gate_calls(tmp_path, repo)
    first = next(c.request for c in calls if c.request.kind == "judge")
    audit = dataclasses.replace(first, kind="judge_audit")
    assert audit.plugin_dir == held_of(repo) and not audit.read_roots


def test_grd_ac12_a_package_folder_above_the_working_folder_is_not_named(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # GRD-AC12 (GRD-B11 against GRD-B13), task AC 3
    work = tmp_path / "pkg" / "ws"
    work.mkdir(parents=True)
    state = tmp_path / "main" / ".tempergraph"
    assert _judge_plugin_dir(tmp_path / "pkg", work, state) is None
    assert _judge_plugin_dir(tmp_path / "other", work, state) == tmp_path / "other"
    assert _judge_plugin_dir(None, work, state) is None  # a workflow with no package folder
    # the state root, a folder that holds it and a folder inside it (a run's folder) are not named either
    for held in (state, tmp_path / "main", state / "runs" / "w" / "t"):
        assert _judge_plugin_dir(held, work, state) is None, held
    assert _judge_plugin_dir(tmp_path / "main" / "plugins" / "w", work, state) is not None  # beside the state root
    req = SessionRequest(kind="judge", prompt="p", workdir=work, alias="medium", session_key="k",
                         plugin_dir=_judge_plugin_dir(tmp_path / "pkg", work, state))
    argv = argv_of(req, ViewSet(tools=RULES), tmp_path / "up", monkeypatch)
    assert allowed(argv) == ["Read(./**)"]


def test_grd_ac12_a_package_folder_that_holds_the_state_root_is_not_named(tmp_path: Path, repo: Path) -> None:
    # GRD-AC12 (GRD-B13): the package is the repository's own folder, which holds the state root; a rule for it would
    # let the judge read every run's records, so no judge request of the gate names it; the thread holds a copy of the
    # package in its run folder (TPC-B2), which holds no record, and that copy is what the requests name
    pkg = minimal_package(tmp_path, "repo")
    assert pkg == repo
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "package")
    ex = standin("claude", steps=[writes_notes],
                 judges=[judge("not a verdict block"), judge(verdict_block("MET", "MET")),
                         judge(verdict_block("MET"), sid="j-outcome")])
    start(load(pkg), "R-2", {"request": "v1.2"}, repo, registry(ex), NO_SLEEP)
    state = state_root_path(repo).resolve()
    assert state.parent == pkg.resolve()
    gate = [c.request for c in ex.calls if c.kind != "step"]
    assert {"judge", "judge_reask"} <= {r.kind for r in gate}
    assert all(r.plugin_dir == held_of(repo, name="repo") != pkg.resolve() and not r.read_roots for r in gate)


def test_grd_ac12_run_judge_leaves_out_a_folder_that_holds_the_session_records(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # GRD-AC12 (GRD-B13): the executor's own filter, on the argv it builds. The session's folder lies in the run's
    # folder below the state root, so a folder that is or holds any of the three is left out; a sibling is kept
    main, work, kept = tmp_path / "main", tmp_path / "wt", tmp_path / "kept"
    write(main, ".claude-plugin/plugin.json", {"name": "main"})
    state = main / ".tempergraph"
    run = state / "runs" / "w" / "t"
    for root in (state, run, main, tmp_path):
        req = SessionRequest(kind="judge", prompt="p", workdir=work, alias="medium", session_key="k",
                             plugin_dir=main, read_roots=(root, kept))
        rec = tmp_path / "rec.json"
        S.fake_claude(tmp_path, monkeypatch, {"record": str(rec), "lines": [S.init(), S.text("ok"), S.result()]})
        work.mkdir(exist_ok=True)
        sent = dataclasses.replace(req, session_dir=run / "sessions" / "k")
        ClaudeExecutor(bindings=BindingTable()).run_judge(sent, ViewSet(tools=RULES), EventSink())
        assert allowed(json.loads(rec.read_text())["argv"]) == ["Read(./**)", read_rule(kept)], root


def test_grd_ac10_a_workflow_with_no_package_folder_names_none(tmp_path: Path, repo: Path) -> None:
    # GRD-AC10: the gate judge's plugin_dir is None when the workflow has no package folder
    from .test_run import DRAFT, REVIEW, go

    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge(), judge(sid="o")])
    go(repo, ex)
    judges = [c for c in ex.calls if c.kind != "step"]
    assert judges and all(c.request.plugin_dir is None and not c.request.read_roots for c in judges)


def test_grd_ac11_the_calibration_judge_names_no_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # GRD-AC11 (GRD-B12), GRD-AC12, ECC-AC4, task AC 2, AC 6
    from tempergraph.improve import calibration as cal

    spec = load(minimal_package(tmp_path / "c"))
    g, _, _ = cal.gate_spec(spec, "draft")
    ws = tmp_path / "subject"
    ws.mkdir()
    subj = cal.Subject(case_id="c1", variant="base", request="Release 1.2", account="", references={}, subject={},
                       out_of_reach=(), criteria_order=tuple(c.id for c in g.criteria if c.id), workspace=ws)
    ex = standin("claude", judges=[judge(verdict_block("MET", "MET"))])
    cal.judge_once(spec, "draft", subj, ex, "calib.1")
    (call,) = ex.calls
    assert call.request.plugin_dir is None and not call.request.read_roots
    argv = argv_of(call.request, call.views, tmp_path / "cal", monkeypatch, workdir=tmp_path / "calws")
    assert allowed(argv) == ["Read(./**)"] and flag(argv, "--tools") == "Read,Grep,Glob"


def test_grd_ac11_the_proposal_judge_names_one_read_root_and_no_plugin_folder(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # GRD-AC11 (GRD-B12), PJG-AC3, GRD-AC12, task AC 1, AC 4
    from tempergraph.improve import proposals as prp

    pkg = minimal_package(repo / "workflows")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "package")
    ex = proposer_ex({"prompts/draft.md": PROMPT})
    prp.propose(state_root_path(repo), load(pkg), CLUSTER, ex)
    (call,) = [c for c in ex.calls if c.kind != "step"]
    req = call.request
    assert req.plugin_dir is None and len(req.read_roots) == 1
    root, work, state = Path(req.read_roots[0]).resolve(), Path(req.workdir).resolve(), state_root_path(repo).resolve()
    assert root != state and state not in root.parents and root not in state.parents
    assert root not in (work, *work.parents) and work not in root.parents
    argv = argv_of(req, call.views, tmp_path / "prop", monkeypatch, workdir=tmp_path / "propws")
    assert allowed(argv) == ["Read(./**)", read_rule(root)]


def test_grd_ac13_sil_ac5_the_friction_judge_is_launched_with_no_tools(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # GRD-AC13, SIL-AC5, task AC 4, AC 6
    root = tmp_path / ".tempergraph"
    ex = standin("claude", judges=[judge_says(0.5)])
    child.process(friction_ticket(root, 1), registry(ex), MemoryCodeHost())
    (call,) = ex.calls
    assert call.views is not None and call.views.tool_less
    assert call.request.workdir == root and not call.request.plugin_dir and not call.request.read_roots
    argv = argv_of(call.request, call.views, tmp_path / "fr", monkeypatch, workdir=root)
    assert flag(argv, "--tools") == "" and "--strict-mcp-config" in argv and "--allowedTools" not in argv


def test_ecc_ac4_the_session_reviewer_and_the_artifact_review_stay_tool_less(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # ECC-AC4, task AC 6: both launch with ViewSet(tool_less=True) (review.py:791, artifact review through the same call)
    req = SessionRequest(kind="judge", prompt="p", workdir=tmp_path / "r", alias="medium", session_key="review.k.1")
    argv = argv_of(req, ViewSet(tool_less=True), tmp_path / "rv", monkeypatch)
    assert flag(argv, "--tools") == "" and "--allowedTools" not in argv and "--strict-mcp-config" in argv
