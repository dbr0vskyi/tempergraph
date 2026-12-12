"""A gate's normalising step: the declaration (NRM-B15, NRM-AC12, CON-B17, CON-AC11)."""

from __future__ import annotations

import dataclasses
import json
import os
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import (
    CheckResult,
    Gate,
    Judge,
    Map,
    Normalise,
    Parallel,
    Routing,
    Script,
    Step,
    Workflow,
)
from tempergraph.constants import ExitCode
from tempergraph.contracts import CheckFinding, GateSpec, NormaliseKind, SessionResult, Usage, WorkflowSpec
from tempergraph.executors.capabilities import CLAUDE
from tempergraph.executors.standins import answer, standin
from tempergraph.model.validate import errors, validate
from tempergraph.package.inventory import canonical
from tempergraph.run import check_worker, repairs

from .fixtures.workflows import crit, draft_check, named
from .test_map_concurrent import ByItem
from .test_map_concurrent import go as map_go
from .test_map_concurrent import recs as map_recs
from .test_run import go, judge, records
from .test_writer_branches import git

CAPS = {"claude": CLAUDE}


def tidy(text: str) -> str:
    return text.rstrip() + "\n"


def read_json(text: str) -> Any:
    return json.loads(text)


def _workflow(gate: GateSpec, produces: dict[str, Any] | None = None, after: list[Any] | None = None) -> WorkflowSpec:
    step = Step(prompt="Draft {request}", tools=["read", "write"], gate=gate,
                produces={"doc": "file"} if produces is None else produces, after=after or [])
    return named(Workflow(order=["draft"], units={"draft": step}, issue_repository="acme/x",
                          routing=Routing(description="Draft a doc")))


def _codes(spec: WorkflowSpec) -> set[str]:
    return {f.code for f in errors(validate(spec, CAPS)) if f.code.startswith("normalise-")}


def _kind(name: str = "trim", artifact: str = "doc", **over: Any) -> Any:
    fields: dict[str, Any] = {"name": name, "artifact": artifact, "repair": tidy, "extract": read_json}
    fields.update(over)
    return Normalise(**fields)


def test_nrm_ac12_a_gate_declares_kinds_through_the_builders() -> None:
    # NRM-AC12
    g = Gate(check=draft_check, normalise=[_kind("a"), _kind("b")])
    assert [k.name for k in g.normalise] == ["a", "b"]
    assert isinstance(g.normalise[0], NormaliseKind)
    assert g.normalise[0].repair is not None and g.normalise[0].repair.ref.endswith(":tidy")
    assert g.normalise[0].extract is not None and g.normalise[0].extract.ref.endswith(":read_json")
    assert Gate(check=draft_check).normalise == ()


def test_nrm_ac12_a_valid_declaration_validates_and_the_digest_computes() -> None:
    # NRM-AC12
    spec = _workflow(Gate(check=draft_check, judge=Judge(stance="V."), criteria=[crit("c-file")],
                          normalise=[_kind("a"), _kind("b-2")]))
    assert _codes(spec) == set()
    assert errors(validate(spec, CAPS)) == []
    doc = canonical(spec)
    assert doc["units"]["draft"]["gate"]["normalise"][0]["name"] == "a"
    json.dumps(doc)


def test_nrm_ac12_an_artifact_an_after_script_produces_validates() -> None:
    # NRM-AC12
    after = [Script(run=["true"], produces={"extra": "file"})]
    spec = _workflow(Gate(check=draft_check, normalise=[_kind(artifact="extra")]), after=after)
    assert _codes(spec) == set()


def test_nrm_ac12_normalise_without_a_check_is_refused() -> None:
    # NRM-AC12
    assert "normalise-without-check" in _codes(_workflow(Gate(normalise=[_kind()])))


@pytest.mark.parametrize("bad", ["Trim", "has space", "", "-x"])
def test_nrm_ac12_a_name_that_is_no_slug_is_refused(bad: str) -> None:
    # NRM-AC12
    assert "normalise-name-invalid" in _codes(_workflow(Gate(check=draft_check, normalise=[_kind(bad)])))


def test_nrm_ac12_a_repeated_name_is_refused() -> None:
    # NRM-AC12
    codes = _codes(_workflow(Gate(check=draft_check, normalise=[_kind("a"), _kind("a")])))
    assert "normalise-name-repeated" in codes


def test_nrm_ac12_a_kind_with_no_repair_or_no_extract_is_refused() -> None:
    # NRM-AC12
    no_repair = NormaliseKind(name="a", artifact="doc", repair=None, extract=Normalise(
        name="x", artifact="doc", repair=tidy, extract=read_json).extract)
    no_extract = NormaliseKind(name="b", artifact="doc", repair=no_repair.extract, extract=None)
    assert "normalise-repair-missing" in _codes(_workflow(Gate(check=draft_check, normalise=(no_repair,))))
    assert "normalise-extract-missing" in _codes(_workflow(Gate(check=draft_check, normalise=(no_extract,))))


def test_nrm_ac12_an_artifact_that_is_not_a_produced_file_is_refused() -> None:
    # NRM-AC12
    value = _workflow(Gate(check=draft_check, normalise=[_kind(artifact="note")]), produces={"note": "value"})
    assert "normalise-artifact-not-file" in _codes(value)
    unknown = _workflow(Gate(check=draft_check, normalise=[_kind(artifact="nothing")]))
    assert "normalise-artifact-not-file" in _codes(unknown)


# ---- the step module (NRM-AC3, NRM-AC4, NRM-AC5, NRM-AC7, NRM-AC13) ----

PLANTED = "xyzzyplanted"


def strip_ends(text: str) -> str:
    return "\n".join(line.rstrip() for line in text.split("\n"))


def strip_and_drop(text: str) -> str:
    lines = [line.rstrip() for line in text.split("\n")]
    del lines[1]
    return "\n".join(lines)


def unreadable(text: str) -> str:
    return "not json {" + text


def lines_of(text: str) -> Any:
    return [line.rstrip() for line in text.split("\n")]


def strict_json(text: str) -> Any:
    return json.loads(text)


def pad_json(text: str) -> str:
    return text + " "


def append_line(text: str) -> str:
    return text + "more\n"


def ignore(text: str) -> Any:
    return 1


def boom(text: str) -> str:
    raise ValueError(PLANTED)


def no_text(text: str) -> Any:
    return None


def remove_second(text: str) -> str:
    return "\n".join(line for line in text.split("\n") if line != "b")


def hang(text: str) -> str:
    time.sleep(600)
    return text


def never_reads(text: str) -> Any:
    raise RuntimeError(PLANTED)


def _k(name: str, repair: Any, extract: Any, artifact: str = "doc") -> NormaliseKind:
    return Normalise(name=name, artifact=artifact, repair=repair, extract=extract)


def _file(tmp_path: Path, text: str, name: str = "doc.md") -> Path:
    p = tmp_path / name
    p.write_bytes(text.encode())
    return p


def _step(tmp_path: Path, kinds: list[NormaliseKind], path: Path | str) -> repairs.StepResult:
    return repairs.run_step(kinds, {"doc": str(path)}, tmp_path, 60, None)


def _none(got: repairs.StepResult) -> bool:
    return got.artifacts.get("doc") is None or got.artifacts["doc"].outcomes == []


def test_nrm_ac7_a_repair_that_keeps_the_extract_is_applied_with_place_and_count(tmp_path: Path) -> None:
    # NRM-AC7
    p = _file(tmp_path, "a\nb\nc\nd  \ne  \nf\n")
    got = _step(tmp_path, [_k("trim", strip_ends, lines_of)], p)
    assert p.read_text() == "a\nb\nc\nd\ne\nf\n"
    one = got.artifacts["doc"]
    assert one.text == "a\nb\nc\nd\ne\nf\n"
    [o] = one.outcomes
    assert (o.kind, o.outcome, o.reason, o.error, o.place, o.count) == ("trim", "repaired", None, None, 4, 2)
    assert not got.timed_out


def test_nrm_ac7_a_removed_line_gives_place_2_and_count_1(tmp_path: Path) -> None:
    # NRM-AC7
    p = _file(tmp_path, "a\nb\nc\n")
    got = _step(tmp_path, [_k("drop", remove_second, ignore)], p)
    assert p.read_text() == "a\nc\n"
    [o] = got.artifacts["doc"].outcomes
    assert (o.outcome, o.place, o.count) == ("repaired", 2, 1)


def test_nrm_ac3_a_repair_that_also_deletes_a_line_is_refused_as_meaning(tmp_path: Path) -> None:
    # NRM-AC3
    text = "a  \nb\nc\n"
    p = _file(tmp_path, text)
    got = _step(tmp_path, [_k("trim", strip_and_drop, lines_of)], p)
    assert p.read_text() == text
    [o] = got.artifacts["doc"].outcomes
    assert (o.outcome, o.reason, o.error) == ("refused", "meaning", None)
    assert got.artifacts["doc"].text is None


def test_nrm_ac3_text_the_extract_cannot_read_is_refused_as_meaning(tmp_path: Path) -> None:
    # NRM-AC3
    text = '{"a": 1}\n'
    p = _file(tmp_path, text)
    got = _step(tmp_path, [_k("bad", unreadable, strict_json)], p)
    assert p.read_text() == text
    [o] = got.artifacts["doc"].outcomes
    assert (o.outcome, o.reason) == ("refused", "meaning")


def test_nrm_ac3_a_refused_first_kind_leaves_the_second_the_text_before_it(tmp_path: Path) -> None:
    # NRM-AC3
    p = _file(tmp_path, "a  \nb\nc\n")
    got = _step(tmp_path, [_k("first", strip_and_drop, lines_of), _k("second", strip_ends, lines_of)], p)
    assert p.read_text() == "a\nb\nc\n"
    assert [(o.kind, o.outcome) for o in got.artifacts["doc"].outcomes] == [("first", "refused"), ("second", "repaired")]


def test_nrm_ac3_a_file_the_extract_cannot_read_gets_no_change_and_no_outcome(tmp_path: Path) -> None:
    # NRM-AC3
    text = "not json  \n"
    p = _file(tmp_path, text)
    got = _step(tmp_path, [_k("trim", pad_json, strict_json)], p)
    assert p.read_text() == text
    assert _none(got)


def test_nrm_ac3_a_file_that_is_no_utf8_text_gets_no_change_and_no_outcome(tmp_path: Path) -> None:
    # NRM-AC3
    p = tmp_path / "doc.md"
    p.write_bytes(b"\xff\xfe a  \n")
    got = _step(tmp_path, [_k("trim", strip_ends, lines_of)], p)
    assert p.read_bytes() == b"\xff\xfe a  \n"
    assert _none(got)


def test_nrm_ac3_an_artifact_leaving_the_workspace_gets_no_change_and_no_outcome(tmp_path: Path) -> None:
    # NRM-AC3
    ws = tmp_path / "ws"
    ws.mkdir()
    outside = _file(tmp_path, "a  \n", "outside.md")
    got = repairs.run_step([_k("trim", strip_ends, lines_of)], {"doc": str(outside)}, ws, 60, None)
    assert outside.read_text() == "a  \n"
    assert _none(got)
    dots = repairs.run_step([_k("trim", strip_ends, lines_of)], {"doc": "../outside.md"}, ws, 60, None)
    assert outside.read_text() == "a  \n"
    assert _none(dots)


def test_nrm_ac4_a_repair_that_appends_each_time_is_unstable_and_writes_nothing(tmp_path: Path) -> None:
    # NRM-AC4
    p = _file(tmp_path, "a\n")
    got = _step(tmp_path, [_k("grow", append_line, ignore)], p)
    assert p.read_text() == "a\n"
    one = got.artifacts["doc"]
    assert [(o.kind, o.outcome, o.reason) for o in one.outcomes] == [("grow", "refused", "unstable")]
    assert one.text is None


def test_nrm_ac4_a_second_step_over_a_repaired_file_changes_nothing(tmp_path: Path) -> None:
    # NRM-AC4
    p = _file(tmp_path, "a  \nb\n")
    kinds = [_k("trim", strip_ends, lines_of)]
    _step(tmp_path, kinds, p)
    again = _step(tmp_path, kinds, p)
    assert p.read_text() == "a\nb\n"
    assert again.artifacts["doc"].outcomes == [] and again.artifacts["doc"].text is None


def test_nrm_ac5_a_raise_is_failed_with_the_type_only(tmp_path: Path) -> None:
    # NRM-AC5, NRM-AC7
    text = "a  \n"
    p = _file(tmp_path, text)
    got = _step(tmp_path, [_k("boom", boom, lines_of)], p)
    assert p.read_text() == text
    [o] = got.artifacts["doc"].outcomes
    assert (o.outcome, o.reason, o.error, o.place, o.count) == ("refused", "failed", "ValueError", None, 0)
    assert PLANTED not in json.dumps(got.to_json())


def test_nrm_ac5_a_repair_returning_no_text_is_failed(tmp_path: Path) -> None:
    # NRM-AC5
    text = "a  \n"
    p = _file(tmp_path, text)
    got = _step(tmp_path, [_k("none", no_text, lines_of)], p)
    assert p.read_text() == text
    [o] = got.artifacts["doc"].outcomes
    assert (o.outcome, o.reason, o.place, o.count) == ("refused", "failed", None, 0)


@pytest.mark.skipif(os.geteuid() == 0, reason="a read-only folder does not stop the superuser")
def test_nrm_ac5_a_write_that_fails_leaves_the_file_and_is_recorded_as_failed(tmp_path: Path) -> None:
    # NRM-AC5: a change is never left unrecorded; the file is as it was
    folder = tmp_path / "ro"
    folder.mkdir()
    p = _file(folder, "a  \n")
    folder.chmod(0o500)
    try:
        got = repairs.run_step([_k("trim", strip_ends, lines_of)], {"doc": str(p)}, tmp_path, 60, None)
    finally:
        folder.chmod(0o700)
    assert p.read_text() == "a  \n"
    assert not [f for f in folder.iterdir() if f.name.startswith(".repair-")]
    [o] = got.artifacts["doc"].outcomes
    assert (o.outcome, o.reason, o.error) == ("refused", "failed", "OSError")
    assert got.artifacts["doc"].text is None


def test_nrm_ac5_an_extract_that_raises_gives_no_record_and_no_message(tmp_path: Path) -> None:
    # NRM-AC5
    p = _file(tmp_path, "a  \n")
    got = _step(tmp_path, [_k("trim", strip_ends, never_reads)], p)
    assert p.read_text() == "a  \n"
    assert PLANTED not in json.dumps(got.to_json())
    assert _none(got)


def test_nrm_ac13_a_step_that_never_returns_is_ended_at_the_limit_plus_grace(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # NRM-AC13
    monkeypatch.setattr(check_worker, "WORKER_GRACE_S", 1)
    text = "a  \n"
    p = _file(tmp_path, text)
    t0 = time.monotonic()
    got = repairs.run_step([_k("hang", hang, lines_of)], {"doc": str(p)}, tmp_path, 1, None)
    assert got.timed_out
    assert time.monotonic() - t0 < 30
    assert p.read_text() == text
    assert got.artifacts == {}


# ---- the step in the run (NRM-AC1, NRM-AC2, NRM-AC6, NRM-AC7, NRM-AC8, NRM-AC13) ----

DRAFTED = answer("Wrote notes.md\nARTIFACT notes: notes.md", session_id="s-draft")


def notes_check(ctx: Any) -> CheckResult:
    """Reads the file as it stands when the check runs (the check runs in a worker process, so the text it saw
    goes out as its evidence); fails on the word BAD, which no kind repairs."""
    text = (Path(ctx.workdir) / "notes.md").read_text()
    held = {u: {k: Path(v).name if isinstance(v, str) else v for k, v in (a or {}).items()}
            for u, a in ctx.artifacts.items()}
    state = json.dumps({"artifacts": held, "values": ctx.values, "facts": ctx.facts}, sort_keys=True, default=str)
    seen = "seen " + json.dumps(text) + "\nstate " + state  # the second line is what the check was handed of the state
    if "BAD" in text:
        return CheckResult(result="FAIL", evidence=seen, findings=[
            CheckFinding(status="fail", criterion="c-file", place="notes.md", fix="remove it", message="has BAD")])
    return CheckResult(result="PASS", evidence=seen, findings=[CheckFinding(status="pass", criterion="c-file")])


def seen(repo: Path, task: str) -> list[str]:
    """The text of notes.md as each run of the check read it."""
    return [json.JSONDecoder().raw_decode(r["evidence"][len("seen "):])[0]
            for r in records(repo, task) if r["kind"] == "check" and str(r.get("evidence", "")).startswith("seen ")]


def run_spec(kinds: list[NormaliseKind], *, retry_budget: int = 2, limit: int | None = None) -> WorkflowSpec:
    over: dict[str, Any] = {} if limit is None else {"check_timeout_s": limit}
    gate = Gate(check=notes_check, criteria=[crit("c-file")], normalise=kinds, retry_budget=retry_budget,
                judge=Judge(stance="Verify.", brief="Read notes.md"), **over)
    step = Step(prompt="Write the notes for {request} into notes.md", tools=["read", "write"],
                produces={"notes": "file"}, gate=gate)
    return named(Workflow(order=["draft"], units={"draft": step}, issue_repository="acme/x",
                          routing=Routing(description="Draft notes")))


def writing(*texts: str) -> Callable[[Any], SessionResult]:
    """A step session that writes the next text into notes.md (the last one again when they run out)."""
    n = {"i": 0}

    def reply(req: Any) -> SessionResult:
        (Path(req.workdir) / "notes.md").write_text(texts[min(n["i"], len(texts) - 1)])
        (Path(req.workdir) / f"extra{n['i']}.txt").write_text("x\n")  # the attempt `changed` files (BUD-B16)
        n["i"] += 1
        return DRAFTED
    return reply


def repair_records(repo: Path, task: str) -> list[dict[str, Any]]:
    return [r for r in records(repo, task) if r["kind"] == "repair"]


def test_nrm_ac1_ac2_ac7_ac8_a_repaired_form_is_checked_repaired_with_one_session(repo: Path) -> None:
    # NRM-AC1, NRM-AC2, NRM-AC7, NRM-AC8; AC 1; AC 4 (the check judges the repaired file, no session for a repaired form)
    ex = standin("claude", steps=[writing("a  \nb\n")], judges=[judge()])
    out = go(repo, ex, run_spec([_k("trim", strip_ends, lines_of, "notes")]), task="N-1")
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert seen(repo, "N-1") == ["a\nb\n"]  # the check read the repaired file
    assert [c.kind for c in ex.calls if c.kind == "step"] == ["step"]  # no retry, no second step session
    [rec] = repair_records(repo, "N-1")
    assert (rec["unit"], rec["artifact"]) == ("draft", "notes")
    fields = {k: rec.get(k) for k in ("outcome", "reason", "error", "place", "count")}
    assert fields == {"outcome": "repaired", "reason": None, "error": None, "place": 1, "count": 1}
    assert "a  " not in json.dumps(rec)  # no text of the artifact


def test_nrm_ac1_a_gate_with_no_kind_runs_no_step_and_writes_no_record(repo: Path) -> None:
    # NRM-AC1, NRM-AC7
    ex = standin("claude", steps=[writing("a  \nb\n")], judges=[judge()])
    out = go(repo, ex, run_spec([]), task="N-2")
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert seen(repo, "N-2") == ["a  \nb\n"] and repair_records(repo, "N-2") == []


def test_nrm_ac2_the_judge_reads_the_repaired_file(repo: Path) -> None:
    # NRM-AC2
    read: list[str] = []

    def judging(req: Any) -> SessionResult:
        read.append((Path(req.workdir) / "notes.md").read_text())
        return judge()
    ex = standin("claude", steps=[writing("a  \nb\n")], judges=[judging])
    out = go(repo, ex, run_spec([_k("trim", strip_ends, lines_of, "notes")]), task="N-3")
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert read == ["a\nb\n"]


def test_nrm_ac8_a_defect_no_kind_repairs_is_retried_alone(repo: Path) -> None:
    # NRM-AC8; AC 4 (what was not repaired stays a finding of the check)
    ex = standin("claude", steps=[writing("a  \nBAD\n", "a\nb\n"), writing("a\nb\n")], judges=[judge()])
    out = go(repo, ex, run_spec([_k("trim", strip_ends, lines_of, "notes")]), task="N-4")
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert seen(repo, "N-4") == ["a\nBAD\n", "a\nb\n"]
    assert [c.kind for c in ex.calls if c.kind == "step"] == ["step", "step"]
    retry_prompt = ex.calls[1].request.prompt
    assert "has BAD" in retry_prompt and "repair trim" not in retry_prompt


def test_nrm_ac6_ac7_a_refusal_fails_a_passing_check_and_repeats_as_check_repeat(repo: Path) -> None:
    # NRM-AC6, NRM-AC7; AC 2 (a change outside the declared kinds is not applied and is a finding)
    w = writing("a  \nb\nc\n", "a  \nb\nd\n")
    ex = standin("claude", steps=[w, w, w])
    out = go(repo, ex, run_spec([_k("drop", strip_and_drop, lines_of, "notes")]), task="N-5")
    assert out.payload["kind"] == "escalation" and out.payload["reason"] == "check_repeat"
    assert [c.kind for c in ex.calls] == ["step", "step"]
    assert [f["message"] for f in out.payload["repeated"]] == ["repair drop refused: meaning"]
    refused = repair_records(repo, "N-5")
    assert [(r["artifact"], r["outcome"], r["reason"]) for r in refused] == [("notes", "refused", "meaning")] * 2


def test_nrm_ac6_a_refusal_comes_after_the_checks_own_failing_findings(repo: Path) -> None:
    # NRM-AC6
    w = writing("a  \nBAD\n", "a  \nBAD\nx\n")
    ex = standin("claude", steps=[w, w, w])
    out = go(repo, ex, run_spec([_k("drop", strip_and_drop, lines_of, "notes")]), task="N-6")
    assert out.payload["reason"] == "check_repeat"
    assert [f["message"] for f in out.payload["repeated"]] == ["has BAD", "repair drop refused: meaning"]


def test_nrm_ac13_a_step_that_never_returns_pauses_environmental_with_no_retry(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # NRM-AC13
    monkeypatch.setattr(check_worker, "WORKER_GRACE_S", 1)
    ex = standin("claude", steps=[writing("a  \n"), DRAFTED])
    out = go(repo, ex, run_spec([_k("hang", hang, lines_of, "notes")], limit=1), task="N-7")
    assert out.exit_code is ExitCode.PAUSED
    assert out.payload["kind"] == "escalation" and out.payload["reason"] == "environmental"
    assert [c.kind for c in ex.calls] == ["step"]
    assert seen(repo, "N-7") == []  # the check never ran


def test_nrm_ac1_a_session_that_ended_not_ok_runs_no_step_and_writes_no_record(repo: Path) -> None:
    # NRM-AC1
    def broken(req: Any) -> SessionResult:
        (Path(req.workdir) / "notes.md").write_text("a  \nb\n")
        return SessionResult(ok=False, error_kind="auth", usage=Usage())  # type: ignore[arg-type]
    ex = standin("claude", steps=[broken])
    out = go(repo, ex, run_spec([_k("trim", strip_ends, lines_of, "notes")]), task="N-8")
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert repair_records(repo, "N-8") == [] and seen(repo, "N-8") == []
    notes = [p for p in repo.parent.rglob("notes.md") if "N-8" in str(p)]
    assert all(p.read_text() == "a  \nb\n" for p in notes)  # the file is as the session left it


def test_nrm_ac2_the_check_is_handed_the_same_state_with_a_step_as_without_one(repo: Path) -> None:
    # NRM-AC2
    dirty = standin("claude", steps=[writing("a  \nb\n")], judges=[judge()])
    first = go(repo, dirty, run_spec([_k("trim", strip_ends, lines_of, "notes")]), task="N-9")
    assert first.exit_code is ExitCode.FINISHED
    clean = standin("claude", steps=[writing("a\nb\n")], judges=[judge()])
    assert go(repo, clean, run_spec([]), task="N-10").exit_code is ExitCode.FINISHED

    def state_line(task: str) -> str:
        (line,) = [str(r["evidence"]).split(" state ", 1)[1] for r in records(repo, task)
                   if r["kind"] == "check" and str(r.get("evidence", "")).startswith("seen ")]
        return line
    assert state_line("N-9") == state_line("N-10") and state_line("N-9").startswith("{")


def test_nrm_ac2_a_later_unit_reads_the_repaired_file(repo: Path) -> None:
    # NRM-AC2; AC 3 (every later unit reads the same repaired artifact)
    read: list[str] = []

    def later(req: Any) -> SessionResult:
        read.append((Path(req.workdir) / "notes.md").read_text())
        return answer("Read it.", session_id="s-later")
    spec = run_spec([_k("trim", strip_ends, lines_of, "notes")])
    step = Step(prompt="Read the notes", tools=["read"], gate=Gate(judge=Judge(stance="V."), criteria=[crit("c-later")]))
    spec = dataclasses.replace(spec, order=("draft", "later"), units={**spec.units, "later": step})
    ex = standin("claude", steps=[writing("a  \nb\n"), later], judges=[judge(), judge()])
    out = go(repo, ex, spec, task="N-11")
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert read == ["a\nb\n"]


def test_nrm_ac2_the_checkpoint_commit_of_a_following_writer_block_holds_the_repaired_lines(repo: Path) -> None:
    # NRM-AC2
    spec = run_spec([_k("trim", strip_ends, lines_of, "notes")])
    branch = Gate(judge=Judge(stance="V."), criteria=[crit("c1")])
    units = {**spec.units,
             "sec": Step(prompt="Work on sec", tools=["read", "write"], gate=branch),
             "perf": Step(prompt="Work on perf", tools=["read"], gate=branch),
             "reviews": Parallel(branches=["sec", "perf"])}
    spec = dataclasses.replace(spec, order=("draft", "sec", "perf", "reviews"), units=units)
    ex = standin("claude", steps=[writing("a  \nb\n"), answer("ok"), answer("ok")],
                 judges=[judge(), judge(), judge()])
    out = go(repo, ex, spec, task="N-12")
    assert out.exit_code is ExitCode.FINISHED, out.message
    (checkpoint,) = git(repo, "log", "--format=%H", "--grep=checkpoint", "--end-of-options", "tg/demo/N-12").split()
    assert git(repo, "show", f"{checkpoint}:notes.md") == "a\nb\n"


class DirtyItems(ByItem):
    """A stand-in whose item sessions each write their own notes file with a space at the end of a line."""

    def run_step(self, req: Any, sink: Any) -> SessionResult:
        unit, item = self.whose(req)
        if unit != "phase":
            return super().run_step(req, sink)
        self._enter("step", req)
        try:
            (Path(req.workdir) / f"notes-{item}.md").write_text("a  \nb\n")
            return answer(f"Did {item}.\nARTIFACT notes: notes-{item}.md", session_id=f"s-{item}")
        finally:
            self._leave()


def trim_marking(text: str) -> str:
    """Strips the spaces and marks, with its process id, that a step ran."""
    with open(os.environ["NRM_MARK"], "a") as fh:
        fh.write(f"{os.getpid()}\n")
    return strip_ends(text)


def map_check(ctx: Any) -> CheckResult:
    """An item's check reads its own file; the joined check (no item) reads every item's file."""
    root = Path(ctx.workdir)
    files = [root / f"notes-{ctx.item}.md"] if ctx.item else sorted(root.glob("notes-*.md"))
    seen_files = {p.name: p.read_text() for p in files}
    return CheckResult(result="PASS", evidence="seen " + json.dumps(seen_files, sort_keys=True),
                       findings=[CheckFinding(status="pass", criterion="c-file")])


def test_nrm_ac1_ac2_a_map_items_check_and_its_joined_check_are_preceded_by_the_step(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # NRM-AC1, NRM-AC2
    mark = tmp_path / "mark"
    monkeypatch.setenv("NRM_MARK", str(mark))
    gate = Gate(check=map_check, criteria=[crit("c-file")], judge=Judge(stance="V."),
                normalise=[_k("trim", trim_marking, lines_of, "notes")])
    item = Step(prompt="Do {item_id}: {item}", tools=["read", "write"], produces={"notes": "file"}, gate=gate)
    plan = Step(prompt="Plan {request}", tools=["read", "write"], produces={"phases": "file"},
                gate=Gate(judge=Judge(stance="V."), criteria=[crit("c-plan")]))
    join = Step(prompt="Join", tools=["read"], gate=Gate(judge=Judge(stance="V."), criteria=[crit("c-join")]))
    spec = named(Workflow(order=["plan", "phase", "join"], issue_repository="acme/x",
                          units={"plan": plan, "phase": Map(items_from=("plan", "phases"), step=item,
                                                            mode="concurrent", concurrency=2), "join": join},
                          routing=Routing(description="Plan, then one session per phase")))
    spec = dataclasses.replace(spec, workspace="auto")  # type: ignore[arg-type]
    ex = DirtyItems([{"id": "p1", "text": "First"}, {"id": "p2", "text": "Second"}])
    out = map_go(repo, spec, ex)
    assert out.exit_code is ExitCode.FINISHED, out.message
    checks = [r for r in map_recs(repo, "check") if r["unit"] == "phase"]
    items = {r["item"]: json.loads(r["evidence"][len("seen "):].split("\n")[0]) for r in checks if r["item"]}
    assert items == {"p1": {"notes-p1.md": "a\nb\n"}, "p2": {"notes-p2.md": "a\nb\n"}}  # each item's file, repaired
    (joined,) = [r for r in checks if r["item"] is None]
    assert json.loads(joined["evidence"][len("seen "):].split("\n")[0]) == {
        "notes-p1.md": "a\nb\n", "notes-p2.md": "a\nb\n"}
    assert {r["item"] for r in map_recs(repo, "repair")} == {"p1", "p2"}  # an item's step wrote its records
    assert len(set(mark.read_text().split())) == 3  # three step processes: one per item and one for the joined check
