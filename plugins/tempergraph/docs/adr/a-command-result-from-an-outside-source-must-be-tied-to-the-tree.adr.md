# A command's result may come from a declared outside source only when it is tied to the tree

Stands beside [`a-stored-command-run-is-keyed-on-the-trees-content`](a-stored-command-run-is-keyed-on-the-trees-content.adr.md), which keys a stored command run on the tree's content; this record decides when an outside program's answer may take the place of a run on the machine and be stored under that key, and leaves that record's key and rule as they are.

## Context

A gate's check that runs a repository's full suite holds the machine's one command turn for the whole suite, so each attempt waits behind the suites of other runs ([TRN-B1](../specs/command-turns.spec.md)). A repository may be able to have the same suite run on another machine in less time, but the engine can use that only if it never trusts an outside answer for a tree the answer was not made for. This record decides what makes an answer count. It stands beside [the keyed record](a-stored-command-run-is-keyed-on-the-trees-content.adr.md) and does not replace it: that record's key and rule hold, and an answer that is tied to the tree is stored under that key. The behaviours are in [`outside-command-results.spec.md`](../specs/outside-command-results.spec.md).

## Current state

- A stored run's key is a digest of the argument list, working folder, program, Python path, the paths left out and each file of the tree outside the state root (CRR-B1, CRR-B2).
- A call with reuse looks up a stored run, then takes the machine's turn for a long command and starts it (`plugins/tempergraph/engine/src/tempergraph/run/checks.py`, lines 296-350).
- The keyed record turned down git's tree object made from a temporary index, because a check must write nothing but command runs ([the keyed record](a-stored-command-run-is-keyed-on-the-trees-content.adr.md), option B).
- A repository declares commands and long commands in `tempergraph.commands.json` (CHK-B11, TRN-B27), and a command starts at one launch site with list argv, no shell and no credentials (SEC-B7, CHK-B12).
- A finished command leaves a row that is read for what is long and for the seconds a command is given (KIL-B22, TRN-B25, CLRD-B2), and a run returned as reused gives back the seconds its limit moved by (CLRD-B4).
- The engine tells whether a commit exists, and which paths differ between two commits, by git reads (`plugins/tempergraph/engine/src/tempergraph/git.py`, lines 244-252 and 312-321).

## Forces

- C1 (constraint): An outside answer never makes a gate pass for a tree it was not made for. Source: acceptance criteria 4 and 5 of `batch-queue/tasks/s3-a-gate-command-takes-its-result-from-a-declared-outside-source-only-when-it-is-tied-to-the-tree.md`
- C2 (constraint): A check changes nothing but command runs, so the tie writes no object, ref or file. Source: the keyed record, option B; the Purpose of `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`
- C3 (constraint): A repository or run that declares no source, matches no prefix or does not switch outside results on behaves as it did before. Source: acceptance criterion 1 of the same task
- C4 (constraint): The engine names no workflow, code host or pipeline and starts the source at the existing launch site. Source: EWB-B2 and EWB-B6; SEC-B7
- C5 (constraint): A source that does not answer never makes a gate pass, never raises the check and never carries it past its limit. Source: acceptance criterion 6 of the same task; CHK-B15 and CHK-B16
- F1: The machine's turn is not held for a whole suite when an outside machine can give the result.
- F2: An amended commit, or a commit of only the files a check leaves out, keeps an answer made for the same tree.
- F3: A re-run of a gate gets the same result for the same tree without asking the source (OVR-B7).
- F4: What answered, for which commit and in how many seconds can be read afterwards.

## Options considered

### A. Tie the answer to the tree by git reads (chosen)

How it works: the engine asks only for a clean workspace at a commit and uses an answer only when it names the command asked, is finished with an exit code and names a commit whose tree equals the workspace's outside the paths the call leaves out, with no file changed meanwhile. It stores a used answer under the key of the tree and runs the command on the machine otherwise.
For: only what git shows is trusted (C1) and nothing is written (C2, C3); any commit with the same tree counts (F2); the stored answer is the re-run's result (F3); the record names the source and the commit (F4); the saving is taken whenever an answer is tied (F1). Against: an unclean workspace never uses a source (F1), and each answer costs a few git reads.

### B. Tie the answer to the commit's id

How it works: accept an answer only when it names the head commit asked about.
For: one comparison, no tree read (C1, C2). Against: an amended commit, or one of files a check leaves out, has another id for the same tree, so the answer and the saving are lost (F1, F2).

### C. Take the source's answer as given

How it works: return what a declared source says.
Against: breaks C1 and C5; a source that reports a pass for another tree passes the gate.

### D. Make a tree object from a temporary index

How it works: write the workspace's tree into the repository's object store, so that an unclean workspace can be tied too.
Against: breaks C2, as the keyed record found.

### E. Keep every command on the machine

How it works: no source; nothing changes.
For: C1 to C5 hold with nothing built. Against: the turn is held for each suite (F1).

## Decision

We will take option A. A command's result may come from an outside source that the repository declares for a command prefix and the operator switches on for a run, and only when the answer is tied to the tree the check judges by git reads; every other case runs the command on the machine. The behaviours are in [`outside-command-results.spec.md`](../specs/outside-command-results.spec.md).

## Decision rationale

- C1 is met by the tie to the tree, the clean workspace and the check that no file changed meanwhile; C2, because the tie is git reads and the key's digest and nothing is written.
- C3 is met: with no declaration, no matching prefix or no setting, no source starts and no field is added.
- C4 is met: nothing in the declaration, the setting or the proofs names a workflow, host or pipeline, and the source starts where a check's commands start.
- C5 is met: a failing source is ended at its bound, counted against the check's limit, and the command runs on the machine.
- F1 is met whenever an answer is tied, and given up for an unclean workspace, which runs on the machine as before.
- F2 is met: the commit need not be the head. F3 is met: the stored answer returns for the same tree content.
- F4 is met: the entry names the source, the commit asked, a word of a closed list and the seconds reported.

## Consequences

- A check can take a suite's result from outside the machine without holding the turn, and falls back to the machine for any answer it cannot tie.
- A run a source answered reads `reused` on every return, so that no reading counts it as a started command and the check's limit gives back no seconds for it.
- A source's answer is no record of how long a command takes on the machine: it makes no command long and gives no recorded duration.
- A command whose recorded need is as long as the seconds left of the check's limit is never asked, and a workspace with uncommitted changes never takes an outside result.

## Risks

- A result rests on a file git ignores that the outside machine lacked. Limited by: the repository declares a source per prefix by its own choice, and a stored local run has the same limit. Noticed by: `source` on the entry of a command whose result differs from a local run's on the same tree.
- A source reports a suite other than the command asked. Limited by: the engine claims nothing about what a source ran and records which source answered. Noticed by: `source` and `reported_s` on the entry, and a result that a later local run contradicts.
- A source that never answers takes seconds the check has to spare. Limited by: the bound is counted against the check's limit and leaves the recorded need. Noticed by: `outside_result` `unavailable` on the entries.
- A step leaves files uncommitted, so every call is `not asked`. Limited by: the workflow commits before its gate. Noticed by: `not asked` on the entries.

## Assumptions

- A1: the source starts at the existing check launch site and needs no new site. Check: the source-scan test of SEC-B7 passes. If wrong: a new launch site needs a security spec change and an owner decision.
- A2: a commit a source names is usable only when the local repository holds it, since no read fetches. Check: fixtures that name a commit the repository holds and one it lacks. If wrong: an answer for a commit made elsewhere is `commit unknown` and falls back every time.
- A3: a run a source answered reads `reused` true on its first return, so that the start count of a workflow package that reads `reused` counts nothing for it. Check: that package's own tests. If wrong: a package counts an answer as a started command and its gate arithmetic changes.
- A4: a command with no recorded duration is asked with the declared bound counted against the check's seconds, since a local run has no figure to be given. Check: a fixture with no recorded duration and a source that never answers. If wrong: the first call of each command goes to the machine and one sentence of the spec's bound changes.

## Revisit when

A `check` entry shows `answered` for a command whose run on the machine on the same tree gives another result.
A person asks that a workspace with uncommitted changes take an outside result.
