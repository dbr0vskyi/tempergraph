"""The one renderer for every step prompt on every executor (PRM-B1, PRM-B6).

``executor`` selects only the tool names written in the tools block; nothing else differs (PRM-AC2).
The step is shown its criteria texts as the target and never asked to grade itself (PRM-B2). Everything
after the template is appended verbatim, never format-processed (PRM-B4).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

from tempergraph.contracts import Capabilities, UnitSpec, ValueKind
from tempergraph.executors.capabilities import tool_names
from tempergraph.render.template import render
from tempergraph.run.checks import show_evidence
from tempergraph.security.scrub import head_tail

PREVIOUS_REPORT_LIMIT = 3000
CHANGED_PATHS_LIMIT = 20


@dataclass(frozen=True, kw_only=True)
class Blocker:
    criterion: str
    place: str = ""
    problem: str = ""
    fix: str = ""


@dataclass(frozen=True, kw_only=True)
class AttemptLimits:
    """The limits this attempt runs under (PRM-B18); a field left None is not set and not mentioned."""

    timeout_s: int | None = None
    idle_s: int | None = None
    turn_cap: int | None = None
    cost_cap_usd: float | None = None
    command_limit_s: int | None = None  # the gate's command limit, for a step that runs the check preview


@dataclass(frozen=True, kw_only=True)
class AttemptContext:
    template: str
    fields: Mapping[str, str | None]
    attempt: int = 1
    retry: bool = False
    blockers: tuple[Blocker, ...] = ()
    check_evidence: str = ""
    check_evidence_omitted: int = 0  # CEV-B5: the characters the stored cut of `check_evidence` left out
    previous_report: str = ""
    changed_paths: tuple[str, ...] = ()
    paths_only: bool = False  # after a timeout, infra failure or cut-off (PRM-B6)
    notes: tuple[str, ...] = ()  # unmet warnings of the last pass
    visit_reason: str = ""
    visit_from: str = ""
    feedback: str = ""
    rulings: tuple[str, ...] = ()
    upstream_targets: tuple[str, ...] = ()
    grants: tuple[str, ...] = ()  # capabilities granted for this run (RST-B28, RST-B29, RST-B30)
    lessons: str = ""  # the rendered lessons block (LSN-B8, LSN-B2); the step only, never a judge
    self_check: str = ""  # the check preview's command for this attempt (CHK-B17)
    limits: AttemptLimits | None = None  # the attempt's resolved limits (PRM-B18)


@dataclass
class RenderedPrompt:
    text: str
    missing_fields: list[str]
    sections: list[str] = field(default_factory=list)


def render_step(unit: str, spec: UnitSpec, ctx: AttemptContext, caps: Capabilities) -> RenderedPrompt:
    step = spec.step
    assert step is not None
    body, missing = render(ctx.template, ctx.fields)
    parts = [body.rstrip()]
    sections = ["template"]

    def add(name: str, text: str) -> None:
        parts.append(text)
        sections.append(name)

    commands = [*step.commands, *([ctx.self_check] if ctx.self_check else [])]
    if commands:
        add("commands", "## Commands you may run\n" + "\n".join(f"- `{c}`" for c in commands))
    if ctx.self_check:  # PRM-B6: a fixed section, only when the step declares `self_check`
        add("self_check", "## Check your work before you end\n"
                          f"Run `{ctx.self_check}` to see what the gate's check would find in the workspace as it "
                          "is now. It changes nothing and can be run a few times in this attempt. The gate's own "
                          "check still runs after you end. A command the preview reports as left to the gate is "
                          "run by the gate after the session: do not wait for it and do not call the preview "
                          "again for it. Its failure comes back after the session as the gate's finding.")
    tools = list(dict.fromkeys(tuple(step.tools) + ctx.grants))
    if tools:
        add("tools", _tools_block(tools, caps, preview=bool(ctx.self_check)))
    if (limits := _limits_block(ctx.limits, preview=bool(ctx.self_check))):  # PRM-B18
        add("limits", limits)
    if ctx.lessons:
        add("lessons", ctx.lessons)
    if step.produces:
        add("artifacts", _artifact_block(step.produces))
    if spec.gate.criteria:
        lines = [f"{i}. {c.text}" for i, c in enumerate(spec.gate.criteria, 1)]
        add("criteria", "## How this output will be judged\nAn independent reviewer will check:\n" + "\n".join(lines))
    blocked = ("## If you are blocked\nIf only a person can unblock this work, end with one line:\n"
               "`BLOCKED: <what a person must decide or provide>`")
    if ctx.upstream_targets:
        names = ", ".join(f"`{t}`" for t in ctx.upstream_targets)
        blocked += (f"\nIf an earlier unit's output ({names}) has a defect you cannot work around, end with one line:\n"
                    "`UPSTREAM <unit>: <defect>`")
    add("blocked", blocked)
    if ctx.notes:
        add("notes", "## Notes from the previous review\n" + "\n".join(f"- {n}" for n in ctx.notes))
    if ctx.visit_reason:
        who = f" (sent back by `{ctx.visit_from}`)" if ctx.visit_from else ""
        add("visit_reason", f"## Why this unit runs again{who}\nEvery point of this reason must be addressed:\n"
                            f"{ctx.visit_reason}")
    if ctx.retry:
        add("retry", _retry_block(ctx))
    if ctx.feedback:
        add("feedback", "## Feedback from a person\n" + ctx.feedback)
    if ctx.rulings:
        add("rulings", "## Rulings from a person (apply on every attempt)\n" + "\n".join(f"- {r}" for r in ctx.rulings))
    return RenderedPrompt(text="\n\n".join(parts) + "\n", missing_fields=missing, sections=sections)


def _limits_block(limits: AttemptLimits | None, *, preview: bool) -> str:
    if limits is None:
        return ""
    lines: list[str] = []
    if limits.timeout_s is not None:
        lines.append(f"- This session ends after {limits.timeout_s} seconds of wall-clock time.")
    if limits.idle_s is not None:
        lines.append(f"- It also ends after {limits.idle_s} seconds with no output.")
    if limits.turn_cap is not None:
        lines.append(f"- It is capped at {limits.turn_cap} turns.")
    if limits.cost_cap_usd is not None:
        lines.append(f"- It is capped at {limits.cost_cap_usd:g} USD of model spend.")
    if preview and limits.command_limit_s is not None:
        lines.append(f"- The gate gives its check commands {limits.command_limit_s} seconds in all; a command that "
                     "reaches it is ended and left to the gate.")
    if not lines:
        return ""
    return ("## Limits of this attempt\nThese limits are backstops that are already enforced; nothing here lowers "
            "them.\n" + "\n".join(lines))


def _tools_block(tools: list[str], caps: Capabilities, preview: bool = False) -> str:
    names: list[str] = []
    for t in tools:
        names.extend(tool_names(caps, t))
    lines = ["## Tools for this step", "Tools: " + ", ".join(f"`{n}`" for n in dict.fromkeys(names)) + ".",
             "Stay in the working directory."]
    file_tools = {"read", "search", "list", "edit", "write"} & set(tools)
    if "shell" in tools:
        if file_tools:
            lines.append("Prefer the file tools over the shell when both can do the job.")
        lines.append("Run git without a leading change of directory.")
        lines.append("Run only the listed commands.")
    elif preview:  # CHK-B17: the preview is granted as one exact command; say so, or a model believes the line
        shell = (tool_names(caps, "shell") or ["shell"])[0]  # below and never runs it (live check L-29)
        lines.append(f"There is no shell in this step except for the check preview: run that one command with the "
                     f"`{shell}` tool, exactly as written above.")
    else:
        lines.append("There is no shell in this step.")
    return "\n".join(lines)


def _artifact_block(produces: Mapping[str, object]) -> str:
    lines = ["## What to end with", "End your answer with one line per output:"]
    for key, kind in produces.items():
        if isinstance(kind, ValueKind):
            desc = "one line"
            if kind.choices:
                desc += " (one of: " + ", ".join(kind.choices) + ")"
            elif kind.overflow != "keep":  # VAL-B10: the size is said where the value is asked for, before a refusal
                desc += f" of at most {kind.max_chars} characters"
            lines.append(f"`ARTIFACT {key}: <{desc}>`")
        else:
            lines.append(f"`ARTIFACT {key}: <{kind}>`")
    return "\n".join(lines)


def _retry_block(ctx: AttemptContext) -> str:
    lines = ["## The previous attempt was not accepted"]
    if not ctx.paths_only:
        for b in ctx.blockers:
            row = f"- {b.criterion}"
            if b.place:
                row += f" — at {b.place}"
            if b.problem:
                row += f": {b.problem}"
            if b.fix:
                row += f" Fix: {b.fix}"
            lines.append(row)
        if ctx.check_evidence:
            lines.append("Check evidence:\n" + show_evidence(ctx.check_evidence, 2000, ctx.check_evidence_omitted))
        if ctx.previous_report:
            lines.append("What the previous attempt reported (a claim, not a fact):\n"
                         + head_tail(ctx.previous_report, PREVIOUS_REPORT_LIMIT))
    else:
        lines.append("The previous attempt ended before it finished.")
    if ctx.changed_paths:
        paths = list(ctx.changed_paths)[:CHANGED_PATHS_LIMIT]
        lines.append("Paths changed since it began:\n" + "\n".join(f"- {p}" for p in paths))
    return "\n".join(lines)
