"""How the short visit's prompt counts a limit named by its setting or owner as answered (DSH-B1).
Each phrase is matched in lower case with spacing ignored, inside step 3 of the prompt."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = ROOT / "prompts"
STEP = 3
SAYS = ("a limit the acceptance criteria name is answered when the cited behaviour states it "
        "or names the setting or the owner that holds it",
        "is not `not covered` for that reason")


def _norm(text: str) -> str:
    return " ".join(text.split()).lower()


def _step(prompts: Path = PROMPTS) -> str | None:
    path = prompts / "discovery_short.md"
    if not path.is_file():
        return None
    lines = path.read_text(encoding="utf-8").splitlines()
    start = next((i for i, ln in enumerate(lines) if ln.startswith(f"{STEP}. ")), None)
    if start is None:
        return None
    end = next((i for i in range(start + 1, len(lines)) if re.match(r"\d+\. ", lines[i])), len(lines))
    return _norm("\n".join(lines[start:end]))


def lacking(prompts: Path = PROMPTS) -> list[str]:
    step = _step(prompts)
    if step is None:
        return [f"no step {STEP}"]
    return [p for p in SAYS if p not in step]


def test_dsh_ac1_a_limit_named_by_its_setting_or_owner_is_answered(tmp_path: Path) -> None:  # DSH-AC1, AC 5
    assert lacking() == []
    for n, phrase in enumerate(SAYS):
        dest = tmp_path / f"without-{n}" / "prompts"
        shutil.copytree(PROMPTS, dest)
        pattern = re.compile(r"\s+".join(re.escape(w) for w in phrase.split()), re.IGNORECASE)
        file = dest / "discovery_short.md"
        file.write_text(pattern.sub("", file.read_text(encoding="utf-8")), encoding="utf-8")
        assert lacking(dest) == [phrase], phrase
    empty = tmp_path / "empty"
    empty.mkdir()
    assert len(lacking(empty)) == 1
