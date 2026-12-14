"""The seven package facts that state what a step's prompt tells its session (GCR-B3). Each phrase is matched in lower
case with spacing ignored. A fact is no criterion of a gate: this file is what proves it."""

from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = ROOT / "prompts"

# id -> (file pattern under prompts/, phrases every matching file holds)
SAYS: dict[str, tuple[str, tuple[str, ...]]] = {
    "ts-dis-narrow": ("discovery*.md", ("search for ids and names", "line ranges you need instead of whole files",
                                        "stop reading once each gap has its answer")),
    "ts-tri-preview": ("triage.md", ("after the note is written", "no failing finding",
                                     "its limit for the attempt", "changes nothing: the gate still grades the note")),
    "ts-dis-preview": ("discovery.md", ("after the last document and the hand-off are written",
                                        "no failing finding",
                                        "its limit for the attempt",
                                        "a `maybe` line is a lead and no failure")),
    "ts-code-onetest": ("code.md,phase.md", ("one test for each behaviour and each class of input",
                                             "never a private name, a call count or the wording of a prompt or document",
                                             "write no test that only searches a document's text",
                                             "extend that test's case and add the criterion's id to it instead of "
                                             "writing its twin")),
    "ts-plan-reading": ("plan.md", ("start from the hand-off's reading list",
                                    "open another file only for what the list does not answer")),
    "ts-code-once": ("code.md", ("after each phase, run only the test files that the phase's rows name",
                                 "never the whole suite",
                                 "run each verification command of the plan once, after the last phase, with the "
                                 "plan marked completed and the code report written",
                                 "change no file after that run",
                                 "in the quick lane, run the note's `verify` commands once, after the last criterion "
                                 "and the report")),
    "ts-code-preview": ("code.md", ("make that one run through the preview command that the engine names under "
                                    "\"check your work before you end\"",
                                    "call it once, when nothing is left to change",
                                    "the phases' own test runs stay plain commands")),
    "ts-code-left": ("code.md", ("is run by the gate after the session",
                                 "do not wait for it and do not call the preview again for it",
                                 "its failure comes back as the gate's finding",
                                 "`yes` when every verification command the preview ran exited 0",
                                 "`no` when one of them failed")),
    "ts-dsh-limit": ("discovery_short.md", ("read at most 10 files",)),
}


def lacking(criterion: str, prompts: Path = PROMPTS) -> list[str]:
    """The phrases (or a missing file) that the prompts of `prompts` lack for the criterion."""
    pattern, phrases = SAYS[criterion]
    files = sorted({f for one in pattern.split(",") for f in prompts.glob(one)})
    if not files:
        return [f"no prompt file matches {pattern}"]
    missing: list[str] = []
    for f in files:
        text = " ".join(f.read_text(encoding="utf-8").split()).lower()
        missing += [f"{f.name}: {p}" for p in phrases if p not in text]
    return missing


def _copy_without(tmp_path: Path, pattern: str, phrase: str) -> Path:
    dest = tmp_path / "prompts"
    shutil.copytree(PROMPTS, dest)
    for f in sorted({f for one in pattern.split(",") for f in dest.glob(one)}):
        text = " ".join(f.read_text(encoding="utf-8").split())
        f.write_text(text.lower().replace(phrase, ""), encoding="utf-8")
    return dest


def _prove(criterion: str, tmp_path: Path) -> None:
    assert lacking(criterion) == [], criterion
    pattern, phrases = SAYS[criterion]
    for phrase in phrases:
        dest = _copy_without(tmp_path / phrase[:20].replace(" ", "_").replace("/", "_"), pattern, phrase)
        assert lacking(criterion, dest), (criterion, phrase)
    empty = tmp_path / "empty"
    empty.mkdir()
    assert lacking(criterion, empty)


def test_ts_dis_narrow_every_discovery_prompt_says_to_read_narrowly(tmp_path: Path) -> None:  # GCR-AC3, ts-dis-narrow
    _prove("ts-dis-narrow", tmp_path)


def test_ts_dis_preview_the_discovery_prompt_says_when_to_ask_the_preview(tmp_path: Path) -> None:  # ts-dis-preview
    _prove("ts-dis-preview", tmp_path)


def test_ts_tri_preview_the_triage_prompt_says_when_to_ask_the_preview(tmp_path: Path) -> None:  # ts-tri-preview
    _prove("ts-tri-preview", tmp_path)


def test_ts_plan_reading_the_plan_prompt_starts_from_the_reading_list(tmp_path: Path) -> None:  # ts-plan-reading
    _prove("ts-plan-reading", tmp_path)


def test_ts_code_once_the_code_prompt_runs_each_command_once(tmp_path: Path) -> None:  # ts-code-once
    _prove("ts-code-once", tmp_path)


def test_ts_code_onetest_both_prompts_that_write_tests_carry_the_rule(tmp_path: Path) -> None:  # ts-code-onetest
    _prove("ts-code-onetest", tmp_path)


def test_ts_code_preview_the_code_prompt_runs_through_the_preview(tmp_path: Path) -> None:  # ts-code-preview
    _prove("ts-code-preview", tmp_path)


def test_ts_code_left_the_code_prompt_says_what_a_command_left_to_the_gate_means(tmp_path: Path) -> None:
    # ts-code-left
    _prove("ts-code-left", tmp_path)


def test_ts_dsh_limit_the_short_visit_reads_at_most_ten_files(tmp_path: Path) -> None:  # ts-dsh-limit
    _prove("ts-dsh-limit", tmp_path)
