Discovery rereads each behaviour it wrote together with its scenarios, criteria and purpose, the way the generality judge reads them, and replaces an example value copied from the task or the reading findings with an invented one on the same side of the rule, while keeping every value the capability itself defines, so that the generality gate does not block a spec for the task's case left in a scenario (issues: #410; loop proposal c29a962b148d)

Ready (2026-12-30), small, one run, target 15 USD. PACKAGE, `plugins/temperspec-tgraph` only: no engine source changes.

Start note (operator, 2026-12-30; written by an agent, no decision of the owner is quoted except: this stream fixes the issues the improvement loop filed, with the loop drafting each fix, so that the loop's value can be measured). The loop's cause analysis of cluster `3ce489f35e3851f1` (cause `judge_blocked:ts-dis-general`, base version 0.11.0) gave no cause: record `992c20239d3f` is refused, `unparsed`. The change was drafted by the loop anyway: proposal `c29a962b148d`, branch `improve/c29a962b148d`, step 7 of `prompts/discovery.md`. Its rule, as the loop wrote it: "Reread what you wrote the way its judge reads it, scenarios and criteria included, and replace any example value taken from the task or its findings with an invented one on the same side of the rule's boundary." The draft was made from a trunk older than this run's base; since then the change for #494 edited step 11 of the same prompt (the check preview's few calls). Keep that change. Take the drafted change as the change to make; change its wording only where a spec, a decision record or a gate shows it wrong, and say why in the plan. Spec first (`discovery.spec.md`). If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record. No other stop is expected.

Operator's additions to the loop's draft (recorded as gaps of the loop): criterion 2 (a value the capability itself defines stays; the draft would replace "a number with its unit, a name, a quoted wording" wherever the task gives one, which would also replace a limit, default or name that is the rule itself, against the triage rule that landed for #679, which asks for each criterion's own limits, defaults and cases) and criterion 3 (a spec behaviour and a test that pins the prompt's rule; the draft has none).

Known to bear on it, read before the plan: issue #410 with its comments; the proposal's patch (`git diff 60ef414c9 improve/c29a962b148d -- plugins/temperspec-tgraph`); `prompts/discovery.md` whole (steps 6 to 8 and step 11); `judges/discovery.md` (how the judge grades generality); `outcome.json` (`ts-dis-general`, its scale and check method); `rules/spec.rule.md` (`General rules, not cases`, `Acceptance criteria`, the wording rules); `prompts/triage.md` steps 4 and 6 and `docs/specs/triage.spec.md` TRI-B1 to TRI-B5 (what a need is); `docs/specs/discovery.spec.md`; the tests that read `prompts/discovery.md` (`tests/test_package_facts.py` and others).

## Acceptance criteria

1. Step 7 of the discovery prompt tells the session to reread each behaviour it wrote or edited together with its scenarios, its acceptance criteria and the spec's purpose, as someone who never saw the task, and to replace in a scenario or criterion each example value copied from the task's criteria or the reading findings with an invented value on the same side of the rule, with the reason (the judge reads a copied value as the task's case, not as the capability's rule). It still names what only makes sense next to the task: the old defect, a workflow, a test fixture, a reason.
2. A value the capability itself defines (a limit, a default, a name or a fixed wording that is the rule, not an illustration of it) stays as the rule states it, and the prompt says so; only a value that illustrates a rule is replaced. The prompt does not contradict step 6 of the discovery prompt, the spec rule's `General rules, not cases` and `Acceptance criteria` sections, or what the triage prompt asks a spec to state.
3. The rule is stated in `discovery.spec.md` as a behaviour with an acceptance criterion, and a test fails when the prompt drops one of its phrases.
4. Step 11 keeps the rules landed for #494, no sentence is repeated, and no other step is contradicted.
5. No criterion of `outcome.json`, no judge brief and no check changes.
6. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix and the spec keeps its layout; each spec stays within 30,720 bytes and 400 lines.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

Version and notes: the integration branch holds the unreleased package version 0.11.0; one note in `plugins/temperspec-tgraph/changes/0.11.0.json`, next free id read at the run's base, written for a user: discovery now replaces the task's example values in scenarios and keeps the values a capability defines; its `line` within 25 words and 200 characters. The package's stamp and generated files are renewed by the repository's declared regeneration if they change.

Verify: the repository's declared commands for this package (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

## Out of scope

The generality judge's brief and the criterion's scale (the gate's own); a trial of the proposal; recording the fix (`improve fix`, the operator's, after the landing).

Likely files: `prompts/discovery.md`, `docs/specs/discovery.spec.md`, a test that reads the prompt, one change note, the stamp files.

Must not run beside: a run that edits `prompts/discovery.md` of this package.
