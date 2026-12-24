"""A check call a declared outside source answers (OCR-B4 to OCR-B8, OCR-B11, OCR-B12, OCR-B14, OCR-B15)."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from tempergraph import git as gitmod
from tempergraph.durability.lock import RunLock
from tempergraph.run import checks as checkmod
from tempergraph.run import command_turn
from tempergraph.run.commands import CommandRun, ResolvedCommand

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
          "finished": True, "exit_code": 1, "seconds": 540, "tail": "FAILED tests/test_a.py::test_one",
          "output": "FAILED tests/test_a.py::test_one\\nFAILED tests/test_b.py::test_two"}
for k, v in mode.get("answer", {}).items():
    if v == "__DEL__":
        answer.pop(k, None)
    else:
        answer[k] = v
if "raw" in mode:
    if mode["raw"]:
        print(mode["raw"])
else:
    print(json.dumps(answer))
sys.exit(mode.get("exit", 0))
'''

CMD = '''
import json, os, sys
mode = json.load(open(os.environ["FAKE_MODE"]))
with open(mode["cmdlog"], "a") as fh:
    fh.write("x\\n")
print("FAILED tests/test_m.py::machine")
sys.exit(mode.get("cmd_exit", 1))
'''

COMMAND = "python3 cmd.py"


@dataclass
class Repo:
    root: Path
    tmp: Path
    mode_file: Path
    log: Path
    cmdlog: Path
    store: Path

    def mode(self, **kw: Any) -> None:
        self.mode_file.write_text(json.dumps({"log": str(self.log), "cmdlog": str(self.cmdlog), **kw}),
                                  encoding="utf-8")

    def starts(self) -> int:
        return len(self.log.read_text(encoding="utf-8").splitlines()) if self.log.exists() else 0

    def machine_runs(self) -> int:
        return len(self.cmdlog.read_text(encoding="utf-8").splitlines()) if self.cmdlog.exists() else 0

    def rows(self) -> list[dict[str, Any]]:
        if not self.store.exists():
            return []
        return [json.loads(ln) for ln in self.store.read_text(encoding="utf-8").splitlines() if ln]

    def declare(self, *, prefix: str = COMMAND, command: str = "python3 fake.py", bound_s: float = 60,
                long: list[str] | None = None) -> None:
        doc: dict[str, Any] = {"schema_version": 1, "outside_sources": [
            {"prefix": prefix, "command": command, "name": "elsewhere", "bound_s": bound_s}]}
        if long:
            doc["long_commands"] = long
        self.commit({"tempergraph.commands.json": json.dumps(doc)}, "declare a source")  # a clean workspace

    def commit(self, files: dict[str, str], message: str = "change") -> str:
        for name, body in files.items():
            (self.root / name).write_text(body, encoding="utf-8")
        gitmod.git(["add", "-A"], self.root)
        gitmod.git(["commit", "--quiet", "--allow-empty", "-m", message], self.root)
        return gitmod.git(["rev-parse", "HEAD"], self.root).strip()

    def ctx(self, *, unit: str = "gate", setting: bool = True, **kw: Any) -> checkmod.CheckContext:
        if "git" not in kw:  # the fixture commits the declaration at the base (OSO-B1)
            kw["git"] = checkmod.GitFacts(base=gitmod.git(["rev-parse", "HEAD"], self.root).strip())
        kw.setdefault("outside_dir", self.tmp / "outside" / "wf" / "T-1")  # the run's folder of base layouts (OSO-B9)
        c = checkmod.CheckContext(unit=unit, workdir=self.root, request={}, out_dir=self.tmp / "out",
                                  allow=(COMMAND, "python3 fake.py"), reuse_store=self.store, outside_results=setting,
                                  base_dir=self.tmp / "bases", **kw)
        c.out_dir.mkdir(parents=True, exist_ok=True)
        c.deadline_at = time.monotonic() + 120
        return c


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Repo:
    root = tmp_path / "repo"
    root.mkdir()
    gitmod.git(["init", "--quiet"], root)
    for k, v in (("user.email", "t@example.invalid"), ("user.name", "t"), ("commit.gpgsign", "false")):
        gitmod.git(["config", k, v], root)
    mode_file = tmp_path / "mode.json"
    monkeypatch.setenv("FAKE_MODE", str(mode_file))
    r = Repo(root, tmp_path, mode_file, tmp_path / "starts.log", tmp_path / "cmd.log", tmp_path / "runs.jsonl")
    r.commit({"fake.py": FAKE, "cmd.py": CMD, "a.txt": "0\n"}, "zero")
    r.declare()
    r.mode()
    return r


def test_ocr_ac1_the_source_is_the_one_the_base_declares_not_the_workspace(repo: Repo) -> None:
    # OCR-AC1 (OCR-B1, OSO-B1), AC 1, AC 4: a declaration removed in the workspace after the base changes nothing
    base = gitmod.git(["rev-parse", "HEAD"], repo.root).strip()
    repo.commit({"tempergraph.commands.json": json.dumps({"schema_version": 1, "outside_sources": []})}, "undeclare")
    run = repo.ctx(git=checkmod.GitFacts(base=base)).run(COMMAND, reuse=True)
    assert repo.starts() == 1 and repo.machine_runs() == 0
    assert run.source == "elsewhere"


def test_ocr_ac4_a_source_answers_the_call_and_no_process_of_the_command_starts(repo: Repo) -> None:
    # OCR-AC4, OCR-AC7, AC 2
    run = repo.ctx().run(COMMAND, reuse=True)
    assert repo.starts() == 1 and repo.machine_runs() == 0
    assert (run.exit_code, run.finished, run.reused, run.source, run.duration_s) == (1, True, True, "elsewhere", 540)
    assert run.ran_and_failed and run.tail == "FAILED tests/test_a.py::test_one"
    out = Path(run.output_path).read_text(encoding="utf-8")
    assert out.splitlines() == ["FAILED tests/test_a.py::test_one", "FAILED tests/test_b.py::test_two"]
    assert [r["run"].get("source") for r in repo.rows()] == ["elsewhere"]


def test_ocr_ac8_a_used_answer_is_stored_and_a_committed_change_asks_again(repo: Repo) -> None:
    # OCR-AC8, AC 3
    repo.ctx(unit="one").run(COMMAND, reuse=True)
    again = repo.ctx(unit="two").run(COMMAND, reuse=True)
    assert again.reused and again.source == "elsewhere" and repo.starts() == 1 and repo.machine_runs() == 0
    repo.commit({"a.txt": "1\n"})  # a committed change to a tracked file
    repo.ctx(unit="three").run(COMMAND, reuse=True)
    assert repo.starts() == 2
    repo.commit({"new.txt": "n\n"})  # an added file git does not ignore
    repo.ctx(unit="four").run(COMMAND, reuse=True)
    assert repo.starts() == 3 and repo.machine_runs() == 0


def test_ocr_ac8_an_exit_code_listed_for_no_reuse_is_returned_and_not_stored(repo: Repo) -> None:
    # OCR-AC8
    codes = {COMMAND: (1,)}
    first = repo.ctx(no_reuse_exit_codes=codes).run(COMMAND, reuse=True)
    assert first.exit_code == 1 and first.source == "elsewhere"
    repo.ctx(unit="two", no_reuse_exit_codes=codes).run(COMMAND, reuse=True)
    assert repo.starts() == 2
    assert all(r.get("no_reuse") or not r["run"].get("source") for r in repo.rows())


def test_ocr_ac10_a_source_call_takes_no_turn_and_the_entries_list_the_command(
        repo: Repo, tmp_path: Path) -> None:
    # OCR-AC10 (also with the source's own command beginning with a declared long prefix)
    repo.declare(long=["python3"])
    home = tmp_path / "home"
    lock = RunLock(tmp_path / "holder.lock").acquire()
    held = command_turn.try_acquire(home, "wf/holder", lock.path, "python3 cmd.py")
    assert held is not None
    calls: list[dict[str, Any]] = []
    ctx = repo.ctx()
    ctx.turn_wait_s, ctx.turn_thread, ctx.turn_home = 30, "wf/me", home
    ctx.turn_lock, ctx.turn_record = tmp_path / "me.lock", calls.append
    started = time.monotonic()
    run = ctx.run(COMMAND, reuse=True)
    lock.release()
    assert run.source == "elsewhere" and calls == [] and time.monotonic() - started < 20
    entries, count, _ = checkmod.command_entries([r.to_json() for r in ctx.runs])
    assert count == 1 and entries[0]["prefix"] == COMMAND and entries[0]["state"] == "reused"


def test_ocr_ac10_a_command_answered_by_a_source_stays_not_long(repo: Repo, tmp_path: Path) -> None:
    # OCR-AC10 (OCR-B15): two source answers of 540 s beside a 120 s limit leave the command not long
    for unit in ("one", "two"):
        repo.commit({"a.txt": unit})
        repo.ctx(unit=unit).run(COMMAND, reuse=True)
    repo.mode(answer={"command": "__DEL__"}, exit=1)  # the source now fails: the next call runs on the machine
    ctx = repo.ctx(unit="three", turn_home=tmp_path / "home", turn_lock=tmp_path / "lock")
    repo.commit({"a.txt": "three"})
    assert ctx._long(ResolvedCommand(argv=("python3", "cmd.py"), prefix=COMMAND), 120.0) is False
    run: CommandRun = ctx.run(COMMAND, reuse=True)
    assert run.source == "elsewhere" and run.outside_result == "unavailable" and not run.turn_spent
    assert repo.machine_runs() == 1

