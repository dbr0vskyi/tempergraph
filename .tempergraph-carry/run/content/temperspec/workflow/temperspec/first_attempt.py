"""The first-attempt count of a thread's gap readings (spec reading-first-attempt-count, RFA-B1, RFA-B2).

Reads the records `tempergraph events <thread> --json` prints (a JSON list, an object that holds the list, or one
record on each line) from a file argument or standard input, and prints how many readings passed and failed their
check at the first attempt and how many checks passed and failed over every attempt. It reads only: it writes no file
and starts no session. Standard library only, so that it runs where the engine's own packages are not importable.

    tempergraph events <thread> --json | python first_attempt.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

UNIT = "read_gap"


def _parse(text: str) -> list[dict[str, Any]]:
    text = text.strip()
    if not text:
        return []
    try:
        data: Any = json.loads(text)
    except json.JSONDecodeError:
        data = [json.loads(ln) for ln in text.splitlines() if ln.strip()]
    if isinstance(data, dict):
        for key in ("events", "records"):
            if isinstance(data.get(key), list):
                data = data[key]
                break
        else:
            data = [data]
    return [r for r in data if isinstance(r, dict)]


def count(records: list[dict[str, Any]]) -> dict[str, int]:
    """RFA-B1: the first check of a reading item after each entry into the reading step is its first attempt; a later
    check of that item before the next entry is a retry."""
    out = {"first_passed": 0, "first_failed": 0, "every_passed": 0, "every_failed": 0}
    seen: set[str] = set()
    for r in records:
        if r.get("unit") != UNIT:
            continue
        if r.get("kind") == "unit_entered":
            seen = set()
        elif r.get("kind") == "check" and r.get("item") is not None:
            passed = str(r.get("result")).upper() == "PASS"
            out["every_passed" if passed else "every_failed"] += 1
            item = str(r["item"])
            if item not in seen:
                seen.add(item)
                out["first_passed" if passed else "first_failed"] += 1
    return out


def render(got: dict[str, int]) -> str:
    return (f"first attempt: {got['first_passed']} passed, {got['first_failed']} failed\n"
            f"every attempt: {got['every_passed']} passed, {got['every_failed']} failed\n")


def main(argv: list[str]) -> int:
    text = Path(argv[0]).read_text(encoding="utf-8") if argv else sys.stdin.read()
    sys.stdout.write(render(count(_parse(text))))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
