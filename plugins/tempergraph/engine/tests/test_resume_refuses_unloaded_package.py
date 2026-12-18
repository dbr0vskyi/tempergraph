"""`resume` of a workflow whose package needs a newer engine is refused before any session (PEM-B10, DUR-B23)."""

from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any

from tempergraph.cli.main import main
from tempergraph.constants import ENGINE_VERSION, ExitCode
from tempergraph.executors.registry import Registry
from tempergraph.executors.standins import ScriptedExecutor, standin
from tempergraph.package import registry as reg
from tempergraph.store.layout import state_root_path

from .conftest import hash_tree
from .fixtures.packages import minimal_package, write
from .test_run import DRAFT, judge

ABOVE = "99.0.0"
NAME = "release-notes"


def cli(repo: Path, ex: ScriptedExecutor | None, *argv: str) -> tuple[int, str, str]:
    registry = Registry()
    if ex is not None:
        registry.register(ex)
    out, err = io.StringIO(), io.StringIO()
    code = main(list(argv), registry=registry, cwd=repo, out=out, err=err)
    return code, out.getvalue(), err.getvalue()


def state(root: Path, **doc: Any) -> None:
    base = json.loads((root / "tempergraph.json").read_text(encoding="utf-8"))
    base.pop("min_engine", None)
    write(root, "tempergraph.json", {**base, **doc})


def paused(repo: Path, tmp_path: Path) -> Path:
    root = minimal_package(tmp_path / "pkg", NAME)
    reg.write_entries([{"name": NAME, "kind": "local", "path": str(root), "state": "ok", "engine_pin": None,
                        "installed_into": [], "registered_at": "2026-11-01T00:00:00Z"}])
    ex = standin("claude", steps=[], judges=[])
    code, _, err = cli(repo, ex, "run", NAME, "v1.2", "--task-id", "T-1", "--pause-before", "draft")
    assert code == ExitCode.PAUSED, err
    return root


def test_resume_refuses_a_too_new_package_and_changes_nothing(repo: Path, tmp_path: Path) -> None:
    """PEM-AC10, DUR-AC23, AC 5, AC 6, AC 7: exit 1, the workflow and both versions named, no session, nothing
    written; another reason keeps its text; the engine's own version resumes."""
    root = paused(repo, tmp_path)
    original = json.loads((root / "tempergraph.json").read_text(encoding="utf-8"))
    state(root, min_engine=ABOVE)
    before = hash_tree(state_root_path(repo))
    ex = standin("claude", steps=[DRAFT], judges=[judge(), judge()])
    code, out, err = cli(repo, ex, "resume", NAME, "T-1", "--decision", "proceed")
    assert code == 1 and out == ""
    assert err.startswith(f"{NAME}:") and ABOVE in err and ENGINE_VERSION in err and "tempergraph update" in err
    assert "unchanged" in err and "resume" in err
    assert ex.calls == []
    assert hash_tree(state_root_path(repo)) == before

    # another reason for not loading keeps its own text and exit 1
    write(root, "tempergraph.json", "{not json")
    code, _, err = cli(repo, ex, "resume", NAME, "T-1", "--decision", "proceed")
    assert code == 1 and "unchanged" not in err and ex.calls == []
    assert hash_tree(state_root_path(repo)) == before

    # the engine's own version lets the same resume start its session
    write(root, "tempergraph.json", original)
    state(root, min_engine=ENGINE_VERSION)
    fresh = standin("claude", steps=[DRAFT] * 4, judges=[judge()] * 8)
    cli(repo, fresh, "resume", NAME, "T-1", "--decision", "proceed")
    assert fresh.calls != []


def test_resume_of_a_finished_thread_of_a_too_new_package_exits_1(repo: Path, tmp_path: Path) -> None:
    """PEM-AC10, AC 5: a finished thread is refused with exit 1, not 2, and nothing is written."""
    root = minimal_package(tmp_path / "pkg", NAME)
    reg.write_entries([{"name": NAME, "kind": "local", "path": str(root), "state": "ok", "engine_pin": None,
                        "installed_into": [], "registered_at": "2026-11-01T00:00:00Z"}])
    def writes_notes(req: Any) -> Any:
        (Path(req.workdir) / "notes.md").write_text("Release notes\n", encoding="utf-8")
        return DRAFT

    ex = standin("claude", steps=[writes_notes] * 4, judges=[judge()] * 8)
    code, _, err = cli(repo, ex, "run", NAME, "v1.2", "--task-id", "T-1")
    assert code == ExitCode.FINISHED, err
    state(root, min_engine=ABOVE)
    before = hash_tree(state_root_path(repo))
    code, out, err = cli(repo, None, "resume", NAME, "T-1")
    assert code == 1 and out == "" and ABOVE in err and ENGINE_VERSION in err and "unchanged" in err
    assert hash_tree(state_root_path(repo)) == before


def test_resume_of_a_package_with_no_min_engine_starts_its_session(repo: Path, tmp_path: Path) -> None:
    """PEM-AC10, AC 7: a package that states no `min_engine` is not refused."""
    root = paused(repo, tmp_path)
    state(root)
    fresh = standin("claude", steps=[DRAFT] * 4, judges=[judge()] * 8)
    cli(repo, fresh, "resume", NAME, "T-1", "--decision", "proceed")
    assert fresh.calls != []


def test_resume_of_a_thread_with_no_such_id_of_a_too_new_package_exits_1(repo: Path, tmp_path: Path) -> None:
    """PEM-AC10: exit 1, not 2, whatever the thread id."""
    root = paused(repo, tmp_path)
    state(root, min_engine=ABOVE)
    code, _, err = cli(repo, None, "resume", NAME, "T-9")
    assert code == 1 and ABOVE in err and "tempergraph update" in err
