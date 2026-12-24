# Hand-off: ck1

## Problem

A stored command run is keyed on the content of the tree and on no history, so a command that reads a commit can be answered with the verdict of another commit: a preview made before the step's work was committed judged the old commit, and the gate reused that verdict. The task ties such a command to the commits it reads, keeps every other command's reuse as it is, and keeps a preview's run on uncommitted work away from the gate.

## Gaps closed

- G1: `plugins/tempergraph/docs/adr/a-command-that-reads-a-commit-is-keyed-on-that-commit.adr.md` (new, proposed; the keyed record gains its pointer line); `plugins/tempergraph/docs/specs/command-run-reuse.spec.md` (CRR-B1)
- G2: the same record (the record on left-out paths gains its pointer line); CRR-B1, CRR-B2
- G3: the same record (the record on the base gains its pointer line); CHK-B20, CRO-B5, CRR-B16
- G4: CRR-B1, CRR-B12, CRR-B13 (CRR-AC10, CRR-AC11)
- G5: CRR-B14 (the declaration), CRR-B15 (what stays unrecognised) (CRR-AC12, CRR-AC13); CHK-B11 needs no change, since the list declares no command
- G6: CRR-B18, CRR-B19 (CRR-AC16, CRR-AC17); CHK-B13, CHK-B17, CHK-AC6, CHK-AC12
- G7: CHK-B20, CRO-B5, CRO-AC5, CRR-B16 (CRR-AC14)
- G8: CRR-B1: the key holds the commits and nothing else differs, so a row whose key holds none is another key (CRR-AC18)
- G9: OCR-B10, OCR-B12, OCR-AC8, OCR-AC14
- G10: KIL-B10, KIL-AC7

## Uncertainties closed

- U1: Assumed: the field is `history_commands`, a list of plain-word prefixes matched as `long_commands` are, on whole words after a leading `cd <folder> &&` (TRN-B27; `plugins/tempergraph/engine/src/tempergraph/run/commands.py`, lines 178-180). No document names a field. If wrong: the field is renamed before release, one line of CRR-B14 and of the guide
- U2: Assumed: read from the copy of the file in the workspace and from the copy the base commit holds, either one tying (CRR-B14), so no edit made in a run switches off a tie the base declares; `long_commands` is read from the workspace (TRN-B27) and an outside source from the base alone (OSO-B1). If wrong: one of the two reads is dropped, and either a declaration added in a run waits for the merge or a step can switch a tie off
- U3: Assumed: each word after the program, and the text after a word's first `=`, is read as git reads it, as a revision or as the revision that `:<path>`, `^!`, `^@`, `^-`, `^{type}` or a leading `^` is written on; a range needs one written end (CRR-B12, CRR-B13). An annotated tag gives its commit, a tree or blob id names none, a short hex word names a commit when git reads it so, and a path that is also a branch ties. If wrong: a missed form leaves a stale result, a needless tie costs one more run
- U4: Assumed: the preview's run is still recorded, as every finished command's is (KIL-B22), and never answers a gate (CRR-B18); a preview on a clean workspace is reused by the gate as before. If wrong: a gate takes a verdict measured before the work, or loses a run it could have taken
- U5: Assumed: the work is not committed when the workspace is not clean as CHK-B10 says (a tracked change or an untracked file outside the state root), in a run in place too; outside git no word names a commit. If wrong: the preview says its line too often or not at all
- U6: Assumed: every tied command, by a word or by a declaration, also one that names only a fixed commit id; a run at the base runs in a clean checkout and is not concerned (CRR-B18, CRR-B19). If wrong: one extra run at the gate for a command whose commits the step's commit cannot move
- U7: Answered: the base checkout is a shared clone detached at the base commit, so `HEAD` there is the base commit and `origin/<branch>` is the repository's branch of that name (`plugins/tempergraph/engine/src/tempergraph/git.py`, lines 388-400); a stored run at the base is looked up before any checkout is made (`plugins/tempergraph/engine/src/tempergraph/run/checks.py`, lines 483-487). CRR-B16 states the key
- U8: Answered: a stored outside answer and a run alone hold no commit of a named ref, only `commit_asked`, which no lookup matches on (`plugins/tempergraph/engine/src/tempergraph/run/checks.py`, lines 892-929 and 718-727). So the commits go into the key (CRR-B1) and the run alone matches on them (KIL-B10)
- U9: Assumed: outside git no word names a commit and reuse is as today; a declared command where `HEAD` names no commit has none to tie to; when git fails in a repository nothing is reused for the call (CRR-B17). If wrong: an extra run, or, had it reused, a stale verdict

## Changed documents

- `plugins/tempergraph/docs/adr/a-command-that-reads-a-commit-is-keyed-on-that-commit.adr.md`: new
- `plugins/tempergraph/docs/adr/a-stored-command-run-is-keyed-on-the-trees-content.adr.md`: one pointer line
- `plugins/tempergraph/docs/adr/a-stored-command-run-leaves-out-the-paths-a-check-names.adr.md`: one pointer line
- `plugins/tempergraph/docs/adr/a-result-at-the-base-commit-is-shared-by-the-units-of-a-thread.adr.md`: one pointer line
- `plugins/tempergraph/docs/specs/command-run-reuse.spec.md`: Purpose, Depends on, Does not own, CRR-B1, a scenario of CRR-B2, CRR-B12 to CRR-B19, CRR-AC1, CRR-AC10 to CRR-AC18
- `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`: CHK-B5, CHK-B13, CHK-B17, CHK-B20, CHK-AC6, CHK-AC12, a row of Depends on
- `plugins/tempergraph/docs/specs/command-run-overlay.spec.md`: CRO-B5, CRO-AC5, a row of Depends on
- `plugins/tempergraph/docs/specs/killed-commands.spec.md`: KIL-B10, a scenario, KIL-AC7, a row of Depends on
- `plugins/tempergraph/docs/specs/outside-command-results.spec.md`: OCR-B10, OCR-B12, a scenario, OCR-AC8, OCR-AC14
- `plugins/temperspec-tgraph/docs/specs/code.spec.md`: ts-code-reuse, ts-code-spend, ts-code-session
- `plugins/temperspec-tgraph/docs/specs/verification-commands.spec.md`: VCG-B2, a scenario of VCG-B1, VCG-AC1, VCG-AC2, a row of Depends on
- `plugins/temperspec-tgraph/docs/specs/outcome-gate.spec.md`: OGT-B17
- `plugins/temperspec-tgraph/docs/specs/proving-tests-at-the-base.spec.md`: PTB-B10

The four workflow-package specs promise a reuse that a commit-reading command does not get; each line is limited to the commands, or the commits, for which it stays true. No package version changes (only its docs changed).

## Decisions

- G1: answered a
- G2: answered a
- G3: answered a
- The three were answered by an operating agent, not by the owner, and the new record is proposed. Its form is the one the review of the previous attempt set: it stands beside the three accepted records, each gains one pointer line, and none is replaced. The reading taken is that of a boundary: those records rest on a result depending on the tree alone, and the keyed one left a command that reads history to a caller that asks for no reuse. A reader who holds that "the commit is no part of the key" is a rule the new record changes would ask for a replacement under `decision.rule.md`

## Architectural behaviours

- EWB-B2: met. The new field and words are the engine's own; no package identifier is named, and fixtures are the tests' own
- EWB-B6: met. Each rule is stated without a workflow and serves any check that asks for a command
- EWB-B7: met. Any check can ask for a command that reads history, so the mechanism is in the engine's specs

## Inferred behaviours

- CRR-B14, the reading of the base commit's copy of the file: a neighbouring spec (OSO-B1) reads an integrity declaration there
- CRR-B16, that the commits at the base are those the checkout reads: read in `plugins/tempergraph/engine/src/tempergraph/git.py` (lines 388-400)
- CRR-B17: from U9; no code or spec states it
- OGT-B17, ts-code-spend and PTB-B10, "while the commits its words name stand": follow from CRR-B16, which no criterion names for a package's base runs

## Open questions

- None

## Left to the plan

- U10: how git is asked about many words without a process for each (for example names on standard input); a word is data, never an option of git (SEC-B4, SEC-B7)
- How a failed question to git is told from a word that names nothing (CRR-B17)
- How the base checkout's reading of names is known before the lookup, with no checkout made on a hit (in a clone, `origin/<branch>` is the repository's local branch, tags come over and only its head branch is local)
- A run alone carries the commits it was tied to through `alone_runs`, so KIL-B10 can compare them
- How a preview's row is marked: a finished run's row holds no preview mark today, only a killed one does
- TRS-B7's `tree_moved` also reports a commit moved during a wait for the turn
- Whether `run --check` warns on a dropped or misspelled `history_commands` entry, as it does for `long_commands`, and a limit on the list's length
- A ref that moves while a check runs, between the key and the command's own read
- A command folder inside a nested repository or a submodule (CRR-B12 asks in that folder)
- Words that equal a ref name by chance tie a command and cost one more run
- Upgrade: one extra run for each tied command whose stored rows hold no commit
- The default resolver refuses `~`, `{`, `}` and `!` in a command text, so a test of `HEAD~1`, `HEAD^{tree}` or `HEAD^!` needs another way in
- The preview's line is printed for tied calls that ask for no reuse too (CRR-B19), so the tie is found for them
- The guide's one sentence (criterion 2), near the `long_commands` paragraph of `plugins/tempergraph/docs/guides/running-workflows.guide.md`
- The `fixed` change note in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json`
- Whether this repository's `tempergraph.commands.json` declares a history command of its own

## Reach

- `plugins/tempergraph/engine/src/tempergraph/run/outside.py` (lines 103-125, 135-206): ties an outside answer to the tree, takes the key before and after, and hands that key to the store
- `plugins/tempergraph/engine/src/tempergraph/run/selfcheck.py` (lines 110-156): runs the gate's check as the preview and prints its lines
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 1955-1982, 2158-2172): keeps the runs alone in the attempt's state and builds the check's context
- `plugins/tempergraph/engine/src/tempergraph/run/check_worker.py` (lines 50-119): carries the context, the runs alone included, to the check's process
- `plugins/tempergraph/engine/src/tempergraph/git.py` (lines 16-45, 388-400): the git reader and the base checkout
- `plugins/tempergraph/engine/src/tempergraph/security/launch.py` (lines 11-25): the git launch and the characters a command text may not hold

## Reading list

- `plugins/tempergraph/docs/specs/command-run-reuse.spec.md` (CRR-B1, CRR-B12 to CRR-B19, CRR-AC10 to CRR-AC18): the behaviours to build and their criteria
- `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md` (CHK-B13, CHK-B17, CHK-B20, CHK-AC12): reuse, the preview and the key at the base
- `plugins/tempergraph/docs/specs/command-run-overlay.spec.md` (CRO-B5): the key with laid files
- `plugins/tempergraph/docs/specs/killed-commands.spec.md` (KIL-B10, KIL-AC7): the run alone that answers a later check
- `plugins/tempergraph/docs/specs/outside-command-results.spec.md` (OCR-B10, OCR-B12, OCR-AC14): the outside answer's tie
- `plugins/tempergraph/docs/adr/a-command-that-reads-a-commit-is-keyed-on-that-commit.adr.md` (lines 39-103): the options, the reasons and the risks
- `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (lines 221-530, 718-727, 810-929, 1005-1054, 1066-1129): run, the keys, the store and the run alone
- `plugins/tempergraph/engine/src/tempergraph/run/commands.py` (lines 36-106, 178-180, 414-440): the commands file and how a command text resolves
- `plugins/tempergraph/engine/src/tempergraph/run/outside.py` (lines 135-206): where an answer's key is made
- `plugins/tempergraph/engine/src/tempergraph/run/selfcheck.py` (lines 110-156): where the preview's line is printed
- `plugins/tempergraph/engine/src/tempergraph/git.py` (lines 16-45, 99-103, 388-400): how git is asked and what the base checkout is
- `plugins/tempergraph/engine/tests/test_check_at_base.py` (lines 68-82, 125-142): the tests of the key at the base
- `plugins/tempergraph/docs/guides/running-workflows.guide.md` (lines 89-103): where the guide sentence goes
