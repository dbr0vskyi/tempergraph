temperspec's run gates stop grading statements about the package itself, stop sending a step back for the judge's own reading, and stop retrying a step for form alone; every criterion that guards a fact a consumer needs is kept (issue: #425)

Ready (2026-12-04). PACKAGE (temperspec), `plugins/temperspec-tgraph`. Owner decision of 2026-12-04: G3 (the first changes: remove the meta criteria and the blocks about the judge's own reading, then tolerant parsing and demotions) and G6 (a measured demotion is not a weakening). Two slices, split before launch (rule 16): `q5a` (criteria 1 and 2) and `q5b` (criteria 3 and 4); criterion 5 holds for both. Evidence: `drafts/gate-design-evidence.md` (sections 1.2, 2.3, 3, 5).

Generic first (owner, 2026-12-04; `HANDOVER.md`, "Decided 2026-12-04, gates and delegation"): nothing specific to one workflow is built into the engine. This request is PACKAGE (`plugins/temperspec-tgraph`): it changes one workflow's own criteria, checks, briefs and units and asks nothing of the engine that names this workflow. Where it needs something the engine does not do, it stops and states the need in workflow-neutral terms (EWB-B6, EWB-B7; record `the-engine-names-no-workflow`), as `h4` (#420) asks of discovery.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies. Known to bear on it: the package's accepted records `short-discovery-visit` (its limit of 10 files is the subject of `ts-dsh-limit`) and `ts-spec-sync`; its record `a-step-check-confirms-that-each-rule-file-its-prompt-names-was-opened` (the subject of `ts-code-ruleread`; no status line in its file); #134, whose criterion 2 asks that every criterion of two gates stay graded by the same verifier at the same severity.

## What the engine gives, and what it does not yet

- Exists: severity `warning` on a criterion (an unmet warning passes on as a note); the judge's marks `unread` and `gap_unread` with one re-read (JDG-B15 to JDG-B20); the check preview (CHK-B17); `verified_by` of `check`, `judge`, `person` or `none` (`run-outcome.spec.md`).
- Not yet, and not needed for a first version: a check result "not decided" and a remarks list (`q2`), a normalising step (`q3`), criteria selected by condition (`q4`). This request is built with what exists; where a point below would be better served by one of them it says so in the hand-off and does not wait.

## Measured

69 threads, 2026-11-25 to 2026-12-04, workflow versions 0.1.0 to 0.8.0 pooled; `outcome.json` revision 35, 139 criteria.

- 27 criteria state something about the package itself (what a prompt says, how a gate's check behaves). No run's artifact can meet or miss them; the package's tests prove them. They are: `ts-dsh-limit`; `ts-dis-over`, `ts-dis-adrpointer`, `ts-dis-narrow`, `ts-dis-preview`, `ts-dis-previewed`, `ts-dis-pending`, `ts-dis-gate`, `ts-dis-mended`; `ts-plan-reading`; `ts-code-once`, `ts-code-reuse`, `ts-code-base`, `ts-code-touch`, `ts-code-passes`, `ts-code-nobase`, `ts-code-mixed`, `ts-code-evidence`, `ts-code-preview`, `ts-code-spend`, `ts-code-previewed`, `ts-code-session`, `ts-code-rerun`, `ts-code-ran`, `ts-code-left`, `ts-code-leftrun`; `ts-rev-step`. Eight are blockers (`ts-dis-over`, `ts-dis-adrpointer`, `ts-code-base`, `ts-code-touch`, `ts-code-passes`, `ts-code-nobase`, `ts-code-mixed`, `ts-rev-step`).
- The code judge is shown 27 criteria (median) to decide 5 and answers "not applicable" to 11 per judgement (118 judgements). In 3 judgements it graded the five blockers `ts-code-base`, `-touch`, `-passes`, `-nobase` and `-mixed` unmet or unverifiable and blocked the step on all five (threads `i206`, `i208`); two ended in an operator's `proceed` with reason `judge_error`.
- 68 of 269 blocker records (25 %, estimated) say the judge did not read or open something: `ts-code-related` 11, `ts-code-aligned` 10, `ts-phs-change` 10, `ts-code-tests` 9, `ts-code-change` 9, `ts-phs-scope` 8, `ts-rdg-answers` 6, `ts-spec-sync` 3, `ts-accepted` 2.
- The ten check criteria whose form-only fires cost the most (a form-only fire: the retry changed a mark, a spelling, a declared value the check had computed, or nothing):

| Rank | Criterion | Fires | Form-only | Cost of the form-only fires (USD) | Pauses | What the retry did |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `ts-dis-uncertain` | 6 | 4 | 9.36 | 0 | added one of the words `Answered:`, `Owner:`, `Assumed:`; each retry a whole session (2.70 to 6.27 USD) |
| 2 | `ts-rev-form` | 14 | 14 | 7.05 | 0 | a finding named a line past the end of its file (12) or had no mark (2); the reader ran again and the review came back different |
| 3 | `ts-dis-form` | 7 | 2 | 4.03 | 0 | added the line the check's message held |
| 4 | `ts-plan-form` | 11 | 11 | 2.61 | 0 | removed completion marks |
| 5 | `ts-plan-size` | 7 | 7 | 2.41 | 0 | flipped a declared word to the value the check had measured |
| 6 | `ts-exp-opened` | 11 | 11 | 1.80 | 0 | 6 wrote nothing; the plan was not at fault |
| 7 | `ts-code-ruleread` | 10 | 10 | 1.30 | 3 | 7 wrote nothing, 3 added a line to the report |
| 8 | `ts-phs-proof` | 16 | 12 | 1.24 | 0 | typed the id into a comment or a test's name; 3 times into a file that is not a test, and the check passed |
| 9 | `ts-tri-form` | 13 | 7 | 1.24 | 0 | removed the words in brackets after the label `Out of scope` |
| 10 | `ts-code-order` | 7 | 7 | 1.02 | 2 | nothing, or a sentence in the report: the order of two writes cannot be undone |

  The ten: 102 fires, 85 form-only, 32.06 USD of the 35.59 USD that all form-only check fires cost, 5 pauses.
- Five misreads are open: prose words read as a mark (#379); a `|` inside a code span read as a cell border; a sentence that begins "None." read for list items; the literal label of rank 9; a row with no difference from the base that fails marked and fails unmarked (#203).
- 46 of 59 landing fixes of four days passed every gate; 29 passed the code gate. A criterion to which an escape is attributed is not noise.

## Acceptance criteria

1. No gate of a run shows a judge, or grades, any of the 27 criteria about the package itself; each stays proven by a named test of the package, and the change lists the test for each.
2. A judge of the package no longer sends a step back for something the judge itself did not open or could not tell: the recorded cases (the three judgements that blocked on five criteria at once, and a judgement whose block names no place in the step's artifact) end in a re-read or a note, with no retry of the step.
3. For each of the ten criteria of the table, a step is no longer retried for form alone: the check accepts the equivalent forms it rejected, or the step is told the exact fix inside its attempt, or the criterion is lowered to a level that does not retry, each chosen by its figures; the five open misreads pass on must-pass fixtures taken from recorded artifacts.
4. Every criterion that guards a fact a consumer needs is kept at its severity: the change holds a table with each changed criterion, its consumer, its fires and form-only fires, the escapes attributed to it, and what guards the fact after the change; no criterion with an attributed escape is lowered or removed.
5. The package's audit reports no more `oversized-step` findings than before, each new or changed check has must-pass and must-fail fixtures, and the specs state the behaviour within their budgets.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`. The package is used on other repositories: no prompt, brief, rule file, check or fixture names a spec, record, behaviour id or folder of a particular repository (`tests/test_package_neutrality.py`).

Verify: `cd plugins/temperspec-tgraph && python -m pytest tests/test_temperspec.py tests/test_temperspec_generated.py tests/test_package_neutrality.py` with each test file the run creates, and `cd plugins/temperspec-tgraph && ruff check .`.

## Proposed design (not binding)

Checked: `outcome.json` (revision 35), `workflow/temperspec/checks.py`, `specfmt.py`, `judges/*.md`; package specs `code.spec.md`, `discovery.spec.md`, `triage.spec.md`, `plan.spec.md`, `expand.spec.md`, `phase.spec.md`, `independent-review.spec.md`, `review-findings.spec.md`, `judge-reading.spec.md`, `session-record-checks.spec.md`; engine `judge-and-verdict.spec.md` (JDG-B12, JDG-B13, JDG-B15 to JDG-B20), `run-outcome.spec.md`, `improvement-proposals.spec.md` (PRP-B2); `drafts/gate-design-guidance.md` (rules `gate-no-meta-in-a-run`, `chk-parse-tolerantly`, `chk-every-list-has-an-empty-state`, `chk-jointly-satisfiable`, `chk-proven-on-history`, `gate-retry-must-be-able-to-fix`, `msr-demote-on-noise`). Not checked at drafting: each package decision record behind a criterion that changes; discovery reads them. Discovery may choose otherwise and says why.

- Criterion 1: the 27 leave the criteria a gate is declared with; where they go (out of `outcome.json`, with the spec behaviour and its test as their home, or kept there with a verifier no gate reads) is discovery's choice. Removing a criterion is a person's act under PRP-B2; this request is the person's act, and the run's hand-off lists the 27 with their tests.
- Criterion 2 with what exists: the judges' briefs tell the judge to set `unread` and name the place when a grade rests on a file it did not open, and never to grade a blocker unmet for it; the code judge is handed more of what a program can compute, so it derives less.
- Criterion 3, by row: `ts-dis-uncertain`, `ts-tri-form`, `ts-plan-form` and the misreads are tolerant parsing and declared empty states; `ts-dis-form` and `ts-plan-size` are a fix the check can state, given to the step through the preview; `ts-rev-form` flags the one finding whose place does not resolve and does not run the reader again; `ts-exp-opened`, `ts-code-ruleread`, `ts-code-order` and `ts-phs-order` are facts about how the session worked that no retry can change, so they stop retrying; `ts-phs-proof` is a sign taken for the fact and is replaced by the fact in `q6`.
- `ts-code-ruleread` and `ts-exp-opened`: read the package record on rule files that must be opened first; if lowering them contradicts its decision, that is a conflict: stop and ask.
- #134 asks that no criterion of two gates be dropped or lowered. This request removes 16 of one gate's 29 and 8 of the other's 30 from the run's gate; state on #134 how its criterion 2 reads after this.

An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

Plan rows, hand-over notes and review findings as data (the guidance's section 5.2, later requests); the traceability matrix and the reading before the code gate (`q6`); engine capabilities (`q1` to `q4`); splitting the two largest gates (#134).

Likely files: `outcome.json`, `workflow/temperspec/checks.py`, `specfmt.py`, `review.py`, `judges/*.md`, the package specs named above, `evals/checks/*`, tests; the version files and one change note.

Must not run beside: a request that edits the package's `checks.py`, `specfmt.py` or `outcome.json` (`h1`, `h2a` unless split and its engine part is the one live, `q6`, `q7`, `i287`, `i307b`, `i134j`, `r1-discovery`, `r3-suite-reuse`, `h4`, `h3`, `i83b`, `i83c`, `i203b`, `m2`, `r2`, `r4`, `r5`, `r6`), `judges/code.md` or `code.spec.md` (`i291`). May run beside an engine-only run. Expected lane: standard, each slice.

After it lands: form-only check fires, "not applicable" answers per code judgement and blocks that name no place in the artifact are counted over the next 10 runs against 112 of 223, 11 and 68 of 269, and stated on #425 and on #277.

Order: slot 1, after `h1`.
