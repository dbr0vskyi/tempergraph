# Triage: o2b

## Task

`batch-queue/tasks/o2b-wait-timeout.md`: `wait` at its time limit exits with its own code (124), `--timeout 0` waits with no limit, and `wait --any` can ignore threads that were already not running (slice 2 of #320). Engine only (`plugins/tempergraph`).

## Acceptance criteria

1. A `wait` that ends because its time limit passed exits 124, a code no run outcome uses, and its output keeps `reason: timeout` and names the threads that still run. A run that failed with exit 5 and a wait that timed out can be told apart by the exit code alone.
2. `wait --timeout 0` waits with no time limit; a negative value is refused as a usage error; `wait --help` states both, the default and the meaning of 124.
3. The exit-code contract says so wherever it is stated: CON-B12 and CON-B13 with the generated table, DUR-B5 and DUR-B16, the running guide and each skill that holds an exit table. The change note is marked `breaking`, names every caller in the repository that tests a `wait` result for 5 (skills, guides, hooks, tests, scripts) and says what each does now; none of them is left testing for 5 at a timeout.
4. A caller can ask `wait --any` to ignore threads that were already not running when the wait began, so the wait ends on the first of the others; without the option the behaviour is as `o2` left it.
5. `wait` still writes nothing to the state root (DUR-AC3, by the test with file hashes). The specs state the behaviour within their byte budgets; each new test carries the id of the criterion it proves; the engine suite, `ruff check src tests` and `mypy` pass.

## Intent

- Goal: an orchestrating session can tell a wait that ran out of time from a run that failed or spent its budget by the exit code alone, can wait without a limit, and can wait for the first of the threads still running without being ended at once by threads that stopped earlier.
- In scope: exit 124 for a wait's timeout (single and `--any`, including the case where the run lock is held); `--timeout 0` as no limit and a negative value refused; the help text of `wait`; the contract tables and specs that state the exit code; the callers that test for 5 at a timeout; an option of `wait --any` that skips threads already stopped at the first poll; one breaking change note in engine 0.12.0.
- Out of scope: `wait --until <state>`; a wait over every running thread of the state root; a queue that starts the next run (#38); ending `wait <thread>` on a gate verdict; the text of the `operate` skill beyond its exit table; version numbers, change-note ids and generated files (stamps, `authoring.json`, diagram, outcome revision).
- Assumptions:
  - A1: the owner decision of 2026-12-02 (124, `reason: timeout` kept, 0 means no limit) is final and needs no new decision. If wrong: CON-B12/B13, DUR-B5/B16 and the wait-verb spec are rewritten again.
  - A2: the proposed record `exit-codes-as-caller-contract` is still proposed on the base branch, so it may be edited; no accepted record is contradicted. If wrong: a pointer or superseding record plus an owner decision is needed.
  - A3: `o2` and `o4-operate-skill` have merged on the base (the task notes `o2`; `o4` is read at discovery). If wrong: the skill exit tables differ from what is assumed.
  - A4: the option of criterion 4 is a flag of `wait --any`, with the name left to the plan. If wrong: the spec's behaviour wording changes.

## Existing documents

- `plugins/tempergraph/docs/specs/contracts.spec.md`: CON-B12 (states and decisions) and CON-B13 (exit codes), CON-AC6 drift test; stops at 5, no 124.
- `plugins/tempergraph/docs/specs/durability-and-resume.spec.md`: DUR-B5 (wait), DUR-B16 (`wait --any`, exits 5 with state `running` at the timeout), DUR-B18, DUR-AC3, DUR-AC14, DUR-AC17.
- `plugins/tempergraph/docs/specs/wait-verb.spec.md`: WTV-B1 to WTV-B11, including WTV-B3 (`stopped_before_wait`), WTV-B5 (lock held, exit 5), WTV-B9/B10 (default timeout, 0 and negatives refused with exit 2), WTV-AC3, WTV-AC4, WTV-AC6.
- `plugins/tempergraph/docs/specs/cli-help.spec.md`: CLI-B33 and CLI-AC24, the `wait --help` text (names exit codes 0, 2, 3, 4, 5).
- `plugins/tempergraph/docs/specs/engine-cli.spec.md`: CLI-B12 (status, events, logs and wait).
- `plugins/tempergraph/docs/specs/plugin-shell.spec.md`: SHL-AC8 (operator skill's waits use `wait --any`).
- `plugins/tempergraph/docs/adr/exit-codes-as-caller-contract.adr.md`: status proposed; fixes the exit table.
- `.tempergraph/capabilities.md`: no spec is marked `Kind: architecture`.

## Uncertainties

- U1 failures: what does `wait --any` do under the new option when every named thread was already not running at the first poll (nothing left to wait for)? Shapes the behaviour written for the option and its exit code. Route: docs
- U2 names: the name of the option for criterion 4. Detail; the task's design only says "a flag of `wait --any`". Route: plan
- U3 existing behaviour: WTV-B5 (lock held by a resume) and the other places that today exit 5 at a timeout (DUR-B16, WTV-AC3/AC4/AC6, CLI-B33) must all move to 124; which other specs, tests, skills, hooks and scripts test a wait result for 5 is not listed by the task. Shapes the set of behaviours reworded and the change note. Route: code
- U4 limits: `--timeout 0` waits with no limit; does a very large value, `inf` or `nan` need a rule (`type=float` accepts them)? Detail of the parser. Route: plan
- U5 terms: "a code no run outcome uses" for 124 against `exit_code` values in run documents and the `timeout(1)` convention, and whether the run's own step timeouts could produce 124 as a child exit; the contract must say 124 belongs to `wait` alone. Shapes how CON-B13 words the code. Route: code

## Gaps

- G1 spec update: the exit code of a wait that ends at its time limit (124 in place of 5, with `reason: timeout`) and its place in the exit-code table. Owner: `contracts.spec.md` (CON-B12, CON-B13); also DUR-B5 and DUR-B16 in `durability-and-resume.spec.md` and WTV-B1 to WTV-B5, WTV-AC3, WTV-AC4 in `wait-verb.spec.md`, which state 5 at a timeout. Findable
- G2 spec update: `--timeout 0` as no time limit and the refusal of a negative value; today WTV-B9/B10 refuse 0 and below. Owner: `wait-verb.spec.md`. Findable
- G3 spec update: the text of `wait --help` (default, `--timeout 0`, negative refused, meaning of 124 and of 5 for a wait). Owner: `cli-help.spec.md` (CLI-B33, CLI-AC24). Findable
- G4 spec gap: an option of `wait --any` that ignores threads already not running at the first poll, and what the wait does when none is left. Searched `plugins/tempergraph/docs/specs/` for "stopped_before_wait", "ignore", "--any": only WTV-B3 reports the mark; no behaviour uses it to skip. Owner: `wait-verb.spec.md`. Findable
- G5 existing behaviour: the callers that test a `wait` result for 5 (skills, guides, hooks, scripts, tests) and the exit tables of the running guide and of skills. No spec states them; the code and docs hold them. Owner: `contracts.spec.md` (CON-B13). Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
