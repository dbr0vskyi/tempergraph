"""Task i197a: the outcome check marks a fact no step can change as environmental, so the gate pauses instead of
sending the run back (OGT-B13 to OGT-B17, SBS-B1, SBS-B4). The file builds its own scratch repository."""

from __future__ import annotations

import dataclasses
import importlib
import json
import subprocess
import time
from pathlib import Path
from typing import Any

from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts, git_facts
from tempergraph.run.commands import CommandRun

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
checks = importlib.import_module("tgwf_temperspec.checks")
verification = importlib.import_module("tgwf_temperspec.verification")
DONE = ROOT / "evals" / "checks" / "code" / "must-pass" / "1-done"
OWNER = {key: unit for unit in SPEC.order for key in (SPEC.units[unit].step.produces if SPEC.units[unit].step else {})}
SPEC_PATH = "docs/specs/pause.spec.md"
ABSENT = "git show HEAD:absent.txt"  # exits 128 at the gate and at the base alike
GONE = "git show HEAD:gone.txt"  # exits 0 at the base, 128 at the gate
PYTEST = "pytest tests/test_config.py"
FIX = "bring the head of the base branch into the run's branch, then answer retry"
SPEC_V1 = ("# Pause\n\n## Purpose\n\nA scratch spec.\n\n## Behaviours\n\n### PSE-B1 A thing\n\n"
           "WHEN a thing happens THE service SHALL answer.\n\n- GIVEN a state WHEN an event THEN a result\n\n"
           "## Acceptance criteria\n\n- PSE-AC1 (PSE-B1): A request is answered\n")
SPEC_RUN = SPEC_V1.replace("A request is answered", "A request is answered with a body")
SPEC_MAIN = SPEC_V1.replace("A request is answered", "A request is answered at once")


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=cwd,
                          capture_output=True, text=True, check=True).stdout.strip()


def _repo(root: Path, command: str, *, moved: bool, traced: bool = True,
          spec_run: str = SPEC_RUN) -> tuple[Path, str, str]:
    """`main` holds a spec and a file `gone.txt`; the run's branch edits the spec, deletes the file and holds the
    finished plan of the `1-done` fixture with `command` as its verification command. With `moved`, `main` then
    changes the same spec. Returns the root, the run's base commit and the base branch's head."""
    root.mkdir(parents=True)
    _git(root, "init", "-q", "-b", "main")
    (root / SPEC_PATH).parent.mkdir(parents=True)
    (root / SPEC_PATH).write_text(SPEC_V1)
    (root / "gone.txt").write_text("held by the base commit\n")
    (root / "tempergraph.commands.json").write_text(json.dumps({"schema_version": 1, "commands": ["pytest"]}))
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "base")
    base = _git(root, "rev-parse", "HEAD")
    _git(root, "checkout", "-q", "-b", "run")
    for f in sorted(p for p in DONE.rglob("*") if p.is_file()):
        target = root / f.relative_to(DONE)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(f.read_text().replace("`git --version`", f"`{command}`"))
    if traced:
        with (root / "tests" / "test_config.py").open("a") as out:
            out.write("\n# PSE-AC1\n")
    (root / SPEC_PATH).write_text(spec_run)
    _git(root, "rm", "-q", "gone.txt")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "the run")
    head = base
    if moved:
        _git(root, "checkout", "-q", "main")
        (root / SPEC_PATH).write_text(SPEC_MAIN)
        _git(root, "commit", "-q", "-am", "main moves")
        head = _git(root, "rev-parse", "HEAD")
        _git(root, "checkout", "-q", "run")
    return root, base, head


class _Ctx(CheckContext):
    """A check context that records `(command, at_base)` and answers a scripted command with a scripted run."""

    calls: list[tuple[str, bool]]
    script: dict[tuple[str, bool], CommandRun]

    def run(self, cmd: str, **kw: Any) -> Any:  # type: ignore[override]
        at_base = bool(kw.get("at_base"))
        self.calls.append((cmd, at_base))
        got = self.script.get((cmd, at_base))
        if got is None:
            return super().run(cmd, **kw)
        self.runs.append(got)
        return got


def _ctx(root: Path, base: str | None, head: str, *, script: dict[tuple[str, bool], CommandRun] | None = None,
         store: Path | None = None) -> _Ctx:
    artifacts: dict[str, dict[str, str]] = {}
    for f in sorted(p for p in DONE.rglob("*") if p.is_file()):
        if f.stem in OWNER:
            artifacts.setdefault(OWNER[f.stem], {})[f.stem] = f.relative_to(DONE).as_posix()
    facts = dataclasses.replace(git_facts(root, base) or GitFacts(), base_head=head) if base else GitFacts()
    ctx = _Ctx(unit="outcome", workdir=root, request={}, artifacts=artifacts, git=facts, allow=SPEC.allow_commands,
               values={"triage": {"route": "plan"}}, out_dir=root.parent / f"{root.name}.out",
               deadline_at=time.monotonic() + 120, reuse_store=store)
    ctx.settings = {"deliverables": [], "outcome_check": SPEC.outcome.check.ref}  # type: ignore[union-attr]
    ctx.calls, ctx.script = [], script or {}
    return ctx


def _run(cmd: str, exit_code: int | None, *, at_base: bool, tail: str = "", **kw: Any) -> CommandRun:
    ok = exit_code is not None and not kw
    return CommandRun(argv=tuple(cmd.split()), exit_code=exit_code, finished=ok, at_base=at_base, duration_s=0.1,
                      tail=tail, **kw)


def _failing(res: Any) -> list[str]:
    return [str(f.criterion) for f in res.findings if f.status == "fail"]


def _finding(res: Any, criterion: str) -> Any:
    return next(f for f in res.findings if f.criterion == criterion)


def _lead(res: Any) -> str:
    return str(res.evidence.splitlines()[0])


# -- a stale spec pauses (OGT-AC23, SBS-AC6, AC 1) ------------------------------------------------------------


def test_a_stale_spec_marks_the_result_environmental(tmp_path: Path) -> None:  # OGT-AC23, SBS-AC6, AC 1
    root, base, head = _repo(tmp_path / "repo", "git --version", moved=True)
    res = checks.outcome_check(_ctx(root, base, head))
    assert res.result == "FAIL" and res.environmental, res.evidence
    assert _failing(res) == ["ts-spec-fresh"]
    found = _finding(res, "ts-spec-fresh")
    assert isinstance(found, checks._Environmental) and found.place == SPEC_PATH
    assert SPEC_PATH in found.message and base[:10] in found.message and head[:10] in found.message
    assert FIX in found.fix
    assert "ts-spec-fresh" in res.evidence[:200] and SPEC_PATH in res.evidence[:200]
    lines = res.evidence.splitlines()
    action = next(i for i, ln in enumerate(lines) if FIX in ln)
    push = next(i for i, ln in enumerate(lines) if "branch is" in ln and "pushed" in ln)
    assert action < push


def test_the_result_passes_the_guard_after_the_head_is_merged(tmp_path: Path) -> None:  # OGT-AC23, SBS-AC6, AC 1
    root, base, head = _repo(tmp_path / "repo", "git --version", moved=True)
    _git(root, "merge", "-q", "-s", "ours", "-m", "merge main", "main")
    res = checks.outcome_check(_ctx(root, base, head))
    assert _finding(res, "ts-spec-fresh").status == "pass"
    assert not res.environmental and res.result == "PASS", res.evidence


# -- a verification command compared with the base (OGT-AC24, OGT-AC28, OGT-AC29, OGT-AC30) ------------------


def test_a_command_that_fails_the_same_at_the_base_pauses(tmp_path: Path) -> None:  # OGT-AC24, OGT-AC29, AC 2
    root, base, head = _repo(tmp_path / "repo", ABSENT, moved=False)
    ctx = _ctx(root, base, head)
    res = checks.outcome_check(ctx)
    assert res.result == "FAIL" and res.environmental and _failing(res) == ["ts-verify"]
    assert _lead(res).startswith(f"ts-verify: `{ABSENT}` exit 128 at the gate, 128 at the base: environmental")
    first = res.evidence[:200]
    assert ABSENT in first and "128 at the gate" in first and "environmental" in first
    assert (ABSENT, True) in ctx.calls


def test_a_command_the_change_caused_goes_back(tmp_path: Path) -> None:  # OGT-AC28, AC 4
    root, base, head = _repo(tmp_path / "repo", GONE, moved=False)
    res = checks.outcome_check(_ctx(root, base, head))
    assert res.result == "FAIL" and not res.environmental
    found = _finding(res, "ts-verify")
    assert found.status == "fail" and not isinstance(found, checks._Environmental) and found.fix
    assert f"`{GONE}` exit 128 at the gate, 0 at the base: caused by the change" in found.message
    assert "To clear" not in res.evidence


def test_the_four_cases_and_the_not_compared_cases(tmp_path: Path) -> None:  # OGT-AC29, AC 2
    root, base, head = _repo(tmp_path / "repo", PYTEST, moved=False)
    fails = _run(PYTEST, 1, at_base=False, tail="boom")

    def gate(here: CommandRun, there: CommandRun | None, with_base: bool = True) -> Any:
        script = {(PYTEST, False): here}
        if there is not None:
            script[(PYTEST, True)] = there
        return checks.outcome_check(_ctx(root, base if with_base else None, head, script=script))

    named = gate(_run(PYTEST, 1, at_base=False, tail="FAILED tests/test_config.py::test_a"),
                 _run(PYTEST, 2, at_base=True, tail="usage"))
    assert not named.environmental and "names the changed file tests/test_config.py" in \
        _finding(named, "ts-verify").message
    unnamed = gate(_run(PYTEST, 1, at_base=False, tail="No module named 'x'"), _run(PYTEST, 2, at_base=True))
    assert unnamed.environmental and "its output names no file the run changed" in _lead(unnamed)
    cases = {
        "no base commit": (fails, None, False, "the run has no base commit"),
        "could not start": (fails, _run(PYTEST, None, at_base=True, not_started=True), True,
                            "could not start at the base commit"),
        "did not finish": (fails, _run(PYTEST, -9, at_base=True, timed_out=True), True,
                           "did not finish at the base commit"),
    }
    for name, (here, there, with_base, reason) in cases.items():
        res = gate(here, there, with_base)
        found = _finding(res, "ts-verify")
        assert res.result == "FAIL" and not res.environmental, name
        assert "not compared" in found.message and reason in found.message, (name, found.message)


def test_a_passing_command_is_never_run_at_the_base(tmp_path: Path) -> None:  # OGT-AC30, AC 3
    root, base, head = _repo(tmp_path / "repo", "git --version", moved=False)
    ctx = _ctx(root, base, head)
    res = checks.outcome_check(ctx)
    assert _finding(res, "ts-verify").status == "pass" and ("git --version", False) in ctx.calls
    assert not [c for c in ctx.calls if c[1]] and not any(r.at_base for r in ctx.runs)


def test_a_failing_command_is_started_at_the_base_once_per_visit(tmp_path: Path) -> None:  # OGT-AC30, AC 3
    root, base, head = _repo(tmp_path / "repo", ABSENT, moved=False)
    store = tmp_path / "store" / "command_runs.jsonl"
    answers = []
    for attempt in (1, 2):
        ctx = _ctx(root, base, head, store=store)
        ctx.attempt = attempt
        assert checks.outcome_check(ctx).environmental
        answers.append([(r.at_base, r.reused) for r in ctx.runs if r.argv == tuple(ABSENT.split())])
    assert answers == [[(False, False), (True, False)], [(False, True), (True, True)]]
    later = _ctx(root, base, head, store=store)
    later.visit = 2
    checks.outcome_check(later)
    # CHK-B20: the base key holds no visit, so the next visit's base run is answered from the store too
    assert [(r.at_base, r.reused) for r in later.runs if r.argv == tuple(ABSENT.split())][1] == (True, True)


# -- a fact no step can change beside a failure a step could repair (OGT-AC25, OGT-AC27, AC 5) ----------------


def test_a_stale_spec_beside_a_failing_trace_leads_the_evidence(tmp_path: Path) -> None:  # OGT-AC25, AC 5
    root, base, head = _repo(tmp_path / "repo", "git --version", moved=True, traced=False)
    res = checks.outcome_check(_ctx(root, base, head))
    assert res.result == "FAIL" and res.environmental
    assert {"ts-spec-fresh", "ts-traced"} <= set(_failing(res))
    assert _lead(res).startswith("ts-spec-fresh:")
    assert res.evidence.index("ts-spec-fresh") < res.evidence.index("ts-traced")


def _starts(ctx: _Ctx, cmd: str) -> int:
    return sum(1 for c, _ in ctx.calls if c == cmd)


def test_a_failing_criterion_that_needs_no_command_keeps_every_command_from_starting(tmp_path: Path) -> None:
    # OGT-AC27, VCG-AC9, VCG-AC10, VCG-AC11, AC 7: one fixture each for ts-traced, ts-spec-fresh, ts-committed,
    # ts-spec-form, ts-spec-cap and ts-spec-links
    cases: dict[str, dict[str, Any]] = {
        "ts-traced": dict(moved=False, traced=False, clean=True),
        "ts-spec-fresh": dict(moved=True, traced=True, clean=True),
        "ts-committed": dict(moved=False, traced=True, clean=False),
        "ts-spec-form": dict(moved=False, traced=True, clean=True,
                             spec=SPEC_RUN.replace("- GIVEN a state WHEN an event THEN a result\n\n", "")),
        "ts-spec-cap": dict(moved=False, traced=True, clean=True,
                            spec=SPEC_RUN.replace("A scratch spec.\n", "A scratch spec.\n" + "more\n" * 410)),
        "ts-spec-links": dict(moved=False, traced=True, clean=True,
                              spec=SPEC_RUN.replace("SHALL answer.", "SHALL answer as ZZZ-B9 does.")),
    }
    for criterion, case in cases.items():
        root, base, head = _repo(tmp_path / criterion, ABSENT, moved=bool(case["moved"]), traced=bool(case["traced"]),
                                 spec_run=case.get("spec", SPEC_RUN))
        ctx = _ctx(root, base, head)
        if not case["clean"]:
            ctx.git = dataclasses.replace(ctx.git, clean=False)
        res = checks.outcome_check(ctx)
        assert res.result == "FAIL", criterion
        assert criterion in _failing(res) and "ts-verify" not in _failing(res), (criterion, res.evidence)
        assert _starts(ctx, ABSENT) == 0 and not [c for c in ctx.calls if c[1]], criterion
        assert f"`{ABSENT}`: not run" in res.evidence and criterion in res.evidence
        assert "needs no verification command" in res.evidence
        assert _finding(res, "ts-verify").status == "maybe"
        assert _finding(res, "ts-collateral").status != "fail"


def test_a_failing_trace_beside_a_list_one_command_short_starts_no_command(tmp_path: Path) -> None:
    # OGT-AC27, VCG-AC9: the differing list is a fact no step can change and stays first; no command starts
    root, base, head = _repo(tmp_path / "repo", "git --version", moved=False, traced=False)
    ctx = _ctx(root, base, head)
    ctx.facts = {"code": verification.list_facts(["git --version", "git --help"])}
    res = checks.outcome_check(ctx)
    assert res.result == "FAIL" and res.environmental
    assert {"ts-traced", "ts-verify"} <= set(_failing(res))
    assert _starts(ctx, "git --version") == 0 and not [c for c in ctx.calls if c[1]]
    assert "`git --version`: not run" not in res.evidence and "needs no verification command" not in res.evidence


def test_a_stale_spec_beside_a_failure_the_change_would_cause_starts_no_command(tmp_path: Path) -> None:
    # OGT-AC27: the failing command is never started, so only the stale spec fails and ts-verify says maybe
    root, base, head = _repo(tmp_path / "repo", GONE, moved=True)
    ctx = _ctx(root, base, head)
    res = checks.outcome_check(ctx)
    assert res.environmental and _failing(res) == ["ts-spec-fresh"]
    assert _starts(ctx, GONE) == 0 and _finding(res, "ts-verify").status == "maybe"


def test_each_fact_alone_is_the_one_failing_criterion(tmp_path: Path) -> None:  # OGT-AC27, AC 5
    root, base, head = _repo(tmp_path / "one", "git --version", moved=True)
    assert _failing(checks.outcome_check(_ctx(root, base, head))) == ["ts-spec-fresh"]
    root, base, head = _repo(tmp_path / "two", ABSENT, moved=False)
    assert _failing(checks.outcome_check(_ctx(root, base, head))) == ["ts-verify"]


def test_with_every_criterion_passing_the_commands_start_as_before(tmp_path: Path) -> None:  # VCG-AC8
    root, base, head = _repo(tmp_path / "repo", "git --version", moved=False)
    ctx = _ctx(root, base, head)
    res = checks.outcome_check(ctx)
    assert _starts(ctx, "git --version") == 1 and _finding(res, "ts-verify").status == "pass"
    assert "not run" not in res.evidence
    assert "verification-starts" in res.facts and "verification-seconds" in res.facts
    # the same tree and store again: the answer is reused, so no command starts a second time
    store = tmp_path / "store" / "command_runs.jsonl"
    again = _ctx(root, base, head, store=store)
    first_res = checks.outcome_check(again)
    second = _ctx(root, base, head, store=store)
    second_res = checks.outcome_check(second)
    reruns = [r for r in second.runs if r.argv == ("git", "--version") and not r.at_base]
    assert reruns and all(r.reused for r in reruns)
    assert int(second_res.facts["verification-starts"]) <= int(first_res.facts["verification-starts"])
    # a failing command beside passing criteria is still started and fails ts-verify
    root2, base2, head2 = _repo(tmp_path / "fails", ABSENT, moved=False)
    ctx2 = _ctx(root2, base2, head2)
    assert _failing(checks.outcome_check(ctx2)) == ["ts-verify"] and (ABSENT, False) in ctx2.calls
    # a ts-collateral warning alone keeps the commands: an edit with no change to a behaviour or a criterion
    root, base, head = _repo(tmp_path / "warn", "git --version", moved=False,
                             spec_run=SPEC_V1.replace("A scratch spec.", "A scratch spec, reworded."))
    ctx = _ctx(root, base, head)
    res = checks.outcome_check(ctx)
    assert _finding(res, "ts-collateral").status == "maybe" and "ts-collateral" not in _failing(res)
    assert _starts(ctx, "git --version") == 1 and "not run" not in res.evidence


def test_a_failing_trace_alone_is_not_marked(tmp_path: Path) -> None:  # OGT-AC25, AC 5
    root, base, head = _repo(tmp_path / "repo", "git --version", moved=False, traced=False)
    res = checks.outcome_check(_ctx(root, base, head))
    assert res.result == "FAIL" and _failing(res) == ["ts-traced"] and not res.environmental


# -- the criteria file says the same as the specs (OGT-AC23, AC 7, AC 8) -------------------------------------


def test_outcome_json_states_ts_traced_and_the_own_base() -> None:  # AC 12, SBS-B5, SBS-B6, SBS-B7
    doc = json.loads((ROOT / "outcome.json").read_text(encoding="utf-8"))
    rows = {c["id"]: c for c in doc["final"]}
    overview = (ROOT / "docs" / "specs" / "overview.spec.md").read_text(encoding="utf-8")
    assert f"- [ ] ts-traced {rows['ts-traced']['text']}" in overview
    assert "existing gap" in rows["ts-traced"]["text"]
    gates = {c["id"]: c for gate in doc.values() if isinstance(gate, (dict, list)) for c in _criteria(gate)}
    for cid in ("ts-traced", "ts-collateral", "ts-code-lane", "ts-code-changed", "ts-phs-changed"):
        assert "own base" in gates[cid]["check_method"], cid
    assert any("own base" in e.get("note", "") for e in doc["revisions"])  # the revision that made the change, not the newest
    assert any("own base" in a for a in doc["assumptions"])


def _criteria(node: object) -> list[dict]:
    found: list[dict] = []
    if isinstance(node, dict):
        if "id" in node and "check_method" in node:
            found.append(node)
        for value in node.values():
            found.extend(_criteria(value))
    elif isinstance(node, list):
        for value in node:
            found.extend(_criteria(value))
    return found


def test_outcome_json_words_the_pause_and_carries_revision_29() -> None:  # OGT-AC23, AC 7, AC 8
    doc = json.loads((ROOT / "outcome.json").read_text(encoding="utf-8"))
    rows = {c["id"]: c for c in doc["final"]}
    overview = (ROOT / "docs" / "specs" / "overview.spec.md").read_text(encoding="utf-8")
    fresh, verify = rows["ts-spec-fresh"], rows["ts-verify"]
    for row in (fresh, verify):
        assert f"- [ ] {row['id']} {row['text']}" in overview
    method = fresh["check_method"]
    assert "pause" in method and "base commit" in method and "head" in method and "retry" in method
    method = verify["check_method"]
    assert "base commit" in method and "code gate" in method and "environmental" in method and "pause" in method
    text = " ".join(doc["assumptions"])
    assert "a person starts the task again" not in text
    assert "outcome gate pauses" in text and "ts-spec-fresh" in text and "retry" in text
    assert doc["revision"] == doc["revisions"][-1]["revision"] >= 29
    last = next(e for e in doc["revisions"] if e["revision"] == 29)
    assert last["origin"] == "authored" and "issue 197" in last["note"]
    assert "outcome-gate" in last["note"] and "side-by-side-runs" in last["note"]
    for name in ("outcome-gate", "side-by-side-runs"):
        path = ROOT / "docs" / "specs" / f"{name}.spec.md"
        raw = path.read_bytes()
        assert len(raw.decode("utf-8").splitlines()) <= 400 and len(raw) <= 30720, name
