"""A short command runs first and its failure holds back the long commands of its folder (VCG-B13 to VCG-B16).

The stand-in runner of the scratch repository takes a label and, for a second run, test names, and records each start in
a log outside the repository. A label listed in `failing.txt` fails that test; one in `flaky.txt` passes by name."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

import pytest
import test_code_base as tcb
from tempergraph.run.checks import run_check

QUICK = "python runner.py quick"
SLOW = "python runner.py slow"
OTHER = "python runner.py other"
THERE = "cd b && python runner.py slow"  # the other folder holds its own copy of the runner
LOG = "TG_RF_LOG"
RUNNER = '''import json, os, pathlib, sys

here = pathlib.Path(__file__).parent


def read(name):
    path = here / name
    return path.read_text().split() if path.exists() else []


label, names = sys.argv[1], sys.argv[2:]
with open(os.environ["TG_RF_LOG"], "a") as fh:
    fh.write(json.dumps({"label": label, "names": names, "folder": pathlib.Path.cwd().name}) + "\\n")
failing = [ln.split(":")[1] for ln in read("failing.txt") if ln.split(":")[0] == label]
failed = [n for n in failing if not (names and n in read("flaky.txt"))]
for n in failed:
    print(f"FAILED {n}")
print(f"{len(failed)} failed, 1 passed")
sys.exit(1 if failed else 0)
'''


@pytest.fixture(autouse=True)
def _env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("PATH", f"{Path(sys.executable).parent}{os.pathsep}{os.environ.get('PATH', '')}")
    monkeypatch.setenv(LOG, str(tmp_path / "starts.jsonl"))


def _commit(root: Path, message: str) -> None:
    tcb._git(root, "add", "-A")
    tcb._git(root, "commit", "-q", "-m", message)


def repository(tmp_path: Path, commands: list[str], *, failing: str = "", flaky: str = "", base_failing: str = "",
               need_not_run: bool = False) -> tuple[Path, str]:
    """The scratch repository of the `1-done` fixture whose plan lists `commands`."""
    root = tmp_path / "repo"
    root.mkdir()
    tcb._git(root, "init", "-q", "-b", "main")
    entry = {"exit_codes": [1], "pattern": r"\b[1-9]\d* failed\b", "names": r"^FAILED (.+)$",
             "run_named": "{command} quick {names}"}  # only the quick command ever fails
    doc = {"schema_version": 1, "commands": ["python"], "run_first": [QUICK], "long_commands": [SLOW],
           "test_file_commands": ["python runner.py"], "test_file_failures": {"python runner.py": entry}}
    for name, body in {"runner.py": RUNNER, "failing.txt": base_failing, "b/runner.py": RUNNER, "README.md": "base\n",
                       "tempergraph.commands.json": json.dumps(doc),
                       "quick": ""}.items():  # a further word of the run-first command must be a file (RCM-B22)
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(body, encoding="utf-8")
    _commit(root, "base")
    base = tcb._git(root, "rev-parse", "HEAD").strip()
    for f in sorted(p for p in tcb.DONE.rglob("*") if p.is_file()):
        target = root / f.relative_to(tcb.DONE)
        target.parent.mkdir(parents=True, exist_ok=True)
        text = f.read_text()
        if f.name == "phases.md":
            listed = "".join(f"- `{c}`\n" for c in commands)
            text = text.replace("- `git --version`\n", listed, 1)
            if need_not_run:
                text = text.replace(listed, listed + "\nThe long command need not run.\n")
        if f.name == "code_report.md" and need_not_run:
            text += "\nThe long command need not run.\n"
        target.write_text(text.replace("`git --version`", f"`{commands[0]}`"))
    (root / "failing.txt").write_text(failing, encoding="utf-8")
    (root / "flaky.txt").write_text(flaky, encoding="utf-8")
    _commit(root, "the code step")
    return root, base


def starts(tmp_path: Path) -> list[str]:
    """The commands started, without second runs by name and without the runs of the plan's test files."""
    return [_command(r) for r in _rows(tmp_path) if not r["names"] and not r["label"].startswith("tests/")]


def proofs(tmp_path: Path) -> list[str]:
    return [r["label"] for r in _rows(tmp_path) if r["label"].startswith("tests/")]


def _rows(tmp_path: Path) -> list[dict[str, Any]]:
    path = tmp_path / "starts.jsonl"
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


def _command(row: dict[str, Any]) -> str:
    return THERE if row["folder"] == "b" else f"python runner.py {row['label']}"


def gate(tmp_path: Path, commands: list[str], **kw: Any) -> Any:
    root, base = repository(tmp_path, commands, **kw)
    res, _ = run_check(tcb.GATE, tcb._ctx(root, base))
    return res


def statuses(res: Any, criterion: str) -> set[str]:
    return {str(f.status) for f in res.findings if f.criterion == criterion}


@pytest.mark.parametrize("listed", [[SLOW], [SLOW, QUICK], [QUICK, SLOW]])
def test_vcg_ac15_the_run_first_command_runs_once_before_the_long_one(tmp_path: Path, listed: list[str]) -> None:
    # VCG-AC15, AC 6, AC 9
    res = gate(tmp_path, listed)
    assert starts(tmp_path) == [QUICK, SLOW], res.evidence


def test_vcg_ac15_no_long_command_of_the_folder_starts_no_unlisted_run_first(tmp_path: Path) -> None:
    # VCG-AC15, AC 6, AC 9
    res = gate(tmp_path, [OTHER, THERE])
    assert starts(tmp_path) == [OTHER, THERE], res.evidence


@pytest.mark.parametrize("base_failing", ["", "quick:alpha\n"], ids=["caused", "environmental"])
def test_vcg_ac16_a_failed_run_first_command_holds_back_the_long_one(tmp_path: Path, base_failing: str) -> None:
    # VCG-AC16, AC 6
    res = gate(tmp_path, [SLOW, THERE], failing="quick:alpha\n", base_failing=base_failing)
    assert SLOW not in starts(tmp_path) and THERE in starts(tmp_path) and proofs(tmp_path) == [], res.evidence
    for criterion in ("ts-code-proof", "ts-code-without", "ts-code-covered"):
        assert statuses(res, criterion) == {"n_a"}, (criterion, res.evidence)
    assert not set(res.facts) & set(tcb.checks.verification.list_facts([SLOW])), res.facts
    assert "Base proof:" not in res.evidence


@pytest.mark.parametrize("failing, flaky", [("", ""), ("quick:alpha\n", "alpha")], ids=["passes", "passes-again"])
def test_vcg_ac16_a_passing_run_first_command_lets_the_long_one_start(tmp_path: Path, failing: str,
                                                                     flaky: str) -> None:
    # VCG-AC16, AC 6
    res = gate(tmp_path, [SLOW], failing=failing, flaky=flaky)
    assert SLOW in starts(tmp_path) and "pass" in statuses(res, "ts-code-verify"), res.evidence


@pytest.mark.parametrize("need_not_run", [False, True])
def test_vcg_ac17_the_evidence_says_the_long_command_was_held_back(tmp_path: Path, need_not_run: bool) -> None:
    # VCG-AC17, AC 6
    res = gate(tmp_path, [SLOW], failing="quick:alpha\n", need_not_run=need_not_run)
    lines = res.evidence.splitlines()
    assert f"`{SLOW}`: not run" in lines, res.evidence
    (line,) = [ln for ln in lines if "run-first command of their folder failed" in ln]
    assert f"`{QUICK}`" in line and SLOW not in starts(tmp_path), res.evidence


def test_vcg_ac17_a_passing_run_first_command_adds_no_line(tmp_path: Path) -> None:
    # VCG-AC17, AC 6
    res = gate(tmp_path, [SLOW])
    assert "run-first command" not in res.evidence, res.evidence


def test_vcg_ac18_an_unlisted_failing_run_first_command_fails_the_verification(tmp_path: Path) -> None:
    # VCG-AC18, AC 6
    res = gate(tmp_path, [SLOW], failing="quick:alpha\n")
    failed = [f for f in res.findings if f.criterion == "ts-code-verify" and f.status == "fail"]
    assert [f.place for f in failed] == [QUICK], res.evidence


def test_vcg_ac18_the_outcome_check_reuses_it_and_accepts_the_list(tmp_path: Path) -> None:
    # VCG-AC18, AC 6
    root, base = repository(tmp_path, [SLOW])
    store = tmp_path / "command_runs.jsonl"
    code, _ = run_check(tcb.GATE, tcb._ctx(root, base, store=store))
    before = starts(tmp_path)
    ctx = tcb._ctx(root, base, store=store)
    ctx.unit, ctx.facts = "outcome", {"code": dict(code.facts)}
    res = tcb.checks.outcome_check(ctx)
    assert starts(tmp_path) == before == [QUICK, SLOW], res.evidence
    assert "fail" not in statuses(res, "ts-verify"), res.evidence


@pytest.mark.parametrize("earlier", ["passed", "left-to-gate"])
def test_ts_code_leftrun_a_held_back_long_command_is_not_started_by_the_gate(tmp_path: Path, earlier: str) -> None:
    # ts-code-leftrun, ts-code-rerun, AC 6
    root, base = repository(tmp_path, [SLOW])
    store = tmp_path / "command_runs.jsonl"
    left = tcb._run(SLOW, None, at_base=False, not_started=True, left_to_gate=True)
    first = tcb._ctx(root, base, store=store, script={(SLOW, False): left} if earlier == "left-to-gate" else None)
    first.preview = earlier == "left-to-gate"
    run_check(tcb.GATE, first)
    before = starts(tmp_path).count(SLOW)
    (root / "failing.txt").write_text("quick:alpha\n", encoding="utf-8")
    _commit(root, "a change")
    res, _ = run_check(tcb.GATE, tcb._ctx(root, base, store=store))
    assert starts(tmp_path).count(SLOW) == before, res.evidence
    assert "fail" in statuses(res, "ts-code-verify"), res.evidence
