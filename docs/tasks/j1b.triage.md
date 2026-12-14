# Triage: j1b

## Task

`batch-queue/tasks/j1b-prepared-labels-confirmed-in-bulk.md` (issue #447, second slice of `j1`): an agent may prepare proposed labels for calibration cases, and a person confirms them in bulk from a review sheet. Engine work, generic, proven with an engine fixture workflow.

## Acceptance criteria

1. A caller that is no person can write a proposed label for a criterion of a case: the expected status, a reason and its own caller block. A case that holds proposals only stays `candidate`, is not scored and counts in no figure and in no state of a gate. A proposal never replaces or changes a label a person wrote.
2. One verb prints, with no model call, the review sheet of a gate: each proposal that waits for a person with its case, criterion, proposed status, reason and who prepared it, the judged criteria ahead of the check-verified ones, and one digest of what it printed; `--json` holds the same. Proposals whose criterion text or whose case's fixture changed after they were prepared are listed apart as stale and are not on the sheet.
3. A person confirms a set of proposals in one command that names the sheet's digest and the set (a gate, cases, or cases with criteria), with exceptions in the same command or by `evals label` first. Each confirmed label is written as that person's label, with the person as `reviewer`, the caller block of the confirmation, and beside it who prepared it. A case becomes `reviewed` when every label JCL-B9 asks of it is a person's. An engine fixture gate with two cases proves that one confirmation makes both `reviewed` and that both are then among the cases a score reads, shown with no model call.
4. A confirmation covers only what the person was shown. The command writes nothing and exits 2 when its digest is not the digest of the current sheet, and names what changed. Run by a caller that is no person, it writes no label, changes no case state and exits 2. A proposal added, changed or made stale after the sheet was printed is confirmed by no earlier digest.
5. Preparing, printing and confirming move no case from `holdout` to `tune` and change no split. A proposal is no second review: `review_agreement` and `second_review` read persons only. Each score and `evals bar` show, per gate, how many scored labels were prepared by a caller that is no person and confirmed in bulk, so a reader of a state sees it. A case whose labels were prepared in a session that the authoring skill or the proposer runs to edit that gate's brief, stance or criteria is `tune`, as JCL-B11 has it today.

## Intent

- Goal: a person can bring a gate's calibration cases to `reviewed` by reading one sheet of prepared proposals and confirming it once, instead of typing hundreds of label commands, while the person stays the only one who labels and the confirmation covers only what they were shown.
- In scope: stored proposals kept apart from person labels; a sheet verb (text and `--json`, digest, stale list); a bulk confirm verb with exceptions and digest check; recording who prepared and how confirmed; the per-gate count in `evals score` and `evals bar`; the spec text (`judge-calibration`, `engine-cli`), the evals skill text, tests with an engine fixture gate.
- Out of scope: building cases from a visit, neutral text and the reach declaration (#446); defects no criterion covers (#448); who may review in a team; a second reviewer's flow; preparing proposals with a model inside the engine; the bar's numbers; labels of any workflow package; version numbers and generated files.
- Assumptions:
  - A1: a proposal is a stored record apart from `labels[]` (the task's `proposals[]` is not binding), so no existing label is overwritten. If wrong: the label-by-non-person rule of JCL-B18 is rewritten instead of extended.
  - A2: JCL-B9's "one per criterion" is unchanged, so check-verified criteria still need labels, now confirmable in bulk. If wrong: the owner decides whether they may be left unlabelled.
  - A3: "a person" is as `caller-provenance.spec.md` defines it (`decided_by`). If wrong: the person test of criterion 4 differs.
  - A4: the "set" of criterion 3 may be whole gate, named cases, or cases with criteria, as the task lists. If wrong: the verb's options change.
  - A5: a label a person confirms singly with `evals label` stays "single", and only the bulk path counts toward the criterion 5 figure. If wrong: the figure's meaning changes.

## Existing documents

- `plugins/tempergraph/docs/specs/judge-calibration.spec.md`: JCL-B9 (gold case set, labels, states), JCL-B11 and JCL-B4 (tune and holdout), JCL-B12 (stale labels), JCL-B15 (figures, `review_agreement`), JCL-B17 (acceptance state), JCL-B18 (`evals label` and `evals bar`, a non-person label is a `candidate`). It states no proposal, sheet, bulk confirmation or count of bulk-confirmed labels. Its open question on who may review in a team stays open.
- `plugins/tempergraph/docs/specs/caller-provenance.spec.md`: who counts as a person.
- `plugins/tempergraph/docs/specs/eval-suites.spec.md`: EVS-B16 and EVS-B18, the grader order ends with a person.
- `plugins/tempergraph/docs/specs/engine-cli.spec.md`: owns verb listings; a new verb or option is added there.
- `plugins/tempergraph/docs/adr/judges-accepted-on-labelled-error-rates.adr.md` and `calibration-cases-split-tune-and-holdout.adr.md`: accepted records; no criterion contradicts them (criterion 5 keeps JCL-B11 as it is).
- Code: `plugins/tempergraph/engine/src/tempergraph/improve/calibration.py` (`write_label` keeps a case `candidate` unless every gate criterion holds a person's label; `usable` skips candidates), `cli/improve.py` (`evals label`), `skills/evals/SKILL.md`.

## Uncertainties

- U1 data: where proposals are stored and what the digest of the sheet covers (the task proposes `proposals[]` in `case.json` and a digest over case, criterion, criterion-text digest, fixture digest, status, reason). Shapes the behaviours of the sheet and of staleness. Route: code
- U2 names: the verb and option names (`evals label --sheet`, `--confirm <digest>`, `--case`, `--except`) and the new fields (`prepared_by`, `confirmed`) are proposed and not binding. Shapes the engine-cli spec and the JCL-B9 label fields. Route: code
- U3 existing behaviour: how a proposal differs from the existing JCL-B18 `candidate` label written by a non-person caller, and whether a proposal for a criterion that already has a person's label is refused or kept aside. Shapes criterion 1's behaviour. Route: code
- U4 failures: what the confirmation does with a proposal that is stale, a criterion with no proposal in the set, or an exception naming a pair that has no proposal; criterion 4 says only "names what changed". Shapes which refusals are behaviours and their exit codes; the stale rule of JCL-B12 and the existing exit codes of `evals label` are where it is looked for. Route: code
- U5 limits: check-verified criteria dominate the label count (672 of 812 and 200 of 250 in the example); the sheet puts them after the judged ones, but whether a gate is bearable is open, and the task says discovery reports if it is not. Shapes whether JCL-B9 is touched. Route: code
- U6 terms: "scored labels prepared by a caller that is no person and confirmed in bulk" in criterion 5: whether the count is of labels or cases, and whether it is shown in the score record or computed at read time. Two readers could measure it differently. Shapes JCL-B15 and JCL-B18. Route: code
- U7 life cycle: what a later edit to a bulk-confirmed label or a later changed criterion text does to its `confirmed` mark, and whether a person who edits the brief after confirming makes the cases `tune` (the sheet's fixed line only warns). Shapes the stale rule JCL-B12. Route: code
- U8 side effects: whether preparing or printing a sheet writes to any file other than `case.json`, and whether the confirmation is recorded for audit. Detail of storage. Route: plan

## Gaps

- G1 spec update: stored proposals of a non-person caller, kept apart from a person's labels and counted nowhere. Owner: `judge-calibration.spec.md`, which holds the label rule in JCL-B9 and JCL-B18 and states the candidate rule only for `evals label`. Searched the spec for "proposal", "prepared", "sheet": nothing. Findable
- G2 spec gap: the review sheet of a gate, its digest, its stale list and its `--json` form. Owner: `judge-calibration.spec.md` (verbs in JCL-B18), the verb listed in `engine-cli.spec.md`. Searched the specs for "sheet", "digest of what it printed": nothing. Findable
- G3 spec gap: bulk confirmation by digest and set, with exceptions and the exit-2 refusals. Owner: `judge-calibration.spec.md`, caller test from `caller-provenance.spec.md`. Searched the specs for "confirm", "bulk": only the single-label confirm in JCL-B18. Findable
- G4 spec update: label fields recording the preparer and the confirmation kind, and the per-gate count of non-person-prepared, bulk-confirmed scored labels shown by `evals score` and `evals bar`. Owner: `judge-calibration.spec.md` (JCL-B9 fields, JCL-B15 figures). Searched for "prepared_by", "confirmed": nothing. Findable
- G5 existing behaviour: `write_label` makes a case `reviewed` only when every criterion of the gate holds a person's label (check-verified ones included), and `usable` skips candidates; no spec states this. Owner: `judge-calibration.spec.md` (JCL-B9). Searched the code in `improve/calibration.py` lines 217-300 and the spec for "every criterion": the spec says only "state `candidate` or `reviewed`". Findable
- G6 spec update: a proposal and a bulk confirmation move no case to `tune` and are no second review (`review_agreement`, `second_review` read persons only). Owner: `judge-calibration.spec.md` (JCL-B11, JCL-B15). Searched "second_review": the field is named in JCL-B9 and the figure in JCL-B15 without the persons-only rule. Findable
- G7 spec update: when the evals skill may prepare proposals and that it never confirms them. Owner: the evals skill text, which `lifecycle-and-evals.spec.md` and `judge-calibration.spec.md` do not state. Searched specs for "evals skill": nothing about labels. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
