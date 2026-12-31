"""Each judge launch site names the right folders (GRD-AC10 to GRD-AC13, ECC-AC4, SIL-AC5; task i300 AC 2, 3, 4, 6).

A request is built by each site's own code from a fixture, passed to `ClaudeExecutor.run_judge` on the stand-in CLI,
and the recorded argv is pinned."""

from __future__ import annotations

import dataclasses
import json
import os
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
    sent = dataclasses.replace(req, workdir=ws)  # the request's own session folder stays (GRD-B16)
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
        # a working folder that does not hold the state root: the held folder is named as it is (no copy)
        argv = argv_of(req, call.views, tmp_path / f"g{n}", monkeypatch, workdir=tmp_path / "ws")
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
    argv = argv_of(reread.request, reread.views, tmp_path / "rr", monkeypatch, workdir=tmp_path / "ws")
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


def _state_fixture(repo: Path) -> tuple[Path, Path]:
    """A state root with two runs in `repo`; returns it and the plugin folder one thread holds (TPC-B2)."""
    state = repo / ".tempergraph"
    held = state / "runs" / "w" / "t" / "content" / "pkg"
    write(held, ".claude-plugin/plugin.json", {"name": "pkg"})
    (held / "marker.md").write_text("marker")
    (state / "runs" / "w" / "t" / "sessions" / "k").mkdir(parents=True)
    (state / "runs" / "w" / "other").mkdir(parents=True)
    (state / "runs" / "w" / "other" / "events.jsonl").write_text("secret")
    (state / "runs" / "x" / "y").mkdir(parents=True)
    (state / "runs" / "x" / "y" / "z.txt").write_text("secret")
    (state / "config").mkdir()
    (state / "manifest.json").write_text("{}")
    return state, held


def _launch(tmp: Path, monkeypatch: pytest.MonkeyPatch, work: Path, state: Path, views: ViewSet,
            calls: list[Any] = (), session: bool = True, scenario: dict[str, Any] | None = None,
            key: str = "k", **kw: Any) -> tuple[list[str], list[str] | None, Any]:
    """`run_judge` against the scripted stand-in; returns the argv, what the last Grep/Glob listed and the result.
    An item of `calls` is a `(tool, path)` pair, a `(tool, path, save)` triple or a raw scenario line (`make`)."""
    tmp.mkdir(parents=True, exist_ok=True)
    rec, saved = tmp / "rec.json", tmp / "files.json"
    lines: list[Any] = [S.init()]
    for n, c in enumerate(calls):
        if isinstance(c, dict):
            lines.append(c)
        else:
            lines.append({"call": {"tool": c[0], "path": c[1], "id": f"c-{n}", "save": str(c[2] if len(c) > 2 else saved)}})
    S.fake_claude(tmp, monkeypatch, {"record": str(rec), "lines": [*lines, S.text("ok"), S.result()], **(scenario or {})})
    work.mkdir(parents=True, exist_ok=True)
    req = SessionRequest(kind="judge", prompt="p", workdir=work, alias="medium", session_key=key,
                         session_dir=state / "runs" / "w" / "t" / "sessions" / key if session else None, **kw)
    res = ClaudeExecutor(bindings=BindingTable()).run_judge(req, views, EventSink())
    listed = json.loads(saved.read_text()) if saved.exists() else None
    return (list(json.loads(rec.read_text())["argv"]) if rec.exists() else []), listed, res


def _names_a_copy(argv: list[str], state: Path, held: Path) -> None:
    """The plugin rules of the argv name folders outside the state root, and not the held folder (GRD-B19)."""
    rules = [r for r in allowed(argv) if r.startswith("Read(/")]
    assert rules and read_rule(held) not in rules and "--plugin-dir" not in argv
    assert all(state not in Path("/" + r[len("Read("):-len("/**)")].lstrip("/")).parents for r in rules), rules


def _denies(argv: list[str]) -> list[str]:
    return [r for r in (flag(argv, "--disallowedTools") or "").split(",") if r.startswith("Read(")]


def test_grd_ac15_a_judge_in_a_folder_that_holds_the_state_root_is_denied_the_rest_of_it(
        tmp_path: Path, repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # GRD-AC15 (GRD-B16), ECC-AC4, task AC 1, AC 3: one rule for the whole state root, with a plugin folder or none, no
    # rule for an entry; a read inside another run, a read of a run folder made after the launch, a search and a
    # listing return no path inside the state root
    state, held = _state_fixture(repo)
    late = state / "runs" / "w" / "late" / "events.jsonl"
    calls = [("Read", ".tempergraph/runs/x/y/z.txt"), ("Read", ".tempergraph/runs/w/other/events.jsonl"),
             {"make": {"path": str(late), "text": "secret"}},
             ("Read", ".tempergraph/runs/w/late/events.jsonl"), ("Grep", "."), ("Glob", ".")]
    for n, plugin in enumerate((None, held)):
        argv, listed, res = _launch(tmp_path / f"a{n}", monkeypatch, repo, state, ViewSet(tools=RULES), calls,
                                    plugin_dir=plugin)
        assert _denies(argv) == [read_rule(state)]
        assert [c.ok for c in res.tool_calls] == [False, False, False, True, True]
        assert listed is not None and not [f for f in listed if state.resolve() in Path(f).parents]
        late.unlink()
        late.parent.rmdir()


def test_grd_ac15_a_request_with_no_session_folder_gets_the_same_rule_from_its_working_folder(
        tmp_path: Path, repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # GRD-AC15 (GRD-B16), task AC 1, 7: the calibration and the proposal judge have no session folder; the state root is
    # found from the working folder that holds it, and a folder that does not hold it gets none
    state, _ = _state_fixture(repo)
    argv, listed, _ = _launch(tmp_path / "b", monkeypatch, repo, state, ViewSet(tools=RULES), [("Grep", ".")],
                              session=False)
    assert _denies(argv) == [read_rule(state)]
    assert listed is not None and not [f for f in listed if state.resolve() in Path(f).parents]
    argv, _, _ = _launch(tmp_path / "b2", monkeypatch, tmp_path / "beside", state, ViewSet(tools=RULES), session=False)
    assert _denies(argv) == []


def test_grd_ac15_no_rule_for_a_worktree_a_folder_that_is_not_above_the_state_root_or_a_tool_less_judge(
        tmp_path: Path, repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # GRD-AC15 (GRD-B16): the rule is for a working folder that holds the state root only
    state, _ = _state_fixture(repo)
    for n, work in enumerate((tmp_path / "worktree", state / "scratch", tmp_path / "beside")):
        argv, _, _ = _launch(tmp_path / f"c{n}", monkeypatch, work, state, ViewSet(tools=RULES))
        assert _denies(argv) == [], work
    argv, _, _ = _launch(tmp_path / "d", monkeypatch, repo, state, ViewSet(tool_less=True))
    assert _denies(argv) == [] and flag(argv, "--disallowedTools") == "mcp__*"


def test_grd_ac12_a_root_inside_the_state_root_is_left_out_and_only_the_own_threads_plugin_folder_is_kept(
        tmp_path: Path, repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # GRD-AC12 (GRD-B13), task AC 7: the state root, a folder that holds it, another run's folder, the
    # session's own run folder, a folder above the working folder and a read root inside any run's content folder
    # (the judge's own thread's included) are left out; a sibling is kept, and so is the plugin folder holding the
    # content the judge's own thread keeps
    state, held = _state_fixture(repo)
    other = state / "runs" / "w" / "other" / "content" / "pkg"  # another thread's content, a plugin folder too
    write(other, ".claude-plugin/plugin.json", {"name": "pkg"})
    sibling = tmp_path / "sibling"
    work = repo / "sub"
    for bad in (state, repo, tmp_path, state / "runs" / "w" / "other", state / "runs" / "w" / "t",
                state / "runs" / "w" / "t" / "sessions" / "k", state / "runs", held, other):
        argv, _, _ = _launch(tmp_path / "r", monkeypatch, work, state, ViewSet(tools=RULES),
                             read_roots=(bad, sibling))
        assert allowed(argv) == ["Read(./**)", read_rule(sibling)], bad
        argv, _, _ = _launch(tmp_path / "p", monkeypatch, work, state, ViewSet(tools=RULES), plugin_dir=bad)
        assert allowed(argv) == (["Read(./**)", read_rule(held)] if bad == held else ["Read(./**)"]), bad


def test_grd_ac12_a_run_in_a_worktree_names_no_folder_of_another_threads_content(
        tmp_path: Path, repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # GRD-AC12 (GRD-B13), task AC 7: a judge whose working folder does not hold the state root (a worktree) has no deny
    # rule, so what its argv names is the only thing keeping another thread's content out of reach
    state, held = _state_fixture(repo)
    other = state / "runs" / "w" / "other" / "content" / "pkg"
    write(other, ".claude-plugin/plugin.json", {"name": "pkg"})
    for kw in ({"plugin_dir": other}, {"read_roots": (other, other.parent)}):
        argv, _, _ = _launch(tmp_path / "wt", monkeypatch, tmp_path / "worktree", state, ViewSet(tools=RULES), **kw)
        assert _denies(argv) == [] and allowed(argv) == ["Read(./**)"], kw
    argv, _, _ = _launch(tmp_path / "wt2", monkeypatch, tmp_path / "worktree", state, ViewSet(tools=RULES),
                         plugin_dir=held)
    assert allowed(argv) == ["Read(./**)", read_rule(held)]


def test_grd_ac12_every_launch_site_names_no_path_inside_the_state_root_but_its_held_content(
        tmp_path: Path, repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # GRD-AC12 (GRD-B13), ECC-AC4, task AC 2: the gate judge, its re-ask, the calibration judge, the proposal judge and
    # the friction judge name what they named before; with no state root in the working folder the argv has no deny rule
    state = state_root_path(repo).resolve()
    from tempergraph.improve import proposals as prp

    ppkg = minimal_package(repo / "workflows")  # the proposal judge, before any run leaves a state root
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "package")
    pex = proposer_ex({"prompts/draft.md": PROMPT})
    prp.propose(state_root_path(repo), load(ppkg), CLUSTER, pex)
    (pcall,) = [c for c in pex.calls if c.kind != "step"]
    assert pcall.request.plugin_dir is None and len(pcall.request.read_roots) == 1
    proot = Path(pcall.request.read_roots[0]).resolve()
    assert proot != state and state not in proot.parents and proot not in state.parents
    assert not _denies(argv_of(pcall.request, pcall.views, tmp_path / "sprop", monkeypatch,
                               workdir=tmp_path / "propws"))
    _, _, calls = gate_calls(tmp_path, repo)
    outside = tmp_path / "elsewhere"
    kinds = {c.request.kind for c in calls}
    assert {"judge", "judge_reask"} <= kinds
    held = held_of(repo)
    # the re-read of a gate judge, launched as its judge is
    from .test_judge_reread import CLEAN, block

    rpkg = minimal_package(tmp_path / "market-rr")
    marked = block([("MET", False, ""), ("MET", False, "")], gap=True, gap_unread=True, summary="open notes.md")
    rex = standin("claude", steps=[writes_notes],
                  judges=[judge(marked), judge(CLEAN), judge(verdict_block("MET"), sid="j-outcome")])
    start(load(rpkg), "R-3", {"request": "v1.2"}, repo, registry(rex), NO_SLEEP)
    (reread,) = [c for c in rex.calls if c.request.kind == "judge_reread"]
    # the audit request is the gate judge's request with its kind changed
    first = next(c for c in calls if c.request.kind == "judge")
    audit = dataclasses.replace(first.request, kind="judge_audit")
    extra = [(reread.request, reread.views, held_of(repo, "R-3")), (audit, first.views, held)]
    for req, views, own in extra:
        assert req.plugin_dir == own and not req.read_roots, req.kind
        argv = argv_of(req, views, tmp_path / f"s{req.kind}", monkeypatch, workdir=repo)
        assert _denies(argv) == [read_rule(state)], req.kind
        _names_a_copy(argv, state, own)
        assert not _denies(argv_of(req, views, tmp_path / f"o{req.kind}", monkeypatch, workdir=outside)), req.kind
    for call in calls:
        req = call.request
        assert req.plugin_dir == held and not req.read_roots, req.kind
        named = [Path(p).resolve() for p in (req.plugin_dir, *req.read_roots) if p is not None]
        assert all(p == held or state not in p.parents and p != state for p in named), req.kind
        argv = argv_of(req, call.views, tmp_path / f"s{req.kind}", monkeypatch, workdir=repo)
        assert _denies(argv) == [read_rule(state)], req.kind
        _names_a_copy(argv, state, held)
        assert not _denies(argv_of(req, call.views, tmp_path / f"o{req.kind}", monkeypatch, workdir=outside)), req.kind
    from tempergraph.improve import calibration as cal

    spec = load(minimal_package(tmp_path / "c"))
    g, _, _ = cal.gate_spec(spec, "draft")
    ws = tmp_path / "subject"
    ws.mkdir()
    subj = cal.Subject(case_id="c1", variant="base", request="Release 1.2", account="", references={}, subject={},
                       out_of_reach=(), criteria_order=tuple(c.id for c in g.criteria if c.id), workspace=ws)
    cex = standin("claude", judges=[judge(verdict_block("MET", "MET"))])
    cal.judge_once(spec, "draft", subj, cex, "calib.1")
    (ccall,) = cex.calls
    assert ccall.request.plugin_dir is None and not ccall.request.read_roots
    assert not _denies(argv_of(ccall.request, ccall.views, tmp_path / "cal", monkeypatch, workdir=tmp_path / "calws"))
    # GRD-AC15, task AC 1, 7: no session folder, a working folder that holds the state root: the same one rule
    assert ccall.request.session_dir is None and pcall.request.session_dir is None
    for n, call in enumerate((ccall, pcall)):
        assert _denies(argv_of(call.request, call.views, tmp_path / f"h{n}", monkeypatch, workdir=repo)) == \
            [read_rule(state)]
    root = tmp_path / ".tempergraph"
    fex = standin("claude", judges=[judge_says(0.5)])
    child.process(friction_ticket(root, 1), registry(fex), MemoryCodeHost())
    (fcall,) = fex.calls
    assert fcall.views is not None and fcall.views.tool_less
    assert not fcall.request.plugin_dir and not fcall.request.read_roots


def test_ecc_ac4_the_session_reviewer_and_the_artifact_review_stay_tool_less(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # ECC-AC4, task AC 6: both launch with ViewSet(tool_less=True) (review.py:791, artifact review through the same call)
    req = SessionRequest(kind="judge", prompt="p", workdir=tmp_path / "r", alias="medium", session_key="review.k.1")
    argv = argv_of(req, ViewSet(tool_less=True), tmp_path / "rv", monkeypatch)
    assert flag(argv, "--tools") == "" and "--allowedTools" not in argv and "--strict-mcp-config" in argv


def _copy_fixture(tmp_path: Path, repo: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path, Path, Path]:
    """A state root with a held plugin (marker, sidecar, a dependency beside its registered folder); the temp place of
    the copy is fixed under the test's own folder. Returns state, held, dependency and the copy's folder."""
    import tempfile

    state, held = _state_fixture(repo)
    reg = tmp_path / "market" / "pkg"
    dep = tmp_path / "market" / "dep"
    write(held, ".claude-plugin/plugin.json", {"name": "pkg", "dependencies": ["dep"]})
    (held / ".registered-from").write_text(str(reg))
    write(dep, ".claude-plugin/plugin.json", {"name": "dep"})
    place = tmp_path / "copyplace"

    def fixed_place(prefix: str = "") -> str:
        place.mkdir(mode=0o700)
        return str(place)

    monkeypatch.setattr(tempfile, "mkdtemp", fixed_place)
    return state, held, dep, place


def test_grd_ac19_the_judge_reads_the_content_its_thread_keeps_from_a_copy_outside_the_state_root(
        tmp_path: Path, repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # GRD-AC19 (GRD-B19), ECC-B16, task AC 1, 2: the plugin rule names a copy outside the state root, the held folder's
    # file is refused, the copy serves what the thread keeps, the dependency is still found, and the copy is gone after
    # a session that succeeds and after one that fails
    state, held, dep, place = _copy_fixture(tmp_path, repo, monkeypatch)
    got = tmp_path / "got.txt"
    copied = place / "content" / "pkg"
    calls = [("Read", ".tempergraph/runs/w/t/content/pkg/marker.md"), ("Read", str(copied / "marker.md"), got)]
    argv, _, res = _launch(tmp_path / "a", monkeypatch, repo, state, ViewSet(tools=RULES), calls, plugin_dir=held)
    assert allowed(argv) == ["Read(./**)", read_rule(copied), read_rule(dep)] and "--plugin-dir" not in argv
    assert _denies(argv) == [read_rule(state)]
    assert [c.ok for c in res.tool_calls] == [False, True] and got.read_text() == "marker"
    assert not place.exists()
    argv, _, res = _launch(tmp_path / "b", monkeypatch, repo, state, ViewSet(tools=RULES), plugin_dir=held,
                           scenario={"kill_self": True})
    assert read_rule(copied) in allowed(argv) and not place.exists()


def test_grd_ac19_a_copy_is_made_for_each_launch_and_for_none_where_no_deny_applies(
        tmp_path: Path, repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # GRD-AC19 (GRD-B19): two launches at once make two copies; no copy in a worktree, for a tool-less judge or for a
    # request with no plugin folder; a copy that cannot be made ends the launch with a refusal and leaves none
    import shutil
    import tempfile
    import threading

    state, held = _state_fixture(repo)
    (held / ".registered-from").write_text(str(tmp_path / "market" / "pkg"))
    made: list[Path] = []
    real = tempfile.mkdtemp

    def spy(prefix: str = "") -> str:
        made.append(Path(real(prefix=prefix)))
        return str(made[-1])

    monkeypatch.setattr(tempfile, "mkdtemp", spy)
    S.fake_claude(tmp_path, monkeypatch, {"record": str(tmp_path / "rec.json"), "hang": 0.6,
                                          "lines": [S.init(), S.text("ok"), S.result()]})
    req = SessionRequest(kind="judge", prompt="p", workdir=repo, alias="medium", session_key="k", plugin_dir=held,
                         session_dir=state / "runs" / "w" / "t" / "sessions" / "k")
    workers = [threading.Thread(target=lambda: ClaudeExecutor(bindings=BindingTable()).run_judge(
        req, ViewSet(tools=RULES), EventSink())) for _ in range(2)]
    for w in workers:
        w.start()
    for w in workers:
        w.join()
    assert len(made) == 2 and made[0] != made[1] and not any(p.exists() for p in made)
    made.clear()
    _launch(tmp_path / "wt", monkeypatch, tmp_path / "worktree", state, ViewSet(tools=RULES), plugin_dir=held)
    _launch(tmp_path / "tl", monkeypatch, repo, state, ViewSet(tool_less=True), plugin_dir=held)
    _launch(tmp_path / "np", monkeypatch, repo, state, ViewSet(tools=RULES))
    assert made == []

    def broken(*a: Any, **k: Any) -> None:
        raise OSError(f"no room in {tmp_path}")

    monkeypatch.setattr(shutil, "copytree", broken)
    argv, _, res = _launch(tmp_path / "bad", monkeypatch, repo, state, ViewSet(tools=RULES), plugin_dir=held)
    assert not res.ok and res.error_kind == "refused" and str(tmp_path) not in res.text
    assert res.text == "held_copy_failed"  # GRD-AC20: the closed word that says why
    assert argv == [] and not any(p.exists() for p in made)


def test_grd_ac20_a_copy_the_session_cannot_read_ends_the_launch_before_any_session(
        tmp_path: Path, repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # GRD-AC20 (GRD-B20), WSP-B5: a copy folder that cannot be entered or read back (as in a sandboxed child) is not
    # launched blind: a refusal with a closed word, no session, no copy left; the same launch with a readable copy
    # starts a session
    state, held, _, place = _copy_fixture(tmp_path, repo, monkeypatch)
    argv, _, res = _launch(tmp_path / "ok", monkeypatch, repo, state, ViewSet(tools=RULES), plugin_dir=held)
    assert res.ok and argv != [] and not place.exists()
    monkeypatch.setattr(os, "access", lambda *a, **k: False)
    argv, _, res = _launch(tmp_path / "bad", monkeypatch, repo, state, ViewSet(tools=RULES), plugin_dir=held)
    assert not res.ok and res.error_kind == "refused" and res.text == "held_copy_unreadable"
    assert str(tmp_path) not in res.text and argv == [] and not place.exists()


def test_grd_ac15_a_judge_launched_where_no_state_root_can_be_found_gets_no_rule_and_no_crash(
        tmp_path: Path, repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # GRD-AC15 (GRD-B16): a working folder with no state root to find (outside git, the home folder) raises nothing
    from tempergraph.store import layout

    def nowhere(*a: Any, **k: Any) -> Path:
        raise layout.NotInRepository("no state root")

    monkeypatch.setattr(layout, "state_root_path", nowhere)
    state, _ = _state_fixture(repo)
    argv, _, res = _launch(tmp_path / "n", monkeypatch, repo, state, ViewSet(tools=RULES), session=False)
    assert res.ok and argv != [] and _denies(argv) == []


def test_grd_ac12_a_child_units_judge_keeps_its_own_threads_plugin_folders_in_place_and_in_a_worktree(
        tmp_path: Path, repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # GRD-AC12 (GRD-B13), task AC 2: the key of a child unit's judge holds a folder (`child/unit.1.judge`), so its
    # session folder is one level deeper; the thread is still found, so the own plugin folder
    # is named in a worktree, another thread's content is not, and in place the copy is named
    state, held = _state_fixture(repo)
    (held / ".registered-from").write_text(str(tmp_path / "registered"))  # the sidecar that marks a held folder
    other = state / "runs" / "w" / "other" / "content" / "pkg"
    write(other, ".claude-plugin/plugin.json", {"name": "pkg"})
    key = "child/unit.1.judge"
    (state / "runs" / "w" / "t" / "sessions" / "child").mkdir(parents=True, exist_ok=True)
    argv, _, _ = _launch(tmp_path / "wt", monkeypatch, tmp_path / "worktree", state, ViewSet(tools=RULES), key=key,
                         plugin_dir=held)
    assert _denies(argv) == [] and allowed(argv) == ["Read(./**)", read_rule(held)]
    argv, _, _ = _launch(tmp_path / "wt2", monkeypatch, tmp_path / "worktree", state, ViewSet(tools=RULES), key=key,
                         plugin_dir=other)
    assert allowed(argv) == ["Read(./**)"]
    argv, _, _ = _launch(tmp_path / "ip", monkeypatch, repo, state, ViewSet(tools=RULES), key=key, plugin_dir=held)
    assert _denies(argv) == [read_rule(state)]
    names = [r for r in allowed(argv) if r != "Read(./**)"]
    assert len(names) == 1 and str(state) not in names[0]  # the copy outside the state root, not the held folder
