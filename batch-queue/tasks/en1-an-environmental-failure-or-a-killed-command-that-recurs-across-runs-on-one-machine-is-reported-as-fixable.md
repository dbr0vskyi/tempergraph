# An environmental failure, a killed command or a step time limit that recurs across runs on one machine is reported as fixable

Ready (2027-01-01), stream C (fixes of confirmed loop and engine issues), ENGINE (generic), `plugins/tempergraph`. Every criterion is stated for any workflow and proven with an engine fixture that names none. Small to medium; one run, target 25 USD. A slice of #415: its third row, widened to every finding of class `infra`. The other three rows stay in #415.

Start note (operator, written by an agent). The owner's words quoted:
- "isn't it an engine issue? our goal is to build self-improved workflows which could be better just by running them" (2026-12-23);
- on 2026-12-31, the owner asked that the engine issues observed and confirmed be fixed.

Issue #415 with the comment of 2027-01-01.

Evidence:
- A finding of class `infra` files only when at least `environment.min_machines` machines recorded it (ENC-B2 to ENC-B4, `improve/filing.py:281-286`). The value is 2, with provenance `default_no_data`.
- On this machine, from 2026-11-25 to 2027-01-01, the operator answered 28 environmental pauses in 26 runs and 28 time-limit pauses in 16 runs. Several had a fixable cause that came back: tests that read the caller's sign-in, a launch environment's temporary folder, a full disk (#751), an exit-code-only comparison (#591).
- No environmental issue was filed from this machine. `local` is not among the reason words `improve held` lists.
- Point 6 of the ADR `loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate` says an environment cause "is filed when it can be fixed and recorded when local to one machine".
- The comment of 2027-01-01 on #415 asked the owner whether recurrence on one machine counts as "can be fixed". The owner answered on 2027-01-01, "Go with recommended what is related to analysis": it does. A failing thing that recurs across runs on one machine reaches a person; true machine load stays local.

Known to bear on it, read before the plan:
- the specs of environment causes (`environment-causes`, ENC), killed commands (`killed-commands`), repeat classes (`repeat-classes`, RPC-B2, RPC-B11), held findings (`loop-held-findings`), check failure findings, command run environment, and improvement data (IMD-B23);
- the ADR named above;
- the code `improve/filing.py`, `improve/causes.py`, `improve/hold.py`, the `improve held` printer;
- #415, #591, #751, #585, #296, #414, #699.

## Acceptance criteria

1. A finding of class `infra` whose failing thing recurs across runs on one machine is reported as fixable, and counted by runs. The failing thing is the failed test ids, the command's prefix, or the unit whose step reached its time limit. A finding whose failing thing does not recur stays `local`, whatever the number of machines.
2. A killed command and a step time limit are counted the same way as criterion 1. They are no longer filed as a workflow fault only because a retry then passed with the workspace unchanged (#414).
3. How recurrence is told (which rule of the loop and which count) is stated in the spec through a rule the loop already has. A number the rule needs names its owner and provenance in the spec (IMD-B23). No number appears in code without a spec behaviour that names it.
4. A finding on two or more machines files as today.
5. The `host` side (usage limits, sign-in) stays unfiled.
6. `improve held` and the loop summary list the findings recorded `local`, with their runs and failing thing.
7. Tests, model-free, each failing at the base:
   - the same failing test id in more than one run on one machine (reported);
   - different failing ids in each of several runs (stays `local`);
   - the same on two machines (as today);
   - a killed command of one prefix in two runs (reported), and in one run (`local`);
   - a `host`-side finding (never files);
   - `improve held` showing `local`.
8. For a recorded thread, the read command that `tw1` adds shows these findings and their decision.
9. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide. Ids are numbered on with each spec's own prefix, and each spec stays within the spec rule's size limit.

The fails-on-the-base proof is made at the landing review.

Version and notes: one note in the engine's changelog file of the unreleased version (`src/tempergraph/data/changelog/`, next free id read at the run's base), written for a user. It says that on a single machine, a test or command that keeps failing for machine reasons is now reported as something to fix, instead of being kept as local noise. The line stays within the limit the release-content rule sets.

Verify: the repository's declared commands for the engine, each whole-suite command written exactly as `tempergraph.commands.json` declares it (no added option); the test files the run adds or touches may also be run alone with `-n 0`; `ruff check src tests`; `mypy` on the changed source files.

## Out of scope

- How a check decides a failure is environmental (#591, #751).
- Time limits' values.
- The other three rows of #415.
- Cleaning temporary folders (#296).

Must not run beside:
- `la1` (both change the filing rules);
- `tw1`, `of1` and `dc2` (they edit `improve/causes.py` or `improve/filing.py`). This run starts from a base that holds `tw1` (criterion 8);
- `ob1` (it changes the check record whose failed ids criterion 1 reads).

It may run beside `sg3` and `lx1`, whose files are other ones.

`op2` (live) edits `run/runner.py` and `cli/main.py`: no overlap expected; if the plan finds one, it says so. `dr1` (live, same stream) must have landed; `vo1` (queued, same stream, package only) goes first. `aq1` and `s6` touch other files.

Likely files (under `plugins/tempergraph/engine/` unless noted): `src/tempergraph/improve/filing.py`, `improve/causes.py` (the `command_killed` and `step_timeout` class), the `improve held` printer, their tests, `../docs/specs/environment-causes.spec.md` and the killed-commands spec, and the changelog file.
