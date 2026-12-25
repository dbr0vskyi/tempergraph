"""A second run by name is made only where the failing tests read account for the failures the output counts (FTC-B7). Stand-in runner of
`test_failing_test_second_run.py`, whose summary line is replaced by the one a case gives."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import test_failing_test_second_run as sr

_env = sr._env
LAST = 'print(f"{len(failed)} failed, {len(ran) - len(failed)} passed")'
SUMMARY = 'print((read("summary.txt")[0] if not names else f"{len(failed)} failed, {len(ran) - len(failed)} passed"))'


def runner(line: str) -> dict[str, str]:
    return {"runner.py": sr.RUNNER.replace(LAST, line)}


@pytest.mark.parametrize("failing, summary, entry, by_name", [
    (["alpha"], "2 failed", sr.DECLARED, False),  # one failure has no line the reading matches
    (["alpha", "bravo"], "1 failed, 1 error", sr.DECLARED, True),  # errors are counted apart
    (["alpha"], "oops", {**sr.DECLARED, "pattern": "oops"}, True),  # a pattern with no number cannot be checked
    ([f"t{i}" for i in range(10)], "11 failed", sr.DECLARED, False),  # 10 names read, 11 failures
], ids=["fewer-names", "errors-apart", "no-number", "eleven-failed"])
def test_ftc_b7_the_number_the_pattern_matches_is_checked_against_the_names_read(
        tmp_path: Path, failing: list[str], summary: str, entry: dict[str, Any], by_name: bool) -> None:
    res = sr.gate(tmp_path, failing, flaky=failing, entry=entry,
                  extra={**runner(SUMMARY), "summary.txt": summary + "\n"})
    assert bool(sr.by_name(tmp_path)) == by_name, sr.starts(tmp_path)
    assert ("pass" in sr.verdicts(res)) == by_name, res.evidence

