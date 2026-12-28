"""Pre-binding a cause to an open issue the loop did not open (PBD-B1 to PBD-B8).

The matcher reads only ids, enums and numbers of the finding and the text of other people's issues; nothing of an
issue's text is ever written back (ISS-B10): a comment's opening sentence and the `## Possibly related` list hold
workflow, cause, unit ids and issue numbers only.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from tempergraph.improve import bindings, cause_ids
from tempergraph.improve.causes import CAUSES
from tempergraph.improve.codehost import CodeHostError, NotFound

BIND = "tempergraph:bind="
CRITERION_CAUSES = frozenset({"judge_blocked", "judge_unread_place", "judge_unverifiable",
                              "judge_repeated_block", "judge_flip"})  # SIL-B12: the cause's detail part is a criterion id
CATEGORY_CAUSES = frozenset({"review_repeat", "artifact_observation"})  # PBD-B2: the detail part is a review category
LIVE = frozenset({"drafted", "trialling", "shown_better", "opened"})  # PBD-B13: a live proposal counts as open


@dataclass
class Found:
    """`issues` are the candidates by `rule` (`line`, else `token`), none when `failed` (a read failed twice)."""

    issues: list[dict[str, Any]] = field(default_factory=list)
    rule: str | None = None
    failed: bool = False

    @property
    def numbers(self) -> list[int]:
        return sorted(int(i["number"]) for i in self.issues)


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


TIERS = ("criterion", "check", "standard", "bind", "commit", "event", "unit")  # PBD-B13: the order of the fields
_STRONG = frozenset({"criterion", "check", "standard", "bind"})
_CLOSED = frozenset({"closed_issue", "closed_loop_issue", "closed_proposal"})
_HEX = re.compile(r"(?<![A-Za-z0-9_\-])[0-9a-f]{7,64}(?![A-Za-z0-9_\-])")
SOURCES = ("open_loop_issue", "closed_loop_issue", "open_issue", "closed_issue", "pull_request", "proposal")  # PBD-B14


@dataclass
class Source:
    """One thing a new issue may share a field with (PBD-B11): its reference (`#<n>` or a proposal id), its kind
    (`open_issue`, `closed_issue`, `open_loop_issue`, `closed_loop_issue`, `pull_request`, `proposal`,
    `closed_proposal`), its text, the events and units the machine's records tie to it, and whether it holds the
    finding's bind line."""

    ref: str
    kind: str
    text: str
    events: tuple[int, ...] = ()
    units: tuple[str, ...] = ()
    bound: bool = False

    @property
    def number(self) -> int:
        return int(self.ref[1:]) if self.ref.startswith("#") and self.ref[1:].isdigit() else 0


def fields_of(f: Mapping[str, Any]) -> dict[str, list[str]]:
    """PBD-B11: the criterion ids, check ids and standard files a finding holds or its cause names."""
    cause = str(f.get("cause") or "")
    code, _, detail = cause.partition(":")
    ids = set(cause_ids.key_ids(f))
    for name in ("failed", "named"):
        got = f.get(name)
        if isinstance(got, list | tuple):
            ids.update(str(x) for x in got)
    criteria = f.get("criteria")
    if isinstance(criteria, Mapping):
        ids.update(str(x) for x in criteria)
    if f.get("criterion"):
        ids.add(str(f["criterion"]))
    if code in CRITERION_CAUSES and detail:
        ids.add(detail)
    standards = {str(f["standard"]).partition("#")[0]} if f.get("standard") else set()
    standards |= {i.partition("#")[0] for i in ids if "#" in i}
    ids = {i for i in ids if "#" not in i}
    checks = {str(f["check_id"])} if f.get("check_id") else set()
    ids -= checks | standards | {"", "none"}
    return {"criterion": sorted(ids), "check": sorted(checks), "standard": sorted(standards - {""})}


def shared(f: Mapping[str, Any], src: Source, commits: Sequence[str] = (), events: Sequence[int] = ()) -> list[str]:
    """PBD-B12, PBD-B16: the names of the fields the source shares with the finding, in the order of `TIERS`. A field is
    shared when the source holds it as a whole token; an event only when the machine's records tie it to the source."""
    have = fields_of(f)
    out = [n for n in ("criterion", "check", "standard") if any(is_token(src.text, v) for v in have[n])]
    if src.bound:
        out.append("bind")
    if commits and any(c.startswith(t) for t in _HEX.findall(src.text) for c in commits):
        out.append("commit")
    if events and set(events) & set(src.events):
        out.append("event")
    unit = str(f.get("unit") or "")
    if unit and (is_token(src.text, f"{f.get('workflow')}/{unit}")
                 or (("loop_issue" in src.kind or "proposal" in src.kind)
                     and (unit in src.units or is_token(src.text, unit)))):
        out.append("unit")
    return out


def _rank(r: dict[str, Any], src: Source) -> tuple[Any, ...]:
    names = r["fields"]
    tier = min(0 if n in _STRONG else TIERS.index(n) - 3 for n in names)
    proposal = src.kind.endswith("proposal")
    return (tier, -len(names), src.kind in _CLOSED, proposal, 0 if proposal else src.number, src.ref)


def related(f: Mapping[str, Any], sources: Sequence[Source], commits: Sequence[str] = (),
            events: Sequence[int] = ()) -> list[dict[str, Any]]:
    """PBD-B11, PBD-B13: the sources that share a field with the finding, as `ref`, `source` and `fields`, strongest
    shared field first, then more fields, open before closed (a live proposal counts as open), the lowest number, and a
    proposal after the issues and pull requests that tie with it, proposals by id. A source that shares only the cause
    code or a word of it is none."""
    rows: list[tuple[tuple[Any, ...], dict[str, Any]]] = []
    for s in sources:
        names = shared(f, s, commits, events)
        if names:
            row = {"ref": s.ref, "source": s.kind, "fields": names}
            rows.append((_rank(row, s), row))
    return [r for _, r in sorted(rows, key=lambda x: x[0])]


def related_lines(items: Sequence[Mapping[str, Any]], unread: Sequence[str], limit: int | None = None) -> list[str]:
    """PBD-B7, PBD-B14: the `## Possibly related` lines: every candidate (the first `limit` when one is given) with
    their source and fields, and each source that could not be read; nothing when there is neither."""
    shown = [f"- {r['ref']} ({r['source']}): {', '.join(r['fields'])}" for r in (items if limit is None else items[:limit])]
    gone = [f"- not read: {name}" for name in unread]
    return ["## Possibly related", *shown, *gone] if shown or gone else []


def _read_twice(read: Callable[[], Sequence[Mapping[str, Any]]]) -> tuple[list[dict[str, Any]] | None, bool]:
    for attempt in (1, 2):
        try:
            return [dict(x) for x in read()], False
        except CodeHostError:
            if attempt == 2:
                return None, True
    return None, True


def read_open(host: Any, repo: str) -> tuple[list[dict[str, Any]] | None, bool]:
    """PBD-B1: the open issues without the loop's label, one retry; the flag says the read failed twice. A host with
    no such read gives no issues and no failure."""
    if not hasattr(host, "open_issues"):
        return None, False
    return _read_twice(lambda: host.open_issues(repo))


def read_more(host: Any, repo: str, what: str) -> tuple[list[dict[str, Any]] | None, bool]:
    """PBD-B15: `closed_issues` or `open_pulls` of the repository, one retry; the flag says the read failed twice; a
    host with no such read gives nothing and no failure."""
    if not hasattr(host, what):
        return None, False
    return _read_twice(lambda: getattr(host, what)(repo))


def commits_for(root: Path, fingerprints: Collection[str]) -> list[str]:
    """PBD-B11: the commits of the fixes recorded for the fingerprints (FFR-B1); none when the record cannot be read."""
    from tempergraph.improve import fixes

    try:
        return sorted({str(r["commit"]) for r in fixes._stored(root)
                       if r.get("fingerprint") in fingerprints and r.get("commit")})
    except OSError:
        return []


def proposal_sources(root: Path, workflow: str, events: Mapping[str, Collection[int]] | None = None
                     ) -> tuple[list[Source], bool]:
    """PBD-B11, PBD-B16: the proposal records of the state root that are about the workflow, as sources; the flag says
    a folder or a record could not be read. A proposal's text is its cause and its rule; its unit is its cluster's; its
    events are those the machine's records give its findings (`events`, by fingerprint)."""
    folder = root / "improve" / "proposals"
    if not folder.is_dir():
        return [], False
    out: list[Source] = []
    bad = False
    for path in sorted(folder.glob("*.json")):
        try:
            rec = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            bad = True
            continue
        if not isinstance(rec, dict) or str(rec.get("workflow") or "") != workflow or not rec.get("proposal_id"):
            continue
        cl: dict[str, Any] = rec["cluster"] if isinstance(rec.get("cluster"), dict) else {}
        live = str(rec.get("state") or "") in LIVE
        out.append(Source(str(rec["proposal_id"]), "proposal" if live else "closed_proposal",
                          f"{cl.get('cause') or ''} {rec.get('rule') or ''}", units=(str(cl.get("unit") or ""),),
                          events=tuple(sorted({int(e) for fp in cl.get("findings") or ()
                                               for e in (events or {}).get(str(fp), ())}))))
    return out, bad
