A reading item passes its citation check at the first attempt far more often, because a citation the check can resolve without doubt is accepted and written in full by the check, and the step is told the form once in a way it can follow (loop track; issues: #647, #382)

Ready (2026-12-22), small, one run, target 12 USD. PACKAGE (temperspec), `plugins/temperspec-tgraph`: its reading step's check, prompt and specs. It asks nothing of the engine; where it needs something the engine does not do, it stops and states the need in workflow-neutral terms.

Start note (operator, 2026-12-22). If a criterion conflicts with an accepted decision record or spec, the run stops and asks, naming it. No other stop is expected. The check's purpose stays: no finding of the reading step may rest on a file or lines nobody could open. Nothing here lets such a finding pass.

Known to bear on it, read before the plan: the specs of the reading step and its citation check (the criterion `ts-rdg-cited`), the check's code in `workflow/temperspec/checks.py`, the reading step's prompt, and the tests of the citation check.

## Measured (the engine's event records of ten runs, 2026-12-19 to 2026-12-22)

- Checks of single reading items: 54 failed and 120 passed (31 percent failed); in the two newest runs 20 of 41 failed. Every failure costs one more model session, and five runs in four days stopped or paused for a person because one item spent its retries.
- The failures seen at those pauses were of four forms: a file named by a short path that is not a path from the repository root although exactly one file of the workspace ends with it (`cli/improve.py` for a file several folders down); a line number beyond the end of the file; a file listed as "not read" that exists; a file the task will create or a place searched and not found, written in a code span.
- The step is already handed the check's finding before a retry, and still failed three times in a row on the same item in three runs.

## Acceptance criteria

1. A cited path that is not a path from the repository root but is the ending of exactly one tracked file of the workspace is accepted; the check writes the full path in the finding it passes on, so later steps read full paths. A path that is the ending of no file or of more than one stays a failure, and the failure names the candidates (at most a stated number).
2. A cited line or line range that lies beyond the end of the file stays a failure, and the failure states the file's length (as today); nothing else about lines is loosened.
3. A file listed as "not read" that exists stays a failure. A file the task will create and a place searched and not found stay as the specs state today.
4. The step is told the form before its first attempt in a way a test can see: the prompt carries the rule in at most a stated number of lines and one worked example of each of the four forms above written correctly; it carries no listing of the whole repository.
5. A measure is defined and printed with no model call: for a thread, how many reading-item checks failed and passed at the first attempt; the request's figures above are reproduced by it on the same threads to within the counting rule the spec states. (If a workflow package cannot add such a reading verb, the run states the need in workflow-neutral terms and delivers the count as a documented one-line use of an existing engine verb instead.)
6. No finding that the old check failed for a file or lines nobody could open passes the new check: the test set holds each old failing form and shows it still fails, except the unique-ending case of criterion 1.
7. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide and a test that fails at the base; no test starts a live model session or pins a fixed change note id.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

Version and notes: the integration branch holds the unreleased temperspec 0.10.0; one note in `plugins/temperspec-tgraph/changes/0.10.0.json`, next free id read at the run's base, written for a user (fewer repeated reading sessions and fewer stops at the reading step).

Verify: `cd plugins/temperspec-tgraph && python -m pytest` and `cd plugins/temperspec-tgraph && ruff check .`; when a spec is edited, the spec-form and spec-budget test files of the package.

## Proposed design (not binding)

- Resolve by `git ls-files` once per check; a unique suffix match on path components, never on part of a name.

## Out of scope

The engine's pause for a spent item (exists); the judge's readers; any other step's check.

After landing (operator): record the fix for the two fingerprints and compare the first-attempt failure share over the next ten runs with 31 percent.

Likely files: `workflow/temperspec/checks.py`, the reading step's prompt, its spec, tests, one change note.

Must not run beside: a run that edits the reading step's check or prompt.
