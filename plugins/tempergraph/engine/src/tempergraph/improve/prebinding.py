"""Pre-binding a cause to an open issue the loop did not open (PBD-B1 to PBD-B8).

The matcher reads only ids, enums and numbers of the finding and the text of other people's issues; nothing of an
issue's text is ever written back (ISS-B10): a comment's opening sentence and the `## Possibly related` list hold
workflow, cause, unit ids and issue numbers only.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from tempergraph.improve import bindings
from tempergraph.improve.causes import CAUSES
from tempergraph.improve.codehost import CodeHostError, NotFound

BIND = "tempergraph:bind="
CRITERION_CAUSES = frozenset({"judge_blocked", "judge_unread_place", "judge_unverifiable",
                              "judge_repeated_block", "judge_flip"})  # SIL-B12: the cause's detail part is a criterion id
CATEGORY_CAUSES = frozenset({"review_repeat", "artifact_observation"})  # PBD-B2: the detail part is a review category
RELATED_MAX = 5


@dataclass
class Found:
    """`issues` are the candidates by `rule` (`line`, else `token`), none when `failed` (a read failed twice)."""

    issues: list[dict[str, Any]] = field(default_factory=list)
    rule: str | None = None
    failed: bool = False

    @property
    def numbers(self) -> list[int]:
        return sorted(int(i["number"]) for i in self.issues)[:RELATED_MAX]


def is_token(text: str, word: str) -> bool:
    """PBD-B2: `word` with no letter, digit, `_` or `-` directly before or after it, in the same letter case."""
    return bool(word) and re.search(rf"(?<![A-Za-z0-9_\-]){re.escape(word)}(?![A-Za-z0-9_\-])", text) is not None


def words_of(cause: str) -> list[str]:
    """The cause code (before the first `:`) and, for a cause that carries one, its criterion id; for a cause that
    names a review category, the category alone (PBD-B2)."""
    code, _, detail = cause.partition(":")
    if code in CATEGORY_CAUSES and detail:
        return [detail]
    return [code, *([detail] if code in CRITERION_CAUSES and detail else [])]


def bind_name(cause: str) -> str:
    """PBD-B3: what a bind line names after the workflow: the cause code, with its category for a cause that names one."""
    code, _, detail = cause.partition(":")
    return f"{code}:{detail}" if code in CATEGORY_CAUSES and detail else code


def _text(issue: Mapping[str, Any]) -> str:
    return f"{issue.get('title') or ''}\n{issue.get('body') or ''}"


def _two_codes(text: str, code: str) -> bool:
    return sum(1 for c in {*CAUSES, code} if is_token(text, c)) >= 2


def _has_bind(text: str, line: str) -> bool:
    return any(ln.strip() == line for ln in text.splitlines())


def _comments(read: Callable[[int], Sequence[Mapping[str, Any]]], number: int) -> list[Mapping[str, Any]] | None:
    """The comments of one issue, one retry; `None` when the read failed twice."""
    for _ in range(2):
        try:
            return list(read(number))
        except NotFound:
            return []
        except CodeHostError:
            continue
    return None


def candidates(issues: Sequence[Mapping[str, Any]], finding: Mapping[str, Any],
               read_comments: Callable[[int], Sequence[Mapping[str, Any]]]) -> Found:
    """PBD-B2, PBD-B3: the candidates by line, else by token. Comments are read only for an issue that is a candidate
    by token or whose body holds `tempergraph:bind=`, and only when it has any (PBD-B3)."""
    cause = str(finding.get("cause") or "")
    code = cause.partition(":")[0]
    line = f"{BIND}{finding.get('workflow')}/{bind_name(cause)}"
    by_token: list[dict[str, Any]] = []
    by_line: list[dict[str, Any]] = []
    failed = False
    for issue in sorted(issues, key=lambda i: int(i.get("number") or 0)):
        text = _text(issue)
        token = any(is_token(text, w) for w in words_of(cause)) and not _two_codes(text, code)
        bound = _has_bind(str(issue.get("body") or ""), line)
        if token:
            by_token.append(dict(issue))
        if bound:
            by_line.append(dict(issue))
            continue
        if (token or BIND in str(issue.get("body") or "")) and int(issue.get("comments") or 0) > 0:
            got = _comments(read_comments, int(issue["number"]))
            if got is None:
                failed = True
                continue
            if any(c.get("author_kind") == "person" and not bindings.is_loop_comment(str(c.get("text") or ""))
                   and _has_bind(str(c.get("text") or ""), line) for c in got):
                by_line.append(dict(issue))
    if failed:
        return Found(failed=True)
    if by_line:
        return Found(sorted(by_line, key=lambda i: int(i["number"])), "line")
    return Found(by_token, "token") if by_token else Found()


def opening_sentence(workflow: str, cause: str, units: Sequence[str]) -> str:
    """PBD-B4: the one sentence that opens a pre-bind comment, built from ids; it holds no `duplicate of #`."""
    where = ", ".join(f"`{u}`" for u in units) or "no recorded unit"
    return (f"This comment comes from tempergraph's improvement loop: it saw the cause `{cause}` of workflow "
            f"`{workflow}` again at {where}, and sends it here because this open issue names the cause.")


def related_section(numbers: Sequence[int]) -> list[str]:
    """PBD-B7: the `## Possibly related` lines for the five lowest numbers, each `#<n>`; nothing for none."""
    low = sorted(int(n) for n in numbers)[:RELATED_MAX]
    return ["## Possibly related", *(f"- #{n}" for n in low)] if low else []


def read_open(host: Any, repo: str) -> tuple[list[dict[str, Any]] | None, bool]:
    """PBD-B1: the open issues without the loop's label, one retry; the flag says the read failed twice. A host with
    no such read gives no issues and no failure."""
    if not hasattr(host, "open_issues"):
        return None, False
    for attempt in (1, 2):
        try:
            return list(host.open_issues(repo)), False
        except CodeHostError:
            if attempt == 2:
                return None, True
    return None, True
