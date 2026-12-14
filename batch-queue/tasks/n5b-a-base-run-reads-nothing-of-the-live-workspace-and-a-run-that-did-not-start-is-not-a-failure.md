A command a check runs at the base, with or without files laid over it, cannot read or write the live workspace through what the engine controls, says what it cannot control, and a run that did not start cannot be taken for a failing one (issue: #592; hand-over #617; follow-up of `n5`)

Ready (2026-12-14), standard. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names no workflow; the engine names no workflow, no test framework and no command of a repository.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Start note (2026-12-14, operator): where this request says a new test must be shown to fail on the base commit, that proof is made at the landing review, outside the run (a step of this workflow can run only read-only git and the declared test commands). Inside the run it is enough that the report says, by reading the base code, why each new test would fail there. The missing base run is not a blocker for any gate.

Known to bear on it, read before the plan:

- `command-run-overlay.spec.md`: CRO-B1 to CRO-B5 (built by `n5`, trunk `1c77c9aa9`). `check-contract-and-command-runs.spec.md`: CHK-B12 and CRE-B1 of `command-run-environment.spec.md` (a command gets the engine's own environment less credentials, on purpose: CRE-B1 pins that `PYTHONPATH` reaches it), CHK-B18 (its open question, near line 236: should a run at the base put the checkout ahead of an installed copy; "until answered: no"), CHK-B19, CHK-B21, CHK-B14. `command-run-reuse.spec.md`: CRR-B6, CRR-B7. Records `a-check-may-lay-named-workspace-files-over-the-base-checkout` (Risks: editable install; A4: no cap) and `a-check-runs-a-command-at-the-runs-base-in-a-checkout-the-engine-makes`. An accepted record is never rewritten: the change is a new record with a one-line pointer.
- Owner question, not settled here: whether a command at the base may be given an environment other than the engine's own. CRE-B1 and CHK-B18 state the inherited environment on purpose for every command, and CHK-B18 holds the question open. If a design needs a changed environment for base runs, stop and ask the owner. Criterion 1 is written so that it is met without that change.

## Measured

Base: trunk `1c77c9aa9`, engine 0.12.0 (unreleased). Paths under `plugins/tempergraph/engine/src/tempergraph/`. Read from the landing review of `n5`; each point read on trunk.

- Environment: `command_env` (`run/commands.py`, near line 228) copies `os.environ` less credential names. With `PYTHONPATH` at the workspace, or an editable install of the project, a command at the base imports the live workspace's source and writes `__pycache__` into it. Measured at the landing: also with `python_path=["."]` (the checkout's folders go first, the rest of the path stays). `command-run-overlay.spec.md` does not state the limit; the record and CHK-B18's open question do.
- Not-run states: a refused call (`run/checks.py`, near lines 211 to 224 and the overlay refusal near line 213) returns `CommandRun(not_started=True, exit_code=None, finished=False)` and is not added to `self.runs`, unlike the unstarted run near line 262. So the check record's `commands` has no entry and the environmental route (`environmental_route`, near line 1086) never sees it. `CommandRun` (`run/commands.py`, near line 133): a check that tests `exit_code != 0` alone reads `None` as a failure.
- Paths: `_overlay_refusal` (`run/checks.py`, near line 238) has no test of a `.git` first component (accepted when the workspace's `.git` is a folder), calls `Path.resolve` and `is_file` on the raw string (a NUL byte raises `ValueError`, a name over the limit raises `OSError`), and limits neither the number nor the size of the files; `_overlay_checkout` (near line 577) makes a full checkout for each call.
- Tests of `n5` (`tests/test_command_run_overlay.py`) call `ctx.run` on a hand-built context; none drives a fixture workflow through `run` for a command at the base.

## Acceptance criteria

1. A command run at the base, with or without an overlay, cannot read or write the live workspace through what the engine controls, and the spec states what the engine cannot control. Proven through a fixture workflow whose check makes the call, driven through `run`, with the engine's own environment led to the workspace (a path variable at the workspace, or an installed pointer to it, set by the fixture): the workspace holds a changed source file the base lacks, and the command either does not see it, or the engine detects the exposure and the call is reported as not valid as a base run, never as a result, with the reason in the record. Afterwards the workspace is byte for byte as before the call, cache folders included. Must-fail: a fixture whose command imports the changed file and is returned as an ordinary base result. The run chooses how; it does not change the environment of a command without the owner's answer (see above).
2. A refused call and every other state in which a command did not run to its end at the base (refused, not started, killed, no turn, runner missing) appear in the check record's `commands` with a reason from a closed set and the paths, never content. The result type shows a not-run to any reader that asks whether the command failed: a check that asks "did the command fail at the base" gets yes only when the command ran to its end there (a method or property on the result, or another way the run picks). Existing call sites keep working. Must-fail: a fixture check that tests only the exit code is not led to treat a not-run as a failing exit.
3. A path whose first component is `.git`, a path with a NUL byte, a name over the limit, and a list over a stated cap on the number and total size of the files are refusals (`not_started`, reason, no checkout), not exceptions. The cap is stated in the spec. Each is a must-fail fixture: on trunk the first is laid and the next two raise.
4. Everything else is as on the base: a call with no overlay and a clean environment, the key (CRO-B5, CHK-B20), the clean-up (CHK-B21) and the refusals of CRO-B2 and CRO-B3 as today, proven by the existing tests.

Existing tests change by one rule: only a test that pins a refusal missing from the check record's `commands`, or that pins a raise out of `ctx.run` for a path, may change; each is listed in the report with its reason. Each new test carries its spec behaviour id, drives a real fixture run through `run` (never a function on a hand-built context) and must FAIL on the base commit.

The specs stay within 30,720 bytes (`wc -c`): `check-contract-and-command-runs.spec.md` has 80 free and gets at most a pointer; the new behaviour goes to `command-run-overlay.spec.md` or a spec of its own. Generated files stay as the generators write them. One change note, with a human `line` of at most 25 words and the `group` `Checks`, goes in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json`; version numbers and note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script, a command outside `tempergraph.commands.json` or the full suite.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_command_run_overlay.py tests/test_check_at_base.py tests/test_checks.py tests/test_contract_tables.py` (add each test file the run creates), `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

- State the limit in CRO and detect the exposure the engine can see (a path entry inside the workspace or main checkout) before the command starts; what it cannot see is the stated limit.
- A not-run reads through one method on `CommandRun`, such as `failed_to_run_to_end` or `ran_and_failed`; the refused return goes through the same `_added` the unstarted ones use.
- Refusals before any `resolve` of the raw name; a cap beside the other overlay limits.

## Out of scope

- Changing the environment of commands in the workspace (CRE-B1), and the open question of CHK-B18 unless the owner answers it.
- Which files a package names and what it does with a result (the package request `n6`).
- Deleted or renamed files in an overlay; the shared limit history of an overlaid and a plain run.

Likely files: `run/checks.py`, `run/commands.py`, `run/nodes.py` (the check record), `docs/specs/command-run-overlay.spec.md`, a new decision record with a pointer in the record of `n5`, tests beside them, one change note.

Must not run beside a request that edits `run/checks.py`, `run/commands.py` or the check record in `run/nodes.py`, nor beside `n1`. May run beside a package-only request, but `n6` is written to build on trunk without it.
