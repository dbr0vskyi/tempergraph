"""A gate's normalising step: the declaration (NRM-B15, NRM-AC12, CON-B17, CON-AC11)."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import Gate, Judge, Normalise, Routing, Script, Step, Workflow
from tempergraph.contracts import GateSpec, NormaliseKind, WorkflowSpec
from tempergraph.executors.capabilities import CLAUDE
from tempergraph.model.validate import errors, validate
from tempergraph.package.inventory import canonical
from tempergraph.run import check_worker, repairs

from .fixtures.workflows import crit, draft_check, named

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
