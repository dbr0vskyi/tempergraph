"""A declared source answers for its command."""

import json

from gatekeep.gate import run_gate


def test_a_declared_source_answers_and_the_command_does_not_run(tmp_path):  # GATE-AC1
    (tmp_path / "sources.json").write_text(json.dumps({"make check": "ci-service"}))
    asked = []
    result = run_gate(tmp_path, "make check", lambda source, command: asked.append(source) or 0)
    assert asked == ["ci-service"]
    assert result == 0
