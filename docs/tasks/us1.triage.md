# Triage: us1

## Task

`batch-queue/tasks/us1-an-outside-sources-usual-time-grows-after-a-cut-and-a-source-the-checks-limit-cannot-hold-is-named-before-any-spend.md` (issue #787): an outside source's usual time never grows after a call cut at its bound, a source whose bound the check's limit can never hold is silently left `not asked`, and a source with a usual time under one second is told `0`.

## Acceptance criteria

1. A call of a source ended at its bound counts toward that source's usual time for the same command, so that a later call of the same source and command is given more than the cut call was, never more than the declared bound. How much more, and how the cut call's seconds enter the usual time, is stated in the spec of OSS-B1.
2. When no usual time of a source is known and the check's limit cannot hold the seconds the source would be given, the check preview says so before any spend: it names the source and the command, says that the call will be left `not asked` under this limit, and names the limit that would let it be asked. The call's record carries the same reason it carries today.
3. A source that starts is never told it has fewer than one whole second, and never told more seconds than it is given.
4. Tests, model-free, with a stand-in source, each failing at the base: a call cut at its bound followed by a call of the same source and command that is given more; a source with a declared bound above the check's limit and no usual time, named by the preview; a usual time under one second.
5. No number appears in code without a spec behaviour that names it; every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within the spec rule's size limit.

## Intent

- Goal: an outside source that was once cut learns to wait longer, a source that a check's limit can never hold is named before any spend and not silently skipped, and a started source gets an honest whole-second budget.
- In scope: the usual-time rule (OSS-B1) counting cut calls; the check preview naming a source that cannot be asked under the limit; the seconds told to a source; a changelog note; engine fixtures that name no workflow.
- Out of scope: the CI source program in `.github/`, the declared `bound_s` value, the default check limit, the command turn's order, how a failing answer is compared with the base; editing `run/runner.py`, `run/nodes.py`, `cli/main.py`, `improve/*.py`.
- Assumptions:
  - A1: the preview's statement is a line or finding of the preview's output and not a change to the gate's own check. If wrong: the spec that owns it moves from `check-contract-and-command-runs.spec.md` (CHK-B17) and the code touched changes.
  - A2: a cut call is recognised from its stored row (the row carries `bound_s`, `used_s`, `outside_result` `unavailable`, OSS-B3). If wrong: the usual-time reader needs another source of cut calls.

## Existing documents

- `plugins/tempergraph/docs/specs/outside-source-seconds.spec.md`: owns OSS-B1 (usual time read only from answered rows, 1.25 times the longest `seconds`), OCR-B7 (bound is the smaller of `bound_s` and usual time), OSS-B2 (no room), OSS-B3 (cut call records `bound_s`, `usual_s`, `used_s`), OSS-B4; says nothing of a cut call entering the usual time or of a preview line.
- `plugins/tempergraph/docs/specs/outside-command-results.spec.md`: OCR-B-line 85 says the source gets the bound rounded down to whole seconds in `TEMPERGRAPH_OUTSIDE_SECONDS`; with a bound under 1 s this tells `0` (criterion 3).
- `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`: CHK-B17 owns the check preview; it prints the check's findings and states nothing about a source that cannot be asked.
- `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md`: architectural (EWB), the engine holds no workflow identifier.
- Code read: `run/outside.py` (`ask`, the bound, `str(int(bound))`), `run/recorded.py` (`usual_time`, only answered rows), `run/checks.py` (line 186 calls `usual_time`).

## Architectural behaviours

- EWB-B2: meets. Every criterion is stated for any workflow and the fixtures name none.

## Uncertainties

- U1 limits: how does a cut call's seconds enter the usual time (criterion 1: which seconds, which factor, when several calls were cut, and how a cut call mixes with answered ones)? Shapes OSS-B1's rule and its scenarios. Route: owner
- U2 limits: criterion 3 says never fewer than one whole second and never more than given; a bound under one second cannot satisfy both unless the seconds given are themselves at least one whole second. Shapes OCR-B7 and the rounding in the environment value. Route: owner
- U3 failures: where and in what words does the preview say a source will be left `not asked`, and how is "the limit that would let it be asked" computed (bound plus the command's need)? Shapes a new preview behaviour. Route: code
- U4 existing behaviour: does the preview run the source call at all, so that a reason is known before spend, or must it compute the room itself? Shapes where the rule is written. Route: code

## Gaps

- G1 spec update: a cut call counts toward the usual time. Owner capability `plugins/tempergraph/docs/specs/outside-source-seconds.spec.md` (OSS-B1 reads answered rows only). Searched `docs/specs/` for "cut", "usual time": only OSS-B1 to OSS-B3. Findable
- G2 spec gap: the check preview names a source that the limit can never hold, with the limit that would let it be asked. Owner capability `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md` (CHK-B17) with the room rule in `outside-source-seconds.spec.md` (OSS-B2). Searched `docs/specs/` for "preview" with "not asked" and "no room": nothing states it. Findable
- G3 spec update: the seconds a started source is told, at least one whole second and never above what it is given. Owner `plugins/tempergraph/docs/specs/outside-command-results.spec.md` (rounded down, `TEMPERGRAPH_OUTSIDE_SECONDS`) with OCR-B7. Searched `docs/specs/` for "OUTSIDE_SECONDS" and "whole second": only the round-down rule. Findable
- G4 decision needed: the cut call's seconds in the usual time (U1). Owner decision
- G5 decision needed: the bound under one second (U2). Owner decision

## Owner decisions

- G4: How do a cut call's seconds enter a source's usual time?
  - Options: a) a cut call counts as a reported time equal to the seconds it was given, so usual time is 1.25 times the longest of answered and cut seconds, capped at the declared bound; b) a cut call counts its used seconds plus the same 25 percent as 1.25 times its bound, with no other change; c) a cut call doubles the usual time it was given
  - Default: a
  - If wrong: a source learns its time more slowly or quickly than wanted; the rule and its tests are rewritten
- U1: same question as G4 (merged; answered by G4).
  - Options: a) as G4 a); b) as G4 b)
  - Default: a
  - If wrong: as G4
- G5: What does a source get when its bound is under one second?
  - Options: a) the seconds given are rounded up to whole seconds, at least 1, and the source is told the same number; b) the seconds given stay fractional and the source is told 1 as a floor, which is above what it was given
  - Default: a
  - If wrong: a source is given up to one second more than its bound, or is told more than it is given
- U2: same question as G5 (merged; answered by G5).
  - Options: a) as G5 a); b) as G5 b)
  - Default: a
  - If wrong: as G5

## Route

- Deliver: code
- Route: discovery
