"""The code gate runs the failing tests of a command a second time by name (FTC-B7 to FTC-B10).

The stand-in runner of the scratch repository takes test names, records each start in a log outside the repository and
reads the gate's and the base's own name files, so a run at the base commit sees the base's. `stand` builds the
repository; the other second-run and base-run tests use it."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

import pytest
import test_code_base as tcb
from tempergraph.run.checks import run_check

CMD = "python runner.py"
NAMES = r"^FAILED (.+)$"
DECLARED = {"exit_codes": [1], "pattern": r"\b[1-9]\d* failed\b", "names": NAMES, "run_named": "{command} {names}"}
LOG = "TG_FTS_LOG"
RUNNER = '''import json, os, pathlib, sys

here = pathlib.Path(__file__).parent


def read(name):
    path = here / name
    return [ln for ln in path.read_text().splitlines() if ln] if path.exists() else []


names = [a for a in sys.argv[1:] if a != "--strict"]
strict = "--strict" in sys.argv[1:]
with open(os.environ["TG_FTS_LOG"], "a") as fh:
    fh.write(json.dumps({"names": names, "side": (here / "side.txt").read_text()}) + "\\n")
if names and (here / "named.txt").exists():  # what the runner says when it is given names
    print((here / "named.txt").read_text())
    sys.exit(int((here / "named_code.txt").read_text()))
failing = read("failing.txt") + (read("strict.txt") if strict else [])
ran = [n for n in names if n in read("tests.txt")] if names else failing
if names and not ran:
    print("no tests ran in 0.01s")
    sys.exit(4)
failed = [n for n in ran if n in failing and not (names and n in read("flaky.txt"))]
for n in failed:
    print(f"FAILED {n}")
print(read("extra.txt")[0] if read("extra.txt") else "")
print(f"{len(failed)} failed, {len(ran) - len(failed)} passed")
sys.exit(int((here / "code.txt").read_text()) if failed else 0)
'''


@pytest.fixture(autouse=True)
def _env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("PATH", f"{Path(sys.executable).parent}{os.pathsep}{os.environ.get('PATH', '')}")
    monkeypatch.setenv(LOG, str(tmp_path / "starts.jsonl"))


def text(names: list[str]) -> str:
    return "".join(f"{n}\n" for n in names)


def repository(tmp_path: Path, failing: list[str], *, flaky: list[str] | None = None,
               base: list[str] | None = None, tests: list[str] | None = None, base_tests: list[str] | None = None,
               entry: dict[str, Any] | None = DECLARED, extra: dict[str, str] | None = None,
               command: str = CMD, declaration: dict[str, Any] | None = None,
               base_files: dict[str, str] | None = None, listed: str | None = None) -> tuple[Path, str]:
    """The scratch repository of the `1-done` fixture with the stand-in runner. `base` names the tests that fail at the
    base commit and `base_tests` the tests it holds; `failing`, `flaky` and `tests` are the gate's. `listed` is the
    command under `test_file_commands`, when it is not the verification command `command`."""
    root = tmp_path / "repo"
    root.mkdir()
    tcb._git(root, "init", "-q", "-b", "main")
    doc: dict[str, Any] = {"schema_version": 1, "commands": ["python"], **(declaration or {})}
    if entry is not None:
        doc.update(test_file_commands=[listed or command], test_file_failures={listed or command: entry})
    held = base_tests if base_tests is not None else sorted(set(failing) | set(base or []))
    files = {"runner.py": RUNNER, "side.txt": "base", "failing.txt": text(base or []), "tests.txt": text(held),
             "code.txt": "1", "tempergraph.commands.json": json.dumps(doc), **(base_files or {})}
    for name, body in files.items():
        (root / name).write_text(body, encoding="utf-8")
    (root / "README.md").write_text("base readme\n")
    tcb._git(root, "add", "-A")
    tcb._git(root, "commit", "-q", "-m", "base")
    base_commit = tcb._git(root, "rev-parse", "HEAD").strip()
    for f in sorted(p for p in tcb.DONE.rglob("*") if p.is_file()):
        target = root / f.relative_to(tcb.DONE)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(f.read_text().replace("`git --version`", f"`{command}`"))
    gate = {"side.txt": "gate", "failing.txt": text(failing), "flaky.txt": text(flaky or []),
            "tests.txt": text(tests if tests is not None else failing), **(extra or {})}
    for name, body in gate.items():
        (root / name).write_text(body, encoding="utf-8")
    tcb._git(root, "add", "-A")
    tcb._git(root, "commit", "-q", "-m", "the code step")
    return root, base_commit


def starts(tmp_path: Path) -> list[tuple[str, list[str]]]:
    """Each start of the runner for the verification command, as `(side, names)`; the runs of the plan's test files
    (the proofs at the base) are not starts of the command."""
    path = tmp_path / "starts.jsonl"
    rows = [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []
    return [(r["side"], r["names"]) for r in rows if not any(n.startswith("tests/") for n in r["names"])]


def gate(tmp_path: Path, failing: list[str], **kw: Any) -> Any:
    """The code gate's result for the repository of `repository`."""
    root, base = repository(tmp_path, failing, **kw)
    res, _ = run_check(tcb.GATE, tcb._ctx(root, base))
    return res


def verdicts(res: Any) -> list[str]:
    return [str(f.status) for f in res.findings if f.criterion == "ts-code-verify"]


def by_name(tmp_path: Path) -> list[list[str]]:
    return [names for side, names in starts(tmp_path) if names and side == "gate"]


def test_ftc_ac7_a_failing_test_is_run_once_more_by_name_and_nothing_else(tmp_path: Path) -> None:
    # FTC-AC7, AC 2, AC 9
    gate(tmp_path, ["alpha"])
    assert [s for s in starts(tmp_path) if s[0] == "gate"] == [("gate", []), ("gate", ["alpha"])]


@pytest.mark.parametrize("failing, entry, extra", [
    ([f"t{i}" for i in range(11)], DECLARED, None),  # more than 10
    (["a b"], DECLARED, None),  # a name with a space
    (["-k"], DECLARED, None),  # a leading dash
    (["a;b"], DECLARED, None),  # a shell character
    (["alpha"], {k: v for k, v in DECLARED.items() if k != "pattern"},  # ran no test, so it counts none
     {"extra.txt": "collected 0 items", "runner.py": RUNNER.replace(
         'print(f"{len(failed)} failed, {len(ran) - len(failed)} passed")', "pass")}),
    (["alpha"], DECLARED, {"code.txt": "3"}),  # another exit code than a failed test's
    (["alpha"], {"names": NAMES, "run_named": "{command} {names}"}, None),  # no declared end
], ids=["eleven", "space", "dash", "shell", "no-test", "exit-code", "no-end"])
def test_ftc_ac7_no_run_by_name(tmp_path: Path, failing: list[str], entry: dict[str, Any],
                                extra: dict[str, str] | None) -> None:
    # FTC-AC7, AC 2, AC 9: the command is compared whole instead
    res = gate(tmp_path, failing, entry=entry, extra=extra)
    assert by_name(tmp_path) == [] and "fail" in verdicts(res), res.evidence


def test_ftc_ac19_a_command_with_an_option_that_fails_a_test_is_compared_whole(tmp_path: Path) -> None:
    # FTC-AC19, AC 2: under `--strict` `alpha` fails every time; a run by name would drop the option
    res = gate(tmp_path, [], tests=["alpha"], base_tests=["alpha"], extra={"strict.txt": "alpha\n"},
               command=f"{CMD} --strict", listed=CMD)
    assert by_name(tmp_path) == [], starts(tmp_path)
    assert [n for side, n in starts(tmp_path) if side == "base"] == [[]], starts(tmp_path)
    assert "fail" in verdicts(res) and not res.environmental, res.evidence


def test_ftc_ac8_a_command_whose_only_failing_test_passes_the_second_run_passes(tmp_path: Path) -> None:
    # FTC-AC8, AC 3, AC 9, ts-code-verify
    res = gate(tmp_path, ["alpha"], flaky=["alpha"])
    assert verdicts(res) and set(verdicts(res)) == {"pass"}, res.evidence
    assert not res.environmental and ("base", []) not in starts(tmp_path)
    assert not [n for side, n in starts(tmp_path) if side == "base"], starts(tmp_path)


def test_ftc_ac8_a_test_that_fails_twice_keeps_the_command_from_passing(tmp_path: Path) -> None:
    # FTC-AC8, AC 3, AC 9
    res = gate(tmp_path, ["alpha", "bravo"], flaky=["alpha"])
    assert "fail" in verdicts(res), res.evidence


def test_ftc_ac9_a_passed_test_is_named_apart_from_the_failing_one(tmp_path: Path) -> None:
    # FTC-AC9
    res = gate(tmp_path, ["alpha", "bravo"], flaky=["alpha"])
    lines = res.evidence.splitlines()
    passed = next(ln for ln in lines if "failed once and passed once" in ln and ln.startswith("`"))
    assert "alpha" in passed and "bravo" not in passed, res.evidence
    failing = next(ln for ln in lines if "failing at the gate:" in ln)
    assert "bravo" in failing and "alpha" not in failing, res.evidence
    fail = next(f for f in res.findings if f.criterion == "ts-code-verify" and f.status == "fail")
    assert "alpha" not in fail.fix and "alpha" not in fail.message, fail
    assert any(f.status == "pass" and "alpha" in f.message for f in res.findings if f.criterion == "ts-code-verify")


def test_ftc_ac9_seven_passed_again_name_five_and_count_two(tmp_path: Path) -> None:
    # FTC-AC9
    seven = [f"zq{i}" for i in range(7)]
    res = gate(tmp_path, seven, flaky=seven)
    line = next(ln for ln in res.evidence.splitlines() if "failed once and passed once" in ln)
    assert [n for n in seven if n in line] == seven[:5] and "and 2 others" in line, res.evidence


# a command and test ids as long as a repository's own: a finding's message holds 200 characters
LONG_CMD = "python " + "./" * 30 + "runner.py"
LONG = [f"tests/test_failing_test_second_run.py::test_a_command_whose_only_failing_test_passes_the_second_run_{i}"
        for i in range(7)]


def naming(res: Any) -> list[str]:
    """The messages of the passing findings of the command's criterion that name tests passed on the second run."""
    return [str(f.message) for f in res.findings
            if f.criterion == "ts-code-verify" and f.status == "pass" and "failed once and passed once" in f.message]


@pytest.mark.parametrize("still_failing", [[], ["bravo"]], ids=["all-passed", "one-fails"])
def test_ftc_ac9_the_finding_names_a_long_test_id_of_a_long_command_whole(tmp_path: Path,
                                                                          still_failing: list[str]) -> None:
    # FTC-AC9
    res = gate(tmp_path, [LONG[0], *still_failing], flaky=[LONG[0]], command=LONG_CMD)
    assert any(LONG[0] in m for m in naming(res)), [f.message for f in res.findings]


def test_ftc_ac9_the_findings_name_five_of_seven_long_test_ids_in_order_and_count_two(tmp_path: Path) -> None:
    # FTC-AC9
    res = gate(tmp_path, LONG, flaky=LONG, command=LONG_CMD)
    said = " ".join(naming(res))
    assert sorted((n for n in LONG if n in said), key=said.index) == LONG[:5] and "and 2 others" in said, said


@pytest.mark.parametrize("output_kept", [True, False], ids=["output-kept", "check-output-off"])
@pytest.mark.parametrize("failing, flaky, base", [
    (["alpha"], ["alpha"], []),  # passes the second run
    (["alpha", "bravo"], ["alpha"], ["bravo"]),  # one passes, one fails at the base too
], ids=["all-passed", "one-environmental"])
def test_vcg_ac2_the_outcome_gate_starts_no_process_for_a_command_the_code_gate_settled(
        tmp_path: Path, failing: list[str], flaky: list[str], base: list[str], output_kept: bool) -> None:
    # FTC-AC18, VCG-AC2, ts-verify: on an unchanged tree the code gate's run and what its second run read answer the command
    root, base_commit = repository(tmp_path, failing, flaky=flaky, base=base)
    store = tmp_path / "command_runs.jsonl"
    run_check(tcb.GATE, tcb._ctx(root, base_commit, store=store))
    before = starts(tmp_path)
    later = tcb._ctx(root, base_commit, store=store)
    later.unit = "outcome"
    if not output_kept:  # `observe.check_output = off` removes each output file after its check
        for out in later.out_dir.glob("*.out"):
            out.unlink()
    res = tcb.checks.outcome_check(later)
    assert starts(tmp_path) == before, starts(tmp_path)
    found = [f for f in res.findings if f.criterion == "ts-verify"]
    assert res.environmental == bool(base), res.evidence
    assert {f.status for f in found} == ({"fail", "pass"} if base else {"pass"}), res.evidence


def test_ftc_ac18_on_a_changed_tree_the_outcome_check_judges_its_own_runs(tmp_path: Path) -> None:
    # FTC-AC18
    root, base = repository(tmp_path, ["alpha"], flaky=["alpha"])
    store = tmp_path / "command_runs.jsonl"
    run_check(tcb.GATE, tcb._ctx(root, base, store=store))
    before = starts(tmp_path)
    (root / "source.py").write_text("changed = True\n", encoding="utf-8")
    tcb._git(root, "add", "-A")
    tcb._git(root, "commit", "-q", "-m", "a later change")
    later = tcb._ctx(root, base, store=store)
    later.unit = "outcome"
    res = tcb.checks.outcome_check(later)
    assert starts(tmp_path)[len(before):] == [("gate", []), ("gate", ["alpha"])], starts(tmp_path)
    assert {f.status for f in res.findings if f.criterion == "ts-verify"} == {"pass"}, res.evidence


def test_ts_verify_the_outcome_check_passes_a_command_whose_tests_pass_the_second_run(tmp_path: Path) -> None:
    # ts-verify, AC 3
    root, base = repository(tmp_path, ["alpha"], flaky=["alpha"])
    res = tcb.checks.outcome_check(tcb._ctx(root, base))
    assert {f.status for f in res.findings if f.criterion == "ts-verify"} == {"pass"}, res.evidence
    assert any("alpha" in ln and "failed once and passed once" in ln for ln in res.evidence.splitlines()), res.evidence
    assert not [n for side, n in starts(tmp_path) if side == "base"]
