"""Cause analysis of one cluster (CAN): the record store.

Records live under the state root: `improve/analyses/<analysis_id>.json`, one per analysis, whatever its
state (`recorded`, `no_cause_found`, `refused`). Session files live in `improve/analyses/sessions/`.
"""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import uuid
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from tempergraph.docs import write_json
from tempergraph.improve.proposals import SIDE, Added, ProposalError, _request_shingles, literal_hits
from tempergraph.improve.review import FENCE
from tempergraph.store.layout import now_iso

ANALYSES_DIR = "improve/analyses"


def new_analysis_id() -> str:
    return uuid.uuid4().hex[:12]


def analyses_dir(root: Path) -> Path:
    return root / ANALYSES_DIR


def write_record(root: Path, rec: Mapping[str, Any]) -> dict[str, Any]:
    out = {"schema_version": 1, **dict(rec)}
    write_json(analyses_dir(root) / f"{out['analysis_id']}.json", out)
    return out


def load_analysis(root: Path, analysis_id: str) -> dict[str, Any]:
    if not re.match(r"^[A-Za-z0-9_-]{1,64}$", analysis_id):
        raise ProposalError(f"{analysis_id!r} is not an analysis id")
    path = analyses_dir(root) / f"{analysis_id}.json"
    if not path.is_file():
        raise ProposalError(f"no analysis {analysis_id}")
    return _read(path)


def _read(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: not a JSON object")
    return data


def list_records(root: Path, workflow: str) -> list[dict[str, Any]]:
    """Every readable record of the workflow; a file that cannot be read is skipped."""
    out: list[dict[str, Any]] = []
    d = analyses_dir(root)
    if not d.is_dir():
        return out
    for p in sorted(d.glob("*.json")):
        try:
            rec = _read(p)
        except Exception:
            continue
        if rec.get("workflow") == workflow and "analysis_id" in rec:
            out.append(rec)
    return out


def newest(root: Path, workflow: str, cluster_id: str) -> dict[str, Any] | None:
    """The record of the cluster with the latest `at`, then the greater `analysis_id`."""
    mine = [r for r in list_records(root, workflow) if r.get("cluster_id") == cluster_id]
    if not mine:
        return None
    return max(mine, key=lambda r: (str(r.get("at", "")), str(r["analysis_id"])))


def summary(rec: Mapping[str, Any] | None) -> dict[str, Any] | None:
    if rec is None:
        return None
    return {"analysis_id": rec["analysis_id"], "state": rec["state"], "refusal": rec.get("refusal"),
            "reason": rec.get("reason")}


PLACE_WORDS = ("engine", "environment", "request")
CLASSES = frozenset(SIDE) | frozenset(PLACE_WORDS)  # PRP-B14's change classes and the three place words (CAN-B18)
_KEYS = frozenset({"cause", "place", "remedy_class", "evidence", "candidates", "confidence"})
_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


@dataclass(frozen=True)
class Reply:
    """A readable analysis reply (CAN-B29): sentences whitespace-joined."""

    cause: str
    place: str
    remedy_class: str
    evidence: list[str]
    candidates: list[dict[str, Any]]
    confidence: float
    sub_causes: list[dict[str, Any]] = field(default_factory=list)
    sub_causes_left_out: list[dict[str, Any]] = field(default_factory=list)


@dataclass(frozen=True)
class NoCause:
    """A reply that says no cause was found (CAN-B15)."""


def _sentence(v: Any) -> str | None:
    if not isinstance(v, str):
        return None
    s = " ".join(v.split())
    return s or None


def _paired(place: str, cls: Any) -> bool:
    if not isinstance(cls, str):
        return False
    if place in PLACE_WORDS:
        return cls == place
    return cls in CLASSES and cls not in PLACE_WORDS


def _whole_share(raw: Any) -> int | None:
    """CAN-B32: a share given as a number, rounded half up to a whole percent (the rounding of CAN-B35), so `28.0`
    reads as 28 and `12.5` as 13; None for anything that is not a number or that rounds outside 1 to 100."""
    if isinstance(raw, bool) or not isinstance(raw, (int, float)) or not math.isfinite(raw):
        return None
    whole = raw if isinstance(raw, int) else math.floor(raw + 0.5)
    return whole if 1 <= whole <= 100 else None


def _read_sub(raw: Any) -> dict[str, Any] | None:
    """CAN-B32: a sub-cause read as the cause is, with a share from 1 to 100 in whole percent and a list of ids."""
    if not isinstance(raw, dict) or set(raw) != {"cause", "place", "remedy_class", "share", "evidence"}:
        return None
    cause, place, share, ev = _sentence(raw["cause"]), _sentence(raw["place"]), _whole_share(raw["share"]), raw["evidence"]
    if cause is None or place is None or not _paired(place, raw["remedy_class"]):
        return None
    if share is None:
        return None
    if not isinstance(ev, list) or not all(isinstance(e, str) for e in ev):
        return None
    return {"cause": cause, "place": place, "remedy_class": raw["remedy_class"], "share": share, "evidence": list(ev)}


def _reads_but_unpaired(raw: Any) -> bool:
    """CAD-B12: a sub-cause with every key and type right that fails only the pairing (CAN-B18)."""
    return (isinstance(raw, dict) and set(raw) == {"cause", "place", "remedy_class", "share", "evidence"}
            and _sentence(raw["cause"]) is not None and _sentence(raw["place"]) is not None
            and isinstance(raw["remedy_class"], str) and _whole_share(raw["share"]) is not None
            and isinstance(raw["evidence"], list) and all(isinstance(e, str) for e in raw["evidence"]))


REASONS = ("no_reply_text", "no_block", "not_json", "keys", "field_type", "pair")  # CAD-B1, CAD-B2
REPLY_FIELDS = ("cause", "place", "remedy_class", "evidence", "candidates", "confidence", "sub_causes")  # CAD-B3


@dataclass(frozen=True)
class Unreadable:
    """CAD-B1 to CAD-B3: why a reply cannot be read; words of the engine, never of the reply."""

    reason: str
    field: str | None = None


def _read_candidates(cands: Any) -> list[dict[str, Any]] | None:
    if not isinstance(cands, list):
        return None
    out: list[dict[str, Any]] = []
    for c in cands:
        if not isinstance(c, dict) or set(c) != {"files", "change", "test"}:
            return None
        files, change, test = c["files"], _sentence(c["change"]), _sentence(c["test"])
        if not isinstance(files, list) or not all(isinstance(f, str) for f in files) or change is None or test is None:
            return None
        out.append({"files": list(files), "change": change, "test": test})
    return out


def diagnose_reply(text: str) -> Reply | NoCause | Unreadable:
    """CAN-B16, CAN-B29, CAN-B18, CAD-B1 to CAD-B3: the last fenced JSON block of a reply, or why it cannot be read.
    Every fault of the block is seen before the first of `keys`, `field_type`, `pair` is chosen."""
    if not text.strip():
        return Unreadable("no_reply_text")
    blocks = FENCE.findall(text)
    if not blocks:
        return Unreadable("no_block")
    try:
        d = json.loads(blocks[-1])
    except ValueError:
        return Unreadable("not_json")
    if not isinstance(d, dict):
        return Unreadable("not_json")
    if d == {"no_cause_found": True}:
        return NoCause()
    if set(d) != _KEYS and set(d) != _KEYS | {"sub_causes"}:
        missing = [k for k in REPLY_FIELDS[:6] if k not in d]
        return Unreadable("keys", missing[0] if missing else None)
    type_faults: set[str] = set()
    pair_fault: str | None = None
    raw_subs = d.get("sub_causes", [])
    subs: list[dict[str, Any]] = []
    left_out: list[dict[str, Any]] = []
    if not isinstance(raw_subs, list):
        type_faults.add("sub_causes")
    else:
        for index, raw in enumerate(raw_subs, start=1):
            sub = _read_sub(raw)
            if sub is not None:
                subs.append(sub)
            elif _reads_but_unpaired(raw):
                place = _sentence(raw["place"])
                left_out.append({"index": index, "place_class": place if place in PLACE_WORDS else "path",
                                 "remedy_class": raw["remedy_class"] if raw["remedy_class"] in CLASSES else None})
            else:
                type_faults.add("sub_causes")
    cause, place, cls = _sentence(d["cause"]), _sentence(d["place"]), d["remedy_class"]
    conf, ev = d["confidence"], d["evidence"]
    if cause is None:
        type_faults.add("cause")
    if place is None:
        type_faults.add("place")
    if not isinstance(cls, str):
        type_faults.add("remedy_class")
    elif place is not None and not _paired(place, cls):
        pair_fault = pair_fault or "remedy_class"
    if isinstance(conf, bool) or not isinstance(conf, (int, float)) or not 0 <= conf <= 1:
        type_faults.add("confidence")
    if not isinstance(ev, list) or not all(isinstance(e, str) for e in ev):
        type_faults.add("evidence")
    out = _read_candidates(d["candidates"])
    if out is None:
        type_faults.add("candidates")
    if type_faults:
        return Unreadable("field_type", next(f for f in REPLY_FIELDS if f in type_faults))
    if pair_fault is not None:
        return Unreadable("pair", pair_fault)
    assert cause is not None and place is not None and isinstance(cls, str) and out is not None
    return Reply(cause=cause, place=place, remedy_class=cls, evidence=list(ev), candidates=out,
                 confidence=float(conf), sub_causes=subs, sub_causes_left_out=left_out)


def read_reply(text: str) -> Reply | NoCause | None:
    """CAN-B16, CAN-B29, CAN-B18: the last fenced JSON block of a reply, or None when it cannot be read."""
    got = diagnose_reply(text)
    return None if isinstance(got, Unreadable) else got


def _engine_side(cluster: Mapping[str, Any]) -> bool:
    side = str(cluster.get("side") or "")
    return side == "engine" or side.startswith("executor:")


def _line_ok(root: Path, rel: str, line: int) -> bool:
    try:
        base = root.resolve()
        path = (base / rel).resolve()
        path.relative_to(base)
        if not path.is_file():
            return False
        return line >= 1 and len(path.read_text(encoding="utf-8").splitlines()) >= line
    except (OSError, ValueError, UnicodeDecodeError):
        return False


def check_citations(ids: Sequence[str], cluster: Mapping[str, Any], member_runs: Sequence[str], package_dir: Path,
                    engine_source: Path | None) -> list[str]:
    """CAN-B8, CAN-B9, CAN-B20: the ids that fail, as written and in order; no model is called."""
    findings = {str(x) for x in cluster.get("findings") or ()}
    roots = [package_dir] + ([engine_source] if engine_source is not None and _engine_side(cluster) else [])
    bad: list[str] = []
    for i in ids:
        kind, _, rest = i.partition(":")
        ok = False
        if kind == "finding":
            ok = rest in findings
        elif kind == "run":
            ok = rest in member_runs
        elif kind == "file":
            rel, _, n = rest.rpartition(":")
            ok = bool(rel) and n.isdigit() and any(_line_ok(r, rel, int(n)) for r in roots)
        if not ok:
            bad.append(i)
    return bad


def _outside(path: str) -> bool:
    return path.startswith("/") or ".." in Path(path).parts


def _shares_broken(subs: Sequence[Mapping[str, Any]], member_runs: Sequence[str]) -> bool:
    """CAN-B35: no model; integer arithmetic, a percentage rounded half up to a whole percent."""
    if sum(int(s["share"]) for s in subs) > 101:
        return True
    n = len(member_runs)
    for s in subs:
        covered = len({i[4:] for i in s["evidence"] if i.startswith("run:") and i[4:] in member_runs})
        pct = (200 * covered + n) // (2 * n) if n else 0
        if int(s["share"]) > pct:
            return True
    return False


def judge_reply(reply: Reply | NoCause, *, root: Path, workflow: str, cluster: Mapping[str, Any],
                member_runs: Sequence[str], package_dir: Path, engine_source: Path | None) -> dict[str, Any]:
    """CAN-B14: the record body of a reply, with at most one refusal, the first of the fixed order."""
    if isinstance(reply, NoCause):
        return {"state": "no_cause_found", "refusal": None, "cause": None, "place": None, "remedy_class": None,
                "evidence": [], "candidates": [], "confidence": None, "sub_causes": [],
                "sub_causes_left_out": []}
    subs = [dict(s) for s in reply.sub_causes]
    left_out = [dict(e) for e in reply.sub_causes_left_out]
    body: dict[str, Any] = {"cause": reply.cause, "place": reply.place, "remedy_class": reply.remedy_class,
                            "evidence": list(reply.evidence), "candidates": [dict(c) for c in reply.candidates],
                            "confidence": reply.confidence, "sub_causes": subs,
                            "sub_causes_left_out": left_out}
    file_place = reply.place not in PLACE_WORDS
    refusal: str | None = None
    missing: list[str] = []
    if not 1 <= len(reply.candidates) <= 3:
        refusal = "candidates"
    elif len(subs) + len(left_out) > 3:
        refusal = "sub_causes"
    elif (not reply.evidence or (file_place and any(not c["files"] for c in reply.candidates))
          or any(not any(i.startswith("run:") for i in s["evidence"]) for s in subs)):
        refusal = "uncited"
    else:
        ids = [*reply.evidence, *(i for s in subs for i in s["evidence"])]
        missing = check_citations(ids, cluster, member_runs, package_dir, engine_source)
        if missing:
            refusal = "citation_missing"
        elif _shares_broken(subs, member_runs):
            refusal = "shares"
        elif (any(_outside(s["place"]) for s in subs if s["place"] not in PLACE_WORDS)
              or (file_place and _outside(reply.place)) or any(_outside(f) for c in reply.candidates for f in c["files"])):
            refusal = "outside_package"
        else:
            sentences = [reply.cause, *(s for c in reply.candidates for s in (c["change"], c["test"])),
                         *(s["cause"] for s in subs)]
            shingles = _request_shingles(root, workflow, [f"{workflow}/{r}" for r in member_runs])
            added = [Added(file="reply", text=s, ranges=((0, len(s)),)) for s in sentences]
            if literal_hits(added, shingles):
                refusal = "literal"
    if refusal is None:
        return {"state": "recorded", "refusal": None, **body}
    out = {"state": "refused", "refusal": refusal, **body}
    if refusal == "citation_missing":
        out["missing"] = missing
    return out


class AnalysisRefused(ValueError):
    """The verb refuses before any session or write: an unknown cluster, no package folder, a zero cap."""


REASK_SUFFIX = "End with the JSON block only."
reask_suffix = REASK_SUFFIX  # CAN-B16: appended to the prompt of the one re-ask
READ_TOOLS = ("read", "search", "list")  # CAN-B5: no tool that writes or runs a command
_REPLY_SHAPE = (
    '{"cause": "<one sentence>", "place": "<a package path, or engine, environment or request>", '
    '"remedy_class": "<a change class of the package files, or the place word>", '
    '"evidence": ["finding:<fingerprint>", "run:<run>", "file:<path>:<line>"], '
    '"candidates": [{"files": ["<package path>"], "change": "<one sentence>", "test": "<one sentence>"}], '
    '"confidence": <0 to 1>, "sub_causes": [{"cause": "<one sentence>", "place": "<as for the cause>", '
    '"remedy_class": "<as for the cause>", "share": <whole percent of the cluster\'s runs, 1 to 100>, '
    '"evidence": ["run:<run>"]}]}'
)
_SUB_NOTE = (" `sub_causes` is optional: at most three other causes of the same cluster, each citing at least one "
             "`run:<run>` id; a share is a whole percent no larger than the share of member runs the sub-cause's own "
             "`run:` ids cover, and the shares sum to at most 100.")


def build_prompt(cluster: Mapping[str, Any], findings: Sequence[Mapping[str, Any]], member_runs: Sequence[str],
                 observations: str, citable: Sequence[str], judgements: str = "") -> str:
    """CAN-B7: the cluster's facts, each member finding and run, the kept observations (datamarked), the citable ids."""
    facts = (f"- cause: {cluster.get('cause')}\n- unit: {cluster.get('unit')}\n- side: {cluster.get('side')}\n"
             f"- runs: {cluster.get('runs')}, distinct requests: {cluster.get('distinct_requests')}\n"
             f"- findings: {len(findings)}\n")
    lines = "\n".join(json.dumps(dict(f), sort_keys=True, default=str) for f in findings)
    return (
        "You find the cause of one cluster of findings the engine recorded across runs of a workflow. Your folder is "
        "a copy of the workflow package; you may read, search and list files, and nothing else. Do not change any file.\n\n"
        f"## Cluster\n{facts}\n## Member findings\n{lines}\n\n## Member runs\n" + "\n".join(member_runs) + "\n"
        + observations + judgements
        + "\n## Evidence you may cite\n" + "\n".join(citable)
        + "\nand `file:<path>:<line>` for a line of a file you read (a path inside the package; for a cluster of the "
        "engine or an executor, a line of the engine's source folder). Every id is checked by the engine.\n\n"
        "## Reply\nName one cause, where it lies, and one to three candidate changes (never a ticket id, URL, number or "
        "quotation from a run). Cite at least one id. End with one fenced JSON block (three backticks, `json`) of this "
        f"shape:\n{_REPLY_SHAPE}\n{_SUB_NOTE}\nor, when no cause can be shown, {{\"no_cause_found\": true}}. Only the last "
        "fenced block is read.\n")


def _covered(package: Path) -> list[Path]:
    """The files `package_digest` covers, as paths relative to the package."""
    out: list[Path] = []
    for p in sorted(package.rglob("*")):
        rel = p.relative_to(package)
        if p.is_file() and rel.parts[0] not in ("evals", ".git") and "__pycache__" not in rel.parts:
            out.append(rel)
    return out


def _guarded(package_dir: Path, session_dir: Path, run: Callable[[], Any]) -> tuple[Any, Exception | None, bool]:
    """CAN-B6, CAN-B30: run a session with a copy of the covered files kept; whatever happens, restore them (a changed
    file rewritten, a created one removed), and report whether the digest differed."""
    from tempergraph.improve.proposals import package_digest

    before = session_dir / "before"
    digest = package_digest(package_dir)
    kept = _covered(package_dir)
    for rel in kept:
        (before / rel).parent.mkdir(parents=True, exist_ok=True)
        (before / rel).write_bytes((package_dir / rel).read_bytes())
    res: Any = None
    err: Exception | None = None
    changed = False
    try:
        try:
            res = run()
        except Exception as exc:  # noqa: BLE001 - a failed session is a record, and the package is restored below
            err = exc
        changed = package_digest(package_dir) != digest
    finally:
        keep = set(kept)
        for rel in _covered(package_dir):
            if rel not in keep:
                (package_dir / rel).unlink()
                for parent in (package_dir / rel).parents:
                    if parent == package_dir or any(parent.iterdir()):
                        break
                    parent.rmdir()
        for rel in kept:
            want = (before / rel).read_bytes()
            target = package_dir / rel
            if not target.is_file() or target.read_bytes() != want:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(want)
        shutil.rmtree(before, ignore_errors=True)
    return res, err, changed


def _copy_without_evals(package: Path, dest: Path) -> None:
    """PCI-B5: a copy of the package for a session: no `.git`, no `__pycache__`, no top-level `evals/` in any letter case (a case-folding folder holds it as `Evals/`), no link whose
    target lies under `evals/` or outside the package; every other file is copied as a regular file."""
    base = package.resolve()
    dest.mkdir(parents=True, exist_ok=True)
    for cur, dirs, files in os.walk(package):
        here = Path(cur)
        top = here == package
        dirs[:] = [d for d in dirs if d not in (".git", "__pycache__") and not (top and d.lower() == "evals")]
        for d in dirs:
            (dest / (here / d).relative_to(package)).mkdir(parents=True, exist_ok=True)
        for name in files:
            src = here / name
            if src.is_symlink():
                try:
                    target = src.resolve(strict=True).relative_to(base)
                except (OSError, ValueError):
                    continue
                if target.parts and target.parts[0].lower() == "evals":
                    continue
            if src.is_file():
                shutil.copyfile(src, dest / src.relative_to(package))


def _snapshot(folder: Path) -> dict[str, bytes]:
    return {str(p.relative_to(folder)): p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file()}


@dataclass
class Asked:
    """What `ask` saw: the readable reply (or none), the failure, the spend, and whether the package changed."""

    reply: Reply | NoCause | None
    failure: dict[str, Any] | None
    spend: dict[str, Any]
    changed: bool
    reason: str | None = None  # CAD-B4: the reason of the last reply read, when none could be read
    reason_field: str | None = None
    sessions: int = 0
    skipped_second: bool = False  # CAD-B5: a reason a second session repeats


def _reask_sentence(bad: Unreadable) -> str:
    """CAD-B6: the reason and field of the first reply, and no text of it."""
    field_part = f" (field `{bad.field}`)" if bad.field else ""
    return f"Your previous reply could not be read: reason `{bad.reason}`{field_part}."


def ask(*, executor: Any, prompt: str, package_dir: Path, session_root: Path, analysis_id: str, cap: float | None,
        read_roots: tuple[Path, ...]) -> Asked:
    """CAN-B16, CAN-B25, CAN-B27, CAN-B31: at most two sessions; each gets what the cap leaves."""
    from tempergraph.contracts import EventSink, SessionOptions, SessionRequest
    from tempergraph.improve.review import ALIAS, EFFORT, TIMEOUT_S, _failure_class
    from tempergraph.run.log import estimate

    spend: dict[str, Any] = {"sessions": 0, "reported_cost_usd": 0.0, "estimated_cost_usd": 0.0}
    takes_cap = "cost_cap_usd" in executor.capabilities().session_options
    failure: dict[str, Any] | None = None
    bad: Unreadable | None = None
    for n in (1, 2):
        left = None if cap is None else cap - spend["reported_cost_usd"] - spend["estimated_cost_usd"]
        if left is not None and left <= 1e-9:
            return Asked(None, {"error_class": "cap_reached"}, spend, False)
        sdir = session_root / f"{analysis_id}.{n}"
        sdir.mkdir(parents=True, exist_ok=True)
        copy = sdir / "package"
        try:
            _copy_without_evals(package_dir, copy)
            copied = _snapshot(copy)
        except OSError:
            shutil.rmtree(copy, ignore_errors=True)
            return Asked(None, {"error_class": "error"}, spend, False)
        req = SessionRequest(
            kind="step", prompt=prompt if n == 1 or bad is None else f"{prompt}\n\n{REASK_SUFFIX} {_reask_sentence(bad)}", workdir=copy,
            alias=ALIAS, session_key=f"analyse.{analysis_id}.{n}.step", tools=READ_TOOLS, timeout_s=TIMEOUT_S,
            session_dir=sdir, enforce_tools=True, read_roots=read_roots,
            options=SessionOptions(effort=EFFORT, cost_cap_usd=left if takes_cap and left is not None else None))  # type: ignore[arg-type]
        def session(r: SessionRequest = req) -> Any:
            return executor.run_step(r, EventSink())

        res, err, changed = _guarded(package_dir, sdir, session)
        try:
            changed = changed or _snapshot(copy) != copied
        except OSError:
            changed = True
        finally:
            shutil.rmtree(copy, ignore_errors=True)
        spend["sessions"] += 1
        if res is not None:
            if res.usage.reported_cost_usd is not None:
                spend["reported_cost_usd"] += float(res.usage.reported_cost_usd)
            else:
                spend["estimated_cost_usd"] += float(res.usage.estimated_cost_usd or estimate(res.usage, res.model) or 0.0)
        if changed:
            return Asked(None, None, spend, True)
        if err is not None or res is None:
            return Asked(None, {"error_class": "error"}, spend, False)
        if not res.ok:
            return Asked(None, {"error_class": _failure_class(res)}, spend, False)
        got = diagnose_reply(res.text or "")
        if not isinstance(got, Unreadable):
            return Asked(got, None, spend, False, sessions=spend["sessions"])
        bad = got
        failure = {"error_class": "unparsed"}
        if n == 1 and bad.reason == "pair":  # CAD-B5: a second session of the same prompt would repeat it
            return Asked(None, failure, spend, False, bad.reason, bad.field, spend["sessions"], True)
    assert bad is not None
    return Asked(None, failure, spend, False, bad.reason, bad.field, spend["sessions"], False)


def _empty_body() -> dict[str, Any]:
    return {"cause": None, "place": None, "remedy_class": None, "evidence": [], "candidates": [], "confidence": None,
            "sub_causes": [], "sub_causes_left_out": []}


def analyse(root: Path, spec: Any, cluster_id: str, executor: Any, engine_source: Path | None = None,
            *, reads: Any = None, cap_usd: float | None = None, author: str = "person") -> dict[str, Any]:
    """CAN-B1 to CAN-B31: one read-only session on one cluster and the checked record, written under `improve/analyses/`.
    No code host is called; nothing outside the record and its session folder is written."""
    from tempergraph.constants import EXECUTOR_NAMES
    from tempergraph.improve import proposals as prp

    wf = spec.name
    ex_name = getattr(executor, "name", None)
    if ex_name not in EXECUTOR_NAMES:
        raise AnalysisRefused(f"improve analyse: unknown executor {ex_name!r}")
    from tempergraph.improve.loop_reads import Reads

    reads = reads if reads is not None else Reads(root)  # the clusters are asked for once and kept in the holder
    try:
        cl = prp.cluster(root, wf, cluster_id, reads=reads)
    except ProposalError as exc:
        raise AnalysisRefused(str(exc)) from exc
    pkg = spec.package_root
    if pkg is None or not Path(pkg).is_dir():
        raise AnalysisRefused(f"improve analyse: {wf} has no package folder")
    pkg = Path(pkg)
    cap = None if cap_usd is None else float(cap_usd)
    if cap is not None and cap <= 0:
        raise AnalysisRefused("improve analyse: analysis_cap_usd is 0, so no session starts")
    listed = next((c for c in prp.clusters(root, wf, reads=reads) if cluster_id in (c["cluster_id"], c.get("twin_of"))), cl)
    fps = {str(x) for x in cl.get("findings") or ()}
    findings = [f for f in prp._findings(root, wf, reads) if str(f.get("fingerprint")) in fps]
    runs = prp._member_runs(root, wf, cl)
    citable = [f"finding:{fp}" for fp in sorted(fps)] + [f"run:{r}" for r in runs]
    engine_side = _engine_side(cl)
    src: Path | None = None
    if engine_side:
        src = Path(engine_source) if engine_source is not None else Path(__file__).resolve().parents[1]
    from tempergraph.improve.judgement_files import cluster_judgements

    aid = new_analysis_id()
    # CAN-B22: the judgement files are written in the analysis's own session folder, never in a member run's
    section, folders = cluster_judgements(root, wf, cl, runs, analyses_dir(root) / "sessions" / f"{aid}.reading")
    prompt = build_prompt(cl, findings, runs, prp._observations_block(root, wf, cl), citable, section)
    roots = ((src,) if src is not None else ()) + tuple(folders)
    got = ask(executor=executor, prompt=prompt, package_dir=pkg, session_root=analyses_dir(root) / "sessions",
              analysis_id=aid, cap=cap, read_roots=roots)
    head = {"analysis_id": aid, "workflow": wf, "cluster_id": listed["cluster_id"], "base_version": spec.version,
            "author": author, "spend": got.spend}
    if got.changed:
        rec = base_record(state="refused", refusal="changed_package", **head, **_empty_body())
    elif got.reply is not None:
        body = judge_reply(got.reply, root=root, workflow=wf, cluster=cl, member_runs=runs, package_dir=pkg,
                           engine_source=src)
        rec = base_record(**head, **body)
    elif got.failure is not None and got.failure["error_class"] == "unparsed":
        rec = base_record(state="refused", refusal="unparsed", reason=got.reason, reason_field=got.reason_field,
                          second_session="skipped_repeats" if got.skipped_second else "started", **head,
                          **_empty_body())
    else:
        rec = base_record(state="refused", refusal="session_failed", error_class=(got.failure or {}).get("error_class"),
                          **head, **_empty_body())
    return write_record(root, rec)


def base_record(*, analysis_id: str, workflow: str, cluster_id: str | None, base_version: str, author: str,
                state: str, refusal: str | None, spend: Mapping[str, Any],
                **extra: Any) -> dict[str, Any]:
    """The body every record holds, whatever its state (CAN-B17); `extra` adds the state's own fields."""
    return {"analysis_id": analysis_id, "workflow": workflow, "cluster_id": cluster_id,
            "base_version": base_version, "author": author, "at": now_iso(), "state": state,
            "refusal": refusal, "spend": dict(spend), **extra}
