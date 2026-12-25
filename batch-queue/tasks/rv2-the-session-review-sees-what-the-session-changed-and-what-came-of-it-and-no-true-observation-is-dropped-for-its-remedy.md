The session review sees what the session changed and what came of it, and no true observation is dropped because of the remedy it names, so that the loop's main spend can point at the defects that matter (measured on 2026-12-24; related #172, #655; issues: #705, #661)

Ready (2026-12-24), medium, one run, target 30 USD. ENGINE (generic), `plugins/tempergraph`: no workflow, unit or criterion of a package is named in source or tests; fixtures are made by the tests.

Start note (operator, 2026-12-24). Session reviews are the improvement loop's largest spend. A measurement on 30 stored sessions, 16 of them with a defect that something later found, shows that they point at none of these defects at any effort, because the view holds the session's turns and neither the change nor what followed; and that sound observations are dropped by a rule about their remedy. Spec first. Effort is NOT the lever and is not changed here. If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record.

Known to bear on it, read before the plan: `session-review.spec.md` (the view, the catalog, the check, the budget), `review-observations.spec.md`, `review-unit-declaration.spec.md`, `judge-read-share.spec.md`, `artifact-lens.spec.md` (a second review that sees the diff of a run: the two must not do the same work twice), `cause-analysis.spec.md`, `post-pass-defect-records.spec.md`, `security.spec.md` (SEC-B8, B9), the decision record `loop-sessions-read-a-scrubbed-reading-folder-with-confined-read-tools`, and the code `improve/review.py` (`view`, `CATALOG`, `check`), `improve/record.py`, `improve/child.py`.

## Measured (30 stored sessions of 30 runs, three efforts, two repeats, 180 reviews, 11.12 USD)

- Known later defects pointed at: 0 of 16 at every effort. Eight were judges that passed work later found faulty, eight were steps whose check or judge refused the result next.
- Dearer thinking did not help: 0.037 USD a review at the command's default with 19 useful observations, 0.044 at high with 13, 0.105 at max with 12. The differences in useful observations are small numbers; the cost gap is not.
- 60 observations were dropped because their remedy is not one their category allows; 43 of them were one category on step sessions, and the same note was graded true and useful where it came with another remedy.
- Reviews of judges with nothing wrong kept nothing; of 98 kept observations 54 were graded not useful; seven replies held the same observation twice.

## Acceptance criteria

1. The view of a step's session holds, scrubbed and bounded, what the session changed (paths, and the changed lines up to a stated size, the rest named with their size) and what came of it: the result of its check with the failed findings, its judge's grades that were not met with their reasons, a later send-back that names its unit, a defect recorded after the pass. The view of a judge's session holds what the judge was to grade in the same bounded form and the same later facts. Nothing later than the review's own time is implied when it is not yet known.
2. The reviewer is asked the question this makes possible: what in this session let that happen, and what in the prompt, the check, the brief or the material would have prevented it; with a category for a defect the session could have seen from what it had, whose fact is the later record itself. A session with nothing after it is reviewed as today.
3. The outcome does not leak into judging the past: the brief says that a later fact is evidence of a defect and not of a fault of the session, and an observation must name the turn or the material that shows the session could have known; the check keeps it only then.
4. No true observation is lost for its remedy. An observation whose category, turns and fact hold and whose remedy is not allowed is kept without the remedy and marked so; it counts for its category, and what consumes remedies takes none from it. The drop reasons (landed before this) no longer hold that one.
5. The same observation twice in one reply counts once.
6. The cost is bounded: the view stays within the size the spec states today or a new one it justifies, the sessions with a known later fact come first when the budget does not reach all, and a session with none may be reviewed on a shorter view; the spec says how many tokens a review may gain.
7. The two reviews do not overlap: the spec says which defects the session review looks for and which the artifact review does, and a finding both give is one finding.
8. The stored reviews and sessions let the effect be measured again: a verb or a documented way builds the new view for a stored session without starting a model, so that the operator can repeat the measurement on the same 30 sessions (paid, after the landing). The brief's and the view's digests are recorded with each review from now on.
9. Tests, generic and model-free, each failing at the base: a step whose check failed next; a judge that passed work a later record faults; a session with nothing after it; an observation with a remedy not allowed; a doubled observation; a change larger than the bound; the canary proofs that no text reaches an issue or a pull request.
10. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; each spec stays within 30,720 bytes and 400 lines.
11. The retry context belongs to the retry (#661). For a retried step the view shows the blockers of the judgement that sent that attempt back, matched by unit, item and attempt, never of a later one; when a failed check caused the retry, no judge's blocker is shown as its cause; the section and SRV-B17 agree on whether fix lines are shown. Tests cover the four rows of the table in #661.

The fails-on-the-base proof is made at the landing review.

Version and notes: one note in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json`, next free id at the run's base, for a user; `line` within 25 words and 200 characters.

Verify: the repository's declared commands for the engine (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

## Out of scope

The effort or the model of a review; what files an issue; the artifact review's own brief beyond the line drawn in criterion 7; any workflow package.

Must not run beside: a run that edits `improve/review.py`, `improve/record.py` or `improve/child.py`. It starts after the runs on the review's tools and drops (#655), on defect records and on judge behaviour counts have landed.
