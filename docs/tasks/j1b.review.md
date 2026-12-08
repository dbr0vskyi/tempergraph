# Review: j1b

## Findings

1. `plugins/tempergraph/engine/src/tempergraph/cli/improve.py:356` not blocking: the text sheet names the proposer by `proposer.get('agent') or proposer.get('kind')`; the caller block built by `provenance.classify` carries `kind`, `host` and the declared app, so the text line shows the kind only and never the host or app that LPC-B5 lists as the proposer (the `--json` sheet holds the whole block)
2. `plugins/tempergraph/engine/src/tempergraph/improve/label_proposals.py:66` not blocking: the judged-first ordering uses `judged_blockers`, so a criterion the judge grades that is not a blocker sorts with the check-verified ones; the criterion text ("judged criteria ahead of the check-verified ones") and LPC-B5 speak of every criterion the judge grades
3. `plugins/tempergraph/engine/src/tempergraph/improve/label_proposals.py:154` not blocking: `confirm` writes case by case, so a failure part-way leaves earlier cases written; the error names which cases were written, but the command is not all-or-nothing across cases
