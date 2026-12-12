"""The settings that differ from their default and the workspace mode in `## Environment` of an issue and of a "seen
again" comment (specs loop-report-conditions LRC-B1 to LRC-B3, LRC-B11, LRC-B12; task l3 AC 1). Engine fixture
workflows that name no workflow (EWB)."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

from tempergraph import settings
from tempergraph.api import Setting
from tempergraph.contracts import RunOptions, WorkflowSpec, WorktreeDecl
from tempergraph.improve import child, filing
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.filing import Candidate, Outbox

from .fixtures.workflows import two_step
from .test_filing import NOW, declared_names
from .test_loop_report_fields import REPO, _candidate, _finding_for

NR = "not recorded"


def _spec(extra: dict[str, Setting] | None = None) -> WorkflowSpec:
    """A workflow that declares settings, and a retry budget of 4 for its unit `draft` (its catalog default is 2)."""
    spec = two_step(settings={"tone": Setting(kind="choice", default="plain", choices=["plain", "terse"]),
                              "depth": Setting(kind="int", default=3), "keep": Setting(kind="bool", default=True),
                              "limit_a": Setting(kind="int", default=2),
                              "title_text": Setting(kind="text", default="x"), **(extra or {})})
    units = dict(spec.units)
    draft = units["draft"]
    units["draft"] = dataclasses.replace(draft, gate=dataclasses.replace(draft.gate, retry_budget=4))
    return dataclasses.replace(spec, units=units)


SPEC = _spec()
# what the loop child's ticket holds, as `child.declared_names` writes it (the keys are those of the resolved rows)
DECLARED = {k: v for k, v in child.declared_names(SPEC).items()
            if k in ("settings", "setting_defaults", "setting_choices", "prefixes")}


def _rows(flags: dict[str, Any], spec: WorkflowSpec = SPEC, layer: str = "flag") -> list[dict[str, Any]]:
    """The rows of the `settings_resolved` record, as the engine's own resolution writes them (`settings.resolve`)."""
    cells = {k: {"value": v, "ref": f"--set {k}"} for k, v in flags.items()}
    return settings.rows_json(settings.resolve(spec, RunOptions(settings={layer: cells})))


def _row(key: str, value: Any, layer: str = "flag") -> dict[str, Any]:
    (got,) = [r for r in _rows({key: value}, layer=layer) if r["key"] == key]
    return got


def _records(rows: list[dict[str, Any]] | None, mode: str | None = None, extra: list[dict[str, Any]] | None = None
             ) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = [{"kind": "run_started", "ts": "2026-11-24T10:00:00+00:00", "engine_version": "1.4.0"}]
    if rows is not None:
        out.append({"kind": "settings_resolved", "rows": rows, "changed_keys": [], "stage": "run"})
    if mode is not None:
        out.append({"kind": "workspace", "mode": mode, "action": "created"})
    out += [{"kind": "attempt_start", "unit": "draft", "attempt": 1, "visit": 1},
            {"kind": "gate", "unit": "draft", "verdict": "ESCALATE"}, *(extra or [])]
    return out


def _cand(records: list[dict[str, Any]], declared: dict[str, Any] | None = None) -> Candidate:
    f = _finding_for("judge_blocked:c1", failed=[])
    return dataclasses.replace(_candidate(f, records=records),
                               declared={**declared_names(f), **(DECLARED if declared is None else declared)},
                               own_repository=REPO)


def _both(tmp_path: Path, cand: Candidate) -> tuple[str, str]:
    d = filing.decide(cand, [], REPO, now=NOW)
    assert d.action == "file"
    host = MemoryCodeHost(clock=lambda: NOW)
    box = Outbox.at(tmp_path)
    assert [r["op"] for r in filing.file([d], host, box, now=NOW)] == ["filed"]
    assert [r["op"] for r in filing.file([d], host, box, now=NOW)] == ["commented"]  # LRC-B12: filed, not withheld
    return host.issues[0]["body"], host.comments[0]["body"]


def _environment(body: str) -> list[str]:
    return body.split("## Environment\n", 1)[1].split("\n## ", 1)[0].splitlines()


def _line(body: str, label: str) -> str:
    (got,) = [ln for ln in _environment(body) if ln.startswith(f"- {label}:")]
    return got


def test_lrc_ac1_a_differing_setting_is_listed_with_its_value_where_the_type_admits_one(tmp_path: Path) -> None:  # LRC-AC1, AC 1
    # the rows are those the engine writes: concrete keys (`run.<name>`, `<unit>.<name>`, `judge:<unit>.<name>`,
    # `settings.<name>`), each from the layer of its flag, profile or settings file
    rows = [*_rows({"settings.depth": 5, "review.retry_budget": 5, "judge:draft.timeout_s": 90, "run.workspace": "worktree",
                    "draft.effort": "high",
                    "settings.limit_a": 2,  # equal to its default
                    "draft.retry_budget": 4,  # equal to what the workflow declares, not to the catalog's 2
                    "draft.commands.add": ["zq9canaryLIST"]}),
            _row("settings.keep", False, "profile"), _row("settings.tone", "terse", "project:overrides"),
            _row("settings.title_text", "zq9canaryTEXT", "user:overrides")]
    for body in _both(tmp_path, _cand(_records(rows, "worktree"))):
        line = _line(body, "Settings that differ from the default")
        assert "`settings.depth` 5" in line and "`settings.keep` false" in line and "`settings.tone` `terse`" in line
        assert "`review.retry_budget` 5" in line and "`judge:draft.timeout_s` 90" in line
        assert "`run.workspace` `worktree`" in line and "`draft.effort` `high`" in line
        assert "`settings.title_text`" in line and "`draft.commands.add`" in line
        assert "zq9canary" not in body
        assert "limit_a" not in line and "draft.retry_budget" not in line  # the declared value: not listed
        assert "title_text` `" not in line and "commands.add` `" not in line  # a text and a list: the key alone


def test_lrc_ac1_the_key_of_every_row_the_engine_resolves_is_one_the_ticket_declares() -> None:  # LRC-AC1
    flags = {"settings.depth": 5, "review.retry_budget": 5, "judge:draft.timeout_s": 90, "run.workspace": "worktree"}
    keys = {r["key"] for r in _rows(flags)}
    assert keys and {"settings.depth", "run.workspace", "draft.retry_budget"} <= keys
    assert keys <= set(DECLARED["settings"])  # the producer and the reader name the same keys


def test_lrc_ac1_at_most_20_keys_are_listed_and_the_count_left_out_is_written(tmp_path: Path) -> None:  # LRC-AC1
    names = [f"k{n:02d}" for n in range(25)]
    spec = _spec({k: Setting(kind="int", default=0) for k in names})
    declared = {k: v for k, v in child.declared_names(spec).items() if k in ("settings", "setting_defaults")}
    rows = _rows({f"settings.{k}": n + 1 for n, k in enumerate(names)}, spec)
    for body in _both(tmp_path, _cand(_records(rows), declared)):
        line = _line(body, "Settings that differ from the default")
        assert sum(f"`settings.{k}`" in line for k in names) == 20
        assert _line(body, "Settings left out") == "- Settings left out: `5`"


def test_lrc_ac2_the_workspace_mode_is_the_mode_of_the_latest_workspace_record(tmp_path: Path) -> None:  # LRC-AC2
    for mode in ("worktree", "in_place"):
        other = "in_place" if mode == "worktree" else "worktree"
        records = _records([], other, [{"kind": "workspace", "mode": mode, "action": "kept"}])  # the later one wins
        for body in _both(tmp_path / mode, _cand(records)):
            assert _line(body, "Workspace mode") == f"- Workspace mode: `{mode}`"


def test_lrc_ac2_a_foreign_worktree_record_does_not_replace_the_mode_of_a_thread_that_ran_in_place(tmp_path: Path) -> None:  # LRC-AC2
    # the engine writes `action="foreign", mode="worktree"` when a session leaves a worktree it does not own (run/nodes.py)
    foreign = {"kind": "workspace", "action": "foreign", "unit": "draft", "mode": "worktree", "path": "w", "branch": "b"}
    for body in _both(tmp_path, _cand(_records([], "in_place", [foreign]))):
        assert _line(body, "Workspace mode") == "- Workspace mode: `in_place`"


def test_lrc_ac2_a_later_workspace_record_with_no_mode_leaves_the_earlier_mode(tmp_path: Path) -> None:  # LRC-AC2
    # `runner.workspace_record` writes `mode=ws.get("mode")`: a key holding None, or no key at all in a record of an old engine
    for n, later in enumerate(({"kind": "workspace", "action": "kept", "mode": None}, {"kind": "workspace", "action": "kept"})):
        for body in _both(tmp_path / str(n), _cand(_records([], "worktree", [later]))):
            assert _line(body, "Workspace mode") == "- Workspace mode: `worktree`"


def test_lrc_ac6_a_thread_with_no_usable_workspace_record_reads_not_recorded(tmp_path: Path) -> None:  # LRC-AC6
    foreign = {"kind": "workspace", "action": "foreign", "unit": "draft", "mode": "worktree"}
    for n, extra in enumerate(([foreign], [{"kind": "workspace", "action": "kept", "mode": None}],
                               [foreign, {"kind": "workspace", "action": "kept"}])):
        for body in _both(tmp_path / str(n), _cand(_records([], None, extra))):
            assert _line(body, "Workspace mode") == f"- Workspace mode: {NR}"


def test_lrc_ac2_a_workspace_record_of_a_later_segment_does_not_replace_the_mode_of_the_findings_segment(tmp_path: Path) -> None:  # LRC-AC2
    first = "2026-11-24T10:00:00+00:00"
    records = [*_records([], "in_place"),
               {"kind": "run_started", "ts": "2026-11-25T10:00:00+00:00", "engine_version": "1.4.0"},
               {"kind": "workspace", "mode": "worktree", "action": "prepared"}]
    cand = _cand(records)
    cand = dataclasses.replace(cand, finding={**cand.finding, "segment_started": first})
    for body in _both(tmp_path, cand):
        assert _line(body, "Workspace mode") == "- Workspace mode: `in_place`"


def test_lrc_ac1_the_settings_of_a_later_segment_do_not_replace_those_of_the_findings_segment(tmp_path: Path) -> None:  # LRC-AC1
    first = "2026-11-24T10:00:00+00:00"
    records = [*_records([_row("settings.depth", 5)], "in_place"),
               {"kind": "run_started", "ts": "2026-11-25T10:00:00+00:00", "engine_version": "1.4.0"},
               {"kind": "settings_resolved", "rows": [_row("settings.keep", False)], "changed_keys": [], "stage": "run"}]
    cand = _cand(records)
    cand = dataclasses.replace(cand, finding={**cand.finding, "segment_started": first})
    for body in _both(tmp_path, cand):
        line = _line(body, "Settings that differ from the default")
        assert "`settings.depth` 5" in line and "settings.keep" not in line


def test_lrc_ac6_a_thread_with_neither_record_reads_not_recorded_and_still_files(tmp_path: Path) -> None:  # LRC-AC6
    for body in _both(tmp_path, _cand(_records(None))):
        assert _line(body, "Settings that differ from the default") == f"- Settings that differ from the default: {NR}"
        assert _line(body, "Workspace mode") == f"- Workspace mode: {NR}"


def test_lrc_ac6_a_record_with_no_differing_setting_reads_none(tmp_path: Path) -> None:  # LRC-AC6
    rows = [_row("settings.depth", 3), _row("settings.tone", "plain", "profile"), _row("draft.retry_budget", 4)]
    for body in _both(tmp_path, _cand(_records(rows, "in_place"))):
        assert _line(body, "Settings that differ from the default") == "- Settings that differ from the default: none"


def test_lrc_ac6_a_mode_the_closed_list_refuses_reads_not_recorded_and_the_report_is_filed(tmp_path: Path) -> None:  # LRC-AC6
    for body in _both(tmp_path, _cand(_records([], "zq9canaryMODE"))):
        assert _line(body, "Workspace mode") == f"- Workspace mode: {NR}"
        assert "zq9canary" not in body


def _ticket(spec: WorkflowSpec) -> dict[str, Any]:
    """What the loop child's ticket holds of `spec`, as `child.declared_names` writes it."""
    return {k: v for k, v in child.declared_names(spec).items()
            if k in ("settings", "setting_defaults", "setting_choices", "setting_digests", "prefixes")}


def _text_like_cases() -> list[tuple[str, str, WorkflowSpec, dict[str, Any], dict[str, Any]]]:
    """A text, a path and a list setting, each declared by its workflow with a value that holds a canary: the key, its
    kind, the workflow, the row an operator layer writes when it sets the declared value, and the row when it sets another.
    The rows are the ones the engine's own resolution writes (`settings.resolve`)."""
    text = _spec({"title_text": Setting(kind="text", default="zq9canaryDECLTEXT")})
    path = dataclasses.replace(SPEC, worktree=WorktreeDecl(base="ref:zq9canaryDECLPATH"))
    units = dict(SPEC.units)
    units["draft"] = dataclasses.replace(units["draft"], step=dataclasses.replace(
        units["draft"].step, model=("zq9canaryDECLLISTa", "zq9canaryDECLLISTb")))
    listed = dataclasses.replace(SPEC, units=units)
    (declared_list,) = [r for r in settings.rows_json(settings.resolve(listed, RunOptions())) if r["key"] == "draft.model"]
    assert declared_list["value"] == ["zq9canaryDECLLISTa", "zq9canaryDECLLISTb"]  # a list the workflow declares
    return [
        ("text", "settings.title_text", text, _row_in(text, "settings.title_text", "zq9canaryDECLTEXT"),
         _row_in(text, "settings.title_text", "zq9canarySETTEXT")),
        ("path", "run.worktree.base", path, _row_in(path, "run.worktree.base", "ref:zq9canaryDECLPATH"),
         _row_in(path, "run.worktree.base", "ref:zq9canarySETPATH")),
        ("list", "draft.model", listed, {**declared_list, "layer": "flag"},
         {**declared_list, "layer": "flag", "value": ["zq9canarySETLIST"]}),
    ]


def _row_in(spec: WorkflowSpec, key: str, value: Any) -> dict[str, Any]:
    (got,) = [r for r in _rows({key: value}, spec) if r["key"] == key]
    return got


def test_lrc_ac1_a_text_a_path_and_a_list_setting_set_to_its_declared_value_is_not_listed(tmp_path: Path) -> None:  # LRC-AC1, AC 1
    for kind, _key, spec, same, _other in _text_like_cases():
        for body in _both(tmp_path / kind, _cand(_records([same], "in_place"), _ticket(spec))):
            assert _line(body, "Settings that differ from the default") == "- Settings that differ from the default: none", kind
            assert "zq9canary" not in body, kind  # neither the declared nor the set text is in any part of a report


def test_lrc_ac1_a_text_a_path_and_a_list_setting_set_to_another_value_is_listed_by_its_key_alone(tmp_path: Path) -> None:  # LRC-AC1, AC 1
    for kind, key, spec, _same, other in _text_like_cases():
        for body in _both(tmp_path / kind, _cand(_records([other], "in_place"), _ticket(spec))):
            line = _line(body, "Settings that differ from the default")
            assert line == f"- Settings that differ from the default: `{key}`", kind  # the key, and no value
            assert "zq9canary" not in body, kind


def test_lrc_ac7_the_ticket_holds_no_text_of_a_text_a_path_or_a_list_setting() -> None:  # LRC-AC7, AC 5
    for kind, _key, spec, _same, _other in _text_like_cases():
        ticket = _ticket(spec)
        assert ticket["setting_digests"], kind  # the equality is carried as a result, not as the value
        assert "zq9canaryDECL" not in json.dumps(ticket), kind


def test_lrc_ac1_a_ticket_of_an_earlier_engine_declares_no_key_and_every_key_is_left_out(tmp_path: Path) -> None:  # LRC-AC1
    for body in _both(tmp_path, _cand(_records([_row("settings.depth", 5)]), {})):
        assert "`settings.depth`" not in _line(body, "Settings that differ from the default")
