A step's prompt, a gate's check, a judge and a finalizer of a continued thread can read the thread's adjustment, the labels left out or changed and their reasons, as the engine recorded it (issue: #402; engine need of package slice `h2p`; related #322, #359)

Ready (2026-12-14), standard. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture workflow that names no workflow; the engine names no workflow, unit, criterion or document of a package. The package half is the request `h2p`, which waits for this one; nothing of a package is built here.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Known to bear on it, read before the plan:

- `thread-continuation.spec.md`: CTN-B1 (the start and its entries), CTN-B2 (label and reason forms), CTN-B7 (`continues` in `run_started`), CTN-B10 (a rerun keeps it). `criteria-stay-as-stated.spec.md`: CRS-B1 to CRS-B5; CRS-B5 says an adjustment changes no gate's criteria, so what is built here is a read-only statement beside the criteria, never a change of them. `step-values-and-template-keys.spec.md`: VAL-B8 (template keys; a field naming none is refused at validation, an input or artifact named like an engine key is `reserved-key`), VAL-B7 (where values are read). `check-contract-and-command-runs.spec.md` (what a check is given; 147 bytes free of 30,720). `finalizer-contract.spec.md`. Records `a-thread-continues-another-from-an-adjustment-given-at-its-start` (accepted: the adjustment is part of the request a caller gives at the start; the engine reads no request text) and `a-run-only-flags-a-criterion-and-an-adjustment-is-made-outside-it`. An accepted record is never rewritten: a pointer or a new record.

## Measured

Base: trunk `8721badb6`, engine 0.12.0 (unreleased). Paths under `plugins/tempergraph/engine/src/tempergraph/`.

- The adjustment lives in the run's state at `run.meta.continues` (`run/runner.py`, near lines 481 and 985), written from `settings.continues` (near line 129). The only reader is the outcome record (`run/outcome_record.py`, near line 99) and the request-file refusal (`run/continuation.py`, near line 142).
- `CheckContext` (`run/checks.py`, near line 78) holds `request` (`{task_id, inputs}`, built near `run/runner.py:982`), `values`, `artifacts`, `facts` and `settings`; no adjustment. The check's context is made from state at `run/nodes.py`, near line 1431, which passes `state["values"]` and not `state["run"]`.
- `FinalizerContext` (`run/finalize.py`, near line 24) has `task_id`, `thread_id`, `workflow`, `branch`, `base`, `artifacts`, `values`, `facts`, `run_options`: no adjustment.
- VAL-B8 lists the template keys: `task_id`, `thread_id`, `workflow`, `unit`, `attempt`, `visit`, `branch`, `base`, `workdir`, `run_label`, item keys, inputs, settings, artifacts. No key holds the adjustment, and no `references` or `subject` entry of a judge can name it.
- So a package cannot tell a step, a check, a judge or its last stage which criteria were left out or changed for this thread. Searched `run/prompt*`, `run/judging.py`, `run/gate.py`, `api.py`: nothing reads `continues` there.

## Acceptance criteria

1. A gate's check, and a finalizer, of a thread started with `run --continues` and entries can read the adjustment: the continued thread's id and each `changed` and `left_out` entry as label and reason, exactly as CTN-B7 records them. A thread that continues none reads none. A fixture run (start, then `resume` after a pause, then `rerun`) shows a check and a finalizer reading the same entries each time (CTN-B10).
2. A step's prompt and a judge's reading can name the adjustment: with entries, a prompt and a judge's prompt hold one line per entry (kind, label, reason), and nothing else is added to them. With no adjustment the rendered prompts, the judges' prompts and the prompt digests are byte for byte today's, and a workflow that uses the chosen name as an input or an artifact still validates (a must-fail fixture shows the one that would be refused, and the report says how many workflows of the repository are touched: none expected).
3. Read-only: nothing a step, a judge or a check writes, says or stores changes what a later reader gets, and no gate's criterion, grade or verdict word changes because it can be read (CRS-B1 to CRS-B5). A fixture in which a step, a judge and a check each try to write the adjustment ends with the recorded `continues` unchanged and the same grades a run without the reading gives.
4. Everything else is as on the base, proven by the existing tests unchanged.

Existing tests change by one rule: only a test that pins the exact list of template keys or the exact fields of the check's or the finalizer's context may change, each listed in the report with its reason; a change to any other existing assertion is a finding.

Each new test drives a real fixture run through `run`, `resume` and `rerun` with scripted sessions (never a function on a hand-built context), carries the id of the spec behaviour it proves, and must FAIL on the base commit; the report says how that was shown. The specs state the behaviour within their 30,720-byte budgets, measured with `wc -c`: `check-contract-and-command-runs.spec.md` is near it, so new behaviour goes to `thread-continuation.spec.md` (12,457 bytes) and `step-values-and-template-keys.spec.md` (15,338), or a spec of its own, with at most a pointer elsewhere. Generated files stay as the generators write them. One change note with a human `line` of at most 25 words and a `group` already in use (`Runs`) goes in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json`; version numbers and note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script, a command outside `tempergraph.commands.json` or the full suite.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_thread_continuation.py tests/test_continuation_outcome.py tests/test_template_keys.py tests/test_finalizer_outcomes.py tests/test_checks.py` (add each test file the run creates), `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

- One read-only value built from `run.meta.continues`: an engine template key that renders the lines, a field of the check's context and of the finalizer's context, and a name a judge's `references` can use.
- A name that no workflow of the repository uses as an input or an artifact.
- Labels and reasons are the caller's text, already scrubbed and cut by CTN-B2; they are shown as quoted data, never as an instruction to the engine.

## Out of scope

- What a package says about a left-out criterion, which criterion a label names, the briefs, the documents and the pull request text (`h2p`).
- Letting a run write or change an adjustment (CRS-B1 to CRS-B4); what a ruling does (Q60).
- A criterion's grade or the verdict word (built: OUT-B37 to OUT-B39).

Likely files: `run/runner.py`, `run/nodes.py`, `run/checks.py`, `run/finalize.py`, the template renderer and its key list, the judge's reading code, `docs/specs/thread-continuation.spec.md`, `docs/specs/step-values-and-template-keys.spec.md`, tests beside them, one change note.

Must not run beside a request that edits `run/checks.py`, `run/nodes.py` or `run/finalize.py` (`n5`, `n1`, `g6` when live), nor beside `h2p`.

After it lands (outside the run): request `h2p` is launched; it uses the name the spec states.
