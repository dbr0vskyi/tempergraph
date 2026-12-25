The package declares the rule files it installs, so that a judge and a step are measured with the files they have in a real run (follow-up of `es1`; issues: none filed)

Ready (2026-12-25), small, one run, target 10 USD. PACKAGE, `plugins/temperspec-tgraph` only: no engine source changes.

Start note (operator, 2026-12-25; written by an agent, no decision of the owner is quoted). The engine places in a calibration case's and a step case's workspace the files a package installs into a repository, when the package's manifest declares them (`installed_files`: `case-workspaces.spec.md` CWS, `workflow-package.spec.md` PKG-B13). This package installs its rules with its `setup` step and does not declare them, so its judges are measured without the rules their briefs name. No stop is expected.

Known to bear on it, read before the plan: `plugins/temperspec-tgraph/tempergraph.json`, `rules/*.rule.md` and the templates `setup` installs, the package's specs of setup and of its evals, the engine's `case-workspaces.spec.md` and `judge-calibration.spec.md` (JCL-B32: what a score binds to; read only), `evals/calibration/` and `evals/steps/` (cases that bring rule files of their own).

## Acceptance criteria

1. The manifest declares every file that `setup` installs in a repository for the steps and judges to read, at the path where a run finds it; a test compares the declaration with what `setup` installs and fails when either side has a file the other lacks.
2. A case that brings its own copy of a rule keeps it; the report lists such cases and says for each whether its copy differs from the package's rule and whether that difference is meant. A copy that is only old is removed from the case.
3. The scores that read stale by this are named in the report with the reason word the engine gives; nothing in the package claims that a judge is measured until the operator has measured it again.
4. The package's spec says what is declared and why, with an acceptance criterion a test can decide; ids are numbered on with the spec's own prefix; no test starts a live model session or pins a fixed change note id.

The operator measures the judges again after the landing, with a cap, and compares the results of the same cases with and without the files.

Version and notes: one note in `plugins/temperspec-tgraph/changes/0.11.0.json`, next free id at the run's base, for a user. Generated files are renewed by the declared regeneration if they change.

Verify: the repository's declared commands for this package (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

Must not run beside: a run that edits `tempergraph.json`, `rules/` or `evals/` of the package (`sp1`, `sc1`).
