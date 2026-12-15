A command a check runs at the base commit gets a cleaned environment: the source folders the caller names come first, taken from the base checkout, and the path variables that point into the live workspace or the main checkout are repointed or removed, while ordinary commands keep today's environment exactly (answers the open question of CHK-B18; follow-up of `n5b`)

Ready (2026-12-15), standard. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names no workflow; the engine names no workflow, no suite and no command of a repository.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Start note (2026-12-15, operator): the owner decided the direction of this request on 2026-12-15 (queue documents, the decisions of that day). Where this request says a new test must be shown to fail on the base commit, that proof is made at the landing review, outside the run; inside the run the report says, by reading the base code, why each new test would fail there, and a missing base run is not a blocker for any gate.

Owner decision (2026-12-15). A command run at the base gets a cleaned environment: the source folders declared for the repository, taken from the base checkout, come first on its path, and the known path variables that point into the live workspace or the main checkout are removed or repointed. Ordinary commands (not at the base) keep today's environment exactly.

Known to bear on it, read before the plan:

- `command-run-overlay.spec.md` (16,499 bytes): CRO-B8 (a base call whose `PYTHONPATH` reaches the workspace or main checkout is refused) and CRO-B9 (routes the engine does not look at are not refused), both added by the landing of `n5b`; CRO-AC8, CRO-AC9. `check-contract-and-command-runs.spec.md` (30,655 bytes): CHK-B12, CHK-B18, CHK-B19 and CHK-B18's open question (base checkout ahead of an installed copy; "until answered: no"). `command-run-environment.spec.md` (9,131): CRE-B1 (a command gets the engine's own environment less credentials, `PYTHONPATH` included: this stands for ordinary commands), CRE-B3, CRE-B4, CRE-B7.
- Accepted records, never rewritten: `a-run-at-the-base-is-refused-when-its-environment-reaches-the-workspace` (chooses the refusal; this request narrows it), `a-check-runs-a-command-at-the-runs-base-in-a-checkout-the-engine-makes` (its Risks name the editable install and the open question) and `a-check-may-lay-named-workspace-files-over-the-base-checkout`. The change is a NEW record stating the rule for base runs and that ordinary commands still inherit (CRE-B1 stands), with a one-line pointer in each of the first two where it is narrowed.

## Measured

Base: trunk `238876cc1`, engine 0.12.1 (unreleased). Paths under `plugins/tempergraph/engine/src/tempergraph/`.

- Source folders: the engine does not read `python_path` from a repository's `tempergraph.commands.json`; a workflow package reads it and passes it as the `python_path` argument of `ctx.run` (CRE-B3), a list of folders relative to the workspace. A base call with `python_path` puts the base checkout's folders first (CRE-B7; `run/checks.py` near line 400, `python_path_value` in `run/commands.py` near line 219) and keeps every inherited `PYTHONPATH` entry after them.
- Environment: `command_env` (`run/commands.py` near line 256) copies `os.environ` less credential names; `run_command` (near line 267) builds `PYTHONPATH` from it. The engine's command code names no other path variable; `python_path` and `PYTHONPATH` are the vocabulary to keep.
- Detection that landed: `environment_reaches` (`run/commands.py` near line 200) reads only the `PYTHONPATH` entries; `CheckContext.run` refuses before any key or store (`run/checks.py` near line 232, reason `ENVIRONMENT_REFUSAL`, line 42) and so does `run_alone` (near line 918). A refused call is `not_started`.
- Not covered, as CRO-B9 states: an editable install. Import order puts `PYTHONPATH` entries before the interpreter's site folders, so a module that the declared base folders hold wins over a path file that leads to the workspace; a module the base lacks and the workspace holds can still be imported through that file. Whether it already holds for a fixture is for the run to measure.
- Tests: `tests/test_base_run_environment.py` (near lines 128 to 171), `tests/test_command_run_overlay.py` (near line 563), `tests/test_command_environment.py`.

## Acceptance criteria

1. A command run at the base with `python_path` gets the base checkout's source: the engine's `PYTHONPATH` names the workspace (or the main checkout, or a link into either), the workspace holds a changed source file that the base commit lacks in that form, and a Python command that prints which version of a module it imports prints the base's, with the call a started run (`not_started` false) whose record reads `at_base: true`. Proven with a fixture workflow whose check makes the call, driven through `run`, for two routes: (i) an inherited path variable, and (ii) an editable-install style path file in a site folder that leads to the workspace, the base's version being the one loaded in both. Afterwards the workspace is byte for byte as before. Must-fail: (i) is refused on the base; if (ii) already passes on the base by import order, its test pins that and the report says why.
2. A base call with no `python_path` is cleaned as well (an inherited entry into the workspace or main checkout is repointed to the same place of the base checkout where the base holds it, else removed, and the command starts); the refusal of CRO-B8 applies only to what the engine can neither repoint nor remove, and the spec states which case that is. A `PYTHONPATH` that names a folder outside both stays in the command's path, in its order, after the base's folders. Reuse keys are as before (CRO-B5, CHK-B20).
3. The limit that remains is stated in the spec: the mechanisms of other languages, a file a command reads by an absolute path, and a module only the workspace's path file holds. A new decision record states the rule for base runs and that ordinary commands still inherit (CRE-B1 stands for them), with the pointers named above; CHK-B18's open question becomes a pointer, and CRO-B8 and CRO-B9 are rewritten to the new rule.
4. Ordinary commands (`at_base=False`, and every command run by `ctx.run` in the workspace or by a script) get the environment of today, byte for byte: the same variables and the same `PYTHONPATH`, proven by `tests/test_command_environment.py` and the CRE tests unchanged, plus one new test that compares what a workspace command receives with and without a base call in the same check. Everything else is as on the base: CRO-B2, CRO-B3, CRO-B6, CRO-B7, CHK-B19, CHK-B21.

Existing tests change by one rule: only a test that pins the refusal of a base call for an inherited entry the engine can now repoint or remove may change (the CRO-B8 refusal tests and CRO-AC9's editable and variable cases where the new rule differs); each is named in the report with its reason, and any other changed assertion is a finding. Each new test carries its spec behaviour id and drives a real fixture run through `run`.

The specs stay within 30,720 bytes (`wc -c`): `check-contract-and-command-runs.spec.md` has 65 free and gets a pointer that replaces the open question; the rule goes to the CRO and CRE specs. Generated files stay as the generators write them. One change note, with a human `line` of at most 25 words and the `group` `Checks`, goes in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.1.json`. No criterion depends on a step running the verification verb, a generator script, a command outside `tempergraph.commands.json` or the full suite.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_base_run_environment.py tests/test_command_run_overlay.py tests/test_command_environment.py tests/test_check_at_base.py tests/test_contract_tables.py` (add each new test file), `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

- One function that takes the engine's `PYTHONPATH` value, the workspace, the main checkout and the base checkout and returns the cleaned value; `run_command` applies it only when told the call is at the base, in the one place both `run` and `run_alone` reach.
- Compare entries as `environment_reaches` does; repoint by the path relative to the workspace.

## Out of scope

- The environment of ordinary commands; variables of other languages; files read by absolute path; a read-only sandbox for base runs; the choice of source folders (the package's).

Likely files: `run/commands.py`, `run/checks.py`, `docs/specs/command-run-overlay.spec.md`, `docs/specs/command-run-environment.spec.md`, `docs/specs/check-contract-and-command-runs.spec.md` (pointer), a new decision record with pointers in two accepted records, tests beside them, one change note.

Must not run beside a request that edits `run/checks.py`, `run/commands.py` or the check record in `run/nodes.py`.
