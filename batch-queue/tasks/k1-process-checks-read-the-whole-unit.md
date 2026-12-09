A check that a session opened the rule files reads every session of the step in the same attempt chain of the unit, and a step's final line `BLOCKED: none` is not a blocker (issues: #481, #492)

Ready (2026-12-09), light. TWO SIDES: need 1 is the PACKAGE `plugins/temperspec-tgraph` (temperspec); need 2 is the ENGINE `plugins/tempergraph` (generic). Each criterion names its side. The package criterion is proven with a package check test; the engine criterion is proven with an engine fixture that names no workflow, no suite and no command of a repository.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies. Known to bear on it: the package's reading specs (SRC-B1, SRC-B5, SRC-B8, SRC-B13, VSR-B1) and the engine's output parser behaviour. No accepted record is rewritten: pointer or superseding record only.

## Measured

- Need 1 (package, #481). `plugins/temperspec-tgraph/workflow/temperspec/checks.py:205`, `_ruleread`, reads the calls of one session: `_record(ctx)` (line 129) returns `ctx.session`, the calls of the attempt's session. A rule file opened by an earlier session of the same step is not seen, so a retry session that fixes another blocker fails the check for not opening it again (`_opened`, line 167). `ts-code-ruleread` is called at line 2640; the same helper serves `ts-set-`, `ts-tri-`, `ts-dis-`, `ts-dsh-`, `ts-plan-` and `ts-exp-ruleread` (lines 745 to 2054). A reader of every session of the step's visit already exists: `_visit_record` (line 141) reads `ctx.visit_session` under the same no-record rule (SRC-B5, SRC-B8, VSR-B1).
- Evidence: threads `temperspec/j1a2` (three failures of `ts-code-ruleread` in one unit, the retry budget spent), `temperspec/j1b` and `temperspec/q7b` each lost an operator answer to it.
- Need 2 (engine, #492). `render/output.py:18`, `_BLOCKED_RE = ^\s*`?BLOCKED:\s*(.*?)`?\s*$`; `parse_output` (line 45) sets `blocked = scrub(text) or "blocked"` for every `BLOCKED:` line, so `BLOCKED: none` is a blocker with the text `none`. Evidence: thread `temperspec/q8`, item `U3` of a reading map (small model tier) ended with `BLOCKED: none` and the run paused on the item.
- Not confirmed from the code: whether `ctx.visit_session` spans the whole attempt chain of the unit or the step's visit only; the run confirms it and states the difference if there is one.

## Acceptance criteria

1. PACKAGE. `_ruleread` accepts a rule file opened with the read tool by any earlier session of the same step in the same attempt chain of the unit, so a retry session that fixes something else does not fail `ts-code-ruleread` (and the other `ruleread` checks that share the helper); a rule file never opened in the chain still fails with the existing message. Proven by a package check test with a first session that opens the rule files and a retry session that does not.
2. PACKAGE. The existing no-record cases are unchanged: with no session record, or a read call with no target, the check says `n_a` as it does today; an attached-by-path rule file still counts. The existing check tests pass unchanged.
3. ENGINE. A final line `BLOCKED: none` (also `none.`, in any case, with or without backticks) is not a blocker: the step is not paused for it and the other final lines are still read. Proven with an engine fixture that names no workflow.
4. ENGINE. The engine records that the line was read as no blocker (a record kind or a key the observer already shows, not prescribed) so a person can see it was dropped; a `BLOCKED:` line with any other text, and an empty `BLOCKED:`, are blockers as today.

No criterion depends on a model call. The generated files stay as the generators write them; for the package side the stamps and the diagram are renewed by the regeneration step or at merge. Version numbers and change-note ids are assigned at merge; the engine on trunk is 0.12.0 and unreleased, so the engine change adds one note, with a short human `line` and a `group`, to `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json`.

Verify: package side `cd plugins/temperspec-tgraph && python -m pytest` on the check test files the run touches or creates; engine side `cd plugins/tempergraph/engine && python -m pytest` on the output-parser test files the run touches or creates and `tests/test_source_rules.py`, then `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked on trunk: `checks.py` (`_record`, `_visit_record`, `_ruleread`, `_opened`), `render/output.py` (`_BLOCKED_RE`, `parse_output`); discovery may choose otherwise and says why.

- Package: read the opened-file test over the calls of every session of the unit's attempt chain (as the judge-read share does for a unit), or accept the rule file when an earlier session of the chain opened it and it has not changed since.
- Engine: a `BLOCKED:` text that is only `none` (case folded, optional full stop) leaves `blocked` unset and adds a note to the parsed output that the step's record carries.

## Out of scope

The prompt change for the reading steps (omit the line when nothing blocks); other checks that read one session only (`ts-code-order` and the like) unless the same helper change covers them, and the request says which; the order of the checks.

Likely files: `plugins/temperspec-tgraph/workflow/temperspec/checks.py`, the package spec of the rule-reading checks, package check tests; `plugins/tempergraph/engine/src/tempergraph/render/output.py`, the run record writer that carries the note, the output-parsing spec, engine tests; one engine change note.

Must not run beside: a request that edits `workflow/temperspec/checks.py` (`q5`, `q6`) or `render/output.py`. Shares `checks.py` with `q5` and `q6`; no file with `q1` to `q4`, `o1b` or `o2`. May run beside an engine-only request that does not edit `render/output.py`. Cost class: light.

Order: slot 2, after `l1c`; `q5` and `q6` start after it.
