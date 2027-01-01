"""The `antigravity` executor: one read-only `agy` session for a step (EAG-B1, EAG-B2, EAG-B12, EAG-B24, EAD-B1,
EAD-B13, EAD-B14, AGO-B1, AGO-B22, EAM-B1 to EAM-B7).

The executor is registered only for a run whose operator chose it (`optin.py`); the launch goes through the shared
launcher and adds and sets no credential, config home or `HOME` variable (AGC-B17, EAG-B11). The arguments come from
`antigravity_command`, the model from `antigravity_models`, the end of the session from `antigravity.classify_outcome`.
"""

from __future__ import annotations

import json
import re
import time
from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path
from typing import Any

from tempergraph.contracts import (
    Capabilities,
    Event,
    EventSink,
    ProbeReport,
    SessionRequest,
    SessionResult,
    ViewSet,
)
from tempergraph.executors import antigravity as agy
from tempergraph.executors import antigravity_admission as adm
from tempergraph.executors import antigravity_models as models
from tempergraph.executors import binding as binding_mod
from tempergraph.executors.antigravity_command import CommandRefusal, antigravity_command
from tempergraph.executors.capabilities import ANTIGRAVITY
from tempergraph.executors.launcher import LaunchSpec, StopRequest, find_program, launch, run_probe
from tempergraph.executors.session import build_result, process_cause, summarize
from tempergraph.git import Fingerprint, GitError, fingerprint
from tempergraph.git import git as git_run
from tempergraph.store import manifest

NAME = "antigravity"
ERROR_READ_LIMIT = 262_144  # bytes of a session's error output read for its first line and its structured line
BINARY = "agy"
LISTING_ARGS = ("models",)
NOT_SHIPPED = "not_shipped"
WRITING = frozenset({"edit", "write", "shell"})
MARKS_KEPT = 64
PRINT_TIMEOUT_MARGIN_S = 30  # EAG-B12: the tool's own bound sits above the engine's, which then fires first
_VERSION_RE = re.compile(r"(\d+\.\d+\.\d+)")


def user_line(prompt: str) -> bytes:
    """The one line of standard input: the prompt as the tool's user line (AGC-B1)."""
    return (json.dumps({"event": "user", "message": {"content": prompt}}) + "\n").encode("utf-8")


def weaker_line(unenforced: tuple[str, ...]) -> str:
    """EAD-B6: one line that names the executor and holds every entry of the `unenforced` list."""
    return f"{NAME}: " + "; ".join(unenforced)


def _without_owned(fp: Fingerprint, owned: tuple[str, ...]) -> Fingerprint:
    if not owned or fp.manifest:
        return fp
    lines = [ln for ln in fp.status.splitlines() if not any(ln[3:].startswith(p) for p in owned)]
    return replace(fp, status="\n".join(lines))


def _workspace(workdir: Path, owned: tuple[str, ...]) -> tuple[Fingerprint, tuple[tuple[str, str | None], ...]]:
    """EAD-B14: the workspace fingerprint with launcher-owned paths left out, and the content digest of each file git
    lists as changed or untracked. The fingerprint's status line is the same before and after a session that edits a
    file already changed, so the digests carry the difference. Outside git the manifest already holds size and time."""
    fp = _without_owned(fingerprint(workdir), owned)
    if fp.manifest:
        return fp, ()
    try:
        listed = git_run(["ls-files", "-z", "--modified", "--others", "--exclude-standard"], workdir, check=False)
    except GitError:
        return fp, ()
    paths = sorted({p for p in listed.split("\0") if p and ".tempergraph/" not in p
                    and not any(p.startswith(o) for o in owned)})
    return fp, tuple((p, manifest.file_hash(workdir / p)) for p in paths)


def _refused(text: str) -> SessionResult:
    return SessionResult(ok=False, error_kind="refused", text=text)


class AntigravityExecutor:
    name = NAME

    def __init__(self, *, binary: str | None = None, bindings: Mapping[str, str] | None = None,
                 home: Path | None = None, stop: StopRequest | None = None, grace_s: float = 10.0,
                 launcher_owned_paths: tuple[str, ...] | None = None) -> None:
        self._binary = binary
        self._owned = ANTIGRAVITY.launcher_owned_paths if launcher_owned_paths is None else tuple(launcher_owned_paths)
        self._home = home
        self._table: dict[str, str] | None = None if bindings is None else dict(bindings)
        self._probe: ProbeReport | None = None
        self.stop = stop
        self.grace_s = grace_s
        self.offered: frozenset[str] | None = None  # session keys an operator's setting named; None: no limit
        self.last_outcome: agy.Outcome | None = None
        self._marks: dict[int, tuple[SessionResult, dict[str, Any]]] = {}

    # -- declarations ---------------------------------------------------------------------------

    @property
    def _bindings(self) -> dict[str, str]:
        """The operator's bindings row for this executor (EXI-B18, EXI-B29): a size alias or an `antigravity:<name>`
        alias to a model name; read from `bindings.json` on first use unless the constructor was given a table."""
        if self._table is None:
            row = binding_mod.load(self._home).for_executor(NAME)
            self._table = {**row.tiers, **{f"{NAME}:{k}": v for k, v in row.aliases.items()}}
        return self._table

    def capabilities(self) -> Capabilities:
        qualified = frozenset(k for k in self._bindings if k.startswith(NAME + ":"))
        return replace(ANTIGRAVITY, binds_aliases=ANTIGRAVITY.binds_aliases | qualified,
                       launcher_owned_paths=self._owned, version=self._probe.version if self._probe else "")

    def probe(self) -> ProbeReport:
        path = self._binary if self._binary and Path(self._binary).is_file() else find_program(self._binary or BINARY)
        if path is None:
            self._probe = ProbeReport(ok=False, reason="missing")
            return self._probe
        ver = run_probe([path, "--version"])
        found = _VERSION_RE.search(ver.stdout)
        if ver.exit_code != 0 or found is None:
            self._probe = ProbeReport(ok=False, reason="version_unreadable", path=path)
            return self._probe
        listing = run_probe([path, *LISTING_ARGS])
        names = models.parse_listing(listing.stdout) if listing.exit_code == 0 else ()
        facts = {"listing": names}
        if listing.exit_code is None:
            self._probe = ProbeReport(ok=False, reason="probe_failed", version=found.group(1), path=path, facts=facts)
        elif listing.exit_code != 0:
            self._probe = ProbeReport(ok=False, reason="signed_out", version=found.group(1), path=path, facts=facts)
        else:
            self._probe = ProbeReport(ok=True, version=found.group(1), path=path, facts=facts)
        return self._probe

    def _report(self) -> ProbeReport:
        return self._probe if self._probe is not None else self.probe()

    # -- admission ------------------------------------------------------------------------------

    @property
    def judge_refusal(self) -> adm.Refusal:
        return adm.Refusal(adm.RESTRICTS_JUDGE_TOOLS, "the executor cannot hold a judge, reader or re-read to "
                                                       "read-only tools")

    def probe_refusal(self, report: ProbeReport) -> adm.Refusal | None:
        return adm.probe_refusal(report.reason)

    def offered_to(self, key: str) -> bool:
        """EXI-B33, EXI-B34: whether an operator's setting chose this executor for the session scope `key`; an executor
        built with no choice recorded (a test's own registry) is offered to every scope."""
        return self.offered is None or key in self.offered

    def _reference_line(self, tools: tuple[str, ...], commands: tuple[str, ...] = ()) -> str:
        """EAD-B6: the weaker line of a read-only session on this executor, formed from the command result's
        `unenforced` list for `tools`."""
        built = antigravity_command(capabilities=tools, shell_prefixes=commands, in_worktree=False, read_only=True,
                                    requires_confinement=False, workspace=".", model=None, effort=None,
                                    print_timeout=1)
        if isinstance(built, CommandRefusal):  # not reached: a read-only session with no confinement is built
            return weaker_line(())
        return weaker_line(built.unenforced)

    def admit(self, *, tools: tuple[str, ...], commands: tuple[str, ...] = (), requires_confinement: bool = False,
              aliases: tuple[str, ...] = (), effort: str | None = None, fallback: str | None = None) -> adm.Admission:
        """What preflight reads for a unit on this executor: the first refusal of EAD-B5 or the weaker line (EAD-B6);
        the aliases and the fallback alias are each bound and checked (EAM-B2)."""
        report = self._report()
        refusal = adm.admit(capabilities=tools, requires_confinement=requires_confinement,
                            aliases=(*aliases, *((fallback,) if fallback else ())),
                            effort=effort, listing=tuple(report.facts.get("listing", ())), bindings=self._bindings)
        if refusal is not None:
            return adm.Admission(refusal=refusal)
        return adm.Admission(weaker=self._reference_line(tools, commands))

    def workspace_warning(self, workdir: Path) -> str | None:
        """WTR-B25: a repository with `extensions.worktreeConfig` set gets a warning until probe P-WTR-4 shows the tool
        behaves in one of its worktrees."""
        try:
            held = git_run(["config", "--type=bool", "--get", "extensions.worktreeConfig"], workdir, check=False)
        except GitError:
            return None
        if held.strip() != "true":
            return None
        return (f"{NAME}: this repository sets extensions.worktreeConfig, and the tool's behaviour in a worktree of it "
                "has not been checked (probe P-WTR-4)")

    # -- runs -----------------------------------------------------------------------------------

    def run_judge(self, req: SessionRequest, views: ViewSet, sink: EventSink) -> SessionResult:
        return _refused("the antigravity executor runs no judge")

    def run_step(self, req: SessionRequest, sink: EventSink) -> SessionResult:
        report = self._report()
        if not report.ok:
            return self._refuse(req, f"antigravity is not usable: {report.reason}")
        if set(req.tools) & WRITING or any(t.startswith(("mcp:", "skill:")) or t == "subagent" for t in req.tools):
            return self._refuse(req, "the antigravity executor runs read-only steps only")
        listing = tuple(report.facts.get("listing", ()))
        asked = self._bindings.get(req.alias) or models.default_binding(req.alias)
        passed: str | None = None
        if asked is None and req.alias != "inherit":  # no row and no default: no model is guessed
            return self._refuse(req, f"alias-unbound: the binding table has no {req.alias!r}")
        if asked is not None:
            effort = req.options.effort
            passed = models.with_effort(asked, effort)
            refusal = models.check_model(asked, listing) or (models.check_effort(asked, effort, listing)
                                                             if effort else None)
            if refusal is not None:
                return self._refuse(req, f"{refusal.code}: {refusal.reason}")
        command = antigravity_command(capabilities=req.tools, shell_prefixes=req.commands,
                                      in_worktree=req.in_engine_worktree, read_only=True,
                                      requires_confinement=False, workspace=str(req.workdir), model=passed,
                                      effort=None, print_timeout=req.timeout_s + PRINT_TIMEOUT_MARGIN_S)
        if isinstance(command, CommandRefusal):
            return self._refuse(req, f"{command.code}: {command.reason}")
        return self._launch(req, sink, report, [report.path, *command.arguments], command.unenforced, asked)

    def _launch(self, req: SessionRequest, sink: EventSink, report: ProbeReport, argv: list[str],
                unenforced: tuple[str, ...], asked: str | None) -> SessionResult:
        owned = self._owned
        before = _workspace(req.workdir, owned)
        err_log = req.session_dir / "stderr.log" if req.session_dir is not None else None
        skip = err_log.stat().st_size if err_log is not None and err_log.exists() else 0
        reading = agy.Reading()

        def parse(line: bytes) -> list[Event]:
            one = agy.read_line(line)
            reading.events.extend(one.events)
            reading.unknown.extend(one.unknown)
            return one.events

        spec = LaunchSpec(argv=argv, stdin_payload=user_line(req.prompt), workdir=req.workdir, timeout_s=req.timeout_s,
                          idle_s=req.idle_s, session_key=req.session_key, session_dir=req.session_dir,
                          grace_s=self.grace_s)
        raw = launch(spec, parse, sink, stop=req.stop or self.stop)
        ended_at = time.time()  # the instant the process ended, read once (AGU-B1)
        first_error = None
        structured = None
        if err_log is not None and err_log.exists():
            with err_log.open("rb") as f:
                f.seek(skip)
                for n, one in enumerate(f.read(ERROR_READ_LIMIT).split(b"\n")):
                    if n == 0:
                        first_error = one
                    if structured is None and one.decode("utf-8", "replace").startswith(agy.STRUCTURED_PREFIX):
                        structured = one.decode("utf-8", "replace")
        outcome = agy.classify_outcome(reading, raw.exit_code, first_error, raw.stop_reason, req.tools,
                                       structured_error_line=structured, ended_at=ended_at)
        after = _workspace(req.workdir, owned)
        if before != after:  # EAD-B14: no step tool is enforced here, so the workspace itself is compared
            outcome = agy.workspace_changed(outcome)
        self.last_outcome = outcome
        summary = summarize(raw.events, raw.duration_s)
        res = build_result(raw, summary, cli_version=report.version, argv=argv, applied=(),
                           infra=outcome.infra_cause or process_cause(raw), error_kind=outcome.error_kind,
                           ok=outcome.ok, usage_limit=outcome.usage_limit,
                           usage_limit_resets_at=outcome.usage_limit_resets_at)
        if outcome.denied:
            res.denied = outcome.denied
        marks: dict[str, Any] = {NOT_SHIPPED: True, "weaker": weaker_line(unenforced)}
        if asked is not None:
            marks.update(models.model_record(asked, summary.model))
        elif summary.model:
            marks["ran_model"] = summary.model
        return self._keep(res, marks)

    def _keep(self, res: SessionResult, marks: dict[str, Any]) -> SessionResult:
        self._marks[id(res)] = (res, marks)
        while len(self._marks) > MARKS_KEPT:
            self._marks.pop(next(iter(self._marks)))
        return res

    def _refuse(self, req: SessionRequest, text: str) -> SessionResult:
        """A session this executor refuses to start: its record holds the unit's weaker line as a started one does
        (EAD-B8) and the `not_shipped` mark (EXI-B35); it is the line of the reading capabilities the request declares,
        for a request that declares writing or unmapped ones is refused for those, not weakened by them."""
        reading = tuple(t for t in req.tools if t in adm.READING) or ("read",)
        return self._keep(_refused(text), {NOT_SHIPPED: True, "weaker": self._reference_line(reading, req.commands)})

    def session_marks(self, res: SessionResult) -> dict[str, Any]:
        """What a session record and the status hold beside the result: `not_shipped`, the weaker line, the model the
        stream reported and, for a family that differs from the asked one, `family_mismatch` (EXI-B36, EAD-B8, EAM-B7)."""
        held = self._marks.get(id(res))
        return dict(held[1]) if held is not None and held[0] is res else {NOT_SHIPPED: True}
