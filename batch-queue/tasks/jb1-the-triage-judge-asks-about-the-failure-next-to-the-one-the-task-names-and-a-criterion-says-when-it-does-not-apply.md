The triage judge asks about the failure that stands next to the one the task names, and the criterion on flagged tests says when it does not apply (found by grading the judges on their built cases, 2026-12-23; issues: none filed)

Ready (2026-12-24), small, one run, target 12 USD. PACKAGE, `plugins/temperspec-tgraph` only: two criteria, two judge briefs, their cases.

Start note (operator, 2026-12-24). Every judge of the package was graded twice on 74 built pairs: 76 of 78 gradings of a built defect were on the right side. The one defect let through, in every one of 7 gradings, is the first item here. If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record.

Known to bear on it: `rules` for the triage note (the uncertainty categories, `failures` among them), `docs/specs/triage.spec.md`, `judges/triage.md`, `judges/code.md`, `outcome.json` (`ts-tri-uncertain`, `ts-code-flagged`, and the form of a scale's not-applicable rung as `ts-plan-arch` has it), `prompts/triage.md`, the cases `unmet-ts-tri-uncertain`, `met-ts-tri-uncertain`, `met-ts-code-realpath-hand-file`.

## Measured

- The task names one failure of a thing (its file is missing); the note lists no open question about the failure next to it (the file is there and cannot be read or parsed). The judge calls "no open question" right, 7 times of 7. When the open point lies inside the task's own words it finds it, 2 of 2.
- Of 165 runs in which this criterion was met, 14 later paused at discovery or plan over a gap or a blocked step; an indicator only.
- A flagged-test criterion was graded met four times and not applicable once on the same case: its scale has no rung for "nothing was flagged".

## Acceptance criteria

1. The criterion and the brief say that a failure or edge next to the one the task names is an open question when its answer changes which behaviours are written, and is none when an existing behaviour, a rule of the repository or the task itself settles it, with one example of each. A general sentence that puts everything not named out of scope does not settle it.
2. The triage step is told the same, so that the note is right the first time and the judge is not the only one who knows.
3. It does not turn into a list of every thinkable failure: the text bounds it to what changes a behaviour the task will write, and a known-good case shows a note that rightly lists none.
4. A second known-bad case holds an open question inside the task's own words; the present one stays; each case's expected grade follows from the criterion's text alone.
5. The flagged-test criterion says when it does not apply, in the form the other criteria use; the case's expected grade follows it.
6. Tests of the package's case and criterion form pass; no live model session in a test. After the landing the operator grades both judges on their cases (paid) and compares.

Version and notes: one note in `plugins/temperspec-tgraph/changes/0.11.0.json`, next free id at the run's base, for a user. Generated files are renewed by the declared regeneration if they change.

Verify: the repository's declared commands for this package (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

Must not run beside: a run that edits `prompts/triage.md`, `judges/triage.md` or `judges/code.md`.
