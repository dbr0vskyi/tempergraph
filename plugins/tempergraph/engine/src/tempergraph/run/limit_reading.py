"""The reading before a run (CLRD-B10): for each gate whose check ran a recorded command, the limit in force, the longest
recorded duration of those commands (CLRD-B2, read per unit by `recorded.recorded_by_unit`) and a notice when that
duration is above `run.self_check_defer_share` of the limit. Read-only: no folder or file is created."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from tempergraph.contracts import WorkflowSpec
from tempergraph.run import recorded


def command_limits(runs_root: Path | None, spec: WorkflowSpec, defer_share: float) -> list[dict[str, Any]]:
    """One `{unit, limit_s, longest_recorded_s, notice}` for each unit of `spec` whose gate has a check and whose
    check ran a recorded command, in the spec's unit order. `notice` names the unit when the longest recorded duration
    is above `defer_share` times the limit, and is None otherwise."""
    longest = recorded.recorded_by_unit(runs_root)
    out: list[dict[str, Any]] = []
    for name, unit in spec.units.items():
        gate = unit.gate
        if gate.check is None or name not in longest:
            continue
        seconds = longest[name]
        limit = gate.check_timeout_s
        notice = None
        if seconds > defer_share * limit:
            notice = (f"{name}: its longest recorded command ran {seconds:g} s against a limit of {limit} s, above "
                      f"{defer_share:g} of the limit (run.self_check_defer_share); a preview leaves it to the gate")
        out.append({"unit": name, "limit_s": limit, "longest_recorded_s": seconds, "notice": notice})
    return out
