"""Asking an outside source and tying its answer to the tree (OCR-B5 to OCR-B11, OCR-B16, OCR-B18)."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from tempergraph import git as gitmod
from tempergraph.run import outside
from tempergraph.run import outside_layout as layout
from tempergraph.run.commands import OutsideSource, ResolvedCommand, resolve_command
from tempergraph.security.scrub import DROPPED

FAKE = '''
import json, os, sys, time
mode = json.load(open(os.environ["FAKE_MODE"]))
with open(mode["log"], "a") as fh:
    fh.write(json.dumps({k: v for k, v in os.environ.items() if k.startswith("TEMPERGRAPH_OUTSIDE_")}) + "\\n")
if mode.get("sleep"):
    time.sleep(mode["sleep"])
if mode.get("edit"):
    with open(mode["edit"], "a") as fh:
        fh.write("edited\\n")
answer = {"commit": os.environ["TEMPERGRAPH_OUTSIDE_COMMIT"], "command": os.environ["TEMPERGRAPH_OUTSIDE_COMMAND"],
          "finished": True, "exit_code": 0, "seconds": 3.5, "tail": "tail line", "output": "line one\\nline two"}
for k, v in mode.get("answer", {}).items():
    if v == "__DEL__":
        answer.pop(k, None)
    else:
        answer[k] = v
if mode.get("progress"):
    print("progress 1")
    print("progress 2")
if "raw" in mode:
    if mode["raw"]:
        print(mode["raw"])
else:
    print(json.dumps(answer))
    print("")
sys.exit(mode.get("exit", 0))
'''

SECRET = "sk-" + "a1B2c3D4" * 4
WORDS = {"answered", "not asked", "unavailable", "unreadable", "other command", "not finished", "commit unknown",
         "tree differs", "other commit", "changed while asked", "no base layout"}


@dataclass
class Repo:
    root: Path
    commits: list[str]
    mode_file: Path
    log: Path
    out: Path

    def mode(self, **kw: Any) -> None:
        self.mode_file.write_text(json.dumps({"log": str(self.log), **kw}), encoding="utf-8")

    def starts(self) -> list[dict[str, str]]:
        if not self.log.exists():
            return []
        return [json.loads(ln) for ln in self.log.read_text(encoding="utf-8").splitlines() if ln]


def _git(root: Path, *args: str) -> str:
    return gitmod.git(list(args), root).strip()


def _commit(root: Path, files: dict[str, str], message: str) -> str:
    for name, body in files.items():
        (root / name).write_text(body, encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "--quiet", "-m", message)
    return _git(root, "rev-parse", "HEAD")


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Repo:
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init", "--quiet")
    _git(root, "config", "user.email", "t@example.invalid")
    _git(root, "config", "user.name", "t")
    _git(root, "config", "commit.gpgsign", "false")
    (root / "sub").mkdir()
    (root / "sub" / "x.txt").write_text("x\n", encoding="utf-8")
    c0 = _commit(root, {"fake.py": FAKE, "a.txt": "0\n", "notes.md": "0\n"}, "zero")
    c1 = _commit(root, {"a.txt": "1\n"}, "one")
    c2 = _commit(root, {"notes.md": "2\n"}, "two")
    mode_file = tmp_path / "mode.json"
    monkeypatch.setenv("FAKE_MODE", str(mode_file))
    r = Repo(root, [c0, c1, c2], mode_file, tmp_path / "starts.log", tmp_path / "out")
    r.mode()
    return r


CMD = ResolvedCommand(argv=("make", "test"), prefix="make test")


def _resolver(root: Path) -> Callable[[str], Any]:
    return lambda text: resolve_command(["python3 fake.py", "no-such-program-xyz"], text, root)


def go(r: Repo, *, cmd: ResolvedCommand = CMD, source: OutsideSource | None = None, left_s: float = 1000.0,
       min_start_s: float = 1.0, recorded_s: float | None = None, leave_out: tuple[str, ...] = (),
       workdir: Path | None = None, **extra: Any) -> outside.Asked:
    src = source or OutsideSource(prefix="make test", command="python3 fake.py", name="elsewhere", bound_s=60)
    if "lay_out" not in extra:  # a layout of the fixture's last commit, which the workspace's files equal
        top = workdir or r.root
        folder = layout.run_folder(r.out.parent / "state", "wf", "T-1")
        extra["lay_out"] = lambda seconds: layout.lay_out(folder, top, r.commits[-1], timeout_s=seconds)
    elif extra["lay_out"] is None:
        del extra["lay_out"]
    return outside.ask(src, cmd, workdir or r.root, leave_out=leave_out, left_s=left_s, min_start_s=min_start_s,
                       recorded_s=recorded_s, out_dir=r.out, number=7, resolve=_resolver(r.root), **extra)


def test_ocr_ac4_the_source_starts_once_with_the_command_commit_tree_and_whole_seconds(repo: Repo) -> None:
    # OCR-AC4
    cmd = ResolvedCommand(argv=("make", "test", "-j", "4"), prefix="make test", cwd="sub")
    src = OutsideSource(prefix="make test", command="python3 fake.py", name="elsewhere", bound_s=90.6)
    got = go(repo, cmd=cmd, source=src)
    starts = repo.starts()
    assert len(starts) == 1
    assert starts[0] == {"TEMPERGRAPH_OUTSIDE_COMMAND": "cd sub && make test -j 4",
                         "TEMPERGRAPH_OUTSIDE_COMMIT": repo.commits[-1],
                         "TEMPERGRAPH_OUTSIDE_TREE": _git(repo.root, "rev-parse", "HEAD^{tree}"),
                         "TEMPERGRAPH_OUTSIDE_SECONDS": "91"}
    assert got.word == "answered" and got.commit_asked == repo.commits[-1]
    # a bound under one second is given and told as one whole second (OCR-B7), AC 3
    tiny = OutsideSource(prefix="make test", command="python3 fake.py", name="elsewhere", bound_s=0.4)
    told: list[float] = []
    assert go(repo, cmd=cmd, source=tiny, announce=told.append).word == "answered"
    assert repo.starts()[-1]["TEMPERGRAPH_OUTSIDE_SECONDS"] == "1" and told == [1]


def test_ocr_ac11_with_no_layout_function_the_call_is_no_base_layout_and_nothing_starts(repo: Repo) -> None:
    # OCR-AC11 (OCR-B16), AC 9
    got = go(repo, lay_out=None)
    assert got.word == "no base layout" and got.run is None and got.commit_asked == ""
    assert repo.starts() == [] and "no base layout" in outside.WORDS


def test_ocr_ac4_the_answer_is_the_last_non_blank_line_and_unknown_fields_are_ignored(repo: Repo) -> None:
    # OCR-AC4, OCR-AC7
    repo.mode(progress=True, answer={"extra_field": {"x": 1}, "exit_code": 1, "seconds": 540})
    got = go(repo)
    assert got.word == "answered" and got.run is not None
    run = got.run
    assert (run.exit_code, run.finished, run.reused, run.source, run.duration_s) == (1, True, True, "elsewhere", 540)
    assert run.ran_and_failed and run.reported_s == 540 and run.outside_result == "answered"
    assert run.tail == "tail line"
    assert Path(run.output_path).read_text(encoding="utf-8") == "line one\nline two"
    assert run.output_path == str(repo.out / "7.out")
    assert not (repo.out / "7.outside.out").exists()
    assert _git(repo.root, "status", "--porcelain=v1", "--untracked-files=all") == ""


@pytest.mark.parametrize("answer", [
    {"seconds": "__DEL__"}, {"seconds": "3"}, {"seconds": True}, {"seconds": float("nan")},
    {"seconds": float("inf")}, {"seconds": -1}, {"exit_code": True}, {"exit_code": "0"}, {"commit": "abc123"},
    {"command": "__DEL__"}, {"finished": "yes"}, {"tail": "__DEL__"}, {"output": 5},
])
def test_ocr_ac4_an_answer_with_a_missing_or_wrong_field_is_unreadable(repo: Repo, answer: dict[str, Any]) -> None:
    repo.mode(answer=answer)
    got = go(repo)
    assert got.word == "unreadable" and got.run is None
    assert got.commit_asked == repo.commits[-1]


def test_ocr_ac4_a_last_line_that_is_no_json_is_unreadable(repo: Repo) -> None:
    repo.mode(raw="not json at all")
    assert go(repo).word == "unreadable"
    repo.mode(raw="[1, 2]")
    assert go(repo).word == "unreadable"


@pytest.mark.parametrize("mode", [
    {"exit": 1}, {"raw": ""}, {"sleep": 30},
])
def test_ocr_ac5_a_source_that_fails_prints_nothing_or_outlasts_its_bound_is_unavailable(
        repo: Repo, mode: dict[str, Any]) -> None:
    # OCR-AC5, OCR-AC9
    repo.mode(**mode)
    src = OutsideSource(prefix="make test", command="python3 fake.py", name="elsewhere", bound_s=1)
    got = go(repo, source=src)
    assert got.word == "unavailable" and got.run is None
    assert not (repo.out / "7.outside.out").exists()


def test_ocr_ac5_a_missing_program_is_unavailable(repo: Repo) -> None:
    src = OutsideSource(prefix="make test", command="no-such-program-xyz", name="elsewhere", bound_s=5)
    got = go(repo, source=src)
    assert got.word == "unavailable" and got.run is None and repo.starts() == []


def test_ocr_ac5_a_source_command_the_check_cannot_start_is_unavailable(repo: Repo) -> None:
    src = OutsideSource(prefix="make test", command="rm -rf stuff", name="elsewhere", bound_s=5)
    assert go(repo, source=src).word == "unavailable"


def test_ocr_ac5_the_bound_is_counted_against_the_seconds_left(repo: Repo) -> None:
    # OCR-AC5, OSS-AC2 (OCR-B7, OSS-B2): the source is given its bound whatever the recorded duration, or is not asked
    src = OutsideSource(prefix="make test", command="python3 fake.py", name="elsewhere", bound_s=60)
    folder = layout.run_folder(repo.out.parent / "state", "wf", "T-1")
    laid = layout.lay_out(folder, repo.root, repo.commits[-1])  # made before the calls: the layout's seconds are small
    kw: dict[str, Any] = {"source": src, "min_start_s": 10, "lay_out": lambda _s: laid}
    go(repo, left_s=100.5, recorded_s=20, **kw)  # a need of 25 s: 75 s of room hold the bound
    go(repo, left_s=100.5, recorded_s=None, **kw)
    go(repo, left_s=100.5, recorded_s=2, **kw)
    assert [s["TEMPERGRAPH_OUTSIDE_SECONDS"] for s in repo.starts()] == ["60", "60", "60"]
    short = go(repo, left_s=100.5, recorded_s=40, **kw)  # a need of 50 s: 50 s of room do not hold the bound
    assert short.word == "not asked" and len(repo.starts()) == 3
    small = OutsideSource(prefix="make test", command="python3 fake.py", name="elsewhere", bound_s=15)
    go(repo, source=small, left_s=90, min_start_s=1)
    assert repo.starts()[-1]["TEMPERGRAPH_OUTSIDE_SECONDS"] == "15"


def test_ocr_ac5_a_command_that_needs_all_the_seconds_left_is_not_asked(repo: Repo) -> None:
    # OCR-AC5, OCR-AC3, OSS-AC3
    got = go(repo, left_s=100, recorded_s=80, min_start_s=10)
    assert got.word == "not asked" and got.commit_asked == "" and got.run is None and got.reason == "no room"
    assert repo.starts() == []
    assert go(repo, left_s=5, min_start_s=10).word == "not asked"


@pytest.mark.parametrize(("answer", "word"), [
    ({"command": "make other"}, "other command"),
    ({"command": "make other", "commit": "f" * 40}, "other command"),
    ({"finished": False}, "not finished"),
    ({"exit_code": None}, "not finished"),
    ({"commit": "f" * 40}, "commit unknown"),
])
def test_ocr_ac6_an_answer_that_is_not_tied_gets_its_word_in_the_order_of_the_spec(
        repo: Repo, answer: dict[str, Any], word: str) -> None:
    # OCR-AC6
    repo.mode(answer=answer)
    got = go(repo)
    assert got.word == word and got.run is None and word in WORDS
    assert got.commit_asked == repo.commits[-1]


def test_ocr_ac6_a_commit_with_another_tree_differs_unless_the_path_is_left_out(repo: Repo) -> None:
    # OCR-AC6
    c0, c1, _ = repo.commits
    repo.mode(answer={"commit": c0})
    assert go(repo).word == "tree differs"
    assert go(repo, leave_out=("notes.md",)).word == "tree differs"  # c0 differs in a.txt as well
    repo.mode(answer={"commit": c1})
    assert go(repo).word == "tree differs"
    # a commit that differs from the head only in a left-out path is another commit, not the commit asked
    assert go(repo, leave_out=("notes.md",)).word == "other commit"
    assert go(repo, leave_out=("notes.md",)).run is None


def test_ocr_ac6_an_answer_for_another_commit_with_the_head_commits_tree_is_other_commit(repo: Repo) -> None:
    # OCR-AC6 (U8 = a)
    tree = _git(repo.root, "rev-parse", "HEAD^{tree}")
    other = _git(repo.root, "commit-tree", tree, "-p", repo.commits[0], "-m", "another message")
    replaced = repo.commits[-1]
    _git(repo.root, "commit", "--quiet", "--amend", "-m", "amended head")
    head = _git(repo.root, "rev-parse", "HEAD")
    assert head != replaced
    for commit in (other, replaced):
        repo.mode(answer={"commit": commit})
        got = go(repo)
        assert got.word == "other commit" and got.run is None and got.commit_asked == head
        assert "other commit" in outside.WORDS


def test_ocr_ac6_an_answer_that_names_the_head_commit_is_used_also_when_amended(repo: Repo) -> None:
    # OCR-AC6
    _git(repo.root, "commit", "--quiet", "--amend", "-m", "another message")
    head = _git(repo.root, "rev-parse", "HEAD")
    repo.mode(answer={"commit": head})
    got = go(repo)
    assert got.word == "answered" and got.run is not None and got.commit_asked == head


def test_ocr_ac6_a_file_edited_while_the_source_works_is_changed_while_asked(repo: Repo) -> None:
    # OCR-AC6
    repo.mode(edit=str(repo.root / "a.txt"))
    got = go(repo)
    assert got.word == "changed while asked" and got.run is None
    assert got.commit_asked == repo.commits[-1]


def test_ocr_ac6_a_file_edited_in_a_left_out_path_is_no_change_of_the_tree(repo: Repo) -> None:
    # OCR-AC6
    repo.mode(edit=str(repo.root / "notes.md"))
    assert go(repo, leave_out=("notes.md",)).word == "answered"


def test_ocr_ac3_a_workspace_that_is_not_clean_is_not_asked(repo: Repo) -> None:
    # OCR-AC3
    (repo.root / "a.txt").write_text("dirty\n", encoding="utf-8")
    assert go(repo).word == "not asked"
    _git(repo.root, "checkout", "--quiet", "a.txt")
    (repo.root / "staged.txt").write_text("s\n", encoding="utf-8")
    _git(repo.root, "add", "staged.txt")
    assert go(repo).word == "not asked"
    _git(repo.root, "reset", "--quiet", "staged.txt")
    assert go(repo).word == "not asked"  # still untracked
    (repo.root / "staged.txt").unlink()
    (repo.root / ".gitignore").write_text("ignored.txt\n", encoding="utf-8")
    _commit(repo.root, {}, "ignore")
    (repo.root / "ignored.txt").write_text("i\n", encoding="utf-8")
    (repo.root / ".tempergraph").mkdir()
    (repo.root / ".tempergraph" / "state.json").write_text("{}", encoding="utf-8")
    assert go(repo).word == "answered"  # an ignored file and the state root are no change
    assert len(repo.starts()) == 1


def test_ocr_ac3_a_workspace_outside_git_or_with_no_commit_is_not_asked(repo: Repo, tmp_path: Path) -> None:
    # OCR-AC3
    plain = tmp_path / "plain"
    plain.mkdir()
    (plain / "fake.py").write_text(FAKE, encoding="utf-8")
    empty = tmp_path / "empty"
    empty.mkdir()
    _git(empty, "init", "--quiet")
    for folder in (plain, empty):
        got = go(repo, workdir=folder)
        assert got.word == "not asked" and got.commit_asked == "" and got.run is None
    assert repo.starts() == []


def test_ocr_ac12_a_secret_in_the_answer_is_in_neither_the_tail_nor_the_output_file(repo: Repo) -> None:
    # OCR-AC12
    repo.mode(answer={"tail": f"key {SECRET}", "output": f"line\nkey {SECRET}\n"})
    got = go(repo)
    assert got.run is not None
    assert SECRET not in got.run.tail and "line" not in got.run.tail
    body = Path(got.run.output_path).read_text(encoding="utf-8")
    assert SECRET not in body and "line" in body
    for path in repo.out.iterdir():
        assert SECRET not in path.read_text(encoding="utf-8", errors="replace")
    assert not (repo.out / "7.outside.out").exists()  # it held the answer unscrubbed


def test_ocr_ac12_a_scrubber_that_raises_leaves_the_fixed_word(repo: Repo) -> None:
    # OCR-AC12
    def broken(text: str) -> str:
        raise RuntimeError("boom")

    got = go(repo, scrubber=broken)
    assert got.word == "answered" and got.run is not None
    assert got.run.tail == DROPPED
    assert Path(got.run.output_path).read_text(encoding="utf-8") == DROPPED
    assert not (repo.out / "7.outside.out").exists()
