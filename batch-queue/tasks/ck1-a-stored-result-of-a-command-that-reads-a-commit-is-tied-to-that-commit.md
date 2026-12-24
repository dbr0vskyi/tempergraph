A stored result of a command that reads a commit is tied to that commit, so that a gate never takes a verdict on the commit before the change for a verdict on the change (found on a live run, 2026-12-24; issues: none filed)

Ready (2026-12-24), small, one run, target 15 USD. ENGINE (generic), `plugins/tempergraph`: no workflow, unit or criterion of a package is named in source or tests; fixtures are made by the tests.

Start note (operator, 2026-12-24). The engine reuses a command's stored result while the content of the tree is unchanged; the key holds no history on purpose, so that a commit of unchanged content reuses the result (CHK-B12, CHK-B13, CRR-B1 to B4 and the scenario on files committed later). That is right for a command that reads files and wrong for one that reads the repository's history. Spec first; the rule "no history" gets its exception, everything else of the reuse stays. If a criterion conflicts with an accepted decision record (search the records on stored command runs), the run stops and asks, naming the record.

Known to bear on it: `check-contract-and-command-runs.spec.md` (CHK-B12, B13), `command-run-reuse.spec.md`, `outside-command-results.spec.md` (the tie of an outside answer to a commit), the preview of a step's own check, the decision records on stored command runs, the code `run/checks.py` (`reuse_key`, `_tree_files`, `_stored`), `run/commands.py`.

## Measured (a live run, 2026-12-23 and 24)

- A plan's verification named a repository command with `--head HEAD`. The step fixed the file the command complains about, asked for its preview before the engine committed its work, and the command judged the old commit: exit 1. The step's work was then committed. An hour and a half later the gate asked for the same command: the tree was the same, the stored exit 1 was reused, and the run stopped. On the committed head the command exits 0.
- The other direction is the dangerous one and follows from the same key: a command that passes on the old commit in the preview is reused as passed for the new commit, whatever that commit breaks.

## Acceptance criteria

1. A command whose arguments name a commit of the repository (HEAD in any of its spellings, a branch, a tag, a remote ref, a range, a commit id) has in its key the commit each of them stands for at the time of the call; a call after any of them moved runs again. How a name is recognised as a commit is stated: by asking the repository, not by a list of words; a name that is no commit changes nothing.
2. A command can read history without naming it. A repository can say so for a command prefix in `tempergraph.commands.json`; its results are tied to HEAD. The spec names the ways a command is recognised, says what stays unrecognised, and the guide says it in one sentence.
3. A preview of such a command, made while the step's work is not committed, says that it judged the commit before the work, and the gate never takes it.
4. A command that reads files only is reused exactly as today, also after a commit of unchanged content.
5. A stored row written before this change is never returned for a command of criterion 1 or 2.
6. An outside answer keeps its own tie; the two rules do not contradict each other.
7. Tests, model-free, each failing at the base: a preview that fails on the old commit and a gate that passes; a preview that PASSES on the old commit and a gate that fails; a moved remote ref; a range; a declared prefix; a file-reading command after a commit (reused); an old row. No test pins a fixed change note id.
8. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide.

The fails-on-the-base proof is made at the landing review.

Version and notes: one note of kind `fixed` in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json`, next free id at the run's base, for a user; `line` within 25 words and 200 characters.

Verify: the repository's declared commands for the engine (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

## Out of scope

Calling a failure environmental because the base fails with the same exit code though with other messages (a package's rule, its own request); which commands a plan names.

Must not run beside: a run that edits `run/checks.py` or `run/commands.py`.
