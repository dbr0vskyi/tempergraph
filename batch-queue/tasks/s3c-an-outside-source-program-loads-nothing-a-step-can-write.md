With outside results switched on, the program that gives an outside answer loads and reads nothing that a step can write during the run (issue: #535; completes the unlanded slices s3 and s3b)

Ready (2026-12-22), small to standard, target 12 USD. ENGINE only (`plugins/tempergraph`). BASE of this run is the side branch `land/s3b` (head 841e53465), not the integration branch: the unlanded feature (outside sources, switch `run.outside_results`, declaration and program read from the base commit, three review fixes) is already there and this run closes its one remaining blocking defect. The engine names no workflow, unit or criterion of a package, no code host and no CI product.

Quality bar, verbatim: "A gate never passes on a command that did not run on the tree it judges, and nothing a step can write decides where a result comes from."

If a criterion conflicts with an accepted decision record or spec, name it and its stated reason in the report and decide by this rule: the stricter reading that keeps the quality bar wins and is recorded in the report. Only where an accepted decision RECORD's body would have to change does the run stop and ask; a changed record takes the form "a new record, pointer in the old one". No other stop is expected.

Known to bear on it, read before the plan: the specs of the feature on the base (ids OSO-, OCR- and their neighbours under `plugins/tempergraph/docs/specs/`), the code that starts a source program and the code that compares it with the base, `git.base_checkout`, and the test files `tests/test_outside_*.py`.

## Need (found by the second landing review, reproduced)

The engine compares the bytes of the files named in the declared command with the base commit, but starts the program in the workspace. Whatever the program loads from there is the step's to write. Reproduced: the base holds a source `fake.py` that imports a standard-library module and a declaration `python3 fake.py`; a step adds one file with that module's name to the workspace (committed, or uncommitted and hidden by the repository's local exclude file); the gate's command is then "answered" as passed by the step's file, the real command runs zero times on the machine, the declared program is byte-identical to the base and the record shows no difference. The same holds for any file the program reads by a relative path.

## Acceptance criteria

1. With the switch on, a source program is started so that no file a step wrote or changed in the workspace, committed, staged, unstaged, ignored or excluded, is loaded, imported, executed or read by it through the program's start folder, a relative path or the interpreter's search path. The reproduced case above is a test that fails at the base and passes: the gate's command runs on the machine and the record's word says why the source was not used, or the source runs untouched by the step's file and gives the base's answer; either is acceptable, a forged answer is not.
2. The same holds for a file of the base that a step changed and the program reads but the command does not name (a helper module, a data file), and for a compiled-cache file a step planted beside the program.
3. What the program may still learn of the run is stated in the spec as a closed list (as today: the commit and the command asked about, by the named variables) and nothing else of the workspace is handed to it.
4. A source program outside the repository (an absolute first word, as the base already allows) keeps working, and the spec says in one sentence that such a program is the operator's own and is not compared.
5. Where the engine cannot give that isolation (no base commit, no git, the base's files cannot be laid out), the source is not used, the command runs on the machine, and the record holds a closed word for it.
6. The cost stays small: the files of the base are laid out at most once per run and base commit, not once per command; the spec states where they are kept and when they are removed; nothing is written into the workspace or the repository's history.
7. The record of a gate command shows whether the source ran isolated, by a closed word, and no text of a file.
8. The feature's skill text and command reference say in plain words what a source program can rely on (the base commit's files, the two variables) and what it cannot (anything of the workspace).
9. Every behaviour added or changed has a spec behaviour with an acceptance criterion a test can decide and a test that fails at the base; no existing assertion of `tests/test_outside_*.py` is weakened (a changed one is listed in the report with its reason); no test starts a live model session, calls a code host or pins a fixed change note id.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

Version and notes: the feature's note is `E0.13.0-4` in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json` on the base; extend that note (kind `added`, written for a user: what they can now do and what protects them), add no second one.

Verify: the repository's declared commands for the engine (`tempergraph.commands.json`).

## Proposed design (not binding)

- Start the source in a checkout of the base commit kept under the state root (the engine has a base checkout helper), with the start folder there and no workspace path in its environment.
- Rejected as the only protection: asking the declaration to use an interpreter's isolating option; it protects one interpreter and depends on the declarer.

## Out of scope

The wider weakness that the engine reads the repository's `commands` from the workspace; the first real source and any CI script (the next request); an attacker who controls the engine process's own environment or the repository's object store.

Likely files: the source runner and resolver of the outside feature, its specs, `tests/test_outside_*.py` (new file for the isolation), the skill text, the command reference, the note.

Must not run beside: a run that edits the outside feature's files.
