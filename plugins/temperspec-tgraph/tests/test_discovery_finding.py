"""How the discovery prompts tell the session to find a capability in the capability list and where the hand-off's form
is (DIS-B12, DIS-B13). Each phrase is matched in lower case with spacing ignored, anywhere in the prompt file."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = ROOT / "prompts"

# criterion -> (the prompt files that hold it, the phrases each of them holds)
SAYS: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "DIS-AC15": (("discovery.md",),
                 ("find the capability by searching the capability list for a word of the capability's name or "
                  "for the path of its spec, both of which an entry holds",
                  "read only the lines of the entries found and not the whole list")),
    "DIS-AC16": (("discovery.md", "discovery_short.md"),
                 ("take the form of the hand-off from the hand-off part of `task-notes.rule.md`, and from "
                  "`hand-off.template.md` when the repository holds one",
                  "open no other task's hand-off to learn the form")),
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


def test_dis_ac15_the_prompt_finds_a_capability_by_search_and_reads_only_its_entry(tmp_path: Path) -> None:  # DIS-AC15, AC 4
    _prove("DIS-AC15", tmp_path)


def test_dis_ac16_each_prompt_says_where_the_handoff_form_is_and_opens_no_other_handoff(tmp_path: Path) -> None:  # DIS-AC16, AC 4
    _prove("DIS-AC16", tmp_path)
    for name in SAYS["DIS-AC16"][0]:
        assert "docs/templates" not in (PROMPTS / name).read_text(encoding="utf-8"), name
