"""Which steps preflight admits on the `antigravity` executor, and why it refuses the rest (EAD-B1 to EAD-B5).

Pure functions: no process, no environment. A refusal is one closed word and one constant line of what to do.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass

from tempergraph.executors import antigravity_models as models

READING = frozenset({"read", "search", "list", "web_fetch", "web_search"})
WRITING = frozenset({"edit", "write", "shell"})

NOT_READ_ONLY = "not_read_only"
CAPABILITY_UNMAPPED = "capability_unmapped"
CONFINEMENT_UNAVAILABLE = "confinement_unavailable"
RESTRICTS_JUDGE_TOOLS = "restricts_judge_tools"
MISSING = "missing"
SIGNED_OUT = "signed_out"

WHAT_TO_DO: Mapping[str, str] = {
    NOT_READ_ONLY: "remove edit, write and shell from the step's tools, or set the unit's executor back to claude",
    CAPABILITY_UNMAPPED: "remove the subagent, skill and MCP tools from the step, or set the unit's executor back "
                         "to claude",
    CONFINEMENT_UNAVAILABLE: "drop the enforcement or confinement setting for this run, or set the unit's executor "
                             "back to claude",
    RESTRICTS_JUDGE_TOOLS: "put the judge, reader and re-read on claude, which holds a judge to read-only tools",
    MISSING: "install the agy tool and put it on PATH, or remove the executor setting for the unit",
    SIGNED_OUT: "sign in to agy yourself, then run `agy models` to see that it lists models",
    models.MODEL_UNLISTED: "bind the alias to a model that `agy models` lists, in your own settings",
    models.EFFORT_UNLISTED: "set an effort that `agy models` lists for the bound model, or set none",
    models.MODEL_FAMILY: "bind the alias to a gemini model in your own settings",
}


@dataclass(frozen=True)
class Refusal:
    word: str
    detail: str

    @property
    def line(self) -> str:
        return WHAT_TO_DO[self.word]


@dataclass(frozen=True)
class Admission:
    """What preflight reads for one unit: the refusal, if any, and the weaker line of an admitted unit (EAD-B6)."""

    refusal: Refusal | None = None
    weaker: str | None = None


def probe_refusal(reason: str) -> Refusal | None:
    """The refusal of a probe that did not pass, when its reason is one of the closed words."""
    return Refusal(reason, f"the agy tool is {reason.replace('_', ' ')}") if reason in (MISSING, SIGNED_OUT) else None


def admit(*, capabilities: Iterable[str], requires_confinement: bool, aliases: Iterable[str],
          effort: str | None, listing: Collection[str], bindings: Mapping[str, str]) -> Refusal | None:
    """The first refusal for a step's declared capabilities, its confinement requirement and the models it binds."""
    caps = tuple(dict.fromkeys(capabilities))
    unmapped = [c for c in caps if c == "subagent" or c.startswith(("mcp:", "skill:"))]
    if unmapped:
        return Refusal(CAPABILITY_UNMAPPED, f"capability {', '.join(unmapped)} has no tool on agy")
    writing = [c for c in caps if c in WRITING]
    if writing:
        return Refusal(NOT_READ_ONLY, f"capability {', '.join(writing)} is not read-only")
    if requires_confinement:
        return Refusal(CONFINEMENT_UNAVAILABLE, "agy gives no workspace boundary")
    for alias in aliases:
        asked = bindings.get(alias) or models.default_binding(alias)
        if asked is None:
            continue
        bad = models.check_model(asked, listing) or (models.check_effort(asked, effort, listing) if effort else None)
        if bad is not None:
            return Refusal(bad.code, f"alias {alias}: {bad.reason}")
    return None
