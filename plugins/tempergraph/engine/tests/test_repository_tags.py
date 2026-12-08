"""The tag script (`.github/tag-versions.py`, version-tags spec: VTG-B1 to VTG-B15).

Each test builds a scratch git repository with a bare remote, runs the script on a head and reads the remote.
The comments name the criterion of the task (`AC <n>`) and the spec criterion each test proves.
"""

from __future__ import annotations

import json
import re
import stat
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from tests.conftest import REPO_ROOT

SCRIPT = REPO_ROOT / ".github" / "tag-versions.py"
GHOST = "0123456789abcdef0123456789abcdef01234567"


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


def notes_rel(folder: str, version: str, engine: bool) -> str:
    base = f"plugins/{folder}"
    if engine:
        return f"{base}/engine/src/tempergraph/data/changelog/{version}.json"
    return f"{base}/changes/{version}.json"


def plugin(root: Path, folder: str, version: str, *, name: str | None = None, engine: bool = False,
           entries: list[Any] | None = None, release: dict[str, Any] | None = None) -> None:
    """Write a plugin's manifest and the change notes of its version; `release` is written as the notes' `release`."""
    base = f"plugins/{folder}"
    put(root, f"{base}/.claude-plugin/plugin.json", {"name": name or folder, "version": version})
    if engine:
        put(root, f"{base}/engine/src/tempergraph/data/release.json", {"schema_version": 1, "engine_version": version})
    if entries is None:
        entries = [{"id": f"{folder}-{version}-1", "subject": f"Change of {folder}"}]
    notes: dict[str, Any] = {"schema_version": 1, "entries": entries}
    if release is not None:
        notes["release"] = release
    put(root, notes_rel(folder, version, engine), notes)


@pytest.fixture
def remote(repo: Path, tmp_path: Path) -> Path:
    """A bare repository that is the `origin` of the scratch repository."""
    bare = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True, capture_output=True)
    git(repo, "remote", "add", "origin", str(bare))
    git(repo, "push", "-q", "origin", "main")
    return bare


def refs(bare: Path) -> str:
    return git(bare, "for-each-ref", "--format=%(objectname) %(refname)")


def remote_tags(bare: Path) -> list[str]:
    return git(bare, "tag", "-l").splitlines()


def tag_on_remote(root: Path, tag: str, rev: str, annotated: bool = True) -> None:
    """Create a tag and push it to `origin` by the test's own hand."""
    git(root, "tag", *(["-a", "-m", "by hand"] if annotated else []), tag, rev)
    git(root, "push", "-q", "origin", f"refs/tags/{tag}")


def run_tags(root: Path, head: str, *extra: str, remote_name: str = "origin") -> tuple[int, str]:
    got = subprocess.run([sys.executable, str(SCRIPT), "--head", head, "--remote", remote_name, *extra], cwd=root,
                         capture_output=True, text=True, check=False, timeout=60)
    return got.returncode, got.stdout + got.stderr


def raised_pair(repo: Path) -> str:
    """Two plugins `a` and `b` whose versions have no tag, committed and pushed; returns the head."""
    plugin(repo, "a", "1.0.0")
    plugin(repo, "b", "2.0.0")
    head = commit(repo)
    git(repo, "push", "-q", "origin", "main")
    return head


# -- VTG-AC1, VTG-AC2: a version without a tag gets one --------------------------------------------------------


def test_a_version_without_a_tag_gets_an_annotated_tag_named_from_its_manifest(repo: Path, remote: Path) -> None:
    # VTG-AC1, AC 1
    plugin(repo, "folder", "1.2.0", name="named")
    head = commit(repo)
    git(repo, "push", "-q", "origin", "main")
    code, out = run_tags(repo, head)
    assert code == 0, out
    assert remote_tags(remote) == ["named--v1.2.0"]
    assert git(remote, "cat-file", "-t", "refs/tags/named--v1.2.0") == "tag"
    assert git(remote, "rev-list", "-n", "1", "named--v1.2.0") == head
    assert f"tagged named--v1.2.0 {head}" in out


def test_a_manifest_name_that_begins_with_a_dash_is_a_tag_name_git_refuses_and_fails_only_that_plugin(
        repo: Path, remote: Path) -> None:
    # VTG-AC1, AC 1: git refuses a tag name that begins with `-` (even after `--`), so it is read as a tag name that
    # fails that plugin and not as an option of `git tag`; the other plugin still gets its tag.
    plugin(repo, "folder", "1.0.0", name="-dash")
    plugin(repo, "b", "1.0.0")
    head = commit(repo)
    git(repo, "push", "-q", "origin", "main")
    code, out = run_tags(repo, head)
    assert code == 1, out
    line = next(line for line in out.splitlines() if "-dash--v1.0.0" in line)
    assert line.startswith("FAIL -dash--v1.0.0") and "not a valid tag name" in line, out
    assert remote_tags(remote) == ["b--v1.0.0"]


def test_a_head_that_raises_two_plugins_gets_two_tags_on_one_commit(repo: Path, remote: Path) -> None:
    # VTG-AC2, AC 5
    head = raised_pair(repo)
    code, out = run_tags(repo, head)
    assert code == 0, out
    assert remote_tags(remote) == ["a--v1.0.0", "b--v2.0.0"]
    assert {git(remote, "rev-list", "-n", "1", t) for t in remote_tags(remote)} == {head}


# -- VTG-AC3: only new tags are written ------------------------------------------------------------------------


def test_the_remote_changes_only_by_the_new_tags(repo: Path, remote: Path) -> None:
    # VTG-AC3, AC 1, AC 3
    plugin(repo, "z", "1.0.0")
    first = commit(repo)
    tag_on_remote(repo, "old--v0.1.0", first)
    plugin(repo, "a", "1.0.0")
    head = commit(repo)
    git(repo, "push", "-q", "origin", "main")
    before = set(refs(remote).splitlines())
    tag_on_remote_names = {line.split(" ", 1)[1] for line in before}
    assert "refs/tags/old--v0.1.0" in tag_on_remote_names
    code, out = run_tags(repo, head)
    assert code == 0, out  # `z` and `a` have no tag on the remote: both get one
    after = set(refs(remote).splitlines())
    assert before <= after
    assert {line.split(" ", 1)[1] for line in after - before} == {"refs/tags/a--v1.0.0", "refs/tags/z--v1.0.0"}


def test_the_script_holds_no_forced_push_no_tag_deletion_and_no_deletion_refspec() -> None:
    # VTG-AC3, AC 3
    text = SCRIPT.read_text(encoding="utf-8")
    for word in ("--force", "--delete", "force-with-lease"):
        assert word not in text, word
    for quoted in ('"-f"', "'-f'", '"-d"', "'-d'", '"-D"', "'-D'"):
        assert quoted not in text, quoted
    assert not re.search(r"""f?["'][+:][^\s"']""", text)


# -- VTG-AC4: a second run creates nothing ---------------------------------------------------------------------


@pytest.mark.parametrize("annotated", [True, False])
def test_a_second_run_leaves_the_remote_as_it_was(repo: Path, remote: Path, annotated: bool) -> None:
    # VTG-AC4, AC 2
    plugin(repo, "a", "1.0.0")
    head = commit(repo)
    git(repo, "push", "-q", "origin", "main")
    if annotated:
        assert run_tags(repo, head)[0] == 0
    else:
        tag_on_remote(repo, "a--v1.0.0", head, annotated=False)
    before = refs(remote)
    code, out = run_tags(repo, head)
    assert code == 0, out
    assert refs(remote) == before
    assert "no tags created" in out


# -- VTG-AC5: a tag on an earlier commit of the history passes -------------------------------------------------


@pytest.mark.parametrize("annotated", [True, False])
def test_an_unchanged_plugin_with_its_tag_on_an_earlier_commit_gets_no_tag_and_no_failure(
        repo: Path, remote: Path, annotated: bool) -> None:
    # VTG-AC5, AC 5
    plugin(repo, "a", "1.0.0")
    plugin(repo, "b", "1.0.0")
    plugin(repo, "c", "1.0.0")
    first = commit(repo)
    tag_on_remote(repo, "c--v1.0.0", first, annotated=annotated)
    tag_before = git(remote, "rev-parse", "refs/tags/c--v1.0.0")
    plugin(repo, "a", "1.1.0")
    plugin(repo, "b", "1.1.0")
    head = commit(repo)
    git(repo, "push", "-q", "origin", "main")
    code, out = run_tags(repo, head)
    assert code == 0, out
    assert "FAIL" not in out
    assert remote_tags(remote) == ["a--v1.1.0", "b--v1.1.0", "c--v1.0.0"]
    assert git(remote, "rev-parse", "refs/tags/c--v1.0.0") == tag_before
    assert git(remote, "rev-list", "-n", "1", "a--v1.1.0") == head


# -- VTG-AC6, VTG-AC7: a tag outside the history fails the plugin ----------------------------------------------


def outside_tag(repo: Path, tag: str) -> tuple[str, str]:
    """Commit a plugin on main, tag a commit of another branch with `tag`, and return (head, tagged commit)."""
    plugin(repo, "a", "1.0.0")
    base = commit(repo)
    git(repo, "checkout", "-q", "-b", "other")
    elsewhere = commit(repo)
    tag_on_remote(repo, tag, elsewhere)
    git(repo, "checkout", "-q", "main")
    put(repo, "README.md", "second\n")
    head = commit(repo)
    git(repo, "push", "-q", "origin", "main")
    assert base != head != elsewhere
    return head, elsewhere


def test_a_tag_outside_the_history_fails_the_plugin_and_stays_where_it_is(repo: Path, remote: Path) -> None:
    # VTG-AC6, AC 3
    head, elsewhere = outside_tag(repo, "a--v1.0.0")
    before = refs(remote)
    code, out = run_tags(repo, head)
    assert code == 1, out
    line = next(line for line in out.splitlines() if "a--v1.0.0" in line)
    assert elsewhere in line and head in line, out
    assert refs(remote) == before
    assert git(remote, "rev-list", "-n", "1", "a--v1.0.0") == elsewhere


def test_the_same_failure_is_seen_from_a_clone_that_fetched_no_tag(repo: Path, remote: Path, tmp_path: Path) -> None:
    # VTG-AC7, AC 4
    head, elsewhere = outside_tag(repo, "a--v1.0.0")
    clone = tmp_path / "clone"
    subprocess.run(["git", "clone", "-q", "--no-tags", str(remote), str(clone)], check=True, capture_output=True)
    assert git(clone, "tag", "-l") == ""
    before = refs(remote)
    code, out = run_tags(clone, head)
    assert code == 1, out
    line = next(line for line in out.splitlines() if "a--v1.0.0" in line)
    assert elsewhere in line and head in line, out
    assert refs(remote) == before


def test_a_remote_tag_on_the_head_commit_that_the_clone_lacks_is_left_alone(
        repo: Path, remote: Path, tmp_path: Path) -> None:
    # VTG-AC7, AC 4
    plugin(repo, "a", "1.0.0")
    head = commit(repo)
    git(repo, "push", "-q", "origin", "main")
    tag_on_remote(repo, "a--v1.0.0", head)
    clone = tmp_path / "clone"
    subprocess.run(["git", "clone", "-q", "--no-tags", str(remote), str(clone)], check=True, capture_output=True)
    git(clone, "config", "user.email", "test@example.invalid")
    git(clone, "config", "user.name", "Test")
    assert git(clone, "tag", "-l") == ""
    before = refs(remote)
    code, out = run_tags(clone, head)
    assert code == 0, out
    assert "no tags created" in out
    assert refs(remote) == before


def test_every_plugin_failing_leaves_the_remote_as_it_was(repo: Path, remote: Path) -> None:
    # VTG-AC6, AC 3
    plugin(repo, "a", "1.0.0", entries=[])
    head = commit(repo)
    git(repo, "push", "-q", "origin", "main")
    before = refs(remote)
    code, out = run_tags(repo, head)
    assert code == 1, out
    assert refs(remote) == before


# -- VTG-AC8: the message of a tag -----------------------------------------------------------------------------


def message(bare: Path, tag: str) -> list[str]:
    return git(bare, "tag", "-l", "--format=%(contents)", tag).splitlines()


def test_the_message_of_the_engine_plugin_is_read_from_its_changelog_file(repo: Path, remote: Path) -> None:
    # VTG-AC8, AC 6
    plugin(repo, "eng", "1.3.0", engine=True,
           entries=[{"id": "E1", "subject": "first change"}, {"id": "E2", "subject": "second\n  change"}])
    head = commit(repo)
    git(repo, "push", "-q", "origin", "main")
    code, out = run_tags(repo, head)
    assert code == 0, out
    assert message(remote, "eng--v1.3.0") == ["eng 1.3.0", "E1 first change", "E2 second change"]


def test_the_message_of_another_plugin_is_read_from_its_changes_folder(repo: Path, remote: Path) -> None:
    # VTG-AC8, AC 6
    plugin(repo, "oth", "0.4.0", entries=[{"id": "O1", "subject": "only change"}, "not an object"])
    head = commit(repo)
    git(repo, "push", "-q", "origin", "main")
    code, out = run_tags(repo, head)
    assert code == 0, out
    assert message(remote, "oth--v0.4.0") == ["oth 0.4.0", "O1 only change"]


def test_notes_that_hold_release_content_still_give_the_tag_message_from_their_entries(
        repo: Path, remote: Path) -> None:
    # VRL-AC14 (the notes the release body is made from stay readable by the tag job), AC 1
    release = {"summary": "A summary.", "highlights": ["One thing."], "upgrade": []}
    plugin(repo, "oth", "0.5.0", release=release,
           entries=[{"id": "O1", "subject": "only change", "line": "A line.", "group": "First"}])
    head = commit(repo)
    git(repo, "push", "-q", "origin", "main")
    code, out = run_tags(repo, head)
    assert code == 0, out
    assert message(remote, "oth--v0.5.0") == ["oth 0.5.0", "O1 only change"]


# -- VTG-AC9: notes or a manifest that cannot be read ----------------------------------------------------------

BAD_NOTES: dict[str, str | dict[str, Any] | None] = {
    "missing": None,
    "empty": "",
    "not json": "{not json",
    "no entries list": {"schema_version": 1},
    "entries hold no object": {"schema_version": 1, "entries": ["x"]},
    "entry without id": {"schema_version": 1, "entries": [{"subject": "s"}]},
    "entry without subject": {"schema_version": 1, "entries": [{"id": "I1"}]},
    "entry with a number as id": {"schema_version": 1, "entries": [{"id": 3, "subject": "s"}]},
}


@pytest.mark.parametrize("engine", [True, False])
@pytest.mark.parametrize("case", sorted(BAD_NOTES))
def test_notes_that_cannot_be_read_fail_the_plugin_naming_the_file_and_give_no_tag(
        repo: Path, remote: Path, case: str, engine: bool) -> None:
    # VTG-AC9, AC 6
    plugin(repo, "a", "1.0.0", engine=engine)
    rel = notes_rel("a", "1.0.0", engine)
    put(repo, rel, BAD_NOTES[case])
    head = commit(repo)
    git(repo, "push", "-q", "origin", "main")
    code, out = run_tags(repo, head)
    assert code == 1, out
    assert rel in out, out
    assert git(repo, "tag", "-l") == "" and remote_tags(remote) == []


def test_a_tagged_version_without_a_notes_file_passes(repo: Path, remote: Path) -> None:
    # VTG-AC9 (the notes are read only for a version with no tag), AC 6
    plugin(repo, "a", "1.0.0")
    put(repo, notes_rel("a", "1.0.0", False), None)
    head = commit(repo)
    git(repo, "push", "-q", "origin", "main")
    tag_on_remote(repo, "a--v1.0.0", head)
    before = refs(remote)
    code, out = run_tags(repo, head)
    assert code == 0, out
    assert "FAIL" not in out
    assert "no tags created" in out
    assert refs(remote) == before


@pytest.mark.parametrize("manifest", [{"version": "1.0.0"}, {"name": "a"}, {"name": "a", "version": 3}, "{not json"])
def test_a_manifest_without_a_name_or_version_fails_the_plugin_naming_the_manifest(
        repo: Path, remote: Path, manifest: str | dict[str, Any]) -> None:
    # VTG-AC9, AC 6
    plugin(repo, "a", "1.0.0")
    put(repo, "plugins/a/.claude-plugin/plugin.json", manifest)
    head = commit(repo)
    git(repo, "push", "-q", "origin", "main")
    code, out = run_tags(repo, head)
    assert code == 1, out
    assert "plugins/a/.claude-plugin/plugin.json" in out, out
    assert git(repo, "tag", "-l") == "" and remote_tags(remote) == []


# -- VTG-AC10: one plugin's failure leaves the others ----------------------------------------------------------


def test_a_plugin_with_a_tag_outside_the_history_does_not_stop_the_other_two(repo: Path, remote: Path) -> None:
    # VTG-AC10, AC 5
    plugin(repo, "b", "1.0.0")
    plugin(repo, "c", "1.0.0")
    head, _ = outside_tag(repo, "a--v1.0.0")
    code, out = run_tags(repo, head)
    assert code == 1, out
    assert "FAIL a--v1.0.0" in out
    assert remote_tags(remote) == ["a--v1.0.0", "b--v1.0.0", "c--v1.0.0"]
    assert git(remote, "rev-list", "-n", "1", "b--v1.0.0") == head
    assert git(remote, "rev-list", "-n", "1", "c--v1.0.0") == head


def test_a_push_the_remote_rejects_fails_that_plugin_and_not_the_others(repo: Path, remote: Path) -> None:
    # VTG-AC10, AC 5
    plugin(repo, "a", "1.0.0")
    plugin(repo, "b", "1.0.0")
    plugin(repo, "c", "1.0.0")
    head = commit(repo)
    git(repo, "push", "-q", "origin", "main")
    hook = remote / "hooks" / "pre-receive"
    hook.write_text('#!/bin/sh\nwhile read old new ref; do\n  case "$ref" in refs/tags/b--v*) echo rejected >&2; exit 1;; '
                    "esac\ndone\n", encoding="utf-8")
    hook.chmod(hook.stat().st_mode | stat.S_IXUSR)
    code, out = run_tags(repo, head)
    assert code == 1, out
    assert "FAIL b--v1.0.0" in out
    assert remote_tags(remote) == ["a--v1.0.0", "c--v1.0.0"]


# -- VTG-AC11: a dry run ---------------------------------------------------------------------------------------


def test_a_dry_run_prints_each_tag_with_its_commit_and_writes_none(repo: Path, remote: Path) -> None:
    # VTG-AC11, AC 7
    plugin(repo, "a", "1.0.0")
    plugin(repo, "b", "1.0.0")
    plugin(repo, "c", "1.0.0")
    first = commit(repo)
    tag_on_remote(repo, "c--v1.0.0", first)
    git(repo, "tag", "-d", "c--v1.0.0")
    put(repo, "README.md", "second\n")
    head = commit(repo)
    git(repo, "push", "-q", "origin", "main")
    before = refs(remote)
    code, out = run_tags(repo, head, "--dry-run")
    assert code == 0, out
    assert f"would tag a--v1.0.0 {head}" in out and f"would tag b--v1.0.0 {head}" in out
    assert "c--v1.0.0" not in out
    assert git(repo, "tag", "-l") == ""
    assert refs(remote) == before


# -- VTG-AC12: a missing revision or an unreachable remote -----------------------------------------------------


def test_a_head_the_repository_does_not_hold_exits_2_naming_it(repo: Path, remote: Path) -> None:
    # VTG-AC12, AC 7
    code, out = run_tags(repo, GHOST)
    assert code == 2 and GHOST in out, out


def test_a_remote_git_cannot_reach_exits_2_naming_it(repo: Path, remote: Path, tmp_path: Path) -> None:
    # VTG-AC12, AC 7
    git(repo, "remote", "add", "broken", str(tmp_path / "nowhere.git"))
    plugin(repo, "a", "1.0.0")
    head = commit(repo)
    code, out = run_tags(repo, head, remote_name="broken")
    assert code == 2 and "broken" in out, out
    assert git(repo, "tag", "-l") == ""
