The spec check finds criteria with a second or foreign id prefix at the step that writes the spec, so that a run learns the package's own written rule there and not hours later from a repository's test suite (found by the operator in three runs on 2026-12-24; issues: none filed)

Ready (2026-12-24), small, one run, target 12 USD. PACKAGE, `plugins/temperspec-tgraph` only: no engine source changes.

Start note (operator, 2026-12-24; written by an agent, no decision of the owner is quoted). The package's spec rule says that the prefix of a spec's ids is "the same for the whole spec", with one exception: a behaviour moved by a split keeps its id. The form check of the design step does not look at it, so a spec that numbers its new criteria with a new prefix beside the old one passes the design step, its judge, the plan and the review, and fails only where a repository has its own test for the rule. Spec first (`discovery` and the spec that owns the form check), then the check. If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record. No other stop is expected.

Known to bear on it, read before the plan: `plugins/temperspec-tgraph/rules/spec.rule.md` (the id rules of behaviours and criteria and the split exception), `plugins/temperspec-tgraph/docs/specs/` (the specs of the design step's check and of the spec form), the code `workflow/temperspec/specfmt.py` (`parse_spec`, `own_prefixes`), `workflow/temperspec/checks.py` (`_spec_form`, `discovery_check`, and every other step's check that calls `_spec_form`; the preview of a step's own check), `prompts/discovery.md`, `prompts/code.md` (a code step edits specs too).

## Measured (the operator's machine, 2026-12-24)

- Three of the last eight engine runs added criteria with a second prefix to a spec, or a first behaviour whose prefix none of the criteria carries. Each passed the design step's check and judge and the plan's; each was found by one test of the repository's own suite at the code gate, which takes between 30 and 156 minutes there, and cost one more attempt of the code step.
- The rule was already in the rule file the step reads.

## Acceptance criteria

1. One prefix per spec. The form check fails a spec whose criteria carry more than one prefix, and a spec whose criteria's prefix is not a prefix of a behaviour it defines. The finding names the line, the prefixes found and the prefix to use; the fix says to number the criterion on with the spec's own prefix.
2. The split exception holds. A spec that defines behaviours moved from another spec with their old ids beside its own passes, as the rule file says; its criteria carry one prefix. The spec states how the check knows the spec's own prefix in that case.
3. Only what the run wrote is judged. A spec that broke the rule before the run and whose behaviours and criteria the run left as they were is no failure of the run; a criterion the run added with a foreign prefix is, also in a spec that already mixed prefixes.
4. Every step that edits a spec sees it before it ends. The finding is in the preview of the step's own check, for the design step and for every later step whose check reads the form of an edited spec, under the form criterion that exists.
5. The rule file says the rule once for behaviours and for criteria in words that cannot be read as "a new prefix for a new part"; the prompts do not repeat it.
6. Tests in the package's suite, each failing at the base: a second criteria prefix (fails, with the line and both prefixes); a criteria prefix no behaviour carries (fails); a split spec with moved behaviours (passes); an old spec that mixes prefixes, untouched (passes) and with a new foreign criterion (fails on that line only); the preview shows the finding. No test starts a live model session or pins a fixed change note id.
7. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are defined once; each spec stays within 30,720 bytes and 400 lines.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

Version and notes: one note in `plugins/temperspec-tgraph/changes/0.11.0.json`, next free id at the run's base, for a user: a spec that numbers its criteria with a second prefix is now corrected by the step that writes it. Generated files are renewed by the declared regeneration if they change.

Verify: the repository's declared commands for this package (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

## Out of scope

Any other form rule; renumbering existing specs; the engine; the repository's own test, which stays as the second net.

Likely files: `workflow/temperspec/specfmt.py`, `workflow/temperspec/checks.py`, `rules/spec.rule.md`, the owning spec, tests, one change note, the stamp.

Must not run beside: a run that edits the package's `specfmt.py` or `checks.py` (`wa1`, `rs1`).
