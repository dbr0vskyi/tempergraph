# The loop's session review reads the turns of a session on any registered executor, and a session it cannot read is skipped with its own reason

Ready (2027-01-01), stream B (antigravity executor; this run's `read_component` and `read_gap` also run on it, third sample), ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and any executor the registry holds, and proven with an engine fixture that names no workflow. Medium size, one run, target 25 USD.

Start note (operator, written by an agent; no decision of the owner is quoted except: on 2026-12-31 the owner asked that the loop and the engine issues observed and confirmed be fixed; agy use is allowed with Gemini models only). Issue #762. The stream runs `read_component` and `read_gap` on the antigravity executor by the operator's choice; this changes nothing in what the run must deliver. Evidence: thread `temperspec/sf1` ran five `read_gap` sessions on `antigravity` (`agent_run` records `turns: 1`, `ran_model` `gemini-4-neon-medium`). `improve review show temperspec/sf1` at depth `full` skipped all five as `infra_only` and reviewed every session that ran on `claude`. `improve/digest.py:101` `turns()` rebuilds a session's turns from `raw.jsonl` with `_from_raw`, which reads one executor's stream shape (`type: assistant`, `message.usage`, content blocks), and falls back to `activity.jsonl` only when `raw.jsonl` is empty. `improve/review.py:349` and `:392` skip a session with no turns as `infra_only`. The run already maps antigravity's stream to session events for its own records (the executor's adapter under `executors/`).

Known to bear on it, read before the plan: #762, #88 and #92; the specs that own the session digest and the session review (search the engine specs for `infra_only`, `digest` and SRV-); the executor contract and the antigravity executor specs (how its stream lines map to session events, what the registry's capabilities say an executor reports, `reports_actions`, `streams_events`); `improve/digest.py`, `improve/review.py`, the antigravity adapter, and the recorded antigravity stream fixtures the engine's tests already hold.

## Acceptance criteria

1. The session digest holds the turns and tool calls of a session on any registered executor whose capabilities say it streams events, read from that session's recorded stream or from the events the run already mapped from it. No executor is named in the generic digest or review code beyond what the registry's capabilities give.
2. A full review of a run with a session on such an executor names that session as a target, as it does a session on any other executor.
3. A session whose stream holds nothing the digest can read is skipped with a reason of its own (not `infra_only`). `improve review show` and the review record name that reason and the session's executor.
4. `infra_only` keeps its meaning: a session with no turns because it held only infrastructure (for example a timed-out start).
5. Tests, model-free, each failing at the base: a recorded antigravity stream fixture gives a digest with its turns and tool calls; a full review plan names that session as a target; a stream the digest cannot read gives the new skip reason with the executor; a Claude-shaped stream gives the same digest as today.
6. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines.

Version and notes: one note in the engine's changelog file of the unreleased version (`src/tempergraph/data/changelog/`, next free id read at the run's base), written for a user: the improvement loop now reviews sessions that ran on the Antigravity executor, instead of skipping them; line within 25 words.

Verify: the repository's declared commands for the engine (`python -m pytest` on the digest, review, antigravity executor and spec-form/budget/docs/release-content tests and each file the run adds, with `-n 0`), `ruff check src tests`, `mypy` on the changed source files.

## Out of scope

Judges on the antigravity executor (#90), what the review's lenses look for, the review's money caps, costs of antigravity sessions, running any live agy session in a test.

Must not run beside: nothing known. op2 (live) changes `improve/record.py` and the CLI; ua2 (live) changes `improve/analysis.py`; if this run must change one of those, it says so in the plan.

Likely files (under `plugins/tempergraph/engine/` unless noted): `src/tempergraph/improve/digest.py`, `src/tempergraph/improve/review.py`, the antigravity adapter under `src/tempergraph/executors/`, their tests and fixtures, `../docs/specs/` for the session digest and review, the changelog file.
