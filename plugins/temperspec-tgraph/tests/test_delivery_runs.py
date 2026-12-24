"""Whole runs of the package at each delivery level (spec `delivery-level`, DLV-AC10 and DLV-AC11; engine specs
`finalizer-contract` FIN-B13, `friction-causes` FRC-AC3 and `run-settings-and-overrides` RST-AC5 and RST-AC6). Each case is a fixture
run through the engine's CLI with a stand-in executor, a local bare `origin` and a `gh` that is a script of the test:
nothing here reaches a code host. The run passes the outcome gate and the independent review, and its thread is handed
to the loop, whose child the test starts itself."""

from __future__ import annotations

import importlib
import io
import json
import os
import stat
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from tempergraph import detach
from tempergraph.catalog import Catalog
from tempergraph.cli.main import main
from tempergraph.constants import ExitCode
from tempergraph.executors.registry import Registry
from tempergraph.executors.standins import answer, standin
from tempergraph.improve import child
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.record import read_findings
from tempergraph.package.loader import load_package
from tempergraph.run.runner import RunSettings
from tempergraph.store.layout import run_dir, state_root_path

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
URL = "https://github.com/acme/tool/pull/12"


def _load(name: str) -> Any:
    here = str(ROOT / "tests")
    if here not in sys.path:
        sys.path.insert(0, here)  # the engine imports the module's check functions by name
    return importlib.import_module(name)


ors = _load("test_outcome_routing_run")


class Stand(ors.Stand):
    """The stand-in of the outcome-routing run, with every judgement MET: the outcome gate and the reviews pass."""

    def __init__(self) -> None:
        super().__init__("quick")

    def run_judge(self, req: Any, views: Any, sink: Any) -> Any:
        unit = str(self._enter("judge", req)["unit"])
        count = len(ors.re.findall(r"^\d+\. \[", req.prompt, ors.re.M)) if unit == "outcome" else max(
            len(SPEC.units[unit].gate.criteria), 1)
        rows = [{"n": i, "status": "MET", "evidence": "stand-in", "defect_in": None, "no_change": False}
                for i in range(1, count + 1)]
        text = "Reviewed.\n```json\n" + json.dumps({"criteria": rows, "gap": False, "confidence": 0.9}) + "\n```"
        return answer(text, tools=("Read",), session_id=f"j-{unit}-{len(self.sessions)}")


def _spec() -> Any:
    """The package's spec as `ors` builds it, with its own last stage and its declared outcomes kept."""
    import dataclasses

    return dataclasses.replace(ors._spec(), finalizer=SPEC.finalizer, finalizer_outcomes=SPEC.finalizer_outcomes)


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout


GH = """#!/bin/sh
case "$*" in
  "pr list"*) echo '[]' ;;
  "pr create"*) %s ;;
  *) exit 1 ;;
esac
"""


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A repository with a local bare `origin`, a `gh` on the path that opens pull request 12, and a user folder of
    the test's own with a loop child that only the test starts."""
    root = tmp_path / "repo"
    root.mkdir()
    bare = tmp_path / "origin.git"
    _git(tmp_path, "init", "-q", "--bare", "-b", "main", str(bare))
    for args in (("init", "-q", "-b", "main"), ("config", "user.email", "t@example.invalid"),
                 ("config", "user.name", "Test")):
        _git(root, *args)
    (root / "README.md").write_text("scratch\n", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "init")
    _git(root, "remote", "add", "origin", str(bare))
    _git(root, "push", "-q", "-u", "origin", "main")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    _gh(bin_dir, f"echo {URL}")
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    folder = tmp_path / "home" / ".tempergraph"
    monkeypatch.setenv("TEMPERGRAPH_HOME", str(folder))
    monkeypatch.setenv("TEMPERGRAPH_LOOP", "detached")
    monkeypatch.delenv("TEMPERGRAPH_AUTONOMY", raising=False)
    monkeypatch.setattr(detach, "start", lambda *a, **k: True)
    return root


def _gh(bin_dir: Path, create: str) -> None:
    path = bin_dir / "gh"
    path.write_text(GH % create, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR)


def _cli(repo: Path, stand: Any, *argv: str) -> tuple[int, Any, str]:
    registry = Registry()
    if stand is not None:
        registry.register(stand)
    out, err = io.StringIO(), io.StringIO()
    code = main(list(argv), catalog=Catalog(specs={SPEC.name: _spec()}), registry=registry, cwd=repo, out=out,
                err=err, run_settings=lambda **kw: RunSettings(sleep=lambda s: None, **kw), signals=({}, True))
    text = out.getvalue()
    try:
        return code, (json.loads(text) if text.strip() else None), err.getvalue()
    except ValueError:
        return code, text, err.getvalue()


def _run(repo: Path, task: str, *argv: str) -> tuple[Stand, int, Any]:
    stand = Stand()
    code, doc, err = _cli(repo, stand, "run", SPEC.name, "x", "--task-id", task, "--set", "code_mode.arm=single",
                          "--json", *argv)
    assert code in (ExitCode.FINISHED, ExitCode.PAUSED), err
    return stand, code, doc


def _records(repo: Path, task: str, kind: str) -> list[dict[str, Any]]:
    path = run_dir(state_root_path(repo), SPEC.name, task) / "run.jsonl"
    return [r for r in map(json.loads, path.read_text(encoding="utf-8").splitlines()) if r["kind"] == kind]


def _drain(home: Path) -> None:
    (path,) = sorted(child.tickets_dir(home).glob("*.json"))
    doc = json.loads(path.read_text(encoding="utf-8"))
    # PRP-AC17: at `propose` a ticket whose package root is inside this repository would make a git worktree and a
    # branch here, so the child drains it at `file`
    path.write_text(json.dumps({**doc, "review": "off", "autonomy": "file"}), encoding="utf-8")
    registry = Registry()
    registry.register(standin("claude", judges=[lambda req: answer("```json\n{\"findings\": []}\n```",
                                                                    session_id="loop")]))
    child.drain(registry=registry, host=lambda: MemoryCodeHost())


def _summaries(repo: Path, task: str) -> list[dict[str, Any]]:
    path = child.loop_log(repo / ".tempergraph", SPEC.name, task)
    assert path.exists(), "the thread was not handed to the loop"
    rows = map(json.loads, path.read_text(encoding="utf-8").splitlines())
    return [r for r in rows if r.get("kind") == "loop_summary"]


def _undelivered(repo: Path, task: str) -> list[str]:
    return [f["cause"] for f in read_findings(repo / ".tempergraph", SPEC.name, task)
            if f["cause"].startswith("finalizer_undelivered")]


def _ledger(repo: Path) -> list[dict[str, Any]]:
    rows = (state_root_path(repo) / "ledger.jsonl").read_text(encoding="utf-8").splitlines()
    return [r for r in map(json.loads, rows) if r.get("kind") == "run_segment"]


OUTCOMES = {"pull_request": "opened", "push": "pushed", "commit": "committed", "none": "left"}


@pytest.mark.parametrize("level", list(OUTCOMES))
def test_a_whole_run_at_each_level_ends_with_the_levels_outcome_and_is_handed_to_the_loop(
        world: Path, level: str) -> None:  # DLV-AC10, FIN-B13, AC 9
    task = f"d-{level.replace('_', '-')}"
    stand, code, doc = _run(world, task, "--set", f"settings.delivery={level}")
    assert code == ExitCode.FINISHED, doc
    outcome = OUTCOMES[level]
    assert any(s["kind"] == "step" and s["unit"] == "independent_review" for s in stand.sessions)
    gates = [g for g in _records(world, task, "gate") if g.get("unit") == "outcome"]
    assert gates and gates[-1]["token"] == "PROCEED", gates
    finalized = _records(world, task, "finalize")
    assert [f["outcome"] for f in finalized] == [outcome], finalized
    exit_doc = json.loads((run_dir(state_root_path(world), SPEC.name, task) / "exit.json").read_text(encoding="utf-8"))
    assert exit_doc["reason"] == outcome
    assert [r["reason"] for r in _ledger(world) if r.get("thread_id", f"{SPEC.name}/{task}").endswith(task)] == [outcome]
    _drain(Path(os.environ["TEMPERGRAPH_HOME"]))
    assert _summaries(world, task), "the loop made no summary for the thread"


def test_the_loop_makes_its_finding_in_exactly_the_five_cases(
        world: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # DLV-AC11, FRC-AC3, FRC-B3, AC 10
    home = Path(os.environ["TEMPERGRAPH_HOME"])
    bin_dir = tmp_path / "bin"
    found: dict[str, list[str]] = {}

    def case(name: str, level: str) -> None:
        stand, code, doc = _run(world, name, "--set", f"settings.delivery={level}")
        assert code == ExitCode.FINISHED, doc
        _drain(home)
        assert _summaries(world, name)
        found[name] = _undelivered(world, name)

    case("f-push", "push")
    case("f-commit", "commit")
    case("f-left", "none")
    _gh(bin_dir, "exit 0")  # the code host gives no url
    case("f-nourl", "pull_request")
    _gh(bin_dir, f"echo {URL}")
    hook = tmp_path / "origin.git" / "hooks" / "pre-receive"
    hook.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
    hook.chmod(hook.stat().st_mode | stat.S_IXUSR)
    case("f-refused", "pull_request")
    assert found == {"f-push": [], "f-commit": [], "f-left": [],
                     "f-nourl": ["finalizer_undelivered:pushed"], "f-refused": ["finalizer_undelivered:skipped"]}


def test_a_level_outside_the_four_is_refused_before_spend(world: Path) -> None:  # DLV-AC1, AC 7
    before = _tree(state_root_path(world)) if state_root_path(world).exists() else {}
    for extra in (("--check",), ()):
        code, doc, err = _cli(world, Stand(), "run", SPEC.name, "x", "--task-id", "bad", "--set",
                              "settings.delivery=publish", *extra)
        assert code == 2
        message = f"{doc}{err}"
        for level in OUTCOMES:
            assert level in message, message
    after = _tree(state_root_path(world)) if state_root_path(world).exists() else {}
    assert after == before
    code, _, err = _cli(world, Stand(), "run", SPEC.name, "x", "--task-id", "ok", "--set", "code_mode.arm=single",
                        "--set", "settings.delivery=push", "--check")
    assert code == 0, err


def test_a_level_given_on_resume_replaces_the_earlier_one(world: Path) -> None:
    # RST-AC5, RST-AC6, DLV-AC10, AC 7
    task = "s-replace"
    stand = Stand()
    code, doc, err = _cli(world, stand, "run", SPEC.name, "x", "--task-id", task, "--set", "code_mode.arm=single",
                          "--set", "settings.delivery=commit", "--pause-before", "code", "--json")
    assert code == ExitCode.PAUSED, err
    code, _, err = _cli(world, stand, "resume", SPEC.name, task, "--decision", "proceed", "--set",
                        "settings.delivery=none")
    assert code == ExitCode.FINISHED, err
    (finalized,) = _records(world, task, "finalize")
    assert finalized["outcome"] == "left", finalized


def test_the_package_docs_choose_the_level_with_set_and_record_the_open_need_once() -> None:  # AC 8, AC 9
    flag = "--" + "deliv" + "ery"
    docs = [ROOT / "README.md", ROOT / "docs" / "specs" / "delivery-level.spec.md", ROOT / "changes" / "0.5.0.json"]
    for path in docs:
        text = path.read_text(encoding="utf-8")
        assert "--set settings.delivery=" in text, path
        assert flag not in text, path
    assert "ROP-B" + "16" not in docs[1].read_text(encoding="utf-8")
    assert json.loads(docs[2].read_text(encoding="utf-8"))["version"] == "0.5.0"
    paragraphs = docs[0].read_text(encoding="utf-8").split("\n\n")
    assert len([p for p in paragraphs if "short argument" in p and "status" in p]) == 1


def _tree(root: Path) -> dict[str, bytes]:
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}
