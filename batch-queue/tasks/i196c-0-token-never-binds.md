The loop never comments on a person's issue because of a word match alone: a token match lists the issue as possibly related and binds nothing (issue: #196, quick slice of `i196c`)

Ready once `f4a-dry-run-record` has merged (shared file `improve/filing.py`). Engine only (`plugins/tempergraph`); the engine names no workflow. Criterion 3 of `i196c.md`, taken ahead because loop reports are on by default (owner decision of 2026-12-02); the rest of `i196c.md` stays queued and is rebased on this.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

## Measured

On the trunk at `d65ac429` (2026-12-02): `improve/prebinding.py:101-103` returns the token candidates when no line candidate exists; `improve/filing.py:981-1000` binds when exactly one candidate exists under either rule and then sends a "seen again" comment to that person's issue (PBD-B4); a dry run writes `would_bind` with rule `token` (`filing.py:836-850`, PBD-B9). Over 56 catalog codes and 228 open issues, 7 codes have exactly one candidate and 6 are false; of 9 `would_bind` records on one machine, 3 are false (research note of the set, F14, F15).

## Acceptance criteria

1. A group whose only candidate is an issue matched by token is not pre-bound: the loop's own issue is created (or shown as a would-be new issue in a dry run) and lists that issue under `## Possibly related`, by number. No comment is written on an issue the loop did not open because of a token match.
2. A candidate by line binds as today (PBD-B3, PBD-B4); `would_bind` and `prebound` records carry only the rule `line`; a binding learned from a duplicate close (BND) is unchanged.
3. `cause-prebinding.spec.md` states the change in PBD-B4, PBD-B7 and PBD-B9; tests in `tests/test_cause_prebinding.py` carry the criterion ids and change only where a criterion above changes the fact they assert; the engine suite, `ruff check src tests` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_cause_prebinding.py tests/test_filing.py tests/test_cause_bindings.py tests/test_loop_issue_cap_dry_run.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `cause-prebinding.spec.md` (PBD-B2 to PBD-B9), `cause-bindings.spec.md` (BND-B12, BND-B14, BND-B15); decision records `a-duplicate-close-binds-a-cause-to-the-issue-its-comment-names` (not touched), `the-engine-names-no-workflow` (accepted). Discovery may choose otherwise and says why.

- Two places in `improve/filing.py` (`_dry_group`, `_file`): a token candidate goes to the related list instead of the bind.
- No accepted decision record is moved by this. An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

Everything else of `i196c.md`: bind and unbind lines by standing, the shut rule, the comment reads, the outbox re-check, the summary counts, the replay test.

Likely files: `improve/filing.py`, `docs/specs/cause-prebinding.spec.md`, `tests/test_cause_prebinding.py`, the version files and one change note.

Must not run beside: any request that edits `improve/filing.py` or `improve/prebinding.py` (`f4a`, `i196c`, `f1a`, `f8`, `f-rule`, `f-body`, `f2a`, `f5`, `i210`, `i-filing-baserate`, `i-filing-cap`). May run beside a package-only run (`i134`, `i307b`), `d1`, `s1-overview-index` and `f-lens-end-commit`. Expected lane: quick (3 criteria, 1 code file).

Order: after `f4a-dry-run-record`; before `f1a-safe-form-and-modes`.
