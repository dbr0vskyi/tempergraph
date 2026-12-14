"""The declared type of each field describes what is written (LRF-AC1; task l1b2, AC 4).

`## Environment` and `## Run` of a built issue and comment: the operating system is two fields (`os` an `enum`, its
release a `version`), `python` is a `version`, the cause keys are `digest`, and the facts of a pause and the attempts
per unit are fields of the type of the value each holds."""

from __future__ import annotations

import platform
import re
from pathlib import Path
from typing import Any

from tempergraph.improve import filing, issue_context, report_fields, report_sets

from .test_loop_report_fields import FACTS, _candidate, _file_twice, _finding_for, _records

FACT_FIELDS = {"pause": "fact_pause", "unit": "fact_unit", "decision": "fact_decision",
               "operator_reason": "fact_operator_reason", "caller": "fact_caller", "ruling": "fact_ruling",
               "feedback": "fact_feedback", "touch": "fact_touch", "workspace": "fact_workspace",
               "next_gate": "fact_next_gate"}


def _section(body: str, heading: str) -> list[str]:
    after = body.split(f"## {heading}\n", 1)[1]
    return after.split("\n## ", 1)[0].rstrip("\n").splitlines()


def _rows(lines: list[str]) -> dict[str, str]:
    out: dict[str, str] = {}
    for ln in lines:
        m = re.match(r"- (.+?): (.*)$", ln)
        if m:
            out[m.group(1)] = m.group(2)
    return out


def _built(tmp_path: Path) -> tuple[Any, str, str]:
    f = _finding_for("judge_blocked:c1", failed=[])
    cand = _candidate(f, facts={**FACTS, "unit": "draft"})
    got = _file_twice(tmp_path, cand, [])
    assert got is not None
    return cand, got[0], got[1]


def _names(cand: Any) -> frozenset[str]:
    return issue_context.names_of(cand.records, cand.declared, findings=[cand.finding], units=["draft"])


def test_lrf_ac1_the_table_declares_what_the_writers_write() -> None:  # LRF-AC1
    t = report_fields.FIELDS
    assert t[("environment", "os")] == "enum" and t[("environment", "os_release")] == "version"
    assert t[("environment", "python")] == "version" and t[("environment", "arch")] == "enum"
    assert t[("summary", "hidden_cause_key")] == "digest" and t[("fingerprint", "cause_key")] == "digest"
    assert ("run", "facts") not in t and ("run", "attempts") not in t
    for name in FACT_FIELDS.values():
        assert t[("run", name)] == ("id" if name == "fact_unit" else "enum"), name
    assert t[("run", "attempt_unit")] == "id" and t[("run", "attempt_count")] == "number"


def test_lrf_ac1_the_machine_is_two_fields_each_of_its_declared_type(tmp_path: Path) -> None:  # LRF-AC1
    cand, issue, comment = _built(tmp_path)
    labels = {k: n for k, n in filing.ENV_NAMES}
    assert labels["os"] == "OS" and labels["os_release"] == "OS release"
    for body in (issue, comment):
        env = _rows(_section(body, "Environment"))
        os_word = env["OS"].strip("`")
        assert os_word == platform.system() and " " not in os_word  # the old joined value is gone
        assert report_fields.admit(report_fields.FIELDS[("environment", "os")], os_word,
                                   allowed=report_sets.machine_words()) == os_word
        release = env["OS release"].strip("`")
        assert release == platform.release()
        assert report_fields.admit(report_fields.FIELDS[("environment", "os_release")], release) == release
        py = env["Python"].strip("`")
        assert py == platform.python_version()
        assert report_fields.admit(report_fields.FIELDS[("environment", "python")], py) == py
        arch = env["Architecture"].strip("`")
        assert report_fields.admit(report_fields.FIELDS[("environment", "arch")], arch,
                                   allowed=report_sets.machine_words()) == arch


def test_lrf_ac1_the_cause_keys_are_digests_of_sixteen_hexadecimal_digits(tmp_path: Path) -> None:  # LRF-AC1
    cand, issue, comment = _built(tmp_path)
    key = filing.cause_key(cand.finding)
    assert re.fullmatch(r"[0-9a-f]{16}", key)
    assert f"<!-- tempergraph:cause={key} -->" in issue and f"Cause key `{key}`." in issue
    assert report_fields.admit("digest", key) == key
    assert comment  # the comment holds no cause key; its marker is a digest of the fingerprint


def test_lrf_ac1_each_fact_of_a_pause_is_a_value_of_its_fields_type(tmp_path: Path) -> None:  # LRF-AC1
    cand, issue, comment = _built(tmp_path)
    names = _names(cand)
    for body in (issue, comment):
        run = _rows(_section(body, "Run"))
        facts = run["What answered the pause"].strip("`")
        pairs = dict(w.split("=", 1) for w in facts.split())
        assert pairs, facts
        assert set(pairs) <= set(FACT_FIELDS), pairs
        for key, value in pairs.items():
            kind = report_fields.FIELDS[("run", FACT_FIELDS[key])]
            for word in value.split(","):
                assert report_fields.admit(kind, word, names) == word, (key, word)
        assert pairs["unit"] == "draft" and report_fields.FIELDS[("run", "fact_unit")] == "id"


def test_lrf_ac1_each_units_attempt_count_is_a_number_under_an_id(tmp_path: Path) -> None:  # LRF-AC1
    cand, issue, comment = _built(tmp_path)
    names = _names(cand)
    for body in (issue, comment):
        run = _rows(_section(body, "Run"))
        entries = [e.strip() for e in run["Attempts per unit"].split(", ")]
        assert entries
        for e in entries:
            unit, count = e.rsplit(" ", 1)
            unit = unit.strip("`")
            assert report_fields.admit(report_fields.FIELDS[("run", "attempt_unit")], unit, names) == unit
            assert report_fields.admit(report_fields.FIELDS[("run", "attempt_count")], int(count)) == int(count)


def test_lrf_ac1_the_context_holds_the_machine_as_two_values() -> None:  # LRF-AC1
    f = _finding_for("judge_blocked:c1", failed=[])
    cand = _candidate(f)
    ctx = issue_context.build(_records(), [cand.finding], facts={**FACTS, "unit": "draft"}, declared=cand.declared)
    env = ctx["environment"]
    assert "os_release" in env and " " not in env["os"]
    assert platform.python_version() == env["python"]
