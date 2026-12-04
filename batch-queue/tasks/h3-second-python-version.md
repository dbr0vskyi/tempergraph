A run's change is tried on the oldest supported Python before it lands, or its result says plainly that it was not (issue: #419)

Ready (2026-12-04), small. Slot 1, after `h4`; nothing waits on it. Area: the package `plugins/temperspec-tgraph` and the repository's own declaration; no engine change is expected.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint.

## Measured

- `HAND-CHANGES.md`: 1 row of 89. After the landing of `o3` (#321), CI on the trunk failed on Python 3.11 only: argparse there leaves the words after a bare `--` unparsed. Fixed by hand in `0e8be28e`.
- CI runs the suite on 3.11 and 3.12 (`.github/workflows/ci.yml`); `requires-python` is `>=3.11` (`plugins/tempergraph/engine/pyproject.toml`).
- The machine the runs are made on, 2026-12-04: one interpreter, Python 3.13.5; no 3.11 or 3.12; no `uv`, `pyenv`, `tox` or `nox`; a container runtime is installed (version 29.1.1) and holds no Python image. So the code gate verifies on a version CI does not run, and the oldest supported one is first tried by CI after the push.
- The gates run only commands the repository declares (`tempergraph.commands.json`, RCM-B1, RCM-B4): `pytest`, `python -m pytest`, `python3 -m pytest`, `ruff check`, `ruff format --check`, `mypy`, `claude plugin test`.

## Acceptance criteria

1. Where the oldest supported Python can be had on the machine (an interpreter of that version, or a container runtime with an image of it), the test files the run's change touched are run on it before the run's outcome, and a failure there is a finding the code step is sent, with the version and the failing test.
2. Where it cannot be had, the run goes on and its result states "not verified on Python <version>" where a lander reads it (the code report and the pull request text); nothing says or implies that it was verified.
3. The version is read from the repository's own declaration and is written into no workflow package; a repository that declares none gets neither the run nor the line.
4. Held as two cases through the package's gate in a stand-in run: a test that fails on the older version only is a finding when the older version is at hand, and "not verified" when it is not.

The specs state the behaviour within their byte budgets, each new test carries the id it proves, and the package suite and `ruff check` pass. The tests stand in for the second interpreter with a declared command that a fixture controls, never by replacing the function that decides.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/temperspec-tgraph && python -m pytest tests/test_temperspec.py` with each test file the run creates, and `cd plugins/temperspec-tgraph && ruff check .`.

## Proposed design (not binding)

Checked: `repository-commands.spec.md` (RCM-B1 to RCM-B9), `code.spec.md` (`ts-code-verify`), `outcome-gate.spec.md` (OGT-B16, OGT-B17), `pull-request-description.spec.md`, `command-run-environment.spec.md`, `killed-commands.spec.md`; decision records `the-regenerations-of-a-repository-are-declared-beside-its-commands`, `a-failing-command-the-change-did-not-cause-is-environmental`. No accepted record was found that this request conflicts with. Discovery may choose otherwise and says why.

- The smallest thing: the repository declares, beside its commands, one optional command for "the oldest supported Python" and the version it stands for. The code gate runs it on the touched test files after the plan's own commands. A command that reports "not available" (no interpreter, no runtime, no image) gives the line of criterion 2 and is not a failure.
- On this machine the command would be a container run of a Python 3.11 image with the checkout mounted read-only and the engine installed inside. It needs the image pulled once and the dependencies installed per run or kept in a built image; discovery measures the time on the touched files only (the full engine suite takes 1,582 s here on 3.13 and is not run twice).
- A failure of the second version that the base shows too is environmental as today (the record above); it is still stated in the result.
- The alternative, the landing running it (`h2c`, question 4): later and cheaper, but a failure then is one more hand change. The code gate is preferred.
- 3.12 is not asked for: one row in four days does not pay for two more suites; the oldest version is where a newer-only construct fails.

## Out of scope

Running the whole suite twice; a Windows or macOS run; installing interpreters on the machine (the operator's act: with a 3.11 interpreter or image present, criterion 1 applies; without, criterion 2).

Likely files: `tempergraph.commands.json` or a file beside it, `workflow/temperspec/checks.py`, `prompts/code.md`, `docs/specs/repository-commands.spec.md`, `docs/specs/code.spec.md`, `docs/specs/pull-request-description.spec.md`, tests; the version files and one change note.

Must not run beside: a request that edits the package's `workflow/temperspec/checks.py` or `code.spec.md` (`h1`, `i287`, `i291`, `i307b`, `i134j`, `r1-discovery`, `r3-suite-reuse`, `i83b`, `i83c`, `i203b`, `m2`, `r2`, `r4`, `r5`, `r6`). May run beside an engine-only run. Expected lane: standard (quick if triage finds the change within the quick limits).

Order: slot 1, after `h4`.
