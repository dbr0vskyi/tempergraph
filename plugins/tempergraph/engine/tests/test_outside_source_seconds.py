"""The seconds an outside source is given: its usual time or its bound, and a call the limit leaves no room for
(OSS-B1, OSS-B2, OCR-B7; OSS-AC1 to OSS-AC3). A stand-in source, no model."""

from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any

from tempergraph import git as gitmod
from tempergraph.run import checks as checkmod
from tempergraph.run import outside
from tempergraph.run import outside_layout as layout
from tempergraph.run.commands import OutsideSource, ResolvedCommand, resolve_command

from . import test_outside_calls as shared
from .test_outside_calls import COMMAND, Repo

repo = shared.repo  # the fixture, shared by name

ARGV = ["python3", "cmd.py"]
SPEC = Path(__file__).resolve().parents[2] / "docs" / "specs" / "outside-source-seconds.spec.md"


def _row(root: Path, thread: str, *, argv: list[str] | None = None, cwd: str | None = None,
         source: str | None = None, reported: float | None = None, duration: float = 0.0,
         result: str = "answered") -> None:
    """One stored row of a thread of the workflow: a source's answer (`source`, `reported`) or the machine's run."""
    run: dict[str, Any] = {"argv": argv or ARGV, "cwd": cwd, "finished": True, "outcome": "finished",
                           "duration_s": reported if reported is not None else duration, "at_base": False}
    if source:
        run.update(source=source, outside_result=result, reported_s=reported)
    folder = root / thread
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / "command_runs.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"key": "k", "at_base": False, "run": run, "unit": "gate"}) + "\n")


def _starts(r: Repo) -> list[dict[str, str]]:
    if not r.log.exists():
        return []
    return [json.loads(ln) for ln in r.log.read_text(encoding="utf-8").splitlines() if ln]


def _call(r: Repo, root: Path, left: float = 1000.0) -> tuple[checkmod.CheckContext, Any, str | None, list[dict[str, Any]]]:
    """Ask COMMAND once with `left` seconds left, a fresh store; give back the run, the seconds the source was given
    (None when it did not start) and the records of the call."""
    r.store.unlink(missing_ok=True)
    before = len(_starts(r))
    got: list[dict[str, Any]] = []
    ctx = r.ctx(runs_root=root)
    ctx.outside_record = got.append
    ctx.deadline_at = time.monotonic() + left
    run = ctx.run(COMMAND, reuse=True)
    starts = _starts(r)
    given = starts[-1]["TEMPERGRAPH_OUTSIDE_SECONDS"] if len(starts) > before else None
    return ctx, run, given, got


def test_oss_ac1_the_usual_time_is_1_25_times_the_longest_answer_of_the_same_source_and_command(
        repo: Repo, tmp_path: Path) -> None:  # OSS-AC1 (OSS-B1), AC 1, AC 4
    repo.declare(bound_s=3000)
    root = tmp_path / "runs" / "wf"
    for thread, seconds in (("T-1", 400), ("T-1", 900), ("T-2", 650)):
        _row(root, thread, source="elsewhere", reported=seconds)
    assert _call(repo, root, 5000)[2] == "1125"
    other = tmp_path / "other" / "wf"  # the same answers, another argument list, folder and source name
    _row(other, "T-1", argv=["python3", "other.py"], source="elsewhere", reported=900)
    _row(other, "T-1", cwd="sub", source="elsewhere", reported=900)
    _row(other, "T-2", source="someone else", reported=900)
    assert _call(repo, other, 5000)[2] == "3000"
    zero = tmp_path / "zero" / "wf"
    _row(zero, "T-1", source="elsewhere", reported=0)
    assert _call(repo, zero, 5000)[2] == "3000"
    assert _call(repo, tmp_path / "none" / "wf", 5000)[2] == "3000"


def test_oss_ac2_the_seconds_given_are_the_usual_time_at_most_the_bound_whatever_the_recorded_duration(
        repo: Repo, tmp_path: Path) -> None:  # OSS-AC2 (OCR-B7, OSS-B2), OCR-AC5, AC 1, AC 2, AC 4
    repo.declare(bound_s=600)
    usual = tmp_path / "usual" / "wf"
    _row(usual, "T-1", source="elsewhere", reported=240)  # usual time 300 s, below the bound
    _row(usual, "T-1", duration=120)  # the machine's recorded duration: a need of 150 s
    ctx, _run, given, got = _call(repo, usual)
    assert given == "300" and got[0]["state"] == "asked" and got[0]["bound_s"] == 300
    _row(usual, "T-2", duration=400)  # a need of 500 s: the limit still leaves room for 300 s
    assert _call(repo, usual)[2] == "300"
    above = tmp_path / "above" / "wf"
    _row(above, "T-1", source="elsewhere", reported=900)  # 1,125 s, above the bound of 600 s
    _row(above, "T-1", duration=300)  # a need of 375 s: 625 s of room hold the bound
    assert _call(repo, above)[2] == "600"
    unknown = tmp_path / "unknown" / "wf"
    _row(unknown, "T-1", duration=300)  # a need of 375 s; 625 s left hold the 600 s of the bound
    assert _call(repo, unknown)[2] == "600"


def test_oss_ac3_a_call_the_limit_leaves_no_room_for_is_not_asked_and_spends_nothing(
        repo: Repo, tmp_path: Path) -> None:  # OSS-AC3 (OSS-B2, OCR-B16, OCR-B17), AC 1, AC 4
    repo.declare(bound_s=600)
    cases = (("usual", 240, 640), ("none", None, 400))  # need 800 s and 500 s of 1,000 s left
    for name, reported, recorded in cases:
        root = tmp_path / name / "wf"
        if reported is not None:
            _row(root, "T-1", source="elsewhere", reported=reported)
        _row(root, "T-1", duration=recorded)
        before = repo.machine_runs()
        ctx, run, given, got = _call(repo, root)
        assert given is None, name
        assert repo.machine_runs() == before + 1, name  # the command runs on the machine at once
        assert got == [], name  # no `asked` record: no outside time was spent
        assert (run.source, run.outside_result, run.outside_reason) == ("elsewhere", "not asked", "no room"), name
        assert [x["run"].get("outside_reason") for x in repo.rows()][-1] == "no room", name
        entry = checkmod.command_entries([x.to_json() for x in ctx.runs])[0][0]
        assert (entry["outside_result"], entry["outside_reason"]) == ("not asked", "no room"), name
        assert "commit_asked" not in entry, name
        assert not list((repo.tmp / "outside").rglob("*")), name  # no base layout was made
    fits = tmp_path / "fits" / "wf"
    _row(fits, "T-1", duration=300)
    assert _call(repo, fits)[2] == "600"


def test_oss_ac3_a_call_whose_room_equals_the_seconds_given_starts_and_one_second_less_does_not(repo: Repo) -> None:
    # OSS-AC3 (OSS-B2), AC 1, AC 4
    src = OutsideSource(prefix=COMMAND, command="python3 fake.py", name="elsewhere", bound_s=600)
    cmd = ResolvedCommand(argv=("python3", "cmd.py"), prefix=COMMAND)
    laid: list[float] = []

    def lay(seconds: float) -> Path | None:
        laid.append(seconds)
        return layout.lay_out(layout.run_folder(repo.tmp / "state", "wf", "T-1"), repo.root,
                              gitmod.git(["rev-parse", "HEAD"], repo.root).strip(), timeout_s=seconds)

    def ask(recorded: float) -> outside.Asked:
        return outside.ask(src, cmd, repo.root, left_s=1005.0, min_start_s=1.0, recorded_s=recorded, usual_s=300.0,
                           out_dir=repo.tmp / "out", number=1, lay_out=lay,
                           resolve=lambda t: resolve_command(["python3 fake.py"], t, repo.root))

    (repo.tmp / "out").mkdir()
    refused = ask(570)  # 1,005 - 712.5 is below 300
    assert (refused.word, refused.reason) == ("not asked", "no room") and laid == [] and repo.starts() == 0
    started = ask(560)  # 1,005 - 700 is 305: the few seconds the layout takes still leave 300
    assert started.word != "not asked" and repo.starts() == 1
    assert _starts(repo)[0]["TEMPERGRAPH_OUTSIDE_SECONDS"] == "300" and len(laid) == 1


def test_the_spec_is_sound_in_form() -> None:  # AC 5: ids, criteria and size of the spec
    text = SPEC.read_text(encoding="utf-8")
    assert len(text.encode("utf-8")) < 30_720
    behaviours = re.findall(r"^### ([A-Z0-9]+-B\d+) ", text, flags=re.M)
    criteria = re.findall(r"^- ([A-Z0-9]+-AC\d+) \(([^)]*)\):", text, flags=re.M)
    assert behaviours and criteria
    named = {b.strip() for _id, refs in criteria for b in refs.split(",")}
    assert all(b in named for b in behaviours)
    assert all(i.startswith("OSS-AC") for i, _ in criteria)
    assert all(b.startswith(("OSS-B", "OCR-B")) for b in behaviours)
    assert [b for b in behaviours if b.startswith("OSS-B")] == [f"OSS-B{n}" for n in range(1, 5)]
