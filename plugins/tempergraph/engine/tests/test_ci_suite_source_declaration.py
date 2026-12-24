"""The repository's declaration of its CI source and the table that maps each whole-suite command to CI jobs
(spec `ci-suite-results`: CIS-B1, CIS-B21).

The comments name the spec criterion and the criterion of the task (`AC <n>`) that each test proves. The tests read
`tempergraph.commands.json` and `.github/workflows/ci.yml` as the repository holds them; none types a command that the
file lists. Nothing here reaches a network.
"""

from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path
from types import ModuleType

from tempergraph.run.commands import outside_source_from_text
from tests.conftest import REPO_ROOT, workflow_packages

PROGRAM = REPO_ROOT / ".github" / "ci-suite-source.py"
COMMANDS_TEXT = (REPO_ROOT / "tempergraph.commands.json").read_text(encoding="utf-8")
DECLARATION = json.loads(COMMANDS_TEXT)
TEST_FILE_COMMANDS: list[str] = DECLARATION["test_file_commands"]
CI_TEXT = (REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
HERE = Path(__file__).resolve().parent


def load_program() -> ModuleType:
    spec = importlib.util.spec_from_file_location("ci_suite_source_under_test", PROGRAM)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses reads the module of a class by its name
    spec.loader.exec_module(module)
    return module


def words_after_cd(command: str) -> list[str]:
    return command.split(" && ", 1)[1].split()


def folder_of(command: str) -> str:
    return command.split(" && ", 1)[0][len("cd "):]


def engine_command() -> str:
    """The command of the folder whose `tests` folder is this one."""
    return next(c for c in TEST_FILE_COMMANDS if (REPO_ROOT / folder_of(c) / "tests").resolve() == HERE)


def site_command() -> str:
    return next(c for c in TEST_FILE_COMMANDS if folder_of(c) == "site")


def package_commands() -> list[str]:
    """The commands whose folder is a workflow package found next to the engine."""
    folders = {root.relative_to(REPO_ROOT).as_posix() for root in workflow_packages()}
    return [c for c in TEST_FILE_COMMANDS if folder_of(c) in folders]


def package_jobs(command: str) -> list[str]:
    """The names the code host gives the CI jobs of a package's command."""
    return [f"package ({Path(folder_of(command)).name}, {python})" for python in ("3.11", "3.12")]


# -- the declaration ----------------------------------------------------------------------------------------------


def test_the_file_declares_one_source_and_the_engine_selects_it_for_every_suite_command() -> None:
    # CIS-AC1, AC 1
    sources = DECLARATION["outside_sources"]
    assert len(sources) == 1
    entry = sources[0]
    assert entry["prefix"] == "python -m pytest"
    assert entry["command"] == "python3 .github/ci-suite-source.py"
    assert entry["name"] == "ci-suite"
    assert 0 < entry["bound_s"] <= 86_400
    assert (REPO_ROOT / entry["command"].split()[1]).is_file()
    for command in TEST_FILE_COMMANDS:
        selected = outside_source_from_text(COMMANDS_TEXT, words_after_cd(command))
        assert selected is not None and selected.name == "ci-suite", command
    for other in (["ruff", "check"], ["pytest"], ["mypy"], ["python", ".github/check-versions.py"]):
        assert outside_source_from_text(COMMANDS_TEXT, other) is None, other


# -- the table ----------------------------------------------------------------------------------------------------


def test_the_table_maps_the_engines_the_sites_and_each_packages_suite_to_their_own_jobs() -> None:
    # CIS-AC15, AC 3: the evidence is in the program's comment above the table
    suites = load_program().SUITES
    packages = package_commands()
    assert packages
    assert set(suites) == {engine_command(), site_command(), *packages}
    for command, suite in suites.items():
        assert suite.jobs and suite.alone, command
        assert suite.package == (command in packages), command
    assert suites[site_command()].jobs == ("site",)
    for command in packages:
        assert list(suites[command].jobs) == package_jobs(command), command


def test_the_evidence_for_the_engines_and_the_sites_rows_is_in_the_repository() -> None:
    # A green set of jobs is the command's own run only where these hold
    text = (REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "- run: python -m pytest --shard ${{ matrix.shard }}/3 --durations=20" in text  # engine: same command, share K of 3
    assert 'shard: [1, 2, 3]' in text and 'python: ["3.11", "3.12"]' in text
    assert "working-directory: plugins/tempergraph/engine" in text and "working-directory: site" in text
    assert "run: python -m pytest -q" in text  # site
    engine_tests = (REPO_ROOT / "plugins" / "tempergraph" / "engine")
    conftest = (engine_tests / "conftest.py").read_text(encoding="utf-8")
    assert "rank % count == index" in conftest  # every N-th test by node id: the shares are a partition
    assert "def test_the_shares_run_every_test_once" in (engine_tests / "tests" / "test_suite_runner.py").read_text()


def ci_jobs(text: str) -> dict[str, list[str]]:
    """The jobs of a CI file read as text: the key of each job to the names the code host gives its runs of it."""
    lines = text.splitlines()
    start = lines.index("jobs:") + 1
    keys = [i for i in range(start, len(lines)) if re.fullmatch(r"  [A-Za-z0-9_-]+:", lines[i])]
    out: dict[str, list[str]] = {}
    for n, i in enumerate(keys):
        block = lines[i + 1:keys[n + 1] if n + 1 < len(keys) else len(lines)]
        key = lines[i].strip()[:-1]
        template = next((b.strip()[len("name:"):].strip() for b in block if re.match(r"    name:", b)), None)
        matrix: dict[str, list[str]] = {}
        for b in block:
            m = re.fullmatch(r"        (\w+): \[(.*)\]", b)
            if m:
                matrix[m.group(1)] = [v.strip().strip('"') for v in m.group(2).split(",")]
        if template is not None:
            names = [template]
            for var, values in matrix.items():
                names = [n.replace("${{ matrix." + var + " }}", v) for n in names for v in values]
        elif matrix:
            names = [key + " (" + ", ".join(v) + ")" for v in _product(list(matrix.values()))]
        else:
            names = [key]
        out[key] = names
    return out


def _product(lists: list[list[str]]) -> list[list[str]]:
    rows: list[list[str]] = [[]]
    for values in lists:
        rows = [r + [v] for r in rows for v in values]
    return rows


def suite_jobs(text: str) -> list[str]:
    """The names of the jobs that have a step running `python -m pytest`."""
    lines = text.splitlines()
    start = lines.index("jobs:") + 1
    keys = [i for i in range(start, len(lines)) if re.fullmatch(r"  [A-Za-z0-9_-]+:", lines[i])]
    names = ci_jobs(text)
    out: list[str] = []
    for n, i in enumerate(keys):
        block = lines[i + 1:keys[n + 1] if n + 1 < len(keys) else len(lines)]
        if any("python -m pytest" in b and not b.lstrip().startswith("#") for b in block):  # `run: |` lines too
            out.extend(names[lines[i].strip()[:-1]])
    return out


def drift(text: str) -> list[str]:
    """The disagreements between the CI file and the table: a suite job no row reads, a row's job the file lacks."""
    rows = {job for suite in load_program().SUITES.values() for job in suite.jobs}
    in_file = set(suite_jobs(text))
    return sorted(f"unread: {j}" for j in in_file - rows) + sorted(f"missing: {j}" for j in rows - in_file)


def test_the_reader_finds_the_jobs_of_the_ci_file() -> None:
    # CIS-AC15, AC 2
    assert list(ci_jobs(CI_TEXT)) == ["lint", "suite", "engine", "package", "site", "monitor", "versions", "tags"]
    assert sorted(suite_jobs(CI_TEXT)) == sorted(
        [f"suite ({py}, {n}/3)" for py in ("3.11", "3.12") for n in (1, 2, 3)] + ["site"]
        + [job for command in package_commands() for job in package_jobs(command)])


def unlisted(commands: list[str]) -> list[str]:
    """The commands the table reads jobs for that `commands` does not hold."""
    return [command for command in load_program().SUITES if command not in commands]


def test_a_command_the_table_reads_jobs_for_and_the_file_of_commands_lacks_fails_the_check() -> None:
    # CIS-AC15, AC 3, AC 6
    assert unlisted(TEST_FILE_COMMANDS) == []
    removed = package_commands()[0]
    assert unlisted([c for c in TEST_FILE_COMMANDS if c != removed]) == [removed]


def test_the_ci_file_as_held_agrees_with_the_table() -> None:
    # CIS-AC15, AC 2
    assert drift(CI_TEXT) == []


def test_a_job_that_runs_the_suite_and_no_row_reads_fails_the_check() -> None:
    # CIS-AC15, AC 2
    for step in ("      - run: python -m pytest -q\n", "      - run: |\n          python -m pytest -q\n"):
        extra = CI_TEXT.replace("  monitor:\n", "  extra:\n    runs-on: ubuntu-latest\n    steps:\n"
                                + step + "  monitor:\n")
        assert extra != CI_TEXT
        assert drift(extra) == ["unread: extra"], step


def test_a_matrix_value_that_adds_jobs_fails_the_check() -> None:
    # CIS-AC15, AC 2
    wider = CI_TEXT.replace('        python: ["3.11", "3.12"]\n        shard: [1, 2, 3]',
                            '        python: ["3.11", "3.12", "3.13"]\n        shard: [1, 2, 3]')
    assert wider != CI_TEXT
    assert drift(wider) == [f"unread: suite (3.13, {n}/3)" for n in (1, 2, 3)]


def test_a_job_the_table_names_and_the_file_lacks_fails_the_check() -> None:
    # CIS-AC15, AC 2
    start = CI_TEXT.index("  site:\n")
    end = CI_TEXT.index("  # The monitor plugin's model tests")
    assert drift(CI_TEXT[:start] + CI_TEXT[end:]) == ["missing: site"]


# -- the repository's own checks ----------------------------------------------------------------------------------


def test_the_version_check_still_reads_the_repository() -> None:
    # AC 9
    done = subprocess.run([sys.executable, ".github/check-versions.py", "--base", "HEAD", "--head", "HEAD"],
                          cwd=REPO_ROOT, capture_output=True, text=True, timeout=120)
    assert done.returncode == 0, done.stdout + done.stderr
