# A command's result may come from a declared outside source only when it is tied to the tree

Stands beside [`a-stored-command-run-is-keyed-on-the-trees-content`](a-stored-command-run-is-keyed-on-the-trees-content.adr.md), which keys a stored command run on the tree's content; this record decides when an outside program's answer may take the place of a run on the machine and be stored under that key, and leaves that record's key and rule as they are.

## Context

A gate's check that runs a repository's full suite holds the machine's one command turn for the whole suite, so each attempt waits behind the suites of other runs ([TRN-B1](../specs/command-turns.spec.md)). Another machine may give the same result sooner, but the engine can use it only if it never trusts an outside answer for a tree the answer was not made for. This record decides what makes an answer count, among it which commit the answer may name; it does not replace [the keyed record](a-stored-command-run-is-keyed-on-the-trees-content.adr.md). The behaviours are in [`outside-command-results.spec.md`](../specs/outside-command-results.spec.md).

## Current state

- A stored run's key is a digest of the command and of the tree's content outside the state root and the paths a call leaves out (CRR-B1, CRR-B2).
- A call with reuse looks up a stored run and, finding none, takes the machine's turn for a long command and starts it; the source is asked between the two (`plugins/tempergraph/engine/src/tempergraph/run/checks.py`, `_run_here`, lines 298-384).
- The keyed record turned down git's tree object made from a temporary index, because a check must write nothing but command runs ([the keyed record](a-stored-command-run-is-keyed-on-the-trees-content.adr.md), option B).
- A repository declares commands and long commands in `tempergraph.commands.json` (CHK-B11, TRN-B27), and a command starts at one launch site (SEC-B7, CHK-B12).
- The engine tells whether a commit exists, and which paths differ between two commits, by git reads (`plugins/tempergraph/engine/src/tempergraph/git.py`, lines 244-252 and 366-375).
- The first build of the tie checks an answer's commit against the repository and the workspace's tree and never against the commit the source was asked about (`plugins/tempergraph/engine/src/tempergraph/run/outside.py`, lines 100-120; finding 1 of `docs/tasks/s3.review.md`).

## Forces

- C1 (constraint): An outside answer never makes a gate pass for a tree it was not made for. Source: acceptance criteria 4 and 5 of `batch-queue/tasks/s3-a-gate-command-takes-its-result-from-a-declared-outside-source-only-when-it-is-tied-to-the-tree.md`
- C2 (constraint): A check changes nothing but command runs, so the tie writes no object, ref or file. Source: the keyed record, option B; the Purpose of `check-contract-and-command-runs.spec.md`
- C3 (constraint): A repository or run that declares no source, matches no prefix or does not switch outside results on behaves as it did before. Source: acceptance criterion 1 of the same task
- C4 (constraint): The engine names no workflow, code host or pipeline and starts the source at the existing launch site. Source: EWB-B2 and EWB-B6; SEC-B7
- C5 (constraint): A source that does not answer never makes a gate pass, never raises the check and never carries it past its limit. Source: acceptance criterion 6 of the same task; CHK-B15 and CHK-B16
- C6 (constraint): An answer that names a commit other than the one the engine asked about is never used. Source: acceptance criterion 4(a) of the same task; the owner's answer on the commit an answer may name (option a, 2026-12-18)
- F1: The machine's turn is not held for a whole suite when an outside machine can give the result.
- F2: An answer made for the same tree under another commit (an amended commit, or a commit of only the files a check leaves out) keeps its saving.
- F3: A re-run of a gate gets the same result for the same tree without asking the source (OVR-B7).
- F4: What answered, for which commit and in how many seconds can be read afterwards.

## Options considered

### A. Ask about the head commit and use only an answer that names it (chosen)

How it works: the engine asks only for a clean workspace at a commit and hands the source the head commit. It uses an answer only when it names the command asked, is finished with an exit code, names exactly the commit handed (one whose tree equals the workspace's outside the paths the call leaves out) and no file changed meanwhile; a used answer is stored under the key of the tree, and every other case runs on the machine.
For: only what git shows and what the engine handed out is trusted (C1, C6), nothing is written (C2, C3), the stored answer is the re-run's result (F3), the entry names source and commit (F4), the saving is taken whenever the answer is tied (F1). Against: an answer for an amended commit's predecessor, or for a commit of only left-out files, is lost (F2); an unclean workspace never uses a source (F1).

### B. Use an answer that names any commit whose tree ties

How it works: use an answer when the commit it names is one the repository holds whose tree equals the workspace's outside the paths the call leaves out, whichever commit was asked.
For: an amended or notes-only commit keeps its answer (F1, F2). Against: breaks C6.

### C. Take the source's answer as given

How it works: return what a declared source says. Against: breaks C1 and C5.

### D. Keep every command on the machine

How it works: no source; nothing changes. For: C1 to C6 hold with nothing built. Against: the turn is held for each suite (F1).

## Decision

We will take option A: a command's result may come from an outside source that the repository declares for a command prefix and the operator switches on for a run, only when the answer names the commit the engine asked about and that commit is tied to the tree the check judges by git reads; every other case runs the command on the machine.

## Decision rationale

- C1 and C2 are met by the tie to the tree, the clean workspace and the check that no file changed meanwhile: git reads and the key's digest write nothing. C3 is met: with no declaration, matching prefix or setting, no source starts and no field is added. C4 is met: nothing names a workflow, host or pipeline, and the source starts where a check's commands start.
- C5 is met: a failing source is ended at its bound, counted against the check's limit, and the command runs on the machine. C6 is met: the answer must name the commit handed to the source, and any other commit gets the word `other commit` and runs the command on the machine.
- F1 is met whenever an answer names the head commit and ties, and given up for an unclean workspace. F2 is given up on the owner's answer: an answer for another commit, also one with the same tree, costs a run on the machine and never a wrong result. F3 and F4 are met: the stored answer returns for the same tree content, and the entry names the source, the commit asked, a word of a closed list and the seconds reported.

## Consequences

- A check can take a suite's result from outside the machine without holding the turn, and falls back to the machine for any answer it cannot tie.
- A source's answer is no record of how long a command takes on the machine; the machine's own run after a source gave no answer is read and reused as any run of the machine.
- A source that can answer only for a commit other than the head commit gives no saving; each answer it gives reads `other commit`.
- A command whose recorded need is as long as the seconds left of the check's limit is never asked, and a workspace with uncommitted changes never takes an outside result.

## Risks

- A result rests on a file git ignores that the outside machine lacked. Limited by: the repository declares a source per prefix by its own choice, and a stored local run has the same limit. Noticed by: `source` on the entry of a command whose result differs from a local run's on the same tree.
- A source reports a suite other than the command asked. Limited by: the engine claims nothing about what a source ran and records which source answered. Noticed by: `source` and `reported_s` on the entry.
- A source that never answers takes seconds the check has to spare. Limited by: the bound is counted against the check's limit and leaves the recorded need. Noticed by: `outside_result` `unavailable` on the entries.
- A source answers for an earlier build whose tree ties, so every call falls back. Limited by: only the saving is lost. Noticed by: `other commit` on the entries.

## Assumptions

- A1: the source starts at the existing check launch site and needs no new site. Check: the source-scan test of SEC-B7 passes. If wrong: a new launch site needs a security spec change and an owner decision.
- A2: the commit asked is the head commit alone, so the room the owner's answer leaves (any commit whose tree ties) is not used. Check: `commit_asked` on the entries equals the workspace's head commit. If wrong: a source that knows only an earlier commit never saves a run, and a later record chooses how the engine finds that commit.
- A3: a run a source answered reads `reused` true on its first return, so a package that counts starts by `reused` counts none for it. Check: that package's own tests. If wrong: a package counts an answer as a started command and its gate arithmetic changes.
- A4: a command with no recorded duration is asked with the declared bound counted against the check's seconds. Check: a fixture with no recorded duration and a source that never answers. If wrong: the first call of each command goes to the machine.

## Revisit when

A `check` entry shows `answered` for a command whose run on the machine on the same tree gives another result.
A person asks that a workspace with uncommitted changes take an outside result.
A person asks that an answer for another commit with the same tree be used.
