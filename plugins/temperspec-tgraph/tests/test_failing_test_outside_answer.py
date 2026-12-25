"""The failing tests of an outside source's answer are settled like those of the machine (FTC-B12, FTC-B15). The
scratch repository declares a stand-in source that answers the verification command as failed, on the stand-in runner of
`test_failing_test_second_run.py`."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import test_code_base as tcb
import test_failing_test_second_run as sr
from tempergraph.run.checks import run_check

_env = sr._env
SOURCE = '''import json, os, pathlib

output = (pathlib.Path(__file__).parent / "answer.txt").read_text()
print(json.dumps({"commit": os.environ["TEMPERGRAPH_OUTSIDE_COMMIT"], "command":
                  os.environ["TEMPERGRAPH_OUTSIDE_COMMAND"], "finished": True, "exit_code": 1, "seconds": 5,
                  "tail": output, "output": output}))
'''
DECLARATION = {"outside_sources": [
    {"prefix": "python runner.py", "command": "python stand_source.py", "name": "elsewhere", "bound_s": 60}]}


def answered(tmp_path: Path, answer: str, **kw: Any) -> Any:
    # the source and its declaration are read at the base commit, so both belong to the base
    failing = kw.pop("failing", [])
    root, base = sr.repository(tmp_path, failing, declaration=DECLARATION,
                               base_files={"stand_source.py": SOURCE, "answer.txt": answer}, **kw)
    ctx = tcb._ctx(root, base, store=tmp_path / "store" / "command_runs.jsonl")
    ctx.outside_results = True
    ctx.outside_dir = tmp_path / "outside"
    res, _ = run_check(tcb.GATE, ctx)
    return res


def test_ftc_ac14_the_two_names_of_an_answer_are_run_by_name_and_alone_at_the_base(tmp_path: Path) -> None:
    # FTC-AC14, AC 7, AC 9
    res = answered(tmp_path, "FAILED alpha\nFAILED bravo\n2 failed\n", failing=["alpha", "bravo"],
                   tests=["alpha", "bravo"], base_tests=["alpha", "bravo"])
    got = sr.starts(tmp_path)
    assert [n for side, n in got if side == "gate"] == [["alpha", "bravo"]], (got, res.evidence)
    assert sorted(n for side, n in got if side == "base") == [["alpha"], ["bravo"]], got
    assert not res.environmental and "alpha" in res.evidence, res.evidence


def test_ftc_ac16_an_answer_that_names_no_test_is_compared_by_one_whole_run_at_the_base(tmp_path: Path) -> None:
    # FTC-AC16
    res = answered(tmp_path, "something broke\n1 failed\n")
    assert sr.starts(tmp_path) == [("base", [])], sr.starts(tmp_path)
    assert "fail" in sr.verdicts(res) and not res.environmental, res.evidence
    assert json.dumps(res.runs).count("elsewhere") >= 1
