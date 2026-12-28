A row of the plan is built when every clause of its Change cell has its line in the file it names, not when its tests pass: the phase and code prompts carry the rule the improvement loop drafted, and the rule is pinned as a package fact (issues: #384, #434; loop proposal 005178011ce8)

Ready (2026-12-28), small, one run, target 15 USD. PACKAGE, `plugins/temperspec-tgraph` only: no engine source changes.

Start note (operator, 2026-12-28; written by an agent, no decision of the owner is quoted except: this stream fixes the issues the improvement loop filed, with the loop drafting each fix, so that the loop's value can be measured). The change was drafted by the loop for cluster `762f46222d8a7663` (cause `judge_blocked:ts-phs-change`, 77 runs, base version 0.11.0): proposal `005178011ce8`, branch `improve/005178011ce8`, a change to `prompts/phase.md` steps 4 and 8. Its rule, as the loop wrote it: "A row is built when every clause of its Change cell has its line in the named file, not when its tests pass, so a session finds that line for each clause before it marks the row." The loop's cause analysis of this cluster did not give a cause (its record is refused, `unparsed`), so the draft stands on the cluster alone. Take the drafted change as the change to make in the phase prompt; change its wording only where a spec, a decision record or a gate shows it wrong, and say why in the plan. Spec first (`phase-coding.spec.md`, `code.spec.md`). If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record. No other stop is expected.

Operator's additions to the loop's draft (recorded as gaps of the loop): criterion 2 (the code step builds rows the same way when a plan has no phases, and its gate's criterion `ts-code-change`, loop issue #434, is the same cause one unit later; the draft changed only the unit of its own cluster) and criterion 3 (the pin, as for the rule of request `c432`).

Known to bear on it, read before the plan: issues #384 and #434 with their comments; the proposal's patch (`git diff dbr0vskyi/trunk improve/005178011ce8 -- plugins/temperspec-tgraph/prompts/phase.md`); `prompts/phase.md` and `prompts/code.md` (step 4, the code row, and the step that writes the completed marks); `judges/phase.md` and `judges/code.md` (what the gates compare a row with); `outcome.json` (`ts-phs-change`, `ts-code-change`); `docs/specs/code.spec.md` (its package facts, `ts-code-onetest` and `ts-code-carries`); `docs/specs/phase-coding.spec.md`; `tests/test_package_facts.py`.

## Acceptance criteria

1. The phase prompt states the rule: for a code row the session makes the change its Change cell states in the named file, every clause of it and nothing beyond it, and a clause no test reaches is still part of the row; before it writes the completed marks it finds, for each row it built, the line of the row's file that holds each clause of the Change cell (each case of a test row being a clause), and builds any clause that has none. The prompt keeps a short reason with the rule (the gate quotes that line for every row).
2. The code prompt states the same rule for the rows it builds itself, in the same words where the two prompts share them, and contradicts no sentence it already holds.
3. The rule is a package fact of the code spec, as `ts-code-carries` is (a new fact id, or an existing one widened; the plan says which and why), and `tests/test_package_facts.py` fails when either prompt drops one of its phrases.
4. No criterion of `outcome.json`, no judge brief and no check changes.
5. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

Version and notes: the integration branch holds the unreleased package version 0.11.0; one note in `plugins/temperspec-tgraph/changes/0.11.0.json`, next free id read at the run's base, written for a user: a row of the plan is now built and marked only when every part of its change is in its file; its `line` within 25 words and 200 characters. The package's stamp and generated files are renewed by the repository's declared regeneration if they change.

Verify: the repository's declared commands for this package (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

## Out of scope

A trial of the proposal; recording the fixes (`improve fix`, the operator's, after the landing); the judges' reading of rows.

Likely files: `prompts/phase.md`, `prompts/code.md`, `docs/specs/code.spec.md`, `tests/test_package_facts.py`, `tests/test_gate_criteria.py` (the count of facts), one change note, the stamp files.

Must not run beside: a run that edits `prompts/code.md` or `prompts/phase.md` of this package.
