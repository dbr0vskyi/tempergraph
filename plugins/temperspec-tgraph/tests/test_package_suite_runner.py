"""How the package's own suite is spread over processes (PTS-B1 to PTS-B8): real nested `python -m pytest` runs of the
package's own pytest configuration over small generated folders of test files, and over package test files.

No nested run starts inside a worker of this run: its environment is a copy less every `PYTEST_XDIST*` name. A
scratch folder has no `conftest.py` above it, so the package's `tests/conftest.py` is registered through
`PYTEST_PLUGINS`, as a conftest of the rootdir is registered for a start in the package's folder."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

PACKAGE = Path(__file__).resolve().parents[1]
FILES = 8
PER_FILE = 3


def _expected_workers() -> int:
    return min(os.cpu_count() or 1, 4)


def _env(**extra: str) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTEST_XDIST")}
    env.update(extra)
    return env


def _scratch_env(plugins: Path | None = None) -> dict[str, str]:
    """`plugins` is a folder holding `given_durations.py`, loaded after the package's conftest."""
    held = [p for p in os.environ.get("PYTHONPATH", "").split(os.pathsep) if p]
    names, path = ["conftest"], [str(PACKAGE / "tests"), *held]
    if plugins is not None:
        names.append("given_durations")
        path.append(str(plugins))
    return _env(PYTEST_PLUGINS=",".join(names), PYTHONPATH=os.pathsep.join(path))


def _scratch_start(scratch: Path, *args: str, target: Path | None = None,
                   plugins: Path | None = None) -> subprocess.CompletedProcess[str]:
    """The package's own pytest configuration over a folder outside the package."""
    cmd = [sys.executable, "-m", "pytest", "-c", str(PACKAGE / "pytest.ini"), "--rootdir", str(scratch),
           "-p", "no:cacheprovider", *args, str(target or scratch)]
    return subprocess.run(cmd, cwd=scratch, env=_scratch_env(plugins), capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, timeout=600, check=False)


def _package_start(*args: str) -> subprocess.CompletedProcess[str]:
    """A start in the package's folder, as a person or a gate starts it."""
    return subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", *args], cwd=PACKAGE,
                          env=_env(), capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=900,
                          check=False)


def _prefixes(output: str) -> set[str]:
    return set(re.findall(r"\[(gw\d+)\]", output))


def _counts(output: str) -> dict[str, int]:
    for line in reversed(output.strip().splitlines()):
        found = re.findall(r"(\d+) (passed|failed|skipped|error|errors)", line)
        if found and " in " in line:
            return {word: int(n) for n, word in found}
    return {}


def _write(folder: Path, name: str, body: str) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / name
    path.write_text(body, encoding="utf-8")
    return path


@pytest.fixture(scope="module")
def sleepers(tmp_path_factory: pytest.TempPathFactory) -> Path:
    folder = tmp_path_factory.mktemp("sleepers")
    for n in range(FILES):
        body = "import time\n\n" + "".join(f"def test_t{i}():\n    time.sleep(0.1)\n\n" for i in range(PER_FILE))
        _write(folder, f"test_file{n}.py", body)
    return folder


def test_pts_ac1_default_run_spreads_the_tests_over_workers(sleepers: Path) -> None:  # PTS-AC1
    run = _scratch_start(sleepers, "-v")
    assert run.returncode == 0, run.stdout + run.stderr
    assert _counts(run.stdout) == {"passed": FILES * PER_FILE}
    prefixes = _prefixes(run.stdout)
    if _expected_workers() < 2:
        assert not prefixes
    else:
        assert 2 <= len(prefixes) <= _expected_workers(), run.stdout
    assert len(prefixes) <= 4


def test_pts_ac2_n_zero_runs_one_process_and_counts_the_same_tests(sleepers: Path) -> None:  # PTS-AC2
    default = _scratch_start(sleepers, "-v")
    single = _scratch_start(sleepers, "-n", "0", "-v")
    assert single.returncode == 0, single.stdout + single.stderr
    assert not _prefixes(single.stdout)
    assert _counts(single.stdout) == _counts(default.stdout) == {"passed": FILES * PER_FILE}


def test_pts_ac3_a_missing_runner_runs_one_process_and_names_it(sleepers: Path) -> None:  # PTS-AC3
    blocked = _scratch_start(sleepers, "-p", "no:xdist", "-v")
    out = blocked.stdout + blocked.stderr
    assert blocked.returncode == 0, out
    assert "unrecognized arguments" not in out and "no such option" not in out
    assert not _prefixes(out)
    assert _counts(blocked.stdout) == {"passed": FILES * PER_FILE}
    assert "pytest-xdist" in out
    present = _scratch_start(sleepers, "-v")
    assert "pytest-xdist" not in present.stdout + present.stderr


def test_pts_ac4_default_options_replaced_run_one_package_file_in_one_process() -> None:  # PTS-AC4, task AC 2
    run = _package_start("-o", "addopts=", "-v", "tests/test_package_neutrality.py")
    out = run.stdout + run.stderr
    assert run.returncode == 0, out
    assert "[gw" not in out
    assert not re.search(r"\d+ workers?\b", out) and "created:" not in out


def test_pts_ac1_a_start_naming_package_files_runs_on_workers() -> None:  # PTS-AC1
    run = _package_start("-v", "tests/test_package_neutrality.py", "tests/test_package_facts.py")
    out = run.stdout + run.stderr
    assert run.returncode == 0, out
    if _expected_workers() < 2:
        assert not _prefixes(out)
    else:
        assert 2 <= len(_prefixes(out)) <= _expected_workers(), out


def test_pts_ac6_a_failed_test_ends_the_output_with_the_count_and_exit_code_1(tmp_path: Path) -> None:  # PTS-AC6, task AC 6
    folder = tmp_path / "failing"
    _write(folder, "test_bad.py", "def test_bad():\n    assert False\n")
    for n in range(4):
        _write(folder, f"test_ok{n}.py", "def test_ok():\n    pass\n")
    run = _scratch_start(folder, "-v")
    last = [ln for ln in run.stdout.strip().splitlines() if ln.strip()][-1]
    assert run.returncode == 1, run.stdout + run.stderr
    assert "1 failed" in last and "4 passed" in last, run.stdout
    if _expected_workers() >= 2:
        assert _prefixes(run.stdout)

    good = tmp_path / "passing"
    for n in range(5):
        _write(good, f"test_ok{n}.py", "def test_ok():\n    pass\n")
    clean = _scratch_start(good, "-v")
    assert clean.returncode == 0, clean.stdout + clean.stderr
    assert not re.search(r"\bfailed\b", clean.stdout)
    assert _counts(clean.stdout) == {"passed": 5}


def _durations_calls(output: str) -> list[tuple[str, str]]:
    return re.findall(r"^\s*(\d+\.\d+)s call\s+(\S+)", output, flags=re.M)


GIVEN_DURATIONS = """\
import pytest


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item, call):
    report = yield
    report.duration = 100 + int(item.name.removeprefix("test_t")) if report.when == "call" else 0
    return report
"""


def test_pts_ac7_the_twenty_slowest_tests_are_listed_with_their_seconds(  # PTS-AC7, task AC 5, AC 1, AC 2, AC 3
        tmp_path: Path) -> None:
    folder = tmp_path / "durations"
    for n in range(5):
        _write(folder, f"test_d{n}.py", "".join(f"def test_t{n * 5 + i:02d}():\n    pass\n\n" for i in range(5)))
    plugins = tmp_path / "plugins"
    _write(plugins, "given_durations.py", GIVEN_DURATIONS)
    expected = [(f"{100 + i}.00", f"test_d{i // 5}.py::test_t{i:02d}") for i in range(24, 4, -1)]
    for extra in ((), ("-n", "0")):
        run = _scratch_start(folder, *extra, plugins=plugins)
        assert run.returncode == 0, run.stdout + run.stderr
        assert _counts(run.stdout) == {"passed": 25}
        assert _durations_calls(run.stdout) == expected, run.stdout


def test_pts_ac8_a_pytest_child_of_a_test_on_a_worker_is_no_worker(tmp_path: Path) -> None:  # PTS-AC8, task AC 6
    folder = tmp_path / "nesting"
    probe = "import os\n\ndef test_p():\n    print('XDIST=' + ','.join(sorted(k for k in os.environ if k.startswith('PYTEST_XDIST'))))\n"
    child_files = tmp_path / "child_files"
    for n in range(4):
        body = "import time\n\n" + "".join(f"def test_t{i}():\n    time.sleep(0.1)\n\n" for i in range(3))
        _write(child_files, f"test_c{n}.py", body)
    launcher = f"""\
import os
import re
import subprocess
import sys
from pathlib import Path

PACKAGE = Path({str(PACKAGE)!r})
PROBE = Path({str(_write(tmp_path / "probe", "test_probe.py", probe))!r})
CHILD_FILES = Path({str(child_files)!r})


def _run(cmd, cwd):
    return subprocess.run(cmd, cwd=cwd, env=dict(os.environ), capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, timeout=300, check=False)


def test_child_with_n_zero_finds_no_worker_name():
    run = _run([sys.executable, "-m", "pytest", "-n", "0", "-s", "-p", "no:cacheprovider", "-o", "addopts=",
                str(PROBE)], PROBE.parent)
    assert run.returncode == 0, run.stdout + run.stderr
    assert "XDIST=" in run.stdout and re.search(r"XDIST=\\s", run.stdout), run.stdout


def test_child_under_the_package_configuration_runs_on_workers_of_its_own():
    run = _run([sys.executable, "-m", "pytest", "-c", str(PACKAGE / "pytest.ini"), "--rootdir", str(CHILD_FILES),
                "-p", "no:cacheprovider", "-v", str(CHILD_FILES)], CHILD_FILES)
    assert run.returncode == 0, run.stdout + run.stderr
    seen = set(re.findall(r"\\[(gw\\d+)\\]", run.stdout))
    expected = min(os.cpu_count() or 1, 4)
    assert len(seen) >= (2 if expected >= 2 else 0), run.stdout
"""
    _write(folder, "test_launch0.py", launcher)
    _write(folder, "test_launch1.py", "def test_filler():\n    pass\n")
    _write(folder, "test_launch2.py", "def test_filler():\n    pass\n")
    run = _scratch_start(folder, "-v")
    assert run.returncode == 0, run.stdout + run.stderr
    assert _counts(run.stdout) == {"passed": 4}, run.stdout
    if _expected_workers() >= 2:
        assert _prefixes(run.stdout)
