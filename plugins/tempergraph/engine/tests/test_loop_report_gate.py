"""The gate reads the built report: a credential shape or a value its type refuses withholds it (spec
loop-report-gate LRG-B1 to LRG-B3, loop-report-fields LRF-B8, loop-filing-state LFS-B17, security SEC-B9).

Criteria carried by this file: LRG-AC1 (test_lrg_ac1_*), LRG-AC2 (test_lrg_ac2_*), LRG-AC3 (test_lrg_ac3_*),
LRF-AC4 (test_lrf_ac4_*), LFS-AC17 (test_lfs_ac17_*), SEC-AC11 (test_sec_ac11_*)."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tempergraph.improve import filing, report_fields, report_gate
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.filing import Outbox

from .test_filing import NOW, declared_names, finding
from .test_report_withheld import REPO, seed

CREDENTIALS = ["abc123def456ghi789jk", "sk-live-abcdef", "ghp_abcdef123", "xoxb-abcdef", "AKIAIOSFODNN7EXAMPLE",
               "eyJhbGciOiJIUzI1"]
SLOTS = {"id": ("run log", "unit"), "enum": ("run log", "record_kind"), "model name": ("run log", "model"),
         "tool name": ("run log", "tool"), "engine text": ("run log", "text"),
         "package text": ("labels", "declared_label"), "path": ("summary", "place_path")}  # LRG-B1 scans `path` too
NINETEEN, TWENTY = "abcdefghijklmnopqrs", "abcdefghijklmnopqrst"


def _decision(**kw: Any) -> filing.Decision:
    f = finding(**kw)
    # the run's own repository is the one the report goes to: an unknown own repository would withhold a `path` (LRRP-B4)
    return filing.decide(filing.Candidate(finding=f, confidence=0.9, attributed=True, declared=declared_names(f),
                                          own_repository=REPO), [], REPO)


def inject(monkeypatch: pytest.MonkeyPatch, writer: str, section: str, field: str, value: Any,
           names: tuple[str, ...] = (), allowed: bool = False) -> None:
    """A fixture writer: the real `body`, or the writer of the running comment (`comment_body` stands for it: a
    comment is built by `_sighting`, SAC-B1), which also emits one more field to the gate. With `allowed` the value
    is the one allowed value of the field (a `path` is admitted only so)."""
    allow = frozenset({value}) if allowed else None
    target = "_sighting" if writer == "comment_body" else writer
    real: Callable[..., Any] = getattr(filing, target)

    def wrapped(*args: Any, **kw: Any) -> Any:
        # `_sighting` takes its collector as the second positional argument, `body` as a keyword
        collector = kw.get("collector") or (args[1] if target == "_sighting" and len(args) > 1 else None)
        out = real(*args, **kw)
        if collector is not None:
            collector.names |= frozenset(names)
            collector.emit(section, field, value, allowed=allow)
        return out

    monkeypatch.setattr(filing, target, wrapped)


def _run(tmp_path: Path, host: MemoryCodeHost, *, dry_run: bool, d: filing.Decision | None = None
         ) -> list[dict[str, Any]]:
    d = d or _decision()
    drafts = filing.Drafts(tmp_path / "run", "stem") if dry_run else None
    return filing.file([d], host, Outbox.at(tmp_path / "s"), dry_run=dry_run, now=NOW, drafts=drafts,
                       home=tmp_path / "home")


def _nothing_left(tmp_path: Path, host: MemoryCodeHost, *, issues: int = 0) -> None:
    assert len(host.issues) == issues and not host.comments
    assert not Outbox.at(tmp_path / "s").entries()
    assert not list((tmp_path / "run").rglob("*.json"))


def _refused(results: list[dict[str, Any]], op: str, field: str, section: str, value: str | None) -> None:
    (rec,) = results
    assert rec["op"] == op and rec["field"] == field and rec["section"] == section and rec["fingerprint"]
    assert set(rec) == {"op", "field", "section", "fingerprint"}  # no part of the value
    if value:
        assert value not in json.dumps(rec)


@pytest.mark.parametrize("dry_run", [False, True])
@pytest.mark.parametrize("value", CREDENTIALS)
@pytest.mark.parametrize("kind", list(SLOTS))
def test_lrg_ac1_a_credential_shape_in_a_field_of_each_type_is_in_no_report(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kind: str, value: str, dry_run: bool) -> None:  # LRG-AC1, AC 4
    section, field = SLOTS[kind]
    inject(monkeypatch, "body", section, field, value, names=(value,), allowed=kind == "path")
    host = MemoryCodeHost(clock=lambda: NOW)
    results = _run(tmp_path, host, dry_run=dry_run)
    _refused(results, "refused_value", field, section, value)
    _nothing_left(tmp_path, host)


@pytest.mark.parametrize("value", [NINETEEN, TWENTY])
@pytest.mark.parametrize("kind", list(SLOTS))
def test_lrg_ac1_a_run_of_19_or_of_20_letters_with_no_digit_is_written(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kind: str, value: str) -> None:  # LRG-AC1
    section, field = SLOTS[kind]
    inject(monkeypatch, "body", section, field, value, names=(value,), allowed=kind == "path")
    host = MemoryCodeHost(clock=lambda: NOW)
    assert [r["op"] for r in _run(tmp_path, host, dry_run=False)] == ["filed"]
    assert len(host.issues) == 1


@pytest.mark.parametrize("dry_run", [False, True])
@pytest.mark.parametrize("fixture", [{"workflow": "abc123def456ghi789jkl012"},
                                     {"thread": "demo/abc123def456ghi789jkl012"}])
def test_lrg_ac1_a_declared_name_or_thread_id_of_20_with_a_letter_and_a_digit_is_in_no_report(
        tmp_path: Path, fixture: dict[str, str], dry_run: bool) -> None:  # LRG-AC1
    secret = next(iter(fixture.values())).split("/")[-1]
    host = MemoryCodeHost(clock=lambda: NOW)
    results = _run(tmp_path, host, dry_run=dry_run, d=_decision(**fixture))
    assert secret not in json.dumps([host.issues, host.comments, results])
    assert secret not in json.dumps(Outbox.at(tmp_path / "s").entries())
    assert not any(secret in p.read_text() for p in (tmp_path / "run").rglob("*.json"))


def test_lrg_ac1_credential_shaped_refuses_the_string_types_and_no_other() -> None:  # LRG-AC1, LRG-AC3
    for kind in ("id", "enum", "model name", "tool name", "engine text", "package text", "path"):
        for value in CREDENTIALS:
            assert report_fields.admit(kind, value, frozenset({value}), frozenset({value})) is None, (kind, value)
        for run in (NINETEEN, TWENTY):  # only an id is checked against the names the run declares; a path, against its places
            assert report_fields.admit(kind, run, frozenset({run}) if kind == "id" else frozenset(),
                                       frozenset({run}) if kind == "path" else None) == run
    assert report_fields.credential_shaped("abc123def456ghi789jk")
    assert not report_fields.credential_shaped(TWENTY)
    assert not report_fields.credential_shaped("claude-opus-4-5")


@pytest.mark.parametrize("dry_run", [False, True])
def test_lrg_ac3_a_commit_hash_a_version_and_a_time_are_filed(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, dry_run: bool) -> None:  # LRG-AC3
    commit = "0123456789abcdef0123456789abcdef01234567"
    inject(monkeypatch, "body", "run", "request_digest", commit)
    host = MemoryCodeHost(clock=lambda: NOW)
    assert [r["op"] for r in _run(tmp_path, host, dry_run=dry_run)] == ["would_file" if dry_run else "filed"]
    for field, section, value in (("python", "environment", "3.11.9"), ("started", "run", "2026-11-24T12:00:00Z"),
                                  ("exit_code", "run", 3)):
        c = report_gate.Collector(names=frozenset())
        c.emit(section, field, value)
        assert report_gate.check(c) is None


@pytest.mark.parametrize("dry_run", [False, True])
def test_lrg_ac3_forty_letters_and_digits_with_a_letter_after_f_in_a_digest_is_in_no_report(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, dry_run: bool) -> None:  # LRG-AC3
    value = "0123456789abcdefg123456789abcdefg1234567"
    assert len(value) == 40
    inject(monkeypatch, "body", "run", "request_digest", value)
    host = MemoryCodeHost(clock=lambda: NOW)
    _refused(_run(tmp_path, host, dry_run=dry_run), "refused_value", "request_digest", "run", value)
    _nothing_left(tmp_path, host)


@pytest.mark.parametrize("dry_run", [False, True])
def test_lrg_ac2_two_words_in_an_enum_field_withhold_the_report(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, dry_run: bool) -> None:  # LRG-AC2, SEC-AC11
    inject(monkeypatch, "body", "run log", "record_kind", "two words")
    host = MemoryCodeHost(clock=lambda: NOW)
    _refused(_run(tmp_path, host, dry_run=dry_run), "refused_value", "record_kind", "run log", "two words")
    _nothing_left(tmp_path, host)


@pytest.mark.parametrize("dry_run", [False, True])
def test_lrg_ac2_an_undeclared_field_withholds_the_report(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, dry_run: bool) -> None:  # LRG-AC2, LRF-AC4, SEC-AC11
    inject(monkeypatch, "body", "summary", "judge_answer", "the judge said hello")
    host = MemoryCodeHost(clock=lambda: NOW)
    _refused(_run(tmp_path, host, dry_run=dry_run), "undeclared_field", "judge_answer", "summary", "hello")
    _nothing_left(tmp_path, host)


@pytest.mark.parametrize("dry_run", [False, True])
def test_lrg_ac2_a_comment_with_a_refused_value_leaves_no_comment(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, dry_run: bool) -> None:  # LRG-AC2, SEC-AC11
    host = MemoryCodeHost(clock=lambda: NOW)
    d = _decision()
    seed(host, d)
    inject(monkeypatch, "comment_body", "comment", "cause_detail", CREDENTIALS[1], names=(CREDENTIALS[1],))
    _refused(_run(tmp_path, host, dry_run=dry_run, d=d), "refused_value", "cause_detail", "comment", CREDENTIALS[1])
    _nothing_left(tmp_path, host, issues=1)


@pytest.mark.parametrize("dry_run", [False, True])
@pytest.mark.parametrize(("op", "field", "value"), [("undeclared_field", "judge_answer", "hello"),
                                                    ("refused_value", "cause_detail", CREDENTIALS[2])])
def test_lrg_ac2_a_value_only_the_comment_of_a_create_carries_withholds_the_issue(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, op: str, field: str, value: str,
        dry_run: bool) -> None:  # LRG-AC2, ISS-B16
    inject(monkeypatch, "comment_body", "comment", field, value, names=(value,))
    host = MemoryCodeHost(clock=lambda: NOW)
    _refused(_run(tmp_path, host, dry_run=dry_run), op, field, "comment", value)
    _nothing_left(tmp_path, host)


def test_lrf_ac4_a_report_whose_values_all_pass_is_filed_with_no_refusal_record(tmp_path: Path) -> None:  # LRG-AC2
    host = MemoryCodeHost(clock=lambda: NOW)
    results = _run(tmp_path, host, dry_run=False)
    assert [r["op"] for r in results] == ["filed"] and len(host.issues) == 1
    again = _run(tmp_path, host, dry_run=False)  # the comment path of the same cause
    assert not [r for r in again if r["op"] in ("refused_value", "undeclared_field")]


def test_lrg_ac2_the_gate_names_the_first_problem_in_report_order() -> None:  # LRG-AC2
    c = report_gate.Collector(names=frozenset({"draft"}))
    c.emit("summary", "unit", "draft")
    c.emit("summary", "class", "two words")
    c.emit("summary", "judge_answer", "x")
    assert report_gate.check(c) == ("refused_value", "class", "summary")
    c = report_gate.Collector(names=frozenset())
    c.emit("summary", "judge_answer", "x")
    assert report_gate.check(c) == ("undeclared_field", "judge_answer", "summary")
    assert report_gate.check(report_gate.Collector(names=frozenset())) is None


@pytest.mark.parametrize("dry_run", [False, True])
def test_lrg_ac1_an_undeclared_field_with_a_credential_shape_is_withheld_as_undeclared_field(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, dry_run: bool) -> None:  # LRG-AC1, LRF-AC4
    inject(monkeypatch, "body", "summary", "judge_answer", CREDENTIALS[0], names=(CREDENTIALS[0],))
    host = MemoryCodeHost(clock=lambda: NOW)
    _refused(_run(tmp_path, host, dry_run=dry_run), "undeclared_field", "judge_answer", "summary", CREDENTIALS[0])
    _nothing_left(tmp_path, host)


@pytest.mark.parametrize("kind", list(SLOTS))
@pytest.mark.parametrize("value", CREDENTIALS)
def test_lrg_ac2_a_credential_shape_in_each_string_type_is_refused_by_the_gate(kind: str, value: str) -> None:
    # LRG-AC2
    section, field = SLOTS[kind]
    c = report_gate.Collector(names=frozenset({value}))
    c.emit(section, field, value)
    assert report_gate.check(c) == ("refused_value", field, section)


def test_lrg_ac3_a_commit_hash_in_a_digest_a_version_and_a_time_is_written() -> None:  # LRG-AC3
    commit = "0123456789abcdef0123456789abcdef01234567"
    for section, field, value in (("run", "request_digest", commit), ("environment", "python", commit),
                                  ("run", "started", "2026-11-24T12:00:00Z")):
        c = report_gate.Collector(names=frozenset())
        c.emit(section, field, value)
        assert report_gate.check(c) is None, field


def test_lrg_ac1_the_os_value_is_an_enum_word_and_the_release_a_version() -> None:  # LRG-AC1, LRF-AC1
    assert report_fields.FIELDS[("environment", "os")] == "enum"
    assert report_fields.FIELDS[("environment", "os_release")] == "version"


@pytest.mark.parametrize("part", ["title", "labels", "body", "comment"])
def test_lrg_ac1_a_credential_shape_in_built_text_is_refused_with_its_section_and_no_value(part: str) -> None:
    # LRG-AC1, LRG-AC2
    text = {"title": "t", "labels": "x", "body": "plain words", "comment": "more words"}
    c = report_gate.Collector(names=frozenset())
    ok = report_gate.check(c, text)
    assert ok is None
    text[part] = f"words {CREDENTIALS[2]} words"
    got = report_gate.check(c, text)
    assert got is not None and got[0] == "refused_value" and got[2] == part
    assert CREDENTIALS[2] not in json.dumps(got)
    text[part] = "a commit 0123456789abcdef0123456789abcdef01234567 here"  # a digest-form word is exempt (LRG-B3)
    assert report_gate.check(c, text) is None


@pytest.mark.parametrize("dry_run", [False, True])
def test_lrg_ac1_a_credential_shape_in_the_built_body_withholds_the_report(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, dry_run: bool) -> None:  # LRG-AC1
    real = filing.body

    def leaking(*args: Any, **kw: Any) -> str:
        return real(*args, **kw) + f"\nleak {CREDENTIALS[1]}\n"

    monkeypatch.setattr(filing, "body", leaking)
    host = MemoryCodeHost(clock=lambda: NOW)
    results = _run(tmp_path, host, dry_run=dry_run)
    (rec,) = results
    assert rec["op"] == "refused_value" and rec["section"] == "body"
    assert CREDENTIALS[1] not in json.dumps(results)
    _nothing_left(tmp_path, host)


def test_lrg_ac2_an_id_the_set_of_names_lacks_is_refused_and_one_it_names_passes() -> None:  # LRG-AC2, LRF-B3
    c = report_gate.Collector(names=frozenset({"draft"}))
    c.emit("summary", "unit", "draft")
    assert report_gate.check(c) is None
    c = report_gate.Collector(names=frozenset({"draft"}))
    c.emit("summary", "unit", "other")  # the writer's own value is no name
    assert report_gate.check(c) == ("refused_value", "unit", "summary")
