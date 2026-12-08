# Review: j1b

## Findings

1. `plugins/tempergraph/engine/src/tempergraph/improve/label_proposals.py:66` blocking: the sheet's "judged criteria first" order is keyed on `cal.judged_blockers(g)` (line 49), which holds only judged criteria of severity `blocker`. A criterion the judge grades that is not a blocker (for example a major or minor one) is sorted with the check-verified criteria, by case then criterion id. So a check-verified criterion with a lower id can be listed before a judged criterion. This breaks acceptance criterion 2 ("the judged criteria ahead of the check-verified ones") and LPC-B5. The tests only use blocker criteria (`test_sheet_orders_judged_first_and_digest_follows_entries`), so none of them catches it.
2. `plugins/tempergraph/engine/src/tempergraph/improve/calibration.py:319` not blocking: `write_label` re-stamps the case-level `fixture_digest` on every person's label, and `evals confirm` now calls it in bulk. A proposal made against the current fixture can wait on a case whose earlier labels by a person were given on an older fixture. Confirming that proposal marks those earlier labels as current again without anyone re-reading them. The single-label verb already did this; bulk confirmation makes it easier to hit, and no spec line or test covers it.

## Earlier review

1. `plugins/tempergraph/engine/src/tempergraph/cli/improve.py:356` not blocking: the text sheet names the proposer by `proposer.get('agent') or proposer.get('kind')`; the caller block built by `provenance.classify` carries `kind`, `host` and the declared app, so the text line shows the kind only and never the host or app that LPC-B5 lists as the proposer (the `--json` sheet holds the whole block)
2. `plugins/tempergraph/engine/src/tempergraph/improve/label_proposals.py:66` not blocking: the judged-first ordering uses `judged_blockers`, so a criterion the judge grades that is not a blocker sorts with the check-verified ones; the criterion text ("judged criteria ahead of the check-verified ones") and LPC-B5 speak of every criterion the judge grades
3. `plugins/tempergraph/engine/src/tempergraph/improve/label_proposals.py:154` not blocking: `confirm` writes case by case, so a failure part-way leaves earlier cases written; the error names which cases were written, but the command is not all-or-nothing across cases
