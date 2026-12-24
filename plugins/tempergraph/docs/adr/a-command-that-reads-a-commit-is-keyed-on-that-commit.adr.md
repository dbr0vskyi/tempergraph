# A command that reads a commit is keyed on that commit

Stands beside [`a-stored-command-run-is-keyed-on-the-trees-content`](a-stored-command-run-is-keyed-on-the-trees-content.adr.md): for a command that reads no commit, that record's key and rule hold unchanged.

Stands beside [`a-stored-command-run-leaves-out-the-paths-a-check-names`](a-stored-command-run-leaves-out-the-paths-a-check-names.adr.md): the paths a check names stay out of the tree, and the commits a command reads stay in its key.

Stands beside [`a-result-at-the-base-commit-is-shared-by-the-units-of-a-thread`](a-result-at-the-base-commit-is-shared-by-the-units-of-a-thread.adr.md): a result at the base is still shared by the units of a thread, under a key that also holds what the command reads there.

Stands beside [`a-step-previews-its-own-check-in-the-attempt`](a-step-previews-its-own-check-in-the-attempt.adr.md): the gate still reuses the preview's runs, except a run of a command that reads a commit, made on work not committed.

## Context

A stored command run is keyed on the content of the tree and on no history, so that a commit of unchanged content reuses the result. A command that reads the repository's history has a result that depends on commits too, so it can be answered with the result of another commit. On a live run a preview made before the step's work was committed judged the old commit, and the gate took that failure for the new one (`batch-queue/tasks/ck1-a-stored-result-of-a-command-that-reads-a-commit-is-tied-to-that-commit.md`, section Measured, called the task file below). The reverse follows from the same key and is worse: a command that passes on the old commit is reused as passed, whatever the new commit breaks.

The task file asks for one exception and keeps the rest of the reuse. The accepted records on stored runs rest on a result depending on the content of the tree and on nothing else, and the first of them leaves a command that reads history to a caller that asks for no reuse. This record draws the boundary on the engine's side: for a command that reads a commit, the commit is part of the key; for every other command the accepted rule stands as written. It does not replace any accepted record.

This record is proposed. An operating agent chose it in answer to the run's pause, and the owner has not confirmed it.

## Current state

- `reuse_key` in `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (lines 844-875) makes the key of a run in the workspace from argv, folder, resolved program, `python_path` and left-out paths when given, and each file of the tree by path, executable bit and bytes, with no commit.
- The key of a run at the base holds the base commit beside argv, folder, program and `python_path` (`base_reuse_key`, same file, lines 810-817), and also the files laid over the base (`overlay_reuse_key`, lines 820-828), and no other commit the command reads.
- A row holds its key, its place, the run and the unit, and no commit the command read (`_store`, same file, lines 1005-1022), and `_stored` returns it by key and place (lines 892-929).
- A run made alone answers a later call of the check for the same command, place, folder, Python path and overlay before any key is made (`_alone_hit`, same file, lines 718-727; KIL-B10).
- The check preview runs the gate's check on the workspace as it is, committed or not, and stores its runs in the same store (`plugins/tempergraph/engine/src/tempergraph/run/selfcheck.py`, lines 127-137; CHK-B17).
- An answer from an outside source is taken only for a clean workspace at the commit asked and is stored under the key of the tree (`plugins/tempergraph/engine/src/tempergraph/run/outside.py`, lines 103-125 and 146-204; `checks.py`, lines 352-353).
- The base checkout is a shared clone of the repository, detached at the base commit (`plugins/tempergraph/engine/src/tempergraph/git.py`, lines 388-400), so `HEAD` there is the base commit and `origin/<branch>` is the repository's own branch of that name.

## Forces

- C1 (constraint): A gate takes no result measured on other commits than the ones a command's words name and the `HEAD` of a declared prefix, and no result of such a command that a preview measured on work not committed. Source: criteria 1, 2 and 3 of the task file
- C2 (constraint): A command that reads files only is reused as before, also after a commit of unchanged content. Source: criterion 4
- C3 (constraint): A name is recognised as a commit by asking the repository, not by a list of words. Source: criterion 1
- C4 (constraint): An answer from an outside source keeps its own tie. Source: criterion 6 and OCR-B10
- C5 (constraint): The engine names no workflow. Source: `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md` (EWB)
- F1: A verdict taken from another commit stops a run that should pass, or passes a change that should fail.
- F2: A command that starts again costs its seconds and the machine's turn.
- F3: Some commands read history with no word that says so.
- F4: The rule for a key should be short enough to check from outside.

## Options considered

### A. The commits the words name, and `HEAD` for a declared prefix (chosen)

How it works: the engine asks git which argument words are revisions and adds the commit each stands for to the key; a repository declares in `tempergraph.commands.json` the command prefixes that read history without naming it, and their key holds `HEAD`; a preview's run made on work not committed answers no gate.
For: a gate runs again when something the command reads has moved (F1), and a command starts again for no other commit (F2). Against: history read with no word and no declaration is still reused (F3); every key costs a question to git, and the rule has two ways in (F4).

### B. `HEAD` in the key of every command

How it works: the key holds the commit of `HEAD` beside the tree.
Against: breaks C2.

### C. Leave it to the caller

How it works: nothing changes in the engine; a check asks for no reuse when its command reads history.
Against: breaks C1, because the caller of a repository's own verification command does not know what that command reads.

### D. Never store a run of a command that reads a commit

How it works: such a command is recognised as in A, and no later call is answered with its run.
For: there is no tie to get wrong (F1) and the rule is one line (F4). Against: it starts again on every call although no commit it reads has moved (F2); history read with no word still needs the declaration (F3).

### E. A declaration only, with no reading of the words

How it works: a declared prefix is keyed on `HEAD`, and no argument is read.
Against: breaks C1 for a repository that declares nothing, and C3.

## Decision

We will take option A: the key of a command that reads a commit also holds that commit, in the workspace and at the base, and a preview's run of it, made on work not committed, answers no gate. The behaviours are in `plugins/tempergraph/docs/specs/command-run-reuse.spec.md`.

## Decision rationale

- C1 is met by the commits in the key and by the rule for a preview on work not committed.
- C2 is met: a command with no such word and no declared prefix keeps the key it had.
- C3 is met: the repository is asked.
- C4 is met: an answer is still tied to the commit asked, and it is stored under a key that also holds the commits the command reads.
- C5 is met: the declaration is a list of command prefixes in the repository's own file.
- F1 is met for named commits and declared prefixes, and given up for history read with no word and no declaration.
- F2 is met over option D: a run is reused while the tree and the commits it reads stand. An extra run follows a preview on work not committed.
- F3 is met only by the declaration.
- F4 is given up in part: the rule is two ways in and one exception for previews.

## Consequences

- A command that names `HEAD` or a branch starts again after a commit or a fetch that moves what it names, also when no file changed, and after a commit of files a check leaves out.
- A preview on work not committed does not save the gate's run of such a command.
- A word that is also the name of a branch or a tag ties its command to that commit, at the cost of an extra run.
- Outside a git repository no word names a commit and nothing changes.
- A row stored by an older engine holds no commit and is not found for such a command.

## Risks

- A command reads a commit in a way the engine does not read: a name in a file or a variable, or one joined to a short option. Limited by: the declaration of a command prefix. Noticed by: a run record that shows the command reused while a fresh run on the same tree gives another result.
- The questions to git add time to each call that asks for reuse. Limited by: only such a call builds a key, and the questions for one command can be put together. Noticed by: the check's seconds rising for commands with many words.
- An outside source reads a name other than the commit it is handed in its own copy of the repository, so its answer can rest on another commit than the key holds. Limited by: a source is the repository's own declaration, and its answer stays tied to the head commit and the tree. Noticed by: a run on the machine that disagrees with a stored answer.

## Assumptions

- A1: a command reads what its words stand for as git reads them in the folder it runs in. Check: compare what a command prints about its words with `git rev-parse` there. If wrong: a key misses a commit and a result is reused after it moved.
- A2: the base checkout reads a name as a clone of the repository does. Check: move a branch between two calls at the base. If wrong: a run at the base is reused after what it reads moved, or repeats when nothing did.

## Revisit when

A run record shows a command reused whose fresh run on the same tree gives another result because a commit it read had moved.
