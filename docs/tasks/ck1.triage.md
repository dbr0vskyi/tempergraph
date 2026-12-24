# Triage: ck1

## Task

`batch-queue/tasks/ck1-a-stored-result-of-a-command-that-reads-a-commit-is-tied-to-that-commit.md`: a stored result of a command that reads a commit is tied to that commit, so that a gate never takes a verdict on the commit before a change for a verdict on the change. Engine only (`plugins/tempergraph`). No workflow, unit or criterion of a package is named in source or tests, and tests make their own fixtures. The task also asks for one `fixed` note, for a user, in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json` (next free id at the run's base, `line` within 25 words and 200 characters). Verify with the engine commands of `tempergraph.commands.json` and `python .github/check-versions.py --base origin/main --head HEAD`. The fails-on-the-base proof is made at the landing review. It must not run beside a run that edits `run/checks.py` or `run/commands.py`.

## Acceptance criteria

1. A command whose arguments name a commit of the repository (HEAD in any of its spellings, a branch, a tag, a remote ref, a range, a commit id) has in its key the commit each of them stands for at the time of the call; a call after any of them moved runs again. How a name is recognised as a commit is stated: by asking the repository, not by a list of words; a name that is no commit changes nothing.
2. A command can read history without naming it. A repository can say so for a command prefix in `tempergraph.commands.json`; its results are tied to HEAD. The spec names the ways a command is recognised, says what stays unrecognised, and the guide says it in one sentence.
3. A preview of such a command, made while the step's work is not committed, says that it judged the commit before the work, and the gate never takes it.
4. A command that reads files only is reused exactly as today, also after a commit of unchanged content.
5. A stored row written before this change is never returned for a command of criterion 1 or 2.
6. An outside answer keeps its own tie; the two rules do not contradict each other.
7. Tests, model-free, each failing at the base: a preview that fails on the old commit and a gate that passes; a preview that PASSES on the old commit and a gate that fails; a moved remote ref; a range; a declared prefix; a file-reading command after a commit (reused); an old row. No test pins a fixed change note id.
8. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide.

## Intent

- Goal: a gate's verdict on a command that reads history is a verdict on the commits that stand at the time of the gate, never a stored pass or fail measured on earlier ones
- In scope: the key of a stored command run for a command that names a commit or is declared to read history; the declaration in `tempergraph.commands.json`; what a preview of such a command says and leaves for the gate; a run alone's result that answers a later check; rows written before the change; agreement with the outside-source tie; specs, one guide sentence, tests and the change note
- Out of scope: calling a failure environmental because the base fails with the same exit code; which commands a plan names; any change to the reuse of a command that reads files only; recognising by itself a history read that no argument names and no declaration states
- Assumptions:
  - A1: the measured case is what the task says: `_tree_files` and `reuse_key` hold no history, so the preview's row is found after the commit. If wrong: the fix does not remove the failure that was seen

## Existing documents

- `plugins/tempergraph/docs/specs/command-run-reuse.spec.md`: the key of a run in the workspace (CRR-B1: "and of nothing else") and the content of the tree (CRR-B2, a commit of unchanged files reuses)
- `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`: command resolution and `tempergraph.commands.json` (CHK-B11), reuse (CHK-B13), the key at the base (CHK-B20), the preview (CHK-B17, CHK-AC12)
- `plugins/tempergraph/docs/specs/command-run-overlay.spec.md`: the key of a base run with laid files
- `plugins/tempergraph/docs/specs/killed-commands.spec.md`: a run alone of a killed command answers the next check's call by place, argument list, folder and Python path, whatever the call's `reuse` argument (KIL-B9, KIL-B10)
- `plugins/tempergraph/docs/specs/outside-command-results.spec.md`: a preview asks no source (OCR-B4), the tie of an answer to the head commit (OCR-B10), a stored answer and a stored machine run (OCR-B19)
- `plugins/tempergraph/docs/adr/a-stored-command-run-is-keyed-on-the-trees-content.adr.md`: accepted; the commit is no part of the key; its Revisit line names a history-reading command that must be reused
- `plugins/tempergraph/docs/adr/a-stored-command-run-leaves-out-the-paths-a-check-names.adr.md`: accepted; restates the parts of the workspace key
- `plugins/tempergraph/docs/adr/a-result-at-the-base-commit-is-shared-by-the-units-of-a-thread.adr.md`: accepted; states the parts of the key at the base
- `plugins/tempergraph/docs/adr/a-command-result-from-an-outside-source-must-be-tied-to-the-tree.adr.md`: accepted; a used answer is stored under the key of the tree
- `plugins/tempergraph/docs/adr/a-step-previews-its-own-check-in-the-attempt.adr.md`: proposed; the gate "can" reuse the preview's runs on an unchanged tree
- `plugins/tempergraph/docs/adr/checks-get-a-context-and-an-engine-command-runner.adr.md`: proposed; reuse first keyed by head, status and file digests; a workflow passes `reuse=False` for commands that read elsewhere
- `plugins/tempergraph/docs/guides/running-workflows.guide.md`: the guide for running workflows

## Architectural behaviours

- EWB-B2: meets. The declaration is a field of the repository's commands file and names no package's identifier; fixtures are made by the tests
- EWB-B6: meets. The need is stated without a workflow and serves any check that asks for a command
- EWB-B7: meets. Any workflow's check can ask for a history-reading command, so the mechanism belongs in the engine

## Uncertainties

- U1 names: what is the field of `tempergraph.commands.json` that declares a history-reading prefix, and how does a prefix match (as `long_commands` does, by leading words and folder)? Shapes the declaration behaviour of criterion 2. Route: docs
- U2 data: is the declaration read from the workspace (as `long_commands` is) or from the run's base commit (as an outside source is), given that a step can edit the file? Shapes whether a step can switch the tie off. Route: docs
- U3 data: which forms of an argument count as naming a commit: `--option=value`, `rev:path`, `^rev`, `HEAD~1`, `HEAD^{tree}`, an annotated tag, a tree or blob id, a short hex word, a path that is also a branch name? Shapes which commands are tied. Route: code
- U4 side effects: what does "the gate never takes it" mean for the row (stored but never returned, or not stored), and does it also hold for a preview made on a committed workspace? Shapes the preview behaviour. Route: code
- U5 terms: when is the step's work "not committed": any changed, staged or untracked file (the clean workspace of CHK-B10), also in a run in place or outside git? Shapes when the preview says it. Route: docs
- U6 scope: does "such a command" in criterion 3 cover both a command of criterion 1 and one of criterion 2, including one that names only a fixed commit id or a remote ref that the step's commit cannot move? Shapes the preview behaviour. Route: docs
- U7 existing behaviour: at the base, is a named ref read in the repository at the time of the call, and what does `HEAD` stand for there (the base checkout's commit or the workspace's head)? Shapes the key at the base and with laid files. Route: code
- U8 existing behaviour: what do an outside source's stored answer and the row of a run alone hold that a later call can compare with the commits that stand then? Shapes how criterion 6 and the run alone's answer are stated. Route: code
- U9 failures: when the repository cannot be asked (not a git repository, no commit yet, git fails), may a call of a command that names a commit or is declared be answered by a stored row or a run alone, or must it run? Shapes the fallback, since a stored answer there can bring back the wrong verdict. Route: code
- U10 limits: how is the repository asked for many arguments without a git process for each? Detail. Route: plan

## Gaps

- G1 decision needed: the key of a stored run holds the commits a command names, or HEAD. Criteria 1 and 2 conflict with `plugins/tempergraph/docs/adr/a-stored-command-run-is-keyed-on-the-trees-content.adr.md`, which says the commit is no part of the key. Owner decision
- G2 decision needed: the parts of the workspace key as restated with left-out paths. Criteria 1 and 2 conflict with `plugins/tempergraph/docs/adr/a-stored-command-run-leaves-out-the-paths-a-check-names.adr.md`, whose key is a digest of a listed set and no commit. Owner decision
- G3 decision needed: the parts of the key at the base. Criterion 1 conflicts with `plugins/tempergraph/docs/adr/a-result-at-the-base-commit-is-shared-by-the-units-of-a-thread.adr.md`, whose key is argv, folder, program, base commit and Python path, while a branch named by an argument can move. Owner decision
- G4 spec update: a command whose arguments name a commit has that commit in its key, and how a name is recognised. Owner `plugins/tempergraph/docs/specs/command-run-reuse.spec.md` (CRR-B1 says "of nothing else"). Searched the specs for stored-run keys: no rule on named commits. Findable
- G5 spec gap: a repository declares that a command prefix reads history, its results are tied to HEAD, and what stays unrecognised. Owner: the key in `plugins/tempergraph/docs/specs/command-run-reuse.spec.md`; the commands file is stated in CHK-B11 of `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`. Searched the specs that name `tempergraph.commands.json`: none declares history. Findable
- G6 spec update: a preview of a history-reading command on uncommitted work says so and its run is never returned to the gate. Owner `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md` (CHK-B17 and CHK-AC12 store preview runs for reuse with no exception). Findable
- G7 spec update: the key at the base and with laid files holds the named commits. Owner `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md` (CHK-B20: "never of the workspace's head, status or files"); `plugins/tempergraph/docs/specs/command-run-overlay.spec.md` holds the overlay key. Findable
- G8 spec gap: a row stored before the change is never returned for a command that names a commit or is declared. Owner `plugins/tempergraph/docs/specs/command-run-reuse.spec.md`. Searched it for older or earlier rows: nothing. Findable
- G9 spec update: how an outside answer's tie stands beside the tie of a history-reading command. Owner `plugins/tempergraph/docs/specs/outside-command-results.spec.md` (OCR-B10 ties an answer to the head commit; no rule on a command that names another ref). Findable
- G10 spec update: a run alone answers a command that names a commit, or is declared to read history, only while those commits stand. Owner `plugins/tempergraph/docs/specs/killed-commands.spec.md` (KIL-B10 answers by place, argument list, folder and Python path, with no commit, so a commit made between the run alone and the check leaves the old verdict in use). Findable

## Owner decisions

- G1: The accepted record `a-stored-command-run-is-keyed-on-the-trees-content.adr.md` says the commit is no part of a stored run's key. Should criteria 1 and 2 be followed?
  - Options: a) follow the criteria and replace the record whole in this run, restating what still holds; b) keep the record and stop for a changed request
  - Default: b
  - If wrong: the run stops with nothing built, and a stored verdict on an earlier commit can still pass or fail a gate until it is run again
- G2: The accepted record `a-stored-command-run-leaves-out-the-paths-a-check-names.adr.md` lists what the key holds, with no commit. Should criteria 1 and 2 be followed?
  - Options: a) follow the criteria and replace the record whole in this run, restating what still holds; b) keep the record and stop for a changed request
  - Default: b
  - If wrong: the run stops with nothing built and the request must be sent again
- G3: The accepted record `a-result-at-the-base-commit-is-shared-by-the-units-of-a-thread.adr.md` fixes the parts of the key at the base. Should a ref named by a command at the base join that key, as criterion 1 says?
  - Options: a) follow the criterion and replace the record whole in this run, restating what still holds; b) keep the record and stop for a changed request
  - Default: b
  - If wrong: the run stops with nothing built and the request must be sent again

## Route

- Deliver: code
- Route: discovery
