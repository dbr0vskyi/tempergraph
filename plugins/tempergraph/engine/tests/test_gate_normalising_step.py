"""A gate's normalising step: the declaration (NRM-B15, NRM-AC12, CON-B17, CON-AC11)."""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import CheckResult, Gate, Judge, Normalise, Routing, Script, Step, Workflow
from tempergraph.constants import ExitCode
from tempergraph.contracts import CheckFinding, GateSpec, NormaliseKind, SessionResult, WorkflowSpec
from tempergraph.executors.capabilities import CLAUDE
from tempergraph.executors.standins import answer, standin
from tempergraph.model.validate import errors, validate
from tempergraph.package.inventory import canonical
from tempergraph.run import check_worker, repairs

from .fixtures.workflows import crit, draft_check, named
from .test_run import go, judge, records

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
    g = Gate(check=draft_check, normalise=[_kind("a"), _kind("b")])
    assert [k.name for k in g.normalise] == ["a", "b"]
    assert isinstance(g.normalise[0], NormaliseKind)
    assert g.normalise[0].repair is not None and g.normalise[0].repair.ref.endswith(":tidy")
    assert g.normalise[0].extract is not None and g.normalise[0].extract.ref.endswith(":read_json")
    assert Gate(check=draft_check).normalise == ()


def test_nrm_ac12_a_valid_declaration_validates_and_the_digest_computes() -> None:
    spec = _workflow(Gate(check=draft_check, judge=Judge(stance="V."), criteria=[crit("c-file")],
                          normalise=[_kind("a"), _kind("b-2")]))
    assert _codes(spec) == set()
    assert errors(validate(spec, CAPS)) == []
    doc = canonical(spec)
    assert doc["units"]["draft"]["gate"]["normalise"][0]["name"] == "a"
    json.dumps(doc)


def test_nrm_ac12_an_artifact_an_after_script_produces_validates() -> None:
    after = [Script(run=["true"], produces={"extra": "file"})]
    spec = _workflow(Gate(check=draft_check, normalise=[_kind(artifact="extra")]), after=after)
    assert _codes(spec) == set()


def test_nrm_ac12_normalise_without_a_check_is_refused() -> None:
    assert "normalise-without-check" in _codes(_workflow(Gate(normalise=[_kind()])))


@pytest.mark.parametrize("bad", ["Trim", "has space", "", "-x"])
def test_nrm_ac12_a_name_that_is_no_slug_is_refused(bad: str) -> None:
    assert "normalise-name-invalid" in _codes(_workflow(Gate(check=draft_check, normalise=[_kind(bad)])))


def test_nrm_ac12_a_repeated_name_is_refused() -> None:
    codes = _codes(_workflow(Gate(check=draft_check, normalise=[_kind("a"), _kind("a")])))
    assert "normalise-name-repeated" in codes


def test_nrm_ac12_a_kind_with_no_repair_or_no_extract_is_refused() -> None:
    no_repair = NormaliseKind(name="a", artifact="doc", repair=None, extract=Normalise(
        name="x", artifact="doc", repair=tidy, extract=read_json).extract)
    no_extract = NormaliseKind(name="b", artifact="doc", repair=no_repair.extract, extract=None)
    assert "normalise-repair-missing" in _codes(_workflow(Gate(check=draft_check, normalise=(no_repair,))))
    assert "normalise-extract-missing" in _codes(_workflow(Gate(check=draft_check, normalise=(no_extract,))))


def test_nrm_ac12_an_artifact_that_is_not_a_produced_file_is_refused() -> None:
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
    p = _file(tmp_path, "a\nb\nc\nd  \ne  \nf\n")
    got = _step(tmp_path, [_k("trim", strip_ends, lines_of)], p)
    assert p.read_text() == "a\nb\nc\nd\ne\nf\n"
    one = got.artifacts["doc"]
    assert one.text == "a\nb\nc\nd\ne\nf\n"
    [o] = one.outcomes
    assert (o.kind, o.outcome, o.reason, o.error, o.place, o.count) == ("trim", "repaired", None, None, 4, 2)
    assert not got.timed_out


def test_nrm_ac7_a_removed_line_gives_place_2_and_count_1(tmp_path: Path) -> None:
    p = _file(tmp_path, "a\nb\nc\n")
    got = _step(tmp_path, [_k("drop", remove_second, ignore)], p)
    assert p.read_text() == "a\nc\n"
    [o] = got.artifacts["doc"].outcomes
    assert (o.outcome, o.place, o.count) == ("repaired", 2, 1)


def test_nrm_ac3_a_repair_that_also_deletes_a_line_is_refused_as_meaning(tmp_path: Path) -> None:
    text = "a  \nb\nc\n"
    p = _file(tmp_path, text)
    got = _step(tmp_path, [_k("trim", strip_and_drop, lines_of)], p)
    assert p.read_text() == text
    [o] = got.artifacts["doc"].outcomes
    assert (o.outcome, o.reason, o.error) == ("refused", "meaning", None)
    assert got.artifacts["doc"].text is None


def test_nrm_ac3_text_the_extract_cannot_read_is_refused_as_meaning(tmp_path: Path) -> None:
    text = '{"a": 1}\n'
    p = _file(tmp_path, text)
    got = _step(tmp_path, [_k("bad", unreadable, strict_json)], p)
    assert p.read_text() == text
    [o] = got.artifacts["doc"].outcomes
    assert (o.outcome, o.reason) == ("refused", "meaning")


def test_nrm_ac3_a_refused_first_kind_leaves_the_second_the_text_before_it(tmp_path: Path) -> None:
    p = _file(tmp_path, "a  \nb\nc\n")
    got = _step(tmp_path, [_k("first", strip_and_drop, lines_of), _k("second", strip_ends, lines_of)], p)
    assert p.read_text() == "a\nb\nc\n"
    assert [(o.kind, o.outcome) for o in got.artifacts["doc"].outcomes] == [("first", "refused"), ("second", "repaired")]


def test_nrm_ac3_a_file_the_extract_cannot_read_gets_no_change_and_no_outcome(tmp_path: Path) -> None:
    text = "not json  \n"
    p = _file(tmp_path, text)
    got = _step(tmp_path, [_k("trim", pad_json, strict_json)], p)
    assert p.read_text() == text
    assert _none(got)


def test_nrm_ac3_a_file_that_is_no_utf8_text_gets_no_change_and_no_outcome(tmp_path: Path) -> None:
    p = tmp_path / "doc.md"
    p.write_bytes(b"\xff\xfe a  \n")
    got = _step(tmp_path, [_k("trim", strip_ends, lines_of)], p)
    assert p.read_bytes() == b"\xff\xfe a  \n"
    assert _none(got)


def test_nrm_ac3_an_artifact_leaving_the_workspace_gets_no_change_and_no_outcome(tmp_path: Path) -> None:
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
    p = _file(tmp_path, "a\n")
    got = _step(tmp_path, [_k("grow", append_line, ignore)], p)
    assert p.read_text() == "a\n"
    one = got.artifacts["doc"]
    assert [(o.kind, o.outcome, o.reason) for o in one.outcomes] == [("grow", "refused", "unstable")]
    assert one.text is None


def test_nrm_ac4_a_second_step_over_a_repaired_file_changes_nothing(tmp_path: Path) -> None:
    p = _file(tmp_path, "a  \nb\n")
    kinds = [_k("trim", strip_ends, lines_of)]
    _step(tmp_path, kinds, p)
    again = _step(tmp_path, kinds, p)
    assert p.read_text() == "a\nb\n"
    assert again.artifacts["doc"].outcomes == [] and again.artifacts["doc"].text is None


def test_nrm_ac5_a_raise_is_failed_with_the_type_only(tmp_path: Path) -> None:
    text = "a  \n"
    p = _file(tmp_path, text)
    got = _step(tmp_path, [_k("boom", boom, lines_of)], p)
    assert p.read_text() == text
    [o] = got.artifacts["doc"].outcomes
    assert (o.outcome, o.reason, o.error, o.place, o.count) == ("refused", "failed", "ValueError", None, 0)
    assert PLANTED not in json.dumps(got.to_json())


def test_nrm_ac5_a_repair_returning_no_text_is_failed(tmp_path: Path) -> None:
    text = "a  \n"
    p = _file(tmp_path, text)
    got = _step(tmp_path, [_k("none", no_text, lines_of)], p)
    assert p.read_text() == text
    [o] = got.artifacts["doc"].outcomes
    assert (o.outcome, o.reason, o.place, o.count) == ("refused", "failed", None, 0)


def test_nrm_ac5_an_extract_that_raises_gives_no_record_and_no_message(tmp_path: Path) -> None:
    p = _file(tmp_path, "a  \n")
    got = _step(tmp_path, [_k("trim", strip_ends, never_reads)], p)
    assert p.read_text() == "a  \n"
    assert PLANTED not in json.dumps(got.to_json())
    assert _none(got)


def test_nrm_ac13_a_step_that_never_returns_is_ended_at_the_limit_plus_grace(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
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
    seen = "seen " + json.dumps(text)
    if "BAD" in text:
        return CheckResult(result="FAIL", evidence=seen, findings=[
            CheckFinding(status="fail", criterion="c-file", place="notes.md", fix="remove it", message="has BAD")])
    return CheckResult(result="PASS", evidence=seen, findings=[CheckFinding(status="pass", criterion="c-file")])


def seen(repo: Path, task: str) -> list[str]:
    """The text of notes.md as each run of the check read it."""
    return [json.loads(r["evidence"].split("\n")[0][len("seen "):])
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
    ex = standin("claude", steps=[writing("a  \nb\n")], judges=[judge()])
    out = go(repo, ex, run_spec([]), task="N-2")
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert seen(repo, "N-2") == ["a  \nb\n"] and repair_records(repo, "N-2") == []


def test_nrm_ac2_the_judge_reads_the_repaired_file(repo: Path) -> None:
    read: list[str] = []

    def judging(req: Any) -> SessionResult:
        read.append((Path(req.workdir) / "notes.md").read_text())
        return judge()
    ex = standin("claude", steps=[writing("a  \nb\n")], judges=[judging])
    out = go(repo, ex, run_spec([_k("trim", strip_ends, lines_of, "notes")]), task="N-3")
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert read == ["a\nb\n"]


def test_nrm_ac8_a_defect_no_kind_repairs_is_retried_alone(repo: Path) -> None:
    ex = standin("claude", steps=[writing("a  \nBAD\n", "a\nb\n"), writing("a\nb\n")], judges=[judge()])
    out = go(repo, ex, run_spec([_k("trim", strip_ends, lines_of, "notes")]), task="N-4")
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert seen(repo, "N-4") == ["a\nBAD\n", "a\nb\n"]
    assert [c.kind for c in ex.calls if c.kind == "step"] == ["step", "step"]
    retry_prompt = ex.calls[1].request.prompt
    assert "has BAD" in retry_prompt and "repair trim" not in retry_prompt


def test_nrm_ac6_ac7_a_refusal_fails_a_passing_check_and_repeats_as_check_repeat(repo: Path) -> None:
    w = writing("a  \nb\nc\n", "a  \nb\nd\n")
    ex = standin("claude", steps=[w, w, w])
    out = go(repo, ex, run_spec([_k("drop", strip_and_drop, lines_of, "notes")]), task="N-5")
    assert out.payload["kind"] == "escalation" and out.payload["reason"] == "check_repeat"
    assert [c.kind for c in ex.calls] == ["step", "step"]
    assert [f["message"] for f in out.payload["repeated"]] == ["repair drop refused: meaning"]
    refused = repair_records(repo, "N-5")
    assert [(r["artifact"], r["outcome"], r["reason"]) for r in refused] == [("notes", "refused", "meaning")] * 2


def test_nrm_ac6_a_refusal_comes_after_the_checks_own_failing_findings(repo: Path) -> None:
    w = writing("a  \nBAD\n", "a  \nBAD\nx\n")
    ex = standin("claude", steps=[w, w, w])
    out = go(repo, ex, run_spec([_k("drop", strip_and_drop, lines_of, "notes")]), task="N-6")
    assert out.payload["reason"] == "check_repeat"
    assert [f["message"] for f in out.payload["repeated"]] == ["has BAD", "repair drop refused: meaning"]


def test_nrm_ac13_a_step_that_never_returns_pauses_environmental_with_no_retry(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(check_worker, "WORKER_GRACE_S", 1)
    ex = standin("claude", steps=[writing("a  \n"), DRAFTED])
    out = go(repo, ex, run_spec([_k("hang", hang, lines_of, "notes")], limit=1), task="N-7")
    assert out.exit_code is ExitCode.PAUSED
    assert out.payload["kind"] == "escalation" and out.payload["reason"] == "environmental"
    assert [c.kind for c in ex.calls] == ["step"]
    assert seen(repo, "N-7") == []  # the check never ran
