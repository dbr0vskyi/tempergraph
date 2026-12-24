# Hand-off: pa1

## Problem

The loop proposes a change only for a workflow in `stable` mode at `propose` or `trial`, and a workflow that declares no level is at `file`, so running a workflow does not lead to a proposed change. The owner decided that the loop proposes in every mode, by default, under a daily limit that holds in every mode.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/loop-own-proposals.spec.md` (PRP-B23, LOP-B2, LOP-B3, LOP-B4); `plugins/tempergraph/docs/specs/improvement-proposals.spec.md` (PRP-B23 moved out)
- G2: `plugins/tempergraph/docs/specs/loop-own-proposals.spec.md` (LOP-B1, LOP-B5); `plugins/tempergraph/docs/specs/self-improvement.spec.md` (SIL-B20)
- G3: `plugins/tempergraph/docs/specs/improvement-proposals.spec.md` (PRP-B32, PRP-B11, PRP-AC17)
- G4: `plugins/tempergraph/docs/specs/loop-own-proposals.spec.md` (LOP-B7, LOP-B8)
- G5: `plugins/tempergraph/docs/specs/loop-own-proposals.spec.md` (LOP-B9, LOP-B10)
- G6: `plugins/tempergraph/docs/specs/loop-own-proposals.spec.md` (LOP-B6); `plugins/tempergraph/docs/specs/improvement-data.spec.md` (IMD-B33)
- G7: `plugins/tempergraph/docs/specs/improvement-data.spec.md` (IMD-B22, which owns the loop report's funnel)
- G8: no rule to extract. Each effect of the mode on the loop is already stated (the judges' limit in SIL-B20, the review depth in SRV-B13, the artifact review in ALN-B1), and the one on proposals is restated in PRP-B23 and LOP-B1. No skill sentence says a `dev` workflow proposes nothing; the guide sentence is under Reach
- G9: `plugins/tempergraph/docs/adr/the-loop-proposes-for-each-cause-it-finds-in-every-mode.adr.md`, which replaces the earlier record whole because that one is accepted

## Uncertainties closed

- U1: Answered: the limit is the run setting `daily_cap_usd` (the workflow, a settings file or `--daily-cap`; default 50 USD), which `stable` mode already uses, now read for proposals in every mode. The default stays because it is already in force (`plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py`, lines 47-53 and 90-96; SIL-B20; LOP-B1)
- U2: Answered: the code writes `dry_run`, `no_package`, `daily_cap`, `one_per_day`, `no_cluster`, `refused` and, on an exception, `error` (`plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py`, lines 134-180; `plugins/tempergraph/engine/src/tempergraph/improve/child.py`, lines 812-824). `level` and `live_proposal` are new, and the skip at `record` or `file`, silent today (`autonomy.py` lines 134-135), is recorded (LOP-B6)
- U3: Answered: `report --loop`, which takes a window and already counts proposals made by the loop (`plugins/tempergraph/engine/src/tempergraph/improve/loop_report.py`, lines 146 and 212-216); the counts per reason are IMD-B33
- U4: Answered: `attention` is the one list of what waits on a person (CLI-B6) and holds no proposal today (`plugins/tempergraph/engine/src/tempergraph/observe/attention.py`); `improve backlog` lists clusters, not proposals (`plugins/tempergraph/engine/src/tempergraph/cli/improve.py`, lines 712-737). LOP-B10 adds the waiting proposals beside the items
- U5: Answered: a declared level stays, and the default applies only where none is declared; `loop_autonomy` and `TEMPERGRAPH_AUTONOMY` only lower (`plugins/tempergraph/engine/src/tempergraph/improve/proposals.py`, lines 79-113; PRP-B31, PRP-B32). A machine at `file` stays there, and `loop_autonomy` set to `file` in a settings file gives filing without proposals
- U6: Answered: nothing marks it. A proposal with no trial has no trial id and its pull request says `Not trialled` (`plugins/tempergraph/engine/src/tempergraph/improve/proposals.py`, lines 1045-1083); `plugins/tempergraph/engine/tests/test_proposals.py` (lines 381-402) asserts those words and plants no canary. That the text holds no run text is SEC-B9. The mark and the wording are LOP-B7 and LOP-B8

## Changed documents

- `plugins/tempergraph/docs/adr/the-loop-proposes-for-each-cause-it-finds-in-every-mode.adr.md`: new
- `plugins/tempergraph/docs/adr/improvement-closes-through-measured-proposals.adr.md`: the pointer line only
- `plugins/tempergraph/docs/specs/loop-own-proposals.spec.md`: new
- `plugins/tempergraph/docs/specs/README.md`: the new spec's line
- `plugins/tempergraph/docs/specs/improvement-proposals.spec.md`: PRP-B23 moved out; PRP-B11, PRP-B32, PRP-AC17, Does not own, open questions, the record's name
- `plugins/tempergraph/docs/specs/self-improvement.spec.md`: SIL-B20, Does not own
- `plugins/tempergraph/docs/specs/improvement-data.spec.md`: IMD-B22, IMD-B33, IMD-AC11, Depends on
- `plugins/tempergraph/docs/specs/run-settings-and-overrides.spec.md`: RST-B20, Depends on, a shorter Purpose
- `plugins/tempergraph/docs/specs/review-repeats.spec.md`: SRV-B28 and Depends on point to the spec that now holds PRP-B23

## Decisions

- The mode does not decide whether the loop proposes, and a workflow that declares no level is at `propose` (criteria 1 and 2)
- The limit is `daily_cap_usd` in every mode. It counts what SIL-B20 counts, the judges' rows included, and in `dev` stops proposals and trials only (triage A2, A4)
- The earlier record is accepted, so it is replaced whole. Triage A5 does not hold: a record's status text is not read
- The rules of the loop's own proposals have their own spec, because `improvement-proposals.spec.md` had no room; PRP-B23 keeps its id
- Waiting proposals are listed by `attention` beside its items, so CLI-B6 stays true and no command walks a proposal as a pause
- RST-B20 said `dev` mode has no limit. Changing that sentence needed a `Depends on` row for each spec it links, so the Purpose of that spec lost its hand-written list of users and a repeated list of scopes to stay within 30,720 bytes; no behaviour changes by that

## Architectural behaviours

- EWB-B2: met. No touched spec or record names a workflow package or an identifier that a package declares, and the criteria ask for engine fixtures
- EWB-B6: met. Proposing in every mode is stated as a capability of the loop, with no workflow

## Inferred behaviours

- LOP-B1: the judges' spend counts toward the day in `dev` too: read in `plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py` (lines 75-87), as SIL-B20 counts it
- LOP-B2: a proposal that a person started does not use the loop's one of the day: read in `plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py` (lines 99-102)
- LOP-B6: the reason `error`, and no record from a loop child that only reads pull requests: read in `plugins/tempergraph/engine/src/tempergraph/improve/child.py` (lines 621-626 and 812-824)
- LOP-B9: a workflow with no repository to open a pull request in fails nothing: read in `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py` (lines 1086-1120)

## Open questions

- Is `propose` the default the owner wants on a machine that was never configured? Options: `propose`; `file`. Until answered: `propose`, as the start note reads the owner's words; the owner may correct it at the landing
- Should the loop's own proposals skip a cluster whose issues the owner closed as not planned? With `propose` as the default this reaches every machine. Options: skip it; propose as now. Until answered: propose as now (LOP open question)

## Left to the plan

- The trial room (U7): LOP-B5 bounds it, and `autonomy.py` (lines 171-173) gives a `dev` trial the trial cap alone today. The day's room is read in every mode for proposals and trials only; the judges' skip and the review room stay `stable` mode's
- U8 is settled: the new spec made the room
- The change note `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json`: the change of default, and `loop_autonomy` set to `file` as the one setting that restores filing without proposals
- A row for the new record in `plugins/tempergraph/docs/adr/README.md`
- Which `step` values are the proposal step's for IMD-B33 (`propose` and `trial`, not `judges`, `trial_comment` or the reads)
- A level that a package misspells falls back to the default with no word (`proposals.py` lines 79-95), so it now proposes
- The default is written twice (`proposals.py` line 83 and `autonomy.py` line 128)
- Two loop children can each pass the one-a-day check before either saves (`autonomy.py` lines 99-102 and 156-159)
- An error after the proposer session leaves `author` `proposer`, outside the day's spend and the one a day (`autonomy.py` lines 156-159)
- The proposer's recorded spend is the proposer step's reported cost alone (`proposals.py` lines 894 and 965), and the limit counts it
- `loop_opened` is written with `error` when nothing opened (`autonomy.py` lines 165-170)
- No verb dismisses a waiting proposal, which stays live and blocks its cluster
- "days capped" counts every `daily_cap` skip, judges' and proposals' (`loop_report.py` lines 168-169)
- Whether the `run` and `operate` skills show the `proposals` of `attention`
- The param `stable.daily_cap_usd` and the comments that call the limit `stable` mode's (`settings.py` lines 233-237, `contracts.py` line 599, the docstrings of `autonomy.py`)
- A proposer session is not capped by what the day leaves: the limit is checked before it starts and counts its spend after
- A ticket written before the change holds no `daily_cap_usd` in `dev`; the default applies

## Reach

- `plugins/tempergraph/engine/src/tempergraph/contracts.py` (line 599): the comment on the limit says `dev` mode has none
- `plugins/tempergraph/engine/src/tempergraph/improve/child.py` (lines 175-231, 621-632, 812-825): writes the ticket's level and limit, returns early for a watch-only ticket, skips judges at the cap and calls the proposal step
- `plugins/tempergraph/engine/src/tempergraph/improve/loop_report.py` (lines 111-170, 208-222): the funnel line and the loop's skips
- `plugins/tempergraph/engine/src/tempergraph/improve/review.py` (lines 390-434): the day's room bounds session reviews in `stable` mode only
- `plugins/tempergraph/engine/src/tempergraph/improve/trials.py` (lines 253-257, 324-406): the trial caps and refusals the loop's trial meets
- `plugins/tempergraph/engine/src/tempergraph/cli/improve.py` (lines 712-737, 794-811): `backlog` shows the level in force; `open` and `show`
- `plugins/tempergraph/engine/tests/test_autonomy.py` (lines 40-42, 237-245): asserts that `dev` has no limit and proposes nothing
- `plugins/tempergraph/engine/tests/test_proposals.py` (lines 381-402): asserts the words `Not trialled`
- `plugins/tempergraph/docs/guides/improving-workflows.guide.md` (lines 13-24): says `dev` has no daily limit and describes the levels

## Reading list

- `plugins/tempergraph/docs/specs/loop-own-proposals.spec.md` (LOP-B1 to LOP-B10, PRP-B23): the behaviours the plan implements
- `plugins/tempergraph/docs/specs/improvement-proposals.spec.md` (PRP-B8, PRP-B11, PRP-B31, PRP-B32): the levels and the draft pull request
- `plugins/tempergraph/docs/specs/improvement-data.spec.md` (IMD-B22, IMD-B33): the report's funnel and reason counts
- `plugins/tempergraph/docs/specs/self-improvement.spec.md` (SIL-B20): how the day's spend is counted
- `plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py` (lines 24-195): the proposal step, the limit, the room and the reasons
- `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py` (lines 36-113, 819-1120): levels, `propose`, the pull request text and `open_pr`
- `plugins/tempergraph/engine/src/tempergraph/improve/child.py` (lines 143-231, 571-660, 812-825): the ticket and the loop child's steps
- `plugins/tempergraph/engine/src/tempergraph/improve/loop_report.py` (lines 111-170, 208-222): where the reason counts go
- `plugins/tempergraph/engine/src/tempergraph/observe/attention.py` (lines 156-205, 223-260): where the `proposals` list goes and how text lines are printed
- `plugins/tempergraph/engine/tests/test_autonomy.py` (lines 30-50, 230-306): the tests to change and their fixtures
- `plugins/tempergraph/engine/tests/test_proposals.py` (lines 370-410): the pull request text tests
- `plugins/tempergraph/docs/guides/improving-workflows.guide.md` (lines 13-24): the sentences the code step restates
