"""Model binding of the `antigravity` executor (EAM-B1 to EAM-B6).

Pure functions: no process, no environment. The listing is the text of the tool's model listing, one name per line.
"""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass
from typing import Any

FAMILY = "gemini"
EFFORT_SUFFIXES = ("low", "medium", "high", "xhigh")
MODEL_UNLISTED = "model_unlisted"
EFFORT_UNLISTED = "effort_unlisted"
MODEL_FAMILY = "model_family"
FAMILY_MISMATCH = "family_mismatch"

_DEFAULTS = {
    "small": "gemini-helium-low",
    "medium": "gemini-4-neon-medium",
    "large": "gemini-4-carbon-high",
}


@dataclass(frozen=True)
class ModelRefusal:
    code: str
    reason: str


def parse_listing(text: str) -> tuple[str, ...]:
    """The names of a listing: the first word of each line that is not blank and not a `#` comment."""
    names = (line.split()[0] for line in text.splitlines() if line.strip() and not line.lstrip().startswith("#"))
    return tuple(dict.fromkeys(names))


def default_binding(alias: str) -> str | None:
    """The Gemini name a size alias binds by default; `inherit` binds none."""
    return _DEFAULTS.get(alias)


def family_of(name: str) -> str:
    first = name.split("-", 1)[0]
    if first in (FAMILY, "claude"):
        return first
    return "unknown"


def check_model(name: str, listing: Collection[str]) -> ModelRefusal | None:
    family = family_of(name)
    if family != FAMILY:
        return ModelRefusal(MODEL_FAMILY, f"model {name} is of the family {family}; bind a {FAMILY} model")
    if name not in listing:
        return ModelRefusal(MODEL_UNLISTED, f"model {name} is not in the tool's listing")
    return None


def with_effort(name: str, effort: str | None) -> str:
    """The name passed to the tool: the bound name with its effort suffix replaced by the effort word."""
    if effort is None:
        return name
    stem, _, tail = name.rpartition("-")
    if stem and tail in EFFORT_SUFFIXES:
        name = stem
    return f"{name}-{effort}"


def check_effort(name: str, effort: str | None, listing: Collection[str]) -> ModelRefusal | None:
    passed = with_effort(name, effort)
    if passed in listing:
        return None
    return ModelRefusal(EFFORT_UNLISTED, f"model {name} has no listed name for the effort {effort}")


def family_mismatch(asked: str, ran: str | None) -> dict[str, str] | None:
    if not ran:
        return None
    a, r = family_of(asked), family_of(ran)
    return None if a == r else {"asked": a, "ran": r}


def model_record(asked: str, ran: str | None) -> dict[str, Any]:
    record: dict[str, Any] = {"model": asked}
    if ran:
        record["ran_model"] = ran
    mismatch = family_mismatch(asked, ran)
    if mismatch is not None:
        record[FAMILY_MISMATCH] = mismatch
    return record
