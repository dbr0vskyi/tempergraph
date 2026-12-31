"""What the engine would give `agy` 1.6.0 for a step and a read-only session (AGC-B1 to AGC-B18).

One pure function of the session facts: it starts no process and reads nothing outside its arguments. Every flag,
settings key and rule spelling below was observed to take effect (fixtures `agy/README.md`); what was not observed is
listed in `unenforced`, never claimed.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable
from dataclasses import dataclass

from tempergraph.executors.capabilities import ANTIGRAVITY, ANTIGRAVITY_NEVER_GRANTED

FORMAT_FLAGS = ("--input-format", "stream-json", "--output-format", "stream-json")
SETTINGS_KEY = "permissions"
DENY_KEY = "deny"
DENY_WRITE = "write_file(*)"
DENY_EDIT = "edit_file(*)"
DENY_COMMAND = "command(*)"
# `command(*)` is in a read-only session because a write-only deny does not stop a write made through a shell command.
READ_ONLY_DENY = (DENY_WRITE, DENY_EDIT, DENY_COMMAND)
NO_SPELLING = ("read", "search", "list", "web_fetch", "web_search")
NO_OTHER_DENIED = "no other tool is denied: no rule spelling that denies another tool was observed"
LINE_SHAPE = '{"event":"user","message":{"content":"<text>"}}'
REFUSAL_CODE = "confinement_unavailable"
REFUSAL_REASON = "no workspace boundary observed in agy 1.6.0"
READS_OUTSIDE = "reads outside the workspace are not prevented"
WRITES_OUTSIDE = "writes outside the workspace are not prevented"

_SLUG = re.compile(r"[A-Za-z0-9._:/][A-Za-z0-9._:/-]*")


@dataclass(frozen=True)
class CommandSpec:
    arguments: tuple[str, ...]
    working_directory: str
    settings: dict[str, dict[str, list[str]]]
    line_shape: str
    unenforced: tuple[str, ...]
    unmapped: tuple[str, ...]


@dataclass(frozen=True)
class CommandRefusal:
    code: str
    reason: str


def is_refusal(result: CommandSpec | CommandRefusal) -> bool:
    return isinstance(result, CommandRefusal)


def _first(items: Iterable[str]) -> tuple[str, ...]:
    return tuple(dict.fromkeys(items))


def antigravity_command(
    *,
    capabilities: Iterable[str],
    shell_prefixes: Iterable[str] = (),
    in_worktree: bool,
    read_only: bool,
    requires_confinement: bool,
    workspace: str,
    model: str | None,
    effort: str | None,
    print_timeout: int,
) -> CommandSpec | CommandRefusal:
    if model is not None and not _SLUG.fullmatch(model):
        raise ValueError("model name is not a plain name")
    if isinstance(print_timeout, bool) or not isinstance(print_timeout, int) or print_timeout <= 0:
        raise ValueError("print timeout must be a positive integer")

    caps = _first(capabilities)
    prefixes = _first(shell_prefixes)
    unmapped = tuple(c for c in caps if c.startswith(("mcp:", "skill:")))
    declared = set(caps)

    unenforced: list[str] = []
    if read_only:
        deny = list(READ_ONLY_DENY)
        writes_open = False
    else:
        deny = []
        may_write = in_worktree and bool(declared & {"edit", "write"})
        if not may_write:
            deny += [DENY_WRITE, DENY_EDIT]
        elif "write" not in declared or "edit" not in declared:
            other = "write" if "write" not in declared else "edit"
            unenforced.append(f"{other}: not enforced, a deny of one write spelling refuses the other as well")
        if "shell" not in declared:
            deny.append(DENY_COMMAND)
        else:
            for p in prefixes:
                unenforced.append(f"shell prefix {p}: commands are not narrowed to it")
            if not prefixes:
                unenforced.append("shell: commands are not narrowed")
            unenforced.append("shell: the session is wider than declared")
        writes_open = DENY_WRITE not in deny or DENY_COMMAND not in deny

    no_writing = not (declared & {"edit", "write", "shell"})
    if requires_confinement and (read_only or writes_open or no_writing):
        return CommandRefusal(REFUSAL_CODE, REFUSAL_REASON)

    unenforced += [f"{c}: no observed rule spelling" for c in NO_SPELLING if c not in declared]
    unenforced += [f"{name}: not denied, {reason}" for name, reason in ANTIGRAVITY_NEVER_GRANTED.items()]
    unenforced.append(NO_OTHER_DENIED)
    unenforced.append(READS_OUTSIDE)
    if writes_open:
        unenforced.append(WRITES_OUTSIDE)

    settings = {SETTINGS_KEY: {DENY_KEY: deny}}
    args = [*FORMAT_FLAGS, "--print-timeout", f"{print_timeout}s",
            "--settings", json.dumps(settings, separators=(",", ":"))]
    if model is not None:
        args += ["--model", model]
    if effort is not None and effort in ANTIGRAVITY.efforts:
        args += ["--effort", effort]
    return CommandSpec(tuple(args), workspace, settings, LINE_SHAPE, tuple(unenforced), unmapped)
