"""The release script (`.github/release-versions.py`, releases spec: VRL-B1 to VRL-B22, publish spec: EPP-B1).

Each test builds a scratch git repository with a bare remote, puts a stand-in `gh` (the code host's command) first on
`PATH`, runs the script on a head and reads what the stand-in recorded. The comments name the criterion of the task
(`AC <n>`) and the spec criterion each test proves.
"""

from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from tests.conftest import REPO_ROOT
from tests.test_repository_tags import (
    commit,
    git,
    notes_rel,
    plugin,
    put,
    raised_pair,
    refs,
    remote_tags,
    run_tags,
    tag_on_remote,
)

SCRIPT = REPO_ROOT / ".github" / "release-versions.py"
PUBLISH = "workflow run publish-pypi.yml --ref "

STAND_IN = r'''
import json
import os
import sys

args = sys.argv[1:]
with open(os.environ["GH_LOG"], "a", encoding="utf-8") as handle:
    handle.write(" ".join(args) + "\n")


def load():
    try:
        with open(os.environ["GH_STATE"], encoding="utf-8") as handle:
            return json.load(handle)
    except FileNotFoundError:
        return {}


def refuse(text):
    sys.stderr.write(text + "\n")
    sys.exit(1)


if args[:2] == ["release", "list"]:
    if os.environ.get("GH_FAIL_LIST"):
        refuse("HTTP 500: the host is down")
    print(json.dumps([{"tagName": tag} for tag in load()]))
    sys.exit(0)
if args[:2] == ["release", "create"]:
    tag = args[2]
    if tag in os.environ.get("GH_REFUSE_TAGS", "").split(","):
        refuse("HTTP 403: the host refuses " + tag)
    state = load()
    latest = "--latest=true" in args
    if latest:
        for record in state.values():
            record["latest"] = False
    state[tag] = {"tag": tag, "title": args[args.index("--title") + 1], "body": sys.stdin.read(),
                  "draft": "--draft" in args, "prerelease": "--prerelease" in args, "latest": latest}
    with open(os.environ["GH_STATE"], "w", encoding="utf-8") as handle:
        json.dump(state, handle)
    sys.exit(0)
if args[:2] == ["release", "view"]:
    record = load().get(args[2])
    if record is None:
        refuse("release not found")
    print(json.dumps({"tagName": args[2], "name": record["title"], "body": record["body"],
                      "isDraft": record["draft"], "isPrerelease": record["prerelease"]}))
    sys.exit(0)
if args[:2] == ["release", "edit"]:
    if args[3:] != ["--notes-file", "-"]:
        refuse("the stand-in edits only the body: " + " ".join(args[3:]))
    state = load()
    if args[2] not in state:
        refuse("release not found")
    state[args[2]]["body"] = sys.stdin.read()
    with open(os.environ["GH_STATE"], "w", encoding="utf-8") as handle:
        json.dump(state, handle)
    sys.exit(0)
if args[:2] == ["workflow", "run"]:
    if os.environ.get("GH_REFUSE_WORKFLOW"):
        refuse("HTTP 422: the workflow cannot be started")
    sys.exit(0)
refuse("unknown call: " + " ".join(args))
'''


class Host:
    """The stand-in for the code host: a folder with the `gh` command, its log and the releases it holds."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.log_path = folder / "calls.log"
        self.state_path = folder / "releases.json"
        command = folder / "gh"
        command.write_text(f"#!{sys.executable}\n{STAND_IN}", encoding="utf-8")
        command.chmod(command.stat().st_mode | stat.S_IXUSR)

    def env(self, **extra: str) -> dict[str, str]:
        return {**os.environ, "PATH": f"{self.folder}{os.pathsep}{os.environ['PATH']}", "GH_LOG": str(self.log_path),
                "GH_STATE": str(self.state_path), **extra}

    def releases(self) -> dict[str, dict[str, Any]]:
        if not self.state_path.exists():
            return {}
        data: dict[str, dict[str, Any]] = json.loads(self.state_path.read_text(encoding="utf-8"))
        return data

    def seed(self, tag: str, *, latest: bool = False, draft: bool = False) -> None:
        state = self.releases()
        state[tag] = {"tag": tag, "title": "by a person", "body": "by a person\n", "draft": draft,
                      "prerelease": False, "latest": latest}
        self.state_path.write_text(json.dumps(state), encoding="utf-8")

    def calls(self) -> list[str]:
        return self.log_path.read_text(encoding="utf-8").splitlines() if self.log_path.exists() else []

    def clear(self) -> None:
        if self.log_path.exists():
            self.log_path.unlink()


@pytest.fixture
def remote(repo: Path, tmp_path: Path) -> Path:
    """A bare repository that is the `origin` of the scratch repository."""
    bare = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True, capture_output=True)
    git(repo, "remote", "add", "origin", str(bare))
    git(repo, "push", "-q", "origin", "main")
    return bare


@pytest.fixture
def host(tmp_path: Path) -> Host:
    folder = tmp_path / "host"
    folder.mkdir()
    return Host(folder)


def run_release(root: Path, head: str, host: Host, *extra: str, **env: str) -> tuple[int, str]:
    got = subprocess.run([sys.executable, str(SCRIPT), "--head", head, "--remote", "origin", *extra], cwd=root,
                         capture_output=True, text=True, check=False, timeout=60, env=host.env(**env))
    return got.returncode, got.stdout + got.stderr


def tagged_file(tmp_path: Path, text: str) -> str:
    path = tmp_path / "tagged.txt"
    path.write_text(text, encoding="utf-8")
    return str(path)


def entry(ident: str, kind: str, subject: str = "s", note: str = "n") -> dict[str, str]:
    return {"id": ident, "kind": kind, "subject": subject, "note": note, "line": f"Line of {ident}", "group": "Topic"}


def headings(body: str) -> list[str]:
    return [line for line in body.splitlines() if line.startswith("### ")]


def push(repo: Path) -> None:
    git(repo, "push", "-q", "origin", "main")


def engine_pair(repo: Path) -> tuple[str, str]:
    """The engine plugin `tempergraph` with the tags 0.10.0 and 0.11.0 and a plugin `a` with 1.0.0, all tagged by hand
    on their commits; returns the commit of each of the engine tags."""
    plugin(repo, "tempergraph", "0.10.0", engine=True, entries=[entry("E1", "added")])
    first = commit(repo)
    tag_on_remote(repo, "tempergraph--v0.10.0", first)
    plugin(repo, "tempergraph", "0.11.0", engine=True, entries=[entry("E2", "added")])
    second = commit(repo)
    tag_on_remote(repo, "tempergraph--v0.11.0", second)
    plugin(repo, "a", "1.0.0", entries=[entry("A1", "added")])
    commit(repo)
    push(repo)
    return first, second


# -- VRL-AC1: a version tag without a release gets one -----------------------------------------------------------


def test_a_new_tag_and_an_earlier_tag_get_a_release_and_a_tag_outside_the_history_gets_none(
        repo: Path, remote: Path, host: Host, tmp_path: Path) -> None:
    # VRL-AC1, AC 1, AC 3
    plugin(repo, "b", "0.5.0")
    first = commit(repo)
    tag_on_remote(repo, "b--v0.5.0", first)
    git(repo, "checkout", "-q", "-b", "side")
    plugin(repo, "a", "0.9.0")
    side = commit(repo)
    tag_on_remote(repo, "a--v0.9.0", side)
    git(repo, "checkout", "-q", "main")
    plugin(repo, "a", "1.0.0")
    head = commit(repo)
    push(repo)
    code, out = run_tags(repo, head)
    assert code == 0 and f"tagged a--v1.0.0 {head}" in out, out
    code, out = run_release(repo, head, host, "--tagged", tagged_file(tmp_path, out))
    assert code == 0, out
    assert set(host.releases()) == {"a--v1.0.0", "b--v0.5.0"}
    assert "released a--v1.0.0" in out and "a--v0.9.0" not in out


# -- VRL-AC2 to VRL-AC7: the release's title, body and kind --------------------------------------------------------


def test_the_title_is_the_name_a_space_and_the_version(repo: Path, remote: Path, host: Host) -> None:
    # VRL-AC2, AC 1
    plugin(repo, "a", "1.2.0")
    head = commit(repo)
    tag_on_remote(repo, "a--v1.2.0", head)
    code, out = run_release(repo, head, host)
    assert code == 0, out
    assert host.releases()["a--v1.2.0"]["title"] == "a 1.2.0"


def test_the_first_line_holds_eight_characters_of_the_commit_and_the_notes_path(
        repo: Path, remote: Path, host: Host) -> None:
    # VRL-AC3, AC 1
    plugin(repo, "a", "1.2.0")
    plugin(repo, "tempergraph", "0.10.0", engine=True)
    head = commit(repo)
    tag_on_remote(repo, "a--v1.2.0", head)
    tag_on_remote(repo, "tempergraph--v0.10.0", head)
    code, out = run_release(repo, head, host)
    assert code == 0, out
    for tag, folder, version, engine in (("a--v1.2.0", "a", "1.2.0", False),
                                         ("tempergraph--v0.10.0", "tempergraph", "0.10.0", True)):
        first = host.releases()[tag]["body"].splitlines()[0]
        assert first == f"Commit `{head[:8]}`. Change notes from `{notes_rel(folder, version, engine)}`."


def test_the_sections_follow_the_fixed_order_of_kinds_and_a_missing_kind_has_none(
        repo: Path, remote: Path, host: Host) -> None:
    # VRL-AC4, AC 1
    mixed = [entry("e1", "executor"), entry("e2", "changed"), entry("e3", "added"), entry("e4", "tightened"),
             entry("e5", "behaviour"), entry("e6", "added")]
    plugin(repo, "a", "1.0.0", entries=mixed)
    plugin(repo, "b", "1.0.0", entries=[entry("f1", "changed"), entry("f2", "added")])
    head = commit(repo)
    tag_on_remote(repo, "a--v1.0.0", head)
    tag_on_remote(repo, "b--v1.0.0", head)
    code, out = run_release(repo, head, host)
    assert code == 0, out
    assert headings(host.releases()["a--v1.0.0"]["body"]) == [
        "### Added", "### Behaviour", "### Changed", "### Tightened", "### Executor"]
    assert headings(host.releases()["b--v1.0.0"]["body"]) == ["### Added", "### Changed"]


def test_each_entry_is_a_line_under_its_kind_in_the_order_of_the_notes_file(
        repo: Path, remote: Path, host: Host) -> None:
    # VRL-AC5, AC 1
    plugin(repo, "a", "1.0.0", entries=[entry("E1-2", "changed", "x", "y"), entry("E1-1", "added", "x", "y"),
                                         entry("E1-0", "changed", "p", "q")])
    head = commit(repo)
    tag_on_remote(repo, "a--v1.0.0", head)
    code, out = run_release(repo, head, host)
    assert code == 0, out
    expected = (f"Commit `{head[:8]}`. Change notes from `{notes_rel('a', '1.0.0', False)}`.\n\n"
                "### Added\n\n- **E1-1** x: y\n\n"
                "### Changed\n\n- **E1-2** x: y\n- **E1-0** p: q\n")
    assert host.releases()["a--v1.0.0"]["body"] == expected


def test_a_release_is_neither_a_draft_nor_a_prerelease(repo: Path, remote: Path, host: Host) -> None:
    # VRL-AC6, AC 1
    plugin(repo, "a", "1.0.0")
    head = commit(repo)
    tag_on_remote(repo, "a--v1.0.0", head)
    code, out = run_release(repo, head, host)
    assert code == 0, out
    record = host.releases()["a--v1.0.0"]
    assert record["draft"] is False and record["prerelease"] is False
    create = next(call for call in host.calls() if call.startswith("release create"))
    assert "--draft" not in create and "--prerelease" not in create and "--notes-file -" in create


def test_the_body_is_made_from_the_notes_at_the_tagged_commit(repo: Path, remote: Path, host: Host) -> None:
    # VRL-AC7, AC 1
    plugin(repo, "a", "1.0.0", entries=[entry("OLD", "added", "old subject", "old note")])
    first = commit(repo)
    tag_on_remote(repo, "a--v1.0.0", first)
    plugin(repo, "a", "1.0.0", entries=[entry("NEW", "added", "new subject", "new note")])
    plugin(repo, "a", "1.1.0", entries=[entry("TIP", "added", "tip subject", "tip note")])
    head = commit(repo)
    tag_on_remote(repo, "a--v1.1.0", head)
    code, out = run_release(repo, head, host)
    assert code == 0, out
    old, tip = host.releases()["a--v1.0.0"]["body"], host.releases()["a--v1.1.0"]["body"]
    assert "- **OLD** old subject: old note" in old and "NEW" not in old
    assert "- **TIP** tip subject: tip note" in tip


# -- VRL-AC14 to VRL-AC16: a body from the written release content ------------------------------------------------


def written(upgrade: list[dict[str, Any]], *, ids: tuple[str, ...] = ("e1", "e2")) -> dict[str, Any]:
    return {"summary": "A **summary**.", "terms": "Terms: a *gate* is a check.", "highlights": ["One `thing`."],
            "upgrade": upgrade, "groups": [{"title": "First", "lines": [{"text": f"Line of {i}", "id": i}
                                                                       for i in ids[:1]]},
                                           {"title": "Second", "lines": [{"text": f"Line of {i}", "id": i}
                                                                         for i in ids[1:]]}]}


def engine_release(repo: Path, host: Host, content: dict[str, Any] | str | None, **env: str) -> tuple[str, str]:
    plugin(repo, "tempergraph", "0.10.0", engine=True, entries=[entry("e1", "added"), entry("e2", "changed")])
    if content is not None:
        put(repo, "site/blog/releases/0.10.0.json", content)
    head = commit(repo)
    tag_on_remote(repo, "tempergraph--v0.10.0", head)
    code, out = run_release(repo, head, host, **env)
    assert code == 0, out
    return host.releases()["tempergraph--v0.10.0"]["body"], out


def test_a_written_content_file_makes_the_body_in_the_fixed_order(repo: Path, remote: Path, host: Host) -> None:
    # VRL-AC14, AC 1
    text, _ = engine_release(repo, host, written([{"text": "Do **this**.", "ids": ["e1", "e2"]},
                                                 {"text": "Then that.", "ids": ["e2"]}]),
                             GITHUB_REPOSITORY="o/r")
    notes = notes_rel("tempergraph", "0.10.0", True)
    order = ["Commit `", "A **summary**.", "Terms: a *gate* is a check.", "## Highlights", "- One `thing`.",
             "## Things to do when you upgrade", "1. Do **this**. (e1, e2)", "2. Then that. (e2)", "## All changes",
             "### First", "- Line of e1 (e1)", "### Second", "- Line of e2 (e2)",
             f"Full notes: https://github.com/o/r/blob/tempergraph--v0.10.0/{notes}"]
    at = [text.index(part) for part in order]
    assert at == sorted(at) and text.endswith(f"{notes}\n")
    assert text.splitlines()[0].endswith(f"Change notes from `{notes}`.")
    changes = text[text.index("## All changes"):]
    assert changes.count("(e1)") == 1 and changes.count("(e2)") == 1 and "### Added" not in text


def test_an_empty_upgrade_list_gives_the_nothing_to_do_line(repo: Path, remote: Path, host: Host) -> None:
    # VRL-AC14, AC 1
    text, _ = engine_release(repo, host, written([]), GITHUB_REPOSITORY="o/r")
    assert "Nothing to do when you upgrade." in text and "## Things to do" not in text


def test_without_a_content_file_the_body_is_the_dense_form(repo: Path, remote: Path, host: Host) -> None:
    # VRL-AC15, AC 1
    text, out = engine_release(repo, host, None, GITHUB_REPOSITORY="o/r")
    notes = notes_rel("tempergraph", "0.10.0", True)
    assert text == (f"Commit `{text[8:16]}`. Change notes from `{notes}`.\n\n### Added\n\n- **e1** s: n\n\n"
                    "### Changed\n\n- **e2** s: n\n") and "warning" not in out


@pytest.mark.parametrize("content", [{"summary": "", "highlights": ["x"], "groups": []}, "not json",
                                     written([], ids=("e1", "e1"))])
def test_an_inconsistent_content_file_gives_the_dense_form_and_a_warning(
        repo: Path, remote: Path, host: Host, content: dict[str, Any] | str) -> None:
    # VRL-AC15, AC 1
    text, out = engine_release(repo, host, content)
    assert text.startswith("Commit `") and "### Added" in text and "## Highlights" not in text
    assert out.count("warning: ") == 1 and "site/blog/releases/0.10.0.json" in out


def notes_release(**extra: Any) -> dict[str, Any]:
    return {"summary": "A **summary**.", "highlights": ["One thing."], "upgrade": [], **extra}


def test_a_package_with_release_content_in_its_notes_gets_the_readable_body(
        repo: Path, remote: Path, host: Host) -> None:
    # VRL-AC14, VRL-AC16, AC 1
    entries = [{**entry("e1", "added"), "group": "First"}, {**entry("e2", "changed"), "group": "Second"},
               {**entry("e3", "added"), "group": "First"}]
    release = notes_release(upgrade=[{"text": "Do **this**.", "ids": ["e1", "e2"]}], terms="Terms.")
    plugin(repo, "a", "1.0.0", entries=entries, release=release)
    head = commit(repo)
    tag_on_remote(repo, "a--v1.0.0", head)
    code, out = run_release(repo, head, host, GITHUB_REPOSITORY="o/r")
    assert code == 0 and "warning" not in out, out
    text = host.releases()["a--v1.0.0"]["body"]
    notes = notes_rel("a", "1.0.0", False)
    order = ["Commit `", "A **summary**.", "Terms.", "## Highlights", "- One thing.", "## Things to do when you upgrade",
             "1. Do **this**. (e1, e2)", "## All changes", "### First", "- Line of e1 (e1)", "- Line of e3 (e3)",
             "### Second", "- Line of e2 (e2)", f"Full notes: https://github.com/o/r/blob/a--v1.0.0/{notes}"]
    at = [text.index(part) for part in order]
    assert at == sorted(at) and text.count("### First") == 1
    assert all(text.count(f"({i})") == 1 for i in ("e3",)) and "### Added" not in text


def test_release_content_with_no_step_says_nothing_to_do(repo: Path, remote: Path, host: Host) -> None:
    # VRL-AC14, AC 1
    plugin(repo, "a", "1.0.0", entries=[entry("e1", "added")], release=notes_release())
    head = commit(repo)
    tag_on_remote(repo, "a--v1.0.0", head)
    assert run_release(repo, head, host)[0] == 0
    text = host.releases()["a--v1.0.0"]["body"]
    assert "Nothing to do when you upgrade." in text and "## Things to do" not in text


def test_the_notes_release_wins_over_a_written_file_and_a_file_is_read_only_without_one(
        repo: Path, remote: Path, host: Host) -> None:
    # RLC-AC2, VRL-AC14, AC 1
    plugin(repo, "tempergraph", "0.10.0", engine=True, entries=[entry("e1", "added"), entry("e2", "changed")],
           release=notes_release(summary="From the notes."))
    put(repo, "site/blog/releases/0.10.0.json", written([]))
    first = commit(repo)
    tag_on_remote(repo, "tempergraph--v0.10.0", first)
    code, out = run_release(repo, first, host)
    assert code == 0 and "warning" not in out, out
    body = host.releases()["tempergraph--v0.10.0"]["body"]
    assert "From the notes." in body and "A **summary**." not in body


def test_an_engine_version_with_no_release_reads_the_file_and_a_package_of_that_number_does_not(
        repo: Path, remote: Path, host: Host) -> None:
    # RLC-AC2, VRL-AC16, AC 1
    plugin(repo, "tempergraph", "0.10.0", engine=True, entries=[entry("e1", "added"), entry("e2", "changed")])
    plugin(repo, "a", "0.10.0", entries=[entry("e1", "added"), entry("e2", "changed")])
    put(repo, "site/blog/releases/0.10.0.json", written([]))
    head = commit(repo)
    tag_on_remote(repo, "tempergraph--v0.10.0", head)
    tag_on_remote(repo, "a--v0.10.0", head)
    code, out = run_release(repo, head, host)
    assert code == 0 and "warning" not in out, out
    assert "A **summary**." in host.releases()["tempergraph--v0.10.0"]["body"]
    assert "A **summary**." not in host.releases()["a--v0.10.0"]["body"]


@pytest.mark.parametrize("case", ["no-line", "highlights-not-a-list"])
def test_release_content_in_the_notes_that_is_not_consistent_gives_the_dense_form_one_warning_and_no_failure(
        repo: Path, remote: Path, host: Host, case: str) -> None:
    # VRL-AC15, AC 1
    entries = [entry("e1", "added"), entry("e2", "changed")]
    release = notes_release()
    if case == "no-line":
        del entries[1]["line"]
    else:
        release["highlights"] = "not a list"
    plugin(repo, "a", "1.0.0", entries=entries, release=release)
    head = commit(repo)
    tag_on_remote(repo, "a--v1.0.0", head)
    code, out = run_release(repo, head, host)
    assert code == 0, out
    text = host.releases()["a--v1.0.0"]["body"]
    assert "### Added" in text and "## Highlights" not in text
    assert out.count("warning: ") == 1


def test_notes_with_no_line_no_group_and_no_release_stay_readable_and_give_the_dense_form(
        repo: Path, remote: Path, host: Host) -> None:
    # RLC-AC3 (RLC-B3), AC 1
    entries = [entry("e1", "added"), entry("e2", "changed")]
    for item in entries:
        item.pop("line", None)
        item.pop("group", None)
    plugin(repo, "a", "1.0.0", entries=entries)
    head = commit(repo)
    tag_on_remote(repo, "a--v1.0.0", head)
    code, out = run_release(repo, head, host)
    assert code == 0 and "warning" not in out, out
    text = host.releases()["a--v1.0.0"]["body"]
    assert "### Added" in text and "- **e1** s: n" in text and "## Highlights" not in text


def test_a_package_release_keeps_the_dense_form_though_a_content_file_exists(
        repo: Path, remote: Path, host: Host) -> None:
    # VRL-AC16, AC 1
    plugin(repo, "a", "1.0.0", entries=[entry("e1", "added"), entry("e2", "changed")])
    put(repo, "site/blog/releases/1.0.0.json", written([]))
    head = commit(repo)
    tag_on_remote(repo, "a--v1.0.0", head)
    code, out = run_release(repo, head, host)
    assert code == 0, out
    assert "### Added" in host.releases()["a--v1.0.0"]["body"] and "## Highlights" not in host.releases()["a--v1.0.0"]["body"]


# -- VRL-AC8: the Latest mark --------------------------------------------------------------------------------------


def test_a_higher_engine_release_takes_the_mark_and_other_releases_leave_it(
        repo: Path, remote: Path, host: Host) -> None:
    # VRL-AC8, AC 2
    engine_pair(repo)
    head = git(repo, "rev-parse", "HEAD")
    tag_on_remote(repo, "a--v1.0.0", head)
    host.seed("tempergraph--v0.10.0", latest=True)
    code, out = run_release(repo, head, host)
    assert code == 0, out
    releases = host.releases()
    assert releases["tempergraph--v0.11.0"]["latest"] is True
    assert releases["tempergraph--v0.10.0"]["latest"] is False
    assert releases["a--v1.0.0"]["latest"] is False
    creates = [call for call in host.calls() if call.startswith("release create")]
    assert next(c for c in creates if "tempergraph--v0.11.0" in c).endswith("--latest=true")
    assert next(c for c in creates if "a--v1.0.0" in c).endswith("--latest=false")


def test_another_plugin_and_an_older_engine_release_created_later_leave_the_mark(
        repo: Path, remote: Path, host: Host) -> None:
    # VRL-AC8, AC 2: the versions are compared as numbers, so 0.10.0 is higher than 0.9.0
    plugin(repo, "tempergraph", "0.9.0", engine=True)
    first = commit(repo)
    tag_on_remote(repo, "tempergraph--v0.9.0", first)
    plugin(repo, "tempergraph", "0.10.0", engine=True)
    plugin(repo, "a", "1.0.0")
    head = commit(repo)
    tag_on_remote(repo, "tempergraph--v0.10.0", head)
    tag_on_remote(repo, "a--v1.0.0", head)
    host.seed("tempergraph--v0.10.0", latest=True)
    code, out = run_release(repo, head, host)
    assert code == 0, out
    releases = host.releases()
    assert releases["tempergraph--v0.9.0"]["latest"] is False
    assert releases["a--v1.0.0"]["latest"] is False
    assert releases["tempergraph--v0.10.0"]["latest"] is True
    assert all(call.endswith("--latest=false") for call in host.calls() if call.startswith("release create"))


def test_the_mark_stays_when_the_newest_engine_tag_cannot_get_its_release(
        repo: Path, remote: Path, host: Host) -> None:
    # VRL-AC8, AC 2, AC 4
    plugin(repo, "tempergraph", "0.10.0", engine=True)
    first = commit(repo)
    tag_on_remote(repo, "tempergraph--v0.10.0", first)
    plugin(repo, "tempergraph", "0.11.0", engine=True)
    put(repo, notes_rel("tempergraph", "0.11.0", True), None)
    head = commit(repo)
    tag_on_remote(repo, "tempergraph--v0.11.0", head)
    host.seed("tempergraph--v0.10.0", latest=True)
    code, out = run_release(repo, head, host)
    assert code == 1, out
    assert "tempergraph--v0.11.0" not in host.releases()
    assert host.releases()["tempergraph--v0.10.0"]["latest"] is True


# -- VRL-AC9: a release that exists is left as it is --------------------------------------------------------------


def test_a_second_run_and_a_release_a_person_wrote_cause_no_create_edit_or_delete(
        repo: Path, remote: Path, host: Host) -> None:
    # VRL-AC9, AC 3
    plugin(repo, "a", "1.0.0")
    plugin(repo, "b", "1.0.0")
    plugin(repo, "c", "1.0.0")
    head = commit(repo)
    for name in ("a", "b", "c"):
        tag_on_remote(repo, f"{name}--v1.0.0", head)
    host.seed("b--v1.0.0", latest=True)
    host.seed("c--v1.0.0", draft=True)
    code, out = run_release(repo, head, host)
    assert code == 0, out
    after_first = host.releases()
    assert after_first["b--v1.0.0"]["title"] == "by a person" and after_first["c--v1.0.0"]["draft"] is True
    assert [call for call in host.calls() if call.startswith("release create")] == [
        next(call for call in host.calls() if "a--v1.0.0" in call)]
    host.clear()
    code, out = run_release(repo, head, host)
    assert code == 0 and "no releases created" in out, out
    assert host.releases() == after_first
    assert host.calls() and all(call.startswith("release list") for call in host.calls())


def test_the_stand_in_edits_only_the_body_of_the_release_it_is_given(host: Host, tmp_path: Path) -> None:
    # VRL-AC17, AC 5: the stand-in the rewrite tests rest on views a release and replaces its body and nothing else
    host.seed("a--v1.0.0", latest=True)
    host.seed("b--v1.0.0")

    def gh(*args: str, text: str = "") -> subprocess.CompletedProcess[str]:
        return subprocess.run(["gh", *args], input=text, capture_output=True, text=True, check=False, timeout=60,
                              cwd=tmp_path, env=host.env())

    viewed = gh("release", "view", "a--v1.0.0", "--json", "tagName,name,body,isDraft,isPrerelease")
    assert viewed.returncode == 0 and json.loads(viewed.stdout)["body"] == "by a person\n"
    assert gh("release", "view", "none--v1.0.0").returncode == 1
    assert gh("release", "edit", "a--v1.0.0", "--title", "x", text="new\n").returncode == 1
    assert gh("release", "edit", "a--v1.0.0", "--notes-file", "-", text="new\n").returncode == 0
    after = host.releases()
    assert after["a--v1.0.0"] == {"tag": "a--v1.0.0", "title": "by a person", "body": "new\n", "draft": False,
                                  "prerelease": False, "latest": True}
    assert after["b--v1.0.0"]["body"] == "by a person\n"


def test_the_script_never_edits_deletes_or_pushes() -> None:
    # VRL-AC9, AC 3
    text = SCRIPT.read_text(encoding="utf-8")
    for word in ("release edit", "release delete", '"edit"', '"delete"', '"push"', "--draft", "--prerelease"):
        assert word not in text, word


# -- VRL-AC10: notes that cannot be read ---------------------------------------------------------------------------


@pytest.mark.parametrize("case", ["missing", "empty", "not-json", "no-entry"])
def test_notes_that_cannot_be_read_fail_the_tag_with_its_name_and_the_file(
        repo: Path, remote: Path, host: Host, case: str) -> None:
    # VRL-AC10, AC 4
    plugin(repo, "a", "1.0.0")
    notes = notes_rel("a", "1.0.0", False)
    if case == "missing":
        put(repo, notes, None)
    elif case == "empty":
        put(repo, notes, "")
    elif case == "not-json":
        put(repo, notes, "{not json")
    else:
        put(repo, notes, {"schema_version": 1, "entries": []})
    head = commit(repo)
    tag_on_remote(repo, "a--v1.0.0", head)
    code, out = run_release(repo, head, host)
    assert code == 1, out
    line = next(line for line in out.splitlines() if line.startswith("FAIL a--v1.0.0:"))
    assert notes in line
    assert host.releases() == {}
    assert not any(call.startswith("release create") for call in host.calls())


# -- VRL-AC11: a refusal by the code host --------------------------------------------------------------------------


def test_a_refusal_fails_the_tag_with_its_name_and_the_reason(repo: Path, remote: Path, host: Host) -> None:
    # VRL-AC11, AC 4
    plugin(repo, "a", "1.0.0")
    head = commit(repo)
    tag_on_remote(repo, "a--v1.0.0", head)
    code, out = run_release(repo, head, host, GH_REFUSE_TAGS="a--v1.0.0")
    assert code == 1, out
    line = next(line for line in out.splitlines() if line.startswith("FAIL a--v1.0.0:"))
    assert "HTTP 403: the host refuses a--v1.0.0" in line
    assert host.releases() == {}


# -- VRL-AC12, VRL-AC13: one failure leaves the others, and fails the job -------------------------------------------


def test_a_plugin_without_notes_leaves_the_tags_and_releases_of_the_others(
        repo: Path, remote: Path, host: Host, tmp_path: Path) -> None:
    # VRL-AC12, AC 1, AC 4
    plugin(repo, "a", "1.0.0")
    plugin(repo, "b", "1.0.0")
    plugin(repo, "c", "1.0.0")
    put(repo, notes_rel("c", "1.0.0", False), None)
    head = commit(repo)
    push(repo)
    code, tags_out = run_tags(repo, head)
    assert code == 1, tags_out
    assert remote_tags(remote) == ["a--v1.0.0", "b--v1.0.0"]
    code, out = run_release(repo, head, host, "--tagged", tagged_file(tmp_path, tags_out))
    assert code == 0, out
    assert set(host.releases()) == {"a--v1.0.0", "b--v1.0.0"}


def test_the_refusal_of_one_tag_leaves_the_release_of_the_other(repo: Path, remote: Path, host: Host) -> None:
    # VRL-AC12, VRL-AC13, AC 4
    head = raised_pair(repo)
    code, out = run_tags(repo, head)
    assert code == 0, out
    code, out = run_release(repo, head, host, GH_REFUSE_TAGS="a--v1.0.0")
    assert code == 1, out
    assert set(host.releases()) == {"b--v2.0.0"}
    assert refs(remote)


def test_a_run_in_which_no_tag_failed_ends_as_passed(repo: Path, remote: Path, host: Host) -> None:
    # VRL-AC13, AC 4
    head = raised_pair(repo)
    run_tags(repo, head)
    code, out = run_release(repo, head, host)
    assert code == 0, out
    assert set(host.releases()) == {"a--v1.0.0", "b--v2.0.0"}


# -- EPP-AC1: the publish start --------------------------------------------------------------------------------------


def starts(host: Host) -> list[str]:
    return [call for call in host.calls() if call.startswith("workflow run")]


def test_the_engine_tag_the_run_created_starts_one_publish_and_another_tag_starts_none(
        repo: Path, remote: Path, host: Host, tmp_path: Path) -> None:
    # EPP-AC1, AC 5
    plugin(repo, "tempergraph", "0.11.0", engine=True)
    plugin(repo, "a", "1.0.0")
    head = commit(repo)
    push(repo)
    code, tags_out = run_tags(repo, head)
    assert code == 0, tags_out
    code, out = run_release(repo, head, host, "--tagged", tagged_file(tmp_path, tags_out))
    assert code == 0, out
    assert starts(host) == [PUBLISH + "tempergraph--v0.11.0"]
    assert "started the publish for tempergraph--v0.11.0" in out
    # a second run for the same push: the tag script created nothing, so its lines hold no tag
    host.clear()
    code, tags_out = run_tags(repo, head)
    code, out = run_release(repo, head, host, "--tagged", tagged_file(tmp_path, tags_out))
    assert code == 0 and starts(host) == [], out


def test_no_start_for_another_plugin_for_no_line_or_for_a_run_without_the_file(
        repo: Path, remote: Path, host: Host, tmp_path: Path) -> None:
    # EPP-AC1, AC 5
    first, second = engine_pair(repo)
    head = git(repo, "rev-parse", "HEAD")
    other = tagged_file(tmp_path, f"tagged a--v1.0.0 {head}\n")
    assert run_release(repo, head, host, "--tagged", other)[0] == 0
    assert starts(host) == []
    assert run_release(repo, head, host, "--tagged", tagged_file(tmp_path, "no tags created\n"))[0] == 0
    assert run_release(repo, head, host)[0] == 0
    assert starts(host) == []
    both = tagged_file(tmp_path, f"tagged a--v1.0.0 {head}\ntagged tempergraph--v0.11.0 {second}\n")
    assert run_release(repo, head, host, "--tagged", both)[0] == 0
    assert starts(host) == [PUBLISH + "tempergraph--v0.11.0"]


def test_a_failed_plugin_does_not_stop_the_publish_start(
        repo: Path, remote: Path, host: Host, tmp_path: Path) -> None:
    # EPP-AC1, AC 5, AC 4
    plugin(repo, "tempergraph", "0.11.0", engine=True)
    plugin(repo, "a", "1.0.0")
    put(repo, notes_rel("a", "1.0.0", False), None)
    head = commit(repo)
    tag_on_remote(repo, "a--v1.0.0", head)
    tag_on_remote(repo, "tempergraph--v0.11.0", head)
    tagged = tagged_file(tmp_path, f"tagged tempergraph--v0.11.0 {head}\n")
    code, out = run_release(repo, head, host, "--tagged", tagged)
    assert code == 1, out
    assert starts(host) == [PUBLISH + "tempergraph--v0.11.0"]
    assert "FAIL a--v1.0.0:" in out


def test_a_refused_start_fails_the_job_with_the_tag_and_the_reason(
        repo: Path, remote: Path, host: Host, tmp_path: Path) -> None:
    # EPP-AC1, AC 5
    plugin(repo, "tempergraph", "0.11.0", engine=True)
    head = commit(repo)
    tag_on_remote(repo, "tempergraph--v0.11.0", head)
    tagged = tagged_file(tmp_path, f"tagged tempergraph--v0.11.0 {head}\n")
    code, out = run_release(repo, head, host, "--tagged", tagged, GH_REFUSE_WORKFLOW="1")
    assert code == 1, out
    line = next(line for line in out.splitlines() if line.startswith("FAIL tempergraph--v0.11.0:"))
    assert "HTTP 422: the workflow cannot be started" in line
    assert "tempergraph--v0.11.0" in host.releases()


def test_releases_that_cannot_be_listed_end_the_run_with_status_2_and_create_nothing(
        repo: Path, remote: Path, host: Host) -> None:
    # EPP-AC1, VRL-AC13, AC 4
    plugin(repo, "a", "1.0.0")
    head = commit(repo)
    tag_on_remote(repo, "a--v1.0.0", head)
    code, out = run_release(repo, head, host, GH_FAIL_LIST="1")
    assert code == 2, out
    assert "cannot list the releases" in out and "HTTP 500: the host is down" in out
    assert host.releases() == {}
    assert not any(call.startswith("release create") for call in host.calls())


def test_the_publish_of_a_new_engine_tag_starts_though_the_releases_cannot_be_listed(
        repo: Path, remote: Path, host: Host, tmp_path: Path) -> None:
    # EPP-AC1, AC 5: the start does not depend on the releases (EPP-B1); nothing starts it again after this run
    plugin(repo, "tempergraph", "0.11.0", engine=True)
    plugin(repo, "a", "1.0.0")
    head = commit(repo)
    tag_on_remote(repo, "tempergraph--v0.11.0", head)
    tag_on_remote(repo, "a--v1.0.0", head)
    tagged = tagged_file(tmp_path, f"tagged tempergraph--v0.11.0 {head}\ntagged a--v1.0.0 {head}\n")
    code, out = run_release(repo, head, host, "--tagged", tagged, GH_FAIL_LIST="1")
    assert code == 2, out
    assert "cannot list the releases" in out
    assert starts(host) == [PUBLISH + "tempergraph--v0.11.0"]
    assert host.releases() == {}
    assert not any(call.startswith("release create") for call in host.calls())


def test_a_refused_start_and_releases_that_cannot_be_listed_both_end_the_run_without_a_release(
        repo: Path, remote: Path, host: Host, tmp_path: Path) -> None:
    # EPP-AC1, AC 5
    plugin(repo, "tempergraph", "0.11.0", engine=True)
    head = commit(repo)
    tag_on_remote(repo, "tempergraph--v0.11.0", head)
    tagged = tagged_file(tmp_path, f"tagged tempergraph--v0.11.0 {head}\n")
    code, out = run_release(repo, head, host, "--tagged", tagged, GH_FAIL_LIST="1", GH_REFUSE_WORKFLOW="1")
    assert code == 2, out
    assert "FAIL tempergraph--v0.11.0: the publish was not started" in out
    assert "cannot list the releases" in out
    assert host.releases() == {}


def test_a_missing_head_ends_the_run_with_status_2(repo: Path, remote: Path, host: Host) -> None:
    # VRL-AC13, AC 4
    code, out = run_release(repo, "no-such-revision", host)
    assert code == 2 and "no-such-revision" in out
