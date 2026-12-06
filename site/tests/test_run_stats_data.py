"""Tests of the committed run statistics data file `site/data/run-stats.json`.

The file is produced by the engine verb `tempergraph aggregate`; these tests read
only the file and its document, never the script that the verb replaced.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

SITE = Path(__file__).resolve().parents[1]
COMMITTED = SITE / "data" / "run-stats.json"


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


# AC 4 (RSA-AC11, RSA-AC12, RSA-AC16): the committed file names its source and its
# document, and every string of it is a word of the format, the commit id or a
# plain value with no path and no free text.
def test_ac4_committed_file_names_its_source_and_its_document() -> None:
    doc = json.loads(COMMITTED.read_text(encoding="utf-8"))
    assert doc["format"] == {"name": "tempergraph-run-stats", "version": 2}
    assert doc["rule_set"] == "thread-first-segment-v2"
    commit = doc["source"]["commit"]
    assert isinstance(commit, str) and re.fullmatch(r"[0-9a-f]{7,64}", commit)
    assert isinstance(doc["source"]["rows_read"], int) and doc["source"]["rows_read"] > 0
    # the walk over its strings: no path, no thread name, no free text
    for text in strings_of(doc):
        assert "/" not in text, text
        assert text == commit or re.fullmatch(r"[A-Za-z0-9 <>_.:+=-]{1,80}", text) is not None, text
    document = SITE / "tools" / doc["rules_document"]
    assert document.is_file()
    words = document.read_text(encoding="utf-8")
    for needed in ("thread-first-segment-v2", "RSA-B4", "RSA-B5", "RSA-B6", "RSA-B10", "RSA-B11", "RSA-B13"):
        assert needed in words, needed
