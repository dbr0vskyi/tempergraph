"""The regeneration unit (spec regeneration, RGN-B1 to RGN-B16): after the code step, a script unit with no session
runs the commands a repository declares in `tempergraph.regenerations.json` for its generated files, when a file they
read changed in the run, and commits what they wrote. `regenerate` is the unit's call, `regeneration_check` its
gate's check: the call records what each command did in `.tempergraph/regeneration/report.json` (never committed), and
the check turns the record into a verdict and findings (spec regeneration-failures). Neither writes a document or
starts a session."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from tempergraph.api import CheckFinding, CheckResult

from . import review
from .routing import _git, commit_step

DECLARATION = "tempergraph.regenerations.json"
STATE = Path(".tempergraph") / "regeneration"
REPORT = STATE / "report.json"
DECLARED = "ts-rgn-declaration"
RAN = "ts-rgn-ran"
PASSED = "ts-rgn-passed"
TIMEOUT_S =600.0  # RGF-B8: a command that has not finished by then is ended
TAIL_LINES = 40
NOT_REPORTED = "not reported"  # RGN-B20: what a row holds for an engine or source the command did not report


class DeclarationError(Exception):
    """The declaration exists and cannot be used (RGN-B4); the message says what is wrong with it."""


@dataclass(frozen=True)
class Regeneration:
    name: str
    command: str
    inputs: tuple[str, ...]
    outputs: tuple[str, ...]
    python_path: tuple[str, ...] = ()


def _python_path(entry: dict[str, Any], where: str) -> tuple[str, ...]:
    """RGN-B3: the optional `python_path`, a list of workspace-relative folders, trimmed as `inputs` are."""
    if "python_path" not in entry:
        return ()
    got = entry["python_path"]
    if not isinstance(got, list) or not all(isinstance(p, str) for p in got):
        raise DeclarationError(f"{DECLARATION}: {where} has a `python_path` that is not a list of folders")
    for p in got:
        if not p.strip().strip("/"):
            raise DeclarationError(f"{DECLARATION}: {where} has a `python_path` with an empty folder")
        if p.strip().startswith(("/", "\\")) or Path(p.strip()).is_absolute() or ".." in p.replace("\\", "/").split("/"):
            raise DeclarationError(f"{DECLARATION}: {where} has a `python_path` outside the workspace: {p}")
    return tuple(p.strip().strip("/").removeprefix("./") for p in got)


def _paths(entry: dict[str, Any], key: str, where: str) -> tuple[str, ...]:
    got = entry.get(key)
    if not isinstance(got, list) or not all(isinstance(p, str) for p in got):
        raise DeclarationError(f"{DECLARATION}: {where} lacks `{key}` as a list of paths")
    return tuple(p.strip().strip("/").removeprefix("./") for p in got)


def _read(workdir: Path) -> dict[str, Any] | None:
    """The declaration's document, validated as far as its top level and `bookkeeping`; None when the file is absent."""
    path = Path(workdir) / DECLARATION
    if not path.is_file():
        return None
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise DeclarationError(f"{DECLARATION} is not valid JSON ({type(exc).__name__})") from exc
    if not isinstance(doc, dict) or doc.get("schema_version") != 1:
        raise DeclarationError(f"{DECLARATION} has a `schema_version` other than 1")
    book = doc.get("bookkeeping", [])
    if not isinstance(book, list) or not all(isinstance(p, str) for p in book):
        raise DeclarationError(f"{DECLARATION}: `bookkeeping` is not a list of paths")
    return doc


def load_bookkeeping(workdir: Path) -> list[str]:
    """RGN-B17: the paths the repository declares as bookkeeping, trimmed as outputs are; none when there is no key."""
    doc = _read(workdir)
    if doc is None:
        return []
    return [p.strip().strip("/").removeprefix("./") for p in doc.get("bookkeeping", [])]


def declared_bookkeeping(workdir: Path) -> list[str]:
    """RGN-B18: as `load_bookkeeping`; none when the declaration is unusable."""
    try:
        return load_bookkeeping(workdir)
    except DeclarationError:
        return []


def is_bookkeeping(path: str, listed: list[str] | tuple[str, ...]) -> bool:
    """RGN-B17: a path is bookkeeping when it is a listed path or inside a listed folder."""
    return any(_under(path, b) for b in listed)


def load_declaration(workdir: Path) -> list[Regeneration]:
    """RGN-B3, RGN-B4: the regenerations of the repository, in file order; none when the file is absent."""
    doc = _read(workdir)
    if doc is None:
        return []
    listed = doc.get("regenerations", [])
    if not isinstance(listed, list):
        raise DeclarationError(f"{DECLARATION}: `regenerations` is not a list")
    out: list[Regeneration] = []
    for i, entry in enumerate(listed, start=1):
        where = f"regeneration {i}"
        if not isinstance(entry, dict):
            raise DeclarationError(f"{DECLARATION}: {where} is not an object")
        for key in ("name", "command"):
            if not isinstance(entry.get(key), str) or not entry[key].strip():
                raise DeclarationError(f"{DECLARATION}: {where} lacks a `{key}`")
        out.append(Regeneration(name=entry["name"].strip(), command=" ".join(entry["command"].split()),
                                inputs=_paths(entry, "inputs", where), outputs=_paths(entry, "outputs", where),
                                python_path=_python_path(entry, where)))
    return out


def declared_outputs(workdir: Path) -> list[str]:
    """Every path the repository declares as an output; none when there is no usable declaration."""
    try:
        return [o for r in load_declaration(workdir) for o in r.outputs]
    except DeclarationError:
        return []


def _under(path: str, folder: str) -> bool:
    return path == folder or path.startswith(folder + "/")


def due(regenerations: list[Regeneration], changed: list[str]) -> list[Regeneration]:
    """RGN-B6, RGN-B7: the regenerations one of whose inputs is a changed path or a folder that holds one; a change to
    one of the regeneration's own outputs never counts."""
    out: list[Regeneration] = []
    for r in regenerations:
        seen = [p for p in changed if not any(_under(p, o) for o in r.outputs)]
        if any(_under(p, i) for p in seen for i in r.inputs):
            out.append(r)
    return out


def _task(ctx: Any) -> str:
    return str((ctx.request or {}).get("task_id") or "task")


def changed_paths(workdir: Path, task: str) -> list[str]:
    """The paths the run changed since its base commit, committed or not."""
    base, _ = review.run_base(workdir, task)
    if not base:
        return []
    names = _git(workdir, "diff", "--name-only", base, "HEAD").stdout.splitlines()
    status = _git(workdir, "status", "--porcelain", "--untracked-files=all").stdout.splitlines()
    names += [line[3:].split(" -> ")[-1].strip('"') for line in status if len(line) > 3]
    return sorted({n for n in names if n and not n.startswith(".tempergraph/")})


def _dirty(workdir: Path) -> set[str]:
    lines = _git(workdir, "status", "--porcelain", "--untracked-files=all").stdout.splitlines()
    return {line[3:].split(" -> ")[-1].strip('"') for line in lines if len(line) > 3}


def _restore(workdir: Path, before: set[str]) -> None:
    """RGN-B12: put back every path the pass changed and remove every file it created."""
    for path in sorted(_dirty(workdir) - before):
        if path.startswith(".tempergraph/"):
            continue
        tracked = _git(workdir, "ls-files", "--error-unmatch", "--", path).returncode == 0
        if tracked:
            _git(workdir, "checkout", "HEAD", "--", path)
        else:
            target = Path(workdir) / path
            if target.is_file() or target.is_symlink():
                target.unlink(missing_ok=True)


def _run_one(ctx: Any, r: Regeneration) -> dict[str, Any]:
    """Start one command through the engine's command runner, which the context gives (SEC-B5): its words as a list,
    no shell, refused for a shell metacharacter, an absolute path or a parent path. The command is its own allow-list,
    so nothing but the declaration names a command (RGN-B16)."""
    row: dict[str, Any] = {"name": r.name, "command": r.command, "state": "passed", "exit_code": None, "tail": "",
                           "engine": NOT_REPORTED, "source": NOT_REPORTED, "python_path": list(r.python_path)}
    ctx.allow = (r.command,)
    ctx.out_dir = Path(ctx.workdir) / STATE
    ctx.deadline_at = time.monotonic() + TIMEOUT_S
    done = ctx.run(r.command, timeout_s=TIMEOUT_S, python_path=list(r.python_path))
    refused = (done.extra or {}).get("refused")
    if refused:
        return {**row, "state": "refused", "tail": str(refused)}
    row.update(exit_code=done.exit_code, tail=done.tail)
    if done.timed_out:
        row["state"] = "timeout"
    elif done.not_started or done.exit_code is None:
        row["state"] = "not_started"
    else:
        report = _report_of(_output(done))  # the tail keeps 40 lines; an engine report is longer (RGF-B3)
        if report is not None:
            for key in ("engine", "source"):
                if isinstance(report.get(key), str) and report[key]:
                    row[key] = report[key]
        if done.exit_code < 0:
            row["state"] = "signal"
        elif done.exit_code != 0:
            row["state"] = "failed"
            if report is not None:
                row["report"] = report
            declared = r.python_path[0] if r.python_path else ""
            if declared and row["source"] != NOT_REPORTED and _folder(row["source"]) != _folder(declared):
                row["state"] = "foreign_source"  # RGF-B12: it ran on another source than the declared one
    return row


def _folder(path: str) -> str:
    """A folder as `source` writes it: relative, with no leading `./` and no trailing `/`."""
    return path.strip().removeprefix("./").strip("/")


def _output(done: Any) -> str:
    """The whole output the command printed, from the file the runner wrote it to; its tail when there is none."""
    try:
        return Path(str(done.output_path)).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return str(done.tail or "")


ENVIRONMENT = {"refused", "not_started", "signal", "timeout", "foreign_source"}


class _AsRegeneration:
    """A view of a context whose `unit` is `regeneration`: the pass that runs after the code step's session commits
    with the subject of the regeneration (RGN-B13), whatever unit the context belongs to."""

    def __init__(self, ctx: Any) -> None:
        self._ctx = ctx
        self.unit = "regeneration"

    def __getattr__(self, name: str) -> Any:
        return getattr(self._ctx, name)


def _judged(workdir: Path) -> bool | None:
    """True or False for a report that says whether the unit judged it; None when there is none or it is unreadable."""
    try:
        doc = json.loads((workdir / REPORT).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return bool(doc.get("judged")) if isinstance(doc, dict) else None


def regenerate_before_gate(ctx: Any) -> dict[str, str]:
    """The pass, run after the code step's own commit and before its gate (RGN-B1, RGN-B21): the report it writes is
    marked as not yet judged, and the unit's call then judges it and starts no command."""
    return _pass(ctx, judged=False)


def regenerate(ctx: Any) -> dict[str, str]:
    """The call of the unit: a report not yet judged is marked judged and no command starts; with a report already
    judged, or none, the pass runs here as it did before the pass moved (a retry at the unit's pause, RGF-B7)."""
    workdir = Path(ctx.workdir)
    if _judged(workdir) is False:
        doc = json.loads((workdir / REPORT).read_text(encoding="utf-8"))
        doc["judged"] = True
        (workdir / REPORT).write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
        return {"regeneration_report": REPORT.as_posix()}
    return _pass(ctx, judged=True)


def _pass(ctx: Any, judged: bool) -> dict[str, str]:
    """RGN-B6 to RGN-B12: run every due command in declaration order, put the workspace back when anything failed and
    otherwise commit what the commands wrote. A refused command or one that cannot run ends the pass at once; a plain
    failure lets the later regenerations run (RGF-B2)."""
    workdir = Path(ctx.workdir)
    (workdir / STATE).mkdir(parents=True, exist_ok=True)
    (workdir / STATE / ".gitignore").write_text("*\n", encoding="utf-8")
    report: dict[str, Any] = {"declaration_error": "", "runs": [], "judged": judged}
    try:
        regenerations = load_declaration(workdir)
    except DeclarationError as exc:
        report["declaration_error"] = str(exc)
        regenerations = []
    todo = due(regenerations, changed_paths(workdir, _task(ctx))) if regenerations else []
    before = _dirty(workdir)
    for r in todo:
        row = _run_one(ctx, r)
        report["runs"].append(row)
        if row["state"] in ENVIRONMENT:
            break
    if any(row["state"] != "passed" for row in report["runs"]):
        _restore(workdir, before)
    elif report["runs"]:
        commit_step(_AsRegeneration(ctx))
    report["judged"] = judged
    (workdir / REPORT).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return {"regeneration_report": REPORT.as_posix()}


def _finding(row: dict[str, Any]) -> CheckFinding:
    """RGF-B4: one finding for a failed command, holding its exit code, the build and the last lines of its output."""
    tail = "\n".join(str(row.get("tail") or "").splitlines()[-TAIL_LINES:])
    return CheckFinding(status="fail", criterion=str(row["command"]), place=_place(row, str(row["command"])),
                        message=f"{_lead(row)}\n{tail}".rstrip())


def _place(row: dict[str, Any], where: str) -> str:
    """RGF-B9: the regeneration's name first, then the unit or, where there is none, the command."""
    return f"{row.get('name') or ''} {where}".strip()


def _lead(row: dict[str, Any], *parts: str) -> str:
    """RGF-B10: the exit code, the rung or check and the code where given, then the build of the row."""
    return ", ".join([f"exit code {row.get('exit_code')}", *[p for p in parts if p],
                      f"build {row.get('engine') or NOT_REPORTED}"])


def _report_of(text: str) -> dict[str, Any] | None:
    """The JSON object a command's output ends in, or None."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.startswith("{"):
            try:
                doc = json.loads("\n".join(lines[i:]))
            except ValueError:
                continue
            return doc if isinstance(doc, dict) else None
    return None


def _reported(doc: dict[str, Any], row: dict[str, Any]) -> list[CheckFinding]:
    """RGF-B3: one finding for each finding of a failed rung of `author verify`, one for each failed check of
    `upgrade-check` and one for each of its error findings; each begins as RGF-B9 and RGF-B10 say."""
    command = str(row.get("command") or "")
    out: list[CheckFinding] = []
    for rung in doc.get("rungs") or []:
        if not isinstance(rung, dict) or rung.get("state") not in ("failed", "refused"):
            continue
        name = str(rung.get("name") or rung.get("rung"))
        for f in rung.get("findings") or []:
            if isinstance(f, dict):
                out.append(CheckFinding(status="fail", criterion=name,
                                        place=_place(row, str(f.get("unit") or command)),
                                        fix=str(f.get("remedy") or ""),
                                        message=f"{_lead(row, name, str(f.get('code') or ''))}: {f.get('message')}"))
    for check in doc.get("verification") or []:
        if isinstance(check, dict) and check.get("state") == "failed":
            name = str(check.get("check"))
            out.append(CheckFinding(status="fail", criterion=name, place=_place(row, command),
                                    message=f"{_lead(row, name)}: {check.get('evidence') or ''}"))
    for f in doc.get("findings") or []:
        if "rungs" not in doc and isinstance(f, dict) and f.get("severity") == "error":
            code = str(f.get("code"))
            out.append(CheckFinding(status="fail", criterion=code, place=_place(row, str(f.get("unit") or command)),
                                    message=f"{_lead(row, code)}: {f.get('message') or ''}"))
    return out


def findings_of(row: dict[str, Any]) -> list[CheckFinding]:
    """The findings of one failed command, in the order it reported them (RGF-B3); one for the command when its
    output holds no report of the engine's two commands or the report lists no failure (RGF-B4)."""
    doc = row.get("report") if isinstance(row.get("report"), dict) else _report_of(str(row.get("tail") or ""))
    return (_reported(doc, row) if doc else []) or [_finding(row)]


def regeneration_check(ctx: Any) -> CheckResult:
    """The gate's check (RGF-B1, RGF-B8): PASS when nothing failed; a FAIL marked environmental for an unusable
    declaration or a command that was refused, did not start, was ended by a signal or timed out; otherwise a FAIL
    with the findings of each failed command, in the order the regenerations ran."""
    path = _report(ctx)
    try:
        report = json.loads((Path(ctx.workdir) / path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        text = f"no regeneration report at {path.as_posix()}"
        return CheckResult(result="FAIL", environmental=True, evidence=text,
                           findings=[CheckFinding(status="fail", criterion=RAN, place=path.as_posix(), message=text)])
    if report.get("declaration_error"):
        error = str(report["declaration_error"])
        return CheckResult(result="FAIL", environmental=True, evidence=error,
                           findings=[CheckFinding(status="fail", criterion=DECLARED, place=DECLARATION, message=error)])
    runs = [r for r in report.get("runs", []) if isinstance(r, dict)]
    broken = [r for r in runs if r.get("state") in ENVIRONMENT]
    if broken:
        head = str(getattr(getattr(ctx, "git", None), "head", "") or "") or "unknown"
        texts: list[str] = []
        found: list[CheckFinding] = []
        for r in broken:
            if r.get("state") == "foreign_source":
                declared = (r.get("python_path") or [""])[0]
                # the engine clips a finding's message to 200 characters: the commit and the build come before
                # the folder names, which can be long
                message = (f"head commit {head[:12]}, build {r.get('engine') or NOT_REPORTED}: {r.get('name')} "
                           f"failed with exit code {r.get('exit_code')} from source "
                           f"{r.get('source') or NOT_REPORTED}, not the declared {_folder(str(declared))}")
                texts.append(message)
                found.append(CheckFinding(status="fail", criterion=PASSED, place=_place(r, str(r["command"])),
                                          message=message))
                continue
            texts.append(f"`{r['command']}` {str(r['state']).replace('_', ' ')}"
                         + (f" ({r['tail']})" if r.get("tail") else ""))
            found.append(CheckFinding(status="fail", criterion=RAN, place=_place(r, str(r["command"])),
                                      message=str(r["state"]).replace("_", " ")
                                      + (f": {r['tail']}" if r.get("tail") else "")))
        return CheckResult(result="FAIL", environmental=True,
                           evidence=f"a regeneration could not run: {'; '.join(texts)}", findings=found)
    failed = [r for r in runs if r.get("state") == "failed"]
    if failed:
        listed = [(r, findings_of(r)) for r in failed]
        found = [CheckFinding(status="fail", criterion=PASSED, place=f.place, fix=f.fix, message=f.message)
                 for _, fs in listed for f in fs]
        evidence = "; ".join(f"{r.get('name')}: exit code {r.get('exit_code')}, {len(fs)} finding(s)"
                             for r, fs in listed)
        return CheckResult(result="FAIL", evidence=evidence, findings=found)
    passes = [CheckFinding(status="pass", criterion=name, message=text) for name, text in (
        (DECLARED, "the declaration is usable"), (RAN, "every due regeneration ran to an end"),
        (PASSED, "no regeneration failed"))]
    return CheckResult(result="PASS", evidence=f"{len(runs)} regeneration(s) passed" if runs else "nothing due",
                       findings=passes)


def _report(ctx: Any) -> Path:
    """The report's path: the unit's artifact `regeneration_report` when the context gives one, else `REPORT`."""
    artifacts = getattr(ctx, "artifacts", None) or {}
    unit = artifacts.get("regeneration") if isinstance(artifacts, dict) else None
    given = unit.get("regeneration_report") if isinstance(unit, dict) else None
    return Path(str(given)) if given else REPORT
