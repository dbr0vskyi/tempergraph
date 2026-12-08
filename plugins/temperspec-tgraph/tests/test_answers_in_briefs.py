"""The briefs of discovery and of its judge say the owner's answers are given in them as text (spec
`owner-questions`, OWQ-B14, OWQ-AC14; task x-i287b, AC 2)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from tempergraph.constants import ExitCode
from tempergraph.contracts import SessionRequest, SessionResult
from tempergraph.run import asking
from tempergraph.store.layout import run_dir, state_root_path

from test_owner_pause import NAME, TASK, THREE, Stand, _again, _begin, _expire, _repo

ROOT = Path(__file__).resolve().parents[1]
SPEC_ID = re.compile(r"\b[A-Z]{2,5}-(?:B|AC)\d+\b")


class Capturing(Stand):
    """The stand-in of the pause tests that keeps the prompts of the discovery step and of its judge."""

    def __init__(self, note: str) -> None:
        super().__init__(note)
        self.prompts: dict[str, str] = {}

    def run_step(self, req: SessionRequest, sink: Any) -> SessionResult:
        if self._whose(req)[0] == "discovery":
            self.prompts.setdefault("step", req.prompt)
        return super().run_step(req, sink)

    def run_judge(self, req: SessionRequest, views: Any, sink: Any) -> SessionResult:
        if self._whose(req)[0] == "discovery":
            self.prompts.setdefault("judge", req.prompt)
        return super().run_judge(req, views, sink)


def test_owq_ac14_rendered_prompts_after_an_answered_pause_hold_the_answer_and_no_path(tmp_path: Path) -> None:
    # AC 2
    repo, ex = _repo(tmp_path / "r"), Capturing(THREE)
    _begin(repo, ex)
    _again(repo, ex, answers={"g2": "b"})
    _expire(repo)
    done = _again(repo, ex, apply_deadline=True)
    assert done is not None and done.exit_code is ExitCode.FINISHED, getattr(done, "message", None)
    state = str(state_root_path(repo))
    file = str(asking.answers_path(run_dir(state_root_path(repo), NAME, TASK), "ask_owner"))
    assert set(ex.prompts) == {"step", "judge"}
    for who, prompt in ex.prompts.items():
        assert re.search(r"\bg2\b\W{1,6}b\b", prompt), who  # the owner's answer, next to its question's name
        assert "g1" in prompt and "g3" in prompt, who  # the names that took their default
        assert state not in prompt and file not in prompt and "answers.json" not in prompt, who


def test_owq_ac14_the_discovery_brief_says_the_answers_are_given_and_opens_no_file() -> None:  # AC 2
    text = (ROOT / "prompts" / "discovery.md").read_text(encoding="utf-8")
    assert "{answers}" in text
    given = text.split("The owner's answers", 1)[1].split("{answers}", 1)[0]
    assert "given" in given and "default" in given and "`none`" in given
    assert "file" not in given.lower()
    assert not SPEC_ID.search(text)


def test_owq_ac14_the_judge_brief_says_the_answers_are_given_and_none_without_a_pause() -> None:  # AC 2
    text = (ROOT / "judges" / "discovery.md").read_text(encoding="utf-8")
    line = next(ln for ln in text.splitlines() if "`answers`" in ln)
    assert "given" in line and "default" in line and "no file" in line and "no pause" in line
    assert not SPEC_ID.search(text)
