The branch of a workflow upgrade publishes only its own commits, on a base the remote already holds, and never commits that exist on this machine only (found at the landing review of `pa1`; issues: none filed)

Ready when `pa1` has landed (2026-12-24), small, one run, target 12 USD. ENGINE, `plugins/tempergraph`.

Start note (operator, 2026-12-24; written by an agent, no decision of the owner is quoted). `upgrade` makes its worktree from the checkout's `HEAD` (`package/upgrade.py`, about line 554), pushes that branch (about 620) and opens the pull request against the code host's default branch (about 621). When the checkout stands on another branch, commits nobody pushed are published, and the pull request shows everything between the default branch and `HEAD`. `pa1` fixed the same for the loop's proposals (`git.remote_branch_holding`, `publishable_base` in `improve/proposals.py`; LOP-B14): use that, do not write it twice. No stop is expected.

## Acceptance criteria

1. An upgrade branch is pushed only when the commit it starts from is at the remote, read from the remote itself; its pull request's base is the default branch when that holds the commit, else the branch the checkout stands on when its remote copy holds it; otherwise nothing is pushed, the upgrade stays on its local branch and the command says what to push first, with an exit code its specification states.
2. The rule and its closed reason words live in one place that both callers use; the specs of both name it.
3. A search of the engine for every push and every pull request it makes is in the report, each with where its commits come from.
4. Tests with a local bare origin, each failing at the base: default branch; a pushed work branch ahead of the default; an unpushed commit (the origin's refs are the same before and after); a detached HEAD; an unreachable remote. No test reaches a code host or starts a live model session.
5. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with the spec's own prefix.

The fails-on-the-base proof is made at the landing review.

Version and notes: one note of kind `fixed` in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json`, next free id at the run's base, for a user: an upgrade never publishes commits you have not pushed; `line` within 25 words and 200 characters.

Verify: the repository's declared commands for the engine (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.
