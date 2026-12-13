The cause-analysis session of the improvement loop is given no calibration case, and `improve propose --patch` gives a patch the person's path only when the engine classifies the call as a person's, so neither the analysis nor an agent can read or change the cases a proposal is graded on (issue: #590; follow-up of n3; hand-over #617)

Ready (2026-12-13), standard. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names no workflow; the engine names no workflow, no suite and no command of a repository.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Known to bear on it, read before the plan:

- `proposal-case-isolation.spec.md` (PCI-B1 to PCI-B4, landed in n3; the new behaviour goes here, 5,681 bytes). `cause-analysis.spec.md`: CAN-B5, CAN-B6, CAN-B30, CAN-B22 (28,108 bytes). `proposer-brief.spec.md`: PBR-B3 (the cause file). `judge-calibration.spec.md`: JCL-B11, JCL-B4.
- `caller-provenance.spec.md`: PRV-B1 to PRV-B5, PRV-B8, PRV-B11 to PRV-B14, PRV-B18 (how the engine tells a person from an agent; read its introduction: provenance is accounting, a refusal on it fails toward the more careful side). `label-proposals-and-bulk-confirmation.spec.md`: LPC-B1, LPC-B13 (an agent's label is a proposal, an agent never confirms). `improvement-proposals.spec.md`: PRP-B13, PRP-B16 (30,521 bytes, 199 free: no new text there beyond a pointer).
- Decision records `calibration-cases-split-tune-and-holdout` and `classify-callers-by-the-strongest-signal`.

## Measured

Base: trunk `138131603`, engine 0.12.0 (unreleased). Paths under `plugins/tempergraph/engine/src/tempergraph/`. Found by the landing review of n3 (findings 2 and 3), re-read on this commit.

- `improve/analysis.py` near line 418 (`ask`): the cause-analysis session runs with `workdir=package_dir`, the live package folder (`spec.package_root`, near line 488), tools read, search and list. `_covered` (near line 347) leaves `evals/` out of the copy it guards, so `evals/` stays in the folder the session reads. The calibration cases there are not marked `tune`. The analysis record's cause, place and candidates are written by `improve/proposer_brief.py` (`cause_offer`, near line 73) into the cause file the proposer reads. A case a holdout reader opened can reach the proposer as free text.
- `cli/improve.py` near line 725: `improve propose --patch` calls `prp.record(..., author="person", ...)` with no read of the caller; the `propose` parser (near line 171) has no caller options. `evals label` (near line 440) and `evals confirm` (near line 491) call `env.caller(a)` and `provenance.decide`, and an agent there records a proposal and no label. So a Claude Code tool child that runs `--patch` gets the path where `evals/` may be patched (PCI-B1 refuses it for `proposer` and `loop` only) and a weakening is kept (`proposals.py` near line 631).
- Tests: `tests/test_proposal_case_isolation.py` drives `--patch` as a person only (its last test); no test runs `improve analyse` with a session that opens `evals/`.

## Acceptance criteria

1. The cause-analysis session is given no file under the package's `evals/`, and no case of the package is shown to it; the cases stay readable to every other reader while it runs and are byte-identical after it, in failure too. A fixture drives `improve analyse` with a stand-in session that lists and opens every file of the folder it is given, against a package whose reviewed `holdout` cases hold a marker string, and shows: it finds no file of `evals/`; neither the analysis record nor the cause file the proposer is then given holds the marker; every case is still `holdout`; during the session a second reader sees the live `evals/` (a trial or run reads it while the analysis runs). A session that fails, and one that changes the package (CAN-B6), leave `evals/` unchanged. MUST-FAIL: the session lists `evals/` on the base, so the new test fails there; the report says how that was shown (the run may run that one test file on the base commit).
2. A call of `improve propose <workflow> <cluster> --patch` gets the person's path only when the engine classifies it `person` (PRV-B13: S5 a terminal on standard input and output, no S2 host marker, no S6 declaration other than `person`). "An agent, as the engine identifies one today" is: S2 `CLAUDE_CODE_CHILD_SESSION=1` (PRV-B2), or S6 `--caller agent` or `--as-agent` (PRV-B10, PRV-B18). `pipeline` and `unknown` (PRV-B7, PRV-B8) never get it either. `improve propose` takes the caller options of PRV-B18. For a caller that is no person the patch meets the rules of the proposer: `evals_touched` (PCI-B1) and the other refusals of PRP-B16, weakening included; the run states in the PCI spec whether it is recorded under the author `proposer` or refused with exit 2 and says why; no new `author` value unless the spec of PRP-B13 can hold it. `--relayed` is not a way to the person's path here, because no phrase of PRV-B24 names this verb; the spec says so. A fixture drives the real command in a subprocess: a patch that edits a brief and a case label, from (a) a call with the S2 marker, (b) `--as-agent`, (c) no terminal and no marker, (d) a call with S2 that passes `--caller person` (exit 2 `caller_conflict`, nothing written, PRV-B5), (e) a terminal person (drafted, as on the base). MUST-FAIL: (a), (b), (c) are `drafted` on the base, so the test fails there; same report demand. A weakening patch from (a) is refused as for a proposer.
3. Everything else is as on the base: a person's patch from a terminal, the proposer's and the loop's drafting, the refusals of PRP-B16 and PCI-B1 to PCI-B4, the cause analysis of a package with no `evals/`, its records and its cap, proven by the existing tests unchanged. Existing tests that change are, by rule, only those that drive `improve propose --patch` or `improve analyse` with a caller that is not a person or with a session that reads `evals/`; each is listed in the report with its reason, and a change to any other existing assertion is a finding.

The new behaviour is stated in `proposal-case-isolation.spec.md` (PCI-B5 and following, with acceptance lines), which stays within 30,720 bytes (`wc -c`); `improvement-proposals.spec.md` (199 bytes free), `cause-analysis.spec.md` (28,108) and `caller-provenance.spec.md` (28,246) get a pointer line at most. Each new test carries the id of the behaviour it proves. The generated files stay as the generators write them. Version numbers and change-note ids are assigned at merge; the change adds one note, with a human `line` of at most 25 words and the `group` `Improvement loop`, to `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json`. No criterion depends on a step running the verification verb, a generator script, a command outside `tempergraph.commands.json` or the full suite.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_proposal_case_isolation.py tests/test_proposals.py tests/test_cause_analysis.py tests/test_cause_analysis_cli.py tests/test_provenance.py tests/test_label_proposals.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

- Analysis: run the session in a copy of the package without `evals/`, not in the live folder with `evals/` moved away: runs and trials read the live `evals/` meanwhile.
- Propose: read `env.caller(a)` once before any write, as `evals label` does; pass the author from the kind.

## Out of scope

- Whether a person's patch may touch `evals/`; reads outside the tools (the decision record's Risk); #589, #598 to #600, #596, #597, #607 and #618 (trial rules and calibration figures); #612 to #616.
- The grader trial's case set, its digest and the restore of `evals/` in `propose`: request `n3c`.

Likely files: `improve/analysis.py` (`ask`, `analyse`), `cli/improve.py` (`propose`), `improve/proposals.py` (`record`), `docs/specs/proposal-case-isolation.spec.md`, tests, one change note.

Must not run beside a request that edits `improve/trials.py`, `improve/calibration.py`, `improve/proposals.py`, `improve/analysis.py` or `cli/improve.py`, and not beside `n3c`; run `n3c` after it.
