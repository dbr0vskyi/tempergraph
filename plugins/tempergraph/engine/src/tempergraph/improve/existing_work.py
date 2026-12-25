"""Work that already covers a cause, looked for before the loop drafts a change for it (LOP-B17, LOP-B19 to LOP-B21).

Live work is a live proposal of the cause at any unit, an open pull request that holds the cause line or the bind
line of the cause or names an open loop issue of it, and an open issue the loop did not write that holds the bind line
or is the bound target of the cause (learned as filing learns it, BND-B3). The loop's own open issues of the cause are
found and named but stop nothing. Only ids and numbers leave this module.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from tempergraph.improve import bindings, cause_ids, prebinding
from tempergraph.improve import proposals as prp
from tempergraph.improve.autonomy import LIVE_STATES

_NUMBER = re.compile(r"(?<![A-Za-z0-9_])#(\d+)\b|/issues/(\d+)\b")


@dataclass
class Work:
    """What was found for one cause. `unread` names what a read could not give (failed twice)."""

    key: str = ""
    proposals: list[str] = field(default_factory=list)
    pull_requests: list[int] = field(default_factory=list)
    issues: list[int] = field(default_factory=list)  # open issues the loop did not write
    own_issues: list[int] = field(default_factory=list)  # the loop's own open issues of the cause
    unread: list[str] = field(default_factory=list)

    @property
    def live(self) -> bool:
        """LOP-B17, LOP-B19: work that stops a draft; the loop's own issue is none."""
        return bool(self.proposals or self.pull_requests or self.issues)

    def found(self) -> dict[str, list[Any]]:
        """LOP-B20: the ids found, for a record."""
        return {"proposals": sorted(self.proposals), "pull_requests": sorted(self.pull_requests),
                "issues": sorted(self.issues), "own_issues": sorted(self.own_issues)}


def _numbers(text: str) -> set[int]:
    return {int(a or b) for a, b in _NUMBER.findall(text)}


def look(root: Path, spec: Any, cl: Mapping[str, Any], host: Any, repo: str, now: datetime | None = None) -> Work:
    """LOP-B17, LOP-B19 to LOP-B21: the live work of the cause of cluster `cl`, at any unit. With no `repo`, or a host
    with no such read, only the proposals are looked at."""
    from tempergraph.improve import filing

    now = now or datetime.now(UTC)
    wf = str(spec.name)
    key = prp.cluster_cause_key(root, wf, cl)
    work = Work(key=key)
    cid = str(cl.get("cluster_id") or "")
    prints = {str(f) for f in cl.get("findings") or ()}
    mine = [f for f in prp._findings(root, wf) if str(f.get("fingerprint")) in prints]
    finding = min(mine, key=lambda f: str(f.get("at") or "")) if mine else {
        "side": cl.get("side"), "workflow": wf, "cause": cl.get("cause")}
    plain = cause_ids.plain_key(finding)

    folder = prp.proposals_dir(root)
    for p in sorted(folder.glob("*.json")) if folder.is_dir() else ():
        doc = autonomy_record(p)
        if doc and doc.get("workflow") == wf and doc.get("state") in LIVE_STATES \
                and prp.proposal_cluster(doc) != cid and prp.record_cause_key(doc) == key:
            work.proposals.append(str(doc.get("proposal_id")))
    if not repo or host is None:
        return work

    marks = [filing._marker_line(fp) for fp in sorted(prints)]
    own_numbers: set[int] = set()
    if hasattr(host, "loop_issues"):
        opened, failed = filing._read(host, repo, "open")
        if failed:
            work.unread.append("issues")
        else:
            hits = cause_ids.match(opened or [], marks, key, plain, pooled=True)
            own_numbers = {int(i["number"]) for i in hits if isinstance(i.get("number"), int)}
            work.own_issues = sorted(own_numbers)

    pulls, pfailed = prebinding.read_more(host, repo, "open_pulls")
    if pfailed:
        work.unread.append("pull requests")
    bind = f"{prebinding.BIND}{wf}/{prebinding.bind_name(str(finding.get('cause') or ''))}"
    wanted = {cause_ids.line(key), cause_ids.line(plain)}
    for pr in pulls or []:
        text = f"{pr.get('title') or ''}\n{pr.get('body') or ''}"
        lines = {ln.strip() for ln in text.splitlines()}
        if lines & wanted or bind in lines or _numbers(text) & own_numbers:
            work.pull_requests.append(int(pr["number"]))

    others, ofailed = prebinding.read_open(host, repo)
    if ofailed:
        work.unread.append("issues")
    elif others:
        def read_comments(n: int) -> Any:
            return host.issue_comments(repo, n)

        got = prebinding.candidates(others, finding, read_comments)
        if got.failed:
            work.unread.append("issues")
        elif got.rule == "line":
            work.issues += [int(i["number"]) for i in got.issues]

    if hasattr(host, "loop_issues") and hasattr(host, "issue"):  # BND-B3: a bound target counts as the cause's issue
        closed, cfailed = filing._read(host, repo, "closed")
        if cfailed:
            work.unread.append("issues")
        else:
            hits = cause_ids.match(closed or [], marks, key, plain, pooled=True)
            last = max(hits, key=filing._closed_at) if hits else None
            if last is not None and isinstance(last.get("number"), int):
                got_b = bindings.learn(host, repo, key, dict(last), root, now)
                if got_b.state == "unreadable":
                    work.unread.append("issues")
                elif got_b.state == "bound" and str(got_b.issue.get("state") or "") == "open":
                    work.issues.append(int(got_b.number or 0))
    work.issues = sorted(set(work.issues))
    work.unread = sorted(set(work.unread))
    return work


def autonomy_record(path: Path) -> dict[str, Any] | None:
    """A proposal record that can be read; none otherwise (it blocks nothing, LOP-B2)."""
    import json

    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return doc if isinstance(doc, dict) else None
