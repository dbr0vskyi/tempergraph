# Triage: ag2b

## Task

`batch-queue/tasks/ag2b-the-engine-names-the-outcome-class-of-an-agy-session-from-its-events-exit-code-and-first-stderr-line.md` (issue #338): a pure function that names the outcome class of an Antigravity session from the parser's reading, the exit code and the first stderr line, tested on fixtures, with nothing started or registered.

## Acceptance criteria

1. A pure function takes the parser's reading of one session's lines (events and unknown-line counts), the exit code (or none) and the first stderr line (or none), and returns an outcome with `ok`, `infra_cause`, `error_kind`, `partial`, `usage_limit`, the denied names and a class word from one closed list written in one place, each word with its reason. It starts no process, reads no environment, clock or file, and raises for no input (a non-integer exit code, a very long or non-UTF-8 stderr line, no events). It uses the engine's existing `InfraCause` and `ErrorKind` words where one fits; where none fits the run stops (C). Proven on every landed observed fixture, through the parser and `summarize`, and the hand-written ones below. Must-fail: the function does not exist on trunk.
2. A clean success (exit 0, SUCCESS, no denied events, no unknown record) is `ok` true with no infra cause, error kind or usage limit (`s01` to `s04`, `s10`).
3. A soft denial (exit 0, SUCCESS, one or more denied events, the fixed notice as stderr first line) is NOT a clean success: `ok` false and the class word names it, whatever state the tool step ended in. The run states which existing word carries it (`error_kind` `denied`, unused so far, is the candidate) and shows, by calling the existing gate decision on a stand-in result built from the outcome, that the attempt pauses with cause `tool_access` offering the grants, spends no retry and no infra try, and is not rerun after a backoff; if the gate would not, the run stops per the conflict paragraph. Proven with `s05` and a hand-written fixture whose tool step ends DONE before the denied action (row marked derived from the probe findings). The stderr line is carried scrubbed, clipped, and never decides the class.
4. A deny rule (tool ERROR with a typed error, SUCCESS, no `denied_actions`, exit 0) is classed by typed fields only, with a class word naming it and the failed call kept with its error type; nothing is read from the message text to decide a counter. The run states the class and why, and the report says a workflow cannot tell a deny rule from another failed tool call without reading text. Proven with `s06` and a hand-written tool ERROR with a different message, which must classify the same.
5. An error result (status ERROR, `finished_reason`, plain `error` string, exit 1, usually no `init` before it) gives `ok` false; the engine's counter follows the typed fields (status, `finished_reason`, exit code) and no text. Unknown model (`s08`) and unknown conversation (`s07`), each with its stderr first line, get the same `error_kind` and different class words, the word taken from the tool's fixed wording as a label only; a string matching neither wording gets the same `error_kind` and a class word for an unlisted error; a planted credential is scrubbed in every field. The run states the `error_kind` (EAG-B14 gives `model`, which spends the retry budget by BUD-B1; the report names that). An error result with no `init` is not `no_output` (difference A): the run reads EAG-B14's clause as covering a stream with no line at all and stops per the conflict paragraph if it cannot. Proven with `s07`, `s08`, a hand-written plain-form error (from capture `err_unknown_conversation`) and an unmatched string.
6. Exit code 2 with a usage line as stderr first line is an engine-side defect: no infra cause, never a retry of the step by the engine's counters, `ok` false, a class word for an invalid invocation, the first line carried scrubbed and clipped, and it wins over the `no_output` of the empty stdout (difference D). Proven with a hand-written fixture: no stdout lines, exit 2, "flags provided but not defined: -<flag>" (table row: exit code and wording observed in capture `err_invalid_flag`). If the closed lists have no word for it (C) the run stops and asks.
7. A session whose tool was given an `--output-format` it does not know (exit 0, plain text, no `init`, no result, every line an unknown line of reason `not_json`) is a failed session with a named reason, never `ok`, and is not the `no_result` of criterion 8. Proven with a hand-written one-line fixture (`<text>`, exit 0; table row observed in capture `err_bad_enum`).
8. A stream with no result line is classed by what it held: `init` seen and no result (`s11`; a killed process; a timeout) is `no_result` as EAG-B14 and BUD-B2 say; no line at all is `no_output`; neither is `ok`. A process the engine stopped keeps the existing `timed_out`, `stalled` and `partial` handling; if three inputs cannot say it, the launcher's stop reason may be a fourth input, named in the report. Killed and timed-out processes and their exit codes are "assumed, not observed", with hand-written fixtures that say so.
9. What is not observed stays "assumed, not observed" in the table, each with the class the run proposes: authentication expired, quota or rate limit reached, CANCELED, INTERRUPTED and TIMEOUT statuses, a timeout's exit code, an `error` object. Until a real quota error is observed, detection of a spent allowance (`usage_limit` true, with a reset instant when the shape gives one) rests on the assumed shape (`assumed/results.jsonl` line 7) only, and the outcome and the table say so; `usage_limit` is never true for an ok session (SSN-B11) and never decided from message text. An authentication result escalates as `auth` does for `claude`; a spent allowance pauses as BUD-B17 says; both only on assumed shapes, marked. Fixtures: the landed assumed ones plus hand-written TIMEOUT, CANCELED, INTERRUPTED, an `error` object and an unseen status.
10. A combination no row names (exit 0 with status ERROR; exit 1 with SUCCESS; an exit code other than 0, 1 and 2; an unseen status with exit 0) gets a named "unclassified" outcome: `ok` false, a class word saying it was not recognised and the exit code, status word and stderr line (scrubbed, clipped) kept. A gate treats it as a failure for a person to look at: never `ok`, never a silent success, never a rerun without end. The run calls the existing gate decision on a stand-in result and states what it does today; if it would rerun without end or accept, the run stops per the conflict paragraph. (`unclassified` already names a tool-access class of the pause record: pick another word or say why they cannot be confused.) Proven with hand-written fixtures.
11. The table (`tests/fixtures/agy/README.md`) gains rows with fixture lines and a status "observed" (scenario or capture) or "assumed, not observed" (source) for: exit 0 of success and soft denial; exit 1 and the stderr line of an error result (`s07`, `s08`); the soft-denial notice (`s05`); exit 2 with a usage line and exit 0 with plain text (probe captures, new fixtures); exit codes of a timeout, a killed and an interrupted process and the stderr lines of an authentication failure and a quota error (assumed). The table test is extended: a fixture `EXIT=` or `STDERR first line:` value no row names is refused, an exit-code row marked assumed for a shape an observed fixture shows is refused, a row marked observed with no fixture is refused. The mapping is one table of constants at the top of the module, one entry per row, so a later probe corrects a row, its constant and its fixtures without a change of structure.
12. Nothing reaches a user or a real tool: no test, import or fixture starts a process, reads `PATH`, needs a sign-in, network, home folder or environment variable; no module outside `executors/` imports the module (`tests/test_source_rules.py`); `default_registry().available()` is `["claude"]`; `SHIPPED_EXECUTORS`, `EXECUTOR_NAMES`, the `ANTIGRAVITY` flags and `executor_compat.json` are unchanged; no verb, setting, declaration or message is added; `executors/claude.py`, `launcher.py`, `session.py` and `contracts.py` show no change except one the plan names with its reason, and every `claude` test passes unchanged.
13. Fixture privacy as in slice 1 (placeholders, `/work` paths, `<text>`, a flag `-<flag>`; no real id, e-mail, token, model text, home path or user name); the tool's own fixed error and notice wording may stay verbatim since a classifier matches it. The scan in `tests/test_antigravity_shapes.py` covers the new files.

## Intent

- Goal: the engine can say, in a test and with no process, what happened in an Antigravity session (success, denial, failure kind, invalid invocation, unclassified) in terms the existing gate already treats correctly, so a later slice's executor can turn it into a `SessionResult`.
- In scope: one pure classification function and its closed class-word list in `executors/antigravity.py` (or a sibling in `executors/`); the constants table of rows; new hand-written and neutralised probe fixtures; the fixture table and its test extension; gate-decision stand-in checks for denial and unclassified; additions to `executor-antigravity.spec.md`; one change note in `0.12.1.json`.
- Out of scope: argv, framing and output-format check, preflight, probe, `executor_compat.json` (#339); gatekeeper, isolated home (#340, #89); judges (#90); registration and any user-visible verb, setting or message; live probes (#87); corrections of the spec, research and ADR of #86 beyond what is needed here; cost; any change to `claude.py`, `launcher.py`, `session.py`, `contracts.py`.
- Assumptions:
  - A1: the conflict paragraph's "decides none of them" and the start note's "differences A to E are DECIDED" are read together as: the start note is the owner's decision for A, B, E (reword the spec behaviours with the observation named), and the task's last spec paragraph "where EAG-B14's text would have to change, the run stops and asks" is superseded for them. If wrong: the run edits EAG-B14 and EAG-B6 against the owner's intent and must be redone (see U1).
  - A2: the architectural spec `engine-workflow-boundary.spec.md` is met because the new code names no workflow and fixtures name none. If wrong: a later step finds a name of a package in the engine and the change fails the suite.
  - A3: `ok` of the outcome is false for any not-ok class, and the classes are mapped onto `build_result` fields later; nothing here sets a `SessionResult`. If wrong: the outcome type needs more fields.
  - A4: the proposed design is not binding; the closed class list is free to differ from it. If wrong: names in the spec change.

## Existing documents

- `plugins/tempergraph/docs/specs/executor-antigravity.spec.md`: EAG-B14 gives the classification rows but by `error.type` and `no_output` before `init`; EAG-B6 speaks of a decision log; EAG-B23, B26, B27 to B30 cover the parser's events, result, denied events and unknown-line counts; EAG-AC3 and EAG-AC15 name the classification and error-result fixtures. It says nothing of exit codes, stderr, a deny rule, quota or authentication.
- `plugins/tempergraph/docs/specs/session-contract.spec.md`: SSN-B5 (closed `ErrorKind`), SSN-B11 (`usage_limit`), SSN-B13 (cumulative usage).
- `plugins/tempergraph/docs/specs/budgets-and-failures.spec.md`: BUD-B1, BUD-B2, BUD-B11, BUD-B17 (what the gate does per cause and kind).
- `plugins/tempergraph/docs/adr/isolated-config-home-for-antigravity.adr.md`: status proposed, about the config home; not touched by this task.

## Architectural behaviours

- EWB-B1: meets. The new function and fixtures take nothing from a package's declarations.
- EWB-B2: meets. No identifier a package declares is copied; the fixtures name no workflow.
- EWB-B6: meets. The need is written as a general engine capability without naming a workflow.

## Uncertainties

- U1 existing behaviour: the start note decides differences A, B and E and says the spec behaviours are reworded with the observation named, while the task's closing spec paragraph says that where EAG-B14's text would have to change (A, B, E) the run stops and asks, and the owner's text also says "this request decides none of them". Which holds for EAG-B14 and EAG-B6? Blocks the spec change. Route: owner
- U2 terms: the closed `ErrorKind` has no word for an engine-side defect (C) or an unclassified outcome; whether `unknown` (or `denied`) may carry them and whether the gate then treats them as a failure to look at is not stated in BUD rows. Shapes the class list and what the gate stand-in must show. Route: owner
- U3 existing behaviour: what the gate decision does today for `ok` false with `error_kind` `denied` (pause `tool_access`, no counter), and for `unknown` with no infra cause (criteria 3, 6, 10)? Shapes whether the run can proceed or stops. Route: code
- U4 existing behaviour: a kind-`denied` outcome whose denied names are empty (deny rule, criterion 4) and `ok` true: does a gate or `build_result` treat it as clean? Shapes the class for the deny rule. Route: code
- U5 goal: criterion 8 allows the launcher's stop reason as a fourth input; whether the signature takes it is not decided. Shapes the function signature and the `timed_out`/`stalled` mapping. Route: code
- U6 limits: "clipped" for the stderr line has no number, and the spec budget is 30,720 bytes. Detail of the clip length and spec size. Route: plan
- U7 names: the class words, the constants table form, the outcome type name and the change-note id and group. Detail. Route: plan
- U8 failures: a stderr line that matches a fixed wording with exit 0 and SUCCESS (criterion 10 "combination no row names") is two readers' call between clean and unclassified; the criteria do not say whether stderr text alone ever changes the class. Shapes the rows. Route: docs

## Gaps

- G1 existing behaviour: exit code and first-stderr-line input to the outcome of an `agy` session (invalid invocation, error result wording, soft-denial notice, plain output of an unknown format). Owner capability: `plugins/tempergraph/docs/specs/executor-antigravity.spec.md`. Searched the spec for "exit", "stderr", "usage line": only EAG-B14's exit 1 before `init`. Findable
- G2 spec update: EAG-B14's `no_output`, `error.type` and EAG-B6's decision log differ from what 1.6.0 gives (A, B, E). Owner: `plugins/tempergraph/docs/specs/executor-antigravity.spec.md`. Reading it shows the three clauses. Owner decision
- G3 spec gap: the deny rule class (tool ERROR with a typed error, SUCCESS, exit 0) and the unclassified outcome. Owner: `plugins/tempergraph/docs/specs/executor-antigravity.spec.md`. Searched "deny rule", "unclassified": nothing. Findable
- G4 spec gap: the closed class list with a reason per word, and the table-of-constants rule that a fixture exit code or stderr line must have a row. Owner: `plugins/tempergraph/docs/specs/executor-antigravity.spec.md`. Searched "class word", "table": nothing. Findable
- G5 decision needed: the carrier `ErrorKind` word for an engine-side defect and for unclassified (C). Owner: `plugins/tempergraph/docs/specs/session-contract.spec.md` (SSN-B5). Owner decision
- G6 spec gap: assumed-not-observed outcomes (authentication, quota with `usage_limit`, CANCELED, INTERRUPTED, TIMEOUT, killed) marked as assumed. Owner: `plugins/tempergraph/docs/specs/executor-antigravity.spec.md`; SSN-B11 states `usage_limit` for ok sessions. Searched "assumed": nothing about quota. Findable

## Owner decisions

- G2: May EAG-B14 and EAG-B6 be reworded in this run for the three differences A, B, E (error result with no `init` is classed from the result; ERROR without `error.type` classed from one table of the tool's fixed wording; denials read from the result's denied actions)?
  - Options: a) keep EAG-B14 and EAG-B6 as they are, add new behaviours beside them, and stop for a changed request where a criterion cannot be met without the reword; b) reword the clauses in place with the observation named, as the start note decides
  - Default: a
  - If wrong: with a, the run stops and a changed request is needed; with b wrongly, a spec the owner did not release is edited
- G5: Which existing `ErrorKind` word carries an engine-side invalid invocation and the unclassified outcome?
  - Options: a) `unknown`, with the class word telling them apart; b) add a new word to the closed list in the same run (changes `contracts.py` and SSN-B5); c) stop and ask which word is missing
  - Default: c
  - If wrong: a wrong carrier makes a gate rerun or escalate wrongly; c costs one stop
- U1: Same question as G2 (the conflict between the start note and the closing spec paragraph).
  - Options: a) the start note decides, reword; b) the closing paragraph holds, stop and ask
  - Default: b
  - If wrong: b costs one stop; a wrongly edits the spec
- U2: May `unknown` be the carrier and is the gate result then "a failure for a person to look at"?
  - Options: a) yes, use `unknown` if the gate decision shows a person is asked; b) no, stop and say which word is missing
  - Default: b
  - If wrong: one stop of the run

## Route

- Deliver: code
- Route: discovery
