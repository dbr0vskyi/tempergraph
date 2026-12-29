The code judge grades a related spec from its whole statement, not from the part a cut evidence left, and reads every behaviour of a related spec that names the changed code, so that it blocks a change only for a behaviour the change really makes false (issues: #433; related #670; loop proposal c4e67c7048da)

Ready (2026-12-29), small, one run, target 15 USD. PACKAGE, `plugins/temperspec-tgraph` only: no engine source changes.

Start note (operator, 2026-12-29; written by an agent, no decision of the owner is quoted except: this stream fixes the issues the improvement loop filed, with the loop drafting each fix, so that the loop's value can be measured). The loop's cause analysis of cluster `199211a57b4914f6` (cause `judge_blocked:ts-code-related`, base version 0.11.0) gave no cause: record `b1f7fdd95426` is refused, `unparsed`. The change was drafted by the loop anyway: proposal `c4e67c7048da`, branch `improve/c4e67c7048da`, two edits of the code judge's brief `judges/code.md`. Its rule, as the loop wrote it: "When the evidence a judge is given can be cut, its brief names the file that holds each line its grade rests on in full, so the judge grades from the whole and not from the part it happened to see." Open issue #670 reports the same symptom from the other side (the code judge's check evidence is cut in the middle). Take the drafted change as the change to make; change its wording only where a spec, a decision record or a gate shows it wrong, and say why in the plan. The draft's second edit narrows what the judge reads for related specs to the behaviours the check's statement lists; keep that only if the check's statement lists every behaviour of a related spec that names the changed code, and say in the plan what you found. Spec first (`code.spec.md`, the spec that owns the code judge's brief). If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record. No other stop is expected.

Operator's additions to the loop's draft (recorded as gaps of the loop): criterion 3 (a spec behaviour and a test that pins the brief's rule; the draft has none).

Known to bear on it, read before the plan: issues #433 and #670 with their comments; the proposal's patch (`git diff dbr0vskyi/trunk improve/c4e67c7048da -- plugins/temperspec-tgraph/judges/code.md`, keeping in mind it was made from an older trunk); `judges/code.md` whole; `outcome.json` (`ts-code-related`); `workflow/temperspec/places.py` and `workflow/temperspec/checks.py` (how the check states each related spec, which behaviours it lists, what is cut and where the whole statement is kept); `docs/specs/code.spec.md`; the tests of the code judge's brief.

## Acceptance criteria

1. The code judge's brief tells the judge, for each related spec, where the whole statement is kept when the evidence shows a cut one, and to grade a related spec only from the whole statement.
2. The judge reads every behaviour of a related spec that names the changed code. If the brief points it at the behaviours the check's statement lists, the plan shows that the check lists every such behaviour. Otherwise the brief keeps the wider reading. No behaviour the change makes false goes unread.
3. The brief's rule is stated as a spec behaviour with an acceptance criterion, and a test fails when the brief drops one of its phrases.
4. No criterion of `outcome.json` and no check changes.
5. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

Version and notes: the integration branch holds the unreleased package version 0.11.0; one note in `plugins/temperspec-tgraph/changes/0.11.0.json`, next free id read at the run's base, written for a user: the code gate now judges a related spec from its whole text, not a cut part; its `line` within 25 words and 200 characters. The package's stamp and generated files are renewed by the repository's declared regeneration if they change.

Verify: the repository's declared commands for this package (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

## Out of scope

The size at which the engine or the check cuts evidence (#670's own fix); a trial of the proposal; recording the fix (`improve fix`, the operator's, after the landing).

Likely files: `judges/code.md`, `docs/specs/code.spec.md` or the spec owning the brief, a test of the brief, one change note, the stamp files.

Must not run beside: a run that edits `judges/code.md` of this package.
