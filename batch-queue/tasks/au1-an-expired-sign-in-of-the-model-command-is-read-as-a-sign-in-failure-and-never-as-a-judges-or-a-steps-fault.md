An expired sign-in of the model command is read as a sign-in failure in the shape the command really gives it, so that a run pauses for the sign-in with no counter spent and nothing judged, continues by one resume with no decision, and the loop records the host's cause and never a judge's or a step's (issues: none filed; found on the operator's machine on 2026-12-23)

Ready (2026-12-23), small, one run, target 15 USD. ENGINE (generic), `plugins/tempergraph`: no workflow, unit or criterion of a package is named in source or tests; fixtures are made by the tests from the shapes under Measured.

Start note (operator, 2026-12-23). The designed path exists and is right: a session classified `auth` escalates, spends no counter and gives the loop the recorded-only host cause `auth` (`budgets-and-failures.spec.md`, the behaviour that names `auth` and `refused`; `executor-claude-code.spec.md` ECC-B4; `improve/causes.py`). What is wrong is that the claude executor recognises a sign-in failure only by a `retrying` event of category `authentication_failed`, and the command as installed here (cli 2.1.332) gives none. Spec first: ECC-B4 (and ECC-B12 if it restates it) gains the real shape, then the code. If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record. No other stop is expected.

Known to bear on it, read before the plan: `plugins/tempergraph/docs/specs/executor-claude-code.spec.md` (ECC-B4, ECC-B5, ECC-B12, the probe facts P-CC-*), `budgets-and-failures.spec.md` (BUD: the scenario "an auth failure ... escalates", the behaviour that spends no counter for `auth`, BUD-B17 the usage-limit pause), `human-gate` and durability behaviours that say how a usage-limit pause is resumed with no decision (search the specs for `usage_limit`: HUM-B14, DUR-B12), `judge-and-verdict.spec.md` (what a judge's failed session and an unparsed reply do: the re-ask, the pause reason `unparsed`), `executor-agent-sdk.spec.md` and `executor-antigravity-outcome.spec.md` (how the other executors name the same failure: `sign_in_expired`, kind `auth`), `self-improvement.spec.md` and `cause-analysis.spec.md` (the cause `auth`, the cause `judge_unparsed`), and the code `engine/src/tempergraph/executors/claude.py` (`classify`, `AUTH_CATEGORY`, `parse_line`, `summarize`), `run/nodes.py` (the branch for `auth` and `refused`), `run/judging.py` (a judge session that is not ok), `run/gate.py` (`ESCALATE_CAUSES`, the usage-limit resume), `improve/causes.py`.

## Measured (the operator's machine, 2026-12-23; ids, closed words and counts only)

- At 18:39 UTC the sign-in of the model command reached its time limit. Within two minutes it ended, in three live runs: two judge sessions of one outcome gate (the first and its re-ask, about 7 seconds each, no cost) and two step sessions that had worked 1,002 and 468 seconds (5.33 USD of work lost).
- The stream of each ended session held no `retrying` event. It held one `assistant` line with `error: authentication_failed` and `is_api_error_message: true` and a message of model `<synthetic>`, then a `result` line with `is_error: true`, `subtype: success`, `terminal_reason: api_error`, `api_error_status: null`, `num_turns: 1` (for the short sessions) and an error sentence as its text.
- The executor gave all four sessions `error_kind: model`, `infra_cause: null`.
- The judge gate read the error sentence as a reply it could not parse, re-asked once (the second dead session), wrote a judgement with no statuses, escalated with pause reason `unparsed`, and the run recorded the outcome verdict `met_with_open` and exited 3. The loop recorded cause `judge_unparsed`, side engine, for that run. Nothing had been judged; an operator who took the pause at its word could have answered `proceed`.
- Each step gate counted `step_failed` against the retries budget (1 of 2).
- Across every stored run of the machine (10,991 sessions in 29 days) these four are the only sessions that ended this way, so this is a rare event with a wrong and unsafe reading, not a frequent cost: the fix stays small.

## Acceptance criteria

1. The real shape is classified. A session of the claude executor whose stream names a sign-in failure by a structured field, in the shape measured above, is classified `error_kind: auth`, whether or not a `retrying` event came before it and whether the session had worked for seconds or for minutes. No sentence of the result's text is matched. ECC-B4 lists the shapes it reads with the cli version each was seen on, and says what is done with an `assistant` error value it does not know (it is not guessed to be a sign-in failure).
2. A judge's session that ended by a sign-in failure judges nothing and is not re-asked. The gate escalates with the same cause a step's session gives (`auth`), writes no judgement that could be read as a verdict, and records no outcome verdict that says the work was met.
3. A step's session that ended by a sign-in failure spends no retry and no other counter, as the budget behaviour already says for `auth`; a test proves it for the real shape.
4. The pause says what to do, and one resume continues. The pause names the sign-in as the cause in one line, with the executor's own command for signing in as the probe facts give it, and offers no `proceed`. After the sign-in works, a resume with no decision word runs the ended session again, by a person or by an agent, with nothing counted, in the way the usage-limit pause is resumed today; a resume while the sign-in still fails pauses again in the same way and spends nothing. The spec says which exit code the pause gives and why (a pause a person can act on, or an infrastructure failure), and the operate and run skills' tables are checked against it and changed only if they say otherwise.
5. The loop records the host's cause. The finding for such a session is the existing recorded-only cause `auth`, never `judge_unparsed`, `step_failed` or any cause on the workflow's or the engine's side, and it files nothing. The spec says how a record made before this change is read (left as it is, with the one sentence that says such a sighting may be false; or re-derived when the session's stored stream shows the shape); no stored record is rewritten.
6. The other executors are checked, not changed blindly: for each executor the report says in one line whether its real sign-in failure shape is known from a stored stream or a probe, or is assumed; an assumed shape is marked as such in its spec. No behaviour of another executor is changed without a measured shape.
7. Tests, generic and model-free, each failing at the base, built from hand-written stream lines of the measured shape: a short judge session (classified `auth`, no re-ask, escalation cause `auth`, no judgement statuses, no outcome verdict); a long step session with tool calls before the failure (classified `auth`, no counter spent); the same lines with an unknown `assistant` error value (not `auth`); a session with the `retrying` category as today (still `auth`); the resume with no decision (the session runs again, nothing counted); the loop's cause for the run. No test starts a live model session, signs in or out, reads a credential file, or pins a fixed change note id.
8. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are defined once; each spec stays within 30,720 bytes and 400 lines.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base. No step signs in, signs out, or reads the sign-in state of the machine.

Version and notes: the integration branch holds the unreleased engine 0.14.0; one note of kind `fixed` in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json`, next free id read at the run's base, written for a user: when the sign-in of the model command expires during a run, the run now pauses and says so, and continues with one resume after signing in.

Verify: the repository's declared commands for the engine (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

## Proposed design (not binding)

- `parse_line` keeps the `assistant` line's `error` value on the summary; `classify` returns `auth` when it equals the sign-in category, before the branch that returns `model`.
- The judge path treats a session with `error_kind` `auth` or `refused` like the step path does, before the reply is parsed.
- The resume reuses the usage-limit branch with another reason word.

## Out of scope

Continuing the same model session after the sign-in returns (four sessions in 10,991 lost work this way); telling other runs on the machine that the sign-in failed; any sign-in, token or credential handling; the schedule's unattended credential; the other executors' behaviour; any workflow package.

Likely files: `executors/claude.py`, `run/judging.py`, `run/nodes.py`, `run/gate.py`, `improve/causes.py` (only if the cause needs a word), the specs named above, tests, one change note.

Must not run beside: a run that edits `run/judging.py` (one is in flight: wait until it has landed) or `executors/claude.py`.
