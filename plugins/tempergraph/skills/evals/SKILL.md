---
name: evals
description: Check that a tempergraph workflow's checks, steps, judges and whole runs still do what they should. Use when someone asks to run evals, score or calibrate a judge, see whether a workflow is ready for stable mode, grade an eval result, or turn a judge's mistake into a test case. Never grades for the person and prepares proposed labels only when a person asks, never confirms them and never writes a gold label.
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
- **Re-score a stale judge before a release.** After a change of a step prompt, a judge brief, criteria, or the
  model or tools of a judged step, read `tempergraph evals bar <workflow>` and re-score each gate it shows as
  `stale` before the release with `tempergraph evals score <workflow> <gate> --cap <usd>`, naming the cap to the person first. `tempergraph evals bar` with no workflow shows every
  registered workflow.
- **Read the session before changing a prompt.** When a case or a trial fails, read what the session did
  (`tempergraph why <thread>`, `tempergraph status <thread> --detail`, `tempergraph logs <thread>`, and for a
  judge's disagreement `tempergraph labels queue <workflow>`) before you change a prompt. Never judge a prompt
  change by the score alone.
- **A person grades what no grader could.** A `needs_person` result waits for
  `tempergraph evals grade <result> --pass --reason '…'` or `--fail`. Show the person the case and ask; pass
  their words as the reason. Never choose pass or fail yourself.
- **A person writes gold labels.** Ask for each expected status and its reason. Only when a person asks you to
  prepare labels, record each with `tempergraph evals label`; run by you it writes a *proposed label*, not a
  gold label, and the case stays a candidate. Say to the person that it is a proposal. Never run
  `tempergraph evals confirm`, whoever asks: the person runs `tempergraph evals sheet <workflow> <gate>` and
  `tempergraph evals confirm <workflow> <gate> --digest <digest>` in their own terminal to make the proposals
  their labels. To have an agent relay the confirmation, the person's own message must name `evals confirm`
  (for example "run evals confirm"), written after the sheet was printed, or `evals label` for a relayed label,
  written in the last 10 minutes, and with no negation word before the phrase in its sentence ("please do not
  run evals confirm yet" does not count); a message that names nothing of the kind is refused with exit 2.
- **Rates carry the judge's state.** When you quote a pass rate graded by a judge, say the judge's state from
  `evals bar` with it. An `unscored`, `stale` or `below_bar` judge makes the rate a raw count, not a result.

## Procedure

1. **Where it stands.** `tempergraph evals bar <workflow>` lists each judged gate (and each risk level) with
   its state and what it still needs. `tempergraph evals report <workflow>` lists each suite's latest run,
   results waiting for a person, cases ready to move from capability to regression, and cases that never
   passed (check those cases first: they are usually broken).
2. **Checks.** `tempergraph evals run <workflow> --kind check`. Every check fixture runs with both line-ending
   conventions. A failing case here blocks the workflow's stamp, so fix the check or the fixture first.
3. **Judges.** Cases must include some where the right behaviour is to refuse, to ask back or to do nothing,
   and some taken from real failures through `harvest`, `draft` and `add` (step 6). For a gate that is `unscored` or `stale`: `tempergraph evals score <workflow> <gate> --cap <usd>`,
   and `--level <name>` for each risk level `evals bar` lists. A judge needs reviewed cases first; when
   `evals bar` asks for more known-bad or known-good cases, help the person write them and label them with
   `tempergraph evals label <workflow>/<gate>/<case> --criterion <id> --expected <status> --reason '…'`
   (a proposal when you run it, and only when the person asked). When proposals are ready, tell the person to
   run `tempergraph evals sheet <workflow> <gate>` and then `tempergraph evals confirm <workflow> <gate>
   --digest <digest>` themselves in their own terminal, or to say "run evals confirm" in their own message if
   they want an agent to relay it (a message written after the sheet was printed, with no negation word
   before the phrase in its sentence); `evals score` and `evals bar` show `labels_read` and `labels_bulk_confirmed`.
   `tempergraph evals reach <workflow>/<gate>/<case> --criterion <id> --reference <key>` declares the
   reference a judged blocker depends on; `evals bar` names the cases that still lack one.
4. **Steps and whole runs.** `tempergraph evals run <workflow> --kind step --cap <usd>` and
   `--kind workflow`. Add `--role regression` to run only what must keep passing. Report `pass^k` (every
   trial of a case passed) beside the plain pass rate: a step that passes once in three is not working.
   To run one unit's step cases alone, add `--unit <unit>` to `--kind step`; its record names the unit, so do
   not read it as the whole suite. A step case can name earlier units' files (`artifacts`) and expect a stop or
   a send-back (`expect_end`).
5. **Comparing setups.** To compare models, efforts or profiles on the same cases, write a suite
   `evals/suites/<name>.json` and check it with `tempergraph evals suite check <workflow> <suite>` (no model).
   `tempergraph evals bench run <workflow> <suite> --check` lists the cells and an estimate; state the cap
   before `tempergraph evals bench run <workflow> <suite> --cap <usd>`. Read it with
   `tempergraph evals bench report <workflow> <suite> [--pair <a> <b>]`; a pair under 8 untied cases is
   `not_shown`, so report the counts, not a winner.
   A live run and `evals score` write a progress line for each finished trial or judge session on the error
   output (none with `--json`). Continue an interrupted run with
   `tempergraph evals run <workflow> --continue <run id> [--cap <usd>]`, naming the cap first: it runs only what
   has no result and counts what was already spent. `tempergraph evals reasons <workflow> <gate>` (no model)
   shows the judge's reasons for each pair graded otherwise than expected.
6. **Misses.** When a run showed a judge was wrong, `tempergraph evals harvest <workflow> <gate>` writes a
   local case candidate for each recorded disagreement. For the `outcome` gate it also writes one for each
   escape (a `met` run a person sent back), holding the pull request's identity and counts and no text, and
   one for each trip back (a later gate sent the run back). A candidate holds ids only; it is no label and not
   in the package. To make it a case: `tempergraph evals draft <thread> <gate> --attempt <n>` rebuilds what the
   judge was given; the person or you rewrite the fixture in their own words (no line of the thread's text may
   stay in any form: another letter case, spacing, a list marker, punctuation, a broken line, or a string of a
   JSON file); `tempergraph evals add <workflow>/<gate>/<case> --draft <draft> --fixture <folder>` adds it only
   as a rewrite, as a candidate; then a person labels it with `evals label`. Never write the gold label yourself; a proposal only when asked, and never `evals confirm`: the person confirms in their own terminal or by a message of their own that names it, written after the sheet was printed and with no negation word before the phrase in its sentence.
   A refusal names a file and a line, or a folder, and never the text; `evals add` also names a reach it left
   out. The comparison is a net for copied text and no proof that a rewrite is neutral: it compares no line
   under 20 characters of plain form and no record outside the checkpoint history, `evidence/` and `answers/`,
   so the person who reviews the case remains the control. A line broken inside a word at one or two breaks is
   compared as one line, and `evals add` refuses a line that is only an address, a long mixed token or a known
   credential prefix, whatever its length; an address or a token inside a line of other words is not looked at.
7. **Drift.** `tempergraph evals replay <workflow> --cap <usd>` reruns the judges on the kept cases and shows
   where today's statuses differ from the recorded score. A change means the judge moved: re-score it.

## Reading results

| Status | Means | Do |
|---|---|---|
| `passed`, `failed` | Decided by code, by an accepted judge, or by a person | Report it with who graded |
| `needs_person` | No grader could decide; counts in no rate | Show the person the material `evals report` names, ask, then `evals grade` |
| `needs_person`, material gone | What the trial kept is deleted; it cannot be graded | Say so; run the case again |
| suite `interrupted` | A run stopped before it finished; its rates are partial | Offer `evals run --continue <run id>` |
| suite `running` | A process is still running it; its rates are partial | Wait; a continuation is refused |
| `paused` | The trial stopped for a person and the case recorded no answer; for a step trial, it stopped at a pause that is no end of its step | Say which case; the author adds an answer (a workflow case) or fixes the case, or has it expect that end (a step case records no answer) |
| `invalid` | The case cannot run (a missing base commit, a check without fixtures) | Report the reason |
| `infra_failed`, `not_run` | A bench cell that failed for infrastructure, or that the cap left unrun; `infra_failed` is also a step trial lost to infrastructure; counts in no rate | Say how many; rerun the bench, which runs only cells without a row; run a lost step trial again with `evals run` |
| suite `incomplete` | A regression suite with a result still waiting | Not a pass: say what waits |
| suite `stale` | The prompt, model or judge changed since the run | Offer to run it again |
