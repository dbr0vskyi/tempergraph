# Hand-off: ag2c

## Problem

Run ag2b built the Antigravity outcome function and stopped at criterion 3: the soft denial pauses with `tool_access`, spends nothing and is not rerun, but the pause entry for the denied name `Bash` is class `unclassified`, so it offers no grant, only a retry with feedback or a stop. The caller adjusted criterion 3 for this thread: the pause offers the feedback fix, because a grant needs the capability mapping of this executor (issue 340). The one gap is whether a spec already states that pause.

## Gaps closed

- G1: RST-B29 answers it. For every class that is not `undeclared_tool`, a missing MCP tool or skill, a `command` with an undeclared prefix, or `missing_at_start`, the pause lists no grant and offers `retry` with feedback naming the permitted way, or `stop`. HUM-B24 gives a refused name with no failed call of a grantable kind the class `unclassified`, which falls under that clause. BUD-B11 spends no counter on a `denied` event and escalates with `tool_access`; EAG-B6 and AGO-AC5 give the soft-denial outcome and its pause with no retry, no infra try and no backoff rerun. Together they state the adjusted criterion 3, and nothing in them needs the mapping of #340. BUD-B11 says the payload offers "the grants that fix it"; RST-B29 is the more specific rule for a class with no grant and governs the payload.

## Changed documents

- None

## Decisions

- Criterion 3 is read as "offering the feedback fix" for this thread, as the caller adjusted it (A2 of the triage note). The task file does not carry the adjustment; the triage note does.
- The soft denial's carrier stays `error_kind` `denied` with class `soft_denial` (A4 of the triage note).

## Architectural behaviours

- EWB-B1: met. Nothing here takes a declaration from a package.
- EWB-B2: met. No package identifier is copied.
- EWB-B6: met. The need is stated as a general engine capability.

## Open questions

- None

## Left to the plan

- RST-AC8 names RST-B29 but its one scenario covers a grantable shell call. RST-B29's last clause, no grant and feedback or stop, is not proven there. The plan decides whether a test of the engine proves it for the soft denial's pause (AGO-AC5 proves the cause and the spent counters, not the offered fix). No spec edit is needed for that.
- `docs/tasks/ag2b.report.md` row AC 3 is `open` and its last paragraph asks the owner to choose between reading (a), accepting the feedback fix only, and (b), carrying the tool's own name. The caller's adjustment is reading (a); the plan marks the row done and does not take (b).

## Reach

- `docs/tasks/ag2b.report.md` (lines 11, 57): the code report of the run this thread continues; its row AC 3 is the only open row.

## Criteria changed

- `3` (criterion 3): the pause offers the feedback fix; a grant needs the capability mapping of this executor, which belongs to the permission slice (issue 340)

## Reading list

- `docs/tasks/ag2b.report.md` (AC 3 row, line 11; owner question, line 57): the open row, the observed pause entry (class `unclassified`, feedback fix) and the two readings
- `plugins/tempergraph/docs/specs/run-settings-and-overrides.spec.md` (RST-B29 lines 162-166, RST-AC8 line 236): the pause payload for a class with no grant
- `plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md` (EAG-B6 lines 65-71, EAG-AC9 line 180, AGO-AC5 line 181): the soft denial outcome and its pause with nothing spent
- `plugins/tempergraph/docs/specs/gate-and-human.spec.md` (HUM-B24 lines 218-224): a refused name with no failed call of a known kind is class `unclassified`
- `plugins/tempergraph/docs/specs/budgets-and-failures.spec.md` (BUD-B11 lines 86-90): a `denied` event escalates with `tool_access` and spends no counter
