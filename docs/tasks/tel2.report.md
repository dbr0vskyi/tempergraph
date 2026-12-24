# Code report: tel2

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_telemetry_verbs.py::test_a_receiver_started_afterwards_gets_the_thread_as_one_trace_with_no_text` |
| AC 2 | done | The drift test must export `request` spans that no executor of this release records, so no run or verb can produce every name of the table, and it feeds the span builder written records instead. |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_telemetry_live.py::test_a_sink_alone_sends_the_trace` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_telemetry_live.py::test_no_text_and_no_key_leaves_a_run` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_telemetry_live.py::test_a_silent_receiver_costs_at_most_max_wait_and_the_surplus_is_counted` |
| AC 6 | done | `plugins/tempergraph/engine/tests/test_telemetry_verbs.py::test_drops_shows_the_counts_of_every_root_and_changes_nothing` |
| AC 7 | done | `plugins/tempergraph/engine/tests/test_telemetry_verbs.py::test_the_stored_trace_is_the_live_one_and_pruned_values_are_missing` |
| AC 8 | done | `plugins/tempergraph/engine/tests/test_telemetry_extra.py::test_every_verb_behaves_without_the_extra_apart_from_sending` |
| AC 9 | done | The criterion is about the guide's prose, which a person reads and no command or caller runs, so no test of it starts at a public entry point. |
| AC 10 | done | The criterion is about the tests themselves and the CI file's install line, which no user or caller runs. |
| AC 11 | done | The criterion is about the wording of spec marks, this report and one change note, which are documents and not a behaviour a command produces. |

## The refusal of what this slice does not build

A sink that sets `local_only` or `private_hosts`, sets `content` above `none`, lists `metrics` in `signals`, or whose endpoint is not on loopback is refused with the reason word `not_in_release` (TEL-B54, TEL-B62). Both refusals are in `plugins/tempergraph/engine/src/tempergraph/observe/telemetry/config.py`. The slice that builds the levels and the local-receiver rule removes it there for `content`, `local_only`, `private_hosts` and the loopback limit; the metrics slice removes it for `signals`.

## Not built

| What | Behaviours and criteria | Slice that builds it |
|---|---|---|
| The levels that carry text | TCL-B2 to TCL-B4, TCL-B6 to TCL-B8, TCL-AC2, TCL-AC4, TCL-AC5, TCL-AC3 beyond the alias; the exception of SEC-B14, so SEC-AC12 holds at `none` only | The next request: the levels and everything that guards them |
| The local-receiver rule | TEL-B6, TEL-B41, TEL-AC18, TEL-AC23 | The same next request |
| The proxy and redirect rules of a local-only send, and the address check at send with its reason words | TEL-B42, TEL-B43, TEL-B52, TEL-AC13 | The same next request. Until then TEL-B55 and TEL-B62 keep every connection on loopback, with no proxy and no redirect |
| Metrics | TEL-B25 to TEL-B31, TEL-AC5, TEL-AC4 for the metric names | A later metrics request |
| `request` spans in a real run | TEL-B17: the builder makes them from a `requests` list, which no executor of this release records | The request that adds an executor that records model requests |

## Specs changed against the landed design

Discovery changed these before the code, and the hand-off (`docs/tasks/tel2.handoff.md`) gives the source of each:

- TEL-B62 and TEL-B55 accept and connect to loopback only: the answer to the owner decision U1, given by the operating agent while the owner is away, for the owner to review at the landing.
- TEL-B54 and the reason words of TEL-B51: a level or setting of a later slice needs a refusal of its own.
- TEL-B11 and TEL-B49: a sink with no `signals` gets spans only, because metrics are not built.
- TEL-B48: `stats export --since` leaves paused threads out.

## Verification

The phases ran only the test files of their rows. The gate runs the commands below.

In the visit that fixed the review's findings, none of the plan's five commands was seen to finish: the preview was started twice and stopped by the session's tool limit, after 20 and after 40 minutes, with no output. The gate's run is the evidence. What the visit did see:

- `ruff check` on `src/tempergraph/observe`, `tests/test_telemetry_live.py` and `tests/test_telemetry_verbs.py` passed, and `mypy` on the changed source files under `observe/` found no issues.

- The new tests for the four blocking findings failed before the fix (7 failed, 29 passed in `tests/test_telemetry_verbs.py` and `tests/test_telemetry_live.py`).
- After it, `tests/test_telemetry_verbs.py`, `tests/test_telemetry_live.py`, `tests/test_telemetry_delivery.py`, `tests/test_telemetry_trace.py`, `tests/test_telemetry_config.py`, `tests/test_telemetry_extra.py` and `tests/test_sinks.py`: 147 passed, 3 skipped.
- The 3 skipped tests need `tempergraph[otel]`, which is not installed here: the real protobuf over HTTP, the real partial-success answer and the gRPC receiver were not exercised on this machine.

Specs outside the plan's front matter read for this change, none made false: `engine-cli.spec.md` (CLI-B8), `observability-and-cost.spec.md` (OBS-B7), `contracts.spec.md` (CON-B14, CON-B1), `run-detail-document.spec.md`, `runs-without-a-final-exit.spec.md`, `promotion-check.spec.md`, `cause-rates-by-version.spec.md`, `improvement-data.spec.md` (the sink key), `supervision-cost.spec.md`, and the monitor's `band-status-and-alerts.spec.md` and `data-sources.spec.md` (`run_exit`).

## Deviations

- Review finding 1: the plan's hand-off closes a unit span at any gate but `RETRY`. That sent a map's unit after its first item, so `observe/telemetry/spans.py` now leaves it open at `NEXT` too, and at an item's gate that is not `PROCEED`.
- Review finding 2: the plan keys the span outbox by sink name alone. Each waiting request is now marked in its file name with its state root, whose path is in `<mark>.root` beside it, and a flush sends it only where that root's `sinks.json` files and the home folder's send the sink's name. The requests of a state root that is gone stay in the outbox, reported `no longer configured`.
- Review finding 3: the `thread` and `segment` spans are offered last, and in a full queue each takes the place of the newest other span, counted `full`; the `segment` span's `tempergraph.spans_dropped` is read after that. A span that fails to be written to the outbox afterwards is counted in the `export` record and not in the attribute.
- Review finding 4: the plan lists `tempergraph.spans_dropped` as missing for a stored segment with no `export` record. TSX-B1 asks for the live value, so a segment that has a `run_exit` and no record of the sink now sends 0; a killed segment still lists it as missing.
- The review's findings 5 to 7, which it marks not blocking and the reason of this visit does not list, are not changed: `run --check` says nothing about a refused `otlp` sink; in-process observers do not get the `export` records (EVT-B23); no drift test compares the resource attribute names (TEL-AC4).
- Phases 1 to 4: the rows' code and tests were already in their files from an earlier visit, so the phases only checked and marked them. Their tests were not seen failing first in those sessions.
- `observe/telemetry/export.py` (row 4.4's file) was changed in phase 5, as the previous review asked: the `thread` and `segment` spans are offered only in the final build, because `finding_recorded` written after `run_exit` moved their end and broke TSX-B1 with row 5.7's change alone. A process killed between `run_exit` and the end of the export sends those two spans only through `stats export`.
- Phase 6 added the `telemetry-export.spec.md` row under `Depends on` in `local-observability-store.spec.md`, because LOS-B10 now links it.
- Join visit: `tests/test_telemetry_verbs.py` (row 5.1) and `tests/test_telemetry_live.py` (row 4.2) each extend one test, so that AC 1 and AC 3 are each carried by a test that starts at a run or a verb.
- Join visit: restored a space that the change had removed on one line of `observe/sinks.py`.
- Gate fix visit, two spec files that no row names: `telemetry-stored-export.spec.md`, as discovery wrote it, held criteria of two prefixes, which the engine's spec-form test refuses. `TEL-AC14` and `TEL-AC15` moved, id and text unchanged, to `telemetry-export.spec.md`, which gains the `Depends on` row they need. The stored-export spec gains `TSX-AC5` (TEL-B46) and `TSX-AC6` (TEL-B47, TEL-B48), so that each of its behaviours is still named by one of its own criteria, and lists TSX-B3 before TEL-B45. No behaviour changed. The two tests in `tests/test_telemetry_verbs.py` that already assert the new criteria carry their ids. The plan's mentions of `TEL-AC14` and `TEL-AC15` still name existing criteria.
