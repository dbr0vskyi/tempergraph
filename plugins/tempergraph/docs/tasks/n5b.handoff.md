# Hand-off: n5b

## Problem

A command a check runs at the base can read and write the live workspace through the engine's own environment, and the specs state no limit of that isolation. A call that is refused, cannot be started or ends early is missing from, or has no reason in, the check record's `commands`, and the result type has no reading of "the command ran to its end and failed", so a not-run can be taken for a failing exit. Overlay paths with a `.git` first component, a NUL byte or an over-long name, and an unbounded list, are not refused by name.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/command-run-overlay.spec.md` (CRO-B8, CRO-B9, CRO-AC8, CRO-AC9) and the record `plugins/tempergraph/docs/adr/a-run-at-the-base-is-refused-when-its-environment-reaches-the-workspace.adr.md`
- G2: `plugins/tempergraph/docs/specs/command-run-reuse.spec.md` (CRR-B8, CRR-B9, CRR-B10, CRR-AC6, CRR-AC7, CRR-AC8)
- G3: `plugins/tempergraph/docs/specs/command-run-reuse.spec.md` (CRR-B11, CRR-AC9; CRR-B9 for the run that never started)
- G4: `plugins/tempergraph/docs/specs/command-run-overlay.spec.md` (CRO-B6, CRO-B7, CRO-AC6, CRO-AC7)

## Uncertainties closed

- U1: Assumed: at most 500 distinct paths (the length of `changed_paths` in CHK-B10, `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md` line 39), at most 33,554,432 bytes (32 MiB) in all, and no path component over 255 bytes (the limit of the common file systems; on Linux a longer name raises `OSError`). No file states a number: `plugins/tempergraph/docs/adr/a-check-may-lay-named-workspace-files-over-the-base-checkout.adr.md` A4 says only "a cap is decided", and `plugins/tempergraph/engine/src/tempergraph/run/checks.py` lines 569-610 read each file whole with no test. If wrong: a check that lays more or larger files is refused with a reason, and a number changes in CRO-B6, CRO-B7, CRO-AC6 and CRO-AC7 and in one constant.
- U2: Answered: the engine sees only what it hands the command: its environment less credentials and the `PYTHONPATH` it builds (`plugins/tempergraph/engine/src/tempergraph/run/commands.py` lines 230-234 and 244-293; `plugins/tempergraph/engine/src/tempergraph/run/checks.py` lines 334-398), and no code reads an interpreter's site files, `.pth` or `direct_url` files. No detection exists today. CRO-B8 refuses the entries of `PYTHONPATH` inside the workspace or main checkout, as assumption A1 of the triage note says; the routes the engine cannot see, an editable install's pointer first, are the stated limit CRO-B9.
- U3: Assumed: the four states of CRR-B5 stay (so the stop document's counts, `plugins/tempergraph/engine/src/tempergraph/observe/stop_document.py` line 212, and the run detail document stay true); a not-run entry gains `reason`, one word of the closed set CRR-B10 lists; the refusal reasons of CRO-B2, CRO-B3 and CRE-B4 are reused as written, and "not valid as a base run" is the state `not_started` with the reason `not a base run: environment reaches the workspace or main checkout`. If wrong: CRR-B5, CRR-B6 and CRR-B10 are reworded more widely, and the stop document and detail specs follow.
- U4: Answered: `commands` lists `run`, `reused`, `killed` and `not_started` today, from the run's flags (`plugins/tempergraph/engine/src/tempergraph/run/checks.py` lines 1009-1030). A killed command, a command with no turn (`_spent`, lines 504-506) and an unstarted base run (lines 342-363, 400-405) have entries, with no reason. Missing: every refused call (lines 210-225 and 365 return a run that `_added`, lines 543-545, never receives), so no entry and no count; a missing program, which `plugins/tempergraph/engine/src/tempergraph/run/commands.py` lines 257-264 returns with `not_started` false, so its entry reads `run`.

## Changed documents

- `plugins/tempergraph/docs/specs/command-run-overlay.spec.md`: edited (Purpose, `Depends on`, CRO-B6 to CRO-B9, CRO-AC6 to CRO-AC9)
- `plugins/tempergraph/docs/specs/command-run-reuse.spec.md`: edited (Purpose, `Depends on`, `Does not own`, CRR-B8 to CRR-B11, CRR-AC6 to CRR-AC9)
- `plugins/tempergraph/docs/adr/a-run-at-the-base-is-refused-when-its-environment-reaches-the-workspace.adr.md`: new, stands beside the accepted overlay record
- `plugins/tempergraph/docs/adr/a-check-may-lay-named-workspace-files-over-the-base-checkout.adr.md`: one pointer line added under its title, nothing else

## Decisions

- The triage note lists no owner decision (`Owner decisions: None`): none was answered and none took a default.
- A run at the base is refused when an inherited `PYTHONPATH` entry leads into the workspace or main checkout; the command's environment is not changed (CRE-B1 and the open question of CHK-B18 stay with the owner). Taken in the new record.
- `check-contract-and-command-runs.spec.md` is not edited: its 80 free bytes stay free, and CHK-B18's open question stays true as written.

## Architectural behaviours

- EWB-B2: met. The new behaviours name `PYTHONPATH` and no workflow, package or command of a repository; the spec of the boundary is not edited.

## Inferred behaviours

- CRO-B8, the main checkout and a symbolic link into either: the task's non-binding design names "a path entry inside the workspace or main checkout"; links are followed as `python_path_outside` does (`plugins/tempergraph/engine/src/tempergraph/run/commands.py` lines 177-190). A relative entry is not refused because it resolves from the command's folder in the base checkout.
- CRO-B8, refusal before any stored result: criterion 1 says a refused call is "never a result".
- CRO-B7, a path named twice counts once: read in `plugins/tempergraph/engine/src/tempergraph/run/checks.py` line 216 (the list is a sorted set) and CRO-B5.
- CRR-B9, a missing program reads `not_started: true`: read in `plugins/tempergraph/engine/src/tempergraph/run/commands.py` lines 257-264 (today `not_started` is false and the entry reads `run`); criterion 2 asks for "runner missing" in `commands`, and CRR-B5 derives the state from the run's flag.
- CRR-B10, the words `no time left`, `no base commit`, `folder not in base commit`, `checkout failed`, `no turn`, `left to the gate` and `limit`: read in `plugins/tempergraph/engine/src/tempergraph/run/checks.py` lines 262-263, 342-343, 359-363, 504-506 and 413-418, and CHK-B19, TRN-B7, LTG-B1 and KIL-B1. `checkout failed` also covers an overlay file that cannot be read or laid (lines 347-349 and 593-609).
- CRR-B11, `ran_and_failed` is yes for a run that `finished` with an exit code other than 0: `finished` is read in `plugins/tempergraph/engine/src/tempergraph/run/commands.py` lines 280-283; the name is the task's own suggestion.

## Open questions

- Should a run at the base also be refused, or its environment cleaned, for a package installed in editable mode that leads to the workspace (the open question of CHK-B18)? Options: a) no, the route stays the stated limit (CRO-B9); b) the engine reads an interpreter's installation for pointers before each call (option D of the new record); c) the command's environment is changed for a run at the base (option B). Until answered: a

## Left to the plan

- U5: how "byte for byte as before, cache folders included" is observed for a call refused for its environment and for a route the engine does not read: a snapshot of every path, its bytes and its executable bit of the workspace before and after the call.
- The last sentence of criterion 2 (a check that tests only the exit code is not led to treat a not-run as a failing exit): `ran_and_failed` cannot protect a check that reads `exit_code` alone, and `exit_code` of a not-run stays none (existing tests assert it). The plan chooses what its fixture shows. Candidates: the check that `plugins/tempergraph/engine/src/tempergraph/author/scaffold.py` lines 141-146 generates tests `ran_and_failed` and reads a not-run as `maybe`, which takes the route of NDC-B2 and NDC-B3; or the gate reads a FAIL whose runs hold a refused command or a missing program as environmental, as CHK-B14's own definition lists them. The second is a new gate rule: a behaviour must be written in its spec before code.
- Criterion 1's installed-pointer fixture: under CRO-B9 the pointer route returns an ordinary run (CRO-AC9 pins it), so only the `PYTHONPATH` fixture can be a must-fail of CRO-B8; the plan says which fixture proves what.
- Which reason a call gets when several apply (for example an overlay of 501 paths that also names a path with no file, or a `.git` path that the workspace does not hold) and the order of the refusals against `at_base` and the python path.
- A `.git` first component in another letter case on a case-insensitive file system; a path with short components but a total length over the system's limit; any other `OSError` or `ValueError` from the lookup of an overlay path: the plan maps each to a reason of the closed set or says why not.
- A `PYTHONPATH` entry that is empty, holds `~`, names a folder that does not exist or uses the platform's other separator, and a context whose `main_checkout` is none (`plugins/tempergraph/engine/src/tempergraph/run/checks.py` line 94).
- The entry of a refused command text: its `prefix` is empty and its `cwd` none, and its argument list is the clipped text, which the digest of CRR-B7 hashes and no entry shows.
- A refused call during the check preview: it is listed in `commands` of the `check` record as any other, while the preview's own counts (LTG-B7) keep `run`, `reused`, `killed` and `left_to_gate` only.
- `run_command` also runs script commands (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py` lines 1473-1489): a missing program flagged `not_started` must leave the script rule that fails the attempt hard unchanged.
- Existing tests: only one that pins a refusal missing from `commands`, or a raise out of `ctx.run` for a path, may change, each listed in the code report; the verification files and the one change note are the task's.

## Reach

- `plugins/tempergraph/engine/src/tempergraph/author/scaffold.py` (lines 141-146): the generated check tests `run.exit_code == 0` alone, so a not-run reads as failing.
- `plugins/tempergraph/engine/src/tempergraph/run/finalize.py` (line 51): a second refused `CommandRun` with `extra={"refused"}`, for a finalizer's command, no check record.
- `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (lines 190-195, 865-924, 993-1006, 1086-1089): `_keep_move` reads `not_started`; `run_alone` repeats the overlay refusals and the lay; `command_counts` skips `not_started`; `environmental_route` reads `not_started` and `finished`.
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 1299-1311, 1803-1811, 1829-1868): writes `command_fields` into the check record; the FAIL path reads `environmental` and the MAYBE path reads `environmental_route`.
- `plugins/tempergraph/engine/src/tempergraph/observe/stop_document.py` (lines 212-238) and `plugins/tempergraph/engine/src/tempergraph/observe/detail.py` (line 324): count and copy `commands` by state; the states do not change.

## Reading list

- `plugins/tempergraph/docs/specs/command-run-overlay.spec.md` (CRO-B1 to CRO-B9, CRO-AC1 to CRO-AC9): the behaviours the plan implements for overlay refusals, bounds and the environment
- `plugins/tempergraph/docs/specs/command-run-reuse.spec.md` (CRR-B5 to CRR-B11, CRR-AC4 to CRR-AC9): the states, reasons and the failed reading of a run
- `plugins/tempergraph/docs/adr/a-run-at-the-base-is-refused-when-its-environment-reaches-the-workspace.adr.md` (C1 to C3, F1 to F4, A1 to A3): the reasons and the routes the engine does not read
- `plugins/tempergraph/docs/adr/a-check-may-lay-named-workspace-files-over-the-base-checkout.adr.md` (Risks, A4): the accepted record the new one stands beside
- `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md` (CHK-B10, CHK-B11, CHK-B12, CHK-B14, CHK-B18, CHK-B19, line 236): the run, the base run and the open question
- `plugins/tempergraph/docs/specs/command-run-environment.spec.md` (CRE-B1, CRE-B3, CRE-B4, CRE-B7): the environment and the python path
- `plugins/tempergraph/docs/specs/not-decided-check-results.spec.md` (NDC-B2, NDC-B3): the environmental route of a result with a command that did not start
- `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (lines 207-252, 334-405, 543-610, 865-924, 993-1036, 1086-1089): the run, the overlay refusals, the base run, the record entries
- `plugins/tempergraph/engine/src/tempergraph/run/commands.py` (lines 132-190, 230-293): `CommandRun`, the python path test, the environment and the start of a process
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 1299-1311, 1473-1489, 1799-1868): the check record's fields and the routes of a result
- `plugins/tempergraph/engine/src/tempergraph/author/scaffold.py` (lines 141-146): the generated check that tests the exit code alone
- `plugins/tempergraph/engine/src/tempergraph/observe/stop_document.py` (lines 212-238): the state counts that stay true
