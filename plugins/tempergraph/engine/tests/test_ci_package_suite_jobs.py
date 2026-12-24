"""The CI runs each workflow package's whole-suite command as a run on the machine does (spec `ci-package-suite-jobs`).

The tests read `.github/workflows/ci.yml` as text and `tempergraph.commands.json` as the repository holds them. A
package command is a whole-suite command of that file whose folder is a workflow package that is found next to the
engine; no package is named here. The comments name the spec criterion and the criterion of the task (`AC <n>`) that
each test proves. Nothing here runs the workflow or reaches a network.
"""

from __future__ import annotations

import copy
import itertools
import os
import re
import shlex
import tomllib
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import pytest

from tests.conftest import REPO_ROOT, workflow_packages
from tests.test_ci_suite_source_declaration import CI_TEXT, DECLARATION, engine_command, folder_of

COMMAND = "python -m pytest"
ENGINE_FOLDER = folder_of(engine_command())
PACKAGE_FOLDERS = [root.relative_to(REPO_ROOT).as_posix() for root in workflow_packages()]


@dataclass(frozen=True)
class Step:
    folder: str  # where its commands run, from the repository root
    commands: list[str]
    lines: list[str]


@dataclass(frozen=True)
class Job:
    """One run of a job: one value of each matrix list filled in, comments left out."""

    key: str
    head: list[str]  # the job's own lines, up to its steps
    steps: list[Step]

    @property
    def lines(self) -> list[str]:
        return self.head + [line for step in self.steps for line in step.lines]

    @property
    def python(self) -> str:
        found = (re.fullmatch(r"\s+python-version: (.+)", line) for line in self.lines)
        return next((m.group(1).strip().strip('"') for m in found if m), "")

    @property
    def pytest_folders(self) -> list[str]:
        """The folder of each command of the job that runs pytest."""
        return [step.folder for step in self.steps for command in step.commands
                if "pytest" in command and "pip install" not in command]


def job_spans(text: str) -> dict[str, tuple[int, int]]:
    """The key of each job to the characters of the CI file that hold it."""
    found = list(re.finditer(r"^  ([A-Za-z0-9_-]+):\n", text[text.index("\njobs:\n"):], re.MULTILINE))
    offset = text.index("\njobs:\n")
    starts = [offset + m.start() for m in found]
    return {m.group(1): (start, end) for m, start, end in zip(found, starts, [*starts[1:], len(text)], strict=True)}


def _step(lines: list[str], default: str) -> Step:
    folder, commands, literal = default, [], False
    for line in lines:
        if literal and line.startswith("          "):
            commands.append(line.strip())
            continue
        literal = False
        if found := re.fullmatch(r"        working-directory: (.+)", line):
            folder = found.group(1).strip()
        elif found := re.fullmatch(r"        run: (.+)", line):
            literal = found.group(1).strip() == "|"
            if not literal:
                commands.append(found.group(1).strip())
    return Step(folder, commands, lines)


def jobs(text: str) -> list[Job]:
    out: list[Job] = []
    for key, (start, end) in job_spans(text).items():
        block = [line for line in text[start:end].splitlines()[1:] if not line.strip().startswith("#")]
        matrix = {m.group(1): [v.strip().strip('"') for v in m.group(2).split(",")]
                  for line in block if (m := re.fullmatch(r"        (\w+): \[(.*)\]", line))}
        for values in itertools.product(*matrix.values()):
            filled = dict(zip(matrix, values, strict=True))
            lines = list(block)
            for name, value in filled.items():
                lines = [line.replace("${{ matrix." + name + " }}", value) for line in lines]
            cut = lines.index("    steps:") if "    steps:" in lines else len(lines)
            head = lines[:cut]
            default = next((line.split(":", 1)[1].strip() for line in head
                            if line.startswith("        working-directory:")), ".")
            steps: list[list[str]] = []
            for line in lines[cut + 1:]:
                if line.startswith("      - "):
                    steps.append(["        " + line[8:]])
                elif steps and line.startswith("        "):
                    steps[-1].append(line)
            out.append(Job(key, head, [_step(step, default) for step in steps]))
    return out


def package_commands(declaration: dict[str, Any]) -> list[str]:
    return [c for c in declaration["test_file_commands"] if folder_of(c) in PACKAGE_FOLDERS]


def engine_pythons(text: str) -> list[str]:
    return sorted({job.python for job in jobs(text) if ENGINE_FOLDER in job.pytest_folders})


def declared_dependencies(folder: str) -> list[str]:
    project = REPO_ROOT / folder / "pyproject.toml"
    if not project.is_file():
        return []
    return list(tomllib.loads(project.read_text(encoding="utf-8")).get("project", {}).get("dependencies", []))


def _installs(job: Job) -> tuple[set[str], set[str]]:
    """The folders the job installs with their `dev` extra, and every other word of its install commands."""
    folders: set[str] = set()
    words: set[str] = set()
    for step in job.steps:
        for command in step.commands:
            if command.startswith("python -m pip install"):
                for word in shlex.split(command)[4:]:
                    if word.endswith("[dev]"):
                        folders.add(os.path.normpath(f"{step.folder}/{word.removesuffix('[dev]')}"))
                    words.add(word)
    return folders, words


def _job_problems(job: Job, folder: str, declaration: dict[str, Any]) -> list[str]:
    """How one package job differs from the run of its command on the machine."""
    who = f"{job.key} in {folder}"
    out = [f"command: {who} runs {command!r}" for step in job.steps for command in step.commands
           if "pytest" in command and "pip install" not in command and command != COMMAND]
    if any("PYTEST_ADDOPTS" in line for line in job.lines):
        out.append(f"options: {who} sets PYTEST_ADDOPTS")
    path = ":".join("${{ github.workspace }}/" + entry for entry in declaration["python_path"])
    head = [line.strip() for line in job.head if "PYTHONPATH" in line]
    reset = [line for step in job.steps for line in step.lines if "PYTHONPATH" in line]
    if head != [f"PYTHONPATH: {path}"] or reset:
        out.append(f"python path: {who}")
    folders, words = _installs(job)
    if ENGINE_FOLDER not in folders or not set(declared_dependencies(folder)) <= words:
        out.append(f"install: {who}")
    if any(re.match(r"\s*(if|needs|continue-on-error):", line) for line in job.lines):
        out.append(f"condition: {who}")
    return out


def problems(ci_text: str, declaration: dict[str, Any]) -> list[str]:
    """Every disagreement between the CI file and the file of commands about the package suites."""
    listed = {folder_of(c) for c in declaration["test_file_commands"]}
    found = jobs(ci_text)
    out = [f"no job: {command} on {python}" for command in package_commands(declaration)
           for python in engine_pythons(ci_text)
           if not any(folder_of(command) in job.pytest_folders and job.python == python for job in found)]
    if any(line.strip().startswith("PYTEST_ADDOPTS") for line in ci_text[:ci_text.index("\njobs:\n")].splitlines()):
        out.append("options: the workflow sets PYTEST_ADDOPTS")
    for job in found:
        for folder in job.pytest_folders:
            if folder not in listed:
                out.append(f"unlisted: {job.key} runs pytest in {folder}")
            if folder.startswith("plugins/") and folder != ENGINE_FOLDER:
                out.extend(_job_problems(job, folder, declaration))
    return out


def package_job_key(text: str) -> str:
    return next(job.key for job in jobs(text) if set(job.pytest_folders) & set(PACKAGE_FOLDERS))


def in_package_job(old: str, new: str) -> str:
    """A copy of the CI file with `old` replaced by `new` in the job of the package commands, and nowhere else."""
    start, end = job_spans(CI_TEXT)[package_job_key(CI_TEXT)]
    changed = CI_TEXT[:start] + CI_TEXT[start:end].replace(old, new, 1) + CI_TEXT[end:]
    assert changed != CI_TEXT, old
    return changed


def test_the_ci_file_as_held_runs_each_package_command_as_the_machine_does() -> None:
    # CPJ-AC1, CPJ-AC2, CPJ-AC3, CPJ-AC5, AC 1, AC 5, AC 6
    assert package_commands(DECLARATION) and engine_pythons(CI_TEXT)
    assert problems(CI_TEXT, DECLARATION) == []


def _first_path_entry() -> str:
    return "${{ github.workspace }}/" + DECLARATION["python_path"][0] + ":"


MUTATIONS: dict[str, tuple[str, Callable[[], str]]] = {
    "a Python version dropped": ("no job:", lambda: in_package_job('python: ["3.11", "3.12"]', 'python: ["3.11"]')),
    "another folder": ("unlisted:", lambda: in_package_job(
        "working-directory: plugins/${{ matrix.package }}",
        "working-directory: plugins/${{ matrix.package }}/tests")),
    "an option that selects tests": ("command:", lambda: in_package_job(
        f"- run: {COMMAND}\n", f"- run: {COMMAND} -k fast\n")),
    "options from the environment": ("options:", lambda: in_package_job(
        "    env:\n", "    env:\n      PYTEST_ADDOPTS: -k fast\n")),
    "a folder dropped from the Python path": ("python path:", lambda: in_package_job(_first_path_entry(), "")),
    "the Python path set again on the step": ("python path:", lambda: in_package_job(
        f"- run: {COMMAND}\n", f"- run: {COMMAND}\n        env:\n          PYTHONPATH: tests\n")),
    "the engine without its development dependencies": ("install:", lambda: in_package_job("engine[dev]", "engine")),
    "a condition": ("condition:", lambda: in_package_job(
        "    runs-on:", "    if: github.event_name == 'push'\n    runs-on:")),
}


@pytest.mark.parametrize("name", sorted(MUTATIONS))
def test_a_package_job_that_differs_from_the_command_on_the_machine_is_found(name: str) -> None:
    # CPJ-AC1, CPJ-AC2, CPJ-AC3, CPJ-AC5, AC 1, AC 6
    kind, mutate = MUTATIONS[name]
    found = problems(mutate(), DECLARATION)
    assert any(p.startswith(kind) for p in found), found


def test_a_job_whose_package_command_was_removed_from_the_file_of_commands_is_found() -> None:
    # CPJ-AC5, AC 1, AC 6
    removed = package_commands(DECLARATION)[0]
    declaration = copy.deepcopy(DECLARATION)
    declaration["test_file_commands"].remove(removed)
    found = problems(CI_TEXT, declaration)
    assert found and all(p.startswith("unlisted:") and p.endswith(folder_of(removed)) for p in found), found


def test_each_package_command_has_one_job_on_each_python_and_no_shares() -> None:
    # CPJ-AC4, AC 2: no command is shared out, so its one job runs each of its tests once
    found = jobs(CI_TEXT)
    for command in package_commands(DECLARATION):
        for python in engine_pythons(CI_TEXT):
            own = [job for job in found for folder in job.pytest_folders
                   if folder == folder_of(command) and job.python == python]
            assert len(own) == 1, (command, python)
            assert not any("shard" in line for line in own[0].lines), command
            assert any(re.fullmatch(r"    timeout-minutes: \d+", line) for line in own[0].head), command


def test_the_workflow_runs_for_a_pull_request_a_push_to_main_and_a_manual_dispatch_whatever_changed() -> None:
    # CPJ-AC3, AC 5
    block = CI_TEXT[CI_TEXT.index("\non:\n"):CI_TEXT.index("\npermissions:\n")]
    assert "\n  pull_request:\n  push:\n    branches: [main]\n  workflow_dispatch:" in block
    assert "paths" not in block
    start, end = job_spans(CI_TEXT)[package_job_key(CI_TEXT)]
    assert "\n    if:" not in CI_TEXT[start:end]
