# Triage: ag2c

## Task

`batch-queue/tasks/ag2b-the-engine-names-the-outcome-class-of-an-agy-session-from-its-events-exit-code-and-first-stderr-line.md` (issue #338), continued from run ag2b. The caller changed criterion 3: the pause offers the feedback fix; a grant needs the capability mapping of this executor, which belongs to the permission slice (issue 340). Run ag2b built the function, fixtures, table, specs and tests and stopped at criterion 3 (its code report, `docs/tasks/ag2b.report.md`).

## Acceptance criteria

1. A pure function takes the parser's reading of one session's lines (events and unknown-line counts), the exit code (or none) and the first stderr line (or none), and returns an outcome with `ok`, `infra_cause`, `error_kind`, `partial`, `usage_limit`, the denied names and a class word from one closed list written in one place, each word with its reason. It starts no process, reads no environment, clock or file, and raises for no input (a non-integer exit code, a very long or non-UTF-8 stderr line, no events). It uses the engine's existing `InfraCause` and `ErrorKind` words where one fits; where none fits the run stops (C). Proven on every landed observed fixture, through the parser and `summarize`, and the hand-written ones below. Must-fail: the function does not exist on trunk.
2. A clean success (exit 0, SUCCESS, no denied events, no unknown record) is `ok` true with no infra cause, error kind or usage limit (`s01` to `s04`, `s10`).
3. A soft denial (exit 0, SUCCESS, one or more denied events, the fixed notice as stderr first line) is NOT a clean success: `ok` false and the class word names it, whatever state the tool step ended in. The run states which existing word carries it (`error_kind` `denied`, unused so far, is the candidate) and shows, by calling the existing gate decision on a stand-in result built from the outcome, that the attempt pauses with cause `tool_access` offering the feedback fix (a grant needs the capability mapping of this executor, which belongs to the permission slice, issue 340), spends no retry and no infra try, and is not rerun after a backoff; if the gate would not, the run stops per the conflict paragraph. Proven with `s05` and a hand-written fixture whose tool step ends DONE before the denied action (row marked derived from the probe findings). The stderr line is carried scrubbed, clipped, and never decides the class.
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

- Goal: the engine can say, in a test and with no process, what happened in an Antigravity session, in terms the existing gate treats correctly. The one open point from run ag2b is the soft denial's pause: it is accepted as offering the `--feedback` fix, with grants left to the permission slice (#340), so the run can close.
- In scope: close criterion 3 as the caller changed it (the pause is `tool_access`, offers the feedback fix, spends no retry and no infra try, no backoff rerun); state in the spec that the pause for an `antigravity` denied name offers the feedback fix and no grant until that mapping exists; mark plan row 2.2 and complete the plan; keep every other criterion as ag2b built it.
- Out of scope: the capability mapping of the executor and any grant for an `antigravity` denied name (#340); carrying the tool's own name for a denied action (it would change EAG-B26); argv, framing, preflight, probe (#339); registration, verbs, settings, messages; live probes; changes to `claude.py`, `launcher.py`, `session.py`, `contracts.py`.
- Assumptions:
  - A1: criteria 1, 2 and 4 to 13 are built and proven by ag2b (its report shows them `done`) and need no new work beyond a check that they still pass. If wrong: a later step rebuilds a part that stands.
  - A2: criterion 3 is read as the caller changed it; the first sentence of its gate clause is the only word that differs from the task file. If wrong: the pause must offer grants and the run needs the mapping of #340 first.
  - A3: the architectural spec `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md` stays met: nothing here names a workflow. If wrong: the suite fails on a name.
  - A4: the soft denial's carrier stays `error_kind` `denied` with class `soft_denial` as ag2b decided. If wrong: EAG-B26 and the stream test change.

## Existing documents

- `plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md`: owns the outcome (AGO-B1 to AGO-B19); EAG-B6 and AGO-AC5 state that a soft denial pauses with `tool_access` and spends nothing; none states that the pause offers the feedback fix and no grant.
- `plugins/tempergraph/docs/specs/executor-antigravity.spec.md`: the events, the denied events (EAG-B26) and the parser.
- `plugins/tempergraph/docs/specs/budgets-and-failures.spec.md`: BUD-B11 pauses a denied name with `tool_access` and lists the grants.
- `plugins/tempergraph/docs/specs/gate-and-human.spec.md`: the `tool_access` entry and its class for a refused name (near line 220).
- `docs/tasks/ag2b.report.md`: the entry for the denied name `Bash` has no capability, class `unclassified`, fix "retry with --feedback naming the permitted way, or stop".

## Architectural behaviours

- EWB-B1: meets. Nothing here takes a declaration from a package.
- EWB-B2: meets. No package identifier is copied.
- EWB-B6: meets. The need is stated as a general engine capability.

## Uncertainties

- U1 existing behaviour: how the gate words the pause for a refused name of an executor with no capability mapping, and which spec should state it (the outcome spec or the gate spec). Shapes which behaviours are written. Route: code

## Gaps

- G1 spec update: the pause for a soft denial of an `antigravity` session offers the feedback fix and no grant while no capability mapping exists. Owner: `plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md`, whose AGO-AC5 states only the cause and the counters; `budgets-and-failures.spec.md` states the grants for a name that has a capability. Searched `docs/specs/` for "feedback", "tool_access", "grants": no row for a name with no mapping. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
