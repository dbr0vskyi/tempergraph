"""The explicit rewrite of one release (`.github/rewrite-release.py`, releases spec: VRL-B20 to VRL-B22).

Uses the scratch repository, the stand-in `gh` and the helpers of `test_repository_releases.py`. The comments name the
criterion of the task (`AC <n>`) and the spec criterion each test proves.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

from tests.conftest import REPO_ROOT
from tests.test_repository_releases import (  # noqa: F401  (the fixtures are used by name)
    Host,
    entry,
    host,
    notes_release,
    remote,
    run_release,
)
from tests.test_repository_tags import commit, plugin, tag_on_remote

REWRITE = REPO_ROOT / ".github" / "rewrite-release.py"


def run_rewrite(root: Path, host: Host, *args: str, **env: str) -> tuple[int, str]:  # noqa: F811
    got = subprocess.run([sys.executable, str(REWRITE), *args], cwd=root, capture_output=True, text=True, check=False,
                         timeout=60, env=host.env(**env))
    return got.returncode, got.stdout + got.stderr


def edits(host: Host) -> list[str]:  # noqa: F811
    return [call for call in host.calls() if call.startswith("release edit")]


def test_the_rewrite_changes_only_the_body_of_the_named_release_to_the_body_the_tag_job_makes(
        repo: Path, remote: Path, host: Host) -> None:  # noqa: F811
    # VRL-AC17, AC 1
    plugin(repo, "a", "1.0.0", entries=[entry("e1", "added")], release=notes_release())
    plugin(repo, "b", "1.0.0", entries=[entry("f1", "added")], release=notes_release())
    head = commit(repo)
    tag_on_remote(repo, "a--v1.0.0", head)
    tag_on_remote(repo, "b--v1.0.0", head)
    host.seed("a--v1.0.0", latest=True)
    host.seed("b--v1.0.0")
    other = host.releases()["b--v1.0.0"]
    # what the tag job makes for the same notes, from a scratch host
    code, out = run_release(repo, head, host)
    assert code == 0 and edits(host) == [], out
    assert host.releases()["a--v1.0.0"]["body"] == "by a person\n"  # the tag job leaves it (VRL-AC19)
    host.clear()
    code, out = rewrite_ok(repo, host, "a--v1.0.0", "--replace-hand-written")
    record = host.releases()["a--v1.0.0"]
    assert record["body"].startswith(f"Commit `{head[:8]}`.") and "## Highlights" in record["body"]
    assert record["title"] == "by a person" and record["latest"] is True and record["draft"] is False
    assert record["prerelease"] is False
    assert host.releases()["b--v1.0.0"] == other
    # the second run leaves the release as the first left it
    first = host.releases()
    code, out = rewrite_ok(repo, host, "a--v1.0.0")
    assert host.releases() == first
    # one edit per run, with the body from the standard input and no other option
    assert len(edits(host)) == 2
    for call in edits(host):
        assert call == "release edit a--v1.0.0 --notes-file -"
        for word in ("--title", "--latest", "--draft", "--prerelease"):
            assert word not in call


def rewrite_ok(repo: Path, host: Host, tag: str, *args: str) -> tuple[int, str]:  # noqa: F811
    code, out = run_rewrite(repo, host, tag, *args)
    assert code == 0, out
    return code, out


OPTION = "--replace-hand-written"
MARK = re.compile(r"<!-- rewrite-release sha256:([0-9a-f]{64}) -->")


def set_body(host: Host, tag: str, body: str) -> None:  # noqa: F811
    state = host.releases()
    state[tag]["body"] = body
    host.state_path.write_text(json.dumps(state), encoding="utf-8")


def one_release(repo: Path, host: Host, **notes: object) -> str:  # noqa: F811
    plugin(repo, "a", "1.0.0", entries=[entry("e1", "added")], release=notes.get("release", notes_release()))
    head = commit(repo)
    tag_on_remote(repo, "a--v1.0.0", head)
    return head


def assert_refused(repo: Path, host: Host, before: dict) -> None:  # noqa: F811
    code, out = run_rewrite(repo, host, "a--v1.0.0")
    assert code == 1, out
    assert edits(host) == [] and host.releases() == before, out
    assert "a--v1.0.0" in out and OPTION in out and "nothing was changed" in out, out


def test_a_body_that_is_not_a_marked_body_is_refused_without_the_option(
        repo: Path, remote: Path, host: Host) -> None:  # noqa: F811
    # VRL-AC21, AC 2
    head = one_release(repo, host)
    # a hand-written body
    host.seed("a--v1.0.0")
    assert_refused(repo, host, host.releases())
    # a marked body that a person edited by one character
    rewrite_ok(repo, host, "a--v1.0.0", OPTION)
    state = host.releases()["a--v1.0.0"]["body"]
    assert MARK.search(state)
    set_body(host, "a--v1.0.0", "X" + state[1:])
    host.clear()
    assert_refused(repo, host, host.releases())


def test_a_body_the_tag_job_made_is_refused_without_the_option(
        repo: Path, remote: Path, host: Host) -> None:  # noqa: F811
    # VRL-AC21, AC 2
    head = one_release(repo, host)
    code, out = run_release(repo, head, host)  # the release has none: the tag job makes it
    assert code == 0, out
    assert host.releases()["a--v1.0.0"]["body"].strip()
    host.clear()
    assert_refused(repo, host, host.releases())


def test_the_option_replaces_a_hand_written_body(repo: Path, remote: Path, host: Host) -> None:  # noqa: F811
    # VRL-AC21, AC 2
    one_release(repo, host)
    host.seed("a--v1.0.0")
    rewrite_ok(repo, host, "a--v1.0.0", OPTION)
    assert host.releases()["a--v1.0.0"]["body"] != "by a person\n"
    assert len(edits(host)) == 1


def digest(body: str) -> str:
    lines = body.replace("\r\n", "\n").rstrip("\n").split("\n")
    assert MARK.fullmatch(lines[-1]), lines[-1]
    return hashlib.sha256(("\n".join(lines[:-1]) + "\n").encode()).hexdigest()


def test_the_body_written_ends_with_its_mark_and_a_second_run_changes_nothing(
        repo: Path, remote: Path, host: Host) -> None:  # noqa: F811
    # VRL-AC22, VRL-AC20, AC 2
    one_release(repo, host)
    host.seed("a--v1.0.0")
    rewrite_ok(repo, host, "a--v1.0.0", OPTION)
    body = host.releases()["a--v1.0.0"]["body"]
    assert len(MARK.findall(body)) == 1
    assert MARK.search(body.rstrip("\n").split("\n")[-1]).group(1) == digest(body)
    first = host.releases()
    rewrite_ok(repo, host, "a--v1.0.0")
    assert host.releases() == first
    # a host that changed the line endings, and blank lines after the mark
    set_body(host, "a--v1.0.0", body.replace("\n", "\r\n") + "\r\n\r\n")
    before = host.releases()
    rewrite_ok(repo, host, "a--v1.0.0")
    assert host.releases()["a--v1.0.0"]["body"] == body
    assert before["a--v1.0.0"]["title"] == host.releases()["a--v1.0.0"]["title"]


def test_content_that_is_not_consistent_gives_the_dense_body_with_one_warning_and_the_mark(
        repo: Path, remote: Path, host: Host) -> None:  # noqa: F811
    # VRL-AC22, VRL-AC20, AC 2
    one_release(repo, host, release={"summary": 5})
    host.seed("a--v1.0.0")
    code, out = rewrite_ok(repo, host, "a--v1.0.0", OPTION)
    assert out.count("warning:") == 1, out
    body = host.releases()["a--v1.0.0"]["body"]
    assert "## Highlights" not in body and "### Added" in body
    assert MARK.search(body.rstrip("\n").split("\n")[-1])


def test_no_name_and_a_tag_with_no_release_change_nothing_and_name_what_was_given(
        repo: Path, remote: Path, host: Host) -> None:  # noqa: F811
    # VRL-AC18, AC 5
    plugin(repo, "a", "1.0.0", entries=[entry("e1", "added")], release=notes_release())
    head = commit(repo)
    tag_on_remote(repo, "a--v1.0.0", head)
    host.seed("a--v1.0.0")
    before = host.releases()
    code, out = run_rewrite(repo, host)
    assert code != 0 and edits(host) == [] and host.releases() == before, out
    code, out = run_rewrite(repo, host, "a--v9.9.9")
    assert code != 0 and "a--v9.9.9" in out and edits(host) == [] and host.releases() == before, out
    # a tag that exists on the remote and has no release
    tag_on_remote(repo, "a--v0.9.0", head)
    code, out = run_rewrite(repo, host, "a--v0.9.0")
    assert code != 0 and "a--v0.9.0" in out and edits(host) == [] and host.releases() == before, out


def test_no_workflow_runs_the_rewrite_or_edits_or_deletes_a_release(
        repo: Path, remote: Path, host: Host) -> None:  # noqa: F811
    # VRL-AC19, VRL-AC9, AC 5
    for path in sorted((REPO_ROOT / ".github" / "workflows").iterdir()):
        text = path.read_text(encoding="utf-8")
        for word in ("rewrite-release", "release edit", "release delete"):
            assert word not in text, f"{path.name} holds {word}"
    plugin(repo, "a", "1.0.0", entries=[entry("e1", "added")], release=notes_release())
    head = commit(repo)
    tag_on_remote(repo, "a--v1.0.0", head)
    host.seed("a--v1.0.0")
    code, out = run_release(repo, head, host)
    assert code == 0, out
    assert all(not call.startswith(("release edit", "release delete")) for call in host.calls())
