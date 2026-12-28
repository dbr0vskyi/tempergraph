"""The documents that say what `agy` was seen to do: the probe rows, the credential note, the two records on the home
and `--settings`, and the size of the four specs of the executor (AC 1, EAG-AC20, AC 6, AC 8).

Each test reads documents by path and holds what they state at the base of the change, so each is a guard.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[4]
DOCS = ROOT / "plugins" / "tempergraph" / "docs"
RESEARCH = DOCS / "research" / "antigravity-cli-headless.rsrch.md"
MAIN_SPEC = DOCS / "specs" / "executor-antigravity.spec.md"
NEW_RECORD = DOCS / "adr" / "a-deny-list-given-by-settings-serves-the-operators-own-home.adr.md"
ACCEPTED_RECORD = DOCS / "adr" / "isolated-config-home-for-antigravity.adr.md"
SPECS = ("executor-antigravity", "executor-antigravity-command", "executor-antigravity-gatekeeper",
         "executor-antigravity-outcome", "executor-antigravity-tools")


def probe_rows() -> dict[int, str]:
    rows: dict[int, str] = {}
    for line in RESEARCH.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\| A(\d+) \|", line)
        if m and 26 <= int(m.group(1)) <= 40:
            rows[int(m.group(1))] = line
    return rows


def test_ac1_each_probe_row_names_its_version_date_and_source_and_nothing_is_seen_on_1_6_4():
    rows = probe_rows()
    assert sorted(rows) == list(range(26, 41))
    for n, row in rows.items():
        assert re.search(r"issue #8[67]|observed/|hooks page", row), f"A{n} names no source"
        if n != 32:  # the one row marked inferred states no version
            assert re.search(r"1\.5\.15|1\.6\.0|\d{4}-\d{2}-\d{2}", row), f"A{n} names no version or date"
        assert "seen on 1.6.4" not in row, f"A{n}"
    assert "2026-11-23" in rows[26]
    assert "inferred" in rows[32]
    for n in (26, 27, 28):
        assert "partial" in rows[n], f"A{n} is a probe seen in part"


def _section(text: str, heading: str) -> str:
    start = text.index(heading)
    nxt = re.search(r"^### ", text[start + len(heading):], flags=re.MULTILINE)
    return text[start:start + len(heading) + nxt.start()] if nxt else text[start:]


def test_eag_ac20_the_credential_note_says_what_was_seen_and_what_was_not():
    # EAG-AC20; AC 4 of the task: EAG-B34 names research row A27, and A27 holds the facts
    spec_note = _section(MAIN_SPEC.read_text(encoding="utf-8"), "### EAG-B34")
    assert "A27" in spec_note and "Linux and Windows were not seen" in spec_note
    row = next(ln for ln in RESEARCH.read_text(encoding="utf-8").splitlines() if ln.startswith("| A27 |"))
    assert "macOS" in row and "keychain" in row
    assert re.search(r"Copying[^|]*failed", row)
    assert re.search(r"nothing was seen on Linux or Windows", row)


def _first_line_under_title(path: Path) -> str:
    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines[0].startswith("# ")
    return next(line for line in lines[1:] if line.strip())


def test_ac6_the_records_stand_beside_each_other_and_hooks_stay_an_open_question():
    new_text = NEW_RECORD.read_text(encoding="utf-8")
    accepted_text = ACCEPTED_RECORD.read_text(encoding="utf-8")
    assert ACCEPTED_RECORD.name in _first_line_under_title(NEW_RECORD)
    assert NEW_RECORD.name in _first_line_under_title(ACCEPTED_RECORD)
    assert [ln for ln in accepted_text.splitlines() if NEW_RECORD.name in ln] == [_first_line_under_title(ACCEPTED_RECORD)]
    assert "does not replace" in new_text
    assert "P-AG-11" in new_text and "carry hooks" in new_text


@pytest.mark.parametrize("name", SPECS)
def test_ac8_each_spec_of_the_executor_stays_within_400_lines_and_30_720_bytes(name: str):
    # AC 8; AC 7 (task ag7): the gatekeeper spec stands in the same guard
    path = DOCS / "specs" / f"{name}.spec.md"
    assert len(path.read_text(encoding="utf-8").splitlines()) <= 400
    assert path.stat().st_size <= 30_720
