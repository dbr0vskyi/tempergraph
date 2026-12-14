# Triage: n6b

## Task

`batch-queue/tasks/n6b-a-base-proof-counts-a-test-that-ran-and-failed-and-the-plan-cannot-switch-it-off.md` (issue #592, follow-up of n6). In the code gate, a proving test file counts as failing without the change only when its runner ran tests at the base and one failed; a plan cannot switch the proof off or fake it; no base run starts when the gate's own commands failed. Package task for `plugins/temperspec-tgraph`.

## Acceptance criteria

1. A proving test file's base run counts as "fails without the change" only when the runner ran tests there and at least one failed or errored in a test. A base run that ran no test (nothing collected, runner or module missing, selector matching nothing, usage or collection-only outcome) is "not verified: <reason>", never proof. How "ran tests and one failed" is known with no framework named in the package: where the repository declares, next to its command for one test file, how that runner ends when tests ran and one failed (exit codes, an output pattern, or both), the declaration decides; where it declares nothing, the base run uses the SAME reading as the gate's own commands (`_ran_nothing` and the count of failed tests), and a run neither reading shows to have run a test is "not verified: nothing shows a test ran". Per proving file the evidence says: the declared command prefix, that it ran at the base with how many files laid over, its exit code, whether tests ran, and one verdict: `fails without the change`, `passes without the change` or `not verified: <reason>`; when the repository declares no source folders it adds once "A base run sees whatever source its command's environment gives it." No argument or output text beyond today's gate evidence. Must-fail fixtures (real gate runs): a new test whose base run ran no test is "not verified", counted; one that passes at the base fails the gate. Must-pass: a test that imports a module the change adds (PTB-B4, second scenario) still goes on; the report says how that case is told from an undeclared helper's, or that the package cannot and the owner is asked.
2. A plan cannot switch the proof off or fake it. The command for a proving file is the repository's declared command when it declares one; where it declares none, the plan's proof-table command is used only when every word after the runner is the test file's own path, else the file is "not verified: the plan's command carries an argument that is not the file". A proving row whose base proof could not be made (no command, refused, not run, ran no test, argument refused) is listed with its reason in one counted evidence line (`Base proof: <n> fail without the change, <n> pass, <n> not verified`), and the code judge and the independent review are told it is a fact of the check, not a "maybe". Must-fail fixtures both ways: a plan command that adds `-k` or a path of a file the change adds is "not verified"; with a declared command the declared one runs.
3. When a verification command failed in the same check (environmental ones included), no base run of a proving file is started and `ts-code-without` is graded not applicable with that reason; a second visit with unchanged test files starts none (as built), a changed test file one, and the starts stay in the spend record (`ts-code-spend`). A fixture run with a failing verification command proves 0 starts.
4. Everything else as on the base: the gate's own comparison with the base, `ts-code-empty`, the guard rows, the not-applicable grades, `ts-code-without` as the one criterion that carries the findings, proven by existing tests. Existing tests change by one rule: only one that pins the evidence line's form `at the base: run|reused|not run` or the count of base runs of a trip back may change; each is listed with its reason.

## Intent

- Goal: the "passes/fails without the change" proof of a proving test file can no longer be earned by a base run that ran no test, nor be switched off or faked by the plan's own command, and the gate does not spend base runs when its own commands already failed.
- In scope: the base-run verdict (ran tests and one failed), a repository declaration of how a runner ends, the command rule for a proof-table command, the counted `Base proof` evidence line and its hand to the judges, skipping base runs after a failed verification command, the specs `proving-tests-at-the-base` and `repository-commands`, judge briefs, a change note, tests.
- Out of scope: per-test decisions inside a file; Q70 and Q71; engine changes (`n5b`); this repository's own declaration (`n6c`); the accepted record on environmental failures (not changed).
- Assumptions:
  - A1: the "proposed design" (a key beside `test_file_commands`) is not binding, but some declaration key is needed for AC 1. If wrong: the declaration is made another way and RCM-B12 to B14 are written differently.
  - A2: "ran tests and one failed" for undeclared runners reuses the gate's own readings (`RAN_NOTHING`, `RAN_SOME`) as the task says. If wrong: the verdict reader is a new one and PTB behaviours change.
  - A3: the changed test files count (a proving file changed by the run) decides "a changed test file starts one" as PTB-B10 already does. If wrong: the reuse key changes.
  - A4: the 30,720-byte limit of the two specs holds with the added behaviours. If wrong: a spec is split or compressed.

## Existing documents

- `plugins/temperspec-tgraph/docs/specs/proving-tests-at-the-base.spec.md`: PTB-B1 to B12; says a file fails at the base on any non-zero exit (PTB-B4, B7, B9) and that the proof-table command is used when it names the file (PTB-B3); nothing on ran-no-test, extra arguments, a counted line or skipping after a failed verification
- `plugins/temperspec-tgraph/docs/specs/repository-commands.spec.md`: RCM-B12 to B14 declare the file command, helpers and python path; no key says how a runner ends
- `plugins/temperspec-tgraph/docs/specs/code.spec.md`: `ts-code-without`, `ts-code-empty` (the gate's own ran-nothing reading), `ts-code-spend`, `ts-code-base`
- `plugins/tempergraph/docs/specs/command-run-overlay.spec.md`: CRO-B1 to B9; base-run overlay; the environment limit (CRO-B8)
- `plugins/temperspec-tgraph/docs/adr/a-failing-command-the-change-did-not-cause-is-environmental.adr.md`: accepted, not changed; AC 3 does not contradict it (it only skips base proofs)
- `plugins/temperspec-tgraph/docs/specs/package-neutrality.spec.md`: package names nothing of a repository

## Architectural behaviours

- PNT-B1: meets. A new declaration key and evidence wording must name no repository's spec, record or folder; the task says so itself.
- EWB-B6: meets. The task asks nothing of the engine and stops with a workflow-neutral statement if it needs something.
- EWB-B7: meets. The need is only this workflow's, so it stays in the package.

## Uncertainties

- U1 data: what does the declaration look like, and what does a runner's "ran and one failed" end with (exit codes, a pattern, or both; per command prefix)? Shapes which behaviours RCM-B12 gets and how PTB-B4 reads a verdict. Route: code
- U2 existing behaviour: how is a test that imports a module the change adds (PTB-B4 second scenario) told from an undeclared helper whose import errors at the base? Shapes PTB-B4 and the verdict reader; the task allows that the package cannot, and the owner is asked. Route: owner
- U3 terms: "failed or errored in a test" against a collection error; where the declaration is silent, the gate's `RAN_SOME` counts only passed/failed, so an error-only count may read "not verified". Shapes the verdict rule. Route: code
- U4 life cycle: AC 3 "when a verification command failed in the same check": does it cover a command that failed with no comparison done, one escalated as environmental, and a retry visit in which the command passes? Shapes the not-applicable rule. Route: code
- U5 existing behaviour: PTB-B9 (a pass with no `python_path` is "not verified") and AC 1's one-time source-limit sentence overlap; which wins where a base run also ran no test? Shapes PTB-B9 wording. Route: code
- U6 limits: how are `n` counts of the `Base proof` line made for guard rows and reused runs? Detail for the evidence form. Route: plan
- U7 limits: the specs are close to 30,720 bytes (PTB 16,770 and RCM 22,077 are within, but added text must fit). Detail. Route: plan

## Gaps

- G1 spec update: a base run that ran no test is not proof, and the verdict reading (declared, else the gate's own reading). Owner `plugins/temperspec-tgraph/docs/specs/proving-tests-at-the-base.spec.md`; PTB-B4, B7, B9 say any non-zero exit fails at the base. Searched the spec for "ran no test", "collected", "ran nothing": nothing. Findable
- G2 spec gap: a repository's declaration of how a test-file runner ends when tests ran and one failed. Owner `plugins/temperspec-tgraph/docs/specs/repository-commands.spec.md` (beside RCM-B12). Searched it and the capability list for "exit code", "pattern", "ran and": nothing. Findable
- G3 spec update: a proof-table command whose every word after the runner is not the file is "not verified". Owner `plugins/temperspec-tgraph/docs/specs/proving-tests-at-the-base.spec.md`; PTB-B3 accepts any command that names the file. Searched for "argument": nothing. Findable
- G4 spec gap: the counted `Base proof` evidence line, the per-file evidence content, and its being a fact of the check for the judges. Owner `plugins/temperspec-tgraph/docs/specs/proving-tests-at-the-base.spec.md` (PTB-B11 only names run/reused/not run). Searched for "Base proof", "fact": nothing. Findable
- G5 spec update: no base run is started when a verification command failed in the same check; `ts-code-without` is not applicable with that reason. Owner `plugins/temperspec-tgraph/docs/specs/proving-tests-at-the-base.spec.md` (PTB-B12) with `code.spec.md` `ts-code-spend`. Searched for "verification command failed" in the PTB spec: nothing. Findable
- G6 decision needed: how the package tells a test that imports a module the change adds from an undeclared helper's import error, or states that it cannot. Owner `plugins/temperspec-tgraph/docs/specs/proving-tests-at-the-base.spec.md`. Only the owner can accept the loss. Owner decision

## Owner decisions

- G6: How is a base run of a test that fails on a module the change adds told from one that fails on an undeclared helper?
  - Options: a) it is not told: any base run that ran a test and failed counts as failing, and an undeclared helper is the repository's to declare; b) a failure whose output names a module the change adds is "not verified"; c) every failure whose cause is an import error is "not verified"
  - Default: a
  - If wrong: a test that uses an undeclared helper passes the proof for a wrong reason, or a test that needs a module the change adds is marked unproven
- U2: Same decision as G6 as it bears on the verdict reader (answered with G6).
  - Options: a) as G6 a; b) as G6 b; c) as G6 c
  - Default: a
  - If wrong: as G6

## Route

- Deliver: code
- Route: discovery
