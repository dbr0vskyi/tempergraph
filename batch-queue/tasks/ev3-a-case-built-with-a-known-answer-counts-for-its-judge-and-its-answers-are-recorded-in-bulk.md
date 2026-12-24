A case built with a known answer counts for its judge once its answer is recorded, and a package's answers are recorded in one go instead of one criterion at a time (second build slice of the evidence rules; owner's decision of 2026-12-23; issues: none filed)

Ready (2026-12-24), medium, one run, target 30 USD. ENGINE (generic), `plugins/tempergraph`, with the answers of the shipped packages recorded in a commit of its own at the end.

Start note (operator, 2026-12-24). The specification is on trunk: `built-calibration-cases.spec.md` (JCL-B27 to B31), `judge-evidence.spec.md` (JEV-B10, B17), `judge-calibration.spec.md`, `label-proposals-and-bulk-confirmation.spec.md` (LPC-B3), `proposal-case-isolation.spec.md` (PCI-B15), and the hand-off `docs/tasks/ev1.handoff.md`. A `seed` block is an author's note and no built answer. The first slice (evidence from real runs) has landed before this one. Spec first where the bulk way needs a behaviour.

## Measured (2026-12-23 and 24)

- The three shipped packages hold about 150 cases built with a known answer in their `seed` blocks; none counts for any figure.
- 74 pairs of a criterion and a case of one package were graded twice by the real judges: 67 as expected both times. Of the 7 others 5 were faults of the case and none of a sound case misread: a recorded answer must be checked against the case before it counts.

## Acceptance criteria

1. JCL-B28 to B31, JEV-B10, JEV-B17, LPC-B3, PCI-B15 and what depends on them are built, each proved by the acceptance criterion the specs give it.
2. `evals answer` records one built answer as specified, by a person or an agent, with who and what set it.
3. A bulk way reads every `seed` block of a package, or of one gate, and records as built answers those that meet every condition of JEV-B10 as they stand; for every other it prints one line with the criterion, the case and the condition that fails (no path of the fixture in the reason, a criterion renamed, a fixture changed since), and records nothing for it. It never invents or edits a reason. It is shown first (`--dry-run`) and says how many would count.
4. A built answer that the judge has graded differently twice is no reason to change it: the listing marks it as disputed, with its case, so that somebody reads the case; the answer keeps counting.
5. The shipped packages' cases get their answers through criterion 3 in the last phase, with reasons completed where the only failing condition is a missing path (the path of the file that shows it, looked up in the fixture); how many count, how many do not and why stands in the report. No expected grade is changed.
6. Tests, generic and model-free, each failing at the base; no live model session in a test. After the landing the operator scores the judges on these cases (paid).

The fails-on-the-base proof is made at the landing review.

Version and notes: one note in the engine's `0.13.0.json` and one in each package whose files change, next free ids at the run's base; generated files renewed by the declared regeneration.

Verify: the repository's declared commands for the folders the change touches, and `python .github/check-versions.py --base origin/main --head HEAD`.

Must not run beside: a run that edits `improve/calibration.py`, `improve/suites.py` or a package's `evals/calibration/`.
