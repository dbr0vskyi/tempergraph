One verb prints why a run stopped, as one document small enough to read whole (issue: #319, slice 1)

Ready (2026-12-01). Slice 1 of #319, first of the four operator requests (owner decision of 2026-12-01, third round: the operator scripts go as soon as the critical work is done). Engine only (`plugins/tempergraph`); the engine names no workflow. An agent that supervises runs spent 341 calls and 165 M tokens (2.4 calls per stop, 141 stops) finding out why a run stopped, and 92 of 92 reader calls carried an inline filter. The facts exist; no verb prints them together and small. When this lands, the operator script `why.sh` is deleted from the tools folder and `status --detail` is no longer read to answer a pause.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

## Measured

On 2026-12-01, engine 0.6.1, on four ended threads (characters of standard output):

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
- `status <t>`, bare `status` and `attention` write for a thread whose runner was lost (`improve/lost.py`: a ledger row, records, one loop child), while CLI-B12's sentence for the readers ends "and write nothing" (`docs/specs/engine-cli.spec.md:156`). Not settled here: see Later slices.

Already built, not asked again: `wait --any` and its end on a released run lock (DUR-B16, DUR-B18); the `next` reads at a pause or stop (CLI-B27); the `tempergraph:operate` skill.

## Acceptance criteria

1. One document, the stop document, states for one thread that is not running: its state, exit code and exit reason; the unit and item that stopped; for a pause that waits its kind and reason, every blocker as one line (criterion, place, problem, fix), each refused tool access, each open question with its text, choices, default and whether it is required, and the decision words it accepts; for the newest attempt of that unit the check result, the failed criterion ids, an evidence excerpt and the command that prints the full check output of that attempt; the judge's unmet criteria by id and status; the cost so far; the exact resume command with the reason words; and for exit 5 that nothing was judged.
2. The stop document of a thread stopped on any stop kind the engine has (a gate escalation of each reason, an ask, an event wait, a breakpoint, a usage limit, a spent retry or loop budget, a stop by decision or by request, a lost runner, an infrastructure exit, a finished run) fits a stated size bound, and the bound has a test. What is left out is counted in the document.
3. One verb prints the stop document for a named thread at any time after the stop. It writes nothing to the state root and starts no process, for a thread whose runner was lost too: it reports that state and names the verb that records it. A test with file hashes proves it. For a running thread it says so and prints no stop document.
4. The document has a text form that a person or an agent reads without a filter and a JSON form with a schema version; the two hold the same facts, and a test proves it for a pause with blockers and for an ask.
5. Every text in the document is scrubbed as the detail document's is, and no prompt, transcript or model text is added to any record. The specs state the behaviour within their byte budgets; each new test carries the id of the criterion it proves; the engine suite, `ruff check src tests` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_detail.py tests/test_detail_pause_block.py tests/test_status_finalizer.py tests/test_operator_surface.py tests/test_source_rules.py` (add each test file the run creates; the full suite runs at the code gate), `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `engine-workflow-boundary.spec.md` (EWB-B2, EWB-B6: the engine holds no identifier a package declares; a need becomes a mechanism any workflow can use) and decision record `the-engine-names-no-workflow` (accepted); `run-detail-document.spec.md` (RDD-B15, RDD-B21 to RDD-B24), `durability-and-resume.spec.md` (DUR-B5, DUR-B16, DUR-B18, DUR-AC3), `engine-cli.spec.md` (CLI-B6, CLI-B12, CLI-B27), `gate-and-human.spec.md` (HUM-B16), `run-events.spec.md`; decision records `observers-read-files-not-sockets`, `a-supervision-journal-written-by-the-host-not-by-read-only-verbs`, `a-thread-that-ends-without-a-final-exit-is-handed-to-the-loop`, `exit-codes-as-caller-contract` (the last three proposed). Discovery may choose otherwise and says why.

- A pure builder beside `_pause` in `observe/detail.py` that takes the row, the snapshot and the last 100 or so records, with no walk of the whole log; the detail document's `pause` block becomes a part of it. The failed criterion ids come from the newest `check` record (`failed`), which exists today.
- `status <thread> --stop` (or `facts <thread> --stop`, or a verb of its own) as the verb of criterion 3. `facts` writes nothing today; `status <thread>` records a lost runner, so the new form must not take that path.
- Text is the default form, `--json` the other.
- Size bound: 4,000 characters of text, blockers cut at 12 with a count of the rest.
- No record changes in this slice: nothing in `run/nodes.py` or `run/runner.py`. The document names no workflow, unit or criterion of a package in the engine's source; it prints the ids the run's records hold.
- No accepted decision record is moved by this. An accepted record is never rewritten: if discovery finds one in the way, it adds a pointer or a superseding record, or asks the owner.

## Out of scope

- `wait` printing the document, its timeout and exit codes (`o2-wait-for-agents.md`); a detached start (`o3-detach.md`); the skill and guide text (`o4-operate-skill.md`).
- A text form of the whole detail document; cost by unit as its own verb (7 reads in the measured week).
- Any workflow package; the monitor mod (it may read the new block later).

## Later slices

Slice 2 (`o1b`, to draft after this lands; it changes records in `run/nodes.py` and `run/runner.py`, so not beside `i300`, `i303`, `i211a`, `i255b`, `r3-suite-reuse.md`):

- The exit output of `run` and `resume` at exit 3, 4 and 5 prints the same document, and `attention` prints it per waiting thread.
- A pause that has been answered can still be read back with its blockers, question texts and refused tool access, and the decision that answered it with its reason word, through a verb (#314, #272).
- The failed ids of a step's preview of its gate are readable through a verb without the full run log.
- A record holds how long a check ran. With the reason words this is what the post-run digest needs: the operator script `after.sh` reads the ledger and record times for them today.
- The spec sentence for the read verbs and what they do for a lost runner agree: either the write moves to a verb named for it, or the sentence states the exception. Owner question (ask); recommended default: the write moves to a verb named for it and `status` and `attention` only report. An issue of its own is to be filed (hand-over, "To draft").

Later: `attention --follow` that prints each new stop document as it appears (the queue of #38); the monitor pane shows the stop document.

Likely files: `engine/src/tempergraph/observe/detail.py`, `durability/status.py` (read helpers only), `cli/main.py` (the parser and one command), `cli/observe_cli.py`, `docs/specs/run-detail-document.spec.md` or a new spec, `engine-cli.spec.md` (CLI-B12's verb list), tests beside them, the version files and one change note.

Must not run beside: `o2-wait-for-agents.md`, `o3-detach.md` (`cli/main.py`, `engine-cli.spec.md`, `durability/status.py`); `i295b`, `i296`, `i277c-cost-signal.md`, `i256` (`cli/main.py`; `i295b` and `i296` also `durability/status.py`); `i228a`, `i211a` and the live `i189b` (`observe/detail.py`, as `i296`); `i282` (`engine-cli.spec.md`). May run beside `i134` (package only), `i300`, `i303`, `i189c-previews.md`, `r3-suite-reuse.md` (no shared file while this slice changes no record) and `o4-operate-skill.md` by files, but `o4` is ordered after it. Expected lane: standard.

Order: first of the operator requests, right after `i134` or beside it. `o2-wait-for-agents.md` builds on it.
