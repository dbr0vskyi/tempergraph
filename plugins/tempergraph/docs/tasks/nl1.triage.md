# Triage: nl1

## Task

`batch-queue/tasks/nl1-the-loop-has-no-default-limit-on-what-it-reviews-analyses-drafts-or-tries-and-every-limit-is-an-optional-setting.md`: the self-improvement loop loses every built-in money or count cap (each stays an optional setting), its spend is always shown, and the evidence thresholds stay (owner, 2026-12-28; issue #727). Engine, generic.

## Acceptance criteria

1. Each cap of the table above has no default: with nothing set, the loop reviews every session it plans, analyses, drafts and tries with no money or count bound, in every mode. Each stays a setting a person or a package may give (the scope and the way to give it as `loop_issue_cap` has), shown by `config show` with its layer, and a value that is given is honoured exactly as today.
2. Nothing is hidden by the change: the loop report and `loop_summary` show what the loop spent, per kind of work, with no cap and with one, and a run's exit line names the loop's spend when it is not zero. A cap that is set and reached still records what it held back, as today.
3. A parameter record says which kind it is (cap or threshold) and why, so that a new parameter cannot be added without that word; a test fails on a parameter with none, and on a cap with a default.
4. The thresholds and size bounds named above are unchanged: fixtures of the rules that read them give the same findings before and after.
5. The specs and the guide say it in one place: the loop has no limit unless you set one, how to set one, and what it costs on one machine (from the store's records, no figure pinned in a test).
6. Tests, generic and model-free, each failing at the base: a fixture run whose reviews would exceed today's run cap, reviewed whole with no cap set; the same with the cap set, held as today; a `stable` workflow drafting with no daily cap; an analysis and a trial with no cap; a new issue naming more than five related items, all of them, ordered as today; the parameter record test of criterion 3. No test starts a live model session or pins a fixed change note id.
7. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines. A decision record that states one of these defaults gets a new proposed record beside it; no accepted record is rewritten.

## Intent

- Goal: the improvement loop does its whole work by default (reviews, analyses, drafts, tries) and never stops at a number nobody chose; whoever wants a bound sets it, and everyone can see what the loop spent.
- In scope: removing the defaults of the nine caps in the task's table in every mode; keeping them settable and shown by `config show`; showing the loop's spend per kind of work in the report, `loop_summary` and the exit line; a cap/threshold kind on each parameter record with a test; specs, guide and one change note; the related-items list no longer cut at five.
- Out of scope: the thresholds and size bounds the task names (`review.max_input_tokens` too); what the loop files (same-root-cause reading, `dc2`); a package's own limits; the issue cap (`loop_issue_cap` already has no default).
- Assumptions:
  - A1: "per kind of work" means the loop's existing kinds of spend (review, analysis, proposal and judge, trial), as its records already name them. If wrong: LRF-B15 and the summary are specified over a different split.
  - A2: a cap given as zero still means zero as today (CAN-B28 refuses first). If wrong: a zero would have to read as "no cap" and that spec changes.
  - A3: the one-machine cost in the guide is a figure written by hand from the store's records at write time, not computed by the engine. If wrong: a verb or generated text is needed.
  - A4: a settings layer that held the old default as a value (a machine file) keeps it as a given value. If wrong: an upgrade step is needed.

## Existing documents

- `plugins/tempergraph/docs/specs/loop-own-proposals.spec.md`: LOP-B1 states the daily limit and its stable-mode default of 50 USD; LOP-B5 the trial fitting the day; LOP-AC2.
- `plugins/tempergraph/docs/specs/self-improvement.spec.md`: SIL-B19, SIL-B20 (daily cap on the judges).
- `plugins/tempergraph/docs/specs/session-review.spec.md`: SRV-B3, SRV-B16, SRV-B21, SRV-B33 (budget, signal sessions, cap lifting to one review).
- `plugins/tempergraph/docs/specs/cause-analysis.spec.md`: CAN-B26, CAN-B31, CAN-B28 (the analysis cap, default provenance `default_no_data`).
- `plugins/tempergraph/docs/specs/improvement-proposals.spec.md`: PRP-B7 (a cap stops a trial cleanly), PRP-B23.
- `plugins/tempergraph/docs/specs/cause-prebinding.spec.md`: the first five candidates of the new issue (line 83, with PBD-B13 order).
- `plugins/tempergraph/docs/specs/improvement-data.spec.md`: IMD-B23 parameters with provenance; says nothing of a kind.
- `plugins/tempergraph/docs/specs/loop-issue-cap.spec.md`: the model (ICAP-B1, B15, B18, B19: a setting with no default, shown in a word).
- `plugins/tempergraph/docs/specs/loop-report-fields.spec.md`: LRF-B15 what it cost.
- `plugins/tempergraph/docs/specs/run-settings-and-overrides.spec.md`: how a setting is given and shown.
- `plugins/tempergraph/docs/adr/the-loop-proposes-for-each-cause-it-finds-in-every-mode.adr.md`: states the 50 USD stable-mode default (line 77).
- `plugins/tempergraph/docs/adr/the-loop-tries-a-prompt-or-lessons-change-on-real-runs.adr.md`: A4 (line 153) rests on stable mode's default.
- `plugins/tempergraph/docs/guides/improving-workflows.guide.md`: names these caps.

## Architectural behaviours

- EWB-B2: meets. The change names no workflow and holds no identifier a package declares; fixtures are made by the tests.
- EWB-B4: meets. No setting name of a package is copied into engine source or tests.

## Uncertainties

- U1 terms: the kinds of work the spend is shown by, and whether the report already holds each kind's cost (LRF-B15). Shapes which behaviours of the report and summary are written. Route: code
- U2 existing behaviour: with no cap, how `config show` and the dry run word a missing cap for each parameter, and what a reader of `trial.cap_usd` or `analysis.cap_usd` (IMD-B23 provenance `default_no_data`) sees in the record. Shapes the provenance behaviours. Route: code
- U3 limits: SRV-B33 lifts the cap to one review and SRV-B3/B4 read within the cap; what each does with no cap (everything planned, signals unbounded by `max_sessions.signals`). Shapes the review behaviours. Route: docs
- U4 existing behaviour: how the guide's one-machine cost is produced from the store (A3). Detail of the guide text. Route: plan

## Gaps

- G1 spec update: the nine caps lose their default, in every mode. Stated with defaults in `loop-own-proposals.spec.md` (LOP-B1, LOP-B5, LOP-AC2), `self-improvement.spec.md` (SIL-B20), `session-review.spec.md` (SRV-B21, SRV-B33), `cause-analysis.spec.md` (CAN-B26), `improvement-proposals.spec.md` (PRP-B7) and `cause-prebinding.spec.md` (first five related items); owner `loop-own-proposals.spec.md`. Searched these specs for "default", "cap", "five": the defaults and the limit of five are stated. Findable
- G2 spec gap: a parameter record carries its kind (cap or threshold) and why, and a cap has no default; owner `improvement-data.spec.md` (IMD-B23). Searched `docs/specs/` for "kind", "threshold", "cap" with "parameter": IMD-B23 states provenance only. Findable
- G3 spec gap: the loop's spend per kind of work in the report, `loop_summary` and a run's exit line, with no cap and with one; owner `loop-report-fields.spec.md` (LRF-B15). Searched `docs/specs/` for "loop_summary", "spent", "exit line" with "loop": no per-kind spend behaviour. Findable
- G4 spec gap: a cap with no default is given by a person or a package and shown by `config show` with its layer and the word for none, as the issue cap is; owner `run-settings-and-overrides.spec.md`, modelled on ICAP-B1, B16, B18. Searched `docs/specs/` for the nine setting names: only IMD/LOP/CAN/SRV statements. Findable
- G5 decision needed: the accepted records `the-loop-proposes-for-each-cause-it-finds-in-every-mode.adr.md` (stable-mode default of 50 USD) and `the-loop-tries-a-prompt-or-lessons-change-on-real-runs.adr.md` (A4 relies on that default) state a default that criterion 1 removes, and criterion 7 asks for a new record beside them. Beside is only for a boundary the record did not address; a changed default is a replacement. Owner decision

## Owner decisions

- G5: Criterion 1 removes the stable-mode default of 50 USD that the two accepted records state. How is this recorded?
  - Options: a) follow the criterion and replace the record `the-loop-proposes-for-each-cause-it-finds-in-every-mode.adr.md` whole in the same run (restating what still holds; the older record gains only a pointer line) and give the other record's A4 the same pointer; b) keep the records and stop for a changed request
  - Default: b
  - If wrong: a is chosen wrongly, an accepted decision is replaced against the owner's will, cheap to revert; b is chosen wrongly, the run ends blocked and waits for a changed request

## Route

- Deliver: code
- Route: discovery
