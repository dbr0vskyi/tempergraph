"""A failure on another source than the declared one (RGF-B12, RGF-B13): a failed regeneration whose entry holds a
`python_path` and whose report names a `source` other than its first folder is a failure of the environment. The file
builds its own scratch repositories, so it passes alone."""

from __future__ import annotations

import importlib
import json
import subprocess
from pathlib import Path
from typing import Any

import pytest
from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts, normalise

ROOT = Path(__file__).resolve().parents[1]
load_package(ROOT)
regeneration = importlib.import_module("tgwf_temperspec.regeneration")
FILE = "tempergraph.regenerations.json"
TASK = "T"
BUILD = "1.2.3-0123456789ab"
REPORTING = ("import json, sys\n"
             "doc = {'engine': sys.argv[1], 'rungs': []}\n"
             "if sys.argv[2] != '-':\n    doc['source'] = sys.argv[2]\n"
             "print(json.dumps(doc))\nsys.exit(int(sys.argv[3]))\n")
PLAIN = "import sys\nprint('no report')\nsys.exit(1)\n"
OTHER = "import pathlib\npathlib.Path('other-ran.txt').write_text('x')\n"


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=cwd,
                          capture_output=True, text=True, check=True).stdout


def _commit(repo: Path, subject: str, files: dict[str, str]) -> None:
    for rel, text in files.items():
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text(text, encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", subject)


def _entry(name: str, command: str, python_path: list[str] | None) -> dict[str, Any]:
    entry: dict[str, Any] = {"name": name, "command": command, "inputs": ["src"], "outputs": ["out.txt"]}
    if python_path is not None:
        entry["python_path"] = python_path
    return entry


def _repo(tmp_path: Path, *entries: dict[str, Any]) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir(parents=True)
    _git(repo, "init", "-q", "-b", "main")
    _commit(repo, "start", {"tools/reporting.py": REPORTING, "tools/plain.py": PLAIN, "tools/other.py": OTHER,
                            "src/a.py": "a = 1\n", "out.txt": "old\n", "lib/src/x.py": ""})
    _commit(repo, f"docs(temperspec): prepare for {TASK}",
            {FILE: json.dumps({"schema_version": 1, "regenerations": list(entries)})})
    _commit(repo, f"feat(temperspec): code for {TASK}", {"src/a.py": "a = 2\n"})
    return repo


def _check(repo: Path, git: Any = "unset") -> Any:
    kwargs: dict[str, Any] = {} if git == "unset" else {"git": git}
    ctx = CheckContext(unit="regeneration", workdir=repo, request={"task_id": TASK}, **kwargs)
    regeneration.regenerate(ctx)
    return regeneration.regeneration_check(CheckContext(unit="regeneration", workdir=repo,
                                                        request={"task_id": TASK}, **kwargs))


def _failing(source: str, python_path: list[str] | None = None) -> dict[str, Any]:
    return _entry("diagram", f"python3 tools/reporting.py {BUILD} {source} 1",
                  ["lib/src"] if python_path is None else python_path)


def test_rgf_ac12_a_failure_on_another_source_is_environmental_and_names_what_ran(tmp_path: Path) -> None:
    # RGF-AC12 (RGF-B12, RGF-B13), RGF-AC8
    repo = _repo(tmp_path, _failing("installed"), _entry("later", "python3 tools/other.py", None))
    head = _git(repo, "rev-parse", "HEAD").strip()
    result = _check(repo, GitFacts(head=head))
    assert result.result == "FAIL" and result.environmental
    assert not (repo / "other-ran.txt").exists()
    (finding,) = result.findings
    text = f"{finding.place} {finding.message}"
    for part in ("diagram", BUILD, "installed", "lib/src", head[:12]):
        assert part in text
    assert finding.place.startswith("diagram")


@pytest.mark.parametrize("command, python_path", [
    (f"python3 tools/reporting.py {BUILD} lib/src 1", ["lib/src"]),
    (f"python3 tools/reporting.py 9.9.9-aaaaaaaaaaaa lib/src 1", ["lib/src"]),
    (f"python3 tools/reporting.py {BUILD} - 1", ["lib/src"]),
    ("python3 tools/plain.py", ["lib/src"]),
    (f"python3 tools/reporting.py {BUILD} installed 1", None),
    (f"python3 tools/reporting.py {BUILD} installed 1", []),
])
def test_rgf_ac12_a_failure_on_the_declared_source_or_with_no_source_is_a_plain_failure(
        tmp_path: Path, command: str, python_path: list[str] | None) -> None:
    # RGF-AC12 (RGF-B12), RGF-AC8
    repo = _repo(tmp_path, _entry("diagram", command, python_path))
    result = _check(repo)
    assert result.result == "FAIL" and not result.environmental


def test_rgf_b13_a_long_source_name_leaves_the_head_commit_and_build_in_the_finding_the_engine_keeps(
        tmp_path: Path) -> None:
    # RGF-AC12 (RGF-B13): the engine clips a finding's message to 200 characters; the commit and the build come first
    long = "deep/" * 60 + "src"
    repo = _repo(tmp_path, _failing(long))
    head = _git(repo, "rev-parse", "HEAD").strip()
    raw = _check(repo, GitFacts(head=head))
    assert raw.environmental
    kept, _ = normalise(raw)
    (finding,) = kept.findings
    assert len(raw.findings[0].message) > 200
    assert len(finding.message) <= 200
    assert head[:12] in finding.message and BUILD in finding.message
    assert finding.message.index(head[:12]) < finding.message.index(long[:20])
    assert "diagram" in finding.place


def test_rgf_b13_a_check_context_without_git_reads_unknown_for_the_commit(tmp_path: Path) -> None:
    # RGF-AC12 (RGF-B13)
    result = _check(_repo(tmp_path, _failing("installed")), git=None)
    assert result.environmental and "unknown" in result.findings[0].message
    again = _check(_repo(tmp_path / "second", _failing("installed")))
    assert "unknown" in again.findings[0].message


def test_rgf_b12_a_passing_command_that_reports_another_source_is_no_failure(tmp_path: Path) -> None:
    # RGF-AC12 (RGF-B12)
    repo = _repo(tmp_path, _entry("diagram", f"python3 tools/reporting.py {BUILD} installed 0", ["lib/src"]))
    result = _check(repo)
    assert result.result == "PASS"


def test_rgf_b12_a_python_path_written_with_a_dot_and_a_slash_equals_the_reported_source(tmp_path: Path) -> None:
    # RGF-AC12 (RGF-B12)
    result = _check(_repo(tmp_path, _failing("lib/src", ["./lib/src/"])))
    assert result.result == "FAIL" and not result.environmental
