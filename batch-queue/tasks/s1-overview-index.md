The engine's overview spec has room for the index lines of the specs that come next, and loses nothing else (issue: #361)

Ready (2026-12-02). Engine documents and tests only (`plugins/tempergraph`); no source file changes; the engine names no workflow. Decided 2026-12-02: the index is compressed, as the spec rule allows; the budget stays; no owner decision is needed. It merges before `a3-attention-page-file.md`, the first queued request that adds an engine spec.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

## Measured

On 2026-12-02, trunk `d65ac429` (the file last changed in `dcedfdc4`), `plugins/tempergraph/docs/specs/overview.spec.md`:

| What | Bytes | Lines |
|---|---|---|
| The file, of 30,720 bytes and 400 lines | 30,710 (10 free) | 287 |
| Purpose section | 21,436 | 140 |
| Purpose without the index (what the system is, layers, goals G1 to G14, what it is not, closing paragraph) | 5,851 | 31 |
| The 109 index lines (one per component spec; the folder has 110 spec files) | 15,585 | 109 |
| of which the links `- [name](name)` with line ends | 6,303 | |
| of which the id prefixes (` CON`, ` OUT (split from …)`) | 437 | |
| of which the descriptions after the colon | 8,845 | |

- A mean index line is 143 bytes (median 121, longest 399); a description is 81 bytes on average (shortest 14, median 61, longest 344). No index line fits in 10 bytes.
- What a compression frees: link and prefix only, 8,845 bytes (a new line then costs about 62 bytes: room for some 140 lines, and the 400-line limit binds first, at 113 more lines); descriptions held to 40 bytes, 4,735 bytes (a new line about 105 bytes: room for 45); held to 60 bytes, 3,266; held to 30 bytes, 5,668.
- The spec rule (`plugins/temperspec-tgraph/rules/spec.rule.md`): "Length" allows a split by capability or a compression and no larger budget; "The overview spec" asks that the Purpose "names every component spec by its path". Who uses a spec and what it owns is in each spec's own Purpose and in the generated capability list.
- The goals G1 to G14 name their owners by id prefix only (`(JDG, GRD)`), and OVR-AC1 reads that. The index is the one place in the file that ties a prefix to a path.
- `tasks/i291.md` noted that the text of the index lines exists in no other file. Criterion 3 covers what is removed.
- Tests that read the index (engine, `plugins/tempergraph/engine/tests/`):

| Test | What it reads |
|---|---|
| `test_spec_form.py::test_the_overview_names_every_spec` | `(<file name>)` for every spec file, in the text before `## Behaviours` |
| `test_spec_form.py::test_ac13_the_new_specs_are_named_and_the_budget_holds` | `(command-run-environment.spec.md)` and `(engine-identity.spec.md)` in the same text |
| `test_cause_bindings_documents.py::test_the_overview_purpose_names_the_spec_and_los_b7_names_the_record` | `cause-bindings.spec.md` inside the Purpose section |
| `test_ci_tags_job.py` (line 114) | `version-tags.spec.md` anywhere in the file |
| `test_spec_budget.py` | the overview within 30,720 bytes and 400 lines, naming no workflow |

  The tests under `plugins/temperspec-tgraph/tests/` read that package's own overview spec, a different file, and are not touched.
- Other specs within 200 bytes of the budget on the same trunk, all in `plugins/tempergraph/docs/specs/` (evidence only; later candidates, not this request): `executor-claude-code.spec.md` 30,719 (1 free), `check-contract-and-command-runs.spec.md` 30,717 (3), `session-review.spec.md` 30,711 (9), `self-improvement.spec.md` 30,705 (15), `run-settings-and-overrides.spec.md` 30,600 (120), `improvement-proposals.spec.md` 30,521 (199). No spec of another plugin is within 200 bytes.

## Acceptance criteria

1. The overview has room: the file is at least 4,400 bytes under its budget of 30,720 bytes and within 400 lines, and at least 40 more index lines of the form the index then has would fit.
2. Every spec is still reachable from the index: each spec file in `plugins/tempergraph/docs/specs/` other than the overview is named in the Purpose once, by its path, as a link that resolves, together with its id prefix, so every owner that goals G1 to G14 name still leads to a file.
3. Nothing else is lost: goals G1 to G14, behaviours OVR-B1 to OVR-B21, criteria OVR-AC1 to OVR-AC5 and the open questions keep their ids and their text, and every link to a decision record or a research note outside the index stays. A statement taken out of an index line that the spec it names does not state itself is listed in the task notes, and none of the listed statements is a rule of the system.
4. The tests that read the index pass with their assertions unchanged (the five rows under "Measured"), and a test fails when an index line is longer than the bound this change sets, so the room is not spent on descriptions again. Each new test carries the id of the criterion it proves.
5. No other spec, no rule file and no decision record changes, and the budget stays 30,720 bytes; the engine suite, `ruff check src tests` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_spec_form.py tests/test_spec_budget.py tests/test_cause_bindings_documents.py tests/test_ci_tags_job.py` with each test file the run creates (the full suite runs at the code gate), `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `overview.spec.md` (Purpose, OVR-B21, OVR-AC1 to OVR-AC3), `spec.rule.md` ("Length", "The overview spec", "Depends on", "Ids and links"), `documents.rule.md` (rule 2), decision record `the-engine-names-no-workflow` (accepted). Discovery may choose otherwise and says why.

- Keep one line per spec, `- [<file>](<file>) <PREFIX>` followed by at most a few words (for example a bound of 40 bytes after the prefix): 4,735 bytes freed. Link and prefix alone frees 8,845. One line per spec keeps a later addition a one-line diff and keeps two runs from editing the same line.
- The introducing sentence "each owning what follows its name" is reworded to match the form.
- The split notes (`OUT (split from run-outcome)`) are prefix information and stay, or shorten to the prefix where the split spec's own text says where it came from.
- The new test sits beside `test_the_overview_names_every_spec` and reads the bound from one constant.
- Not chosen: a split of the index into group files (the rule's "The overview spec" names one overview and would have to change); generating the index (`tasks/i291.md`: needs a source line in each spec); a larger budget (the rule allows none).
- No accepted decision record is moved by this. An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

- The six other specs near their budget ("Measured"): each is its own request when a run next needs room in it.
- Any change to `spec.rule.md` or to the budget; the overview specs of the workflow packages and of the monitor.
- Moving text from an index line into the spec it names. If discovery finds a removed statement that is a rule and is stated nowhere else, it stops and asks (several of those specs have no room).

Likely files: `plugins/tempergraph/docs/specs/overview.spec.md`, `plugins/tempergraph/engine/tests/test_spec_form.py` (one new test), the version files and one change note. No file under `engine/src/`.

Must not run beside: every queued request that edits the engine's `overview.spec.md`, each by adding a spec and its index line: `a3-attention-page-file.md`, `i301a`, `i283`, `i280`, `i277c-cost-signal.md`, `i296`, `i211a`, `i282`; `r3-suite-reuse.md` if it takes a new engine spec for its behaviours (its file leaves that open: `check-contract-and-command-runs.spec.md` has no room). May run beside `i134`, `i134j`, `i307b` (package only), `o3-detach`, `o1b`, `o2`, `o4`, `o2b`, `o1c`, `a1`, `a2`, `a3b` and `i303` (no shared file). Expected lane: standard: 109 changed spec lines are over the quick lane's limit of 60 spec lines (`r2-quick-limits.md`), though the criteria (5), the code files (0) and the test lines fit.

Order: before `a3-attention-page-file` (the first queued request that adds an engine spec); in the order it sits after `a2-question-shape`, and a free second slot may take it earlier beside any run in the "may run beside" list. Rule 14 holds for its landing.
