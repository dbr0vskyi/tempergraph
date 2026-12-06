# Review: g4a

## Findings

1. `docs/tasks/g4a.triage.md.tmp:1` not blocking: a stray scratch file holding the single line `x` is part of the change. It sits next to the real triage note `g4a.triage.md`, and its `.tmp` ending is not one of the endings in `documents.rule.md`. It should be removed.
2. `plugins/tempergraph/docs/specs/run-outcome.spec.md:77` not blocking: OUT-B8 lists every field the engine reads from `outcome.json`, and the change does not edit it. `parse_outcome` now reads the optional `check_timeout_s` (`run/outcome.py:86`), and CLIM-B3 and CLIM-B4 cite OUT-B8 for it. The spec text no longer matches what the code reads.
3. `plugins/tempergraph/docs/specs/run-settings-and-overrides.spec.md:47` not blocking: the sentence listing the unit keys in the catalog does not name `check_timeout_s`, which the change adds to `CATALOG` (`settings.py:240`). The key's behaviour is stated only in the new `check-time-limit.spec.md`, so a reader of RST finds the catalog list incomplete.
