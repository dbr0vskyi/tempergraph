# Review: g4b

## Findings

1. `plugins/tempergraph/engine/src/tempergraph/run/checks.py:459` not blocking: a run alone that is reused by a later check (`dataclasses.replace(r, reused=True)`) keeps the `gate_limit_s` and `limit_read_from_s` that `command_run_from` restored from its stored document, so `longer_limits` (CLRD-B7) also lists a command that this check did not give any seconds; CLRD-B7 says "a check that gave a command more seconds", and no test pins which of the two readings holds
2. `plugins/tempergraph/engine/src/tempergraph/run/recorded.py:94` not blocking: `_read_unit_rows` and `_parse_units` repeat `_read_rows` and `_parse` (lines 22 to 49) with a second cache; one parser that returns the unit with the run would keep the two readings from drifting apart
