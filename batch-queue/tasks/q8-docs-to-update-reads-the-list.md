temperspec: a plan that says under Docs to update that a file is not updated, or that nothing is, does not fail for that file; a document the section lists with no `docs` row still fails (issue: #431; related #425, #389, #383, #392)

Ready (2026-12-04), small. Slot 2, after `g3`. PACKAGE (temperspec), `plugins/temperspec-tgraph`.

Generic first (owner, 2026-12-04; `HANDOVER.md`, rule 18): nothing specific to one workflow is built into the engine. This request is PACKAGE: it changes one workflow's own check, rule file, briefs and fixtures and asks nothing of the engine; it relies on the check contract as it is (a check returns findings with a place and a fix, CHK-B14). Where it needs something the engine does not do, it stops and states the need in workflow-neutral terms (EWB-B6, EWB-B7; record `the-engine-names-no-workflow`).

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies. Known to bear on it: `regeneration.spec.md` (RGN-B14: a file a regeneration lists as an output gets no task row) and the plan brief's sentence that such a file gets no `docs` row; both stay.

## Measured

Workflow 0.8.0, trunk `36bd95cc`:

- Thread `temperspec/m2` (#392): section "4. Docs to update" of the plan began "None." and went on in the same line to say that the package's diagram files are outputs of the regeneration and get no `docs` row; the first path in a code span was a generated file. The expand check failed on attempts 5 and 7 with "`<path>` is under Docs to update but no `docs` row changes it"; the expand judge (attempt 6) found the plan correct; the retry budget was spent, the run paused and the operator answered `proceed`. The plan was right twice: a generated file gets no `docs` row, and the path is not a document.
- `workflow/temperspec/specfmt.py`: every line of section 4 goes to `listed_paths`, whatever its form; `listed_paths` takes the first code span of a line when it holds `/` or ends in `.md`, and only its second branch asks for a bullet. `link_problems` files the finding for each such path that is not the file of a `docs` row.
- The same reading serves two criteria: `ts-plan-links` (a simple plan, at the plan gate) and `ts-exp-links` (at the expand gate), both through `_links_of` in `checks.py`.
- `rules/plan.rule.md` says of the section: "Every document the change will make false, with the reason, or `None`", and its example is the bullet `- None`. It does not say in which form a document is listed.
- The owner's gate guidance (`batch-queue/drafts/gate-design-guidance.md`, accepted as a first version) names this case under "a list read from sentences, with no empty state". It is context for discovery, not a design.

## Acceptance criteria

1. A plan whose Docs to update section says that nothing is updated, or says in a sentence that a named file is not updated, does not fail the links criterion for that file, at the plan gate (a simple plan) and at the expand gate. The form recorded in thread `temperspec/m2` passes: "None." followed in the same line by a sentence that names files in code spans.
2. A document the section lists as one to update, with no `docs` row for it, still fails at both gates with a finding that names the document; this holds for each form of listing the plan rule allows, and for a section that holds a listed document and such a sentence together.
3. The plan rule states the form in which the section lists a document and the one way it says that there is none; the plan and expand briefs say the same; and the criterion's text or its finding states the harm it guards (a document the change makes false is left as it was).
4. The check's fixtures at both gates hold the cases of criteria 1 and 2, each also with the variations a writer makes (the letter case and punctuation of "None", a reason after a listed path), and every plan fixture the package already holds passes or fails as before. No fixture names a path of a particular repository.

Generated files: stamps, `authoring.json`, the diagram, the outcome revision and the installed copies of the rule files and templates are renewed by the regeneration step or by the operator at merge, never by a task row; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`. The package is used on other repositories: no prompt, brief, rule file, check or fixture names a spec, record, behaviour id or folder of a particular repository (`tests/test_package_neutrality.py`).

Verify: `cd plugins/temperspec-tgraph && python -m pytest tests/test_temperspec.py tests/test_temperspec_generated.py tests/test_plan_rows.py tests/test_package_neutrality.py` with each test file the run creates, and `cd plugins/temperspec-tgraph && ruff check .`.

## Proposed design (not binding)

Checked: `workflow/temperspec/specfmt.py` (`listed_paths`, the plan parser's section 4, `link_problems`), `checks.py` (`_links_of`; `listed_paths` is also called for the hand-off's changed documents and the components list, which this request leaves as they are), `rules/plan.rule.md`, `prompts/plan.md`, `prompts/expand.md`, `plan.spec.md`, `expand.spec.md`, `outcome.json` (the two criteria and their check methods), `evals/checks/plan` (`doc-without-row`), `evals/checks/expand`; `batch-queue/drafts/gate-design-guidance.md` (the rows on reading structure and not prose, tolerant parsing, an empty state for every list, a criterion that names its consumer and harm, a check proven on real artifacts). Discovery may choose otherwise and says why.

- The section's documents are its list items and table rows only; a line of prose is not read. The empty state ("None", with or without a reason after it) is read before any item.
- Or: a path that the repository's regeneration declaration lists as an output is left out. This alone does not meet criterion 1 for a file that is no generated file.
- Before the change, run the new reading over the plans the repository keeps and count passes and fails; the count goes into the report.
- `q5` may later make the plan's rows data (the guidance, section 5.2); this request does not wait for it and changes no other criterion.

An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

The other prose readings of #425 (`q5-temperspec-gate-noise`); how the expand step corrects a row sent back (#441); the hand-off's changed documents and the components list; a check result that is not decided (`q2`); the plan's rows as data.

Likely files: `workflow/temperspec/specfmt.py`, `workflow/temperspec/checks.py` (the finding's fix text), `rules/plan.rule.md`, `prompts/plan.md`, `prompts/expand.md`, `docs/specs/plan.spec.md`, `docs/specs/expand.spec.md`, `outcome.json` (if a criterion's text or check method changes), `evals/checks/plan`, `evals/checks/expand`, `tests/test_temperspec.py` or a new test file; the version files and one change note.

Must not run beside: a request that edits the package's `specfmt.py`, `checks.py` or `outcome.json` (`h1`, `q5`, `q6`, `h2a` unless split and its engine part is the one live, `h4`, `h3`, `i287`, `i307b`, `i134j`, `r1-discovery`, `r3-suite-reuse`, `i83b`, `i83c`, `r2`, `r5`, `r6`), `rules/plan.rule.md`, `prompts/plan.md`, `prompts/expand.md` or the plan and expand fixtures (`i203b`, `r4`, and #441, which has no request file yet). It shares no file with `q7`, `g2` or `g3` and may run beside each and beside any engine-only run. Expected lane: standard, small (it changes documents, so it is no quick change).

After it lands: fires of `ts-exp-links` and `ts-plan-links` whose retry changed no `docs` row are counted over the next 10 runs that reach the expand gate, against 2 fires and 1 pause in `m2`, and stated on #431.

Order: slot 2, after `g3`; beside an engine-only run in slot 1.
