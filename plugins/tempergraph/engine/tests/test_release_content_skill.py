"""The `release-content` skill writes the readable parts of a version's change notes (RLC-B10 to RLC-B12).

The skill's text is read for what it tells the model to do; that every `tempergraph <verb>` call in it exists and that
it names no package or workflow is covered by `test_shell_skills.py`. The comments name the spec criterion each test
proves and the task's `AC 4`.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from tests.test_release_content import raised, release_of, set_line

PLUGIN = Path(__file__).resolve().parents[2]
SKILL = PLUGIN / "skills" / "release-content" / "SKILL.md"


def text() -> str:
    return SKILL.read_text(encoding="utf-8")


def flat() -> str:
    return " ".join(text().split())


def test_the_skill_has_its_name_and_a_description_that_says_when_to_use_it() -> None:
    # RLC-AC10, AC 4
    front = re.match(r"^---\n(.*?)\n---\n", text(), re.S)
    assert front
    fields = dict(line.split(": ", 1) for line in front.group(1).splitlines())
    assert fields["name"] == "release-content"
    assert "Use when" in fields["description"]


def test_the_skill_changes_only_the_line_the_group_and_the_release() -> None:
    # RLC-AC10, AC 4
    body = flat()
    assert "only the `line`, the `group` and `release`" in body
    assert "Change another field of the notes" in body


def test_the_skill_names_a_verb_option_field_or_key_only_in_a_code_span_the_notes_hold() -> None:
    # RLC-AC11, AC 4
    body = flat()
    assert re.search(r"verb, option, field or key only in a code span that the notes' texts hold", body)


def test_the_skill_commits_after_a_yes_then_runs_the_check_and_ends_by_mending_or_naming_each_fault() -> None:
    # RLC-AC12, AC 4
    body = text()
    assert "yes" in body
    assert body.index("commit") < body.index("python .github/check-versions.py --base")
    assert "python .github/check-versions.py --base <base> --head HEAD" in body
    assert "could not mend" in body
    assert "mend" in body.split("python .github/check-versions.py", 1)[1]


def test_the_skill_runs_the_check_only_where_its_script_exists_and_otherwise_says_it_did_not_run() -> None:
    # RLC-AC13, RLC-AC12, AC 5
    body = flat()
    assert "only in a repository that holds `.github/check-versions.py`" in body
    assert "the check cannot run in that repository and the content has not been checked" in body
    assert "never that it passed" in body


def test_a_code_span_no_note_states_fails_the_check_and_one_whose_spans_all_occur_passes(repo: Path) -> None:
    # RLC-AC11, AC 4
    code, out, rel = raised(repo, "oth", set_line("Adds `--nowhere` to the command."))
    assert code == 1 and rel in out and "--nowhere" in out, out


def test_a_content_whose_spans_all_occur_in_the_notes_passes(repo: Path) -> None:
    # RLC-AC11, AC 4
    def mutate(notes: dict[str, Any]) -> None:
        notes["entries"][0]["note"] = "Adds `--here`."
        notes["entries"][0]["line"] = "Adds `--here`."
        release_of(lambda r: r.update(summary="Adds `--here`."))(notes)

    code, out, _ = raised(repo, "oth", mutate)
    assert code == 0, out
