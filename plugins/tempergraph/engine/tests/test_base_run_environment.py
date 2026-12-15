"""A command at the base gets the base checkout's source first: the engine's `PYTHONPATH` entries into the workspace or
the main checkout are repointed or left out, and a looping link is the one refusal (CRO-B8 to CRO-B11, CRO-AC8 to
CRO-AC11).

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
REASON = "not a base run: environment cannot be cleaned"
SHOW = "git show HEAD:README.md"
# prints the version of two modules and the `PYTHONPATH` it started with; its folder, not the checkout, leads `sys.path`
PROBE2 = (
    "import os, site\n"
    "if os.environ.get('PROBE_SITE'):\n"
    "    site.addsitedir(os.environ['PROBE_SITE'])\n"
    "try:\n"
    "    import shared\n"
    "    print('shared', shared.WHERE)\n"
    "except ImportError:\n"
    "    print('shared missing')\n"
    "try:\n"
    "    import only_ws\n"
    "    print('only_ws', only_ws.WHERE)\n"
    "except ImportError:\n"
    "    print('only_ws missing')\n"
    "print('PP=' + os.environ.get('PYTHONPATH', '<none>'))\n"
)
SEE = "python tools/probe2.py"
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
    (work / "lib").mkdir(exist_ok=True)
    (work / "lib" / "shared.py").write_text("WHERE = 'workspace'\n")  # the base commit holds its own version
    (work / "only_ws.py").write_text("WHERE = 'workspace'\n")  # a module the base commit lacks
    link = Path(plan["scratch"]) / "link"
    if not link.is_symlink():
        link.symlink_to(work / "pkg")
    loop = Path(plan["scratch"]) / "loop"
    if not loop.is_symlink():
        loop.symlink_to("loop")  # a link that points to itself
    site = Path(plan["scratch"]) / "site"
    site.mkdir(exist_ok=True)
    (site / "route.pth").write_text(f"{work}\n")
    table = {"<workdir>": str(work), "<main>": str(ctx.main_checkout), "<link>": str(link),
             "<scratch>": plan["scratch"], "<site>": str(site), "<loop>": str(loop)}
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
                        overlay=case.get("overlay", ()), python_path=case.get("python_path", ()))
            seen.append({"not_started": r.not_started, "refused": r.extra.get("refused"), "exit_code": r.exit_code,
                         "base_dir": str(ctx.base_checkout) if ctx.base_checkout else "",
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
    (repo / "tools").mkdir(exist_ok=True)
    (repo / "tools" / "probe2.py").write_text(PROBE2)
    (repo / "lib").mkdir(exist_ok=True)
    (repo / "lib" / "shared.py").write_text("WHERE = 'base'\n")
    subprocess.run(["git", "add", "probe.py", "tools", "lib"], cwd=repo, check=True)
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


def test_cro_ac8_a_looping_link_in_the_environment_is_the_one_call_that_is_not_a_base_run(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # CRO-AC8, AC 2: an entry that is a link that loops, with and without an overlay and a stored result; a path that
    # names the workspace is cleaned and starts
    cases = [
        {"cmd": SHOW, "reuse": True},  # 0: a stored result for the call
        {"cmd": SHOW, "reuse": True, "env": {"PYTHONPATH": "<loop>"}},  # 1: the stored result does not answer it
        {"cmd": SHOW, "env": {"PYTHONPATH": "<scratch>:<loop>"}},  # 2: one entry among others
        {"cmd": SHOW, "overlay": ["a1.txt"], "env": {"PYTHONPATH": "<loop>"}},  # 3: with an overlay
        {"cmd": SHOW, "reuse": True, "env": {"PYTHONPATH": "<workdir>"}},  # 4: into the workspace: answered
        {"cmd": SHOW, "env": {"PYTHONPATH": "<workdir>/pkg:<main>"}},  # 5: into both trees: starts
    ]
    seen = drive(repo, tmp_path, monkeypatch, cases, "E-1")
    assert seen[0]["started"] and seen[0]["exit_code"] == 0 and not seen[0]["not_started"]
    for i in (1, 2, 3):
        assert refused(seen[i]), json.dumps(seen[i])
    assert seen[4]["reused"] and not seen[4]["not_started"] and seen[4]["refused"] is None
    assert seen[5]["started"] and seen[5]["exit_code"] == 0 and seen[5]["refused"] is None and seen[5]["unchanged"]


def test_cro_ac10_an_entry_into_the_workspace_leads_to_the_base_checkouts_source(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # CRO-AC10, CRO-AC11, CRE-B7, AC 1, AC 2: route (i), an inherited variable that names the workspace, a folder of
    # it, the main checkout or a link into it. With `python_path` the command imports the base commit's module and
    # the run is a base run; with none each entry is repointed to the base checkout or left out, in order
    sys_pp = ["lib"]
    names = ("<workdir>", "<workdir>:<workdir>/lib", "<link>:<main>", "<workdir>/lib:<main>/lib")
    cases: list[dict[str, Any]] = [
        {"cmd": SEE, "python_path": sys_pp, "env": {"PYTHONPATH": value}} for value in names]
    cases += [
        {"cmd": SEE, "env": {"PYTHONPATH": "<scratch>/out:<workdir>/lib:<workdir>/nope"}},  # repointed, left out
        {"cmd": SEE, "env": {"PYTHONPATH": "<link>"}},  # a place the base lacks: no variable at all
        {"cmd": SEE, "python_path": sys_pp, "env": {"PYTHONPATH": "<scratch>/b:<workdir>/lib:<scratch>/a"}},
    ]
    seen = drive(repo, tmp_path, monkeypatch, cases, "E-4")
    for got in seen[:4]:
        assert got["at_base"] is True and got["refused"] is None and not got["not_started"] and got["started"], got
        assert got["exit_code"] == 0 and got["unchanged"], got
        assert "shared base" in got["tail"] and "only_ws missing" in got["tail"], got["tail"]
    scratch = str(tmp_path / "scratch")
    # the runner prints the folder it runs in (here the base checkout's) as `<workdir>`; the module cases above show
    # that no entry reaches the live workspace
    assert seen[4]["tail"].splitlines()[-1] == f"PP={scratch}/out:<workdir>/lib", seen[4]["tail"]
    assert "PP=<none>" in seen[5]["tail"], seen[5]["tail"]  # every entry left out, no `python_path`: no variable
    mixed = seen[6]["tail"].splitlines()[-1]  # the folders of `python_path` first, the others in their order
    assert mixed == f"PP=<workdir>/lib:{scratch}/b:<workdir>/lib:{scratch}/a", mixed
    assert all(got["exit_code"] == 0 and got["unchanged"] for got in seen)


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
    # CRO-AC9, AC 3, AC 1: the limit the overlay spec states (CRO-B9): an installed pointer (a `.pth` file in a folder the
    # command adds with `site.addsitedir`) and another variable that names the workspace are not read, so they start
    cases = [
        {"cmd": "python probe.py", "env": {"PROBE_SITE": "<site>"}},
        {"cmd": "python probe.py", "env": {"PROBE_DIR": "<workdir>"}},
    ]
    seen = drive(repo, tmp_path, monkeypatch, cases, "E-3")
    for got in seen:
        assert got["at_base"] is True and got["refused"] is None and not got["not_started"] and got["started"], got
        assert got["exit_code"] == 0 and "workspace" in got["tail"]  # the command reached the workspace's own file


def test_cro_ac11_a_path_file_that_leads_to_the_workspace_loads_the_base_commits_version(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # CRO-AC11, CRO-B11, AC 1, AC 3: route (ii), a `.pth` file in a site folder that lists the workspace. The engine does not
    # read it; a folder of `python_path` precedes the path file, so the base commit's version of a module both hold
    # loads (this passes at the base commit by that import order), and a module only the workspace holds still comes
    # from the workspace, which is the limit CRO-B11 states
    cases = [{"cmd": SEE, "python_path": ["lib"], "env": {"PROBE_SITE": "<site>", "PYTHONDONTWRITEBYTECODE": "1"}}]
    (got,) = drive(repo, tmp_path, monkeypatch, cases, "E-5")
    assert got["at_base"] is True and got["refused"] is None and not got["not_started"] and got["started"], got
    assert "shared base" in got["tail"] and "only_ws workspace" in got["tail"], got["tail"]
    assert got["unchanged"]
