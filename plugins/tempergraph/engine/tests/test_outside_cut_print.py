"""`logs --kind check` prints the line of an outside call cut at its bound beside the command's output (OSS-B4; OSS-AC5)."""

from __future__ import annotations

import json
from pathlib import Path

from tempergraph.store.layout import run_dir, state_root_path

from .test_cli import cli

THREAD = "demo/T-1"
CUT = "outside source ci ended at its bound: given 300 s, usual time 300 s, used 301 s"
CUT_NONE = "outside source ci ended at its bound: given 300 s, usual time not known, used 301 s"


def _check_folder(repo: Path) -> Path:
    d = run_dir(state_root_path(repo), "demo", "T-1")
    d.mkdir(parents=True, exist_ok=True)
    rec = {"seq": 1, "kind": "run_started", "ts": "2026-12-01T10:00:00Z", "segment": 0}
    (d / "run.jsonl").write_text(json.dumps(rec) + "\n", encoding="utf-8")
    out = d / "checks" / "a" / "1"
    out.mkdir(parents=True)
    (out / "1.out").write_text("collected 12 items\n12 passed\n", encoding="utf-8")
    return out


def _lines(repo: Path) -> list[str]:
    code, text, err = cli(repo, None, "logs", THREAD, "--kind", "check", "--session", "a.1")
    assert code == 0, err
    return str(text).splitlines()


def test_oss_ac5_logs_check_prints_the_cut_line_beside_the_output_of_the_command(repo: Path) -> None:
    """OSS-AC5, AC 3: a cut call prints its line (source, given, usual time or none, used) beside the command's
    output; an answered call and a call left `not asked` print no such line."""
    out = _check_folder(repo)
    (out / "1.outside.note").write_text(CUT + "\n", encoding="utf-8")
    lines = _lines(repo)
    assert "12 passed" in lines
    assert CUT in lines
    assert lines.index("12 passed") < lines.index(CUT)
    assert sum("ended at its bound" in ln for ln in lines) == 1

    (out / "1.outside.note").write_text(CUT_NONE + "\n", encoding="utf-8")
    lines = _lines(repo)
    assert CUT_NONE in lines and "12 passed" in lines

    (out / "1.outside.note").unlink()  # an answered call or a call left `not asked` writes no note
    lines = _lines(repo)
    assert lines == ["collected 12 items", "12 passed"]
