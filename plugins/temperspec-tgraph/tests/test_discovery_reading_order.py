"""How the discovery prompts tell the session to write each gap once it is read and to mend only what a retry's findings
name (DIS-B7 to DIS-B11). Each phrase is matched in lower case with spacing ignored, anywhere in the prompt file."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

import test_discovery_reread as reread
import test_package_facts as facts

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = ROOT / "prompts"

# criterion -> (the prompt files that hold it, the phrases each of them holds)
SAYS: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "DIS-AC10": (("discovery.md",),
                 ("write the documents that close a gap as soon as that gap has been read",
                  "read no other gap before you write them, apart from the gaps the written gap depends on")),
    "DIS-AC11": (("discovery.md",),
                 ("a gap depends on another when the documents that close it need a behaviour, a term or a limit "
                  "that the other gap's documents define or change",
                  "read a gap together with each gap it depends on before you write the documents of any of them")),
    "DIS-AC12": (("discovery.md",),
                 ("confirm a finding of a reading session by reading the file, with the line range or the id, "
                  "that the finding cites",
                  "read further in the gap's documents and code only where the cited place leaves the gap "
                  "unanswered")),
    "DIS-AC13": (("discovery.md", "discovery_short.md"),
                 ("when this prompt carries the rejection reason of a retry or the reason of the visit, start from "
                  "that reason, the hand-off and the documents the hand-off lists",
                  "mend each place the reason names in the document that holds it",
                  "a prompt that carries neither reason starts from the triage note")),
    "DIS-AC14": (("discovery.md", "discovery_short.md"),
                 ("open a document or code beyond the places the reason names only for what a failing finding "
                  "needs, and only by the line ranges needed",
                  "read the documents and the code of no gap that no failing finding names by its id or by a "
                  "document that closes it",
                  "open the rule files as on any visit")),
}


def _norm(text: str) -> str:
    return " ".join(text.split()).lower()


def lacking(criterion: str, prompts: Path = PROMPTS) -> list[str]:
    """The phrases of the criterion that a prompt file of `prompts` lacks, each led by the file's name."""
    names, phrases = SAYS[criterion]
    missing: list[str] = []
    for name in names:
        path = prompts / name
        if not path.is_file():
            missing.append(f"no {name} in {prompts}")
            continue
        text = _norm(path.read_text(encoding="utf-8"))
        missing += [f"{name}: {p}" for p in phrases if p not in text]
    return missing


def _copy_without(tmp_path: Path, name: str, phrase: str) -> Path:
    dest = tmp_path / "prompts"
    shutil.copytree(PROMPTS, dest)
    pattern = re.compile(r"\s+".join(re.escape(w) for w in phrase.split()), re.IGNORECASE)
    file = dest / name
    file.write_text(pattern.sub("", file.read_text(encoding="utf-8")), encoding="utf-8")
    return dest


def _prove(criterion: str, tmp_path: Path) -> None:
    names, phrases = SAYS[criterion]
    assert lacking(criterion) == [], criterion
    for i, name in enumerate(names):
        for n, phrase in enumerate(phrases):
            dest = _copy_without(tmp_path / f"without-{i}-{n}", name, phrase)
            assert lacking(criterion, dest) == [f"{name}: {phrase}"], (criterion, name, phrase)
    empty = tmp_path / "empty"
    empty.mkdir()
    assert len(lacking(criterion, empty)) == len(names)


def test_dis_ac10_the_prompt_writes_a_gap_once_it_is_read(tmp_path: Path) -> None:  # DIS-AC10, AC 2, AC 6
    _prove("DIS-AC10", tmp_path)


def test_dis_ac11_the_prompt_reads_a_gap_with_the_gaps_it_depends_on(tmp_path: Path) -> None:  # DIS-AC11, AC 2, AC 6
    _prove("DIS-AC11", tmp_path)


def test_dis_ac12_the_prompt_confirms_a_finding_at_the_place_it_cites(tmp_path: Path) -> None:  # DIS-AC12, AC 2, AC 6
    _prove("DIS-AC12", tmp_path)


def test_dis_ac13_a_later_attempt_starts_from_its_reason_and_mends_in_place(tmp_path: Path) -> None:  # DIS-AC13, AC 1, AC 6
    _prove("DIS-AC13", tmp_path)


def test_dis_ac14_a_later_attempt_reads_only_what_a_failing_finding_needs(tmp_path: Path) -> None:  # DIS-AC14, AC 1, AC 6
    _prove("DIS-AC14", tmp_path)


def _sentences(text: str) -> list[str]:
    """The sentences of the text, each line on its own, so that a heading is no part of the sentence after it."""
    return [s for line in text.splitlines() for s in re.split(r"(?<=\.)\s+", _norm(line)) if s]


def _section(text: str, heading: str) -> str:
    """The body of the `## heading` section of a prompt, or an empty string."""
    match = re.search(rf"^## {re.escape(heading)}\n(.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL)
    return match.group(1) if match else ""


def test_the_pinned_sentences_stay_and_the_new_sections_repeat_none() -> None:  # AC 5
    for criterion in ("DIS-AC1", "DIS-AC2", "DIS-AC3", "DIS-AC4"):
        assert reread.lacking(criterion) == [], criterion
    for criterion in ("ts-dis-narrow", "ts-dis-calls", "ts-dis-preview", "ts-dsh-limit"):
        assert facts.lacking(criterion) == [], criterion
    pinned = reread._sentences(5, 6, 7, 11)
    assert len(pinned) == len(set(pinned)), [s for s in pinned if pinned.count(s) > 1]
    for name, heading in (("discovery.md", "Order of work"), ("discovery_short.md", "Starting point")):
        text = (PROMPTS / name).read_text(encoding="utf-8")
        section = _section(text, heading)
        assert section, (name, heading)
        whole = _sentences(text)
        for sentence in _sentences(section):
            assert whole.count(sentence) == 1, (name, sentence)
