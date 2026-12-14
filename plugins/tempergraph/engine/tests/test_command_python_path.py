"""The python path of a command run (CRE-B3, CRE-B4; CRE-AC2, CRE-AC3)."""

from __future__ import annotations

import os
import time
from pathlib import Path

import pytest

from tempergraph.run.checks import CheckContext

REASON = "python path outside the workspace"


def make(tmp_path: Path) -> CheckContext:
    ws = tmp_path / "ws"
    for d in ("a", "b"):
        (ws / d).mkdir(parents=True, exist_ok=True)
    (ws / "show.py").write_text("import os\nprint('PP=' + os.environ.get('PYTHONPATH', '<unset>'))\n")
    (ws / "a" / "marker_mod.py").write_text("VALUE = 'workspace'\n")
    (ws / "imp.py").write_text("import marker_mod\nprint('VALUE=' + marker_mod.VALUE)\n")
    return CheckContext(unit="u", workdir=ws, request={}, out_dir=tmp_path / "out",
                        allow=("python show.py", "python imp.py"), deadline_at=time.monotonic() + 120)


def printed(ctx: CheckContext, prefix: str, **kw: object) -> str:
    r = ctx.run("python show.py", **kw)  # type: ignore[arg-type]
    assert r.finished, r
    return next(ln for ln in Path(r.output_path).read_text().splitlines() if ln.startswith(prefix))[len(prefix):]


def test_cre_ac2_folders_come_first_then_the_engines_own(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # CRE-AC2
    ctx = make(tmp_path)
    a, b = str((ctx.workdir / "a").resolve()), str((ctx.workdir / "b").resolve())
    monkeypatch.delenv("PYTHONPATH", raising=False)
    assert printed(ctx, "PP=", python_path=["a", "b"]) == os.pathsep.join([a, b])
    monkeypatch.setenv("PYTHONPATH", "/opt/lib")
    assert printed(ctx, "PP=", python_path=["a", "b"]) == os.pathsep.join([a, b, "/opt/lib"])


def test_cre_ac2_a_module_of_the_workspace_wins_over_an_installed_copy(tmp_path: Path,
                                                                       monkeypatch: pytest.MonkeyPatch) -> None:
    # CRE-AC2
    ctx = make(tmp_path)
    other = tmp_path / "installed"
    other.mkdir()
    (other / "marker_mod.py").write_text("VALUE = 'installed'\n")
    monkeypatch.setenv("PYTHONPATH", str(other))
    r = ctx.run("python imp.py", python_path=["a"])
    assert "VALUE=workspace" in Path(r.output_path).read_text()
    r = ctx.run("python imp.py")
    assert "VALUE=installed" in Path(r.output_path).read_text()


def test_cre_ac3_a_path_outside_the_workspace_starts_nothing(tmp_path: Path) -> None:
    # CRE-AC3
    ctx = make(tmp_path)
    (tmp_path / "elsewhere").mkdir()
    (ctx.workdir / "link").symlink_to(tmp_path / "elsewhere", target_is_directory=True)
    for bad in (["/usr/lib"], ["../x"], ["missing"], ["link"], "a", ["a", "../x"]):
        r = ctx.run("python show.py", python_path=bad)
        assert r.not_started and r.extra["refused"] == REASON and r.exit_code is None, bad
        assert ctx.runs[-1] is r  # CRR-AC6: each refused call is a command of the check
    assert len(ctx.runs) == 6 and all(x.not_started for x in ctx.runs)


def test_cre_ac3_the_text_is_refused_first_and_an_existing_folder_starts(tmp_path: Path) -> None:
    # CRE-AC3
    ctx = make(tmp_path)
    r = ctx.run("rm -rf x", python_path=["../x"])
    assert r.not_started and r.extra["refused"] == "not declared"
    ok = ctx.run("python show.py", python_path=["a"])
    assert ok.finished and ok.exit_code == 0 and ctx.runs == [r, ok]  # CRR-AC6: the refused call is listed first
