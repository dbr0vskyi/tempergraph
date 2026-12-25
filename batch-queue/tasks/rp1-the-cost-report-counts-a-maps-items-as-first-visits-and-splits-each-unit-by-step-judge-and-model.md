The cost report counts the items of a map as first visits and not as repeats, and splits each unit's cost by step, judge and model, so that a rise in cost can be read from the report and not only from the files (found on 2026-12-25; issues: none filed)

Ready (2026-12-25), small, one run, target 15 USD. ENGINE (generic), `plugins/tempergraph`: no workflow, unit or criterion of a package is named in source or tests; fixtures are made by the tests.

Start note (operator, 2026-12-25; written by an agent, no decision of the owner is quoted). `tempergraph report --by unit` is the native way to see where money goes. It says of a mapped unit that 187 of 224 USD were repeats with the cause `retry`: they are the items after the first. It cannot show that a unit became dearer because the model behind an alias changed, which was the main cause of a doubled figure. No stop is expected.

Known to bear on it, read before the plan: the specs that own `report` (`observe` reports, `rework` or repeat causes, `central-run-stats`), `observe/report*.py`, the `agent_run` record (`usage.by_model`, `session_kind`, `item`, `attempt`, `visit`), `map-unit.spec.md`.

## Acceptance criteria

1. The first attempt of each item of a map in a visit is a first visit of the unit; a repeat is a further attempt of the same item, a re-entry of the unit or a session that repeats another (a re-read, a re-ask), each under its true cause; the causes `retry`, `retry: judge` and `retry: check` are told apart by a rule the spec states and are complete.
2. For each unit the report gives, in text and `--json`: threads, items, cost per thread and per item, step and judge apart, and per model where a unit was served by more than one in the window, with the dates between which each served.
3. A comparison: the report can set a window beside the one before it and shows per unit what changed: cost per thread, items per thread, cost per item, tool calls per session, model.
4. The report says which of its two cost figures (reported, estimated) is the one a total uses, and why they differ.
5. Old records without a field read as `not recorded` and never as zero; existing fields of `--json` stay.
6. Tests, generic and model-free, each failing at the base: a map of three items with one retried by its judge; two models in one window; a window beside another; an old record. No test starts a live model session or pins a fixed change note id.
7. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with the spec's own prefix; each spec stays within 30,720 bytes and 400 lines.

The fails-on-the-base proof is made at the landing review.

Version and notes: one note in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json`, next free id at the run's base, for a user: the cost report shows what each step, judge and model cost and what changed since the last window; `line` within 25 words and 200 characters.

Verify: the repository's declared commands for the engine (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

Must not run beside: a run that edits `observe/report*.py`.
