# Hand-off: n5b

## Problem

A command a check runs at the base can read and write the live workspace through the engine's own environment, and the specs state neither a limit of that isolation nor that the refusal for it comes before a stored result. A call that is refused, cannot be started or ends early is missing from, or has no reason in, the check record's `commands`, and the result type has no reading of "the command ran to its end and failed", so a not-run can be taken for a failing exit. Overlay paths with a `.git` first component, a NUL byte or an over-long name, and an unbounded list, are not refused by name.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/command-run-overlay.spec.md` (CRO-B5, CRO-B8, CRO-B9, CRO-AC8, CRO-AC9), `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md` (CHK-B19 and CHK-B20 name the refusal of CRO-B8) and the record `plugins/tempergraph/docs/adr/a-run-at-the-base-is-refused-when-its-environment-reaches-the-workspace.adr.md`
- G2: `plugins/tempergraph/docs/specs/command-run-reuse.spec.md` (CRR-B8, CRR-B9, CRR-B10, CRR-AC6, CRR-AC7, CRR-AC8)
- G3: `plugins/tempergraph/docs/specs/command-run-reuse.spec.md` (CRR-B11, CRR-AC9; CRR-B9 for the run that never started)
- G4: `plugins/tempergraph/docs/specs/command-run-overlay.spec.md` (CRO-B6, CRO-B7, CRO-AC6, CRO-AC7)

## Uncertainties closed

- U1: Assumed: at most 500 distinct paths (the length of `changed_paths` in CHK-B10, `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md` line 39), at most 33,554,432 bytes (32 MiB) in all, and no path component over 255 bytes (the limit of the common file systems; on Linux a longer name raises `OSError`). No file states a number: `plugins/tempergraph/docs/adr/a-check-may-lay-named-workspace-files-over-the-base-checkout.adr.md` A4 says only "a cap is decided", and `_read_overlay` and `_overlay_checkout` in `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (lines 604-645) read each named file whole and test no count, size or name. If wrong: a check that lays more or larger files is refused with a reason, and a number changes in CRO-B6, CRO-B7, CRO-AC6 and CRO-AC7 and in one constant.
- U2: Answered: before a start the engine can compare only what it holds: its own environment, which `command_env` copies less credentials (`plugins/tempergraph/engine/src/tempergraph/run/commands.py` lines 256-260), and the folders it puts first on `PYTHONPATH` (`python_path_value` and `run_command`, lines 219-224 and 279-281). No engine code reads an interpreter's site files, `.pth` files or `direct_url` files: in engine code `PYTHONPATH` appears only in `commands.py`, in `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (lines 247-248) and in `plugins/tempergraph/engine/src/tempergraph/executors/mcpconfig.py` (line 93), a launch that is not a check's. CRO-B8 refuses the entries of `PYTHONPATH` inside the workspace or main checkout, as assumption A1 of the triage note says (`environment_reaches`, `commands.py` lines 200-216); the routes the engine cannot see, an editable install's pointer first, are the stated limit CRO-B9.
- U3: Assumed: the four states of CRR-B5 stay (so the stop document's counts, `plugins/tempergraph/engine/src/tempergraph/observe/stop_document.py` line 212, and the run detail document stay true); a not-run entry gains `reason`, one word of the closed set CRR-B10 lists; the refusal reasons of CRO-B2, CRO-B3 and CRE-B4 are reused as written, and "not valid as a base run" is the state `not_started` with the reason `not a base run: environment reaches the workspace or main checkout`. If wrong: CRR-B5, CRR-B6 and CRR-B10 are reworded more widely, and the stop document and detail specs follow.
- U4: Answered: `commands` lists `run`, `reused`, `killed` and `not_started` (`command_entries`, `plugins/tempergraph/engine/src/tempergraph/run/checks.py` lines 1046-1069; the closed set of states is `COMMAND_STATES`, `plugins/tempergraph/engine/src/tempergraph/observe/stop_document.py` line 212). On the base commit a killed command, a command with no turn (`_spent`) and an unstarted base run (`_run_at_base_here` and `_unstarted`) had entries with no reason; a refused call returned a run that `_added` never received, so it had no entry and no count; a missing program was returned with `not_started` false, so its entry read `run`. CRR-B8, CRR-B9 and CRR-B10 close these.

## Changed documents

- `plugins/tempergraph/docs/specs/command-run-overlay.spec.md`: edited (Purpose, `Depends on`, CRO-B5 and CRO-B8 wording, CRO-B6 to CRO-B9, CRO-AC6 to CRO-AC9)
- `plugins/tempergraph/docs/specs/command-run-reuse.spec.md`: edited (Purpose, `Depends on`, `Does not own`, CRR-B8 to CRR-B11, CRR-AC6 to CRR-AC9)
- `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`: edited (CHK-B19 and CHK-B20 name CRO-B8; the `Depends on` row of the overlay spec names it; 30,707 of 30,720 bytes)
- `plugins/tempergraph/docs/adr/a-run-at-the-base-is-refused-when-its-environment-reaches-the-workspace.adr.md`: new, stands beside the accepted overlay record
- `plugins/tempergraph/docs/adr/a-check-may-lay-named-workspace-files-over-the-base-checkout.adr.md`: one pointer line added under its title, nothing else

## Decisions

- The triage note lists no owner decision (`Owner decisions: None`): none was answered and none took a default.
- A run at the base is refused when an inherited `PYTHONPATH` entry leads into the workspace or main checkout; the command's environment is not changed (CRE-B1 and the open question of CHK-B18 stay with the owner). Taken in the new record.
- The refusal comes before any stored result: CHK-B20 and CRO-B5 return an earlier run only for a call CRO-B8 does not refuse, and CHK-B19 lists the refusal among the ways a run at the base does not start. The check contract takes pointers only: CHK-B18 is left as written because its sentence has 485 of the 500 characters and CHK-B19 is the behaviour that lists every case in which a run at the base does not run; the open question of CHK-B18 (an installed copy) stays true as written and agrees with CRO-B9.
- The leads the check preview prints once the check contract is an edited spec were there before this run and name nothing the run wrote: the row `executor-interface.spec.md` under its `Depends on` (line 26) that no behaviour links, and pairs of accepted records that name each other with no pointer line each way. They are left: removing the row and adding pointer lines to accepted records are changes outside the task.

## Architectural behaviours

- EWB-B2: met. The new and changed behaviours name `PYTHONPATH` and no workflow, package or command of a repository; the spec of the boundary is not edited.

## Inferred behaviours

- CRO-B8, the main checkout and a symbolic link into either: the task's non-binding design names "a path entry inside the workspace or main checkout"; links are followed as `python_path_outside` does (`plugins/tempergraph/engine/src/tempergraph/run/commands.py` lines 184-197). A relative entry is not refused because it resolves from the command's folder in the base checkout (`environment_reaches`, lines 200-216).
- CRO-B8, CHK-B19, CHK-B20 and CRO-B5, the refusal before any stored result and the refused run reading `at_base: true`: criterion 1 says a call refused for its environment is reported "never as a result"; read in `plugins/tempergraph/engine/src/tempergraph/run/checks.py` lines 230-241 (the environment is tested before `_alone_hit` and `_run_at_base`) and lines 382-388 (the stored-result lookup comes later); CHK-B19 says a run at the base that cannot start reads `at_base: true`.
- CRO-B7, a path named twice counts once: read in `plugins/tempergraph/engine/src/tempergraph/run/checks.py` line 218 (the list is a sorted set) and CRO-B5.
- CRR-B9, a missing program reads `not_started: true`: criterion 2 asks for "runner missing" in `commands` and CRR-B5 derives the state from the run's flag; read in `plugins/tempergraph/engine/src/tempergraph/run/commands.py` lines 287-291 (on the base commit the missing program returned `not_started` false and its entry read `run`).
- CRR-B10, the words `no time left`, `no base commit`, `folder not in base commit`, `checkout failed`, `no turn`, `left to the gate` and `limit`: read in `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (`no time left` lines 290-291 and 371-372, `no base commit` 373-374, `folder not in base commit` 390-391, `checkout failed` 379-380 and 393-394, `no turn` 538-541, `left to the gate` 446-452, `limit` 1058) and in CHK-B19, TRN-B7, LTG-B1 and KIL-B1. `checkout failed` also covers an overlay file that cannot be read or laid.
- CRR-B11, `ran_and_failed` is yes for a run that `finished` with an exit code other than 0: read in `plugins/tempergraph/engine/src/tempergraph/run/commands.py` lines 163-166 and 307-310; the name is the task's own suggestion.

## Open questions

- Should a run at the base also be refused, or its environment cleaned, for a package installed in editable mode that leads to the workspace (the open question of CHK-B18)? Options: a) no, the route stays the stated limit (CRO-B9); b) the engine reads an interpreter's installation for pointers before each call (option D of the new record); c) the command's environment is changed for a run at the base (option B). Until answered: a

## Left to the plan

- U5: how "byte for byte as before, cache folders included" is observed for a call refused for its environment and for a route the engine does not read: a snapshot of every path, its bytes and its executable bit of the workspace before and after the call.
- The last sentence of criterion 2 (a check that tests only the exit code is not led to treat a not-run as a failing exit): `ran_and_failed` cannot protect a check that reads `exit_code` alone, and `exit_code` of a not-run stays none (existing tests assert it). The plan chooses what its fixture shows. Candidates: the check that `plugins/tempergraph/engine/src/tempergraph/author/scaffold.py` lines 141-146 generates tests `exit_code == 0` and could test `ran_and_failed` and read a not-run as `maybe`, which takes the route of NDC-B2 and NDC-B3; or the gate reads a FAIL whose runs hold a refused command or a missing program as environmental, as CHK-B14's own definition lists them. The second is a new gate rule: a behaviour must be written in its spec before code.
- Criterion 1's installed-pointer fixture: under CRO-B9 the pointer route returns an ordinary run (CRO-AC9 pins it), so only the `PYTHONPATH` fixture can be a must-fail of CRO-B8; the plan says which fixture proves what.
- The order in which the code takes the refusals and their reasons when several apply (for example an overlay of 501 paths that also names a path with no file): the code tests the command text, the overlay, the python path and then the environment, all before a key (`plugins/tempergraph/engine/src/tempergraph/run/checks.py` lines 212-234); the plan keeps or changes the order it fixed in `plugins/tempergraph/docs/plans/n5b.plan.md`, section 0.
- The refusal of CRO-B8 and a stored result: the fixture of CRO-AC8 proves it for a call with no overlay (`plugins/tempergraph/engine/tests/test_base_run_environment.py` lines 132-134 and 145-146); a call with an overlay and a stored result (CRO-B5), and a run held from a run alone (KIL-B10, `_alone_hit`, lines 567-576), which the code also answers only after the environment is tested, have no case there. The plan says whether each needs one.
- The entry of a run that holds no reason: CRR-B10 says no other word, and `command_entries` falls back to `not started` (`plugins/tempergraph/engine/src/tempergraph/run/checks.py` line 1058). Every check path sets a reason; a run rebuilt from a stored document or built elsewhere (`plugins/tempergraph/engine/src/tempergraph/run/finalize.py` line 51) may hold none. The plan settles the fallback (`plugins/tempergraph/docs/tasks/n5b.review.md`, finding 3).
- An overlay path whose lookup raises another error than `OSError` or `ValueError`: `Path.resolve()` raises `RuntimeError` for a symbolic-link loop on Python 3.11 and 3.12, and a name with a lone surrogate outside U+DC80 to U+DCFF raises `UnicodeEncodeError` when its bytes are counted (`plugins/tempergraph/docs/tasks/n5b.review.md`, findings 1 and 2; `_overlay_refusal`, `plugins/tempergraph/engine/src/tempergraph/run/checks.py` lines 250-280). The plan maps each to a reason of the closed set or says why not. Also a `.git` first component in another letter case on a case-insensitive file system, and a path with short components but a total length over the system's limit.
- A `PYTHONPATH` entry that is empty, holds `~`, names a folder that does not exist or uses the platform's other separator, and a context whose `main_checkout` is none (`plugins/tempergraph/engine/src/tempergraph/run/checks.py` line 96): `environment_reaches` skips an empty, relative or `~` entry and compares only the workspace when there is no main checkout (`plugins/tempergraph/engine/src/tempergraph/run/commands.py` lines 200-216).
- The entry of a refused command text: its `prefix` is empty and its `cwd` none, and its argument list is the clipped text, which the digest of CRR-B7 hashes and no entry shows.
- A refused call during the check preview: it is listed in `commands` of the `check` record as any other, while the preview's own counts (LTG-B7) keep `run`, `reused`, `killed` and `left_to_gate` only (`command_counts`, `plugins/tempergraph/engine/src/tempergraph/run/checks.py` lines 1030-1043).
- A refused call is a command that did not start, so a check that returns `MAYBE` after it takes the environmental route that NDC-B2 states for "a command run of it did not start" (`environmental_route`, `plugins/tempergraph/engine/src/tempergraph/run/checks.py` lines 1125-1128); before CRR-B8 such a result took the `not_decided` route. NDC-B2 and NDC-B3 are not edited and already say it; the plan decides whether a case of `plugins/tempergraph/docs/specs/not-decided-check-results.spec.md` needs a test (`plugins/tempergraph/docs/tasks/n5b.review.md`, finding 5).
- `ctx.run` also runs a script's command (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py` lines 1467-1481): a missing program flagged `not_started` must leave the script rule that fails the attempt hard unchanged, since it reads `finished`, `exit_code` and `extra["error"]`.
- Existing tests: only one that pins a refusal missing from `commands`, or a raise out of `ctx.run` for a path, may change, each listed in the code report; the verification files and the one change note are the task's.

## Reach

- `plugins/tempergraph/engine/src/tempergraph/author/scaffold.py` (lines 141-146): the generated check tests `run.exit_code == 0` alone, so a not-run reads as failing.
- `plugins/tempergraph/engine/src/tempergraph/run/finalize.py` (lines 47-56): a second refused `CommandRun` with `extra={"refused"}` and no reason, for a finalizer's command, no check record.
- `plugins/tempergraph/engine/src/tempergraph/observe/hooks.py` (lines 188-202): calls `run_command` and reads `exit_code`, `timed_out` and `extra["error"]`, not `not_started`.
- `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (lines 190-197, 900-934, 1030-1043, 1125-1128): `_keep_move` reads `not_started`; `run_alone` repeats the environment test (line 913), the overlay refusals and the lay; `command_counts` skips `not_started`; `environmental_route` reads `not_started` and `finished`.
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 1298-1311, 1790-1811, 1854): writes `command_fields` into the check record; the MAYBE path reads `environmental_route`.
- `plugins/tempergraph/engine/src/tempergraph/observe/stop_document.py` (lines 212-238) and `plugins/tempergraph/engine/src/tempergraph/observe/detail.py` (line 324): count and copy `commands` by state; the states do not change.

## Reading list

- `plugins/tempergraph/docs/specs/command-run-overlay.spec.md` (CRO-B1 to CRO-B9, CRO-AC1 to CRO-AC9): the behaviours for overlay refusals, bounds and the environment, and CRO-B5, which now names the refusal
- `plugins/tempergraph/docs/specs/command-run-reuse.spec.md` (CRR-B5 to CRR-B11, CRR-AC4 to CRR-AC9): the states, reasons and the failed reading of a run
- `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md` (CHK-B13, CHK-B18, CHK-B19, CHK-B20, CHK-AC8, CHK-AC9, line 236): the run at the base, the cases in which it does not start, the reuse of its result and the open question
- `plugins/tempergraph/docs/adr/a-run-at-the-base-is-refused-when-its-environment-reaches-the-workspace.adr.md` (C1 to C3, F1 to F4, A1 to A3): the reasons and the routes the engine does not read
- `plugins/tempergraph/docs/adr/a-check-may-lay-named-workspace-files-over-the-base-checkout.adr.md` (Risks, A4): the accepted record the new one stands beside
- `plugins/tempergraph/docs/specs/command-run-environment.spec.md` (CRE-B1, CRE-B3, CRE-B4, CRE-B7): the environment and the python path
- `plugins/tempergraph/docs/specs/not-decided-check-results.spec.md` (NDC-B2, NDC-B3): the environmental route of a result with a command that did not start
- `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (lines 209-280, 363-452, 538-580, 604-645, 900-934, 1030-1075, 1125-1128): the run, the refusals in their order, the base run, the record entries
- `plugins/tempergraph/engine/src/tempergraph/run/commands.py` (lines 132-216, 256-320): `CommandRun`, the python path test, the environment test, the environment and the start of a process
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 1298-1311, 1436-1499, 1790-1811, 1854): the check record's fields, a script's command and the routes of a result
- `plugins/tempergraph/engine/src/tempergraph/author/scaffold.py` (lines 141-146): the generated check that tests the exit code alone
- `plugins/tempergraph/engine/src/tempergraph/observe/stop_document.py` (lines 212-238): the state counts that stay true
- `plugins/tempergraph/engine/tests/test_base_run_environment.py` (lines 84-168): the fixture driven through `run` that proves CRO-AC8, with its stored result
- `plugins/tempergraph/docs/plans/n5b.plan.md` (section 0, rows 2.1 and 2.4): the plan the step edits in place
- `plugins/tempergraph/docs/tasks/n5b.review.md` (findings 1 to 6): the review of the earlier build, which the plan settles or answers
