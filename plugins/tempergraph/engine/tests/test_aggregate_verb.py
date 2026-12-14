"""Tests of the verb `aggregate` (spec RSA-B2, RSA-B19, RSA-B20; PRR-B1 to PRR-B14; CLI-B7, CLI-B14, CLI-B15).

The file-level tests call the verb as `main(["aggregate", ...])`. Each keeps its criterion id in its name or comment; the tests of the task
carry `AC <n>` of ss4.
"""

from __future__ import annotations

import importlib
import io
import json
import re
import socket
import time
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest

from tempergraph.cli.main import HELP_GROUPS, VERBS, main
from tempergraph.constants import RESERVED_VERBS
from tempergraph.observe.run_aggregate import FORMAT_WORDS

from .fixtures.published_rows import COMMIT, MISSING, at, fixture_rows, make_row, write_rows

DATE_TIME = re.compile(r"\d{4}-\d{2}-\d{2}T")
SECRET = "SECRET-7f3a"


def aggregate(*argv: str, cwd: Path | None = None) -> tuple[int, str, str]:
    """Run `tempergraph aggregate ...`; return the exit code, standard output and standard error."""
    out, err = io.StringIO(), io.StringIO()
    code = main(["aggregate", *argv], cwd=cwd, out=out, err=err)
    return code, out.getvalue(), err.getvalue()


def strings_of(node: Any) -> Iterator[str]:
    """Every string of a JSON document: each key and each string value."""
    if isinstance(node, dict):
        for key, value in node.items():
            yield key
            yield from strings_of(value)
    elif isinstance(node, list):
        for item in node:
            yield from strings_of(item)
    elif isinstance(node, str):
        yield node


def row_values(rows: list[dict[str, Any]]) -> set[str]:
    """The values of the rows that may appear in a file: versions, steps, causes, times."""
    values: set[str] = set()
    for row in rows:
        values.update({row["engine_version"], row["workflow_version"], row["ended_at"]})
        answered = row.get("answered")
        if answered:
            values.update({answered["cause"], answered["decision"], answered["unit"]})
        values.update(row.get("by_unit", {}))
        for budget in row.get("budgets", []):
            values.update({budget["unit"], budget["counter"]})
    return values


# AC 1 (and RSA-AC1): the same rows, in any order, give the same bytes; each time is a row's end time
def test_rsa_ac1_ac1_same_rows_same_bytes_in_any_order(tmp_path: Path) -> None:
    rows = fixture_rows()
    first = write_rows(tmp_path / "a.jsonl", rows)
    reverse = write_rows(tmp_path / "b.jsonl", list(reversed(rows)))
    out1, out2, out3 = (tmp_path / n for n in ("o1.json", "o2.json", "o3.json"))
    assert aggregate(str(first), "--out", str(out1))[0] == 0
    assert aggregate(str(first), "--out", str(out2))[0] == 0
    assert aggregate(str(reverse), "--out", str(out3))[0] == 0
    assert out1.read_bytes() == out2.read_bytes() == out3.read_bytes()
    assert out1.read_bytes().endswith(b"\n")
    # every time in the file is the end time of a row
    ended = {r["ended_at"] for r in rows}
    times = [s for s in strings_of(json.loads(out1.read_text())) if DATE_TIME.match(s)]
    assert times and set(times) <= ended
    # one row more changes the file
    more = write_rows(tmp_path / "c.jsonl", [*rows, make_row("m3", "wf/new", 0, ended_at=at(16))])
    out4 = tmp_path / "o4.json"
    assert aggregate(str(more), "--out", str(out4))[0] == 0
    assert out4.read_bytes() != out1.read_bytes()


# PRR-AC2 (and AC 1): a marker in a field the reader does not read changes nothing
def test_prr_ac2_marker_in_an_unread_field_gives_the_same_bytes(tmp_path: Path) -> None:
    marker = "MARKER-7f3a"
    plain = write_rows(tmp_path / "a.jsonl", fixture_rows())
    marked_rows = [{**r, "note": marker, "tokens": {"x": marker}} for r in fixture_rows()]
    marked = write_rows(tmp_path / "b.jsonl", marked_rows)
    out_a, out_b = tmp_path / "a.json", tmp_path / "b.json"
    assert aggregate(str(plain), "--out", str(out_a), "--commit", COMMIT)[0] == 0
    assert aggregate(str(marked), "--out", str(out_b), "--commit", COMMIT)[0] == 0
    assert out_a.read_bytes() == out_b.read_bytes()
    assert marker not in out_b.read_text()


# RSA-AC2 and RSA-B2 (and AC 1): no network, run store, home or clock is reached; the date read from
# `datetime.now` is another day, so the file would differ if the build read the clock
def test_rsa_ac2_ac1_nothing_but_the_rows_is_read(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cli_main = importlib.import_module("tempergraph.cli.main")
    run_aggregate = importlib.import_module("tempergraph.observe.run_aggregate")
    published_rows = importlib.import_module("tempergraph.observe.published_rows")

    class OtherDay(datetime):
        @classmethod
        def now(cls, tz: Any = None) -> OtherDay:  # type: ignore[override]
            return cls(2031, 7, 9, 12, 0, 0, tzinfo=tz)

        @classmethod
        def utcnow(cls) -> OtherDay:  # type: ignore[override]
            return cls(2031, 7, 9, 12, 0, 0)

    src = write_rows(tmp_path / "rows.jsonl", fixture_rows())
    plain = tmp_path / "plain.json"
    assert aggregate(str(src), "--out", str(plain), "--commit", COMMIT)[0] == 0

    def unreachable(*_args: Any, **_kwargs: Any) -> Any:
        raise AssertionError("the verb reached for the network, the run store, the home or the clock")

    gone = tmp_path / "no-such-folder"
    out = tmp_path / "patched.json"
    with monkeypatch.context() as patch:
        patch.setenv("TEMPERGRAPH_HOME", str(gone))
        patch.setenv("HOME", str(gone))
        patch.setattr(cli_main, "from_registry", unreachable)
        patch.setattr(socket, "getaddrinfo", unreachable)
        patch.setattr(socket, "socket", unreachable)
        patch.setattr(time, "time", unreachable)
        patch.setattr(time, "localtime", unreachable)
        patch.setattr(run_aggregate, "datetime", OtherDay)
        patch.setattr(published_rows, "datetime", OtherDay)
        assert aggregate(str(src), "--out", str(out), "--commit", COMMIT)[0] == 0
    assert out.read_bytes() == plain.read_bytes()
    assert not gone.exists()


# RSA-AC11 (and AC 1): every string is a word of the format, the commit id or a value the rows hold
def test_rsa_ac11_ac1_every_string_is_a_format_word_the_commit_or_a_row_value(tmp_path: Path) -> None:
    rows = [
        {**r, "machine": f"secret-machine-{r['machine']}", "thread_id": f"secret/{r['thread_id']}", "note": SECRET}
        for r in fixture_rows()
    ]
    out = tmp_path / "out.json"
    code, _, _ = aggregate(str(write_rows(tmp_path / "r.jsonl", rows)), "--out", str(out), "--commit", COMMIT)
    assert code == 0
    allowed = set(FORMAT_WORDS) | {COMMIT} | row_values(rows)
    found = set(strings_of(json.loads(out.read_text())))
    assert found - allowed == set()
    assert not any("secret" in s or SECRET in s for s in found)
    assert "m1" not in found and "m2" not in found and "wf/t1" not in found


# RSA-AC12 (and AC 1): the file states its format, rule set, rows read, segments counted and commit id
def test_rsa_ac12_ac1_file_names_its_format_rules_and_source(tmp_path: Path) -> None:
    row = make_row()
    src = write_rows(tmp_path / "r.jsonl", [row, dict(row), make_row(segment=1, ended_at=at(11)),
                                            make_row(thread="wf/t2"), make_row(machine="m2")])
    out = tmp_path / "out.json"
    assert aggregate(str(src), "--out", str(out), "--commit", COMMIT)[0] == 0
    doc = json.loads(out.read_text())
    assert doc["format"] == {"name": "tempergraph-run-stats", "version": 2}
    assert doc["rule_set"] == "thread-first-segment-v2"
    assert doc["rules_document"] == "run-stats-counting-rules.md"
    assert doc["source"] == {"rows_read": 5, "segments_counted": 4, "commit": COMMIT}


def test_rsa_ac12_ac1_no_commit_given_is_stated(tmp_path: Path) -> None:
    out = tmp_path / "out.json"
    assert aggregate(str(write_rows(tmp_path / "r.jsonl", [make_row()])), "--out", str(out))[0] == 0
    assert json.loads(out.read_text())["source"]["commit"] is None


# RSA-AC17 and RSA-B21: an --out that cannot be written is refused with exit 2, one line, no file
@pytest.mark.parametrize("case", ["below_a_file", "existing_folder"])
def test_rsa_ac17_rsa_b21_unwritable_out_is_refused(tmp_path: Path, case: str) -> None:  # AC 1
    src = write_rows(tmp_path / "r.jsonl", [make_row()])
    if case == "below_a_file":
        blocker = tmp_path / "blocker"
        blocker.write_text("x", encoding="utf-8")
        out = blocker / "deep" / "out.json"
    else:
        out = tmp_path / "folder"
        out.mkdir()
    code, stdout, stderr = aggregate(str(src), "--out", str(out))
    assert code == 2
    assert stdout == ""
    assert "Traceback" not in stderr
    lines = stderr.splitlines()
    assert len(lines) == 1
    assert lines[0].startswith("tempergraph: refused:")
    assert str(out) in lines[0]
    assert "Error" in lines[0]
    assert not list(tmp_path.rglob(".aggregate-*.tmp"))
    if case == "below_a_file":
        assert blocker.read_text(encoding="utf-8") == "x"
    else:
        assert out.is_dir() and not list(out.iterdir())


def test_rsa_ac17_rsa_b21_writable_out_in_a_new_folder_still_writes(tmp_path: Path) -> None:
    src = write_rows(tmp_path / "r.jsonl", [make_row()])
    out = tmp_path / "new" / "out.json"
    code, stdout, stderr = aggregate(str(src), "--out", str(out))
    assert code == 0, stderr
    assert stdout == "" and out.is_file()


# RSA-AC12 and RSA-B18: a commit id that is empty or not hexadecimal is refused with exit 2, no output, no file
@pytest.mark.parametrize("bad", ["main", "", "abc/def", "12g4"])
def test_rsa_ac12_rsa_b18_commit_that_is_not_hexadecimal_is_refused(tmp_path: Path, bad: str) -> None:  # AC 3
    src = write_rows(tmp_path / "r.jsonl", [make_row()])
    out = tmp_path / "out.json"
    code, stdout, stderr = aggregate(str(src), "--out", str(out), "--commit", bad)
    assert code == 2
    assert stdout == ""
    assert "refused" in stderr
    assert not out.exists()


# CLI-AC8 (and AC 5): the standard output text equals the bytes of the file; --out makes its folder;
# the document carries `format` and no `schema_version`
def test_cli_ac8_ac5_stdout_text_equals_the_out_file_bytes(tmp_path: Path) -> None:
    src = write_rows(tmp_path / "r.jsonl", fixture_rows())
    out = tmp_path / "deep" / "folder" / "out.json"
    code, stdout, stderr = aggregate(str(src), "--out", str(out), "--commit", COMMIT)
    assert code == 0, stderr
    assert stdout == ""
    assert out.is_file()
    code, text, _ = aggregate(str(src), "--commit", COMMIT)
    assert code == 0
    assert text == out.read_bytes().decode("utf-8")
    doc = json.loads(text)
    assert "format" in doc and "schema_version" not in doc
    assert doc["groups"]["all_runs"]["runs"] == 5


def store_snapshot(root: Path) -> dict[str, tuple[bytes, int]]:
    """Every path under the store with its bytes and modification time (folders: no bytes)."""
    snapshot: dict[str, tuple[bytes, int]] = {}
    for path in sorted(root.rglob("*")):
        data = path.read_bytes() if path.is_file() else b""
        snapshot[str(path.relative_to(root))] = (data, path.stat().st_mtime_ns)
    return snapshot


# RSA-AC14 (and AC 1): --out in a new folder writes the file and nothing to standard output; no --out
# writes the same JSON text to standard output; no file of a fixture run store changes
def test_rsa_ac14_ac1_file_or_standard_output_and_the_run_store_is_left_unchanged(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = tmp_path / "home"
    (store / "runs" / "wf" / "t1").mkdir(parents=True)
    (store / "runs" / "wf" / "t1" / "record.json").write_text('{"exit": 0}\n', encoding="utf-8")
    (store / "state" / "ledger").mkdir(parents=True)
    (store / "state" / "ledger" / "events.jsonl").write_text('{"event": "start"}\n', encoding="utf-8")
    (store / "empty-folder").mkdir()
    before = store_snapshot(store)
    assert len(before) >= 6
    monkeypatch.setenv("TEMPERGRAPH_HOME", str(store))
    monkeypatch.setenv("HOME", str(store))
    src = write_rows(tmp_path / "rows.jsonl", fixture_rows())
    out = tmp_path / "new" / "folder" / "stats.json"

    code, stdout, stderr = aggregate(str(src), "--out", str(out), "--commit", COMMIT)
    assert code == 0, stderr
    assert stdout == ""
    assert out.is_file()
    code, text, stderr = aggregate(str(src), "--commit", COMMIT)
    assert code == 0, stderr
    assert text == out.read_text(encoding="utf-8")
    assert json.loads(text)["groups"]["all_runs"]["runs"] == 5
    assert store_snapshot(store) == before
    # a refusal leaves the store unchanged as well
    assert aggregate(str(tmp_path / "nowhere.jsonl"))[0] == 2
    assert store_snapshot(store) == before


def test_cli_ac8_ac5_relative_paths_resolve_against_the_working_folder(tmp_path: Path) -> None:
    write_rows(tmp_path / "rows.jsonl", [make_row()])
    code, _, stderr = aggregate("rows.jsonl", "--out", "made/out.json", cwd=tmp_path)
    assert code == 0, stderr
    assert json.loads((tmp_path / "made" / "out.json").read_text())["groups"]["all_runs"]["runs"] == 1


# AC 3 (and PRR-AC7): a refusal writes no file, keeps an existing file's bytes and prints nothing to stdout
def test_ac3_command_line_refusal_writes_nothing_and_exits_2(tmp_path: Path) -> None:
    bad = write_rows(tmp_path / "bad.jsonl", [make_row(schema_version=9)])
    out = tmp_path / "deep" / "out.json"
    code, stdout, stderr = aggregate(str(bad), "--out", str(out))
    assert code == 2
    assert stdout == ""
    assert "schema_version" in stderr and "line 1" in stderr
    assert not out.parent.exists()


def test_ac3_existing_output_keeps_its_bytes_on_refusal(tmp_path: Path) -> None:
    out = tmp_path / "stats.json"
    out.write_bytes(b"old bytes\n")
    src = write_rows(tmp_path / "r.jsonl", [make_row(schema_version=2)])
    assert aggregate(str(src), "--out", str(out))[0] == 2
    assert out.read_bytes() == b"old bytes\n"


# PRR-AC7 and AC 3: two refused rows are both reported by line and field, with no text of the row
def test_ac3_two_bad_rows_are_reported_by_line_and_field_with_no_row_text(tmp_path: Path) -> None:
    secret_thread = "SECRET-thread/../../etc"
    rows = [
        make_row("SECRET-machine", secret_thread, 4, ended_at=MISSING),
        make_row("m1", "wf/ok", 0, schema_version=7),
        make_row("m1", "wf/dup", 0),
        make_row("m1", "wf/dup", 0, ended_at="2026-01-01T11:00:00.000Z"),
        make_row("m1", "wf/step", 0, by_unit={"SECRET-step" + "x" * 80: {}}),
    ]
    src = write_rows(tmp_path / "r.jsonl", rows)
    out = tmp_path / "o.json"
    code, stdout, stderr = aggregate(str(src), "--out", str(out))
    assert code == 2
    assert stdout == ""
    assert "line 1" in stderr and "ended_at" in stderr
    assert "line 2" in stderr and "schema_version" in stderr
    assert "line 4" in stderr and "line 5" in stderr
    assert "SECRET" not in stderr and "m1" not in stderr and "wf/" not in stderr
    assert not out.exists()


# AC 3 (and PRR-AC7): a source that gives no row, a checkout with no rows file, a missing source
def test_ac3_source_without_rows_is_refused(tmp_path: Path) -> None:
    empty = tmp_path / "empty.jsonl"
    empty.write_text("\n\n", encoding="utf-8")
    out = tmp_path / "stats.json"
    code, _, stderr = aggregate(str(empty), "--out", str(out))
    assert code == 2
    assert "no rows" in stderr
    assert not out.exists()


def test_ac3_checkout_without_rows_file_is_refused(tmp_path: Path) -> None:
    checkout = tmp_path / "checkout"
    checkout.mkdir()
    out = tmp_path / "stats.json"
    code, _, stderr = aggregate(str(checkout), "--out", str(out))
    assert code == 2
    assert "runs.jsonl" in stderr
    assert not out.exists()


def test_ac3_missing_source_is_refused(tmp_path: Path) -> None:
    out = tmp_path / "stats.json"
    assert aggregate(str(tmp_path / "nowhere.jsonl"), "--out", str(out))[0] == 2
    assert not out.exists()


# PRR-AC5 (and AC 3): a row with no end time, a null thread id or exit code 4 with no reason is refused
# and the fact is named; exit code 0 with no reason is read; a null cost is read as unmeasured
@pytest.mark.parametrize(
    ("over", "fact"),
    [
        ({"ended_at": MISSING}, "ended_at"),
        ({"thread_id": None}, "thread_id"),
        ({"exit_code": 4, "reason": MISSING}, "reason"),
    ],
)
def test_prr_ac5_ac3_refused_row_names_its_fact(tmp_path: Path, over: dict[str, Any], fact: str) -> None:
    src = write_rows(tmp_path / "r.jsonl", [make_row(**over)])
    out = tmp_path / "out.json"
    code, stdout, stderr = aggregate(str(src), "--out", str(out))
    assert code == 2
    assert stdout == ""
    assert "line 1" in stderr and fact in stderr
    assert not out.exists()


def test_prr_ac5_exit_0_without_reason_and_null_cost_are_read(tmp_path: Path) -> None:
    src = write_rows(
        tmp_path / "r.jsonl",
        [make_row(exit_code=0, reason=MISSING, estimated_cost_usd=None, reported_cost_usd=None)],
    )
    out = tmp_path / "out.json"
    code, _, stderr = aggregate(str(src), "--out", str(out))
    assert code == 0, stderr
    assert json.loads(out.read_text())["groups"]["all_runs"]["runs"] == 1


# PRR-AC8 (and AC 3): a path that does not exist, a folder without accumulated/runs.jsonl, a rows file of
# blank lines only, a line that is not JSON and a JSON array are each refused with exit 2, nothing on
# standard output, a line number for the two line cases, and no file (nor its folder) written
@pytest.mark.parametrize(
    "case", ["missing_path", "folder_without_rows", "blank_lines_only", "not_json", "json_array", "deeply_nested"]
)
def test_prr_ac8_ac3_refused_source_exits_2_and_writes_nothing(tmp_path: Path, case: str) -> None:
    out = tmp_path / "deep" / "stats.json"
    if case == "missing_path":
        source = tmp_path / "nowhere.jsonl"
    elif case == "folder_without_rows":
        source = tmp_path / "checkout"
        source.mkdir()
    elif case == "blank_lines_only":
        source = tmp_path / "blank.jsonl"
        source.write_text("\n  \n\n", encoding="utf-8")
    elif case == "not_json":
        source = tmp_path / "text.jsonl"
        source.write_text("this line is not json\n", encoding="utf-8")
    elif case == "deeply_nested":
        source = tmp_path / "nested.jsonl"
        source.write_text("[" * 100_000 + "\n", encoding="utf-8")
    else:
        source = tmp_path / "array.jsonl"
        source.write_text("[1, 2]\n", encoding="utf-8")
    code, stdout, stderr = aggregate(str(source), "--out", str(out))
    assert code == 2
    assert stdout == ""
    assert "refused" in stderr
    if case in ("not_json", "json_array", "deeply_nested"):
        assert "line 1" in stderr
    assert not out.exists()
    assert not out.parent.exists()


# PRR-AC8 (and AC 3): a blank line between two valid rows is skipped: exit 0 and two runs
def test_prr_ac8_ac3_blank_line_between_two_rows_is_not_a_problem(tmp_path: Path) -> None:
    rows = [make_row(), make_row(thread="wf/t2")]
    src = write_rows(tmp_path / "r.jsonl", rows, raw=[json.dumps(rows[0]), "", json.dumps(rows[1])])
    out = tmp_path / "stats.json"
    code, _, stderr = aggregate(str(src), "--out", str(out))
    assert code == 0, stderr
    assert json.loads(out.read_text())["groups"]["all_runs"]["runs"] == 2


# AC 5 (and CLI-AC3, CLI-AC17): `aggregate` is a verb, a reserved word, in exactly one help group,
# and its help names the source, --out and --commit
def test_ac5_cli_ac3_cli_ac17_aggregate_is_registered_and_grouped() -> None:
    assert "aggregate" in VERBS
    assert "aggregate" in RESERVED_VERBS
    groups = [verbs for _, verbs in HELP_GROUPS if "aggregate" in verbs]
    assert len(groups) == 1
    assert sum("aggregate" in verbs for _, verbs in HELP_GROUPS) == 1


def test_ac5_cli_ac3_aggregate_help_describes_its_arguments(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["aggregate", "--help"]) == 0
    text = capsys.readouterr().out
    for word in ("source", "--out", "--commit"):
        assert word in text, word
    assert main(["--help"]) == 0
    assert "aggregate" in capsys.readouterr().out
