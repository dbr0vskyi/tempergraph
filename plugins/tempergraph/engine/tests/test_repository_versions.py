"""The repository check of plugin versions (`.github/check-versions.py`, VER-B6, VER-B19 to VER-B27).

Each test builds a scratch git repository, commits a base and a head, and runs the script on the two revisions.
The comments name the criterion of the task (`AC <n>`) and the spec criterion each test proves.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from tests.conftest import REPO_ROOT

SCRIPT = REPO_ROOT / ".github" / "check-versions.py"
TOKEN = "abcdef123456"


# -- scratch repositories -------------------------------------------------------------------------------------


def git(root: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True).stdout.strip()


def put(root: Path, rel: str, content: str | dict[str, Any] | None = "x\n") -> None:
    path = root / rel
    if content is None:
        path.unlink()
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content if isinstance(content, str) else json.dumps(content, indent=2) + "\n", encoding="utf-8")


def commit(root: Path) -> str:
    git(root, "add", "-A")
    git(root, "commit", "-q", "--allow-empty", "-m", "change")
    return git(root, "rev-parse", "HEAD")


def check(root: Path, base: str, head: str) -> tuple[int, str]:
    got = subprocess.run([sys.executable, str(SCRIPT), "--base", base, "--head", head], cwd=root,
                         capture_output=True, text=True, check=False, timeout=60)
    return got.returncode, got.stdout + got.stderr


def notes_file(kind: str) -> str:
    return "engine/src/tempergraph/data/changelog/{v}.json" if kind == "eng" else "changes/{v}.json"


def manifest(root: Path, name: str, version: str | None) -> None:
    data: dict[str, Any] = {"name": name}
    if version is not None:
        data["version"] = version
    put(root, f"plugins/{name}/.claude-plugin/plugin.json", data)


def readable_notes(version: str, engine: bool = False) -> dict[str, Any]:
    """Change notes with one entry that holds the readable parts (RLC-B1): `line`, `group` and `release`."""
    release: dict[str, Any] = {"summary": "One change for a reader.", "highlights": ["One change."]}
    if engine:
        release["title"] = "One change"
        release["intro"] = "This version holds one change."
    notes: dict[str, Any] = {
        "schema_version": 1,
        "entries": [{
            "id": f"E{version}-1", "kind": "added", "breaking": False, "subject": "A new thing.",
            "migrate": {"action": "none", "reason": "nothing to change"}, "note": "A new thing is added.",
            "line": "A new thing is added.", "group": "Things",
        }],
        "release": release,
    }
    if engine:
        notes["engine_version"] = version
    return notes


def seed_engine(root: Path, name: str = "eng", version: str = "1.0.0", notes: bool = True) -> None:
    base = f"plugins/{name}"
    manifest(root, name, version)
    put(root, f"{base}/engine/src/tempergraph/constants.py", f'ENGINE_VERSION = "{version}"\n')
    put(root, f"{base}/engine/src/tempergraph/data/release.json", {"schema_version": 1, "engine_version": version})
    put(root, f"{base}/engine/pyproject.toml", f'[project]\nname = "tempergraph"\nversion = "{version}"\ndependencies = []\n')
    put(root, f"{base}/engine/src/tempergraph/core.py", "x = 1\n")
    put(root, f"{base}/engine/tests/test_core.py", "def test_x(): ...\n")
    put(root, f"{base}/docs/a.md", "doc\n")
    if notes:
        put(root, f"{base}/engine/src/tempergraph/data/changelog/{version}.json", readable_notes(version, engine=True))


def seed_package(root: Path, name: str = "pkg", version: str = "1.0.0", notes: bool = True) -> None:
    base = f"plugins/{name}"
    manifest(root, name, version)
    put(root, f"{base}/tempergraph.json", {"name": name, "entry": f"{name}:workflow", "step_files": ["rules/*.rule.md"]})
    put(root, f"{base}/stamp.json", {"workflow_version": f"{version}+{TOKEN}"})
    put(root, f"{base}/prompts/a.md", "prompt\n")
    put(root, f"{base}/workflow/{name}.py", "x = 1\n")
    put(root, f"{base}/workflow/pyproject.toml", '[project]\nname = "pkg"\nversion = "0.0.0"\ndependencies = ["requests"]\n')
    put(root, f"{base}/rules/r.rule.md", "rule\n")
    put(root, f"{base}/extra/x.txt", "extra\n")
    put(root, f"{base}/docs/a.md", "doc\n")
    put(root, f"{base}/evals/e.json", {"case": 1})
    put(root, f"{base}/tests/t.py", "def test_x(): ...\n")
    if notes:
        put(root, f"{base}/changes/{version}.json", readable_notes(version))


def seed_other(root: Path, name: str = "oth", version: str = "1.0.0", notes: bool = True) -> None:
    base = f"plugins/{name}"
    manifest(root, name, version)
    put(root, f"{base}/hooks/h.ts", "export {}\n")
    put(root, f"{base}/docs/a.md", "doc\n")
    put(root, f"{base}/tests/t.ts", "export {}\n")
    if notes:
        put(root, f"{base}/changes/{version}.json", readable_notes(version))


SEEDS = {"eng": seed_engine, "pkg": seed_package, "oth": seed_other}
SHIPPED = {"eng": "engine/src/tempergraph/core.py", "pkg": "prompts/a.md", "oth": "hooks/h.ts"}


def bump(root: Path, kind: str, version: str, notes: bool = True) -> None:
    """Raise a plugin's version in every file that states it, and add its change notes."""
    base = f"plugins/{kind}"
    manifest(root, kind, version)
    if kind == "eng":
        put(root, f"{base}/engine/src/tempergraph/constants.py", f'ENGINE_VERSION = "{version}"\n')
        put(root, f"{base}/engine/src/tempergraph/data/release.json", {"schema_version": 1, "engine_version": version})
        put(root, f"{base}/engine/pyproject.toml",
            f'[project]\nname = "tempergraph"\nversion = "{version}"\ndependencies = []\n')
    if kind == "pkg":
        put(root, f"{base}/stamp.json", {"workflow_version": f"{version}+{TOKEN}"})
    if notes:
        put(root, f"{base}/{notes_file(kind).format(v=version)}", readable_notes(version, engine=kind == "eng"))


def scratch(root: Path, *kinds: str, **versions: str) -> str:
    """Seed plugins of the given kinds, commit them and return the base revision."""
    for kind in kinds:
        SEEDS[kind](root, kind, versions.get(kind, "1.0.0"))
    return commit(root)


# -- VER-AC6: a changed shipped file under an unchanged version (AC 1, AC 2, AC 7) ---------------------------------


@pytest.mark.parametrize("kind", ["eng", "pkg", "oth"])
def test_changed_shipped_file_under_unchanged_version_fails(repo: Path, kind: str) -> None:
    # AC 1, AC 2, AC 7, VER-AC6
    base = scratch(repo, kind)
    put(repo, f"plugins/{kind}/{SHIPPED[kind]}", "changed\n")
    code, out = check(repo, base, commit(repo))
    assert code == 1, out
    assert kind in out and "1.0.0" in out and SHIPPED[kind] in out


def test_an_unchanged_repository_passes(repo: Path) -> None:
    # AC 1, AC 7, VER-AC6
    base = scratch(repo, "eng", "pkg", "oth")
    code, out = check(repo, base, base)
    assert code == 0, out


def test_five_of_seven_changed_files_are_named(repo: Path) -> None:
    # AC 2, AC 7, VER-AC6
    base = scratch(repo, "oth")
    for n in range(7):
        put(repo, f"plugins/oth/hooks/f{n}.ts", f"{n}\n")
    code, out = check(repo, base, commit(repo))
    assert code == 1, out
    assert [n for n in range(7) if f"hooks/f{n}.ts" in out] == [0, 1, 2, 3, 4]


@pytest.mark.parametrize("fact", ["constants", "pyproject", "release"])
def test_engine_version_raised_in_one_fact_and_not_in_the_manifest_fails(repo: Path, fact: str) -> None:
    # AC 4, AC 7, VER-AC6
    seed_engine(repo, "eng", "1.0.0")
    stated: dict[str, tuple[str, str | dict[str, Any], str]] = {
        "constants": ("plugins/eng/engine/src/tempergraph/constants.py", 'ENGINE_VERSION = "1.1.0"\n', "constants.py"),
        "pyproject": ("plugins/eng/engine/pyproject.toml",
                      '[project]\nname = "tempergraph"\nversion = "1.1.0"\ndependencies = []\n', "pyproject.toml"),
        "release": ("plugins/eng/engine/src/tempergraph/data/release.json",
                    {"schema_version": 1, "engine_version": "1.1.0"}, "release.json"),
    }
    rel, content, label = stated[fact]
    put(repo, rel, content)
    head = commit(repo)
    code, out = check(repo, head, head)
    assert code == 1, out
    assert "eng" in out and label in out and "1.0.0" in out and "1.1.0" in out


# -- VER-AC8: what counts as shipped content (AC 1, AC 6, AC 7) -----------------------------------------------------


def test_a_package_counts_its_template_and_not_its_docs(repo: Path) -> None:
    # AC 1, AC 6, AC 7, VER-AC8
    base = scratch(repo, "pkg")
    put(repo, "plugins/pkg/prompts/a.md", "changed\n")
    put(repo, "plugins/pkg/docs/a.md", "changed\n")
    code, out = check(repo, base, commit(repo))
    assert code == 1 and "prompts/a.md" in out and "docs/a.md" not in out, out


@pytest.mark.parametrize("rel", ["evals/e.json", "docs/a.md", "tests/t.py", "stamp.json", "README.md"])
def test_a_package_changed_outside_its_content_passes(repo: Path, rel: str) -> None:
    # AC 6, AC 7, VER-AC8
    base = scratch(repo, "pkg")
    put(repo, f"plugins/pkg/{rel}", {"workflow_version": f"1.0.0+{'0' * 12}"} if rel == "stamp.json" else "changed\n")
    code, out = check(repo, base, commit(repo))
    assert code == 0, out


def test_a_package_manifest_changed_outside_step_files_passes(repo: Path) -> None:
    # AC 6, AC 7, VER-AC8
    base = scratch(repo, "pkg")
    put(repo, "plugins/pkg/tempergraph.json",
        {"name": "pkg", "entry": "pkg:other", "docs": "provisional", "step_files": ["rules/*.rule.md"]})
    code, out = check(repo, base, commit(repo))
    assert code == 0, out


@pytest.mark.parametrize("rel", ["rules/r.rule.md", "workflow/pkg.py", "outcome.json", "judges/j.md", "skills/s/SKILL.md"])
def test_a_package_counts_its_declared_and_python_files(repo: Path, rel: str) -> None:
    # AC 1, AC 7, VER-AC8
    base = scratch(repo, "pkg")
    put(repo, f"plugins/pkg/{rel}", "changed\n")
    code, out = check(repo, base, commit(repo))
    assert code == 1 and rel in out, out


def test_a_pattern_moved_so_that_a_file_enters_the_set_counts(repo: Path) -> None:
    # AC 1, AC 7, VER-AC8
    base = scratch(repo, "pkg")
    put(repo, "plugins/pkg/tempergraph.json",
        {"name": "pkg", "entry": "pkg:workflow", "step_files": ["rules/*.rule.md", "extra/*.txt"]})
    code, out = check(repo, base, commit(repo))
    assert code == 1 and "extra/x.txt" in out, out


def test_a_pattern_with_a_double_star_crosses_folders_and_one_with_dots_matches_nothing(repo: Path) -> None:
    # AC 1, AC 7, VER-AC8
    seed_package(repo, "pkg")
    put(repo, "plugins/pkg/tempergraph.json",
        {"name": "pkg", "entry": "pkg:workflow", "step_files": ["deep/**/*.md", "../outside/*", "/abs/*"]})
    put(repo, "plugins/pkg/deep/a/b/c.md", "x\n")
    put(repo, "plugins/pkg/outside/o.md", "x\n")
    base = commit(repo)
    put(repo, "plugins/pkg/deep/a/b/c.md", "changed\n")
    put(repo, "plugins/pkg/outside/o.md", "changed\n")
    code, out = check(repo, base, commit(repo))
    assert code == 1 and "deep/a/b/c.md" in out and "outside/o.md" not in out, out


def test_a_package_dependency_change_counts_and_another_change_of_its_pyproject_does_not(repo: Path) -> None:
    # AC 1, AC 6, AC 7, VER-AC8
    base = scratch(repo, "pkg")
    path = "plugins/pkg/workflow/pyproject.toml"
    put(repo, path, '[project]\nname = "pkg"\nversion = "0.0.1"\ndependencies = ["requests"]\n')
    other = commit(repo)
    assert check(repo, base, other)[0] == 0
    put(repo, path, '[project]\nname = "pkg"\nversion = "0.0.1"\ndependencies = ["requests", "rich"]\n')
    code, out = check(repo, other, commit(repo))
    assert code == 1 and "workflow/pyproject.toml" in out, out


def test_the_engine_plugin_ignores_docs_and_engine_tests_and_counts_the_rest(repo: Path) -> None:
    # AC 1, AC 6, AC 7, VER-AC8
    base = scratch(repo, "eng")
    put(repo, "plugins/eng/docs/a.md", "changed\n")
    put(repo, "plugins/eng/engine/tests/test_core.py", "changed\n")
    assert check(repo, base, commit(repo))[0] == 0
    put(repo, "plugins/eng/engine/src/tempergraph/core.py", "changed\n")
    code, out = check(repo, base, commit(repo))
    assert code == 1 and "engine/src/tempergraph/core.py" in out, out


def test_another_plugin_ignores_docs_and_tests_and_counts_evals(repo: Path) -> None:
    # AC 1, AC 6, AC 7, VER-AC8
    base = scratch(repo, "oth")
    put(repo, "plugins/oth/docs/a.md", "changed\n")
    put(repo, "plugins/oth/tests/t.ts", "changed\n")
    assert check(repo, base, commit(repo))[0] == 0
    put(repo, "plugins/oth/evals/e.json", "new\n")
    code, out = check(repo, base, commit(repo))
    assert code == 1 and "evals/e.json" in out, out


# -- VER-AC9, VER-AC10, VER-AC13: change notes, version format and order, a plugin with no earlier version ---------


@pytest.mark.parametrize("kind", ["eng", "pkg", "oth"])
def test_a_raised_version_needs_its_change_notes(repo: Path, kind: str) -> None:
    # AC 3, AC 5, AC 7, VER-AC9
    base = scratch(repo, kind)
    bump(repo, kind, "1.1.0", notes=False)
    code, out = check(repo, base, commit(repo))
    assert code == 1 and notes_file(kind).format(v="1.1.0") in out, out
    put(repo, f"plugins/{kind}/{notes_file(kind).format(v='1.1.0')}", readable_notes("1.1.0", engine=kind == "eng"))
    fixed = commit(repo)
    assert check(repo, base, fixed)[0] == 0


# -- VER-AC15: change notes that hold no entry (AC 11) ---------------------------------------------------------------

EMPTY_NOTES: dict[str, str | dict[str, Any]] = {
    "empty text": "",
    "whitespace": "  \n",
    "not json": "{not json",
    "no entries list": {"schema_version": 1},
    "entries not a list": {"schema_version": 1, "entries": {"id": "x"}},
    "empty entries": {"schema_version": 1, "entries": []},
    "entries without an object": {"schema_version": 1, "entries": ["x"]},
}


@pytest.mark.parametrize("kind", ["eng", "pkg", "oth"])
@pytest.mark.parametrize("case", sorted(EMPTY_NOTES))
def test_a_raised_version_whose_notes_hold_no_entry_fails_naming_the_file(repo: Path, kind: str, case: str) -> None:
    # VER-AC15, AC 11
    base = scratch(repo, kind)
    bump(repo, kind, "1.1.0", notes=False)
    rel = notes_file(kind).format(v="1.1.0")
    put(repo, f"plugins/{kind}/{rel}", EMPTY_NOTES[case])
    code, out = check(repo, base, commit(repo))
    assert code == 1 and f"plugins/{kind}/{rel}" in out, out


@pytest.mark.parametrize("kind", ["eng", "pkg", "oth"])
def test_a_raised_version_whose_notes_hold_one_entry_with_the_readable_parts_passes(repo: Path, kind: str) -> None:
    # VER-AC15, AC 11
    base = scratch(repo, kind)
    bump(repo, kind, "1.1.0", notes=False)
    put(repo, f"plugins/{kind}/{notes_file(kind).format(v='1.1.0')}", readable_notes("1.1.0", engine=kind == "eng"))
    code, out = check(repo, base, commit(repo))
    assert code == 0, out


@pytest.mark.parametrize("kind", ["eng", "pkg", "oth"])
def test_a_raised_version_whose_notes_hold_one_entry_with_no_readable_parts_fails_naming_the_file(
        repo: Path, kind: str) -> None:
    # VER-AC15, RLC-AC4, AC 2
    base = scratch(repo, kind)
    bump(repo, kind, "1.1.0", notes=False)
    rel = f"plugins/{kind}/{notes_file(kind).format(v='1.1.0')}"
    put(repo, rel, {"schema_version": 1, "entries": [{"id": "E1.1.0-1"}]})
    code, out = check(repo, base, commit(repo))
    assert code == 1 and rel in out, out


def test_a_version_that_falls_fails(repo: Path) -> None:
    # AC 5, AC 7, VER-AC10
    base = scratch(repo, "oth", oth="1.2.0")
    bump(repo, "oth", "1.1.9")
    code, out = check(repo, base, commit(repo))
    assert code == 1 and "oth" in out and "1.1.9" in out and "1.2.0" in out, out


@pytest.mark.parametrize("bad", ["1.2.3-beta", "1.0", "1.2.3.4", " 1.2.3", "v1.2.3", "1.2.x"])
def test_a_version_that_is_not_major_minor_patch_fails(repo: Path, bad: str) -> None:
    # AC 5, AC 7, VER-AC10
    base = scratch(repo, "oth")
    bump(repo, "oth", bad)
    code, out = check(repo, base, commit(repo))
    assert code == 1 and "oth" in out and bad in out, out


def test_a_version_written_in_other_digits_fails(repo: Path) -> None:
    # AC 5, AC 7, VER-AC10
    base = scratch(repo, "oth")
    bump(repo, "oth", "١.٢.٣")
    code, out = check(repo, base, commit(repo))
    assert code == 1 and "oth" in out, out


def test_a_missing_version_fails(repo: Path) -> None:
    # AC 5, AC 7, VER-AC10
    base = scratch(repo, "oth")
    manifest(repo, "oth", None)
    code, out = check(repo, base, commit(repo))
    assert code == 1 and "oth" in out and "version" in out, out


def test_versions_are_compared_as_numbers(repo: Path) -> None:
    # AC 5, AC 7, VER-AC10
    base = scratch(repo, "oth", oth="1.9.0")
    bump(repo, "oth", "1.10.0")
    code, out = check(repo, base, commit(repo))
    assert code == 0, out


def test_a_plugin_added_at_the_head_passes_with_a_valid_version_and_its_notes(repo: Path) -> None:
    # AC 5, AC 7, VER-AC10
    base = commit(repo)
    seed_other(repo, "oth", "0.0.1")
    code, out = check(repo, base, commit(repo))
    assert code == 0, out


def test_a_plugin_added_at_the_head_fails_with_an_invalid_version(repo: Path) -> None:
    # AC 5, AC 7, VER-AC10
    base = commit(repo)
    seed_other(repo, "oth", "1.0")
    code, out = check(repo, base, commit(repo))
    assert code == 1 and "oth" in out and "1.0" in out, out


def test_a_plugin_added_at_the_head_fails_without_its_notes(repo: Path) -> None:
    # AC 3, AC 5, AC 7, VER-AC9, VER-AC10
    base = commit(repo)
    seed_other(repo, "oth", "0.0.1", notes=False)
    code, out = check(repo, base, commit(repo))
    assert code == 1 and "changes/0.0.1.json" in out, out


def test_a_base_whose_manifest_has_no_valid_version_is_read_as_no_earlier_version(repo: Path) -> None:
    # AC 5, AC 7, VER-AC10
    base = scratch(repo, "oth", oth="1.0")
    put(repo, "plugins/oth/changes/1.0.0.json", readable_notes("1.0.0"))
    manifest(repo, "oth", "1.0.0")
    code, out = check(repo, base, commit(repo))
    assert code == 0, out


@pytest.mark.parametrize("missing", ["base", "head"])
def test_a_revision_the_repository_does_not_hold_fails_naming_it(repo: Path, missing: str) -> None:
    # AC 5, AC 7, VER-AC13
    head = commit(repo)
    ghost = "0123456789abcdef0123456789abcdef01234567"
    code, out = check(repo, ghost if missing == "base" else head, ghost if missing == "head" else head)
    assert code == 2 and ghost in out, out


def test_a_plugin_with_no_manifest_at_the_head_is_not_checked(repo: Path) -> None:
    # AC 1, AC 7, VER-B6
    base = scratch(repo, "oth")
    put(repo, "plugins/oth/.claude-plugin/plugin.json", None)
    put(repo, "plugins/oth/hooks/h.ts", "changed\n")
    code, out = check(repo, base, commit(repo))
    assert code == 0, out


def test_a_repository_with_no_plugins_folder_passes(repo: Path) -> None:
    # AC 1, AC 7, VER-B6
    head = commit(repo)
    assert check(repo, head, head)[0] == 0


# -- VER-AC11: the version facts agree (AC 4, AC 7) -------------------------------------------------------------------


def test_a_stamp_that_names_another_version_than_the_manifest_fails(repo: Path) -> None:
    # AC 4, AC 7, VER-AC11
    seed_package(repo, "pkg", "0.3.0")
    put(repo, "plugins/pkg/stamp.json", {"workflow_version": f"0.2.0+{TOKEN}"})
    head = commit(repo)
    code, out = check(repo, head, head)
    assert code == 1 and "pkg" in out and "0.3.0" in out and "0.2.0" in out, out


def test_a_stamp_that_names_the_manifests_version_passes(repo: Path) -> None:
    # AC 4, AC 7, VER-AC11
    seed_package(repo, "pkg", "0.3.0")
    head = commit(repo)
    assert check(repo, head, head)[0] == 0


@pytest.mark.parametrize("stamp", [None, {}, {"workflow_version": "+abc"}])
def test_a_stamp_that_states_no_version_is_not_compared(repo: Path, stamp: dict[str, str] | None) -> None:
    # AC 4, AC 7, VER-AC11
    seed_package(repo, "pkg", "0.3.0")
    put(repo, "plugins/pkg/stamp.json", stamp)
    head = commit(repo)
    assert check(repo, head, head)[0] == 0


@pytest.mark.parametrize("entry", [{"name": "other", "source": "./plugins/oth"}, {"name": "oth", "source": "./elsewhere"}])
def test_a_catalog_entry_that_states_another_version_fails(repo: Path, entry: dict[str, str]) -> None:
    # AC 4, AC 7, VER-AC11 (an entry matches by its source, or by its name)
    seed_other(repo, "oth", "1.0.0")
    put(repo, ".claude-plugin/marketplace.json", {"name": "m", "plugins": [{**entry, "version": "0.9.0"}]})
    head = commit(repo)
    code, out = check(repo, head, head)
    assert code == 1 and "oth" in out and "0.9.0" in out and "1.0.0" in out, out


@pytest.mark.parametrize("extra", [{"version": "1.0.0"}, {}])
def test_a_catalog_entry_that_states_the_manifests_version_or_none_passes(repo: Path, extra: dict[str, str]) -> None:
    # AC 4, AC 7, VER-AC11
    seed_other(repo, "oth", "1.0.0")
    put(repo, ".claude-plugin/marketplace.json",
        {"name": "m", "plugins": [{"name": "oth", "source": "./plugins/oth", **extra},
                                  {"name": "nobody", "source": "./plugins/nobody", "version": "9.9.9"}]})
    head = commit(repo)
    assert check(repo, head, head)[0] == 0


def test_two_failing_plugins_are_both_reported(repo: Path) -> None:
    # AC 2, AC 7, VER-AC11
    base = scratch(repo, "pkg", "oth")
    put(repo, "plugins/pkg/prompts/a.md", "changed\n")
    put(repo, "plugins/oth/hooks/h.ts", "changed\n")
    code, out = check(repo, base, commit(repo))
    assert code == 1 and "prompts/a.md" in out and "hooks/h.ts" in out, out


# -- VER-AC12: the CI job (AC 8) -------------------------------------------------------------------------------------

WORKFLOW = REPO_ROOT / ".github" / "workflows" / "ci.yml"
SCOPE = "github.event_name == 'push' || github.base_ref == 'main'"


def job_block(name: str) -> list[str]:
    """The lines of one job of the CI workflow, from its key to the next job (read as text)."""
    lines = WORKFLOW.read_text(encoding="utf-8").splitlines()
    start = lines.index(f"  {name}:")
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("  ") and not lines[i].startswith("   ")
                and lines[i].strip().endswith(":")), len(lines))
    return lines[start:end]


def job_level_ifs(block: list[str]) -> list[str]:
    return [line for line in block if line.startswith("    if:")]


def test_the_ci_workflow_has_a_job_of_its_own_that_runs_the_script() -> None:
    # AC 8, VER-AC12
    block = "\n".join(job_block("versions"))
    assert ".github/check-versions.py" in block
    assert "fetch-depth: 0" in block


def test_the_pull_request_step_compares_with_the_merge_base() -> None:
    # AC 8, VER-AC12
    block = "\n".join(job_block("versions"))
    assert "github.event.pull_request.head.sha" in block
    assert "github.base_ref" in block
    assert 'git merge-base "origin/$BASE_REF" "$HEAD_SHA"' in block
    assert '--head "$HEAD_SHA"' in block


def test_the_push_step_compares_with_the_previous_tip() -> None:
    # AC 8, VER-AC12
    block = "\n".join(job_block("versions"))
    assert "github.event.before" in block
    assert '--base "$BEFORE" --head "$GITHUB_SHA"' in block


def test_the_scope_of_the_job_is_one_line_and_the_engine_job_has_none() -> None:
    # AC 8, VER-AC12
    assert job_level_ifs(job_block("versions")) == [f"    if: {SCOPE}"]
    # The suite's jobs run on every pull request; the `engine` jobs that gather their results run even when one failed.
    assert job_level_ifs(job_block("lint")) == []
    assert job_level_ifs(job_block("suite")) == []
    assert job_level_ifs(job_block("engine")) == ["    if: always()"]


def test_pull_requests_are_not_filtered_by_branch_so_the_engine_job_runs_on_every_one() -> None:
    # AC 8, VER-AC12
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "\n  pull_request:\n  push:\n" in text


# -- the limits of the script, the local command and the spec (AC 9, AC 10) ------------------------------------------

RUN_LIMIT_SECONDS = 10
SPEC = REPO_ROOT / "plugins" / "tempergraph" / "docs" / "specs" / "version-metadata.spec.md"


def test_the_script_imports_only_the_standard_library() -> None:
    # AC 9
    import ast

    tree = ast.parse(SCRIPT.read_text(encoding="utf-8"))
    imported = {alias.name.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.Import)
                for alias in node.names}
    imported |= {(node.module or "").split(".")[0] for node in ast.walk(tree)
                 if isinstance(node, ast.ImportFrom) and node.level == 0}
    assert imported and imported <= set(sys.stdlib_module_names), sorted(imported - set(sys.stdlib_module_names))


def test_the_script_runs_on_this_repository_within_its_limit() -> None:
    # AC 9
    import time

    started = time.monotonic()
    got = subprocess.run([sys.executable, str(SCRIPT), "--base", "HEAD", "--head", "HEAD"], cwd=REPO_ROOT,
                         capture_output=True, text=True, check=False, timeout=60)
    assert got.returncode == 0, got.stdout + got.stderr
    assert time.monotonic() - started < RUN_LIMIT_SECONDS


def test_contributing_gives_the_local_command_and_the_notes_file_of_another_plugin() -> None:
    # AC 9
    text = (REPO_ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
    assert "python .github/check-versions.py" in text
    assert "changes/<version>.json" in text


def test_the_spec_states_the_release_parity_for_every_plugin_within_its_budget() -> None:
    # AC 10, VER-B6
    import re

    from tests.conftest import workflow_names

    text = SPEC.read_text(encoding="utf-8")
    start = text.index("### VER-B6 ")
    section = text[start:text.index("\n### ", start + 1)]
    assert "a folder under `plugins/` with a `.claude-plugin/plugin.json` at the head" in section
    assert "engine" not in section
    for number in ("VER-B29", "VER-B30", "VER-B31", "VER-B32"):  # AC 10
        assert f"### {number} " in text, number
    assert len(text.splitlines()) <= 400 and len(text.encode("utf-8")) <= 30_720
    for name in workflow_names():
        assert not re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", text), name
