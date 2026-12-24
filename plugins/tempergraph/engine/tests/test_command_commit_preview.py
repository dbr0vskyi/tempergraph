"""A preview of uncommitted work answers no gate and says what it judged (CRR-B18, CRR-B19)."""

from __future__ import annotations

import io
import subprocess
from dataclasses import dataclass
from pathlib import Path

import pytest

from tempergraph.contracts import CallableRef, CheckFinding, CheckResult, Criterion, GateSpec
from tempergraph.run import selfcheck
from tempergraph.run.checks import CheckContext, git_facts, run_check

PREFIX = "python3 check.py"
SAID = "judged the commit before the work"


def g(root: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True).stdout.strip()


def command_check(ctx: CheckContext) -> CheckResult:
    """A fixture check: one command, whose exit code is the verdict."""
    got = ctx.run(str(ctx.request["command"]), reuse=bool(ctx.request["reuse"]))
    ok = got.exit_code == 0
    return CheckResult(result="PASS" if ok else "FAIL", evidence=f"reused={got.reused}",
                       findings=[CheckFinding(status="pass" if ok else "fail", criterion="c1", place="-", message="-")])


GATE = GateSpec(criteria=(Criterion(text="-"),), check=CallableRef(module=__name__, qualname="command_check"))


@dataclass
class Scratch:
    root: Path
    tmp: Path
    base: str = ""

    def starts(self) -> int:
        counter = self.tmp / "counter"
        return len(counter.read_text().splitlines()) if counter.exists() else 0

    def write_flag(self, word: str) -> None:
        (self.root / "flag.txt").write_text(word + "\n")

    def commit(self) -> None:
        g(self.root, "add", "-A")
        g(self.root, "commit", "-q", "-m", "c")

    def ctx(self, command: str, reuse: bool) -> CheckContext:
        return CheckContext(unit="u", workdir=self.root, request={"command": command, "reuse": reuse},
                            allow=(PREFIX,), out_dir=self.tmp / "out", reuse_store=self.tmp / "runs.jsonl",
                            git=git_facts(self.root, self.base))

    def preview(self, command: str, reuse: bool = True) -> str:
        ticket = selfcheck.issue(self.tmp / "state", GATE, self.ctx(command, reuse), thread="t", limit=3)
        out = io.StringIO()
        assert selfcheck.run(self.tmp / "state", ticket, out) == 0
        return out.getvalue()

    def gate(self, command: str) -> tuple[str, bool]:
        """The gate's verdict and whether its command was answered from an earlier run."""
        res, _ = run_check(GATE, self.ctx(command, True))
        return res.result, bool(res.runs[0]["reused"])


@pytest.fixture
def scratch(repo: Path, tmp_path: Path) -> Scratch:
    """`check.py HEAD` reads `flag.txt` as `HEAD` holds it, any other word reads the file; `good` exits 0."""
    body = f"""import subprocess, sys
with open({str(tmp_path / "counter")!r}, "a") as fh:
    fh.write("x\\n")
if sys.argv[1] == "HEAD":
    text = subprocess.run(["git", "show", "HEAD:flag.txt"], capture_output=True, text=True).stdout
else:
    text = open({str(repo / "flag.txt")!r}).read()
sys.exit(0 if text.strip() == "good" else 1)
"""
    (repo / "sub").mkdir()
    (repo / "sub" / "check.py").write_text(body)
    (repo / "check.py").write_text(body)
    s = Scratch(repo, tmp_path)
    s.write_flag("bad")
    s.commit()
    s.base = g(repo, "rev-parse", "HEAD")
    return s


@pytest.mark.parametrize(("before", "work", "previewed", "gated"), [
    ("bad", "good", "FAIL", "PASS"), ("good", "bad", "PASS", "FAIL"),
])
def test_crr_ac16_the_gate_judges_the_committed_work_not_the_previews_commit(
        scratch: Scratch, before: str, work: str, previewed: str, gated: str) -> None:
    # CRR-AC16, AC 3, AC 7
    if before == "good":
        scratch.write_flag(before)
        scratch.commit()
    scratch.write_flag(work)
    assert f"self-check 1 of 3: {previewed}" in scratch.preview(f"{PREFIX} HEAD")
    scratch.commit()
    assert scratch.gate(f"{PREFIX} HEAD") == (gated, False)


def test_crr_ac16_a_preview_of_uncommitted_work_is_not_returned_to_the_gate(scratch: Scratch) -> None:
    # CRR-AC16, AC 3: no commit is made between the preview and the gate
    scratch.write_flag("good")
    scratch.preview(f"{PREFIX} HEAD")
    assert scratch.gate(f"{PREFIX} HEAD") == ("FAIL", False)
    assert scratch.starts() == 2


@pytest.mark.parametrize(("command", "folder"), [
    (f"{PREFIX} HEAD", "."), (f"cd sub && {PREFIX} HEAD", "sub"),
])
def test_crr_ac17_a_preview_says_it_judged_the_commit_before_the_work(
        scratch: Scratch, command: str, folder: str) -> None:
    # CRR-AC17, AC 3: a command that runs, one that is reused and one asked for with no reuse
    scratch.write_flag("good")
    ran, reused, unasked = scratch.preview(command), scratch.preview(command), scratch.preview(command, reuse=False)
    assert "reused=True" in reused and scratch.starts() == 2
    for out in (ran, reused, unasked):
        said = [line for line in out.splitlines() if SAID in line]
        assert len(said) == 1 and f"`{PREFIX}`" in said[0] and f"`{folder}`" in said[0], out


def test_crr_ac17_no_line_for_a_command_tied_to_no_commit_or_on_a_clean_workspace(scratch: Scratch) -> None:
    # CRR-AC17, AC 3
    assert SAID not in scratch.preview(f"{PREFIX} HEAD")
    scratch.write_flag("good")
    assert SAID not in scratch.preview(f"{PREFIX} file")
    assert SAID not in scratch.preview(f"{PREFIX} file", reuse=False)


@pytest.mark.parametrize("word", ["file", "HEAD"])  # tied to no commit, and tied on a clean workspace
def test_chk_ac6_a_previews_run_on_an_unchanged_tree_answers_the_gate(scratch: Scratch, word: str) -> None:
    # CHK-AC6, CRR-AC16, AC 3 (that a preview writes no state: tests/test_self_check.py)
    scratch.preview(f"{PREFIX} {word}")
    assert scratch.gate(f"{PREFIX} {word}") == ("FAIL", True)
    assert scratch.starts() == 1


def test_chk_ac12_an_untied_commands_preview_answers_the_gate_once_the_work_is_committed(scratch: Scratch) -> None:
    # CHK-AC12, AC 3, AC 4
    scratch.write_flag("good")
    scratch.preview(f"{PREFIX} file")
    scratch.commit()
    assert scratch.gate(f"{PREFIX} file") == ("PASS", True)
    assert scratch.starts() == 1
