"""The environment of a command run (CRE-B1, CRE-B2; CRE-AC1)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from tempergraph.run.commands import ResolvedCommand, run_command

SCRIPT = "import os\nfor k, v in sorted(os.environ.items()):\n    print(f'{k}={v}')\n"


def listed(tmp_path: Path) -> dict[str, str]:
    (tmp_path / "env.py").write_text(SCRIPT)
    cmd = ResolvedCommand(argv=(sys.executable, "env.py"), prefix=sys.executable)
    run = run_command(cmd, tmp_path, tmp_path / "out" / "1.out", 60)
    assert run.finished
    lines = Path(run.output_path).read_text().splitlines()
    return dict(ln.split("=", 1) for ln in lines if "=" in ln)


def test_cre_ac1_credentials_are_left_out_and_prompts_are_off(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # CRE-AC1
    for name in ("GITHUB_TOKEN", "db_password", "My_Secret", "API_KEY_X"):
        monkeypatch.setenv(name, "x")
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("GIT_TERMINAL_PROMPT", "1")
    monkeypatch.delenv("GH_PROMPT_DISABLED", raising=False)
    got = listed(tmp_path)
    assert "HOME" in got
    assert not {"GITHUB_TOKEN", "db_password", "My_Secret", "API_KEY_X"} & set(got)
    assert got["GIT_TERMINAL_PROMPT"] == "0" and got["GH_PROMPT_DISABLED"] == "1"
