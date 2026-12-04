temperspec: when an engine behaviour refuses what a request needs, discovery names the spec behaviour or decision record that owns the constraint, says whether its stated reason applies to the case, states the smallest general engine capability that would meet the need, and asks the owner with that analysis (issue: #420)

Ready (2026-12-04). Slot 1, after `r1-discovery`. Area: the package `plugins/temperspec-tgraph`; no engine change.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

## Measured

- Request `m2` (#392) needs a route back from an item of a map. MAP-B11 (`map-unit.spec.md`) refuses it and gives one reason: "a trip back from one item would reset its siblings". The request offered discovery two answers: package only, or an engine route "only with the owner's word". Discovery could stay in the package or stop; it had no place to say what the constraint rests on.
- The analysis was done by hand on 2026-12-04: the reason holds for a map whose items run at the same time and not for one whose items run one after another (no sibling is at work); MAP-B11 is a spec behaviour and no accepted decision record owns it; the smallest general capability is a trip back from a sequential map's item as the map's own trip, counted on its loop budget. The operator answered `m2`'s questions with that narrow route.
- Three lessons of that analysis: a refusal's reason should state the condition it depends on; discovery should be allowed to propose the smallest general engine capability, with a decision record, instead of only "package only or stop"; a request should name which record or spec owns a constraint.
- What exists: a criterion that conflicts with an architectural behaviour or an accepted record is an owner decision whose default keeps what exists (ABH-B5 to ABH-B8, ABH-B10), and keeping it ends discovery blocked with nothing written (ABH-B12). Nothing asks whether the constraint's reason applies, or what the smallest change would be. A need of a workflow becomes an engine mechanism any workflow can use (EWB-B6); the engine names no workflow.
- The owner's rule for hand changes (2026-12-04) asks the same of each: "if we really need to do it or it's conceptual constraint".

## Acceptance criteria

1. When what a criterion needs is refused by an engine behaviour, the discovery hand-off names what owns the refusal, a spec behaviour by its id or a decision record by its path, and says which of the two it is, with the reason that source states, quoted.
2. It says whether that reason applies to the case at hand, and the fact of the case this rests on. A constraint with no stated reason is said to have none.
3. Where the reason does not apply, or applies to part of what is refused, it states the smallest engine capability that would meet the need: in general terms that name no workflow, with what stays refused, and whether a decision record is owed (always when an accepted record owns the constraint, as a new record that replaces it whole).
4. The owner is asked once with that analysis and the options: stay inside the package, the stated capability, or stop. The default keeps what exists. With no answer nothing in the engine and no accepted record is changed.
5. Where the reason applies in full, no capability is proposed against it: the run stays inside the package or asks as today. The case of `m2` is held as a recorded case and gives the analysis above; a case whose reason applies in full gives none.

The specs state the behaviour within their byte budgets, each new test carries the id it proves and goes through the package's own prepare, check and route in a stand-in run, and the package suite and `ruff check` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/temperspec-tgraph && python -m pytest tests/test_architectural_run.py` with each test file the run creates, and `cd plugins/temperspec-tgraph && ruff check .`.

## Proposed design (not binding)

Checked: `architectural-behaviours.spec.md` (ABH-B1 to ABH-B16), `discovery.spec.md` (`ts-dis-adrform`, `ts-dis-adrbody`, `ts-dis-general`), `ask-owner.spec.md`, `owner-questions.spec.md`, `triage.spec.md`; engine `engine-workflow-boundary.spec.md` (EWB-B6, EWB-B7), `map-unit.spec.md` (MAP-B11, the case); decision records `the-engine-names-no-workflow`, `the-owner-is-asked-once-after-the-reading-sessions`, `short-discovery-visit`. No accepted record was found that this request conflicts with: it adds to what the owner is told and keeps the default of ABH-B7. Discovery may choose otherwise and says why.

- The triage note's rows for architectural behaviours (ABH-B1) already carry `conflicts`; the row, or the hand-off's state of it (ABH-B13), gains the owner of the constraint, the quoted reason, "applies: yes, no or in part" with the fact, and the capability.
- A program can check the form: the owner is an id a spec defines or a path of a record on the base branch (ABH-B9), the quote is found in that source, the three options are present. Whether the reason applies, and whether the capability is the smallest and general, is the discovery judge's, with the evidence it cites (the source's sentence and the fact of the case).
- The question goes through the one owner pause the workflow has (`the-owner-is-asked-once-after-the-reading-sessions`); discovery says whether the analysis can be ready by then or needs the second visit.
- An engine change the owner chooses is a second request (the engine side, with an engine fixture), not this run's code: the run that asked ends with the need written in the package's docs, as `CONTRIBUTING.md` section 3 step 4 says.
- The request form gains one line, used in the requests of 2026-12-04: "Name the record or spec behaviour that owns the constraint".

An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

Rewording MAP-B11 and the engine's other refusals so each states its condition (`m2` does MAP-B11; the rule is in `drafts/structure-change-rules.md`, "How this rule set grows", point 6); a loop proposal that changes an engine rule (PRP-B10: the loop drafts no engine code).

Likely files: `workflow/temperspec/checks.py`, `prompts/discovery.md`, `prompts/triage.md`, `judges/discovery.md`, `docs/specs/architectural-behaviours.spec.md`, `docs/specs/discovery.spec.md`, `outcome.json`, `tests/test_architectural_run.py`; the version files and one change note.

Must not run beside: a request that edits the package's `workflow/temperspec/checks.py`, `prompts/discovery.md`, `discovery.spec.md` or `architectural-behaviours.spec.md` (`h1`, `h3`, `i287`, `i307b`, `i134j`, `r1-discovery`, `r3-suite-reuse`, `i83b`, `i83c`, `i203b`, `m2`, `r2`, `r4`, `r5`, `r6`). May run beside an engine-only run. Expected lane: standard.

Order: slot 1, after `r1-discovery`, before `h3`.
