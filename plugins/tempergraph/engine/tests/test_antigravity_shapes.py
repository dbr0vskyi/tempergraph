"""The table of `agy` shapes and the fixtures it names (EAG-AC3; privacy: AC 6).

Reads `tests/fixtures/agy/README.md` and every fixture file beside it. A small
classifier here says which shapes a line shows, so a later probe corrects one
row of the table and the lines that rest on it; the last test of the table half
holds the parser to the table.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest

AGY = Path(__file__).parent / "fixtures" / "agy"
README = AGY / "README.md"

OBSERVED_KEYS = {
    "init_event",
    "step_update_event",
    "result_event",
    "init_model",
    "init_no_model",
    "tools_init_set",
    "conv_id_init",
    "conv_id_step",
    "conv_id_result",
    "conv_id_empty",
    "state_active",
    "state_done",
    "state_error",
    "step_types_observed",
    "tool_name_stream_set",
    "tool_error_type",
    "text_delta",
    "usage_keys",
    "usage_cumulative",
    "soft_denial",
    "deny_rule",
    "error_string",
    "plain_json_form",
    "structured_output",
    "plain_text_output",
    "error_quota",
    "step_type_error_message",
}
ASSUMED_KEYS = {
    "result_timeout",
    "result_cancelled_interrupted",
    "error_object",
    "usage_not_object",
    "error_auth",
    "event_hook",
    "event_retry",
    "step_subagent",
    "step_system_message",
    "state_unseen",
    "event_unseen",
    "tool_name_unmapped",
    "text_delta_not_string",
    "bad_empty",
    "bad_not_json",
    "bad_not_object",
    "bad_no_event",
    "bad_canary",
}

STREAM_TOOLS = {"read_file", "write_file", "run_command"}
INIT_TOOLS = {"view_file", "write_to_file", "run_command"}
OBSERVED_STEP_TYPES = {"user_input", "agent_response", "tool", "finish"}
PLAIN_TEXT_LINE = "<text>"  # the one stream line of scenario 13: the tool answered in plain text


def _files(folder: str) -> list[Path]:
    return sorted(p for p in (AGY / folder).iterdir() if p.is_file()) if (AGY / folder).is_dir() else []


def _is_meta(line: str) -> bool:
    return line.startswith(("EXIT=", "STDERR first line:", "STDERR structured line:", "NOTE:"))


def load(path: Path) -> tuple[list[tuple[int, str]], list[str]]:
    """Split a fixture into (line number, stream line) pairs and its meta lines."""
    text = path.read_text(encoding="utf-8")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    stream = [(n, ln) for n, ln in enumerate(lines, 1) if not _is_meta(ln)]
    meta = [ln for ln in lines if _is_meta(ln)]
    return stream, meta


def _result_keys(res: dict[str, Any]) -> set[str]:
    keys: set[str] = set()
    cid = res.get("conversation_id")
    keys.add("conv_id_empty" if cid == "" else "conv_id_result")
    usage = res.get("usage")
    if isinstance(usage, dict):
        keys.add("usage_keys")
    elif "usage" in res:
        keys.add("usage_not_object")
    turns = res.get("num_turns")
    if isinstance(turns, int) and turns >= 2:
        keys.add("usage_cumulative")
    if isinstance(res.get("denied_actions"), list):
        keys.add("soft_denial")
    if "structured_output" in res:
        keys.add("structured_output")
    status = res.get("status")
    err = res.get("error")
    if status == "TIMEOUT":
        keys.add("result_timeout")
    elif status in ("CANCELLED", "INTERRUPTED"):
        keys.add("result_cancelled_interrupted")
    elif status not in ("SUCCESS", "ERROR"):
        keys.add("unclassified:status")
    if isinstance(err, dict):
        keys.add("error_object")
    elif isinstance(err, str):
        low = err.lower()
        if "authentication" in low:
            keys.add("error_auth")
        elif "quota" in low:
            keys.add("error_quota")
        elif res.get("finished_reason") == "error":
            keys.add("error_string")
    return keys


def shapes(raw: str) -> set[str]:
    """The shapes one stream line shows, by the table's row keys."""
    if raw.strip() == "":
        return {"bad_empty"}
    try:
        obj = json.loads(raw)
    except ValueError:
        return {"plain_text_output"} if raw == PLAIN_TEXT_LINE else {"bad_not_json"}
    if not isinstance(obj, dict):
        return {"bad_not_object"}
    keys: set[str] = set()
    if "CANARY" in raw:
        keys.add("bad_canary")
    if "event" not in obj:
        if "status" in obj:
            return keys | {"plain_json_form"} | _result_keys(obj)
        return keys | {"bad_no_event"}
    event = obj["event"]
    body = obj.get(event) if isinstance(event, str) else None
    if event == "init":
        keys.add("init_event")
        if obj.get("conversation_id"):
            keys.add("conv_id_init")
        if isinstance(body, dict):
            keys.add("init_model" if "model" in body else "init_no_model")
            if INIT_TOOLS & set(body.get("tools", [])):
                keys.add("tools_init_set")
            if "json_schema" in body:
                keys.add("structured_output")
    elif event == "step_update" and isinstance(body, dict):
        keys.add("step_update_event")
        if "conversation_id" in body:
            keys.add("conv_id_step")
        state = body.get("state")
        if state in ("ACTIVE", "DONE", "ERROR"):
            keys.add("state_" + str(state).lower())
        else:
            keys.add("state_unseen")
        stype = body.get("step_type")
        if stype in OBSERVED_STEP_TYPES:
            keys.add("step_types_observed")
        elif stype == "subagent":
            keys.add("step_subagent")
        elif stype == "system_message":
            keys.add("step_system_message")
        elif stype == "error_message":
            keys.add("step_type_error_message")
        else:
            keys.add("unclassified:step_type")
        if stype == "tool":
            keys.add("tool_name_stream_set" if body.get("tool_name") in STREAM_TOOLS else "tool_name_unmapped")
        if "text_delta" in body:
            keys.add("text_delta" if isinstance(body["text_delta"], str) else "text_delta_not_string")
        if isinstance(body.get("usage"), dict):
            keys.add("usage_keys")
        info = body.get("tool_info")
        if isinstance(info, dict) and isinstance(info.get("error"), dict):
            keys.add("tool_error_type")
            if "Matches user-configured deny rule" in str(info["error"].get("message")):
                keys.add("deny_rule")
    elif event == "result" and isinstance(body, dict):
        keys.add("result_event")
        keys |= _result_keys(body)
    elif isinstance(event, str) and event.startswith("hook"):
        keys.add("event_hook")
    elif event == "retry":
        keys.add("event_retry")
    else:
        keys.add("event_unseen")
    return keys


def _expand(spec: str) -> list[int]:
    out: list[int] = []
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-")
            out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return out


def table() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for ln in README.read_text(encoding="utf-8").splitlines():
        if not ln.startswith("|"):
            continue
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if len(cells) != 4 or not cells[0].startswith("`"):
            continue
        refs: list[tuple[str, int]] = []
        for entry in cells[2].replace("`", "").split(";"):
            path, _, spec = entry.strip().rpartition(":")
            refs.extend((path, n) for n in _expand(spec))
        rows.append({"key": cells[0].strip("`"), "shape": cells[1], "refs": refs, "status": cells[3]})
    return rows


def _fixture_lines() -> dict[str, dict[int, str]]:
    out: dict[str, dict[int, str]] = {}
    for folder in ("observed", "assumed"):
        for p in _files(folder):
            stream, _ = load(p)
            out[f"{folder}/{p.name}"] = dict(stream)
    return out


def test_fifteen_observed_scenarios_and_three_assumed_files_exist():
    names = [p.name for p in _files("observed")]
    assert [n[:3] for n in names] == [f"s{i:02d}" for i in range(1, 16)]
    assert [p.name for p in _files("assumed")] == [
        "bad-lines.jsonl",
        "events-and-steps.jsonl",
        "results.jsonl",
    ]
    for p in _files("observed"):
        _, meta = load(p)
        if p.name.startswith("s15"):  # the exit code of scenario 15 was not recorded: a NOTE line says so
            assert not any(m.startswith("EXIT=") for m in meta), p.name
            assert any(m.startswith("NOTE: the exit code of this session was not recorded") for m in meta), p.name
            continue
        assert any(m.startswith("EXIT=") for m in meta), p.name
    for name in ("s05", "s07", "s08", "s12", "s14", "s15"):
        p = next(q for q in _files("observed") if q.name.startswith(name))
        assert any(m.startswith("STDERR first line:") for m in load(p)[1]), p.name


def test_table_keys_are_the_closed_lists_EAG_AC3():
    rows = table()
    keys = [r["key"] for r in rows]
    assert len(keys) == len(set(keys)), "a key has two rows"
    observed = {r["key"] for r in rows if r["status"].startswith("observed")}
    assumed = {r["key"] for r in rows if r["status"].startswith("assumed, not observed")}
    assert observed == OBSERVED_KEYS
    assert assumed == ASSUMED_KEYS
    assert observed | assumed == set(keys)
    for r in rows:
        if r["key"] in ASSUMED_KEYS:
            assert "(" in r["status"], f"{r['key']}: an assumed row names its source"


def test_every_fixture_line_is_named_by_a_row_that_shows_it_EAG_AC3():
    rows = table()
    lines = _fixture_lines()
    named: set[tuple[str, int]] = set()
    for r in rows:
        folder = "observed/" if r["key"] in OBSERVED_KEYS else "assumed/"
        for path, n in r["refs"]:
            assert path.startswith(folder), f"{r['key']}: {path} is in the wrong folder for its status"
            assert path in lines and n in lines[path], f"{r['key']}: {path}:{n} is not a stream line"
            assert r["key"] in shapes(lines[path][n]), f"{r['key']}: {path}:{n} does not show it"
            named.add((path, n))
    for path, by_no in lines.items():
        for n, raw in by_no.items():
            assert (path, n) in named, f"{path}:{n} is named by no row"
            assert not any(k.startswith("unclassified") for k in shapes(raw)), f"{path}:{n}"


def test_no_assumed_row_for_a_shape_an_observed_fixture_shows_EAG_AC3():
    lines = _fixture_lines()
    seen: set[str] = set()
    for path, by_no in lines.items():
        if path.startswith("observed/"):
            for raw in by_no.values():
                seen |= shapes(raw)
    assert not (ASSUMED_KEYS & seen), sorted(ASSUMED_KEYS & seen)
    for row in table():
        if row["key"] in OBSERVED_KEYS:
            nums = {int(x) for x in re.findall(r"\d+", row["status"].partition(";")[2])}  # after the version and the date
            files = {int(Path(p).name[1:3]) for p, _ in row["refs"]}
            assert files <= nums, f"{row['key']}: scenario numbers {sorted(files - nums)} missing from its status"


READ_AS = {  # the unknown-line reason the parser records for the lines of an assumed row; none: read cleanly
    "bad_empty": "not_json",
    "bad_not_json": "not_json",
    "bad_not_object": "not_an_object",
    "bad_no_event": "no_type",
    "bad_canary": "no_type",
    "event_hook": "unknown_type",
    "event_retry": "unknown_type",
    "event_unseen": "unknown_type",
    "step_subagent": "unknown_step",
    "step_system_message": "unknown_step",
    "state_unseen": "unknown_state",
    "text_delta_not_string": "field_wrong_type",
    "usage_not_object": "field_wrong_type",
    "result_timeout": "unknown_status",
    "result_cancelled_interrupted": "unknown_status",
    "error_object": None,
    "error_auth": None,
    "tool_name_unmapped": None,
}


def test_the_parser_reads_the_table_the_way_each_row_says_EAG_AC3():
    """AC 2: the table is the parser's source of truth, so a row and the parser's reading of its lines agree."""
    from tempergraph.executors import antigravity as agy

    assert set(READ_AS) == ASSUMED_KEYS
    assert set(agy.TOOL_NAMES) == STREAM_TOOLS and set(agy.TOOL_NAMES.values()) == INIT_TOOLS
    for r in table():
        for path, n in r["refs"]:
            reading = agy.read_line(_fixture_lines()[path][n].encode("utf-8"))
            reasons = [u.reason for u in reading.unknown]
            if r["key"] in OBSERVED_KEYS:
                want_observed = {"plain_text_output": ["not_json"],
                                 "step_type_error_message": ["unknown_step"]}.get(r["key"], [])  # EAG-B28
                assert reasons == want_observed, f"{r['key']}: {path}:{n} is observed, and the parser records {reasons}"
            else:
                want = READ_AS[r["key"]]
                assert (want in reasons) if want else reasons == [], f"{r['key']}: {path}:{n} read as {reasons}"


# --- privacy of fixtures and table (AC 6) ---------------------------------

HOME = re.compile(
    r"(/home/[^\s\"/]+|/Users/[^\s\"/]+|/tmp/|/var/|/private/|/mnt/|/opt/|(?<![A-Za-z0-9])[A-Za-z]:\\|~/)")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
HEX = re.compile(r"\b[0-9a-fA-F]{32,}\b")
B64 = re.compile(r"[A-Za-z0-9+/]{32,}={0,2}")
GEMINI = re.compile(r"\.gemini")
KINDS = ("home", "email", "hex", "b64", "gemini")


def private_findings(text: str) -> set[str]:
    """The kinds of private value a text holds: a machine path, an e-mail address, a key or a `.gemini` folder (EAG-AC22)."""
    found = set()
    if HOME.search(text):
        found.add("home")
    if EMAIL.search(text):
        found.add("email")
    if HEX.search(text):
        found.add("hex")
    if any(not re.fullmatch(r"[0-9a-fA-F]+", m.group()) for m in B64.finditer(text)):  # a long hex run is a hex key only
        found.add("b64")
    if GEMINI.search(text):
        found.add("gemini")
    return found

PLACEHOLDER = re.compile(r"^<[a-z-]+>$")
WORDS = {
    "",
    "SUCCESS", "ERROR", "ACTIVE", "DONE", "TOOL_ERROR", "error",
    "init", "step_update", "result",
    "user_input", "agent_response", "tool", "finish", "error_message",
    "request-review", "strict", "string", "object",
    "gemini-4-hydrogen-low", "command", "Bash",
    "view_file", "write_to_file", "read_file", "write_file", "run_command",
}  # fmt: skip
FIXED_WORDING = (
    "permission check failed for ",
    'conversation "<conversation-id>" not found',
    "invalid model selection ",
    "Individual quota reached.",
)
NOTE_WORDING = "NOTE: the exit code of this session was not recorded"
STDERR_WORDING = ("jetski: no output produced", "error: ", "flags provided but not defined: ")
WORK_PATH = re.compile(r"^/(work|scratch)(/[\w.\-]+)*$")


def _strings(node: Any) -> list[str]:
    if isinstance(node, str):
        return [node]
    if isinstance(node, list):
        return [s for x in node for s in _strings(x)]
    if isinstance(node, dict):
        return [s for v in node.values() for s in _strings(v)]
    return []


def _all_texts() -> list[tuple[str, str]]:
    out = [(str(README.name), README.read_text(encoding="utf-8"))]
    for folder in ("observed", "assumed"):
        for p in _files(folder):
            out.append((f"{folder}/{p.name}", p.read_text(encoding="utf-8")))
    for p in _files("command"):
        out.append((f"command/{p.name}", p.read_text(encoding="utf-8")))
    return out


@pytest.mark.parametrize("kind", KINDS)
def test_fixtures_and_table_hold_no_private_pattern_AC6(kind: str):
    texts = _all_texts()
    assert len(texts) > 1
    for name, text in texts:
        assert kind not in private_findings(text), f"{name} holds a private value of kind {kind}"


PLANTED = {  # EAG-AC22: one value of each kind a fixture or the table must never hold
    "home": "a file at /home/alice/project/notes.txt",
    "tmp": "a file at /tmp/run-1/out.txt",
    "drive": "a file at D:\\data\\out.txt",
    "email": "write to someone@example.com",
    "hex": "key 0123456789abcdef0123456789abcdef0123",
    "b64": "key QUJDREVGR0hJSktMTU5PUFFSU1RVVldYWVo2",
    "gemini": "the .gemini folder",
}
PLANTED_KIND = {"home": "home", "tmp": "home", "drive": "home", "email": "email", "hex": "hex", "b64": "b64",
                "gemini": "gemini"}


@pytest.mark.parametrize("planted", sorted(PLANTED))
def test_the_privacy_scan_finds_a_planted_value_of_each_kind_EAG_AC22(planted: str):
    # EAG-AC22; AC 7 of the task
    for source in (README, AGY / "observed" / "s01-init-text.jsonl"):
        text = source.read_text(encoding="utf-8")
        assert private_findings(text) == set(), f"{source.name} is not clean before the plant"
        assert private_findings(text + "\n" + PLANTED[planted] + "\n") == {PLANTED_KIND[planted]}, (planted, source.name)


def test_observed_text_values_are_placeholders_words_or_fixed_wording_AC6():
    files = _files("observed")
    assert files
    for p in files:
        stream, meta = load(p)
        for n, raw in stream:
            if raw == PLAIN_TEXT_LINE:  # the one stream line that is not JSON: plain text of scenario 13
                assert p.name.startswith("s13"), p.name
                continue
            for s in _strings(json.loads(raw)):
                ok = (
                    s in WORDS
                    or PLACEHOLDER.match(s)
                    or WORK_PATH.match(s)
                    or s.startswith(FIXED_WORDING)
                )
                assert ok, f"{p.name}:{n}: text value {s!r} is not neutral"
        for m in meta:
            if m.startswith("STDERR first line:"):
                assert m.removeprefix("STDERR first line:").strip().startswith(STDERR_WORDING), p.name
            elif m.startswith("STDERR structured line:"):
                text = m.removeprefix("STDERR structured line:").strip()
                assert text.startswith("AGY_ERROR: "), p.name
                obj = json.loads(text.removeprefix("AGY_ERROR: "))
                assert isinstance(obj, dict), p.name
                for s in _strings(obj):
                    assert (s in WORDS or s.isupper() or s in ("http",) or PLACEHOLDER.match(s)
                            or s.startswith(("Individual quota reached.", "RESOURCE_EXHAUSTED"))), f"{p.name}: {s!r}"
            elif m.startswith("NOTE:"):
                assert m.startswith(NOTE_WORDING), p.name
            else:
                assert re.fullmatch(r"EXIT=\d+", m), f"{p.name}: {m}"


def test_the_privacy_scan_reads_the_new_fixtures_AC13_EAG_AC3():
    names = {n for n, _ in _all_texts()}
    assert {"observed/s12-invalid-flag.jsonl", "observed/s13-bad-output-format.txt",
            "observed/s14-error-plain-form.json"} <= names


# --- the second table: exit codes and first error lines (AGO-AC15) -----------------------------------------

PLACEHOLDER_ANY = re.compile(r"<[a-z-]+>")


def _matches(wording: str | None, line: str | None) -> bool:
    """A table wording against a line; each `<placeholder>` stands for any text without a line break."""
    if wording is None or line is None:
        return wording is None and line is None
    wording, line = (re.sub(r"^error: ", "", s, flags=re.IGNORECASE) for s in (wording, line))  # AGO-B23
    parts = [re.escape(p) for p in PLACEHOLDER_ANY.split(wording)]
    return re.fullmatch("[^\n]*".join(parts), line) is not None


def exit_table() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for ln in README.read_text(encoding="utf-8").splitlines():
        if not ln.startswith("|"):
            continue
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if len(cells) != 7 or not cells[0].startswith("`"):
            continue
        key, code, wording, cls, shape, fixtures, status = cells
        rows.append({
            "key": key.strip("`"),
            "exit": None if code == "-" or code.startswith("not recorded") else int(code),
            "wording": None if wording == "-" else wording.strip("`"),
            "class": cls.strip("`"),
            "shape": shape.strip("`"),
            "fixtures": [] if fixtures in ("-", "hand-written") else [f.strip() for f in fixtures.split(";")],
            "status": status,
        })
    return rows


def _meta_of(p: Path) -> tuple[int | None, str | None]:
    _, meta = load(p)
    code = next((int(m.removeprefix("EXIT=")) for m in meta if m.startswith("EXIT=")), None)
    line = next((m.removeprefix("STDERR first line:").strip() for m in meta if m.startswith("STDERR first line:")), None)
    return code, line


def test_every_exit_code_and_error_line_of_a_fixture_has_a_row_AGO_AC15():
    rows = exit_table()
    assert rows
    for folder in ("observed", "assumed"):
        for p in _files(folder):
            code, line = _meta_of(p)
            if code is None:
                continue
            assert any(r["exit"] == code and _matches(r["wording"], line) for r in rows), (
                f"{folder}/{p.name}: no row for exit code {code} and error line {line!r}")
            assert any(r["exit"] == code for r in rows), p.name
            if line is not None:
                assert any(_matches(r["wording"], line) for r in rows), f"{folder}/{p.name}: {line!r}"


def test_an_observed_row_names_fixtures_that_hold_its_exit_code_and_wording_AGO_AC15():
    for r in exit_table():
        if r["status"].startswith("observed"):
            assert r["fixtures"], f"{r['key']}: an observed row names no fixture"
            for f in r["fixtures"]:
                assert (AGY / f).is_file(), f"{r['key']}: {f} is no file"
                assert f.startswith("observed/"), f"{r['key']}: {f}"
                code, line = _meta_of(AGY / f)
                assert code == r["exit"] and _matches(r["wording"], line), f"{r['key']}: {f} holds {code}, {line!r}"
        else:
            assert r["status"].startswith("assumed, not observed ("), f"{r['key']}: {r['status']}"
            assert not r["fixtures"] or all(f.startswith("assumed/") for f in r["fixtures"]), r["key"]


def test_the_rows_of_criterion_11_are_present_with_their_status_AGO_AC15_AC11():
    # AGO-AC15, EAG-AC3; AC 11, AC 13
    rows = exit_table()
    observed = {(r["exit"], r["class"]): r for r in rows if r["status"].startswith("observed")}
    for want in [(0, "success"), (0, "soft_denial"), (1, "unknown_conversation"), (1, "unknown_model"),
                 (2, "invalid_invocation"), (0, "not_stream_output")]:
        assert want in observed, want
    assert "observed/s05-soft-denial.jsonl" in observed[(0, "soft_denial")]["fixtures"]
    assert (None, "allowance_spent") in observed
    assumed = [r for r in rows if r["status"].startswith("assumed, not observed")]
    assert {124, 137, 130} <= {r["exit"] for r in assumed}
    assert "sign_in_expired" in {r["class"] for r in assumed}
    assert "allowance_spent" not in {r["class"] for r in assumed}
    for name in ("s12-invalid-flag.jsonl", "s13-bad-output-format.txt"):
        stream, meta = load(AGY / "observed" / name)
        for _, raw in stream:
            assert raw == PLAIN_TEXT_LINE or raw == "" or _no_text_values(raw), name
        assert all(re.fullmatch(r"EXIT=\d+", m) or m.removeprefix("STDERR first line:").strip().startswith(STDERR_WORDING)
                   for m in meta), name
    assert any("-<flag>" in m for m in load(AGY / "observed" / "s12-invalid-flag.jsonl")[1])


def _no_text_values(raw: str) -> bool:
    return all(s in WORDS or PLACEHOLDER.match(s) or WORK_PATH.match(s) for s in _strings(json.loads(raw)))


def test_no_assumed_row_for_a_shape_an_observed_row_shows_AGO_AC15():
    rows = exit_table()
    observed = {(r["exit"], r["wording"], r["shape"]) for r in rows if r["status"].startswith("observed")}
    for r in rows:
        if r["status"].startswith("assumed"):
            assert (r["exit"], r["wording"], r["shape"]) not in observed, r["key"]
    keys = [r["key"] for r in rows]
    assert len(keys) == len(set(keys)), "a key has two rows"
    assert not set(keys) & {r["key"] for r in table()}, "a key of the second table is a key of the first"


def test_the_rule_denied_row_is_observed_with_no_wording_AGO_AC17():
    # AGO-AC17
    from tempergraph.executors import antigravity as agy

    (row,) = [r for r in exit_table() if r["key"] == "exit_rule_denied"]
    assert (row["exit"], row["wording"], row["class"], row["shape"]) == (0, None, "rule_denied", "deny_rule")
    version, date = "1.6.0", "2026-12-18"
    assert (version, date) in readme_version_and_date()
    assert row["fixtures"] == ["observed/s06-deny-rule.jsonl"] and row["status"] == f"observed ({version}, {date}; scenario 6)"
    (const,) = [s for s in agy.SHAPE_ROWS if s.key == "exit_rule_denied"]
    assert (const.exit_code, const.wording, const.class_word, const.observed) == (0, None, "rule_denied", True)


def test_every_class_word_has_a_row_and_each_row_is_one_constant_AGO_AC15():
    from tempergraph.executors import antigravity as agy

    rows = exit_table()
    assert {r["class"] for r in rows} == set(agy.CLASSES)
    constants = {s.key: s for s in agy.SHAPE_ROWS}
    assert set(constants) == {r["key"] for r in rows}
    for r in rows:
        c = constants[r["key"]]
        assert (c.exit_code, c.wording, c.class_word) == (r["exit"], r["wording"], r["class"]), r["key"]
        assert c.observed == r["status"].startswith("observed"), r["key"]


# --- what each Status cell says: version and date, or source (EAG-AC21, AGO-AC13, AGO-AC15) ------------------

RESEARCH = (Path(__file__).resolve().parents[4] / "plugins" / "tempergraph" / "docs" / "research"
            / "antigravity-cli-headless.rsrch.md")
OBSERVED_STATUS = re.compile(r"^observed \((\d+\.\d+\.\d+), (\d{4}-\d{2}-\d{2}); scenarios? \d+(, \d+)*\)$")
ASSUMED_STATUS = re.compile(r"^assumed, not observed \((.+)\)$")


def readme_version_and_date() -> set[tuple[str, str]]:
    """Every (version, date of the probe) pair the README states, in the order it names them."""
    text = next((ln for ln in README.read_text(encoding="utf-8").splitlines() if "version " in ln), "")
    versions = re.findall(r"version (\d+\.\d+\.\d+)", text)
    dates = re.findall(r"probe of (\d{4}-\d{2}-\d{2})", text)
    assert versions and len(versions) == len(dates), "the README states no version or no date of the probe"
    return set(zip(versions, dates, strict=True))


def research_rows() -> set[str]:
    return set(re.findall(r"^\| (A\d+) \|", RESEARCH.read_text(encoding="utf-8"), flags=re.MULTILINE))


def status_problems(row: dict[str, Any], files: list[str], *, assumed_needs_file: bool) -> list[str]:
    """What is wrong with the Status cell of a row and the fixture files it names; nothing when it is sound."""
    status, key = row["status"], row["key"]
    observed = OBSERVED_STATUS.match(status)
    assumed = ASSUMED_STATUS.match(status)
    if observed:
        problems = []
        if (observed.group(1), observed.group(2)) not in readme_version_and_date():
            problems.append(f"{key}: the version and the date are not the README's")
        if not files or not all(f.startswith("observed/") for f in files):
            problems.append(f"{key}: an observed row names only files of observed/")
        return problems
    if assumed:
        problems = []
        source = assumed.group(1)
        cited = set(re.findall(r"\bA\d+\b", source))
        if not (cited or re.search(r"issue #\d+", source) or "hand-written" in source):
            problems.append(f"{key}: an assumed row names no research row, issue or hand-written source")
        if cited - research_rows():
            problems.append(f"{key}: the research rows {sorted(cited - research_rows())} do not exist")
        if any(f.startswith("observed/") for f in files):
            problems.append(f"{key}: an assumed row names a file of observed/")
        if assumed_needs_file and not files:
            problems.append(f"{key}: an assumed shape row names a file of assumed/")
        if any(not f.startswith("assumed/") for f in files):
            problems.append(f"{key}: an assumed row names a file outside assumed/")
        return problems
    return [f"{key}: the status is neither observed (version, date; scenarios) nor assumed, not observed (source)"]


def test_every_status_cell_states_version_and_date_or_a_source_EAG_AC21_AGO_AC13_AGO_AC15():
    # EAG-AC21, AGO-AC13, AGO-AC15, AGU-AC6; AC 5 of the task
    shape_rows = table()
    exit_rows = exit_table()
    assert shape_rows and exit_rows
    problems: list[str] = []
    for r in shape_rows:
        problems += status_problems(r, [p for p, _ in r["refs"]], assumed_needs_file=True)
    for r in exit_rows:
        problems += status_problems(r, r["fixtures"], assumed_needs_file=False)
    assert problems == []


def test_a_status_cell_with_no_version_no_source_or_a_missing_research_row_is_refused_EAG_AC21():
    version, date = "1.6.0", "2026-12-18"
    good_observed = {"key": "k", "status": f"observed ({version}, {date}; scenarios 1, 2)"}
    good_new = {"key": "k", "status": "observed (1.6.7, 2027-01-01; scenario 15)"}
    assert status_problems(good_new, ["observed/s15-quota-at-once.jsonl"], assumed_needs_file=True) == []
    good_assumed = {"key": "k", "status": "assumed, not observed (A4; hand-written)"}
    assert status_problems(good_observed, ["observed/s01-init-text.jsonl"], assumed_needs_file=True) == []
    assert status_problems(good_assumed, ["assumed/results.jsonl"], assumed_needs_file=True) == []
    refused = [
        ({"key": "k", "status": "observed (scenarios 1, 2)"}, ["observed/s01-init-text.jsonl"]),  # no version
        ({"key": "k", "status": f"observed ({version}, {date})"}, ["observed/s01-init-text.jsonl"]),  # no scenario
        ({"key": "k", "status": f"observed (9.9.9, {date}; scenario 1)"}, ["observed/s01-init-text.jsonl"]),
        ({"key": "k", "status": f"observed ({version}, {date}; scenario 1)"}, ["assumed/results.jsonl"]),
        ({"key": "k", "status": "seen"}, ["observed/s01-init-text.jsonl"]),  # neither kind
        ({"key": "k", "status": "assumed, not observed (a guess)"}, ["assumed/results.jsonl"]),  # no source
        ({"key": "k", "status": "assumed, not observed (A999)"}, ["assumed/results.jsonl"]),  # no such research row
        ({"key": "k", "status": "assumed, not observed (A4)"}, ["observed/s01-init-text.jsonl"]),  # names an observed file
        ({"key": "k", "status": "assumed, not observed (A4)"}, []),  # an assumed shape row names no file
    ]
    for row, files in refused:
        assert status_problems(row, files, assumed_needs_file=True), row


def test_the_quota_row_is_observed_on_1_6_7_with_the_recorded_lines_AGU_AC6():
    # AGU-AC6, AGO-AC13, AGO-AC15; AC 5 of the task
    from tempergraph.executors import antigravity as agy

    fixture = "observed/s15-quota-at-once.jsonl"
    (row,) = [r for r in exit_table() if r["key"] == "exit_quota"]
    assert row["status"] == "observed (1.6.7, 2027-01-01; scenario 15)"
    assert (row["exit"], row["class"], row["shape"], row["fixtures"]) == (None, "allowance_spent", "error_quota", [fixture])
    assert "not recorded, not 1" in next(
        ln for ln in README.read_text(encoding="utf-8").splitlines() if ln.startswith("| `exit_quota`"))
    (const,) = [s for s in agy.SHAPE_ROWS if s.key == "exit_quota"]
    assert (const.exit_code, const.wording, const.class_word, const.observed) == (
        None, row["wording"], "allowance_spent", True)
    assert "allowance_spent" not in agy.ASSUMED_CLASSES
    (shape,) = [r for r in table() if r["key"] == "error_quota"]
    assert shape["status"] == "observed (1.6.7, 2027-01-01; scenario 15)" and shape["refs"] == [(fixture, 2)]
    text = (AGY / fixture).read_text(encoding="utf-8")
    lines = text.splitlines()
    assert not any(ln.startswith("EXIT=") for ln in lines)
    (note,) = [ln for ln in lines if ln.startswith("NOTE:")]
    assert "was not recorded" in note and "was not 1" in note
    readme = README.read_text(encoding="utf-8")
    result_line = next(ln for ln in lines if ln.startswith('{"event":"result"'))
    structured = next(ln for ln in lines if ln.startswith("STDERR structured line:")).removeprefix(
        "STDERR structured line:").strip()
    assert json.loads(result_line)["result"]["error"] in readme
    assert structured in readme
    assert {"1.6.0", "1.6.7"} <= {v for v, _ in readme_version_and_date()}


def test_a_first_error_line_is_matched_whatever_the_case_of_its_prefix_AGO_AC21_AGU_AC6():
    # AGO-AC21 (AGO-B23); AC 4 of the task
    (row,) = [r for r in exit_table() if r["key"] == "exit_unknown_conversation"]
    body = row["wording"].removeprefix("error: ")
    for prefix in ("error: ", "Error: ", "ERROR: ", ""):
        assert _matches(row["wording"], prefix + body.replace("<id>", "abc")), prefix
    assert _matches(body, "ERROR: " + body.replace("<id>", "abc"))  # a wording with no prefix matches a line with one
    assert not _matches(row["wording"], "error: another wording")


def test_an_error_result_holds_a_plain_string_and_no_typed_error_field_AGO_AC7():
    # AGO-AC7
    for name in ("s07-error-no-init.jsonl", "s08-error-empty-conversation.jsonl", "s14-error-plain-form.json"):
        stream, _ = load(AGY / "observed" / name)
        (obj,) = [json.loads(raw) for _, raw in stream]
        result = obj.get("result", obj)
        assert isinstance(result["error"], str), name
        assert result["finished_reason"] == "error", name
        assert not [k for k in result if k != "error" and ("type" in k or "code" in k)], name


# --- the third table: spellings the engine emits (AGC-AC8) -------------------------------------------------

CAPTURES = {"05_c_readonly_run1", "07_c_readonly_run2", "08_c_readonly_run3_push", "09_c_readonly_edit_existing",
            "26_minimal_argv_ws", "a1-nop", "a2-settings"}
NOT_DETERMINED = ("hook", "single-command allow", "path boundary", "`ask`", "default model", "sandbox")


def spelling_table() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for ln in README.read_text(encoding="utf-8").splitlines():
        if not ln.startswith("|"):
            continue
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if len(cells) != 5 or not cells[0].startswith("`"):
            continue
        spelling, kind, where, status, captures = cells
        rows.append({
            "spelling": spelling.strip("`"), "kind": kind, "where": where, "status": status,
            "captures": [c.strip("` ") for c in captures.split(",") if c.strip("` -")],
        })
    return rows


def _given_spellings() -> set[str]:
    from tempergraph.executors import antigravity_command as cmd

    # AGC-AC8; AC 6: every spelling is read from a built result, not from the module's constants
    facts: dict[str, Any] = dict(
        shell_prefixes=(), requires_confinement=False, workspace="/work", model="model-a", effort="low",
        print_timeout=90)
    step = cmd.antigravity_command(capabilities=["read", "write"], in_worktree=True, read_only=False, **facts)
    read_only = cmd.antigravity_command(capabilities=["read"], in_worktree=False, read_only=True, **facts)
    assert not cmd.is_refusal(step) and not cmd.is_refusal(read_only)
    given: set[str] = set()
    for built in (step, read_only):
        given |= {a for a in built.arguments if a.startswith("--")}
        for key, value in built.settings.items():
            for deny_key, rules in value.items():
                given.add(f"{key}.{deny_key}")
                given |= set(rules)
    return given


def test_every_observed_spelling_row_names_a_capture_AGC_AC8():
    # AGC-AC8; AC 6
    rows = spelling_table()
    assert rows
    for r in rows:
        if r["status"] == "observed":
            assert r["captures"], f"{r['spelling']}: an observed row names no capture"
            assert set(r["captures"]) <= CAPTURES, r["spelling"]
        else:
            assert r["status"].startswith("not determined"), r["spelling"]


def test_every_spelling_the_builder_gives_has_an_observed_row_AGC_AC8():
    # AGC-AC8; AC 6
    rows = {r["spelling"]: r for r in spelling_table()}
    given = _given_spellings()
    assert {"--model", "--effort", "--settings", "--print-timeout", "permissions.deny", "write_file(*)",
            "edit_file(*)", "command(*)"} <= given
    for spelling in given:
        assert spelling in rows, f"{spelling} has no row"
        assert rows[spelling]["status"] == "observed", spelling


def test_the_not_determined_list_is_stated_and_the_builder_gives_none_of_it_AGC_AC8():
    from tempergraph.executors import antigravity_command as cmd

    text = README.read_text(encoding="utf-8")
    _, _, tail = text.partition("Not determined")
    assert tail, "no not-determined list"
    for item in NOT_DETERMINED:
        assert item in tail, item
    for read_only in (True, False):
        spec = cmd.antigravity_command(
            capabilities=["read", "shell", "write"], shell_prefixes=["make"], in_worktree=True,
            read_only=read_only, requires_confinement=False, workspace="/work", model=None, effort=None,
            print_timeout=90)
        assert not cmd.is_refusal(spec)
        joined = " ".join(spec.arguments).lower()
        for banned in ("hook", "allow", "ask", "--sandbox", "--add-dir"):
            assert banned not in joined, banned


def test_the_privacy_scan_reads_the_command_goldens_AGC_AC8_AC13():
    # AC 13
    names = {n for n, _ in _all_texts()}
    assert (AGY / "command").is_dir()
    assert {"command/readonly-session.golden.json", "command/step-worktree.golden.json"} <= names
