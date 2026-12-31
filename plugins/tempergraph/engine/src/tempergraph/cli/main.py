"""The engine CLI's release 1 core verbs (CLI-B7, CLI-B8, CLI-B14, CLI-B17, CLI-B18, CLI-B19; milestone M1).

Exit codes are the caller contract (CON-B12, CON-B13, ADR `exit-codes-as-caller-contract`). Read-only verbs create nothing and call no model
(OVR-B15). Machine output is JSON with `schema_version`; a run's one-line outcome goes to stderr.
"""

from __future__ import annotations

import argparse
import contextlib
import dataclasses
import json
import logging
import os
import sys
import traceback
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import IO, Any

from tempergraph import executor_compat
from tempergraph.catalog import Catalog, PackageNotLoaded, from_registry, resolve_request
from tempergraph.cli import aggregate_cli, observe_cli, schedule_cli
from tempergraph.cli import audit as audit_cli
from tempergraph.cli import author as author_cli
from tempergraph.cli import install as install_cli
from tempergraph.cli import upgrade as upgrade_cli
from tempergraph.cli import workflows as workflows_cli
from tempergraph.constants import SCHEMA, WAIT_DEFAULT_TIMEOUT_S, WAIT_EXIT_MEANING, ExitCode
from tempergraph.contracts import WorkflowSpec, thread_id
from tempergraph.executors import optin
from tempergraph.executors.registry import Registry, default_registry
from tempergraph.ruling_words import RULING_WORDS
from tempergraph.store.layout import ROOT_VAR

# Every verb word of CLI-B7, CLI-B8, CLI-B14, reserved so it is never read as a workflow or a request (CLI-B2, AC-3).
VERBS = ("aggregate", "attention", "audit", "author", "batch", "blueprint", "carry", "config", "evals", "events", "executors", "facts",
         "graph", "handover", "hooks", "improve", "install", "label", "labels", "list", "literals", "logs", "orchestrate",
         "outcome", "promote-check", "report", "rerun", "resume", "run", "scaffold", "schedule", "self-check",
         "stats", "status", "stop", "store", "supervision", "update", "upgrade", "upgrade-check", "validate", "wait",
         "why", "workflows", "worktree", "help")
OPERATOR_REASONS = ("engine_defect", "judge_error", "environment", "plan", "request", "other")  # CLI-B24
WORKSPACES = ("auto", "worktree", "in_place")
CHECK_EXIT = {"ok": ExitCode.FINISHED, "needs": ExitCode.USAGE, "error": ExitCode.USAGE,
              "broken": ExitCode.INTERNAL}


class UsageError(Exception):
    pass


def whole_number(value: str | None, option: str) -> int | None:
    """LGD-B7, PLR-B4: the value of a `--last` option as a whole number above 0, None when not given; else refused."""
    if value is None:
        return None
    try:
        n = int(value)
    except ValueError:
        n = 0
    if n < 1:
        raise UsageError(f"{option} takes a whole number above 0, not {value!r}")
    return n


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> Any:  # exit 2 through our own path, never argparse's SystemExit text
        raise UsageError(message)


# CLI-B28: the top-level help lists the verbs in these groups, operating runs first; a verb in no group is listed last.
HELP_GROUPS = (
    ("Operate runs", ("run", "resume", "attention", "status", "wait", "events", "logs", "facts", "why", "stop", "handover",
                      "rerun", "report", "config")),
    ("Inspect and improve workflows", ("list", "graph", "validate", "audit", "outcome", "executors", "self-check",
                                       "improve", "label", "labels", "evals", "promote-check", "supervision", "stats",
                                       "aggregate", "store")),
    ("Author and upgrade workflows", ("author", "blueprint", "scaffold", "literals", "upgrade", "upgrade-check",
                                      "hooks")),
    ("Install, register and place runs", ("install", "update", "workflows", "worktree", "carry", "schedule", "help")),
)


class _TopParser(_Parser):
    def format_help(self) -> str:
        """CLI-B28: the verbs grouped, each with its one-line help, then the global options."""
        sub = next(a for a in self._actions if isinstance(a, argparse._SubParsersAction))
        helps = {c.dest: c.help or "" for c in sub._choices_actions}
        rest = [v for v in helps if not any(v in g for _, g in HELP_GROUPS)]
        lines = ["usage: tempergraph [--state-root DIR] <verb> ...", "", str(self.description), ""]
        for title, verbs in (*HELP_GROUPS, ("Other", tuple(rest))):
            shown = [v for v in verbs if v in helps]
            if not shown:
                continue
            lines.append(f"{title}:")
            lines += [f"  {v:<15} {helps[v]}" for v in shown]
            lines.append("")
        root = next(a for a in self._actions if "--state-root" in a.option_strings)
        lines += ["options:", "  -h, --help       show this help and exit", f"  --state-root DIR {root.help}", "",
                  "`tempergraph <verb> --help` shows one verb's options. A thread is named <workflow>/<task id> or by "
                  "its alias.", ""]
        return "\n".join(lines)


# The positionals that take any number of words (`nargs="*"`), by their destination.
STAR_POSITIONALS = ("request", "paths", "selectors")


def _parse(given: list[str]) -> argparse.Namespace:
    """Parse the command line the same way on every supported Python. Python 3.11's argparse fills a `*` positional
    when it meets the first option and then refuses the positional words after that option
    (`author start x --from sources templates`); 3.12 takes them. Those words join the positional here. A bare `--`
    ends the options on every version: the words after it join the positional as given, also when the positional was
    filled before an option (`run demo --detach -- --answers x`, `run demo fix it --detach -- --answers x`)."""
    a, extra = _parser().parse_known_args(given)
    if extra:
        target = next((n for n in STAR_POSITIONALS if isinstance(getattr(a, n, None), list)), None)
        end = extra.index("--") if "--" in extra else len(extra)
        if target is None or any(w.startswith("-") for w in extra[:end]):
            raise UsageError(f"unrecognized arguments: {' '.join(extra)}")
        getattr(a, target).extend(extra[:end] + extra[end + 1:])
    return a


def _changed_task_options(p: argparse.ArgumentParser) -> None:
    """CTN-B11: the words of a changed task, parsed only so that `resume` and `rerun` refuse them; hidden from help."""
    p.add_argument("request", nargs="*", help=argparse.SUPPRESS)
    p.add_argument("--input", action="append", default=[], help=argparse.SUPPRESS)
    p.add_argument("--continues", help=argparse.SUPPRESS)
    p.add_argument("--changed", action="append", default=[], help=argparse.SUPPRESS)
    p.add_argument("--left-out", action="append", default=[], help=argparse.SUPPRESS)


def _refuse_changed_task(env: Env, a: argparse.Namespace, spec: WorkflowSpec, task: str) -> None:
    """CTN-B11, CTN-B13: first in `resume` and `rerun`, before any read of state or pinned engine; exit 2."""
    from tempergraph.run import continuation

    try:
        continuation.refuse_changed_task(a)
        root = _root_or_none(env)
        message = continuation.request_file_changed(root, spec, task, env.cwd) if root is not None else None
    except continuation.ContinueRefused as exc:
        raise UsageError(str(exc)) from exc
    if message:
        raise UsageError(message)


def _parser() -> _Parser:
    p = _TopParser(prog="tempergraph", description="Tempered rails for AI workflows")
    p.add_argument("--state-root", metavar="DIR", help="outside a git repository: the state root to use; ignored inside one")
    sub = p.add_subparsers(dest="verb", parser_class=_Parser)

    run = sub.add_parser("run", help="resolve, preflight and start a workflow")
    run.add_argument("workflow", help="the workflow to run, by name")
    run.add_argument("request", nargs="*",
                     help="the request: text, a tracker key or a file path, as the workflow's input kind "
                          "says")
    run.add_argument("--check", action="store_true", help="resolve and preflight only; nothing is created")
    run.add_argument("--task-id",
                     help="the task id of the thread, 1 to 64 letters, digits, `.`, `_` or `-`; by default "
                          "it is derived from the request")
    run.add_argument("--input", action="append", default=[], metavar="K=V",
                     help="a workflow input; repeatable")
    run.add_argument("--continues", metavar="THREAD",
                     help="start a new thread that continues this earlier thread (<workflow>/<task id> or alias) "
                          "from the adjusted request, at the tip of its branch; needs --changed or --left-out")
    run.add_argument("--changed", action="append", default=[], metavar="LABEL=REASON",
                     help="with --continues: a criterion of the request that changed; repeatable")
    run.add_argument("--left-out", action="append", default=[], metavar="LABEL=REASON",
                     help="with --continues: a criterion left out, listed as not met; repeatable")
    run.add_argument("--reason", dest="operator_reason", choices=OPERATOR_REASONS, metavar="REASON",
                     help="with --continues: why the task is adjusted, one of: " + ", ".join(OPERATOR_REASONS)
                          + "; required when an agent starts")
    _run_options(run)

    res = sub.add_parser("resume", help="resume a paused, stopped or unfinished thread")
    res.add_argument("workflow", help="the workflow of the thread")
    res.add_argument("thread", help="the thread: <workflow>/<task id>, or its alias")
    res.add_argument("--decision", action="append", default=[],
                     help="one decision; repeat only for an ask's answer:<name>=<value>")
    res.add_argument("--answers", metavar="FILE", help="a JSON file mapping an ask's questions to their answers")
    res.add_argument("--apply-deadline", action="store_true",
                     help="apply the overdue deadline of a wait or an ask")
    res.add_argument("--unit", help="which pending gate the decision answers, when there are several")
    res.add_argument("--reason", dest="operator_reason", choices=OPERATOR_REASONS, metavar="REASON",
                     help="why the decision is made, one of: " + ", ".join(OPERATOR_REASONS)
                          + "; required when an agent decides at a pause, a person may omit it")
    res.add_argument("--unpin", action="store_true",
                     help="clear the thread's engine pin when this engine can resume it")
    res.add_argument("--use-registered", action="store_true",
                     help="move the thread to the workflow's registered content; refused, nothing written, when that "
                          "content breaks the thread's path")
    res.add_argument("--escalate", action="store_true",
                     help="take the offered one-step model escalation for the next attempt")
    fb = res.add_mutually_exclusive_group()
    fb.add_argument("--feedback", help="feedback for the next attempt of the paused unit")
    fb.add_argument("--feedback-file", help="a file holding the feedback for the next attempt")
    res.add_argument("--ruling", action="store_true", help="the feedback is a lasting ruling for this unit and every later one. " + RULING_WORDS)
    res.add_argument("--ruling-for", metavar="UNITS", help="comma-separated units the ruling applies to")
    res.add_argument("--revoke-ruling", action="append", default=[], metavar="ID",
                     help="revoke a ruling by its id; repeatable")
    res.add_argument("--accept-external", action="store_true",
                     help="allow a rewind past units that had external effects, such as a pushed branch")
    _changed_task_options(res)
    _run_options(res, start=False)

    rr = sub.add_parser("rerun", help="a new thread forked from an earlier one at a unit, linked to it")
    rr.add_argument("workflow", help="the workflow of the source thread")
    rr.add_argument("thread", help="the source thread: <workflow>/<task id>, or its alias")
    rr.add_argument("--from", dest="start_at", required=True, metavar="UNIT|start",
                    help="the unit to run again from (with `.item` for one item of a map), or `start`")
    rr.add_argument("--check", action="store_true", help="print the plan and check it; nothing is created")
    rfb = rr.add_mutually_exclusive_group()
    rfb.add_argument("--feedback", help="feedback for the first rerun attempt")
    rfb.add_argument("--feedback-file", help="a file holding the feedback for the first rerun attempt")
    rr.add_argument("--task-id", help="the task id of the new thread; by default <task id>~r<n>")
    rr.add_argument("--workspace", dest="rerun_workspace", choices=("current", "at-unit"), default="current",
                    help="the new worktree starts from the source branch's tip (current) or from the "
                         "commit when the source entered the unit (at-unit)")
    rr.add_argument("--same-branch", action="store_true",
                    help="reuse the branch and worktree of a finished source instead of a new branch")
    rr.add_argument("--drop-rulings", action="store_true", help="start without the source thread's rulings")
    rr.add_argument("--ruling", action="store_true", help="the feedback is a lasting ruling. " + RULING_WORDS)
    rr.add_argument("--accept-external", action="store_true",
                    help="allow a rerun past units that had external effects, such as a pushed branch")
    _changed_task_options(rr)
    _spellings(rr)
    _caller_options(rr)
    rr.add_argument("--json", action="store_true", help="print the outcome as JSON")
    _settings_options(rr, resume=True)
    st = sub.add_parser("status", help="one line for each thread, the status document, or one thread's detail document")
    st.add_argument("selectors", nargs="*", metavar="selector",
                    help="threads, aliases or workflows, any number; with none, every thread of this state root. "
                         "Several selectors, or a terminal, print one line for each thread")
    st.add_argument("--short", action="store_true",
                    help="one line for each thread (state, exit, cost, unit, visit, attempt, last record, age, what it waits for); "
                         "with --json one small document")
    st.add_argument("--full", action="store_true", help="the status document, one row for each thread, even on a terminal")
    st.add_argument("--finished", action="store_true",
                    help="with the line form: list finished threads too, which a list of a workflow or of every thread leaves out")
    st.add_argument("--detail", action="store_true", help="the run detail document of one thread")
    st.add_argument("--unit", help="with --detail: one unit in full")
    st.add_argument("--no-live", action="store_true", help="with --detail: leave out the live session blocks")
    st.add_argument("--json", action="store_true", help="machine output (the default for status)")
    st.add_argument("--all-roots", action="store_true", help="every state root on this machine, not only the current one")
    st.add_argument("--turn", action="store_true",
                    help="who holds the machine's turn for long commands and which runs wait for it, in order (with --json: one document)")
    ev = sub.add_parser("events", help="a thread's run-log records in order")
    ev.add_argument("selector", help="the thread: <workflow>/<task id>, or its alias")
    ev.add_argument("--since", type=int, metavar="SEQ", help="only records after this sequence number")
    ev.add_argument("--follow", action="store_true", help="keep printing new records until the run ends")
    ev.add_argument("--activity", metavar="SESSION_KEY", help="one session's activity journal instead")
    ev.add_argument("--record", action="append", metavar="KIND",
                    help="only the records of this kind; repeatable; not with --activity")
    ev.add_argument("--unit", metavar="UNIT", help="only the records of this unit; not with --activity")
    ev.add_argument("--last", metavar="N",
                    help="only the last N records left after --since, --record and --unit; a whole number above 0")
    ev.add_argument("--json", action="store_true", help="one JSON object per line")
    ev.add_argument("--timeout", type=float, help=argparse.SUPPRESS)
    sub.add_parser("list", help="the workflow catalog")
    va = sub.add_parser("validate", help="validate a workflow")
    va.add_argument("workflow", help="the workflow to validate, by name or package folder")
    ex = sub.add_parser("executors", help="registered executors and their capabilities")
    ex.add_argument("--probe", action="store_true",
                    help="also run each executor's read-only probes (version, sign-in); calls no model")
    sc = sub.add_parser("self-check", help="a step's preview of its gate's check, run by the step itself")
    sc.add_argument("ticket", help="the ticket the engine gave the step for its preview")
    hk = sub.add_parser("hooks", help="commands the engine runs on lifecycle events: add, remove, list, test")
    hks = hk.add_subparsers(dest="action", required=True)
    hka = hks.add_parser("add", help="register a command for an event: hooks add <event> -- <argv…>")
    hka.add_argument("event", help="the event the hook runs on")
    hka.add_argument("argv", nargs=argparse.REMAINDER, help="the command and its arguments, after `--`")
    _caller_options(hka)
    hkr = hks.add_parser("remove", help="remove one hook by its id")
    hkr.add_argument("id", help="the hook's id, as `hooks list` prints it")
    _caller_options(hkr)
    hks.add_parser("list", help="the registered hooks")
    hkt = hks.add_parser("test", help="run an event's hooks once against a fixture facts file")
    hkt.add_argument("event", help="the event to run the hooks of")
    fa = sub.add_parser("facts", help="read-only facts about a run")
    fa.add_argument("selector", help="the thread: <workflow>/<task id>, or its alias")
    wy = sub.add_parser("why", help="why a thread that is not running stopped, and what answers it; read-only")
    wy.add_argument("selector", help="the thread: <workflow>/<task id>, or its alias")
    wy.add_argument("--json", action="store_true", help="the stop document as one JSON document")
    wy.add_argument("--full", action="store_true",
                    help="print every blocker of the pause and of the newest answered pause, the step's statement and "
                         "every question whole, with no clip and no size bound")
    wy.add_argument("--decisions", action="store_true",
                    help="the thread's last gate decisions instead, newest first: unit, attempt, verdict, failed "
                         "criteria, blockers and where it went")
    wy.add_argument("--last", metavar="N",
                    help="with --decisions: print the last N decisions (default 5); a whole number above 0")
    gr = sub.add_parser("graph", help="the workflow diagram")
    gr.add_argument("workflow", help="the workflow to draw")
    gr.add_argument("--format", choices=("mermaid", "md", "json", "svg"), default="mermaid",
                    help="the diagram format: mermaid (the default), md, json or svg")
    gr.add_argument("--overlay", metavar="THREAD", help="show a thread's counts on the diagram; read-only")
    wa = sub.add_parser(
        "wait", help="block until a thread's outcome",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="exit codes:\n" + "\n".join(f"  {int(c)} {m}" for c, m in WAIT_EXIT_MEANING.items()))
    wa.add_argument("selectors", nargs="+", metavar="selector",
                    help="one or more threads: <workflow>/<task id>, or an alias")
    wa.add_argument("--any", action="store_true",
                    help="watch every named thread and return when the first one stops running")
    wa.add_argument("--timeout", type=float, default=WAIT_DEFAULT_TIMEOUT_S,
                    help=f"seconds to wait before giving up (default {WAIT_DEFAULT_TIMEOUT_S:g}); "
                         "0 waits with no time limit; a negative value is refused")
    wa.add_argument("--skip-stopped", action="store_true",
                    help="with --any, leave out the named threads that were not running when the wait began")
    wa.add_argument("--text", action="store_true", help="print the result as text, the reason first")
    hp = sub.add_parser("help", help="this list of verbs, grouped")
    hp.add_argument("--json", action="store_true",
                    help="print every verb, sub-verb, argument and option as one JSON document")
    so = sub.add_parser("stop", help="ask a live run to stop")
    so.add_argument("selector", help="the thread: <workflow>/<task id>, or its alias")
    so.add_argument("--now", action="store_true", help="stop the open session now instead of draining")
    _caller_options(so)
    ho = sub.add_parser("handover", help="record a lost runner as exit 5 and hand it to the improvement loop")
    ho.add_argument("selector", nargs="?", help="a workflow name, a thread <workflow>/<task id> or its alias; "
                                                "none selects every thread")
    _caller_options(ho)
    wt = sub.add_parser("worktree", help="run worktrees")
    wsub = wt.add_subparsers(dest="action", parser_class=_Parser)
    wl = wsub.add_parser("list",
                         help="list this repository's run worktrees with their thread, branch and state")
    wl.add_argument("--all", action="store_true", help="also foreign worktrees and git worktrees no record owns")
    wl.add_argument("--json", action="store_true", help="print the list as JSON")
    wp = wsub.add_parser("path",
                         help="print a thread's worktree path, for cd \"$(tempergraph worktree path "
                              "<thread>)\"")
    wp.add_argument("thread", help="the thread: <workflow>/<task id>, or its alias")
    wr = wsub.add_parser("prune", help="list removable run worktrees; --apply removes them, clean ones only")
    wr.add_argument("--thread", metavar="THREAD", help="only this thread's worktree")
    wr.add_argument("--finished", action="store_true", help="only worktrees of finished threads")
    wr.add_argument("--older-than", type=float, metavar="DAYS",
                    help="only worktrees older than this many days")
    wr.add_argument("--apply", action="store_true",
                    help="remove the listed worktrees; without it nothing is removed")
    wr.add_argument("--json", action="store_true", help="print the list as JSON")
    _caller_options(wr)
    observe_cli.add_parsers(sub)
    aggregate_cli.add_parsers(sub)
    ca = sub.add_parser("carry", help="a run's state on its own git branch, to move it between machines: push, pull, status, drop")
    ca.add_argument("action", choices=("push", "pull", "status", "drop"),
                    help="push the thread's state to its branch, pull it, show its status or drop the "
                         "branch")
    ca.add_argument("workflow", help="the workflow of the thread")
    ca.add_argument("thread", help="the thread: <workflow>/<task id>, or its alias")
    ca.add_argument("--remote", help="the git remote to use (default origin)")
    ca.add_argument("--force", action="store_true",
                    help="take over a thread whose lease another machine holds; the takeover is recorded")
    ca.add_argument("--json", action="store_true", help="print the outcome as JSON")
    _caller_options(ca)
    co = sub.add_parser("config", help="resolved run settings and the settings files")
    csub = co.add_subparsers(dest="action", parser_class=_Parser)
    cs = csub.add_parser("show",
                         help="the settings a run of the workflow would get, and the layer each value "
                              "comes from")
    cs.add_argument("workflow", help="the workflow to resolve settings for")
    cs.add_argument("--thread", help="resolve for this existing thread instead of a new run")
    cs.add_argument("--key", help="a glob over the keys shown")
    _spellings(cs)
    _settings_options(cs)
    cs.add_argument("--json", action="store_true", help="print the settings as JSON")
    cv = csub.add_parser("validate", help="check the settings files, or one file, without running anything")
    cv.add_argument("--file", help="the settings file to check")
    csub.add_parser("paths", help="print where the settings files are read from")
    workflows_cli.add_parsers(sub)
    audit_cli.add_parsers(sub)
    schedule_cli.add_parsers(sub)
    author_cli.add_parsers(sub)
    install_cli.add_parsers(sub)
    upgrade_cli.add_parsers(sub)
    from tempergraph.cli import outcome as outcome_cli

    outcome_cli.add_parser(sub, _Parser)
    from tempergraph.cli import improve as improve_cli

    improve_cli.add_parsers(sub, _Parser)
    return p


def _settings_options(p: argparse.ArgumentParser, resume: bool = False) -> None:
    p.add_argument("--set", action="append", default=[], metavar="KEY=VALUE", dest="set_",
                   help="set one run setting for this thread; repeatable (`tempergraph config show` lists the keys)")
    p.add_argument("--settings", metavar="FILE", help="a JSON map of keys to values, recorded as flags")
    p.add_argument("--profile", action="append", default=None,
                   help="apply a named settings profile from the settings files; repeatable")
    if resume:
        p.add_argument("--unset", action="append", default=[], metavar="KEY",
                       help="drop a setting given by a flag on an earlier call; repeatable")
        p.add_argument("--reload-settings", action="store_true",
                       help="read the settings files and profiles again instead of the thread's snapshot")


# Named run options that are spellings of `--set` (ROP-B1 to ROP-B13): option dest -> key, or a `<unit>=<value>` pair.
SPELLINGS = {"executor": "steps.executor", "judge_executor": "judges.executor", "model": "steps.model",
             "judge_model": "judges.model", "timeout": "steps.timeout_s", "judge_timeout": "judges.timeout_s",
             "idle": "steps.idle_s", "run_cost_cap": "run.run_cost_cap_usd", "worktree_root": "run.worktree.root",
             "worktree_base": "run.worktree.base", "worktree_cleanup": "run.worktree.cleanup",
             "auto_reopen": "run.auto_reopen", "daily_cap": "run.daily_cap_usd", "audit_rate": "run.audit_rate",
             "audit_executor": "run.audit_executor"}
PER_UNIT = {"step_executor": "executor", "step_model": "model"}


def _caller_options(p: argparse.ArgumentParser) -> None:
    """PRV-B18: run options, never settings; each call is classified on its own."""
    p.add_argument("--caller", choices=("person", "agent", "pipeline", "orchestrator", "scheduler", "engine"),
                   help="who is calling: person, agent or pipeline (the others are kept for the engine's own "
                        "supervisors); a declaration can only lower trust")
    p.add_argument("--as-agent", action="store_true", help="the same as --caller agent")
    p.add_argument("--caller-app", help="the name of the calling agent or pipeline application, recorded with the call")
    p.add_argument("--relayed", action="store_true",
                   help="the decision is a person's, carried by an agent; checked against the person's turns after what was shown")


# The help text of each named run option (ROP-B2); the setting it spells is named after it.
SPELLING_HELP = {
    "executor": "the executor of every step",
    "judge-executor": "the executor of every judge",
    "model": "the model of every step, as an alias such as sonnet or opus",
    "judge-model": "the model of every judge, as an alias",
    "timeout": "seconds a step session may run before it is stopped",
    "judge-timeout": "seconds a judge session may run before it is stopped",
    "idle": "seconds a step session may stay silent before it is stopped",
    "run-cost-cap": "the most this run may spend, in USD; the run stops with exit 5 when it is reached",
    "daily-cap": "the self-improvement loop's spending limit per UTC day, in USD",
    "auto-reopen": "re-open a run that ended on spent retries, a step timeout or an infrastructure failure up to N times",
    "audit-rate": "the chance, 0 to 1, that a second judge audits a judgement; the audit never changes the verdict",
    "audit-executor": "the executor of the audit judge",
}


def _spellings(p: argparse.ArgumentParser) -> None:
    for opt, text in SPELLING_HELP.items():
        p.add_argument(f"--{opt}", help=f"{text} (sets {SPELLINGS[opt.replace('-', '_')]})")
    p.add_argument("--step-executor", action="append", default=[], metavar="STEP=NAME",
                   help="the executor of one step; repeatable")
    p.add_argument("--step-model", action="append", default=[], metavar="STEP=ALIAS",
                   help="the model of one step; repeatable")
    p.add_argument("--approve", action="append", default=[], metavar="STEP",
                   help="add a person's approval pause at this step's gate; repeatable")
    p.add_argument("--grant", action="append", default=[], metavar="UNIT=CAPABILITY[,…]",
                   help="give a unit extra tool capabilities for this run; repeatable")
    p.add_argument("--allow-command", action="append", default=[], metavar="UNIT=PREFIX",
                   help="let a unit run shell commands that start with this prefix; repeatable")
    p.add_argument("--enforce-tools", action="store_true",
                   help="limit each step to the tools it declares; a step on an executor that cannot enforce them is refused")
    p.add_argument("--strict-permissions", action="store_true",
                   help="enforce declared tools, refuse undeclared ones and never run an executor in an automatic-approval mode")


def _run_options(p: argparse.ArgumentParser, start: bool = True) -> None:
    _spellings(p)
    _caller_options(p)
    p.add_argument("--schedule", metavar="FIRE_ID", help="reserved to the schedule tick: needs its fire token")
    p.add_argument("--json", action="store_true", help="print the outcome as JSON")
    p.add_argument("--detach", action="store_true", help="start the run in the background and return once it has started")
    p.add_argument("--carry", action="store_true",
                   help="keep this thread's state on its own git branch so another machine can pick it up")
    _settings_options(p, resume=not start)
    p.add_argument("--pause-before", action="append", default=[], metavar="UNIT",
                   help="pause before this unit starts; repeatable")
    p.add_argument("--dry-run", action="store_const", const=True, default=None,
                   help="self-improvement files nothing; every step runs (the flag run.loop_dry_run true)")
    p.add_argument("--no-dry-run", action="store_true",
                   help="self-improvement files; ends a dry run (the flag run.loop_dry_run false)")
    if start:
        p.add_argument("--alias", help="a short name for the thread, usable wherever a thread is named")
        p.add_argument("--label", help="a free-text label shown with the thread")
        p.add_argument("--worktree-root", help="where run worktrees are made: sibling, in_repo or path:<absolute> (sets run.worktree.root)")
        p.add_argument("--worktree-base", help="what a run worktree starts from: head, default_branch or ref:<name> (sets run.worktree.base)")
        p.add_argument("--worktree-cleanup", help="never, or on_finish to remove the run worktree when the run finishes (sets run.worktree.cleanup)")
        ws = p.add_mutually_exclusive_group()
        ws.add_argument("--workspace", choices=WORKSPACES,
                        help="where the run works: its own git worktree, in place, or auto (chosen from the "
                             "workflow and the checkout)")
        ws.add_argument("--worktree", dest="workspace", action="store_const", const="worktree",
                        help="the same as --workspace worktree")
        ws.add_argument("--in-place", dest="workspace", action="store_const", const="in_place",
                        help="the same as --workspace in_place")


@dataclasses.dataclass(kw_only=True)
class Env:
    catalog: Catalog
    registry: Registry
    cwd: Path
    out: IO[str]
    err: IO[str]
    run_settings: Callable[..., Any] | None = None  # tests pass a factory to replace the backoff sleep
    signals: tuple[Mapping[str, str], bool] | None = None  # (environment, terminal); tests stub them (PRV-AC1)
    hand_over: Callable[[Path, list[str]], int] | None = None  # tests replace the pinned engine's launch
    starter: Callable[..., bool] | None = None  # tests replace the launch of a detached run's process (DTR-B7)
    argv: tuple[str, ...] = ()  # this process's own arguments, handed unchanged to a pinned engine (MIG-B12, MIG-B13, MIG-B14)

    def caller(self, a: argparse.Namespace) -> dict[str, Any]:
        """PRV-B13, once per mutating call, before any write; read-only verbs never call this."""
        from tempergraph.provenance import CallerRefused, classify
        from tempergraph.schedule.token import entry_for_fire

        known = getattr(a, "caller_block", None)
        if known:  # a scheduled run classifies its caller once, before it reads its hand-off ticket (TCK-B17)
            return dict(known)
        env, tty = self.signals or (os.environ, sys.stdin.isatty() and sys.stdout.isatty())
        declared = getattr(a, "caller", None) or ("agent" if getattr(a, "as_agent", False) else None)
        try:
            return classify(env, tty, declared=declared, caller_app=getattr(a, "caller_app", None),
                            schedule=getattr(a, "schedule", None), entry_for_fire=entry_for_fire)
        except CallerRefused as exc:
            raise UsageError(f"{exc.code}: {exc}") from exc


def _emit(env: Env, doc: Any) -> None:
    env.out.write(json.dumps(doc, indent=2, sort_keys=False, default=str) + "\n")


def _spec(env: Env, name: str) -> WorkflowSpec:
    if name in VERBS:
        own = env.catalog.specs.get(name)
        if own is not None and own.builtin:  # a built-in workflow's threads are resumed and read like any other
            return own
        raise UsageError(f"{name!r} is a reserved verb, not a workflow (CLI-B2)")
    if name not in env.catalog.specs and env.catalog.broken_reason(name) is None:
        from tempergraph.package.manifest import workflow_name

        name = workflow_name(name)  # the plugin name `<workflow>-tgraph` names the same workflow (ADR `a-workflow-plugin-name-is-the-workflow-name-plus-tgraph`)
    broke = env.catalog.broken_reason(name)
    if broke is not None:
        raise PackageNotLoaded(broke[0], broke[1], remedy=broke[2])
    if name not in env.catalog.specs:
        raise UsageError(f"unknown workflow {name!r}; `tempergraph list` shows the catalog")
    return env.catalog.specs[name]


def _inputs(pairs: Sequence[str]) -> dict[str, str]:
    out = {}
    for p in pairs:
        k, sep, v = p.partition("=")
        if not sep or not k:
            raise UsageError(f"--input {p!r}: expected key=value")
        out[k] = v
    return out


def _flags(env: Env, a: argparse.Namespace) -> dict[str, Any]:
    """`--settings`, then `--set`, then the named spellings: every one lands on the flag layer (RST-B22, RST-B23)."""
    from tempergraph.settings import parse_value

    flags: dict[str, Any] = {}
    if getattr(a, "settings", None):
        try:
            doc = json.loads((env.cwd / a.settings).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise UsageError(f"--settings {a.settings}: {type(exc).__name__}") from exc
        if not isinstance(doc, dict):
            raise UsageError(f"--settings {a.settings}: not a JSON object of keys to values")
        flags.update(doc)
    for pair in getattr(a, "set_", None) or []:
        k, sep, v = pair.partition("=")
        if not sep or not k:
            raise UsageError(f"--set {pair!r}: expected key=value")
        flags[k] = parse_value(v)
    for dest, key in SPELLINGS.items():
        v = getattr(a, dest, None)
        if v is not None:
            flags[key] = parse_value(v)
    if getattr(a, "dry_run", None) and getattr(a, "no_dry_run", False):
        raise UsageError("argument --no-dry-run: not allowed with argument --dry-run")
    if getattr(a, "dry_run", None):
        flags["run.loop_dry_run"] = True
    elif getattr(a, "no_dry_run", False):
        flags["run.loop_dry_run"] = False
    for dest, name in PER_UNIT.items():
        for pair in getattr(a, dest, None) or []:
            unit, sep, v = pair.partition("=")
            if not sep or not unit:
                raise UsageError(f"--{dest.replace('_', '-')} {pair!r}: expected <step>=<value>")
            flags[f"{unit}.{name}"] = parse_value(v)
    for unit in getattr(a, "approve", None) or []:
        flags[f"{unit}.approve"] = True
    for opt, pairs in (("grant", getattr(a, "grant", None)), ("allow-command", getattr(a, "allow_command", None))):
        for pair in pairs or []:  # a person's tool grant for this run (RST-B28, RST-B29, RST-B30)
            unit, sep, v = pair.partition("=")
            if not sep or not unit or not v:
                raise UsageError(f"--{opt} {pair!r}: expected <unit>=<value>")
            if opt == "allow-command":
                key, items = f"{unit}.commands.add", [v]
            else:
                key = f"{unit}.views.add" if unit.startswith("judge:") else f"{unit}.tools.add"
                items = [c.strip() for c in v.split(",") if c.strip()]
            flags[key] = list(dict.fromkeys(list(flags.get(key) or []) + items))
    if getattr(a, "workspace", None):
        flags["run.workspace"] = a.workspace
    if getattr(a, "enforce_tools", False):
        flags["run.enforce_tools"] = True
    if getattr(a, "strict_permissions", False):
        flags["run.strict_permissions"] = True
    return flags


def _settings(env: Env, a: argparse.Namespace, mutating: bool = True) -> Any:
    from tempergraph.run.runner import RunSettings

    caller = env.caller(a) if mutating else {}
    fields: dict[str, Any] = {"flags": {**(getattr(a, "ticket_flags", None) or {}), **_flags(env, a)},
                              "caller": caller,
                              "relayed": bool(getattr(a, "relayed", False)),
                              "profiles": tuple(a.profile) if getattr(a, "profile", None) is not None else None}
    if getattr(a, "schedule", None) and caller.get("kind") == "scheduler":  # TCK-B24: every start path writes the fire
        block = caller["schedule"]
        fields.update(origin="schedule", schedule={k: block[k] for k in ("schedule_id", "fire_id", "slot")})
    if hasattr(a, "alias"):
        fields.update(alias=a.alias, label=a.label)
    if getattr(a, "escalate", False):
        fields["escalate"] = True
    if getattr(a, "carry", False):
        fields["carry"] = True
    if getattr(a, "continuation", None) is not None:  # CTN-B1: the adjustment is part of the request given here
        fields["continues"] = a.continuation.adjustment
        fields["operator_reason"] = getattr(a, "operator_reason", None)
    if getattr(a, "pause_before", None):  # FLX-B10
        fields["pause_before"] = tuple(a.pause_before)
    if hasattr(a, "unset"):
        fields.update(unset=tuple(a.unset), reload_settings=a.reload_settings)
    if hasattr(a, "ruling"):
        if getattr(a, "ruling_for", None) and not a.ruling:
            raise UsageError("--ruling-for needs --ruling")
        fields.update(ruling=a.ruling, revoke_rulings=tuple(getattr(a, "revoke_ruling", None) or ()),
                      accept_external=bool(getattr(a, "accept_external", False)),
                      ruling_for=tuple(u.strip() for u in (getattr(a, "ruling_for", None) or "").split(",")
                                       if u.strip()))
    if env.run_settings is not None:
        return env.run_settings(**fields)
    return RunSettings(**fields)


def next_commands(out: Any) -> list[str]:
    """CLI-B27: the reads that explain a pause (exit 3) or a stop for budget or infrastructure (exit 5)."""
    tid = out.thread_id
    if not tid or out.exit_code not in (ExitCode.PAUSED, ExitCode.BUDGET_OR_INFRA):
        return []
    if out.exit_code == ExitCode.PAUSED:
        unit = (out.payload or {}).get("unit")
        return [f"tempergraph status {tid} --detail" + (f" --unit {unit}" if unit else ""), "tempergraph attention"]
    return [f"tempergraph status {tid} --detail", f"tempergraph logs {tid}"]


def _loop_exit(env: Env, out: Any, since: str | None) -> dict[str, Any] | None:
    """SIL-B63 (and SIL-B62 for `attention`): what the loop child of this exit sent, kept waiting and withheld, when the child has ended before the
    command does (`TEMPERGRAPH_LOOP=inline`). The summary is the thread's newest, written at or after `since`; none,
    or one that holds nothing to report, gives None. Reads only, and never changes the exit (OVR-B4)."""
    if since is None or not out.thread_id or "/" not in str(out.thread_id):
        return None
    try:
        from tempergraph.improve import child, loop_summary

        root = _root_or_none(env)
        if child.mode() != "inline" or root is None:
            return None
        workflow, _, task = str(out.thread_id).partition("/")
        s = loop_summary.thread_newest(root, workflow, task)
        if s is None or str(s.get("ts") or "") < since:
            return None
        sent = [x for x in s.get("sent") or [] if isinstance(x, dict)] if isinstance(s.get("sent"), list) else []
        waiting = int(s["waiting"]) if isinstance(s.get("waiting"), int) else 0
        withheld = int(s["withheld"]) if isinstance(s.get("withheld"), int) else 0
        notice = s.get("notice") if isinstance(s.get("notice"), str) and s.get("notice") else None
        spend: dict[str, Any] = {}
        raw = s.get("spend")
        if isinstance(raw, dict):  # LLIM-B7: by kind, named only when the total is above 0
            spend = {k: {"reported": float((raw.get(k) or {}).get("reported") or 0),
                         "estimated": float((raw.get(k) or {}).get("estimated") or 0)}
                     for k in loop_summary.SPEND_KINDS}
            total = round(sum(v["reported"] + v["estimated"] for v in spend.values()), 4)
            spend = {**spend, "total_usd": total} if total > 0 else {}
        if not (sent or waiting or withheld or notice or spend):
            return None
        return {"sent": sent, "waiting": waiting, "withheld": withheld, **({"notice": notice} if notice else {}),
                **({"spend": spend} if spend else {})}
    except Exception:  # noqa: BLE001 - the exit's own result stands
        return None


def _stop_model(env: Env, out: Any, spec: WorkflowSpec | None) -> dict[str, Any] | None:
    """SDD-B1 to SDD-B3: the stop document of the thread an exit 3, 4 or 5 ended, as `why` makes it (after the run
    released its lock); None when it cannot be built, and nothing else of the output changes."""
    if spec is None or not out.thread_id or out.exit_code not in (ExitCode.PAUSED, ExitCode.STOPPED,
                                                                   ExitCode.BUDGET_OR_INFRA):
        return None
    try:
        from tempergraph.observe import stop_document

        root = _root_or_none(env)
        if root is None:
            return None
        return stop_document.fit(stop_document.build(root, spec, str(out.thread_id)))
    except Exception:  # noqa: BLE001 - the exit's own result stands
        return None


def _report(env: Env, out: Any, as_json: bool, since: str | None = None, *,
            spec: WorkflowSpec | None = None) -> int:
    after = next_commands(out)
    doc: dict[str, Any] = {"schema_version": 1, "exit_code": int(out.exit_code), "reason": out.reason,
                           "thread_id": out.thread_id, "message": out.message, "payload": out.payload,
                           "refusals": out.refusals, "warnings": out.warnings, "next": after}
    stop_text: str | None = None
    model = _stop_model(env, out, spec)
    if model is not None:
        try:
            from tempergraph.observe import stop_document

            stop_json = json.loads(stop_document.to_json(model))
            stop_text = stop_document.to_text(model)
            doc["stop"] = stop_json
        except Exception:  # noqa: BLE001
            stop_text = None
            doc.pop("stop", None)
    loop = _loop_exit(env, out, since)
    later: str | None = None
    if loop is not None:
        doc["loop"] = loop
    else:  # SIL-B64: the loop files after this exit has printed; one line says so, and where a report may go
        try:
            handed = getattr(out, "loop_after", None)
            if handed:
                from tempergraph.improve import reports

                later = reports.exit_line(handed.get("repositories") or [])
                doc["loop"] = {"after_exit": True, "repositories": list(handed.get("repositories") or []),
                               "notice": later}
        except Exception:  # noqa: BLE001 - the exit's own result stands
            later = None
    if as_json:
        _emit(env, doc)
    line = out.message or out.reason or ExitCode(out.exit_code).name.lower()
    env.err.write(f"{out.thread_id or 'tempergraph'}: {line}\n")
    if loop is not None:  # in the words of `improve reports` (SIL-B60)
        from tempergraph.improve import reports

        for x in loop["sent"]:
            env.err.write(f"  {reports.report_line({**x, 'state': 'sent'})}\n")
        env.err.write(f"  {loop['waiting']} waiting, {loop['withheld']} withheld\n")
        if loop.get("spend"):  # LLIM-B7
            sp = loop["spend"]  # the total, then each kind that cost something: `1.50 USD with 0.50 USD for judges ...`
            kinds = [f"{sp[k]['reported'] + sp[k]['estimated']:.2f} USD for {k}" for k in sp
                     if k != "total_usd" and sp[k]["reported"] + sp[k]["estimated"] > 0]
            names = " and ".join([", ".join(kinds[:-1]), kinds[-1]] if len(kinds) > 1 else kinds)
            env.err.write(f"  loop spent {sp['total_usd']:.2f} USD" + (f" with {names}" if names else "") + "\n")
        if loop.get("notice"):
            env.err.write(f"  {loop['notice']}\n")
    if later:
        with contextlib.suppress(Exception):  # SIL-B58: a line that cannot be printed never changes the exit
            env.err.write(f"  {later}\n")
    if out.payload and out.payload.get("resume"):
        env.err.write(f"  {out.payload['resume']}\n")
    if stop_text:  # SDD-B1: after the resume command, before the `next` reads
        env.err.write(stop_text if stop_text.endswith("\n") else stop_text + "\n")
    for i, cmd in enumerate(after):  # CLI-B27
        env.err.write(f"  {'next: ' if i == 0 else '      '}{cmd}\n")
    return int(out.exit_code)


def _scheduled(env: Env, a: argparse.Namespace) -> None:
    """TCK-B17: a scheduled run checks its fire token before anything is written, then takes its request, inputs,
    options and label from the hand-off ticket the tick left (SEC-B6) and removes the ticket. The token leaves this
    process's environment so no step session inherits it."""
    from tempergraph.schedule import launch, token

    a.caller_block = env.caller(a)  # exit 2 `schedule_token_invalid` or `schedule_reserved` here
    os.environ.pop(token.ENV_VAR, None)
    ticket = launch.read_ticket(str(a.schedule))
    if ticket is None:
        raise UsageError("schedule_ticket_invalid: the fire's hand-off ticket is missing or malformed")
    a.request = str(ticket["request"]).split()
    a.input = [f"{k}={v}" for k, v in ticket["inputs"].items()]
    a.label = ticket["label"]
    a.ticket_flags = dict(ticket["flags"])
    a.profile = list(ticket["profiles"]) or None


def _otlp_warnings(env: Env) -> list[dict[str, Any]]:
    """`run --check` names each `otlp` sink that a run would refuse or disable, as the run's own warning does."""
    from tempergraph.observe.telemetry import export

    try:
        from tempergraph.store.layout import home_path

        return [{"code": "otlp_sink", "unit": None, "message": text}
                for text in export.refusals(home_path(), _root_or_none(env))]
    except Exception:  # a check never fails for this
        return []


def _aims_warnings(spec: Any, env: Env) -> list[dict[str, Any]]:
    """AIM-B8, AIM-B9: the warnings a workflow's declared aims give in this repository; none when they cannot be read."""
    from tempergraph.improve import aims

    try:
        root = _root_or_none(env)
        return aims.check_warnings(spec, root.parent if root is not None else env.cwd, root)
    except Exception:  # noqa: BLE001 - a warning never stops the check
        return []


def _continuation(env: Env, a: argparse.Namespace, spec: WorkflowSpec, task_id: str) -> Any:
    """CTN-B1 to CTN-B6: None when the start continues no thread; raises `ContinueRefused` otherwise."""
    from tempergraph.run import continuation

    if not a.continues:
        if a.changed or a.left_out:
            raise continuation.ContinueRefused("continues_missing", "--changed and --left-out need --continues")
        return None
    root = _root_or_none(env)
    if root is None:
        raise continuation.ContinueRefused("not_git", "not inside a git repository")
    caller = env.caller(a)
    return continuation.prepare(root, env.cwd, env.catalog.specs, workflow=spec.name, task_id=task_id,
                                thread=a.continues, changed=a.changed, left_out=a.left_out, caller=caller,
                                reason=a.operator_reason, worktree_base=a.worktree_base)


def cmd_run(env: Env, a: argparse.Namespace) -> int:
    from tempergraph.executors.preflight import preflight
    from tempergraph.run.runner import SettingsRefused, settle_start, start

    if getattr(a, "schedule", None) and not a.check:
        _scheduled(env, a)
    try:
        spec = _spec(env, a.workflow)
    except PackageNotLoaded as exc:
        if a.check:
            broken: dict[str, Any] = {"schema_version": 1, "status": "broken", "workflow": a.workflow,
                                      "reason": exc.reason}
            if exc.detail:
                broken["message"] = exc.detail
            _emit(env, broken)
        else:
            env.err.write(f"{a.workflow}: {exc}\n")
            if exc.remedy:
                env.err.write(f"{exc.remedy}\n")
        return int(CHECK_EXIT["broken"])
    if a.request and a.request[0] in VERBS:
        raise UsageError(f"{a.request[0]!r} is a reserved verb and cannot start a request (CLI-B2)")
    if spec.builtin:  # UWF-B5: a built-in workflow is started by its own verb
        raise UsageError(f"{spec.name} is started by `tempergraph {spec.name} <workflow>`, not by `run`")
    for name in a.pause_before:  # FLX-B11: refused before spend, by `--check` too
        if name not in spec.units:
            raise UsageError(f"breakpoint_unknown: --pause-before {name}: the workflow has no such unit")
    try:
        res = resolve_request(spec, list(a.request), _inputs(a.input), env.cwd, a.task_id)
    except PackageNotLoaded as exc:
        _emit(env, {"schema_version": 1, "status": "broken", "workflow": spec.name, "reason": exc.reason})
        return int(CHECK_EXIT["broken"])
    cont = None
    if res.status == "ok":
        from tempergraph.run.continuation import ContinueRefused

        try:
            cont = _continuation(env, a, spec, res.task_id)
        except ContinueRefused as exc:  # CTN-B2, CTN-B3, CTN-B4, CTN-B6: before any write; `--check` says the same
            if not a.check:
                raise UsageError(str(exc)) from exc
            _emit(env, {"schema_version": 1, "status": "error", "workflow": spec.name, "task_id": res.task_id,
                        "thread_id": thread_id(spec.name, res.task_id),
                        "refusals": [{"code": exc.code, "unit": None, "message": str(exc)}], "warnings": [],
                        "command_limits": []})
            return int(CHECK_EXIT["error"])
        a.continuation = cont
        if cont is not None:
            a.worktree_base = cont.base
    if a.check or res.status != "ok":
        doc: dict[str, Any] = {"schema_version": 1, "status": res.status, "workflow": spec.name}
        if res.status == "ok":
            doc.update(task_id=res.task_id, thread_id=thread_id(spec.name, res.task_id))
            if cont is not None:
                doc["continues"] = {"thread": cont.adjustment["thread"], "branch": cont.branch,
                                    "base_commit": cont.base_commit}
            try:
                settled = settle_start(spec, _settings(env, a, mutating=False),
                                       _root_or_none(env))
            except SettingsRefused as exc:  # the same refusals `run` gives (CLI-AC2, RST-B9)
                doc.update(status="error", refusals=[{"code": f.code, "unit": f.unit, "message": f.message}
                                                     for f in exc.findings], warnings=[], command_limits=[])
                _emit(env, doc)
                return int(CHECK_EXIT["error"])
            optin.register_chosen(env.registry, spec, settled.resolved)  # EXI-B33: a check sees what a start sees
            rv = settled.run
            rep = preflight(settled.spec, env.registry, enforce_tools=bool(rv["enforce_tools"]),
                            strict_permissions=bool(rv["strict_permissions"]), workdir=env.cwd)
            if not rep.refusals:  # GRD-B17: the refusal a start gives once the working folder is known
                from tempergraph.executors.preflight import audit_executor_of, judge_reach_findings
                from tempergraph.workspace import WorkspaceRefused as _Refused
                from tempergraph.workspace import resolve_workspace as _resolve

                try:
                    wplan = _resolve(settled.spec, env.cwd, rv["workspace"], task_id=res.task_id,
                                     prefix=str(rv["worktree.branch_prefix"]),
                                     base=str(rv.get("worktree.base") or "head"),
                                     root=str(rv.get("worktree.root") or "sibling"))
                except _Refused:
                    wplan = None  # the other checks of the branch treat it; no reach finding
                if wplan is not None:
                    judge_reach_findings(rep, env.registry, in_place=wplan.mode == "in_place",
                                        audit=audit_executor_of(rv))
            counts: dict[str, int] = {}
            for f in rep.authoring_warnings:
                counts[f.code] = counts.get(f.code, 0) + 1
            from tempergraph.run.commands import long_commands_notice

            notice = long_commands_notice(env.cwd)  # TRN-B27: a declaration that protects nothing is said, not silent
            doc.update(refusals=[{"code": f.code, "unit": f.unit, "message": f.message} for f in rep.refusals],
                       warnings=[{"code": f.code, "unit": f.unit, "message": f.message} for f in rep.warnings]
                       + ([{"code": "long_commands_unused", "unit": None, "message": notice}] if notice else [])
                       + _aims_warnings(spec, env)  # AIM-B8, AIM-B9
                       + _otlp_warnings(env),  # TEL-B38, TSX-B3: a sink that would get nothing says why
                       authoring_warnings={"counts": counts, "total": sum(counts.values()),
                                           "command": f"tempergraph validate {spec.name}"},
                       judges=rep.judges, settings_digest=settled.resolved.digest,
                       command_limits=_command_limits(env, settled))  # CLRD-B10
            if rep.refusals:
                doc["status"] = "error"
            else:  # the refusal `run` gives after validation: a child that needs git
                from tempergraph.model import subworkflow
                from tempergraph.store.layout import outside_git
                from tempergraph.workspace import WorkspaceRefused, file_missing_at_base, resolve_workspace

                needs = (subworkflow.unit_reasons(settled.spec) + subworkflow.needs_git(settled.spec)  # WSP-B18
                         if outside_git(env.cwd) else [])
                if needs:
                    doc["refusals"] = [{"code": "needs_git", "unit": None, "message": f"outside a git repository this "
                                                                                       f"run cannot use {n}"} for n in needs]
                    doc["status"] = "error"
                elif settled.spec.input.kind == "file":  # CLI-B21: refuse a file request missing at the base ref
                    base_str = str(rv.get("worktree.base") or "head")
                    if base_str != "head":
                        try:
                            plan = resolve_workspace(settled.spec, env.cwd, rv["workspace"],
                                                     prefix=str(rv["worktree.branch_prefix"]),
                                                     base=base_str, root=str(rv.get("worktree.root") or "sibling"))
                            if plan.main is not None and plan.base_commit:
                                err = file_missing_at_base(plan.main, plan.base_commit, plan.base_ref,
                                                           res.inputs.get("file", ""))
                                if err:
                                    doc["refusals"] = [{"code": "request_missing_at_base", "unit": None,
                                                        "message": err}]
                                    doc["status"] = "error"
                        except WorkspaceRefused:
                            pass
                if cont is not None and doc["status"] != "error":  # CTN-B6: a start that would run in place
                    try:
                        cplan = resolve_workspace(settled.spec, env.cwd, rv["workspace"], task_id=res.task_id,
                                                  prefix=str(rv["worktree.branch_prefix"]),
                                                  base=str(rv.get("worktree.base") or "head"),
                                                  root=str(rv.get("worktree.root") or "sibling"))
                        refusal = ("continues_in_place", "a continuation needs its own worktree, and this start "
                                                         "would run in place") if cplan.mode != "worktree" else None
                    except WorkspaceRefused as exc:
                        refusal = (exc.word, str(exc))
                    if refusal:
                        doc["refusals"] = [{"code": refusal[0], "unit": None, "message": refusal[1]}]
                        doc["status"] = "error"
        elif res.status == "needs":
            doc["questions"] = [{"name": q.name, "question": q.question, "choices": list(q.choices or [])}
                                for q in res.questions]
        else:
            doc["message"] = res.message
        _emit(env, doc)
        return int(CHECK_EXIT[doc["status"]])
    settings = _settings(env, a)
    if getattr(a, "detach", False):  # DTR-B1, DTR-B4: refused first, then the process starts the run
        from tempergraph.cli import detach_start
        from tempergraph.run.runner import probe_start

        return detach_start.detach(env, a, "run", thread_id(spec.name, res.task_id),
                                   lambda: probe_start(spec, res.task_id, res.inputs, env.cwd, env.registry, settings))
    from tempergraph.store.layout import now_iso

    since = now_iso()
    out = start(spec, res.task_id, res.inputs, env.cwd, env.registry, settings)
    return _report(env, out, a.json, since, spec=spec)


def cmd_resume(env: Env, a: argparse.Namespace) -> int:
    from tempergraph.run.runner import resume

    try:
        spec = _spec(env, a.workflow)
    except PackageNotLoaded as exc:
        if exc.reason != "engine_too_old":
            raise
        env.err.write(f"{a.workflow}: {exc}\n")
        if exc.remedy:
            env.err.write(f"{exc.remedy}\n")
        env.err.write("The thread is unchanged; resume it after the engine is updated.\n")
        return int(CHECK_EXIT["broken"])
    task = a.thread.split("/", 1)[1] if a.thread.startswith(spec.name + "/") else a.thread
    _refuse_changed_task(env, a, spec, task)
    feedback = a.feedback
    if a.feedback_file:
        path = (env.cwd / a.feedback_file)
        try:
            feedback = path.read_text(encoding="utf-8")
        except OSError as exc:
            raise UsageError(f"--feedback-file {a.feedback_file}: {type(exc).__name__}") from exc
    code = _pinned_engine(env, spec, task, a)
    if code is not None:
        return code
    answers: dict[str, Any] = {}
    if a.answers:  # ASK-B8: a JSON map of answers
        try:
            doc = json.loads((env.cwd / a.answers).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise UsageError(f"--answers {a.answers}: {type(exc).__name__}") from exc
        if not isinstance(doc, dict):
            raise UsageError(f"--answers {a.answers}: not a JSON map of answers")
        answers.update(doc)
    words = []
    for text in a.decision:
        if text.startswith("answer:") and "=" in text:
            name, _, value = text[len("answer:"):].partition("=")
            answers[name] = value
        else:
            words.append(text)
    if len(words) > 1:
        raise UsageError("one --decision a resume; only answer:<name>=<value> repeats")
    settings = dataclasses.replace(_settings(env, a), answers=answers, apply_deadline=bool(a.apply_deadline),
                                   unit=a.unit, operator_reason=a.operator_reason,
                                   use_registered=bool(a.use_registered))
    if getattr(a, "detach", False):  # DTR-B1, DTR-B4
        from tempergraph.cli import detach_start
        from tempergraph.run.runner import probe_resume

        return detach_start.detach(env, a, "resume", thread_id(spec.name, task),
                                   lambda: probe_resume(spec, task, env.cwd, env.registry,
                                                        decision=words[0] if words else None, feedback=feedback,
                                                        settings=settings))
    from tempergraph.store.layout import now_iso

    since = now_iso()
    out = resume(spec, task, env.cwd, env.registry, decision=words[0] if words else None, feedback=feedback,
                 settings=settings)
    if out.exit_code == ExitCode.FINISHED:  # MIG-B12, MIG-B13, MIG-B14: a pin ends with its thread
        from tempergraph.durability import engine_file

        root = _root_or_none(env)
        if root is not None:
            engine_file.unpin(root, spec.name, task)
    return _report(env, out, a.json, since, spec=spec)


def _pinned_engine(env: Env, spec: WorkflowSpec, task: str, a: argparse.Namespace) -> int | None:
    """MIG-B12, MIG-B13, MIG-B14, before anything else: None when this engine resumes the thread, else the exit code of the
    pinned engine that did, or 2 with the reason."""
    from tempergraph.durability import engine_file
    from tempergraph.install import environment, launch
    from tempergraph.store.layout import home_path

    root = _root_or_none(env)
    if root is None or not engine_file.path(root, spec.name, task).is_file():
        return None
    if getattr(a, "unpin", False):
        why = engine_file.try_unpin(root, spec.name, task)
        if why:
            raise UsageError(f"--unpin: {why}")
    action, detail = engine_file.at_resume(root, spec.name, task)
    if action == "move":
        return None
    if action == "refuse":
        raise UsageError(str(detail))
    argv = [x for x in env.argv if x != "--unpin"]
    return (env.hand_over or launch.hand_over)(environment.interpreter(home_path() / "engines" / str(detail)), argv)


def _feedback_text(env: Env, a: argparse.Namespace) -> str | None:
    if getattr(a, "feedback_file", None):
        try:
            return (env.cwd / a.feedback_file).read_text(encoding="utf-8")
        except OSError as exc:
            raise UsageError(f"--feedback-file {a.feedback_file}: {type(exc).__name__}") from exc
    return getattr(a, "feedback", None)


def cmd_rerun(env: Env, a: argparse.Namespace) -> int:
    from tempergraph.run.rerun import rerun

    spec = _spec(env, a.workflow)
    task = a.thread.split("/", 1)[1] if a.thread.startswith(spec.name + "/") else a.thread
    _refuse_changed_task(env, a, spec, task)
    from tempergraph.store.layout import now_iso

    since = now_iso()  # SIL-B63: a summary older than this command is never named
    out = rerun(spec, task, env.cwd, env.registry, start_at=a.start_at, feedback=_feedback_text(env, a),
                settings=_settings(env, a, mutating=not a.check), task_id=a.task_id, workspace_from=a.rerun_workspace,
                same_branch=a.same_branch, drop_rulings=a.drop_rulings, accept_external=a.accept_external,
                check=a.check)
    if isinstance(out, dict):
        _emit(env, out)
        return 0
    if a.check:  # `rerun --check` refuses as `rerun` does, and prints one document (RRN-AC4)
        _emit(env, {"schema_version": 1, "status": "error", "reason": out.reason, "message": out.message,
                    "refusals": out.refusals or [out.message]})
        return int(out.exit_code)
    return _report(env, out, a.json, since, spec=spec)


def _root(env: Env) -> Path:
    from tempergraph.store.layout import NotInRepository, state_root_path

    try:
        return state_root_path(env.cwd)
    except NotInRepository as exc:
        raise UsageError("not inside a git repository") from exc


def _needs_git(env: Env, what: str) -> None:
    """WSP-B15 to WSP-B18: a verb that works on branches or worktrees is refused outside a git repository."""
    from tempergraph.store.layout import outside_git

    if outside_git(env.cwd):
        raise UsageError(f"needs_git: {what} needs a git repository")


def _root_or_none(env: Env) -> Path | None:
    from tempergraph.store.layout import NotInRepository, state_root_path

    try:
        return state_root_path(env.cwd)
    except NotInRepository:
        return None


def _command_limits(env: Env, settled: Any) -> list[dict[str, Any]]:
    """CLRD-B10: the reading before a run, from the rows the seconds are read from (`runs/<workflow>` under the state
    root); an empty list outside a repository. Read-only."""
    from tempergraph.run import limit_reading

    root = _root_or_none(env)
    runs_root = root / "runs" / settled.spec.name if root is not None else None
    return limit_reading.command_limits(runs_root, settled.spec, float(settled.run.get("self_check_defer_share") or 0.8))


def _one(env: Env, selector: str) -> tuple[WorkflowSpec, str]:
    from tempergraph.durability.status import Selector, select

    found = select(_root(env), env.catalog.specs, Selector(value=selector))
    if not found:
        raise UsageError(_no_thread(env, selector))
    if len(found) != 1:
        raise UsageError(f"{selector!r} names more than one thread")
    return found[0]


def _thread_of(env: Env, selector: str) -> str:
    """RVL-B2: the thread id a selector names (a workflow with one thread, a thread id, an alias), from the registered
    names, the thread lists and the alias table; it loads no package and reads no checkpoint. Of two threads that share
    an alias the one whose run lock is held wins, else the latest. A selector that names no thread is refused (CLI-B29)."""
    from tempergraph.durability import alias as aliases
    from tempergraph.durability.lock import is_held
    from tempergraph.durability.status import split_thread, thread_names
    from tempergraph.store.layout import lock_path

    root, names = _root(env), env.catalog.names()
    if selector in names:
        found = thread_names(root, selector)
        if len(found) > 1:
            raise UsageError(f"{selector!r} names more than one thread")
        if found:
            return found[0]
    elif "/" in selector and split_thread(selector)[0] in names:
        return selector

    def live(t: str) -> bool:
        workflow, task = split_thread(t)
        return is_held(lock_path(root, workflow, task))

    tid = aliases.resolve(root, selector, live)
    if tid and split_thread(tid)[0] in names:
        return tid
    raise UsageError(_no_thread(env, selector))


def _no_thread(env: Env, selector: str) -> str:
    """CLI-B29: the refusal of a selector that names no thread, with the threads whose task id it is."""
    from tempergraph.durability.status import thread_names

    same = [t for w in env.catalog.names() for t in thread_names(_root(env), w) if t.split("/", 1)[-1] == selector]
    hint = f"; did you mean {', '.join(sorted(same))}" if same else ""
    return (f"{selector!r} names no thread: name a thread as <workflow>/<task id> or by its alias, or give a "
            f"workflow name{hint}")


def cmd_handover(env: Env, a: argparse.Namespace) -> int:
    """LRH-B2 to LRH-B4: hands each lost runner of the selected threads to the loop and prints one entry for each."""
    from tempergraph.durability.status import Selector, select
    from tempergraph.improve import lost

    root = _root(env)
    if a.selector and a.selector not in env.catalog.specs and not select(root, env.catalog.specs, Selector(value=a.selector)):
        raise UsageError(_no_thread(env, a.selector))  # CLI-B29: before any write
    caller = env.caller(a)  # CLI-B16: classified once, before any write
    threads = lost.settle(root, env.catalog.specs, a.selector, env.registry, caller)
    _emit(env, {"schema_version": 1, "threads": threads})
    return int(ExitCode.BUDGET_OR_INFRA) if any(t["result"] == "failed" for t in threads) else 0


def cmd_status(env: Env, a: argparse.Namespace) -> int:
    selectors = list(a.selectors)
    a.selector = selectors[0] if selectors else None  # the first selector, for readers of the namespace
    if a.turn:  # TRR-B1 to TRR-B5: the turn is read alone, before any other read
        for given, name in ((a.selector, "a thread"), (a.detail, "--detail"), (a.unit, "--unit"),
                            (a.no_live, "--no-live"), (a.all_roots, "--all-roots"), (a.short, "--short"),
                            (a.full, "--full"), (a.finished, "--finished")):
            if given:
                raise UsageError(f"--turn is read alone: it cannot be given with {a.selector if name == 'a thread' else name}")
        from tempergraph.observe import turn_read
        from tempergraph.store.layout import home_path

        turn = turn_read.document(home_path())
        if a.json:
            _emit(env, turn)
        else:
            env.out.write("\n".join(turn_read.text(turn)) + "\n")
        return 0
    many = len(selectors) > 1
    for clash, words in ((a.short and a.full, "--short and --full"),
                         (a.detail and a.short, "--detail and --short"), (a.detail and a.full, "--detail and --full"),
                         (a.detail and many, "--detail and more than one selector"),
                         (a.all_roots and a.short, "--all-roots and --short"),
                         (a.all_roots and many, "--all-roots and more than one selector")):
        if clash:  # STL-B10: before any thread is read
            raise UsageError(f"{words} cannot be given together")
    from tempergraph.durability.status import Selector, status

    plain = not (a.full or a.detail or a.all_roots)
    if a.short or (plain and (many or (not a.json and _stdout_is_terminal(env)))):  # STL-B1, STL-B2, STL-B3
        from tempergraph.observe import status_lines

        shown = status_lines.select_lines(_root(env), env.catalog.specs, selectors, bool(a.finished))  # STL-B1 to STL-B9
        if a.json:
            _emit(env, status_lines.document(shown.threads, shown.left_out))
        else:
            for f in shown.threads:
                env.out.write(status_lines.text(f) + "\n")
            if shown.left_out:
                env.out.write(status_lines.left_out_line(shown.left_out) + "\n")
        for missing in shown.unknown:  # STL-B7: the others are shown, each selector that selects none is named
            env.err.write(f"tempergraph: {_no_thread(env, missing)}\n")
        return int(ExitCode.USAGE) if shown.unknown else 0
    if a.detail:
        from tempergraph.observe.detail import detail

        if not a.selector:
            raise UsageError("status --detail needs one thread")
        spec, tid = _one(env, a.selector)
        doc = detail(_root(env), spec, tid, unit=a.unit, with_live=not a.no_live)
        if doc is None:
            raise UsageError(f"{a.unit!r} is not a unit of {spec.name}")
        if doc["run"].get("state") == "none":
            raise UsageError(f"{tid}: no such thread")
        _emit(env, doc)
        return 0
    if a.unit:
        raise UsageError("--unit needs --detail")
    if a.all_roots:
        from tempergraph.observe.rows import index_roots

        doc = status(_root(env), env.catalog.specs, Selector(value=a.selector))
        here = str(_root(env).resolve())
        for r in doc["threads"]:
            r["state_root"] = here
        doc["roots"] = [{"path": here, "missing": False}]
        for entry in index_roots():
            if entry["path"] == here:
                continue
            doc["roots"].append({"path": entry["path"], "missing": entry["missing"]})
            if entry["missing"]:
                continue
            for r in status(Path(entry["path"]), env.catalog.specs, Selector(value=a.selector))["threads"]:
                doc["threads"].append({**r, "state_root": entry["path"]})
        _refuse_empty(env, a.selector, doc)
        _emit(env, doc)
        return 0
    if many:  # STL-B12: one row for each selected thread, in the order of the selectors, once each
        from tempergraph.observe import status_lines
        from tempergraph.store.layout import now_iso

        got = status_lines.resolve(_root(env), env.catalog.specs, selectors)
        doc = {"schema_version": SCHEMA["status"], "generated_at": now_iso(),
               "threads": [r for tid in got.threads
                           for r in status(_root(env), env.catalog.specs, Selector(value=tid))["threads"]]}
        unknown = got.unknown
    else:
        doc = status(_root(env), env.catalog.specs, Selector(value=a.selector))
        unknown = []
    from tempergraph.observe.sinks import warnings
    from tempergraph.store.layout import home_path

    lines = warnings(home_path())
    if lines:
        doc["warnings"] = lines  # CST-B10, CST-B12, CST-B13: a sink failing for 7 days
    from tempergraph.cli.schedule_cli import CLOCK
    from tempergraph.observe.attention import trigger_stale

    stale = trigger_stale(home_path(), CLOCK().timestamp())  # TCK-B7: read-only, shown only when a heartbeat is old
    if stale:
        doc["trigger_stale"] = stale
    if not many:
        _refuse_empty(env, a.selector, doc)
    _emit(env, doc)
    for name in unknown:  # STL-B7: the others are shown, each selector that selects none is named
        env.err.write(f"tempergraph: {_no_thread(env, name)}\n")
    return int(ExitCode.USAGE) if unknown else 0


def _stdout_is_terminal(env: Env) -> bool:
    """STL-B2: whether standard output is a terminal."""
    if env.signals is not None and not env.signals[1]:  # the process's own terminal signal, when given
        return False
    isatty = getattr(env.out, "isatty", None)
    return bool(isatty()) if callable(isatty) else False


def _refuse_empty(env: Env, selector: str | None, doc: Mapping[str, Any]) -> None:
    """CLI-B29: a selector that is not a workflow name and selects no thread is refused, as the other readers do."""
    if selector and selector not in env.catalog.specs and not doc.get("threads"):
        raise UsageError(_no_thread(env, selector))


def cmd_events(env: Env, a: argparse.Namespace) -> int:
    from tempergraph.durability.lock import is_held
    from tempergraph.run import events as evmod
    from tempergraph.store.layout import lock_path, run_dir, session_dir

    last = whole_number(a.last, "--last")  # PLR-B4: before any read
    if a.activity:
        for given, name in ((a.record, "--record"), (a.unit, "--unit")):
            if given:
                raise UsageError(f"{name} reads the run log, not a session's activity journal: leave out --activity")
    tid = _thread_of(env, a.selector)  # RVL-B2: no package and no checkpoint
    workflow, task = tid.split("/", 1)
    root = _root(env)
    log = run_dir(root, workflow, task) / "run.jsonl"
    if not log.exists():
        raise UsageError(f"{tid} has no run log")
    lock = lock_path(root, workflow, task)

    def held() -> bool:
        return is_held(lock)

    def show(rec: dict[str, Any]) -> None:
        env.out.write((json.dumps(rec, ensure_ascii=False) if a.json else evmod.narrate(rec)) + "\n")
        env.out.flush()

    if a.activity:
        sdir = session_dir(root, workflow, task, a.activity)
        journal = sdir / "activity.jsonl"
        if not sdir.is_dir():
            raise UsageError(f"{tid} has no session {a.activity!r}")
        lines = (evmod.follow_activity(journal, sdir / "live.json", held, a.since, timeout_s=a.timeout)
                 if a.follow else evmod.activity(journal, a.since))
        for ln in lines:
            env.out.write(json.dumps(ln, ensure_ascii=False) + "\n")
        return 0
    kinds = tuple(a.record or ())
    if a.follow:
        recs = evmod.follow(log, held, a.since, timeout_s=a.timeout, match=evmod.matcher(kinds, a.unit), tail_n=last)
    else:
        recs = iter(evmod.last(evmod.select(evmod.records(log, a.since), kinds, a.unit), last))
    for rec in recs:
        show(rec)
    return 0


def cmd_list(env: Env, a: argparse.Namespace) -> int:
    _emit(env, env.catalog.to_json())
    return 0


def cmd_validate(env: Env, a: argparse.Namespace) -> int:
    from tempergraph.executors.preflight import preflight

    spec = _spec(env, a.workflow)
    rep = preflight(spec, env.registry)
    doc = {"schema_version": 1, "workflow": spec.name, "ok": rep.ok,
           "findings": [{"severity": "error", "code": f.code, "unit": f.unit, "message": f.message}
                        for f in rep.refusals]
           + [{"severity": "warning", "code": f.code, "unit": f.unit, "message": f.message}
              for f in rep.authoring_warnings + rep.warnings],
           "deferred_views": {u: [dataclasses.asdict(d) for d in ds] for u, ds in rep.deferred.items()}}
    _emit(env, doc)
    return 0 if rep.ok else int(ExitCode.USAGE)


def cmd_executors(env: Env, a: argparse.Namespace) -> int:
    rows = []
    for name in env.registry.available():
        ex = env.registry.get(name)
        caps = ex.capabilities()
        row: dict[str, Any] = {"name": name, "capabilities": dataclasses.asdict(caps)}
        facts = getattr(ex, "live_facts", None)  # live probe facts and their recorded state (CLI-B3)
        if isinstance(facts, dict):
            row["live_facts"] = dict(facts)
        if a.probe:
            pr = ex.probe()
            row["probe"] = {"ok": pr.ok, "reason": pr.reason, "version": pr.version, "path": pr.path,
                            "facts": dict(pr.facts)}
        row["compat"] = executor_compat.row(name, row["probe"]["version"] if a.probe else caps.version)  # LIF-AC4
        rows.append(row)
    _emit(env, {"schema_version": 1, "executors": rows})
    return 0


def cmd_self_check(env: Env, a: argparse.Namespace) -> int:
    """CHK-B17: the one verb a step session may call; it changes no state."""
    from tempergraph.run import selfcheck

    root = _root_or_none(env)
    if root is None:
        env.out.write("self-check: unknown or expired ticket; nothing was run\n")
        return int(ExitCode.USAGE)
    return selfcheck.run(root, a.ticket, env.out)


def cmd_hooks(env: Env, a: argparse.Namespace) -> int:
    """HOK-B1 to HOK-B6: the operator's registry of lifecycle hooks; add and remove write, list and test do not."""
    from tempergraph.observe import hooks

    root = _root(env)
    try:
        if a.action == "add":
            caller = env.caller(a)
            words = a.argv[1:] if a.argv[:1] == ["--"] else a.argv
            _emit(env, {"schema_version": 1, "added": hooks.add(root, a.event, words), "caller": caller})
        elif a.action == "remove":
            caller = env.caller(a)
            _emit(env, {"schema_version": 1, "removed": hooks.remove(root, a.id), "caller": caller})
        elif a.action == "list":
            _emit(env, {"schema_version": 1, "events": list(hooks.RUN_EVENTS), "hooks": hooks.load(root)})
        else:
            results = hooks.test(root, a.event)
            _emit(env, {"schema_version": 1, "event": a.event, "results": results})
            return int(ExitCode.FINISHED if all(r["ok"] for r in results) else ExitCode.ADVISORY)
    except hooks.HookRefused as exc:
        raise UsageError(str(exc)) from exc
    return int(ExitCode.FINISHED)


def cmd_facts(env: Env, a: argparse.Namespace) -> int:
    from tempergraph.durability.status import row

    spec, tid = _one(env, a.selector)
    r = row(_root(env), spec, tid)
    keep = ("thread_id", "workflow", "state", "alive", "pending_gates", "workspace", "alias", "label", "origin",
            "exit_code", "exit_reason", "cost", "artifacts", "next")
    _emit(env, {"schema_version": SCHEMA["status"], **{k: r[k] for k in keep if k in r}})
    return 0


def cmd_why(env: Env, a: argparse.Namespace) -> int:
    """STD-B1 to STD-B5: the stop document of one thread; writes nothing and never hands a lost runner over."""
    from tempergraph.observe import decisions, stop_document

    full = bool(getattr(a, "full", False))
    last = whole_number(getattr(a, "last", None), "--last")  # LGD-B7: refused before any read
    if getattr(a, "decisions", False):
        if full:
            raise UsageError("--decisions and --full do not go together: --full prints the whole texts of the stop document")
        from tempergraph.store.layout import run_dir

        tid = _thread_of(env, a.selector)  # no package and no checkpoint: the run log alone
        if not (run_dir(_root(env), *tid.split("/", 1)) / "run.jsonl").is_file():
            raise UsageError(_no_thread(env, a.selector))  # LGD-B8: a thread that does not exist has no "no decision"
        doc = decisions.build(_root(env), tid, last or decisions.DEFAULT_LAST)
        text = decisions.to_json(doc) if a.json else decisions.text(doc, tid)
        env.out.write(text if text.endswith("\n") else text + "\n")
        return 0
    if last is not None or getattr(a, "last", None) is not None:
        raise UsageError("--last goes with --decisions")
    spec, tid = _one(env, a.selector)
    model = stop_document.build(_root(env), spec, tid, full=full)
    if not full:
        model = stop_document.fit(model)  # SDF-B1: the full form is not bounded
    if model.get("state") == "none":
        raise UsageError(_no_thread(env, a.selector))
    text = stop_document.to_json(model) if a.json else stop_document.to_text(model)
    env.out.write(text if text.endswith("\n") else text + "\n")
    return 0  # STD-B26: an `unreadable` model is a document too (one line, exit 0); an error past the reads is exit 1


def cmd_graph(env: Env, a: argparse.Namespace) -> int:
    from tempergraph.model.diagram import diagram_model, to_mermaid

    model = diagram_model(_spec(env, a.workflow))
    if a.overlay:
        from tempergraph.durability.status import split_thread
        from tempergraph.observe.overlay import overlay
        from tempergraph.store.layout import run_dir

        spec, tid = _one(env, a.overlay)
        if spec.name != a.workflow:
            raise UsageError(f"{tid} is a run of {spec.name!r}, not of {a.workflow!r}")
        if not (run_dir(_root(env), spec.name, split_thread(tid)[1]) / "run.jsonl").exists():
            raise UsageError(f"{tid} has no run log to overlay")
        model["overlay"] = overlay(_root(env), spec.name, split_thread(tid)[1])
    if a.format == "json":
        _emit(env, model)
    elif a.format == "svg":
        from tempergraph.model.diagram import to_svg

        env.out.write(to_svg(model))
    else:
        text = to_mermaid(model)
        env.out.write(f"```mermaid\n{text}\n```\n" if a.format == "md" else text + "\n")
    return 0


def cmd_wait(env: Env, a: argparse.Namespace) -> int:
    from tempergraph.cli import wait_output
    from tempergraph.durability.status import _threads, wait

    if not a.timeout >= 0:  # a negative value and nan; 0 is no time limit
        raise UsageError("--timeout must not be negative")
    if not a.any and len(a.selectors) > 1:
        raise UsageError("wait names one thread; several threads need --any (DUR-B16)")
    pairs: list[tuple[WorkflowSpec, str]] = []
    for sel in a.selectors:  # WTV-B11: every name selects one thread that exists, before any wait
        spec, tid = _one(env, sel)
        if tid not in _threads(_root(env), spec):
            raise UsageError(_no_thread(env, sel))
        if tid not in [t for _, t in pairs]:
            pairs.append((spec, tid))
    if a.any:  # DUR-B16: the first named thread that stops running, verdicts not counted
        from tempergraph.durability.status import wait_any

        outcome: Any = wait_any(_root(env), pairs, a.timeout, skip_stopped=a.skip_stopped)
    else:
        outcome = wait(_root(env), pairs[0][0], pairs[0][1], a.timeout)
    if a.text:
        env.out.write(wait_output.text(_root(env), pairs, outcome, a.timeout))
    else:
        _emit(env, wait_output.document(_root(env), pairs, outcome, any_=a.any))
    return int(outcome.exit_code)


def cmd_help(env: Env, a: argparse.Namespace) -> int:
    """CLI-B28: `tempergraph help` prints what `tempergraph --help` prints; CLI-B32: `--json` prints the tree."""
    if getattr(a, "json", False):
        _emit(env, command_tree())
    else:
        env.out.write(_parser().format_help())
    return 0


def _option(a: argparse.Action) -> dict[str, Any]:
    """One argument or option as the command tree shows it (CLI-B32)."""
    nargs = a.nargs
    takes = not isinstance(a, (argparse._StoreConstAction, argparse._CountAction, argparse.BooleanOptionalAction))
    doc: dict[str, Any] = {
        "name": a.option_strings[-1] if a.option_strings else (a.metavar if isinstance(a.metavar, str) else a.dest),
        "flags": list(a.option_strings),
        "positional": not a.option_strings,
        "help": a.help,
        "metavar": (a.metavar if isinstance(a.metavar, str) else a.dest.upper()) if takes and a.option_strings
        else None,
        "choices": [str(c) for c in a.choices] if a.choices is not None else None,
        "required": bool(a.required),
        "repeatable": isinstance(a, (argparse._AppendAction, argparse._AppendConstAction)),
        "takes_value": takes,
        "nargs": nargs if isinstance(nargs, (int, type(None))) else str(nargs),
    }
    if a.option_strings and takes and a.default not in (None, [], argparse.SUPPRESS):
        doc["default"] = a.default if isinstance(a.default, (str, int, float, bool)) else str(a.default)
    return doc


def _command(name: str, text: str | None, p: argparse.ArgumentParser) -> dict[str, Any]:
    options, subs = [], []
    for a in p._actions:
        if isinstance(a, argparse._SubParsersAction):
            texts = {c.dest: c.help for c in a._choices_actions}
            subs += [_command(n, texts.get(n), sp) for n, sp in a.choices.items()]
        elif a.dest != "help" and a.help is not argparse.SUPPRESS:
            options.append(_option(a))
    usage = " ".join(p.format_usage().split())
    return {"name": name, "help": text, "usage": usage.removeprefix("usage: "), "arguments": options,
            "verbs": subs}


def command_tree() -> dict[str, Any]:
    """CLI-B32: the whole CLI as one document, built from the same parser `--help` reads."""
    top = _parser()
    sub = next(a for a in top._actions if isinstance(a, argparse._SubParsersAction))
    texts = {c.dest: c.help for c in sub._choices_actions}
    group = {v: title for title, verbs in HELP_GROUPS for v in verbs}
    order = [v for _, vs in HELP_GROUPS for v in vs]
    verbs = []
    for name, p in sorted(sub.choices.items(), key=lambda kv: order.index(kv[0]) if kv[0] in order else len(order)):
        doc = _command(name, texts.get(name), p)
        verbs.append({"group": group.get(name, "Other"), **doc})
    globals_ = [_option(a) for a in top._actions
                if not isinstance(a, argparse._SubParsersAction) and a.dest != "help" and a.help is not argparse.SUPPRESS]
    from tempergraph.constants import ENGINE_VERSION

    return {"schema_version": 1, "engine_version": ENGINE_VERSION, "program": "tempergraph",
            "description": top.description, "groups": [title for title, _ in HELP_GROUPS],
            "options": globals_, "verbs": verbs}


def cmd_stop(env: Env, a: argparse.Namespace) -> int:
    from tempergraph.durability.control import NotLive, request_stop

    spec, tid = _one(env, a.selector)
    try:  # a lost runner is answered as "not running" and handed over by nothing here (LRH-B1)
        mode = request_stop(_root(env), spec.name, tid.split("/", 1)[1], "now" if a.now else "drain",
                            caller=_stop_caller(env, a))
    except NotLive as exc:
        raise UsageError(str(exc)) from exc
    _emit(env, {"schema_version": 1, "thread_id": tid, "mode": mode})
    return 0


def cmd_carry(env: Env, a: argparse.Namespace) -> int:
    """CAR-B5: `carry push|pull|status|drop <workflow> <thread>`."""
    from tempergraph import identity
    from tempergraph.durability import carry
    from tempergraph.durability.lock import is_held
    from tempergraph.package.loader import full_version
    from tempergraph.store.layout import lock_path

    spec = _spec(env, a.workflow)
    root = _root(env)
    _needs_git(env, "carry")
    repo = root.parent
    task = a.thread.split("/", 1)[1] if a.thread.startswith(f"{spec.name}/") else a.thread
    machine = identity.machine_id()
    try:
        if a.action == "status":
            doc: dict[str, Any] = carry.status(root, repo, spec.name, task, remote=a.remote)
        elif is_held(lock_path(root, spec.name, task)):
            raise UsageError(f"{spec.name}/{task} is running in another process")
        elif a.action == "push":
            if not (run_dir_of(root, spec.name, task) / "run.jsonl").exists():
                raise UsageError(f"{spec.name}/{task}: no such thread")
            got = carry.push(root, repo, spec.name, task, remote=a.remote, workflow_version=full_version(spec),
                             machine=machine, force=a.force)
            doc = {"branch": got.branch, "remote": got.remote, "seq": got.seq, "commit": got.commit}
        elif a.action == "pull":
            caller = _stop_caller(env, a) if a.force else {}
            doc = carry.pull(root, repo, spec.name, task, remote=a.remote, current_version=full_version(spec),
                             machine=machine, force=a.force, caller=caller)
        else:
            doc = carry.drop(root, repo, spec.name, task, remote=a.remote)
    except carry.CarryRefused as exc:
        raise UsageError(f"{exc.code}: {exc}") from exc
    except carry.CarryFailed as exc:
        env.err.write(f"tempergraph: the remote could not be reached or refused: {exc}\n")
        return int(ExitCode.BUDGET_OR_INFRA)
    doc = {"schema_version": 1, "action": a.action, "thread_id": f"{spec.name}/{task}", **doc}
    if a.json:
        _emit(env, doc)
    else:
        env.out.write("".join(f"{k}: {v}\n" for k, v in doc.items() if k != "schema_version" and v is not None))
    return 0


def run_dir_of(root: Path, workflow: str, task_id: str) -> Path:
    from tempergraph.store.layout import run_dir

    return run_dir(root, workflow, task_id)


def _stop_caller(env: Env, a: argparse.Namespace) -> dict[str, Any]:
    from tempergraph.provenance import decide, window_start
    from tempergraph.store.layout import home_path

    return decide(env.caller(a), relayed=bool(getattr(a, "relayed", False)), words=("stop",),
                  since=window_start(), home=home_path())  # PRV-B27


def cmd_worktree(env: Env, a: argparse.Namespace) -> int:
    from tempergraph.workspace import list_worktrees, prune_apply, prune_plan, worktree_path

    if a.action == "list":
        _emit(env, {"schema_version": 1, "worktrees": list_worktrees(env.cwd, all=bool(a.all))})
        return 0
    if a.action == "prune":  # WTR-B27, WTR-B16: without --apply it only lists; with it, clean ones go, no branch
        rows = prune_plan(env.cwd, thread=a.thread, finished=bool(a.finished), older_than=a.older_than)
        if not a.apply:
            _emit(env, {"schema_version": 1, "removable": rows})
            return 0
        caller = env.caller(a)  # PRV: the call that changed the repository's worktrees records who made it
        _emit(env, {"schema_version": 1, "removed": prune_apply(env.cwd, rows), "caller": caller})
        return 0
    if a.action == "path":
        p = worktree_path(env.cwd, a.thread)
        if p is None:
            raise UsageError(f"no run worktree for {a.thread}")
        env.out.write(f"{p}\n")
        return 0
    raise UsageError("worktree needs list, path or prune")


def cmd_config(env: Env, a: argparse.Namespace) -> int:
    """RST-B31: read-only, model-free; `show` calls the same resolver a start or resume does (RST-B9)."""
    import fnmatch

    from tempergraph import settings as rst
    from tempergraph.store.layout import home_path

    root = _root_or_none(env)
    if a.action == "paths":
        pp, up = rst.config_paths(root, home_path())
        _emit(env, {"schema_version": 1, "files": [{"layer": "project", "path": str(pp) if pp else None,
                                                    "exists": bool(pp and pp.exists())},
                                                   {"layer": "user", "path": str(up), "exists": up.exists()}]})
        return 0
    if a.action == "validate":
        return _config_validate(env, a, root)
    if a.action != "show":
        raise UsageError("config needs show, validate or paths")
    from tempergraph.run.runner import SettingsRefused, settle_resume, settle_start

    spec = _spec(env, a.workflow)
    settings = _settings(env, a, mutating=False)
    findings: list[Any] = []
    command_limits: list[dict[str, Any]] = []  # CLRD-B10: none when the settings were refused
    try:
        if a.thread:
            from tempergraph.durability.checkpoint import thread_values

            if root is None:
                raise UsageError("--thread needs a git repository")
            task = a.thread.split("/", 1)[1] if "/" in a.thread else a.thread
            from tempergraph.durability import engine_file

            values = thread_values(engine_file.checkpoint_of(root, spec.name, task), spec,
                                   thread_id(spec.name, task))
            if not values:
                raise UsageError(f"no thread {thread_id(spec.name, task)}")
            settled = settle_resume(spec, settings, root, values)
        else:
            settled = settle_start(spec, settings, root)
        rows = rst.rows_json(settled.resolved)
        digest = settled.resolved.digest
        command_limits = _command_limits(env, settled)
    except SettingsRefused as exc:
        findings, rows, digest = exc.findings, [], None
    # ICAP-B18, LLIM-B2: no row for a cap key means no cap, said as the word and never a number
    no_cap = [] if findings else [k for k in ("loop_issue_cap", *rst.LOOP_LIMIT_KEYS)
                                  if not any(r["key"] == f"run.{k}" for r in rows)
                                  and (not a.key or fnmatch.fnmatch(f"run.{k}", a.key))]
    if a.key:
        rows = [r for r in rows if fnmatch.fnmatch(r["key"], a.key)]
    _emit(env, {"schema_version": 1, "workflow": spec.name, "settings_digest": digest, "rows": rows,
                "command_limits": command_limits,
                **dict.fromkeys(no_cap, "none"),
                "findings": [{"code": f.code, "message": f.message} for f in findings]})
    return int(ExitCode.USAGE) if findings else 0


def _config_validate(env: Env, a: argparse.Namespace, root: Path | None) -> int:
    from tempergraph import settings as rst
    from tempergraph.store.layout import home_path

    if a.file:
        p = (env.cwd / a.file).resolve()
        files = rst.ConfigFiles()
        try:
            doc = json.loads(p.read_text(encoding="utf-8"))
            files = dataclasses.replace(files, user=doc if isinstance(doc, dict) and doc.get("schema_version") == 1
                                        else None, user_path=p)
            errs = [] if files.user is not None else [{"code": "config_file", "message": f"{p}: not schema 1"}]
        except (OSError, ValueError) as exc:
            errs = [{"code": "config_file", "message": f"{p}: {exc}"}]
    else:
        files = rst.load_files(root, home_path())
        errs = [{"code": f.code, "message": f.message} for f in files.errors]
    named = {str(e.get("workflow")) for doc in (files.project, files.user) if doc
             for e in (doc.get("overrides") or []) if isinstance(e, dict)}
    for name, spec in env.catalog.specs.items():  # defaults reach every workflow, so every one is checked
        _, found = rst.options_snapshot(spec, {}, (), dataclasses.replace(files, errors=()))
        errs += [{"code": f.code, "workflow": name, "message": f.message} for f in found]
    for wf in sorted(named - set(env.catalog.specs) - {"*"}):
        errs.append({"code": "unknown_workflow", "workflow": wf, "message": f"no registered workflow {wf!r}"})
    _emit(env, {"schema_version": 1, "ok": not errs, "findings": errs})
    return int(ExitCode.USAGE) if errs else 0


def cmd_outcome(env: Env, a: argparse.Namespace) -> int:
    from tempergraph.cli.outcome import cmd_outcome as run_outcome

    return run_outcome(env, a)


COMMANDS: dict[str, Callable[[Env, argparse.Namespace], int]] = {
    "run": cmd_run, "resume": cmd_resume, "status": cmd_status, "aggregate": aggregate_cli.cmd_aggregate, "list": cmd_list, "validate": cmd_validate,
    "executors": cmd_executors, "events": cmd_events, "facts": cmd_facts, "why": cmd_why,"self-check": cmd_self_check, "hooks": cmd_hooks, "graph": cmd_graph, "wait": cmd_wait,
    "stop": cmd_stop, "handover": cmd_handover, "carry": cmd_carry, "worktree": cmd_worktree, "config": cmd_config, "rerun": cmd_rerun, "outcome": cmd_outcome,
    "help": cmd_help,
    **observe_cli.COMMANDS,
    **schedule_cli.COMMANDS,
    "workflows": workflows_cli.cmd_workflows,
    "audit": audit_cli.cmd_audit,
    "blueprint": author_cli.cmd_blueprint,
    "literals": author_cli.cmd_literals,
    "scaffold": author_cli.cmd_scaffold,
    "author": author_cli.cmd_author,
    "install": install_cli.cmd_install,
    "update": install_cli.cmd_update,
    "upgrade": upgrade_cli.cmd_upgrade,
    "upgrade-check": upgrade_cli.cmd_upgrade,
    "evals": lambda env, a: _improve().cmd_evals(env, a),
    "labels": lambda env, a: _improve().cmd_labels(env, a),
    "improve": lambda env, a: _improve().cmd_improve(env, a),
    "promote-check": lambda env, a: _improve().cmd_promote_check(env, a),
}


def _improve() -> Any:
    from tempergraph.cli import improve

    return improve


def main(argv: Sequence[str] | None = None, *, catalog: Catalog | None = None, registry: Registry | None = None,
         cwd: Path | None = None, out: IO[str] | None = None, err: IO[str] | None = None,
         run_settings: Callable[..., Any] | None = None, signals: tuple[Mapping[str, str], bool] | None = None,
         hand_over: Callable[[Path, list[str]], int] | None = None,
         caller_block: dict[str, Any] | None = None, starter: Callable[..., bool] | None = None) -> int:
    out, err = out or sys.stdout, err or sys.stderr
    root_before = os.environ.get(ROOT_VAR)
    try:
        given = tuple(argv if argv is not None else sys.argv[1:])
        a = _parse(list(given))
        if caller_block is not None:  # the detached process gives the ticket's caller block (`Env.caller` returns it as is)
            from tempergraph.cli.detached import caller_refusal

            refused = caller_refusal(a, caller_block, signals[0] if signals else os.environ)
            if refused:  # DTR-B11, SEC-B6: a block this process's own signals contradict is no command's block
                raise UsageError(refused)
            a.caller_block = caller_block
        if a.state_root:  # read by `state_root_path` outside git; inside a repository it changes nothing
            declared = Path(a.state_root).expanduser()
            os.environ[ROOT_VAR] = str((declared if declared.is_absolute() else (cwd or Path.cwd()) / declared).resolve())
        if not a.verb:
            raise UsageError("a verb is needed; `tempergraph --help` lists them")
        if a.verb not in COMMANDS:
            raise UsageError(f"{a.verb}: not in this release")
        light = (a.verb in ("help", "aggregate")
                 or (a.verb == "supervision" and getattr(a, "action", None) in ("hook", "log", "close")))
        env = Env(catalog=catalog if catalog is not None else Catalog() if light else from_registry(),
                  registry=registry if registry is not None else default_registry(),
                  cwd=(cwd or Path.cwd()).resolve(), out=out, err=err, run_settings=run_settings,
                  signals=signals, argv=given, hand_over=hand_over, starter=starter)
        return COMMANDS[a.verb](env, a)
    except UsageError as exc:
        err.write(f"tempergraph: {exc}\n")
        return int(ExitCode.USAGE)
    except PackageNotLoaded as exc:
        err.write(f"tempergraph: {exc}\n")
        return int(ExitCode.INTERNAL)
    except SystemExit as exc:  # --help
        return int(exc.code or 0) if isinstance(exc.code, int) else 0
    except Exception as exc:  # noqa: BLE001 - CLI-B17, CLI-B18, CLI-B19: exit 1 after an engine-error record
        _engine_error(exc)
        err.write(f"tempergraph: internal error ({type(exc).__name__})\n")
        return int(ExitCode.INTERNAL)
    finally:  # `--state-root` holds for this call only
        if root_before is None:
            os.environ.pop(ROOT_VAR, None)
        else:
            os.environ[ROOT_VAR] = root_before


def _engine_error(exc: BaseException) -> None:
    """The engine-error record in the engine code log (LOS-B13); best effort (OVR-B4)."""
    try:
        logging.getLogger("tempergraph").error("engine_error", exc_info=exc)
    except Exception:  # noqa: BLE001
        traceback.print_exception(exc, file=sys.stderr)


def entry() -> None:
    raise SystemExit(main())
