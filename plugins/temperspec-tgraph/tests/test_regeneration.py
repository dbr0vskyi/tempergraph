"""The regeneration unit's declaration, its due rule, its call and its check (RGN-B3 and RGN-B4, RGN-B6 to RGN-B12,
RGN-B16), on scratch git repositories whose declared commands are small `python3` scripts. The file builds its own
repositories, so it passes alone."""

from __future__ import annotations

import importlib
import json
import subprocess
from pathlib import Path
from typing import Any

import pytest
from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext

ROOT = Path(__file__).resolve().parents[1]
load_package(ROOT)  # makes the package's module importable as `tgwf_temperspec`
regeneration = importlib.import_module("tgwf_temperspec.regeneration")
FILE = "tempergraph.regenerations.json"
TASK = "T"
GEN = ("import os, pathlib, sys\n"
       "pathlib.Path('out.txt').write_text(' '.join(sys.argv[1:]) + '|' + os.getcwd() + '\\n')\n")
SAME = "import pathlib\npathlib.Path('out.txt').write_text('same\\n')\n"
FAIL = ("import pathlib, sys\n"
        "pathlib.Path('made.txt').write_text('made\\n')\n"
        "sys.stderr.write('boom\\n')\nsys.exit(3)\n")
OTHER = "import pathlib\npathlib.Path('other-ran.txt').write_text('x')\n"


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=cwd,
                          capture_output=True, text=True, check=True).stdout


def _write(repo: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text(text, encoding="utf-8")


def _commit(repo: Path, subject: str, files: dict[str, str]) -> None:
    _write(repo, files)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", subject)


def _entry(name: str, command: str, inputs: list[str] | None = None, outputs: list[str] | None = None) -> dict[str, Any]:
    return {"name": name, "command": command, "inputs": inputs if inputs is not None else ["src"],
            "outputs": outputs if outputs is not None else ["out.txt"]}


def _declaration(*entries: dict[str, Any]) -> str:
    return json.dumps({"schema_version": 1, "regenerations": list(entries)})


def _repo(tmp_path: Path, declaration: str | None, extra: dict[str, str] | None = None, code: bool = True) -> Path:
    """A repository whose base commit holds the tools, whose prepare commit holds the declaration and whose code commit
    changes `src/a.py` (the run's change) unless `code` is false."""
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    _commit(repo, "start", {"tools/gen.py": GEN, "tools/same.py": SAME, "tools/fail.py": FAIL, "tools/other.py": OTHER,
                            "src/a.py": "a = 1\n", "out.txt": "old\n", **(extra or {})})
    _commit(repo, f"docs(temperspec): prepare for {TASK}", {FILE: declaration} if declaration is not None else {"n": "1"})
    if code:
        _commit(repo, f"feat(temperspec): code for {TASK}", {"src/a.py": "a = 2\n"})
    return repo


def _ctx(repo: Path) -> Any:
    return CheckContext(unit="regeneration", workdir=repo, request={"task_id": TASK})  # what a script's call is given


def _count(repo: Path) -> int:
    return int(_git(repo, "rev-list", "--count", "HEAD").strip())


def _status(repo: Path) -> str:
    return _git(repo, "status", "--porcelain")


# -- the declaration (RGN-B3, RGN-B4) -------------------------------------------------------------------------------


def test_rgn_ac3_a_declaration_of_two_regenerations_is_read_in_file_order(tmp_path: Path) -> None:
    # RGN-AC3
    repo = _repo(tmp_path, _declaration(_entry("one", "python3 tools/gen.py", ["src"], ["out.txt"]),
                                        _entry("two", "make docs --quiet", ["docs", "x.json"], ["d/site.md"])))
    got = regeneration.load_declaration(repo)
    assert [r.name for r in got] == ["one", "two"]
    assert got[0].command == "python3 tools/gen.py" and list(got[0].inputs) == ["src"]
    assert list(got[0].outputs) == ["out.txt"]
    assert got[1].command == "make docs --quiet" and list(got[1].inputs) == ["docs", "x.json"]
    assert list(got[1].outputs) == ["d/site.md"]
    assert got[0].python_path == () and got[1].python_path == ()


def test_rgn_ac3_an_entry_with_python_path_is_read_with_it_trimmed(tmp_path: Path) -> None:
    # RGN-AC3
    with_path = {**_entry("one", "python3 tools/gen.py"), "python_path": ["./lib/src/", "other"]}
    repo = _repo(tmp_path, _declaration(with_path, _entry("two", "python3 tools/same.py")))
    got = regeneration.load_declaration(repo)
    assert got[0].python_path == ("lib/src", "other")
    assert got[1].python_path == ()


@pytest.mark.parametrize("bad", ["lib/src", ["lib", 3], ["/abs/src"], ["../x"], ["a/../b"], [""], ["lib", "  "]])
def test_rgn_ac4_an_unusable_python_path_fails_the_check_environmentally(tmp_path: Path, bad: Any) -> None:
    # RGN-AC4
    repo = _repo(tmp_path, _declaration({**_entry("one", "python3 tools/gen.py"), "python_path": bad}))
    ctx = _ctx(repo)
    regeneration.regenerate(ctx)
    result = regeneration.regeneration_check(ctx)
    assert result.result == "FAIL" and result.environmental and FILE in result.evidence
    assert [f.criterion for f in result.findings] == [regeneration.DECLARED]  # at the declaration, before any run
    assert _status(repo) == ""


@pytest.mark.parametrize("text", [
    "{not json",
    json.dumps({"schema_version": 2, "regenerations": []}),
    json.dumps({"schema_version": 1, "regenerations": [{"name": "a", "inputs": [], "outputs": []}]}),
])
def test_rgn_ac4_an_unusable_declaration_fails_the_check_environmentally_and_names_the_file(
        tmp_path: Path, text: str) -> None:
    # RGN-AC4
    repo = _repo(tmp_path, text)
    ctx = _ctx(repo)
    regeneration.regenerate(ctx)
    result = regeneration.regeneration_check(ctx)
    assert result.result == "FAIL" and result.environmental and FILE in result.evidence
    assert _status(repo) == ""


def test_rgn_ac4_a_repository_with_no_declaration_does_not_fail(tmp_path: Path) -> None:
    repo = _repo(tmp_path, None)
    ctx = _ctx(repo)
    regeneration.regenerate(ctx)
    assert regeneration.regeneration_check(ctx).result == "PASS"


# -- when a regeneration is due (RGN-B6, RGN-B7) --------------------------------------------------------------------


def _regs(*entries: dict[str, Any]) -> list[Any]:
    return [regeneration.Regeneration(name=e["name"], command=e["command"], inputs=tuple(e["inputs"]),
                                      outputs=tuple(e["outputs"])) for e in entries]


def test_rgn_ac6_a_regeneration_is_due_for_a_changed_input_and_not_for_another_path() -> None:
    # RGN-AC6
    folder = _regs(_entry("a", "x", ["plugins/a"], ["plugins/a/stamp.json"]))
    assert regeneration.due(folder, ["plugins/a/blueprint.json"]) == folder
    assert regeneration.due(folder, ["plugins/b/blueprint.json"]) == []
    assert regeneration.due(folder, ["plugins/ab/blueprint.json"]) == []
    file = _regs(_entry("f", "x", ["plugins/a/outcome.json"], ["o"]))
    assert regeneration.due(file, ["plugins/a/outcome.json"]) == file
    assert regeneration.due(file, ["plugins/a/outcome.json.bak"]) == []


def test_rgn_ac7_a_changed_output_alone_makes_nothing_due_and_an_input_beside_it_does() -> None:
    # RGN-AC7
    regs = _regs(_entry("a", "x", ["plugins/a"], ["plugins/a/stamp.json"]))
    assert regeneration.due(regs, ["plugins/a/stamp.json"]) == []
    assert regeneration.due(regs, ["plugins/a/stamp.json", "plugins/a/blueprint.json"]) == regs


# -- the call (RGN-B8 to RGN-B12, RGN-B16) --------------------------------------------------------------------------


@pytest.mark.parametrize("declaration, code", [
    (None, True),
    (_declaration(), True),
    (_declaration(_entry("a", "python3 tools/gen.py")), False),
])
def test_rgn_ac8_nothing_due_starts_nothing_changes_nothing_and_adds_no_commit(
        tmp_path: Path, declaration: str | None, code: bool) -> None:
    # RGN-AC8
    repo = _repo(tmp_path, declaration, code=code)
    before = _count(repo)
    regeneration.regenerate(_ctx(repo))
    assert (repo / "out.txt").read_text() == "old\n" and _count(repo) == before and _status(repo) == ""
    assert regeneration.regeneration_check(_ctx(repo)).result == "PASS"


def test_rgn_ac9_a_command_starts_with_its_words_as_a_list_and_no_shell_in_the_workspace(tmp_path: Path) -> None:
    # RGN-AC9
    repo = _repo(tmp_path, _declaration(_entry("a", "python3 tools/gen.py --quiet docs")))
    regeneration.regenerate(_ctx(repo))
    words, _, where = (repo / "out.txt").read_text().strip().partition("|")
    assert Path(where).resolve() == repo.resolve()
    assert words == "--quiet docs"  # the arguments arrive as separate words


@pytest.mark.parametrize("command", ["python3 tools/gen.py && python3 tools/other.py", "/usr/bin/python3 tools/gen.py",
                                     "python3 ../gen.py"])
def test_rgn_ac10_a_command_with_a_shell_an_absolute_path_or_a_parent_path_is_refused(
        tmp_path: Path, command: str) -> None:
    # RGN-AC10
    repo = _repo(tmp_path, _declaration(_entry("a", command)))
    before = _count(repo)
    regeneration.regenerate(_ctx(repo))
    assert not (repo / "other-ran.txt").exists() and (repo / "out.txt").read_text() == "old\n"
    assert _count(repo) == before and _status(repo) == ""
    result = regeneration.regeneration_check(_ctx(repo))
    assert result.result == "FAIL" and result.environmental and command in result.evidence


def test_rgn_ac16_the_declaration_alone_names_the_commands(tmp_path: Path) -> None:
    # RGN-AC16
    repo = _repo(tmp_path, _declaration(_entry("a", "python3 tools/gen.py")),
                 extra={"tempergraph.commands.json": json.dumps({"schema_version": 1,
                                                                  "commands": ["python3 tools/other.py"]})})
    regeneration.regenerate(_ctx(repo))
    assert (repo / "out.txt").read_text().startswith("|") and not (repo / "other-ran.txt").exists()
    bare = tmp_path / "bare"
    bare.mkdir()
    sub = _repo(bare, None, extra={"tempergraph.commands.json": json.dumps(
        {"schema_version": 1, "commands": ["python3 tools/gen.py"]})})
    regeneration.regenerate(_ctx(sub))
    assert (sub / "out.txt").read_text() == "old\n"


def test_rgn_ac11_a_passing_regeneration_leaves_one_commit_of_the_step_and_a_clean_tree(tmp_path: Path) -> None:
    # RGN-AC11
    repo = _repo(tmp_path, _declaration(_entry("a", "python3 tools/gen.py")))
    before = _count(repo)
    got = regeneration.regenerate(_ctx(repo))
    assert _count(repo) == before + 1 and _status(repo) == ""
    assert _git(repo, "log", "-1", "--format=%s").strip() == f"docs(temperspec): regeneration for {TASK}"
    assert "out.txt" in _git(repo, "show", "--name-only", "--format=", "HEAD")
    assert "regeneration_report" in got
    assert regeneration.regeneration_check(_ctx(repo)).result == "PASS"


def test_rgn_ac11_a_regeneration_that_writes_the_same_bytes_adds_no_commit(tmp_path: Path) -> None:
    # RGN-AC11
    repo = _repo(tmp_path, _declaration(_entry("a", "python3 tools/same.py")), extra={"out.txt": "same\n"})
    before = _count(repo)
    regeneration.regenerate(_ctx(repo))
    assert _count(repo) == before and _status(repo) == ""


def test_rgn_ac12_a_failed_pass_puts_every_written_file_back_and_commits_nothing(tmp_path: Path) -> None:
    # RGN-AC12
    repo = _repo(tmp_path, _declaration(_entry("one", "python3 tools/gen.py"),
                                        _entry("two", "python3 tools/fail.py", ["src"], ["made.txt"])))
    before = _count(repo)
    regeneration.regenerate(_ctx(repo))
    assert (repo / "out.txt").read_text() == "old\n" and not (repo / "made.txt").exists()
    assert _count(repo) == before and _status(repo) == ""
    result = regeneration.regeneration_check(_ctx(repo))
    assert result.result == "FAIL" and not result.environmental
    assert len(result.findings) == 1 and result.findings[0].criterion == "ts-rgn-passed"
    message = result.findings[0].message
    assert result.findings[0].place.startswith("two ")
    assert message.index("exit code 3") < message.index("not reported") < message.index("boom")


# -- the python path of a regeneration (RGN-B19) -------------------------------------------------------------------

MARKER = ("import marker_mod, pathlib, sys\n"
          "pathlib.Path('out.txt').write_text('ran ' + marker_mod.VALUE + '\\n')\n"
          "sys.exit(0 if marker_mod.VALUE == 'workspace' else 1)\n")


def _marker_repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, python_path: list[str] | None) -> Path:
    installed = tmp_path / "installed"
    installed.mkdir()
    (installed / "marker_mod.py").write_text("VALUE = 'installed'\n", encoding="utf-8")
    monkeypatch.setenv("PYTHONPATH", str(installed))
    entry = _entry("mark", "python3 tools/marker.py")
    if python_path is not None:
        entry["python_path"] = python_path
    return _repo(tmp_path, _declaration(entry),
                 extra={"tools/marker.py": MARKER, "lib/src/marker_mod.py": "VALUE = 'workspace'\n"})


def _rows(repo: Path) -> list[dict[str, Any]]:
    return json.loads((repo / regeneration.REPORT).read_text(encoding="utf-8"))["runs"]


def test_rgn_ac19_a_regeneration_with_python_path_imports_the_workspace_source(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # RGN-AC19
    repo = _marker_repo(tmp_path, monkeypatch, ["lib/src"])
    before = _count(repo)
    regeneration.regenerate(_ctx(repo))
    assert _rows(repo)[0]["state"] == "passed"
    assert _count(repo) == before + 1 and (repo / "out.txt").read_text() == "ran workspace\n"
    assert regeneration.regeneration_check(_ctx(repo)).result == "PASS"


def test_rgn_ac19_the_same_entry_without_python_path_imports_the_installed_one_and_fails(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # RGN-AC19
    repo = _marker_repo(tmp_path, monkeypatch, None)
    regeneration.regenerate(_ctx(repo))
    assert _rows(repo)[0]["state"] == "failed"
    assert _status(repo) == ""


def test_rgn_ac19_a_python_path_the_workspace_lacks_starts_nothing_and_is_environmental(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # RGN-AC19
    repo = _marker_repo(tmp_path, monkeypatch, ["missing/src"])
    before = _count(repo)
    regeneration.regenerate(_ctx(repo))
    assert _rows(repo)[0]["state"] == "refused"
    assert (repo / "out.txt").read_text() == "old\n"
    assert _count(repo) == before and _status(repo) == ""
    result = regeneration.regeneration_check(_ctx(repo))
    assert result.result == "FAIL" and result.environmental


# -- the engine a command reported (RGN-B20) -----------------------------------------------------------------------

REPORTING = ("import json, sys\n"
             "print(json.dumps({'engine': '1.2.3-0123456789ab', 'source': 'lib/src', 'rungs': []}))\n"
             "sys.exit(int(sys.argv[1]))\n")
PLAIN = "import sys\nprint('no report here')\nsys.exit(int(sys.argv[1]))\n"
ENGINE_ONLY = "import json\nprint(json.dumps({'engine': '9.9.9-abc'}))\n"


def _report_rows(tmp_path: Path, command: str) -> list[dict[str, Any]]:
    repo = _repo(tmp_path, _declaration(_entry("one", command)),
                 extra={"tools/reporting.py": REPORTING, "tools/plain.py": PLAIN, "tools/engine_only.py": ENGINE_ONLY})
    regeneration.regenerate(_ctx(repo))
    return _rows(repo)


@pytest.mark.parametrize("code", [0, 1])
def test_rgn_ac20_a_row_holds_the_engine_and_source_the_command_reported(tmp_path: Path, code: int) -> None:
    # RGN-AC20
    row = _report_rows(tmp_path, f"python3 tools/reporting.py {code}")[0]
    assert row["engine"] == "1.2.3-0123456789ab" and row["source"] == "lib/src"
    assert row["python_path"] == []


@pytest.mark.parametrize("command, engine, source", [
    ("python3 tools/plain.py 0", "not reported", "not reported"),
    ("python3 tools/plain.py 1", "not reported", "not reported"),
    ("python3 tools/engine_only.py", "9.9.9-abc", "not reported"),
    ("python3 tools/gen.py && python3 tools/other.py", "not reported", "not reported"),
    ("no-such-program-xyz --flag", "not reported", "not reported"),
])
def test_rgn_ac20_a_field_the_command_did_not_report_reads_not_reported(
        tmp_path: Path, command: str, engine: str, source: str) -> None:
    # RGN-AC20
    row = _report_rows(tmp_path, command)[0]
    assert row["engine"] == engine and row["source"] == source


def test_rgn_ac20_the_row_holds_the_entrys_python_path_as_a_list(tmp_path: Path) -> None:
    # RGN-AC20
    entry = {**_entry("one", "python3 tools/reporting.py 0"), "python_path": ["lib/src"]}
    repo = _repo(tmp_path, _declaration(entry), extra={"tools/reporting.py": REPORTING, "lib/src/x.py": ""})
    regeneration.regenerate(_ctx(repo))
    assert _rows(repo)[0]["python_path"] == ["lib/src"]


# -- the check names a criterion in every result (RGF-AC4, AC 10) ----------------------------------------------------


def _names(result: Any, status: str) -> list[str]:
    return [f.criterion for f in result.findings if f.status == status]


@pytest.mark.parametrize("declaration", [None, "due"])
def test_rgf_ac4_a_passing_result_lists_a_pass_finding_for_each_criterion(tmp_path: Path, declaration: str | None) -> None:
    # RGF-AC4, AC 10
    repo = _repo(tmp_path, _declaration(_entry("a", "python3 tools/gen.py")) if declaration else None)
    regeneration.regenerate(_ctx(repo))
    result = regeneration.regeneration_check(_ctx(repo))
    assert result.result == "PASS"
    assert sorted(_names(result, "pass")) == ["ts-rgn-declaration", "ts-rgn-passed", "ts-rgn-ran"]


def test_rgf_ac4_an_unusable_declaration_names_the_declaration_criterion(tmp_path: Path) -> None:
    # RGF-AC4, AC 10
    repo = _repo(tmp_path, "{not json")
    regeneration.regenerate(_ctx(repo))
    result = regeneration.regeneration_check(_ctx(repo))
    assert result.result == "FAIL" and result.environmental
    assert _names(result, "fail") == ["ts-rgn-declaration"]


@pytest.mark.parametrize("command", ["python3 ../gen.py", "no-such-program-here --x"])
def test_rgf_ac4_a_command_that_did_not_run_names_the_ran_criterion(tmp_path: Path, command: str) -> None:
    # RGF-AC4, AC 10
    repo = _repo(tmp_path, _declaration(_entry("a", command)))
    regeneration.regenerate(_ctx(repo))
    result = regeneration.regeneration_check(_ctx(repo))
    assert result.result == "FAIL" and result.environmental
    assert _names(result, "fail") == ["ts-rgn-ran"]


def test_rgf_ac4_a_command_that_exits_3_is_a_plain_failure_naming_the_passed_criterion(tmp_path: Path) -> None:
    # RGF-AC4, AC 10
    repo = _repo(tmp_path, _declaration(_entry("a", "python3 tools/fail.py", ["src"], ["made.txt"])))
    regeneration.regenerate(_ctx(repo))
    result = regeneration.regeneration_check(_ctx(repo))
    assert result.result == "FAIL" and not result.environmental
    assert result.findings and {f.criterion for f in result.findings} == {"ts-rgn-passed"}


# What `tempergraph author verify <path> --json` prints for a failed package: an indented report of ten rungs, far
# longer than the 40 lines a command's tail keeps.
VERIFY = ("import json, sys\n"
          "rungs = [{'rung': n, 'name': f'rung-{n}', 'state': 'passed', 'note': 'ok', 'findings': []} for n in range(1, 11)]\n"
          "rungs[2].update(state='failed', findings=[\n"
          "    {'code': 'summary-long', 'unit': 'code', 'message': 'the summary is over 60 characters', 'remedy': 'shorten it'},\n"
          "    {'code': 'no-case', 'unit': 'plan', 'message': 'a check has no fail case', 'remedy': 'add one'}])\n"
          "print(json.dumps({'schema_version': 1, 'workflow': 'w', 'ok': False, 'rungs': rungs}, indent=2))\n"
          "sys.exit(2)\n")


def test_rgf_ac3_a_report_longer_than_the_tail_gives_one_finding_for_each_finding_of_a_failed_rung(tmp_path: Path) -> None:
    # RGF-AC3 (RGF-B3), AC 5: the repository's declared commands print their report with `--json`
    repo = _repo(tmp_path, _declaration(_entry("pkg", "python3 tools/verify.py --json", ["src"], ["made.txt"])),
                 extra={"tools/verify.py": VERIFY})
    regeneration.regenerate(_ctx(repo))
    result = regeneration.regeneration_check(_ctx(repo))
    assert result.result == "FAIL" and not result.environmental
    assert [f.message for f in result.findings] == [
        "exit code 2, rung-3, summary-long, build not reported: the summary is over 60 characters",
        "exit code 2, rung-3, no-case, build not reported: a check has no fail case"]
    assert [f.place for f in result.findings] == ["pkg code", "pkg plan"] and [f.fix for f in result.findings] == [
        "shorten it", "add one"]
    assert {f.criterion for f in result.findings} == {"ts-rgn-passed"}


@pytest.mark.parametrize("state", ["refused", "not_started", "signal", "timeout"])
def test_rgf_ac9_a_command_that_could_not_run_names_the_regeneration_first_and_stays_environmental(
        tmp_path: Path, state: str) -> None:
    # RGF-AC9 (RGF-B9), RGF-AC10
    repo = _repo(tmp_path, _declaration(_entry("gen one", "python3 tools/gen.py")))
    row = {"name": "gen one", "command": "python3 tools/gen.py", "state": state, "exit_code": None, "tail": "why",
           "engine": "not reported", "source": "not reported", "python_path": []}
    (repo / regeneration.STATE).mkdir(parents=True)
    (repo / regeneration.REPORT).write_text(json.dumps({"declaration_error": "", "runs": [row]}), encoding="utf-8")
    result = regeneration.regeneration_check(_ctx(repo))
    assert result.result == "FAIL" and result.environmental
    assert [f.place for f in result.findings] == ["gen one python3 tools/gen.py"]


def test_rgf_ac11_the_evidence_lists_each_failed_regeneration_by_name_in_the_order_they_ran(tmp_path: Path) -> None:
    # RGF-AC11 (RGF-B11)
    repo = _repo(tmp_path, _declaration(_entry("z", "python3 tools/gen.py")))

    def row(name: str, state: str, code: int, tail: str) -> dict[str, Any]:
        return {"name": name, "command": f"python3 tools/{name}.py", "state": state, "exit_code": code, "tail": tail,
                "engine": "not reported", "source": "not reported", "python_path": []}

    def verify(n: int) -> dict[str, Any]:
        found = [{"code": f"c{i}", "unit": "u", "message": "m", "remedy": ""} for i in range(n)]
        return {"rungs": [{"rung": 1, "name": "model", "state": "failed", "findings": found}]}

    (repo / regeneration.STATE).mkdir(parents=True)
    runs = [row("ok", "passed", 0, ""), {**row("a", "failed", 2, ""), "report": verify(3)},
            {**row("b", "failed", 1, ""), "report": verify(1)}]
    path = repo / regeneration.REPORT
    path.write_text(json.dumps({"declaration_error": "", "runs": runs}), encoding="utf-8")
    evidence = regeneration.regeneration_check(_ctx(repo)).evidence
    assert evidence.index("a: exit code 2, 3 finding(s)") < evidence.index("b: exit code 1, 1 finding(s)")
    assert "ok" not in evidence
    path.write_text(json.dumps({"declaration_error": "", "runs": [runs[0], runs[2]]}), encoding="utf-8")
    only = regeneration.regeneration_check(_ctx(repo)).evidence
    assert "b: exit code 1, 1 finding(s)" in only and "a:" not in only


def test_rgf_ac3_the_repositorys_own_commands_ask_for_the_json_report() -> None:
    # RGF-AC3 (RGF-B3), AC 5: without `--json`, `author verify` prints text that holds no report to read findings from
    declared = regeneration.load_declaration(ROOT.parents[1])
    verifies = [r for r in declared if r.command.startswith("tempergraph author verify ")]
    assert verifies and all(r.command.endswith(" --json") for r in verifies)
    # the other entry copies the rules; it prints no report, so a failure comes back as one finding (RGF-B4)
    assert [r.command for r in declared if r not in verifies] == [
        "python plugins/temperspec-tgraph/skills/setup/install_rules.py --update"]


def test_rgf_ac4_the_check_reads_the_report_the_artifact_names_and_the_fixed_path_without_one(tmp_path: Path) -> None:
    # RGF-AC4, AC 10
    repo = _repo(tmp_path, _declaration(_entry("a", "python3 tools/fail.py", ["src"], ["made.txt"])))
    regeneration.regenerate(_ctx(repo))
    plain = regeneration.regeneration_check(_ctx(repo))
    moved = repo / "elsewhere" / "report.json"
    moved.parent.mkdir()
    moved.write_text((repo / regeneration.REPORT).read_text(encoding="utf-8"), encoding="utf-8")
    (repo / regeneration.REPORT).unlink()
    ctx = CheckContext(unit="regeneration", workdir=repo, request={"task_id": TASK},
                       artifacts={"regeneration": {"regeneration_report": "elsewhere/report.json"}})
    got = regeneration.regeneration_check(ctx)
    assert got.result == plain.result == "FAIL" and not got.environmental
    assert [f.criterion for f in got.findings] == [f.criterion for f in plain.findings]
    assert [f.message for f in got.findings] == [f.message for f in plain.findings]
