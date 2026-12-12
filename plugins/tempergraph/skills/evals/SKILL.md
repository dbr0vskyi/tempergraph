---
name: evals
description: Check that a tempergraph workflow's checks, steps, judges and whole runs still do what they should. Use when someone asks to run evals, score or calibrate a judge, see whether a workflow is ready for stable mode, grade an eval result, or turn a judge's mistake into a test case. Never grades for the person and never writes a gold label itself.
---

# Evaluate a tempergraph workflow

The engine runs the suites and keeps the results. You choose what to run, say what it will cost before it
spends, read the report back in plain words, and hand every judgement call to the person. You know no
workflow: read the catalog with `tempergraph list`.

## Rules

- **Free first.** `tempergraph evals run <workflow> --kind check` and `tempergraph evals bar <workflow>` make
  no model call. Run them before anything that spends.
- **Say the cap before a live run.** Step, workflow and judge suites start model sessions. Name the cap and
  ask once; pass it as `--cap <usd>`. Without `--cap` a run stops at $20. A run that reached its cap is
  `partial`: say so and do not read its rates as final.
- **A person grades what no grader could.** A `needs_person` result waits for
  `tempergraph evals grade <result> --pass --reason '…'` or `--fail`. Show the person the case and ask; pass
  their words as the reason. Never choose pass or fail yourself.
- **A person writes gold labels.** `tempergraph evals label` records who reviewed a case. Ask for each
  expected status and its reason; a label you invent keeps the case a candidate and teaches the judge nothing.
- **Rates carry the judge's state.** When you quote a pass rate graded by a judge, say the judge's state from
  `evals bar` with it. An `unscored`, `stale` or `below_bar` judge makes the rate a raw count, not a result.

## Procedure

1. **Where it stands.** `tempergraph evals bar <workflow>` lists each judged gate (and each risk level) with
   its state and what it still needs. `tempergraph evals report <workflow>` lists each suite's latest run,
   results waiting for a person, cases ready to move from capability to regression, and cases that never
   passed (check those cases first: they are usually broken).
2. **Checks.** `tempergraph evals run <workflow> --kind check`. Every check fixture runs with both line-ending
   conventions. A failing case here blocks the workflow's stamp, so fix the check or the fixture first.
3. **Judges.** For a gate that is `unscored` or `stale`: `tempergraph evals score <workflow> <gate> --cap <usd>`,
   and `--level <name>` for each risk level `evals bar` lists. A judge needs reviewed cases first; when
   `evals bar` asks for more known-bad or known-good cases, help the person write them and label them with
   `tempergraph evals label <workflow>/<gate>/<case> --criterion <id> --expected <status> --reason '…'`.
   `tempergraph evals reach <workflow>/<gate>/<case> --criterion <id> --reference <key>` declares the
   reference a judged blocker depends on; `evals bar` names the cases that still lack one.
4. **Steps and whole runs.** `tempergraph evals run <workflow> --kind step --cap <usd>` and
   `--kind workflow`. Add `--role regression` to run only what must keep passing. Report `pass^k` (every
   trial of a case passed) beside the plain pass rate: a step that passes once in three is not working.
5. **Comparing setups.** To compare models, efforts or profiles on the same cases, write a suite
   `evals/suites/<name>.json` and check it with `tempergraph evals suite check <workflow> <suite>` (no model).
   `tempergraph evals bench run <workflow> <suite> --check` lists the cells and an estimate; state the cap
   before `tempergraph evals bench run <workflow> <suite> --cap <usd>`. Read it with
   `tempergraph evals bench report <workflow> <suite> [--pair <a> <b>]`; a pair under 8 untied cases is
   `not_shown`, so report the counts, not a winner.
6. **Misses.** When a run showed a judge was wrong, `tempergraph evals harvest <workflow> <gate>` writes a
   local case candidate for each recorded disagreement. For the `outcome` gate it also writes one for each
   escape (a `met` run a person sent back), holding the pull request's identity and counts and no text, and
   one for each trip back (a later gate sent the run back). A candidate holds ids only; it is no label and not
   in the package. To make it a case: `tempergraph evals draft <thread> <gate> --attempt <n>` rebuilds what the
   judge was given; the person or you rewrite the fixture in their own words (no line of the thread's text may
   stay in any form: another letter case, spacing, a list marker, punctuation, a broken line, or a string of a
   JSON file); `tempergraph evals add <workflow>/<gate>/<case> --draft <draft> --fixture <folder>` adds it only
   as a rewrite, as a candidate; then a person labels it with `evals label`. Never write the label yourself.
   A refusal names a file and a line, or a folder, and never the text; `evals add` also names a reach it left
   out. The comparison is a net for copied text and no proof that a rewrite is neutral: it compares no line
   under 20 characters of plain form (an email address or a token among them) and no record outside the
   checkpoint history, `evidence/` and `answers/`, so the person who reviews the case remains the control.
7. **Drift.** `tempergraph evals replay <workflow> --cap <usd>` reruns the judges on the kept cases and shows
   where today's statuses differ from the recorded score. A change means the judge moved: re-score it.

## Reading results

| Status | Means | Do |
|---|---|---|
| `passed`, `failed` | Decided by code, by an accepted judge, or by a person | Report it with who graded |
| `needs_person` | No grader could decide; counts in no rate | Ask the person, then `evals grade` |
| `paused` | The trial stopped for a person and the case recorded no answer | Say which case; the author adds an answer or fixes the case |
| `invalid` | The case cannot run (a missing base commit, a check without fixtures) | Report the reason |
| `infra_failed`, `not_run` | A bench cell that failed for infrastructure, or that the cap left unrun; counts in no rate | Say how many; rerun the bench, which runs only cells without a row |
| suite `incomplete` | A regression suite with a result still waiting | Not a pass: say what waits |
| suite `stale` | The prompt, model or judge changed since the run | Offer to run it again |
