A check may run a command at the run's base commit with a named set of workspace files laid over the clean base checkout, and gets the command's result there (issue: #592 as its first need; hand-over #617; related #591)

Ready (2026-12-14), standard. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture workflow that names no workflow; the engine names no workflow, no test framework and no command of a repository. The package half (a proving test fails at the base, #592) is a separate request, written after this lands; nothing of a package is built or asked about here.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Known to bear on it, read before the plan:

- `check-contract-and-command-runs.spec.md`: CHK-B18 (a command at the base, in a clean checkout), CHK-B19 (a run at the base that cannot start), CHK-B20 (its reuse key), CHK-B21 (the checkout leaves nothing behind), CHK-B13 (a stored run and its key), CHK-B14 (a check's evidence). `command-run-reuse.spec.md`: CRR-B1 to CRR-B7 (the key in the workspace, the paths a call leaves out, the check record's list of commands). The command turn specs and CLRD-B1 to CLRD-B11 (limits): built, unchanged here.
- Records: `a-check-runs-a-command-at-the-runs-base-in-a-checkout-the-engine-makes` (the checkout and its refusals), `a-result-at-the-base-commit-is-shared-by-the-units-of-a-thread` (widened it: no unit, no visit in the base key), `a-stored-command-run-is-keyed-on-the-trees-content` and `a-stored-command-run-leaves-out-the-paths-a-check-names` (the safety of reuse: a result is returned only for the tree it was measured on). An accepted record is never rewritten: this change is a new record that names the base-checkout record and what it widens, with a one-line pointer in that record.

## Measured

Base: trunk `8721badb6`, engine 0.12.0 (unreleased). Paths under `plugins/tempergraph/engine/src/tempergraph/`.

- `CheckContext.run()` (`run/checks.py`, near line 206) takes `at_base`, `reuse`, `python_path`, `leave_out`; no argument names files to lay over a checkout. `leave_out` is only the reuse key's list of paths that do not count (CRR-B3), for a run in the workspace.
- `_run_at_base_here()` (near line 309) runs the command in `self._checkout(base)` (near line 509), which calls `git.base_checkout()` (`git.py`, near line 287): `clone --shared --no-checkout`, then `checkout --detach <base>`. Nothing is copied into it afterwards.
- `base_reuse_key()` (`run/checks.py`, near line 537) hashes argv, program, folder, base commit and python path: no workspace file. So two calls that differ only in a workspace file share one result.
- `run/check_worker.py` (near line 176) makes the base folder outside the workspace and removes it in `finally` (CHK-B21); it passes the call's arguments through and has no overlay.
- `tests/test_check_at_base.py` (16 tests; CHK-AC8 to CHK-AC11) covers the clean checkout, the refusals, the reuse and the clean-up only.
- Searched specs, records and code for an overlay, a patch applied at the base, a worktree helper and `leave_out` at the base: none. `observe/overlay.py` is a view of run files and unrelated. So the capability is missing; a package cannot run a new or changed test file against the base's source today.
- Budget: `check-contract-and-command-runs.spec.md` is 30,573 bytes of 30,720 (147 free); `command-run-reuse.spec.md` is 10,370.

## Acceptance criteria

1. A check may ask for a command to run at the base commit with a named set of workspace files laid over the clean base checkout: paths relative to the workspace, added or changed files only, named by the check's own code and read from no setting. It gets the command's result there, marked as run at the base. Proven through a fixture run: a command that prints a file shows the workspace's bytes for a named file and the base's bytes for every other file. Must-fail: a source file changed in the workspace and not named is NOT visible to the command; the checkout holds the base plus exactly the named files.
2. The run's own workspace and its git state (status, index, branch list, worktree list, refs) are byte for byte as before, with the check returning, raising or ended at its limit; the overlaid checkout is gone (CHK-B21). A named path that is absent, is outside the workspace, is a symlink out of it, or lies in the state root is refused, not skipped: the command does not start and the record says why. Each is a must-fail fixture.
3. The stored result of an overlaid run is keyed on the base commit, the command and the content of the named files: a changed named file gives a new run; an unchanged one is returned as reused, with no checkout and no turn of the machine. The key never equals the key of the plain at-base result (CHK-B20) or of the workspace result (CHK-B13): a fixture that asks for the same command both ways starts it twice. The check's record says, for the command, that it ran at the base with an overlay and names the paths (paths only, no content). The long-command turn and the time limits apply as for any command.
4. Everything else is as on the base: with no overlay named, key, run, record and checkout are today's, proven by the existing tests unchanged.

Existing tests change by one rule: only a test that pins the exact key or exact record fields that criterion 3 widens may change, and each is listed in the report with its reason; a change to any other existing assertion is a finding.

Each new test drives a real fixture run through `run` (never a function on a hand-built context), carries the id of the spec behaviour it proves, and must FAIL on the base commit; the report says how that was shown (the argument is refused there).

The specs state the behaviour within their 30,720-byte budgets, measured with `wc -c`. `check-contract-and-command-runs.spec.md` has 147 bytes free: new behaviour goes to `command-run-reuse.spec.md` or a spec of its own, and CHK-B18 and CHK-B20 get at most a pointer. Generated files stay as the generators write them. One change note, with a human `line` of at most 25 words and a `group` already in use (`Checks`), goes in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json`; version numbers and note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script, a command outside `tempergraph.commands.json` or the full suite.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_check_at_base.py tests/test_checks.py tests/test_reuse_key_content.py tests/test_finished_command_rows.py tests/test_contract_tables.py` (add each test file the run creates), `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

- An argument of `run()` beside `at_base`, such as the list of overlay paths; it needs `at_base`, and an overlay with no base is refused as CHK-B19 refuses.
- Checkout once, then copy the named files over it in a folder made for the call, so a plain at-base run of the same context stays clean; each path resolved and checked inside the workspace before any copy.
- The key adds the sorted paths and a digest of each file's bytes and executable bit, under a tag that no other key carries.

## Out of scope

- Which files a package names, which tests it treats as proof, and what a package does with the result (the package request for #592, after this).
- Deleted or renamed files in the overlay; a patch or diff as input; overlay for a run in the workspace.
- A command's time limit (built: CLRD) and the machine's turn (built); #591.

Likely files: `run/checks.py`, `run/check_worker.py`, `git.py` (if the copy lives there), `run/nodes.py` (the check record), `docs/specs/command-run-reuse.spec.md` or a new spec, a new decision record with a pointer in `a-check-runs-a-command-at-the-runs-base-in-a-checkout-the-engine-makes`, tests beside them, one change note.

Must not run beside a request that edits `run/checks.py`, `run/check_worker.py` or the check record in `run/nodes.py`, nor beside `n1` (`run/nodes.py`, `run/judging.py`) when it edits the record. May run beside a package-only request.

After it lands (outside the run): the package request for #592 (a proving test fails at the base) is written then. It will use the overlay argument of `ctx.run` with the plan's test files named by the package's check, the result's overlay record and its reuse key to run each proving test once per visit, and the refusals as findings.
