# Triage: s3c

## Task

`batch-queue/tasks/s3c-an-outside-source-program-loads-nothing-a-step-can-write.md`: with outside results switched on, the program that gives an outside answer loads and reads nothing that a step can write during the run (issue #535; closes the one blocking defect left on base `land/s3b`, head 841e53465).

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

## Intent

- Goal: a gate never passes on a command that did not run on the tree it judges; no file a step can write decides which program answers for an outside source or what it answers
- In scope: starting a source program in a layout of the base commit's files, away from the workspace; a closed list of what it is handed; the operator's own programs outside the repository unchanged; a closed word when isolation is impossible; one layout per run and base commit, with stated place and removal; a closed word in the command's record; skill text and command reference; extending note `E0.13.0-4`; specs and tests (new isolation test file)
- Out of scope: reading the repository's `commands` from the workspace; the first real source and any CI script; an attacker who controls the engine's own environment or the repository's object store; a second change note
- Assumptions:
  - A1: the engine-only scope holds, and the bookkeeping (changelog note, skill text, command reference) counts as part of this change. If wrong: a package or doc owner is pulled in
  - A2: the task's design (checkout of the base under the state root, start folder there, no workspace path in the environment) is not binding, but the chosen design must meet every criterion. If wrong: discovery rejects it and writes another mechanism
  - A3: the base checkout of CHK-B21 (removed at the end of each check) is a different thing from the per-run layout of criterion 6. If wrong: CHK-B21 is reworded too
  - A4: the existing `source program changed` check (OSO-B4) may stay as a stricter guard, since criterion 1 accepts either outcome. If wrong: OSO-B4 and its tests are reworded and a changed assertion is listed in the report

## Existing documents

- `plugins/tempergraph/docs/specs/outside-source-origin.spec.md`: OSO-B1 to B7; the declaration and program are the base's, OSO-B4 compares only the named files' bytes, OSO-B5 allows an outside program in an operator folder; nothing on files the program loads or on isolation
- `plugins/tempergraph/docs/specs/outside-command-results.spec.md`: OCR-B8 starts the source "in the workspace" with four variables (`TEMPERGRAPH_OUTSIDE_COMMAND`, `_COMMIT`, `_TREE`, `_SECONDS`); OCR-B16 gives the closed word list; OCR-B17 the record fields
- `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`: CHK-B21 the base checkout of a check leaves nothing behind; CHK-B12 how a command is started
- `plugins/tempergraph/docs/adr/a-run-at-the-base-gets-the-base-checkouts-source-first.adr.md` and `a-check-may-lay-named-workspace-files-over-the-base-checkout.adr.md`: the base checkout for a check at the base; read for context, no criterion contradicts them
- `plugins/tempergraph/engine/src/tempergraph/run/outside.py` (`ask`, line 132, starts the source with `workdir`), `run/outside_origin.py`, `git.py` (`base_checkout`, line 388), `data/changelog/0.13.0.json`, `tests/test_outside_*.py`, `docs/guides/running-workflows.guide.md`

## Architectural behaviours

- EWB-B2: meets. The change names no workflow, unit or identifier a package declares
- EWB-B6: meets. Isolation is a general mechanism of the engine, stated without any workflow

## Uncertainties

- U1 data: is "isolated" a new word in the closed list of OCR-B16, or a separate field next to `outside_result`? Shapes which behaviours and fields are written and which existing assertions of OCR-B16/B17 change. Route: code
- U2 failures: which closed word names "the base's files cannot be laid out", and does it differ from `no base commit`, `unavailable` and `source program changed`? Shapes OCR-B16 and criterion 5. Route: code
- U3 existing behaviour: with isolation, does OSO-B4 (comparing named files with the base) stay, change or go, and is a changed workspace file still a reason not to ask? Shapes OSO-B4 and its tests. Route: code
- U4 life cycle: where the layout lives under the state root and when it is removed (end of run, abort, a crash, a second run on the same thread, a new base commit)? Shapes the behaviour that criterion 6 asks for. Route: code
- U5 data: what start folder and environment does the isolated source get for a command led by `cd <folder>`, and which variables besides the four named (`PATH`, `HOME`, interpreter variables) pass through? Shapes the closed list of criterion 3. Route: code
- U6 side effects: can the program write into the layout and so poison its own later calls (a compiled cache, a data file), and is the layout read-only or restored per start? Shapes criterion 2 and the once-per-run layout of criterion 6. Route: code
- U7 limits: does laying out the layout count against the check's seconds and the source's bound (OCR-B7)? Detail of timing. Route: plan
- U8 terms: "no text of a file" in criterion 7 and "closed word" need a fixed value set. Detail once U1 is settled. Route: plan

## Gaps

- G1 spec update: a source program starts isolated from the workspace and nothing a step wrote is loaded, read or run by it. OCR-B8 states "in the workspace" and OSO-B4 compares only named files. Owner spec: `outside-source-origin.spec.md` (OSO), with OCR-B8 reworded. Searched the specs for "isolat", "start folder", "search path": only unrelated hits. Findable
- G2 spec gap: the closed list of what a source learns of the run, and nothing else of the workspace. Searched `outside-command-results.spec.md` and the capability list for "handed", "environment", "TEMPERGRAPH_OUTSIDE": OCR-B8 names the four variables but never says nothing else is handed. Owner spec: `outside-command-results.spec.md`. Findable
- G3 spec gap: the per-run layout of the base commit's files (place, once per run and base commit, removal, nothing written into the workspace or history). Searched for "layout", "base checkout", "state root": CHK-B21 covers only the checkout of a check at the base. Owner spec: `outside-source-origin.spec.md`. Findable
- G4 spec update: the closed word for "could not be isolated" and the word that shows whether a source ran isolated. OCR-B16 and OCR-B17 hold neither. Owner spec: `outside-command-results.spec.md`. Findable
- G5 spec update: a program outside the repository is the operator's own and is not compared. OSO-B5 allows it and says nothing of comparing it. Owner spec: `outside-source-origin.spec.md`. Findable
- G6 existing behaviour: how `ask` in `run/outside.py` picks the start folder and environment, and what `git.base_checkout` lays out. No spec states it beyond OCR-B8 and CHK-B21. Owner spec: `outside-source-origin.spec.md`. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
