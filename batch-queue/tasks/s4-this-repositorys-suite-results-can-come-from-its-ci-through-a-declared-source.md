This repository declares an outside source for its whole-suite commands: a small program of its own that asks the repository's CI for the result on exactly the commit a gate judges, so that a run on a small machine need not hold the machine's turn for an hour per suite (issue: #535; first use of the landed outside-results feature)

Ready (2026-12-23), small to medium, one run, target 20 USD. REPOSITORY CONFIGURATION AND ONE SCRIPT, not engine code: `tempergraph.commands.json` (the `outside_sources` declaration), one program under a repository folder for such tools, the CI workflow file if a job must accept the ask, tests of the program with a stand-in for the code host, and documents. The engine and every workflow package stay unchanged; if the engine lacks something this needs, the run stops and states the need in workflow-neutral terms.

Start note (operator, 2026-12-23). The feature this uses is landed and OFF by default (`run.outside_results`); this request does not switch it on anywhere and no test of it reaches a real code host. Whether it is switched on for runs of this repository is the owner's decision after reading the limits below. If a criterion conflicts with an accepted decision record or spec, the run stops and asks, naming it. No other stop is expected.

Known to bear on it, read before the plan: the specs `plugins/tempergraph/docs/specs/outside-command-results.spec.md` (OCR-) and `outside-source-origin.spec.md` (OSO-): what a source is given (the commit and the command asked about, by two named variables), what answer forms it may give, how an answer is tied to the commit and tree, the bound on its time, what it can rely on (the base commit's files in an isolated layout) and what not (anything of the workspace); the guide `running-workflows.guide.md`; `.github/workflows/ci.yml` (its jobs, its `workflow_dispatch` trigger, how the suites are split into shards and Python versions); `tempergraph.commands.json`.

## Measured

- One whole-suite command takes 30 to 67 minutes on the machine the runs use and holds the machine's turn; the same suites run in the repository's CI in about 12 to 20 minutes in parallel shards.
- In 14 runs, 41 turns were first runs of a suite on a changed tree: 22.9 hours of running and 35.1 hours of waiting for the turn.

## Acceptance criteria

1. The repository declares, for each whole-suite command a gate of its runs asks (the suites of the engine and of each workflow package, as `test_file_commands` lists them), one outside source: a program of this repository that is given the commit and the command by the two variables the spec names and answers in the form the spec states. Nothing else is declared and no single-file command gets a source.
2. The program asks the repository's CI for a result on exactly that commit: it finds a finished CI run whose head is that commit, or, when none exists, makes the commit reachable by the CI under a throwaway ref and asks for a run, waits within the bound the engine gives it, and answers passed or failed for the command asked about from the jobs that correspond to that command (the mapping from a command to its jobs is one table in the program, with a test that fails when the CI file gains or loses a suite job the table does not know).
3. It fails safe in every other case and says why by a closed word: no answer in time; the run was cancelled; a job that corresponds to the command is missing, skipped or still running; the CI run's head is another commit; the code host cannot be reached or refuses; the commit is not pushable (no remote, no credentials). In each of these it gives the answer form that makes the engine run the command on the machine, never "passed".
4. A failed suite's answer carries what the engine's answer form allows a person to act on (which job failed; where the form allows it, the failing test names), and nothing else: no log text beyond what the spec's form permits, no token, no user name, no home path.
5. What it leaves behind: a throwaway ref it made is removed when the answer is given or the wait ends, and a test with the stand-in shows the removal also happens after a failure of the ask; it creates no pull request, no issue, no comment, no tag and no release; it pushes nothing but the one commit under the throwaway ref.
6. It needs no credentials of its own: it uses the code-host command-line tool and git remote that the machine already has, reads no credential file, prints no token, and when they are missing it answers by criterion 3.
7. Tests use a stand-in for the code-host tool and git remote (a fake program on a test-made PATH inside the test's own folder, or injected functions) and cover: a finished passing run found; a finished failing run found; no run, then one is asked for and passes; time runs out; a cancelled run; a missing job; a head mismatch; the host unreachable; the throwaway ref removed in each. No test reaches a network.
8. The documents say in plain words: how to switch it on for a run of this repository and that it is off by default; that it works only for a run in a worktree; that a commit pushed for the ask becomes readable by anyone who can read the repository, before any review of it; what it costs (CI minutes per ask); and the stated limits of the feature it rests on (a writer with the same operating-system user outside the workspace can alter the kept layout or the reuse store; the source's environment is the operator's).
9. Every behaviour has a test that fails at the base; the repository's own checks pass (`python .github/check-versions.py`, the CI file still parses, the declaration test of `tempergraph.commands.json`).

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

Version and notes: if the change touches a plugin's shipped content, one note in that plugin's open notes file with the next free id read at the base; if it touches only repository files outside the plugins, no note and no version change, and the report says so.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/<the declaration test files>`, the new program's own test file by the command the repository declares for its folder, `ruff check` on the new files, and `python .github/check-versions.py`.

## Proposed design (not binding)

- `gh run list --commit <sha> --workflow ci.yml` to find a run; `git push origin <sha>:refs/heads/tg-ask/<short sha>` then `gh workflow run ci.yml --ref tg-ask/<short sha>` to ask; `gh run view --json jobs` to read; delete the ref at the end.
- The program in Python with only the standard library, so the isolated layout needs nothing installed.

## Out of scope

Switching the feature on; any engine or package change; a source for single-file commands; other code hosts; changing what the CI runs.

Likely files: `tempergraph.commands.json`, one program and its tests under a repository tools folder, possibly `.github/workflows/ci.yml` (only if a trigger is missing), the guide, the repository's contributing notes.

Must not run beside: a run that edits `tempergraph.commands.json` or the CI workflow file.
