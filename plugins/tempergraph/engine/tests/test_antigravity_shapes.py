"""The table of `agy` shapes and the fixtures it names (EAG-AC3; privacy: AC 6).

Reads `tests/fixtures/agy/README.md` and every fixture file beside it. It reads
no parser: a small classifier here says which shapes a line shows, so a later
probe corrects one row of the table and the lines that rest on it.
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
}
ASSUMED_KEYS = {
    "result_timeout",
    "result_cancelled_interrupted",
    "error_object",
    "usage_not_object",
    "error_auth",
    "error_quota",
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


def _files(folder: str) -> list[Path]:
    return sorted(p for p in (AGY / folder).iterdir() if p.is_file()) if (AGY / folder).is_dir() else []


def _is_meta(line: str) -> bool:
    return line.startswith("EXIT=") or line.startswith("STDERR first line:")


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
        return {"bad_not_json"}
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


def test_eleven_observed_scenarios_and_three_assumed_files_exist():
    names = [p.name for p in _files("observed")]
    assert [n[:3] for n in names] == [f"s{i:02d}" for i in range(1, 12)]
    assert [p.name for p in _files("assumed")] == [
        "bad-lines.jsonl",
        "events-and-steps.jsonl",
        "results.jsonl",
    ]
    for p in _files("observed"):
        _, meta = load(p)
        assert any(m.startswith("EXIT=") for m in meta), p.name
    for name in ("s05", "s07", "s08"):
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
            nums = {int(x) for x in re.findall(r"\d+", row["status"])}
            files = {int(Path(p).name[1:3]) for p, _ in row["refs"]}
            assert files <= nums, f"{row['key']}: scenario numbers {sorted(files - nums)} missing from its status"


# --- privacy of fixtures and table (AC 6) ---------------------------------

HOME = re.compile(r"(/home/[^\s\"/]+|/Users/[^\s\"/]+|C:\\Users|~/)")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
HEX = re.compile(r"\b[0-9a-fA-F]{32,}\b")
B64 = re.compile(r"[A-Za-z0-9+/]{32,}={0,2}")
GEMINI = re.compile(r"\.gemini")

PLACEHOLDER = re.compile(r"^<[a-z-]+>$")
WORDS = {
    "",
    "SUCCESS", "ERROR", "ACTIVE", "DONE", "TOOL_ERROR", "error",
    "init", "step_update", "result",
    "user_input", "agent_response", "tool", "finish",
    "request-review", "strict", "string", "object",
    "gemini-4-hydrogen-low", "command", "Bash",
    "view_file", "write_to_file", "read_file", "write_file", "run_command",
}  # fmt: skip
FIXED_WORDING = (
    "permission check failed for ",
    'conversation "<conversation-id>" not found',
    "invalid model selection ",
)
STDERR_WORDING = ("jetski: no output produced", "error: ")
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
    return out


@pytest.mark.parametrize("pattern", [HOME, EMAIL, HEX, B64, GEMINI], ids=["home", "email", "hex", "b64", "gemini"])
def test_fixtures_and_table_hold_no_private_pattern_AC6(pattern: re.Pattern[str]):
    texts = _all_texts()
    assert len(texts) > 1
    for name, text in texts:
        assert not pattern.search(text), f"{name} matches {pattern.pattern}"


def test_observed_text_values_are_placeholders_words_or_fixed_wording_AC6():
    files = _files("observed")
    assert files
    for p in files:
        stream, meta = load(p)
        for n, raw in stream:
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
            else:
                assert re.fullmatch(r"EXIT=\d", m), f"{p.name}: {m}"
