# v1 after g7 (note, not a request)

When `g7` has landed on trunk and is in the engine the run uses, continue `v1` as a new thread:

run temperspec <the v1 request file> --task-id v1b --continues temperspec/v1 --changed 2="the check now names the back target (plan or code step) in its result, g7" --changed 1="the check also states a finding marked cannot be met, g7"

(LABEL is a criterion number of the v1 request; a label naming no criterion is kept as data only.)

What changes in the v1 request file first (edit the copy, not the queue original):

- Opening paragraph and "Out of scope": drop "asks nothing of the engine" and "Any change to the engine". Say: it uses the two abilities of `g7` (a check chooses the back target; a check states a criterion cannot be met) and asks nothing more.
- Criterion 2 (routing): the blocking finding's target is named in the check's result and the gate declares both targets; proven for a plan-step finding and a code-step finding, the budget and repeated-block pause per target.
- Criterion 1 or a new clause: a finding marked `cannot be met` is stated by the check, so the pause `cannot_be_met` (IRV-B28) holds with no judge session; a fixture with no judge.
- Known to bear on it: add the new record that replaces the one-target record.
- Start note: change nothing in its label rules; the 50 labels stay unchanged.
