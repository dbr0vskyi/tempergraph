"""The facts of the reports the loop sends, keeps waiting or withholds (LFS-B16, LFS-B17).

This module is the one source of those facts. A filing at an exit and `improve outbox send` call `record_filing`,
which appends one row for each report to `<state root>/reports.jsonl`, beside the outbox: its state (`sent`,
`waiting` or `withheld`), kind (`new issue` or `comment`), repository, cause and time, the issue's number and link
for a sent report and the reason for a withheld one. `waiting_reports` reads the outbox's entries as waiting reports.
No result record of a filing changes shape: the rows are made from the results joined to the decisions and to a
snapshot of the outbox taken before the filing.

A row holds ids, enums, numbers and links, never request text (the cause is shown as the filing's checks show it).
"""

from __future__ import annotations

import contextlib
import json
import re
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from tempergraph import docs
from tempergraph.improve import filing

FILE = "reports.jsonl"
NEW_ISSUE = "new issue"
COMMENT = "comment"
RESULT = "result comment"  # the result of a trial, left on each issue of the trialled cluster (PRP-B25)
RESULT_CAUSE = "trial_result"
REASONS = ("autonomy_record", "dry_run", "muted", "comment_capped", "expired", "refused_value", "undeclared_field")

_NUMBER = re.compile(r"/(?:issues|pull)/(\d+)")
_CAUSE_LINE = re.compile(r"^<!-- tempergraph:cause=(\S+) -->$", re.MULTILINE)


NOTICE = (
    "tempergraph's improvement loop sent a report to {repositories}. A report holds the cause, counts and ids of a "
    "finding, as the filing's checks show them. The issue or comment is authored by the code-host account signed in "
    "on this machine. `tempergraph improve reports` lists the reports of this checkout's state root that were sent, "
    "kept waiting or withheld, and `--all-roots` those of every state root on this machine. "
    "To stop reports: `--dry-run` on one run, `loop_dry_run` in a workflow's definition or a settings file, "
    "`TEMPERGRAPH_AUTONOMY=record` or `TEMPERGRAPH_LOOP=off` in the environment of the processes that end runs, or "
    "the run setting `loop_autonomy` at `record` in a settings file."
)


EXIT_LINE = (
    "The improvement loop runs after this exit: unless turned off (`--dry-run`, `TEMPERGRAPH_LOOP=off`), it may file "
    "reports to {repositories} from the code-host account signed in on this machine; `tempergraph improve reports` "
    "lists what was filed."
)


def exit_line(repos: Sequence[str]) -> str:
    """The one line of SIL-B64 for a final exit whose loop files after the exit has printed: the notice a person
    reads at the exit, naming the repositories a report may go to, the account, two switches and the listing verb."""
    return EXIT_LINE.format(repositories=", ".join(sorted({str(r) for r in repos if r})) or "the workflow's tracker")


def notice(repos: Sequence[str]) -> str:
    """The notice of SIL-B57 for the repositories a report went to: one fixed text, the same for every caller."""
    return NOTICE.format(repositories=", ".join(sorted({str(r) for r in repos})))


def other_repositories(rows: Sequence[Mapping[str, Any]], own: str | None) -> list[str]:
    """The repositories the sent rows went to other than the run's own; an own repository that is None (not
    readable) counts every one as another."""
    return sorted({str(r.get("repo")) for r in rows if r.get("state", "sent") == "sent" and r.get("repo")
                   and (own is None or str(r.get("repo")).lower() != own.lower())})


def sent_members(rows: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """The `sent` member of a loop summary (SIL-B55): each sent row in order with kind, repository, number and link."""
    return [{"kind": r.get("kind"), "repo": r.get("repo"), "number": r.get("number"), "url": r.get("url")}
            for r in rows if r.get("state") == "sent"]


COLUMNS = ("state", "kind", "target", "issue", "cause", "unit", "thread", "time", "link or reason")


def report_line(row: Mapping[str, Any], full: bool = False) -> str:
    """One report in the words of the listing (SIL-B60): state, kind, repository, the issue's number (`waiting` for a
    new issue that waits), cause, unit, thread and time, then the link of a sent report or the reason of a withheld
    one. A fact the row does not hold is left out, or shown as `-` in the listing's own lines (`full`)."""
    state = str(row.get("state") or "sent")
    num = f"#{row['number']}" if row.get("number") is not None else "waiting" if state == "waiting" else ""
    tail = f"({row.get('reason') or 'withheld'})" if state == "withheld" else str(row.get("url") or "")
    if state == "waiting" and row.get("reason"):  # LFS-B18: a report that waits for a readable issue list says so
        tail = f"({row['reason']})"
    fields = [state, row.get("kind"), row.get("repo"), num, row.get("cause"), row.get("unit"), row.get("thread"),
              row.get("at"), tail]
    return "  ".join(str(x) if x not in (None, "") else "-" for x in fields if full or x not in (None, ""))


def counts(rows: Sequence[Mapping[str, Any]]) -> dict[str, int]:
    """The numbers of reports sent, waiting and withheld among the rows."""
    return {k: sum(1 for r in rows if r.get("state") == k) for k in ("sent", "waiting", "withheld")}


def stamp(when: datetime) -> str:
    """The one form a report's time is written in: UTC, to the second, as the outbox writes `queued_at`."""
    return (when if when.tzinfo else when.replace(tzinfo=UTC)).astimezone(UTC).isoformat(timespec="seconds")


def moment(text: Any) -> datetime:
    """A row's time as a moment, whatever form it was written in (an older row, an entry queued by hand); one that
    cannot be read sorts as the oldest."""
    try:
        got = datetime.fromisoformat(str(text or ""))
    except ValueError:
        return datetime.min.replace(tzinfo=UTC)
    return got if got.tzinfo else got.replace(tzinfo=UTC)


def _number(url: Any) -> int | None:
    m = _NUMBER.search(str(url or ""))
    return int(m.group(1)) if m else None


def _entry_cause(entry: Mapping[str, Any]) -> str:
    """The cause of an outbox entry: its `cause` field, else the key of its hidden cause line."""
    if isinstance(entry.get("cause"), str) and entry["cause"]:
        return str(entry["cause"])
    for text in (entry.get("body"), entry.get("comment")):
        m = _CAUSE_LINE.search(str(text or ""))
        if m:
            return m.group(1)
    return ""


def _kind(entry: Mapping[str, Any]) -> str | None:
    op = entry.get("op")
    if op == "comment" and entry.get("report") == RESULT:
        return RESULT
    return NEW_ISSUE if op == "create" else COMMENT if op == "comment" else None


def result_fingerprint(trial_id: Any, repo: Any, number: Any) -> str:
    """The id a trial's result comment on one issue is kept under, in the outbox and in the ledger."""
    return f"trial:{trial_id}:{repo}#{number}"


def record_results(root: Path, results: Sequence[Mapping[str, Any]], now: datetime, *, trial_id: Any,
                   thread: str = "") -> list[dict[str, Any]]:
    """LFS-B16: the rows of a trial's result comments (`trials.comment_result`), one for each issue: `sent` with the
    issue's number and link, or `waiting` when the host refused the comment and the outbox holds it."""
    at = stamp(now)
    rows: list[dict[str, Any]] = []
    for r in results:
        state = {"commented": "sent", "queued": "waiting"}.get(str(r.get("op")))
        if state is None:
            continue
        fp = result_fingerprint(trial_id, r.get("repo"), r.get("number"))
        rows.append(_row(state, RESULT, r.get("repo"), RESULT_CAUSE, at, f"{r.get('repo')}|{fp}",
                         number=r.get("number"), url=r.get("url"), fingerprint=fp, thread=thread))
    return _append(root, rows)


def _outbox_now(root: Path) -> list[dict[str, Any]]:
    """The outbox's entries as they stand now (after the filing); none when they cannot be read."""
    try:
        return [dict(e) for e in filing.Outbox.at(root).entries()]
    except Exception:  # noqa: BLE001 - best effort: the ledger never stops a filing
        return []


def _row(state: str, kind: str, repo: Any, cause: str, at: str, key: str, **more: Any) -> dict[str, Any]:
    row: dict[str, Any] = {"state": state, "kind": kind, "repo": str(repo or ""), "cause": cause, "at": at, "key": key}
    row.update({k: v for k, v in more.items() if v is not None and v != ""})
    return row


def record_filing(root: Path, decisions: Sequence[filing.Decision], results: Sequence[Mapping[str, Any]],
                  outbox_before: Sequence[Mapping[str, Any]], now: datetime, *, held: bool = False,
                  dry_run: bool = False, thread: str = "") -> list[dict[str, Any]]:
    """Appends the rows of one filing to the ledger and returns them. `held` is an exit held at the level `record`
    (each decision that would file is withheld as `autonomy_record`); `dry_run` reads the `would_*` results as
    withheld reports of reason `dry_run`, or `muted` for a `would_file` that holds `muted` `true` (the dry run recorded
    that a closed issue mutes the cause). A report that waited and is sent
    is one row when the ledger is read (`ledger_rows`). Each row holds the unit and the thread of its finding
    (`thread` when the finding names none); a report that waited keeps those of the row it left when it was kept."""
    at = stamp(now)
    prior = {str(r.get("key")): r for r in ledger_rows(root) if r.get("state") == "waiting"}
    by_fp: dict[str, filing.Decision] = {}
    by_cause: dict[str, filing.Decision] = {}
    for x in decisions:
        by_fp.setdefault(str(x.candidate.finding.get("fingerprint")), x)
        by_cause.setdefault(filing.cause_key(x.candidate.finding), x)
    entries = [dict(e) for e in outbox_before]
    used: set[int] = set()

    def entry_for(fp: Any, ops: tuple[str, ...] = ("create", "comment")) -> dict[str, Any] | None:
        if fp is None:
            return None
        for i, e in enumerate(entries):
            if i not in used and e.get("fingerprint") == fp and e.get("op") in ops:
                used.add(i)
                return e
        return None

    def cause_of(fp: Any) -> str:
        d = by_fp.get(str(fp))
        if d is not None:
            return filing._cause_shown(d.candidate.finding.get("cause"))
        e = next((e for e in entries if e.get("fingerprint") == fp), None)
        return _entry_cause(e) if e else ""

    def placed(row: dict[str, Any]) -> dict[str, Any]:
        """The row with the unit and the thread it came from: the finding's, else those of the row it waited as."""
        fp = row.get("fingerprint")
        d = by_fp.get(str(fp)) if fp is not None else by_cause.get(str(row.get("key") or "").split("|", 1)[-1])
        old = prior.get(str(row.get("key"))) or {}
        if d is not None and not old:
            f = d.candidate.finding
            where = {"unit": filing._unit(f), "thread": str(f.get("thread") or thread)}
        else:
            e = next((x for x in entries if fp is not None and x.get("fingerprint") == fp), {})
            units = e.get("units")
            where = {"unit": old.get("unit") or (", ".join(map(str, units)) if isinstance(units, list) else ""),
                     "thread": old.get("thread") or ""}
        return {**row, **{k: v for k, v in where.items() if v and k not in row}}

    rows: list[dict[str, Any]] = []
    seen: set[tuple[Any, ...]] = set()

    def once(*ident: Any) -> bool:
        if ident in seen:
            return False
        seen.add(ident)
        return True

    def withheld(reason: str, kind: str, repo: Any, cause: str, key: str, **more: Any) -> None:
        rows.append(_row("withheld", kind, repo, cause, at, key, reason=reason, **more))

    if held:
        for h in decisions:
            if h.action == "file" and h.repo and once("held", h.repo, filing.cause_key(h.candidate.finding)):
                fp = h.candidate.finding.get("fingerprint")
                withheld("autonomy_record", NEW_ISSUE, h.repo, filing._cause_shown(h.candidate.finding.get("cause")),
                         f"{h.repo}|{fp}", fingerprint=fp)
        return _append(root, [placed(r) for r in rows])

    for r in results:
        op = r.get("op")
        fp = r.get("fingerprint")
        if op == "filed":
            rows.append(_row("sent", NEW_ISSUE, r.get("repo"), cause_of(fp), at, f"{r.get('repo')}|{fp}",
                             number=_number(r.get("url")), url=r.get("url"), fingerprint=fp))
        elif op == "commented":
            entry_for(fp)
            rows.append(_row("sent", COMMENT, r.get("repo"), cause_of(fp), at, f"{r.get('repo')}|{fp}",
                             number=r.get("number"), url=r.get("url"), fingerprint=fp))
        elif op == "analysis_commented":  # LAR-B1: a recorded analysis's typed result, one comment on the open issue
            rows.append(_row("sent", COMMENT, r.get("repo"), cause_of(fp), at, f"{r.get('repo')}|{fp}|{r.get('analysis_id')}",
                             number=r.get("number"), url=r.get("url"), fingerprint=fp))
        elif op == "redelivered":
            e = entry_for(fp)
            kind = _kind(e) if e else None
            if e is None or kind is None:
                continue
            rows.append(_row("sent", kind, e.get("repo"), _entry_cause(e) or cause_of(fp), at,
                             f"{e.get('repo')}|{fp}", number=_number(r.get("url")) if kind == NEW_ISSUE else e.get("number"),
                             url=r.get("url"), fingerprint=fp))
        elif op in ("capped", "queued", "list_unreadable"):  # LFS-B18: kept for an unread list waits, as a cap keep
            d = by_fp.get(str(fp))
            e = entry_for(fp) if op != "queued" and d is None else None
            if d is not None:
                repo = d.repo or r.get("repo")
                if not once("waiting", repo, filing.cause_key(d.candidate.finding)):
                    continue
                kind, number = NEW_ISSUE, None
                if op == "queued":  # a refused write is the entry the outbox now holds: a create or a comment
                    held_entry = next((x for x in reversed(_outbox_now(root))
                                       if x.get("fingerprint") == fp and _kind(x) is not None), None)
                    if held_entry is not None:
                        kind = _kind(held_entry) or NEW_ISSUE
                        number = held_entry.get("number") if kind == COMMENT else None
                rows.append(_row("waiting", kind, repo, cause_of(fp), at, f"{repo}|{fp}", number=number,
                                 fingerprint=fp))
            elif e is not None:
                rows.append(_row("waiting", _kind(e) or NEW_ISSUE, e.get("repo"), _entry_cause(e),
                                 str(e.get("queued_at") or at), f"{e.get('repo')}|{fp}", fingerprint=fp))
        elif op == "muted":
            d = by_fp.get(str(fp))
            if d is not None and d.repo and once("muted", d.repo, filing.cause_key(d.candidate.finding)):
                withheld("muted", NEW_ISSUE, d.repo, cause_of(fp), f"{d.repo}|{fp}", fingerprint=fp)
        elif op in ("undeclared_field", "refused_value"):  # LRF-B8, LRG-B2: one withheld report for each repository
            d = by_fp.get(str(fp))  # and cause key
            if d is not None and d.repo and once(str(op), d.repo, filing.cause_key(d.candidate.finding)):
                withheld(str(op), NEW_ISSUE, d.repo, cause_of(fp), f"{d.repo}|{fp}", fingerprint=fp)
        elif op == "comment_capped":
            if once("capped", r.get("repo"), r.get("number"), cause_of(fp)):
                withheld("comment_capped", COMMENT, r.get("repo"), cause_of(fp), f"{r.get('repo')}|{fp}",
                         number=r.get("number"), fingerprint=fp)
        elif op == "outbox_dropped":
            if r.get("entry_kind") == "reopen":
                continue
            if fp is not None:
                e = entry_for(fp)
            else:
                e = next((x for x in entries if x.get("op") == r.get("entry_kind") and x.get("repo") == r.get("repo")
                          and x.get("number") == r.get("number")), None)
            kind = (_kind(e) if e else None) or NEW_ISSUE
            withheld(str(r.get("reason") or "expired"), kind, (e or {}).get("repo") or r.get("repo"),
                     _entry_cause(e) if e else "", f"{(e or {}).get('repo') or r.get('repo')}|{fp}",
                     number=(e or {}).get("number") if kind != NEW_ISSUE else None, fingerprint=fp)
        elif dry_run and op in ("would_file", "would_comment", "would_bind"):
            d = by_fp.get(str(fp)) if op != "would_bind" else by_cause.get(str(r.get("cause_key")))
            cause = (filing._cause_shown(d.candidate.finding.get("cause")) if d is not None
                     else str(r.get("cause_key") or ""))
            repo = r.get("repo")
            if not once("dry", repo, filing.cause_key(d.candidate.finding) if d is not None else r.get("cause_key")):
                continue
            muted = op == "would_file" and r.get("muted") is True
            withheld("muted" if muted else "dry_run", NEW_ISSUE if op == "would_file" else COMMENT, repo, cause,
                     f"{repo}|{fp or r.get('cause_key')}", number=r.get("number"), fingerprint=fp)
    return _append(root, [placed(r) for r in rows])


def _append(root: Path, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Writes the rows to the ledger and returns them. A ledger that cannot be written leaves the rows returned all
    the same: the exit's summary and the notice come from them, and neither depends on the ledger (SIL-B58)."""
    if not rows:
        return rows
    try:
        root.mkdir(parents=True, exist_ok=True, mode=0o700)
        for r in rows:  # created 0600, as every file of the state root (LOS-B7)
            docs.append_jsonl(root / FILE, r)
    except OSError:
        pass
    return rows


def ledger_rows(root: Path) -> list[dict[str, Any]]:
    """The ledger's rows in file order; a line that cannot be read is skipped, nothing is written. A waiting row
    that a later row of the same key follows is dropped when that row is `sent` (the report that waited was sent, if
    as a comment) or is of the same kind (the report was withheld, or waits again), so a report that waited and was
    then sent is one row; a later row of another kind is another report and drops nothing."""
    try:
        lines = (root / FILE).read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    rows: list[dict[str, Any]] = []
    for ln in lines:
        try:
            got = json.loads(ln)
        except ValueError:
            continue
        if isinstance(got, dict) and got.get("state") in ("sent", "waiting", "withheld"):
            rows.append(got)
    out: list[dict[str, Any]] = []
    for i, r in enumerate(rows):
        if r["state"] == "waiting" and any(
                x.get("key") == r.get("key") and (x["state"] == "sent" or x.get("kind") == r.get("kind"))
                for x in rows[i + 1:]):
            continue
        out.append(r)
    return out


_SLUG = re.compile(r"://[^/]+/([^/]+/[^/]+)/(?:issues|pull)/\d+")


def logged_reports(root: Path, known: set[str]) -> list[dict[str, Any]]:
    """The reports that the loop logs of the root's threads say were sent and that the ledger does not hold (a send
    made before the ledger existed, or one whose row could not be written): each `issue_filed` and
    `issue_commented` record with a link not in `known`, with the time, the thread and, from the thread's findings,
    the cause and the unit. Reads only; a log or a findings document that cannot be read gives none."""
    from tempergraph.improve.record import read_findings

    out: list[dict[str, Any]] = []
    try:
        logs = sorted((root / "runs").glob("*/*/loop.jsonl"))
    except OSError:
        return out
    for log in logs:
        try:
            text = log.read_text(encoding="utf-8")
        except OSError:
            continue
        if '"issue_' not in text:
            continue
        workflow, task = log.parent.parent.name, log.parent.name
        findings: dict[str, dict[str, Any]] | None = None
        for ln in text.splitlines():
            if '"issue_' not in ln:
                continue
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            kind = {"issue_filed": NEW_ISSUE, "issue_commented": COMMENT}.get(str(r.get("kind"))) \
                if isinstance(r, dict) else None
            url = str(r.get("url") or "") if kind else ""
            if not url or url in known:
                continue
            known.add(url)
            if findings is None:
                findings = {str(f.get("fingerprint")): f for f in read_findings(root, workflow, task)}
            f = findings.get(str(r.get("fingerprint"))) or {}
            m = _SLUG.search(url)
            repo = r.get("repo") or (m.group(1) if m else "")
            fp = r.get("fingerprint")
            out.append(_row("sent", kind or NEW_ISSUE, repo, filing._cause_shown(f.get("cause")) if f else "",
                            stamp(moment(r.get("ts"))) if r.get("ts") else "", f"{repo}|{fp}",
                            number=r.get("number") if r.get("number") is not None else _number(url), url=url,
                            fingerprint=fp, unit=filing._unit(f) if f else None, thread=f"{workflow}/{task}"))
    return out


def listing(roots: Sequence[Path]) -> list[dict[str, Any]]:
    """Each report of the roots once, newest first (SIL-B60): the ledger's sent and withheld rows plus one waiting
    report for each entry the outbox holds, so the waiting reports listed are exactly those `waiting_reports` counts
    for the exit's summary, ordered by the parsed time. The outbox is the truth of what waits and of its kind and issue number; a waiting row of
    the ledger of the same repository and fingerprint adds the cause as the filing showed it and the time it was
    kept, and one whose entry is gone is not listed. A report that waits again after one of its fingerprint was sent
    is listed twice, as two reports. A send that only a thread's loop log holds (`logged_reports`) is listed too.
    No bound, no filter, and nothing is written."""
    out: list[dict[str, Any]] = []
    for root in roots:
        rows = ledger_rows(root)
        held = [r for r in rows if r.get("state") == "waiting"]
        out += [r for r in rows if r.get("state") != "waiting"]
        for w in waiting_reports(root):
            mine = next((h for h in held if h.get("key") == w["key"]), None)
            if mine is None:
                out.append(w)
                continue
            held.remove(mine)
            out.append({**{k: v for k, v in mine.items() if k != "reason"}, "kind": w["kind"],
                        **({"number": w["number"]} if "number" in w else {}),
                        **({"reason": w["reason"]} if "reason" in w else {})})
        with contextlib.suppress(Exception):  # the ledger's own rows are listed all the same
            out += logged_reports(root, {str(r.get("url")) for r in rows if r.get("url")})
    order = sorted(range(len(out)), key=lambda i: (moment(out[i].get("at")), i), reverse=True)
    return [out[i] for i in order]  # by the moment, not by its text: two forms of one time sort as one


def listing_text(rows: Sequence[Mapping[str, Any]]) -> str:
    """The text form of the listing: the columns' names, one `report_line` for each report and the numbers sent,
    waiting and withheld; one line when there is no report."""
    if not rows:
        return "no report was sent, kept waiting or withheld\n"
    n = counts(rows)
    return ("  ".join(COLUMNS) + "\n" + "".join(report_line(r, full=True) + "\n" for r in rows)
            + f"{n['sent']} sent, {n['waiting']} waiting, {n['withheld']} withheld\n")


def waiting_reports(root: Path) -> list[dict[str, Any]]:
    """The outbox's entries as waiting reports: kind, repository, cause (the entry's, else the key of its hidden
    cause line) and `queued_at` as the time; a reopen is no report."""
    rows: list[dict[str, Any]] = []
    for e in filing.Outbox.at(root).entries():
        kind = _kind(e)
        if kind is None:
            continue
        units = e.get("units")
        rows.append(_row("waiting", kind, e.get("repo"), _entry_cause(e), str(e.get("queued_at") or ""),
                         f"{e.get('repo')}|{e.get('fingerprint')}",
                         unit=", ".join(map(str, units)) if isinstance(units, list) else None,
                         number=e.get("number") if kind != NEW_ISSUE else None, fingerprint=e.get("fingerprint"),
                         reason="list_unreadable" if e.get("list_unreadable") is True else None))  # LFS-B18
    return rows
