At the code gate and the outcome gate, a failing verification command is environmental only when every test failing at the gate also fails at the base, where the repository declares how to read the failing test names; elsewhere the exit-code rule stays and says so (issue: #591)

Ready (2026-12-15), standard. PACKAGE (temperspec), `plugins/temperspec-tgraph`: it changes one workflow's own checks and specs and asks nothing of the engine. Where this request needs something the engine does not do, it stops and states the need in workflow-neutral terms.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Start note (2026-12-15, operator): the owner decided the direction of this request on 2026-12-15 (queue documents, the decisions of that day). Where this request says a new test must be shown to fail on the base commit, that proof is made at the landing review, outside the run; inside the run the report says, by reading the base code, why each new test would fail there, and a missing base run is not a blocker for any gate.

Owner's decision (2026-12-15), quoted: "Supersede: compare failures. A change that breaks more tests than the base is no longer read as environmental. The comparison needs to know which tests failed, so on repositories that declare no way to read that, the old exit-code rule stays as the fallback; a flaky base test can now cause a false 'not environmental'."

Known to bear on it, read before the plan:

- Record `a-failing-command-the-change-did-not-cause-is-environmental` (`plugins/temperspec-tgraph/docs/adr/`): its body has no status line; the owner's decision and the landing reviews treat it as accepted, so never edit its body. It chose "same exit code" (option A), rejected comparing failing lines (option D: timings and paths in lines, a parser per tool, only the last lines kept) and says a new failure behind an old one escalates. The new record supersedes it and restates what still holds.
- `code.spec.md`: `ts-code-base`, `ts-code-touch`, `ts-code-passes`, `ts-code-empty`, `ts-code-signature`, `ts-code-answered`. `outcome-gate.spec.md`: OGT-B16 (the same comparison). `repository-commands.spec.md`: RCM-B12 to RCM-B15 (`test_file_commands`, `test_file_failures` with `exit_codes` and `pattern`, per command). The package names no test framework (`tests/test_package_neutrality.py`).

## Measured

Base: trunk `238876cc1`. Lines are of `workflow/temperspec/checks.py` unless stated.

- `_compared` (near line 2998): runs the command at the base once per visit (reuse); same non-zero exit makes it environmental (near line 3019); a different exit with no changed file named in the output is environmental too (near line 3023); `RAN_NOTHING` and `RAN_SOME` (near lines 2937 to 2940) give "verified nothing" first. `_run_commands` (near line 3053) calls it with `compare=True` at the code gate (near line 3402) and the outcome gate (near line 3681).
- `_signature` (near line 2955) reads failing ids with a built-in pattern for two runners and keys the once-per-run answer (`_base_answered`).
- `traceability.test_file_failures` (near line 88) reads, for a command the repository lists under `test_file_commands`, only `exit_codes` and `pattern`: whether a test failed, not which. No key yet lists failing test names. The kept tail is 40 lines (CHK-B12); `CommandRun.output_path` holds the whole output, which the package already reads.
- Live evidence (2026-12-15, a run on this repository): the package's suite exited 1 at the gate and 1 at the base; 1 test failed at the base, 5 at the gate (4 broken by the change); the gate called it environmental and paused; a person found it by reading both outputs.
- This repository declares `test_file_failures` for five commands and no names reading. Free bytes against 30,720: `code.spec.md` 18,700; `repository-commands.spec.md` 6,500; `proving-tests-at-the-base.spec.md` 570.

## Acceptance criteria

1. A repository can declare, next to a command it already lists, how the failing test names of that command's output are read, and a failure is environmental only when the names failing at the gate are a subset of those failing at the base. The declaration is a field of the existing `test_file_failures` entry (keyed by the command prefix, so a verification command that starts with it is covered) unless the report shows the entry cannot carry it; an invalid declaration declares nothing. The names are read from the whole output (`output_path`), never from the kept tail alone. Proven by real runs of the package on a fixture repository with a stand-in runner that prints failing names: more tests failing at the gate than at the base (a name new at the gate) is not environmental, the code step retries and the evidence names the new tests (names only, at most 5, then a count; no output text); the same set, or a subset (a base test that passes at the gate changes nothing), is environmental. The outcome gate does the same (OGT-B16).
2. Where nothing is declared for the command, today's exit-code rule applies unchanged and the evidence says that only exit codes were compared; where a reading is declared but names no failing test at the gate although the command failed, the failure is not decided by names: it is not environmental, the step retries, and the evidence says that no failing test was read. A run that ran no test stays "verified nothing" at the gate and at the base as today, a collection error that fails the same at the base included. Fixtures: nothing declared with more failures at the gate (still environmental, evidence says exit codes only); a declared reading with an empty gate list.
3. What a person sees and what a `proceed` covers. The pause of an environmental result by names shows, per command, how many tests failed at the gate and at the base and that every one at the gate also failed at the base; a base test that no longer fails is counted, not named. The once-per-run answer (`ts-code-signature`, `ts-code-answered`) stands, at a later gate, only for failing names inside the set it was given for; a later failure with a name outside it pauses again. Must-fail: a later gate with a new name pauses.
4. A new decision record supersedes `a-failing-command-the-change-did-not-cause-is-environmental` (the old one gains one pointer line and nothing else): it restates what still holds, states the exit-code fallback and its reason, and the flaky-base risk (a chance failure at the base can make a failure "not environmental": a retry, never a silent pass). `code.spec.md` (`ts-code-base`, `ts-code-touch`) and `repository-commands.spec.md` state the rule; `ts-code-base` and the key are rows a test of the package proves.

Everything else is as on the base: base exit 0, a run that did not finish, `ts-code-empty`, the base run's reuse, `ts-code-without`.

Existing tests change by one rule: only one that pins "same exit code is environmental" for a command with a declared reading, or the old text of `ts-code-base`, may change; each is listed with its reason. Each new test drives a real fixture run through the package's `start`/code check, never a function on a hand-built context, and the report says why it fails on the base.

Specs stay within 30,720 bytes (`wc -c`): `proving-tests-at-the-base.spec.md` is near it and gets a pointer at most; new behaviour goes to `code.spec.md` or a spec of its own. Generated files: by the regeneration step or at merge. One change note (`line` at most 25 words, `group` `Plans`) goes in `plugins/temperspec-tgraph/changes/0.9.1.json` (`0.9.0.json` is released and never edited). No criterion depends on a step running the verification verb, a generator script, a command outside `tempergraph.commands.json` or the full suite.

Verify: `cd plugins/temperspec-tgraph && python -m pytest tests/test_code_base.py tests/test_base_failures.py tests/test_base_failures_run.py tests/test_runner_not_started_run.py tests/test_repository_commands.py tests/test_outcome_gate.py tests/test_gate_criteria.py tests/test_package_neutrality.py` (add each test file the run creates) and `cd plugins/temperspec-tgraph && ruff check .`.

## Proposed design (not binding)

- A `names` pattern (one capture group per line) in the `test_file_failures` entry; `_compared` compares the sets before the exit-code branches.

## Out of scope

- This repository's own declaration of a names pattern (a follow-up edit of `tempergraph.commands.json`); the proving-test base run (`ts-code-without`); the engine; the items of request `p6`.

Likely files: `workflow/temperspec/checks.py`, `traceability.py`, `docs/specs/code.spec.md`, `repository-commands.spec.md`, a new decision record, tests, one change note.

Must not run beside a request that edits the package's `workflow/temperspec/checks.py`, `traceability.py` or `outcome.json` (`p6` included). May run beside engine requests.
