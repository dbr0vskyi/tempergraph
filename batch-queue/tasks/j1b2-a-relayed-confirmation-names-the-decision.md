A prepared label is confirmed as a person's only when the person's own words in the session ask for that confirmation; a turn of the person about anything else does not let an agent confirm labels in their name (issue: #447; continues thread `temperspec/j1b`)

Ready (2026-12-08), small. ENGINE (generic), `plugins/tempergraph`.

This request CONTINUES the thread `temperspec/j1b` (owner decisions D42 and D43 in `batch-queue/HANDOVER.md`): the run starts from this adjusted request on top of the branch `tg/temperspec/j1b`, head e3bb8801e. The earlier thread ended with its task as written (24.0 USD) and is not landed. The adjustment was made outside the run by the operator, an agent acting under the owner's mandate (the owner may overrule), because the landing review found that the confirmation it built can be recorded as a person's when an agent runs it. Nothing of `j1b` is removed; one rule is made stricter. The earlier thread's cost counts toward this task.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies. Known to bear on it: owner decision D39 (an agent prepares labels, a person confirms them) and the records on who decides when a decision is relayed (`plugins/tempergraph/docs/adr/`, the relay levels `direct`, `turn_named`, `turn_only`).

## Measured

- Landing review of `j1b`, finding 1, blocking: `evals confirm` calls `decide(caller, relayed=..., words=("evals","confirm"))` in `cli/improve.py` and accepts the relay level `turn_only`. With `since=None`, any person turn in the host session's journal makes the call a person's; the turn need not name the decision.
- Reproduced in a throwaway state root: with a journal holding one person turn about something else, `evals confirm <wf> <gate> --digest <d> --relayed`, run from a non-interactive agent shell under `yes |`, exited 0 and wrote 6 labels with `by_person: true`. Without a person turn nothing was written (exit 2) for every other combination of flags tried.
- No prompt, typed phrase or terminal check exists; the digest is the only gate, and an agent can print it with `evals sheet`.
- The engine's widening rule already requires `turn_named`. The stored label's `caller` is the block before the decision, so the record does not show which relay level let it through.
- The stale-before-answered finding of the earlier review is fixed and tested; criteria 1, 2, 3 and 5 of `j1b` are built and proven.

## Acceptance criteria

1. Everything `j1b` required still holds and its tests pass unchanged.
2. A confirmation relayed by an agent writes labels as a person's only when the person's own turn in the session names that confirmation (the relay level `turn_named` or `direct`); with only some other person turn (`turn_only`) it writes nothing, exits 2 and says why. Proven with an engine fixture of a host-session journal for each of the three levels, the agent's call run as a subprocess.
3. Each confirmed label records which level let the decision through, so a later reader can tell a direct confirmation from a relayed one.
4. The spec states the rule (the behaviour on confirmation in the label-proposals spec), and the evals skill tells a person how to confirm from their own terminal and what to say to an agent if they want it relayed.

Generated files: stamps, `authoring.json` and the outcome revision are renewed by the operator at merge; the engine is 0.12.0 and unreleased, so the change adds one note to `0.12.0.json` at merge. No criterion depends on a step running the verification verb or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_label_proposals.py tests/test_calibration.py -n 0` with each test file the run creates, and `ruff check src tests` and `mypy`.

## Proposed design (not binding)

Pass the widening rule's required level to `decide` for `evals confirm`; store the decided block (with its `relay`) on each label; add the three journal fixtures beside the existing caller-provenance tests.

## Out of scope

The non-blocking findings of the review (unchecked `--digest` in a path, case-by-case writing when a later case changes, `labels_read` on a stale gate, unpruned sheet records, bare `--except`): one follow-up issue. The relay rule of any other verb.

Likely files: `cli/improve.py`, `improve/label_proposals.py`, the provenance module that holds `decide`, the label-proposals spec, `plugins/tempergraph/skills/evals/SKILL.md`, `tests/test_label_proposals.py`, a new test file for the relay levels.
