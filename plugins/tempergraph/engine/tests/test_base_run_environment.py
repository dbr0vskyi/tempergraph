"""A command at the base is refused when the engine's `PYTHONPATH` leads into the workspace or the main checkout
(CRO-B8, CRO-B9, CRO-AC8, CRO-AC9).

Real runs: a fixture workflow whose gate's check asks for commands at the base and writes what it saw to a file named by
the environment (the check may run in a worker process). The check sets the engine's `PYTHONPATH` itself, in the
process that makes the calls, from the case it is given, because the workspace's path is known only once the run has
made it. Nothing here names a workflow.
"""

from __future__ import annotations

import dataclasses
import json
import os
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import CheckResult
from tempergraph.executors.standins import standin

from .test_check_repeat import spec_of, steps, writes
from .test_run import go, judge

CASES_ENV = "BRE_CASES"
REASON = "not a base run: environment reaches the workspace or main checkout"
SHOW = "git show HEAD:README.md"
PROBE = (
    "import os, site, sys\n"
    "if os.environ.get('PROBE_SITE'):\n"
    "    site.addsitedir(os.environ['PROBE_SITE'])\n"
    "if os.environ.get('PROBE_DIR'):\n"
    "    sys.path.insert(0, os.environ['PROBE_DIR'])\n"
    "import routed\n"
    "print(routed.WHERE)\n"
)


def snapshot(root: Path) -> dict[str, tuple[str, bytes | str, bool]]:
    """Every path of the tree: its kind, its bytes (or link target) and its executable bit; `.git` and caches included."""
    out: dict[str, tuple[str, bytes | str, bool]] = {}
    for dirpath, dirs, files in os.walk(root):
        for name in [*dirs, *files]:
            p = Path(dirpath) / name
            rel = str(p.relative_to(root))
            if p.is_symlink():
                out[rel] = ("link", os.readlink(p), False)
            elif p.is_file():
                out[rel] = ("file", p.read_bytes(), os.access(p, os.X_OK))
            else:
                out[rel] = ("dir", b"", False)
    return out


def substitute(text: str, table: dict[str, str]) -> str:
    for word, value in table.items():
        text = text.replace(word, value)
    return text


def observing(ctx: Any) -> CheckResult:
    """Runs each case of the environment's plan: sets the engine's variables, calls `ctx.run`, records what came back."""
    if getattr(ctx, "item", None) is not None:
        return CheckResult(result="PASS", evidence="item")
    plan = json.loads(os.environ[CASES_ENV])
    work = Path(ctx.workdir).resolve()
    (work / "pkg").mkdir(exist_ok=True)
    (work / "pkg" / "envmod.py").write_text("WHERE = 'workspace'\n")  # a changed file the base commit lacks
    (work / "routed.py").write_text("WHERE = 'workspace'\n")
    link = Path(plan["scratch"]) / "link"
    if not link.is_symlink():
        link.symlink_to(work / "pkg")
    site = Path(plan["scratch"]) / "site"
    site.mkdir(exist_ok=True)
    (site / "route.pth").write_text(f"{work}\n")
    table = {"<workdir>": str(work), "<main>": str(ctx.main_checkout), "<link>": str(link),
             "<scratch>": plan["scratch"], "<site>": str(site)}
    seen: list[dict[str, Any]] = []
    saved = dict(os.environ)
    try:
        for case in plan["cases"]:
            for name in ("PROBE_SITE", "PROBE_DIR"):
                os.environ.pop(name, None)
            if "PYTHONPATH" in saved:  # the suite's own entry (the engine's source) stays unless the case replaces it
                os.environ["PYTHONPATH"] = saved["PYTHONPATH"]
            else:
                os.environ.pop("PYTHONPATH", None)
            for name, value in case.get("env", {}).items():
                os.environ[name] = substitute(value, table)
            before = snapshot(work)
            checkout_before = ctx.base_checkout
            r = ctx.run(case["cmd"], at_base=case.get("at_base", True), reuse=case.get("reuse", False),
                        overlay=case.get("overlay", ()))
            seen.append({"not_started": r.not_started, "refused": r.extra.get("refused"), "exit_code": r.exit_code,
                         "reused": r.reused, "at_base": r.at_base, "started": bool(r.output_path),
                         "tail": r.tail, "unchanged": snapshot(work) == before,
                         "checkout": ctx.base_checkout != checkout_before})  # a call that made or moved a checkout
    finally:
        os.environ.clear()
        os.environ.update(saved)
    Path(plan["out"]).write_text(json.dumps(seen))
    return CheckResult(result="PASS", evidence="observed")


def drive(repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, cases: list[dict[str, Any]],
          task: str) -> list[dict[str, Any]]:
    out = tmp_path / f"seen-{task}.json"
    scratch = tmp_path / "scratch"
    scratch.mkdir(exist_ok=True)
    (repo / "probe.py").write_text(PROBE)
    subprocess.run(["git", "add", "probe.py"], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "probe"], cwd=repo, check=True)
    monkeypatch.setenv(CASES_ENV, json.dumps({"cases": cases, "out": str(out), "scratch": str(scratch)}))
    spec = dataclasses.replace(spec_of(observing), allow_commands=("pytest", "git show", "python"))
    ex = standin("claude", steps=steps(writes("a1.txt")), judges=[judge()] * 4)
    done = go(repo, ex, spec, task=task)
    assert out.exists(), f"the check wrote nothing: {done.exit_code} {done.message}"
    return json.loads(out.read_text())


def refused(got: dict[str, Any]) -> bool:
    return (got["not_started"] and got["refused"] == REASON and got["exit_code"] is None and not got["started"]
            and not got["reused"] and got["at_base"] is True and got["unchanged"] and not got["checkout"])


def test_cro_ac8_an_environment_that_reaches_the_workspace_or_main_checkout_is_not_a_base_run(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # CRO-AC8, AC 1: each route into the workspace or the main checkout, with and without an overlay, and a stored result
    import_it = "python -m envmod"
    cases = [
        {"cmd": SHOW, "reuse": True},  # 0: a stored result for the call, made before the environment leads inside
        {"cmd": SHOW, "reuse": True, "env": {"PYTHONPATH": "<workdir>"}},  # 1: the stored result does not answer it
        {"cmd": SHOW, "env": {"PYTHONPATH": "<workdir>/pkg"}},  # 2: a folder inside the workspace
        {"cmd": SHOW, "env": {"PYTHONPATH": "<workdir>/not-yet-made"}},  # 3: a folder that does not exist inside it
        {"cmd": SHOW, "env": {"PYTHONPATH": "<link>"}},  # 4: a link that leads into the workspace
        {"cmd": SHOW, "env": {"PYTHONPATH": "<main>"}},  # 5: the main checkout
        {"cmd": SHOW, "env": {"PYTHONPATH": "<scratch>:<workdir>"}},  # 6: one entry among others
        {"cmd": SHOW, "overlay": ["a1.txt"], "env": {"PYTHONPATH": "<workdir>"}},  # 7: with an overlay
        {"cmd": import_it, "env": {"PYTHONPATH": "<workdir>/pkg"}},  # 8: it would import a changed file
    ]
    seen = drive(repo, tmp_path, monkeypatch, cases, "E-1")
    assert seen[0]["started"] and seen[0]["exit_code"] == 0 and not seen[0]["not_started"]
    for i in range(1, 9):
        assert refused(seen[i]), json.dumps(seen[i])


def test_cro_ac8_other_environments_and_a_call_in_the_workspace_are_not_refused(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # CRO-AC8, AC 1: an outside, relative, empty or `~` entry, and no variable, start; the workspace call starts always
    outside = {"PYTHONPATH": "<scratch>"}
    cases: list[dict[str, Any]] = [
        {"cmd": SHOW},
        {"cmd": SHOW, "env": outside},
        {"cmd": SHOW, "env": {"PYTHONPATH": "pkg"}},
        {"cmd": SHOW, "env": {"PYTHONPATH": ""}},
        {"cmd": SHOW, "env": {"PYTHONPATH": "~/lib"}},
        {"cmd": SHOW, "env": {"PYTHONPATH": ":"}},
        {"cmd": SHOW, "overlay": ["a1.txt"], "env": outside},
        {"cmd": "git show HEAD:README.md", "at_base": False, "env": {"PYTHONPATH": "<workdir>"}},
        {"cmd": "git show HEAD:README.md", "at_base": False, "env": {"PYTHONPATH": "<main>"}},
        {"cmd": "git show HEAD:README.md", "at_base": False, "env": {"PYTHONPATH": "<link>"}},
    ]
    seen = drive(repo, tmp_path, monkeypatch, cases, "E-2")
    for i, got in enumerate(seen):
        assert not got["not_started"] and got["refused"] is None and got["exit_code"] == 0 and got["started"], (i, got)
        assert got["unchanged"] or i >= 7, (i, got)  # a call in the workspace may write its own output folder


def test_cro_ac9_a_route_the_engine_does_not_read_is_an_ordinary_base_run(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # CRO-AC9, AC 1: the limit the overlay spec states (CRO-B9): an installed pointer (a `.pth` file in a folder the
    # command adds with `site.addsitedir`) and another variable that names the workspace are not read, so they start
    cases = [
        {"cmd": "python probe.py", "env": {"PROBE_SITE": "<site>"}},
        {"cmd": "python probe.py", "env": {"PROBE_DIR": "<workdir>"}},
    ]
    seen = drive(repo, tmp_path, monkeypatch, cases, "E-3")
    for got in seen:
        assert got["at_base"] is True and got["refused"] is None and not got["not_started"] and got["started"], got
        assert got["exit_code"] == 0 and "workspace" in got["tail"]  # the command reached the workspace's own file
