A stop can be read where it happens and read back after it was answered (issue: #319, slice 2, part 2)

DRAFT (2026-12-02): not launched. Waits on one owner decision (below) and on `o1b-stop-document-2.md` merging. Engine only. This is what is left of slice 2 of #319 after `o1b`: each need here takes a new record or changes what a verb prints or writes.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

## Open owner decision

`status <thread>`, bare `status` and `attention` write for a thread whose runner was lost (`improve/lost.py`: a ledger row, records, one loop child, which can spend), while CLI-B12 says the read verbs write nothing. Move the write to a verb named for it, or state the exception in the spec? Recommended: move it; `status` and `attention` only report, and the stop document names the new verb (STD-B5). Criterion 4 is written for the recommended answer and is dropped or rewritten on the other.

## Acceptance criteria (draft)

1. An operator who starts or resumes a run reads why it stopped in that command's own output at exit 3, 4 and 5, and for every waiting thread in the output of `attention`, with the same facts as the stop document and within its size bound.
2. A pause that has been answered can be read back through a verb after the thread moved on: its blockers, question texts and refused tool access, and the decision that answered it with its reason word (#314, #272).
3. The post-run digest needs no file read: the failed criterion ids of a step's preview of its gate, and how long each check ran, are readable through a verb without the full run log.
4. No read verb writes or spends for a thread whose runner was lost: the hand-over to the loop happens through a verb named for it, the read verbs report the state and name that verb, and a test with file hashes proves it for `status`, `attention` and `why`.
5. Every text is scrubbed as the detail document's is; no prompt, transcript or model text is added to a record; for each criterion at least one test reads state that a real run wrote; the specs state the behaviour within their byte budgets; the engine suite, `ruff check src tests` and `mypy` pass.

## Proposed design (not binding)

To be checked at drafting: `stop-document.spec.md`, `engine-cli.spec.md` (CLI-B12, CLI-B27), `run-events.spec.md`, `gate-and-human.spec.md` (HUM-B16, HUM-B22), `runs-without-a-final-exit.spec.md` (SIL-B29), `improvement-data.spec.md` (IMD-B23); decision records `a-thread-that-ends-without-a-final-exit-is-handed-to-the-loop`, `a-supervision-journal-written-by-the-host-not-by-read-only-verbs` (both proposed).

- The `pause` record, or a file beside the run log, keeps the scrubbed and bounded payload of the pause; the `human` record keeps the reason word; the `check` record keeps a duration; the `self_check` record keeps its failed ids.
- If five criteria prove too many for one run, criterion 4 becomes a request of its own.

## Out of scope

`attention --follow`; the monitor pane; `wait` (`o2` and `o2b`).

Likely files: `run/nodes.py`, `run/runner.py`, `run/events.py`, `observe/stop_document.py`, `observe/detail.py`, `cli/main.py`, `improve/lost.py`, `durability/status.py`, `docs/specs/stop-document.spec.md`, `engine-cli.spec.md`, `run-events.spec.md`.

Must not run beside: it changes records in `run/nodes.py` and `run/runner.py`, so not beside `i300`, `i303`, `i211a`, `i255b`, `i189c-previews.md`, `r3-suite-reuse.md`; nor beside `o1b`, `o2`, `o2b`, `o3`, `i295b`, `i296`, `i277c-cost-signal.md`, `i256`, `i228a`, `i282` (`cli/main.py`, `observe/`, `engine-cli.spec.md`, `durability/status.py`). Expected lane: standard.

Order: after `o1b` and `o2` have merged; `after.sh` keeps its two facts (reason words, check durations) until this lands.
