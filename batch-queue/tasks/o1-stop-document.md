One stop document: `wait`, the exit output and `attention` print why a run stopped, in a form small enough to read whole (issue: #319)

Owner request of 2026-12-01 (P1). Engine only (`plugins/tempergraph`); the engine names no workflow. An agent that supervises runs spent 341 calls and 165 M tokens (2.4 calls per stop, 141 stops) finding out why a run stopped, and 92 of 92 reader calls carried an inline filter. The facts exist; no verb prints them together and small.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

Measured on 2026-12-01, engine 0.6.1, on four ended threads (characters of standard output):

| Verb form | Size | Holds |
|---|---|---|
| `facts <t>` | 743 to 783 | state, exit code and reason, pending gates, workspace, cost |
| `status <t>` | 1,658 to 1,761 | the row: the same and the plain resume line |
| `wait <t>` | 1,564 (`--any`: 1,767) | state, exit code, reason `state\|verdict\|timeout`, the row; nothing of the pause |
| `attention` | 218 with nothing waiting (`--json` 789) | per pause: age, thread, unit, kind and reason, the resume line; no blocker, no question text |
| `status <t> --detail` | 181,272 to 302,178 | everything; `--no-live` changes nothing on an ended thread |
| `status <t> --detail --unit <u>` | 15,446 to 54,693 | still the whole plan (6.7 k) and every other unit's row |
| `events <t>` | 16,901 to 28,541 (`--json` 194 k to 308 k); `--since` about 100 a record | one line a record; a `check` line has no failed ids |
| `logs <t> --kind check` | 123,185 to 3,147,367 | every check log of the thread; with `--session <unit>.<attempt>` 4,073 to 17,979 |
| `improve review show <t>` | 10,656 to 16,931 | the loop's findings, one line each |

Gaps, each verified in `engine/src/tempergraph/observe/detail.py`, `durability/status.py`, `cli/main.py` and on the threads:

- The pause block (`detail.py`, `_pause`: unit, kind, reason, question, blockers, `lines`, decisions, resume, `tool_access`, `guard`, `questions`) is printed only inside the 180 to 300 k detail document, and only while the thread is paused.
- After a pause is answered, its blockers and question texts are in no verb's output: the `pause` record holds `pause_kind`, `reason` (one word), `decisions`, `resume`, `tool_access` and a question count; the payload was in the checkpoint. Why an earlier pause was `blocked` cannot be read back (#314, #272).
- The detail document's `check` block has `result`, `environmental`, `evidence` (clipped) and no failed criterion ids; the ids are on the `check` record (`failed`), reachable only through `events --json`. A judge blocker's `evidence` and `fix` are null there for attempts of a past visit.
- An attempt that escalated without a gate check (a failed preview) shows `check: null`, `judge: null`: the `self_check` record has counts (`pass`, `fail`, `maybe`) and no ids.
- The reason word of a decision (`--reason`) is on the ledger row only; neither the `human` record nor the detail document's touches hold it.
- No record holds how long a check ran; cost by unit of one thread exists only inside the detail document.
- `status <t>`, bare `status` and `attention` write for a thread whose runner was lost (`improve/lost.py`: a ledger row, records, one loop child), while CLI-B12's sentence for the readers ends "and write nothing" (`docs/specs/engine-cli.spec.md:156`).

## Acceptance criteria

1. One document, the stop document, states for one thread that is not running: its state, exit code and exit reason; the unit and item that stopped; for a pause its kind and reason, every blocker as one line (criterion, place, problem, fix), each refused tool access, each open question with its text, choices, default and whether it is required, and the decision words it accepts; for the newest attempt of that unit the check result, the failed criterion ids, an evidence excerpt and the command that prints the full check output of that attempt; the judge's unmet criteria by id and status; the cost so far; the exact resume command with the reason words; and for exit 5 that nothing was judged.
2. The stop document of a thread stopped on any stop kind the engine has (a gate escalation of each reason, an ask, an event wait, a breakpoint, a usage limit, a spent retry or loop budget, a stop by decision or by request, a lost runner, an infrastructure exit, a finished run) fits a stated size bound, and the bound is a criterion with a test. What is left out is counted in the document.
3. `wait` and `wait --any` print the stop document of the thread that ended the wait; the exit output of `run` and `resume` at exit 3, 4 and 5 prints the same document; `attention` prints it per waiting thread. One verb prints it for a named thread at any later time.
4. The document has a text form a person or an agent reads without a filter and a JSON form with a schema version; the two hold the same facts.
5. A pause that has been answered can still be read back with its blockers, question texts and refused tool access, and the decision that answered it with its reason word, through a verb.
6. The failed criterion ids of a check, and the failed ids of a step's preview of its gate, are readable through a verb without the full run log.
7. The verb that prints the stop document for a named thread writes nothing. The spec sentence for the read verbs and what they do for a lost runner agree: either the write moves to a verb named for it, or the sentence states the exception; the owner chooses (ask).
8. Every text in the document is scrubbed as the detail document's is; no prompt, transcript or model text is added to any record.
9. The specs stay within their byte budgets; each new test carries the id of the criterion it proves; the engine suite, `ruff check src tests` and `mypy` pass. Ids and version numbers are assigned at merge.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; no criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

## Proposed design (not binding)

Checked: `run-detail-document.spec.md` (RDD-B15, RDD-B21 to RDD-B24), `durability-and-resume.spec.md` (DUR-B5, DUR-B16, DUR-B18), `engine-cli.spec.md` (CLI-B6, CLI-B12, CLI-B27), `gate-and-human.spec.md` (HUM-B16), `run-events.spec.md`. Discovery may choose otherwise and says why.

- A pure builder beside `_pause` in `observe/detail.py` that takes the row, the snapshot and the last 100 or so records, with no walk of the whole log; the detail document's `pause` block becomes a part of it.
- `status <thread> --stop` (or `facts <thread> --stop`) as the verb of criterion 3; `wait` keeps its JSON shape and gains a `stop` key, with the text form on a flag or when standard output is a terminal.
- The `pause` record gains the blocker lines, the question list and the tool access rows already scrubbed (they are in the exit output today), so criterion 5 needs no checkpoint; the `human` record gains `operator_reason`; the `check` record keeps `failed` and gains `duration_s`; the `self_check` record gains failed ids.
- Size bound: 4,000 characters of text, blockers cut at 12 with a count of the rest.

## Out of scope

- A text form of the whole detail document; cost by unit as its own verb (7 reads in the measured week).
- `wait`'s timeout and exit codes (`o2-wait-for-agents`), a detached start (`o3-detach`), the skill and guide text (`o4-operate-skill`).
- Any workflow package; the monitor mod (it may read the new block later).

## Later slices

- `attention --follow` that prints each new stop document as it appears (the queue of #38).
- The monitor pane shows the stop document.

Likely files: `engine/src/tempergraph/observe/detail.py`, `observe/attention.py`, `durability/status.py`, `cli/main.py`, `cli/observe_cli.py`, `run/nodes.py` and `run/runner.py` (the records), `docs/specs/run-detail-document.spec.md`, `engine-cli.spec.md`, `run-events.spec.md`, tests beside them, the version files and one change note.

Order: first of the four `o` requests; `o2-wait-for-agents` builds on it. Not beside a run that edits `observe/detail.py`, `cli/main.py` or `run-detail-document.spec.md`.
