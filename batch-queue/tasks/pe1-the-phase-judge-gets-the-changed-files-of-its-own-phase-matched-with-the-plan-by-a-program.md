The judge of a phase gets the files that its own phase changed, each already matched with the plan's row by a program, so that a long run is not stopped because a list was cut from the evidence (found on 2026-12-25; issues: none filed)

Ready (2026-12-25), small, one run, target 12 USD. PACKAGE, `plugins/temperspec-tgraph` only: no engine source changes.

Start note (operator, 2026-12-25; written by an agent, no decision of the owner is quoted). In a run with eight phases the third phase was blocked three times in a row and paused, though its work was right: the evidence lists every path changed since the FIRST phase began, the engine cuts evidence that is too long in the middle, and the judge rightly said that it could not match the part it did not see (about 4,000 characters). The operator matched all 35 paths with the plan's file column by a short program: each stood in a row. The question the criterion asks is one a program can answer; what is left for the judge is whether a change inside a named file goes beyond its row. No stop is expected.

Known to bear on it, read before the plan: the package's specs of the phase step and its check, `judges/phase.md` (`ts-phs-scope`), `outcome.json` (its scale), `workflow/temperspec/checks.py` (the phase check: how it knows the paths since the unit was entered and since the item began; the plan's rows with their files), `specfmt.py` (`parse_plan`), the engine's `check-contract-and-command-runs.spec.md` and `judge-and-verdict.spec.md` (what evidence is cut and how: read only).

## Acceptance criteria

1. The phase check matches, with no model call, every path the phase changed (its own commit or commits, an amended or repeated attempt included) with the file column of the plan's rows, and its evidence says: the paths in a row of this phase, the paths in a row of another phase with that phase named, and the paths in no row. A path in no row that the report does not name under its deviations fails the check with its name; a generated file is matched by the repository's declaration.
2. The paths of earlier phases are not listed again: one line gives their number and says that their own gates settled them.
3. The judge's criterion asks only what a program cannot see: whether a change inside a named file goes beyond what its row asks. The brief says that the matching of paths is settled by the check.
4. The evidence of a phase of 40 changed files stays whole under the engine's limit; when it would not, the check shortens it itself, names first what is not settled, and says what it left out and that it is settled.
5. The same question at the code gate, which lists the paths of all phases, is answered the same way.
6. Tests in the package's suite, each failing at the base: a third phase after two with thirty files; a path in no row; a path of a later phase's row; a generated file; an evidence text that would be cut. No test starts a live model session or pins a fixed change note id.
7. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with the spec's own prefix; each spec stays within 30,720 bytes and 400 lines.

The fails-on-the-base proof is made at the landing review.

Version and notes: one note in `plugins/temperspec-tgraph/changes/0.11.0.json`, next free id at the run's base, for a user: a long run is no longer stopped because the list of changed files was too long for its reviewer. Generated files are renewed by the declared regeneration if they change.

Verify: the repository's declared commands for this package (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

Must not run beside: a run that edits the package's `checks.py` or `judges/phase.md`.
