A step value over its declared size is never cut without the step being told, and the reading finding is sized for what reading sessions write (issue: #391)

Ready (2026-12-03). Slot 2, first of the `m*` requests: it fixes part of machine-filed #382. Engine (`plugins/tempergraph`) and one size in the package (`plugins/temperspec-tgraph`); the engine change is stated in general terms and names no workflow.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

## Measured

Engine 0.11.0, trunk `0edacbc2`, one machine's records on 2026-12-03:

- `engine/src/tempergraph/render/output.py:59-61` cuts a value at `max_chars` and appends `value_clipped:<key>` to the attempt's `issues` (VAL-B5). The built-in output check (`run/nodes.py:1589`) fails only `value_missing` and `value_invalid`. `value_clipped` is in no `run.jsonl` of 60 run folders.
- The package declares `gap_finding`, `component_finding` and `phase_note` as `Value(max_chars=1500)` (`workflow/temperspec/__init__.py:211`, `:241`, `:290`) and the prompts state the size (`prompts/read_gap.md:43`, `prompts/read_component.md:25`, `prompts/phase.md:34`).
- `gap_finding`: 235 of 565 reading sessions, in 53 runs, wrote 1,507 to 2,913 characters (95th percentile about 2,200). `phase_note`: 0 of 430 over.
- In #382's blocking judgements, 8 of 30 read name a finding that stops mid-sentence.

## Acceptance criteria

1. A step whose value is longer than its declared size is told so and can fix it: the value is never stored shortened without a finding the retry receives, naming the key, the size written and the size allowed. An author can declare instead that the value is kept whole.
2. What happened to an over-size value is an event of the run's log, and the gate's judge is not shown a shortened value as if it were the step's whole answer.
3. Engine fixtures with the stand-in executor: a value over its size, one at exactly its size, and one declared as kept whole. VAL-B5 states the behaviour; each new test carries the id it proves; nothing names a workflow.
4. In the package, the size declared for each reading finding and the size its prompt states are the same number, held together by a test, and that number holds at least 95% of the findings measured above (or the finding is a file).

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_map_values_in_template.py` with each test file the run creates or touches, `cd plugins/tempergraph/engine && ruff check src tests`, `cd plugins/tempergraph/engine && mypy`; `cd plugins/temperspec-tgraph && python -m pytest tests/test_parallel_reading.py` and `cd plugins/temperspec-tgraph && ruff check .`.

## Proposed design (not binding)

Checked: `step-values-and-template-keys.spec.md` (VAL-B5, VAL-B6), `prompt-rendering.spec.md` (PRM-B11); no decision record speaks of value sizes. Discovery may choose otherwise and says why.

- `value_clipped` joins the issues the built-in output check fails (RETRY, reason `output_contract`), with the sizes in the blocker.
- A declared way to keep a value whole (for example `Value(overflow="keep")`), default unchanged for existing packages or decided in the spec.
- Package: 2,400 characters for `gap_finding` and `component_finding`; `phase_note` unchanged.

## Out of scope

The reading judge's brief; the other two groups of #382; what a judge's prompt cuts (#303, `i303`).

Likely files: `render/output.py`, `run/nodes.py` (the built-in check only), `step-values-and-template-keys.spec.md`, one new engine test file; package `workflow/temperspec/__init__.py`, `prompts/read_gap.md`, `prompts/read_component.md`, `tests/test_parallel_reading.py`; the version files and one change note per plugin.

Must not run beside: a request that edits `run/nodes.py` or `render/` (`i303`, `i295a`, `i295b`, `o1b`, `o1c`), or the package's `workflow/temperspec/__init__.py` or reading prompts (`r2`, `r4`, `r5`, `r6`, `i134j`, `i83b`, `i83c`, `m2`). May run beside `f1b` and the other loop reporting requests by files. Expected lane: quick if its sizes fit (4 criteria, 2 engine code files, under 100 code lines expected; two plugins is the open point), else standard.

After it lands: the share of `ts-rdg-answers` blocks that name a cut finding is counted over the next 10 runs that reach `read_gap` and stated on #382.

Order: slot 2, first.
