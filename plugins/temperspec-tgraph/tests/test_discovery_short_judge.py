"""How the short visit's judge brief counts a limit named by its setting or owner as answered (DSH-B1).
Each phrase is matched in lower case with spacing ignored, inside the bullet that starts `For each gap row`."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JUDGES = ROOT / "judges"
SAYS = ("a limit a criterion names is answered when the cited behaviour states it "
        "or names the setting or the owner that holds it",
        "a gap is not `not covered` for that reason")
GONE = ("every limit a criterion names", "without a limit the task states")


def _norm(text: str) -> str:
    return " ".join(text.split()).lower()


def _bullet(judges: Path = JUDGES) -> str | None:
    path = judges / "discovery_short.md"
    if not path.is_file():
        return None
    lines = path.read_text(encoding="utf-8").splitlines()
    start = next((i for i, ln in enumerate(lines) if ln.startswith("- For each gap row")), None)
    if start is None:
        return None
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith(("- ", "#"))), len(lines))
    return _norm("\n".join(lines[start:end]))


def lacking(judges: Path = JUDGES) -> list[str]:
    bullet = _bullet(judges)
    if bullet is None:
        return ["no bullet `For each gap row`"]
    missing = [p for p in SAYS if p not in bullet]
    return missing + [f"still says: {g}" for g in GONE if g in bullet]


def test_ac5_the_judge_brief_counts_a_limit_named_by_its_setting_or_owner_as_answered(tmp_path: Path) -> None:  # AC 5
    assert lacking() == []
    for n, phrase in enumerate(SAYS):
        dest = tmp_path / f"without-{n}" / "judges"
        shutil.copytree(JUDGES, dest)
        pattern = re.compile(r"\s+".join(re.escape(w) for w in phrase.split()), re.IGNORECASE)
        file = dest / "discovery_short.md"
        file.write_text(pattern.sub("", file.read_text(encoding="utf-8")), encoding="utf-8")
        assert lacking(dest) == [phrase], phrase
    old = tmp_path / "old" / "judges"
    shutil.copytree(JUDGES, old)
    file = old / "discovery_short.md"
    file.write_text(file.read_text(encoding="utf-8").replace(
        "- For each gap row", "- For each gap row, state every limit a criterion names;", 1), encoding="utf-8")
    assert "still says: every limit a criterion names" in lacking(old)
    empty = tmp_path / "empty"
    empty.mkdir()
    assert len(lacking(empty)) == 1
