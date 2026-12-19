# A run at the base gets the base checkout's source first and no path entry into the live workspace

Stands beside [`a-check-runs-a-command-at-the-runs-base-in-a-checkout-the-engine-makes`](a-check-runs-a-command-at-the-runs-base-in-a-checkout-the-engine-makes.adr.md): that record decides the checkout a command at the base runs in; this record decides the environment it starts with and answers, for a run at the base, the installed-copy risk that record names.

## Context

A check runs a command at the base commit to learn what the base does, yet the command starts with the engine's own environment, so a `PYTHONPATH` entry into the workspace or the main checkout makes it import the live files while its run reads as a base result. This record replaces the record [`a-run-at-the-base-is-refused-when-its-environment-reaches-the-workspace`](a-run-at-the-base-is-refused-when-its-environment-reaches-the-workspace.adr.md) whole, which refused each such call until the owner answered the open question of CHK-B18. The owner answered on 2026-12-15: a command at the base gets the base checkout's source first and the entries into the live trees repointed or left out, and an ordinary command keeps the engine's environment. Still held: a base result is the base's, a call that is not a base run is refused with a visible reason, the routes not read are stated, and a call in the workspace, the key and the clean-up are untouched.

## Current state

- A command starts with the engine's own environment less credential names, and a run at the base puts the `python_path` folders of the base checkout first and appends that `PYTHONPATH` whole (`command_env` and `python_path_value` in `plugins/tempergraph/engine/src/tempergraph/run/commands.py`, lines 219-224 and 256-260; CRE-B1, CRE-B3 and CRE-B7 in `plugins/tempergraph/docs/specs/command-run-environment.spec.md`).
- A call at the base is refused, before any key, store, checkout or process, when an absolute entry names a place inside the workspace or the main checkout, links followed, while an empty, relative or `~` entry and an entry whose resolution fails are passed over (`environment_reaches`, `commands.py` lines 200-216; `plugins/tempergraph/engine/src/tempergraph/run/checks.py` lines 232-235 and 918-919; CRO-B8 in `plugins/tempergraph/docs/specs/command-run-overlay.spec.md`).
- A refused call is a `not_started` entry of the check record with its reason (CRR-B8 in `plugins/tempergraph/docs/specs/command-run-reuse.spec.md`).
- The base checkout is made outside both trees and holds the workspace's folder (`base_checkout` in `plugins/tempergraph/engine/src/tempergraph/git.py`, lines 287-299; CHK-B18 in `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`).
- CRO-B9 states the routes the engine does not read, and the open question of CHK-B18 asks about an installed copy.

## Forces

- C1 (constraint): A command not run at the base starts with the engine's own environment less credentials, `PYTHONPATH` included, whether or not a call at the base came before it. Source: CRE-B1; criterion 4 of `batch-queue/tasks/c2-a-command-at-the-base-gets-the-base-checkouts-source-first.md`
- C2 (constraint): The engine names no workflow. Source: EWB-B2 in `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md`
- C3 (constraint): A call in the workspace, the key (CRO-B5, CHK-B20), the clean-up (CHK-B21) and the refusals CRO-B2, CRO-B3, CRO-B6, CRO-B7 and CHK-B19 stay as they are. Source: criterion 4 of the same task
- C4 (constraint): An entry outside both trees keeps its order after the folders of `python_path`, which come from the base checkout. Source: criterion 2 of the same task; CRE-B3, CRE-B7
- F1: A result that a check reads as the base's own is the base's, also where the engine's own shell points into the workspace.
- F2: A call that is not a base run is visible in the check record with its reason and is never returned as a result.
- F3: The engine claims no more than it can see: a route it does not read is stated as such.
- F4: Detection starts no process and reads no file of an interpreter's installation.
- F5: The engine changes a base run's environment no further than the entries that lead into the two trees.

## Options considered

### A. Clean the entries into the two trees and refuse only what the engine cannot place (chosen)

How it works: before the command starts, each `PYTHONPATH` entry inside either tree is replaced by the same place of the base checkout when that checkout holds it and left out when it does not, the other entries keep their order after the folders of `python_path`, and a call with an entry the engine cannot place is refused.
For: C1 to C4; F1; F2 for the one refusal; F3; F4; F5. Against: a command that needs a place only the workspace holds fails at the base for that reason (F1 for that command).

### B. Refuse a call whose `PYTHONPATH` leads into either tree (the replaced decision)

How it works: before any key, store, checkout or process, the engine refuses a call whose entry names a place inside either tree.
For: C1 to C4; F2 to F5. Against: F1, since each base call in a shell that names the workspace is refused and returns no result.

### C. State the limit and change nothing

How it works: the overlay spec says a run at the base can read the workspace through the environment, and the run is returned as it is.
For: C1 to C4; F4; F5. Against: F1 and F2.

## Decision

We will start a command run at the base with each entry of the engine's `PYTHONPATH` that names a place inside the workspace or the main checkout replaced by the same place of the base checkout when it holds it and left out when it does not, with every other entry in its order after the folders of `python_path`, and refuse the call only for an entry the engine cannot place, a symbolic link that loops, with the reason `not a base run: environment cannot be cleaned` (option A). A command not run at the base keeps the engine's environment, and the routes the engine does not read stay stated in the overlay spec.

## Decision rationale

- C1 is met: only a call at the base takes the new step (CRE-B8). C2 is met: the rule names `PYTHONPATH` and `python_path`, no workflow. C3 is met: the key holds no environment and the other refusals and the clean-up take no new step. C4 is met by the order.
- F1 is met for the route the engine reads and given up for the others (CRO-B9), except that a folder of `python_path` outranks a path file (CRO-B11). F2 is met for the one refusal, F3 by CRO-B9, F4 because only the value and paths are read, and F5 because other entries are untouched.
- Option B gives up F1; option C loses on F1 and F2.

## Consequences

- A call at the base in a shell whose `PYTHONPATH` names the workspace starts and returns the base's result.
- A place the base lacks is left out, so a command that needs it fails at the base.
- Environments that differ only in entries into the two trees give the same path, so a stored result, whose key holds no environment, answers a call in either.
- The record of a run marks no cleaned entry.

## Risks

- A command needs a folder only the workspace holds, such as a toolchain kept there, and fails at the base for that reason. Limited by: the output holds the failure and the record reads `at_base: true` (CHK-B18). Noticed by: base runs that exit with an import error for a module that a left-out folder held.
- A route the engine does not read, or a relative entry that a command's own change of folder turns toward the workspace, still leads into it. Limited by: CRO-B9 and CRO-B11. Noticed by: a base run that passes where the base commit lacks the code.
- A refusal for an entry the engine cannot place surprises a reader. Limited by: its reason names the cause. Noticed by: entries with the reason `not a base run: environment cannot be cleaned` in `check` records.

## Assumptions

- A1: "Path variables" means `PYTHONPATH`; other variables stay as they are. Check: a base run that read the workspace through another variable. If wrong: more variables are cleaned and CRO gains behaviours.
- A2: The main checkout is a live tree beside the workspace, since it may be dirty or on another commit (WTR-B6 in `plugins/tempergraph/docs/specs/worktree-mode.spec.md`). Check: the first entry that names it. If wrong: the main checkout leaves CRO-B10.
- A3: The key of a stored run holds no environment and is made before the cleaning (CRO-B5, CHK-B20). Check: a stored base result that answers a call whose cleaned path differs. If wrong: the environment enters the key and both behaviours change.
- A4: "The base holds the place" means the path exists inside the base checkout. Check: the first entry that names a file or a link of the base. If wrong: entries are left out that should be repointed, or the reverse.
- A5: The engine can leave out any entry it can place, so the one entry it can neither repoint nor leave out is one it cannot place. Check: the first call refused for its environment. If wrong: CRO-B8 names another case, or none, and CHK-B19, CHK-B20, CRO-B5 and CRR-B8 lose their clause.
- A6: No engine code reads an interpreter's site files. Check: search `commands.py` and `checks.py` for `.pth` and `sys.path`. If wrong: more routes are cleaned and CRO gains behaviours.

## Revisit when

A `check` record shows a run with the reason `not a base run: environment cannot be cleaned`.
A workflow reports a command at the base that read the workspace's code by a route this record does not clean.
