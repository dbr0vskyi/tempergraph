"""The preview of the filing of stored findings (PVW-B1 to PVW-B5): what the filing rules would do with the findings
a state root holds, with no write.

The stored findings of every thread are decided as the loop child decides them (no model session: the judge's recorded
answers are read) and filed in time order by `filing.file` against an overlay of the code host: reads fall through to
the real host, writes stay in the overlay, so that a second thread's finding of a cause meets the issue the first one
would have opened. The filing's own records (bindings, mutes, outbox, running comments) go to a temporary state root
that holds a copy of the bindings and is dropped. A second pass hides the loop's own issues and counts what the rules
would have made (PVW-B5).
"""

from __future__ import annotations

import contextlib
import json
import re
import shutil
import sys
import tempfile
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from tempergraph.improve import bindings, cause_ids, child, filing, hold, mutes, pause_facts
from tempergraph.improve.codehost import CodeHost, CodeHostError
from tempergraph.improve.record import findings_path, read_findings

OVERLAY_BASE = 10_000_000  # numbers of issues the preview opens in its overlay: far above any real number
_READS = ("loop_issues", "open_issues", "closed_issues", "open_pulls")


@dataclass
class Overlay:
    """A code host that reads through to `real` and keeps every write to itself. A read is made once for each
    repository, kind and state, and a read that failed fails again with no new request: the preview reads as one
    filing would. With `hide_loop` the loop's own issues are none."""

    real: Any
    shared: dict[tuple[str, ...], Any]
    hide_loop: bool = False
    created: list[dict[str, Any]] = field(default_factory=list)
    posted: list[dict[str, Any]] = field(default_factory=list)

    def _read(self, name: str, repo: str, *rest: str) -> list[dict[str, Any]]:
        key = (name, repo, *rest)
        if key not in self.shared:
            try:
                self.shared[key] = list(getattr(self.real, name)(repo, *rest))
            except CodeHostError as exc:
                self.shared[key] = exc
        got = self.shared[key]
        if isinstance(got, CodeHostError):
            raise CodeHostError(str(got))
        return [dict(i) for i in got]

    def loop_issues(self, repo: str, state: str) -> list[dict[str, Any]]:
        base = [] if self.hide_loop else self._read("loop_issues", repo, state)
        mine = [{**i, "comments": self._count(repo, i["number"])} for i in self.created
                if i["repo"] == repo and state == "open"]
        return [*base, *mine]

    def open_issues(self, repo: str) -> list[dict[str, Any]]:
        return self._read("open_issues", repo)

    def closed_issues(self, repo: str) -> list[dict[str, Any]]:
        return self._read("closed_issues", repo)

    def open_pulls(self, repo: str) -> list[dict[str, Any]]:
        return self._read("open_pulls", repo)

    def _count(self, repo: str, number: int) -> int:
        return sum(1 for c in self.posted if c["repo"] == repo and c["number"] == number)

    def _mine(self, repo: str, number: int) -> dict[str, Any] | None:
        return next((i for i in self.created if i["repo"] == repo and i["number"] == number), None)

    def issue(self, repo: str, number: int) -> dict[str, Any]:
        got = self._mine(repo, number)
        if got is None:
            return dict(self.real.issue(repo, number))
        return {"number": number, "state": "open", "state_reason": "", "closed_at": "", "url": got["url"],
                "comments": self._count(repo, number), "is_pull_request": False}

    def issue_comments(self, repo: str, number: int) -> list[dict[str, Any]]:
        base = [] if self._mine(repo, number) is not None else list(self.real.issue_comments(repo, number))
        return [*base, *({k: v for k, v in c.items() if k not in ("repo", "number")}
                         for c in self.posted if c["repo"] == repo and c["number"] == number)]

    def body_of(self, repo: str, number: int) -> str:
        """The body of an issue of the loop the overlay has read or made; empty when it holds none."""
        got = self._mine(repo, number)
        if got is not None:
            return str(got["body"])
        for state in ("open", "closed"):
            rows = self.shared.get(("loop_issues", repo, state))
            for i in rows if isinstance(rows, list) else ():
                if i.get("number") == number:
                    return str(i.get("body") or "")
        return ""

    def create(self, repo: str, title: str, body: str, labels: list[str]) -> str:
        n = OVERLAY_BASE + len(self.created) + 1
        url = f"https://preview.invalid/{repo}/issues/{n}"
        self.created.append({"repo": repo, "number": n, "url": url, "body": body, "title": title,
                             "state_reason": "", "closed_at": "", "created_at": datetime.now(UTC).isoformat()})
        return url

    def comment(self, repo: str, number: int, body: str) -> str:
        cid = OVERLAY_BASE + len(self.posted) + 1
        self.posted.append({"repo": repo, "number": number, "id": cid, "text": body, "author_kind": "other",
                            "created_at": "", "standing": False})
        return f"https://preview.invalid/{repo}/issues/{number}#issuecomment-{cid}"

    def comment_id(self, url: str) -> int:
        m = re.search(r"#issuecomment-(\d+)$", str(url))
        return int(m.group(1)) if m else 0

    def edit_comment(self, repo: str, number: int, comment_id: int, body: str) -> None:
        for c in self.posted:
            if c["id"] == comment_id:
                c["text"] = body

    def reopen(self, repo: str, number: int) -> None:
        return None

    def __getattr__(self, name: str) -> Any:
        return getattr(self.real, name)


def _thread_findings(root: Path, workflow: str, task: str) -> list[dict[str, Any]] | None:
    """The findings a thread stores; None when its document cannot be read."""
    path = findings_path(root, workflow, task)
    if not path.is_file():
        return []
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(doc, dict) or not isinstance(doc.get("findings"), list):
            return None
    except (OSError, ValueError):
        return None
    return read_findings(root, workflow, task)


def _candidates(root: Path, workflow: str, task: str, spec: Any, mine: list[dict[str, Any]],
                declared: Mapping[str, Any] | None) -> list[filing.Candidate]:
    """The loop child's candidates of a thread's stored findings: the judge's recorded answers stand for its session."""
    fps = {str(f.get("fingerprint")) for f in mine}
    latest = child._latest(mine, fps)
    context: dict[str, Any] = {"records": child._records(root, workflow, task),
                               "mode": getattr(spec, "improvement_mode", None), "declared": declared,
                               "rates_root": root, "rates_version": None,
                               "own_repository": child._own_repository({}, root)}
    faults = [f for f in latest if f.get("class") == "fault" and f.get("lens") not in ("outcome", "review", "defect")]
    recorded = child.recorded_judgements(root, workflow, task)
    judged: dict[tuple[str, tuple[str, ...]], dict[str, Any]] = {}
    for f in faults:
        fp, ids = child._ids_key(f)
        prior = next((a for got, a in reversed(recorded.get(fp, [])) if cause_ids.counts(got, ids)), None)
        if prior is not None:
            judged[(fp, ids)] = prior
    try:
        earlier = filing.answers_by_ids(root, workflow, exclude=child.loop_log(root, workflow, task))
    except Exception:  # noqa: BLE001 - best effort: no answers
        earlier = {}
    try:
        threads_final = filing.final_threads(root, workflow, task)
    except Exception:  # noqa: BLE001
        threads_final = 1
    try:
        answered = pause_facts.of(root, workflow, task, faults)
    except Exception:  # noqa: BLE001
        answered = {}
    out: list[filing.Candidate] = []
    for f in latest:
        lens = f.get("lens")
        if lens in ("review", "cost"):
            continue
        if lens == "defect":
            out.append(filing.Candidate(finding=f, lens="defect", request_digest=f.get("request_digest"), **context))
            continue
        if lens == "outcome":
            out.append(filing.Candidate(finding=f, lens="outcome", calibrated=False,
                                        request_digest=f.get("request_digest"), **context))
            continue
        fp, ids = child._ids_key(f)
        j = judged.get((fp, ids))
        if str(f.get("cause") or "").split(":", 1)[0] == filing.THREAD_COUNT_CAUSE:
            same = [g for g in cause_ids.counted(mine, f) if g.get("fingerprint") == f.get("fingerprint")]
            f = {**f, "count": sum(int(g.get("count") or 0) for g in same)}
        out.append(filing.Candidate(
            finding=f, lens="friction", confidence=j["confidence"] if j else None, attributed=bool(j and j["attributed"]),
            request_digest=f.get("request_digest"),
            earlier_answers=[flag for got, flag in earlier.get(fp, ()) if cause_ids.counts(got, ids)],
            threads_final=threads_final, facts=answered.get(fp, {}), **context))
    return out


def _decide(root: Path, workflow: str, cands: Sequence[filing.Candidate], history: list[dict[str, Any]],
            repo: str) -> list[filing.Decision]:
    decisions = [filing.decide(c, history, repo) for c in cands]
    with contextlib.suppress(Exception):  # the hold above `decide`, as the child applies it
        reruns = hold.rerun_map(root, workflow)
        decisions = [hold.apply(d, history, reruns) for d in decisions]
    return decisions


def _rule(over: Overlay, repo: str, number: int, ds: Sequence[filing.Decision], bound: Mapping[str, str],
          key: str) -> str:
    """Which rule met the cause with the issue (PVW-B2)."""
    if key in bound:
        return bound[key]
    f = ds[0].candidate.finding
    lines = set(over.body_of(repo, number).splitlines())
    if filing._cause_line(key) in lines:
        return "cause_line"
    if filing._cause_line(cause_ids.plain_key(f)) in lines:
        return "cause_without_key_ids"
    if any(filing._marker_line(str(d.candidate.finding.get("fingerprint"))) in lines for d in ds):
        return "fingerprint_line"
    return "companion"


def _rows(rows: dict[str, dict[str, Any]], decisions: Sequence[filing.Decision], results: Sequence[dict[str, Any]],
          over: Overlay, thread: str) -> int:
    """Folds one thread's filing results into the cause rows; returns how many issues the filing opened."""
    by_key: dict[str, list[filing.Decision]] = {}
    keys_of: dict[str, list[str]] = {}
    for d in decisions:
        k = filing.cause_key(d.candidate.finding)
        by_key.setdefault(k, []).append(d)
        keys_of.setdefault(str(d.candidate.finding.get("fingerprint")), [])
        if k not in keys_of[str(d.candidate.finding.get("fingerprint"))]:
            keys_of[str(d.candidate.finding.get("fingerprint"))].append(k)

    def key_of(r: Mapping[str, Any], fp: Any = None) -> str | None:
        got = keys_of.get(str(fp if fp is not None else r.get("fingerprint")), [])
        if len(got) > 1 and fp is None and r.get("cause_key") in got:  # a fingerprint of two causes names its own
            return str(r["cause_key"])  # (a following row's `cause_key` is its report's, so one cause never reads it)
        return got[0] if got else None

    bound: dict[str, str] = {}
    for r in results:
        if r.get("op") == "bound":
            bound[str(r.get("cause_key"))] = "binding"
        elif r.get("op") == "prebound":
            bound[str(r.get("cause_key"))] = "pre_bind"
    opened = 0

    def put(key: str | None, outcome: str, **extra: Any) -> None:
        if key is None or key not in by_key:
            return
        ds = by_key[key]
        old = rows.get(key)
        if old is None or (old["outcome"] == "recorded" and outcome != "recorded"):
            rows[key] = {"cause": str(ds[0].candidate.finding.get("cause") or ""), "cause_key": key,
                         "workflow": str(ds[0].candidate.finding.get("workflow") or ""), "threads": [thread],
                         "outcome": outcome, **extra}
        elif thread not in old["threads"]:
            old["threads"].append(thread)

    for r in results:
        op = r.get("op")
        key = key_of(r)
        if op == "filed":
            opened += 1
            put(key, "open")
        elif op in ("commented", "comment_edited"):
            number = int(r.get("number") or 0)
            if number >= OVERLAY_BASE:
                put(key, "open")
            elif key is not None and key in by_key:
                put(key, "meets", number=number, rule=_rule(over, str(r.get("repo") or ""), number, by_key[key], bound, key))
        elif op == "muted":
            put(key, "meets", number=mutes.issue_number(r.get("url")), rule="mute")
        elif op == "grouped":
            lead = key_of(r, r.get("with"))
            put(key, "follows", leads=[str(by_key[lead][0].candidate.finding.get("cause") or "")] if lead in by_key else [])
        elif op == "list_unreadable":
            put(key, "not_decided", unread=str(r.get("list") or ""))
        elif op == "binding_unreadable":
            put(key, "not_decided", unread="binding")
        elif op == "recorded":
            put(key, "recorded", reason=str(r.get("reason") or ""))
    return opened


def _copy_reads(root: Path, tmp: Path, hide_loop: bool) -> None:
    """PVW-B6: what a filing reads from the state root besides the findings (the proposal records, the recorded fixes
    and, while the loop's own issues show, its running comments) is copied to the scratch root, so that the preview finds
    what a filing finds and the real root is never written."""
    from tempergraph.improve import fixes, running_comment

    with contextlib.suppress(OSError):
        if (root / "improve" / "proposals").is_dir():
            shutil.copytree(root / "improve" / "proposals", tmp / "improve" / "proposals", dirs_exist_ok=True)
    for rel in (Path(fixes.STORE), *(() if hide_loop else (Path(running_comment.FILE),))):
        with contextlib.suppress(OSError):
            (tmp / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(root / rel, tmp / rel)


def _pass(root: Path, threads: Sequence[tuple[str, str]], data: Mapping[tuple[str, str], list[dict[str, Any]]],
          specs: Mapping[str, Any], host: Any, *, hide_loop: bool, shared: dict[tuple[str, ...], Any],
          now: datetime) -> tuple[int, dict[str, dict[str, Any]]]:
    """One run of the filing over the threads in order, in a temporary state root; the issues it would open."""
    over = Overlay(real=host, shared=shared, hide_loop=hide_loop)
    rows: dict[str, dict[str, Any]] = {}
    opened = 0
    with tempfile.TemporaryDirectory(prefix="tempergraph-preview-") as scratch:
        tmp = Path(scratch)
        if not hide_loop:
            with contextlib.suppress(OSError):
                shutil.copyfile(root / bindings.FILE, tmp / bindings.FILE)
        _copy_reads(root, tmp, hide_loop)
        outbox = filing.Outbox.at(tmp)
        for n, (wf, task) in enumerate(threads, 1):
            sys.stderr.write(f"preview: thread {n} of {len(threads)}\n")  # PVW-B7
            spec = specs.get(wf)
            declared = None
            if spec is not None:
                with contextlib.suppress(Exception):
                    declared = child.declared_names(spec)
            history = [f for (w, t), fs in data.items() if (w, t) != (wf, task) for f in fs]
            cands = _candidates(root, wf, task, spec, data[(wf, task)], declared)
            decisions = _decide(root, wf, cands, history, str(getattr(spec, "issue_repository", "") or ""))
            try:
                from tempergraph.improve.record import _jsonl

                reported = [r for r in _jsonl(child.loop_log(root, wf, task)) if r.get("events") and r.get("repository")
                            and r.get("op") in ("filed", "commented", "comment_edited", "grouped", "redelivered")
                            and (r.get("url") or r.get("number"))]
            except Exception:  # noqa: BLE001
                reported = []
            results = filing.file(decisions, over, outbox, now=now, issue_cap=None, earlier=reported, hold=False)
            opened += _rows(rows, decisions, results, over, f"{wf}/{task}")
    return opened, rows


def run(root: Path, host: CodeHost, specs: Mapping[str, Any], now: datetime | None = None) -> dict[str, Any]:
    """PVW-B1 to PVW-B5: the document of the preview. Writes no file of `root` and sends `host` no write request."""
    now = now or datetime.now(UTC)
    data: dict[tuple[str, str], list[dict[str, Any]]] = {}
    unread: list[str] = []
    base = root / "runs"
    for wf_dir in sorted(base.iterdir()) if base.is_dir() else ():
        for task_dir in sorted(wf_dir.iterdir()) if wf_dir.is_dir() else ():
            if not task_dir.is_dir():
                continue
            got = _thread_findings(root, wf_dir.name, task_dir.name)
            if got is None:
                unread.append(f"{wf_dir.name}/{task_dir.name}")
            elif got:
                data[(wf_dir.name, task_dir.name)] = got
    order = sorted(data, key=lambda k: (min(str(f.get("at") or "") for f in data[k]), k))
    shared: dict[tuple[str, ...], Any] = {}
    from tempergraph.improve import proposals as prp

    with prp.memo_clusters():  # PVW-B7: the clusters of a workflow do not change while the preview runs
        opened, rows = _pass(root, order, data, specs, host, hide_loop=False, shared=shared, now=now)
        would, _ = _pass(root, order, data, specs, host, hide_loop=True, shared=shared, now=now)
    return {"schema_version": 1, "threads": len(order), "threads_not_read": sorted(unread), "to_open": opened,
            "would_have_made": would, "causes": list(rows.values())}


def text(doc: Mapping[str, Any]) -> str:
    """The document as lines: the numbers first, then each cause."""
    out = [f"threads read: {doc['threads']}",
           *(f"thread not read: {t}" for t in doc["threads_not_read"]),
           f"issues to open: {doc['to_open']}",
           f"issues the rules would have made with none of the loop's own: {doc['would_have_made']}"]
    for r in doc["causes"]:
        what = {"open": "would open a new issue", "meets": f"meets #{r.get('number')} by {r.get('rule')}",
                "follows": f"follows in the report of {', '.join(r.get('leads') or ['none'])}",
                "not_decided": f"not decided: could not read the {r.get('unread')} list",
                "recorded": f"recorded only ({r.get('reason')})"}[r["outcome"]]
        out.append(f"{r['cause']} [{', '.join(r['threads'])}]: {what}")
    return "\n".join(out) + "\n"
