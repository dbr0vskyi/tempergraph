# Run order of the drafted requests (2026-11-28; trunk at `a1474dea`)

Recommended order, one line of reasoning each:

1. `i189a` — first: the suite does not fit the gate beside live runs, and every later run pays for it (5 pauses, 2 hand verifications measured). Test folder only.
2. `i-pause-facts` — small, engine only; `i197b` reads its blockers, and every later pause is cheaper to answer.
3. `i259` — removes 2 pauses and a wasted trip from every run that changes the engine and a package together, which most of these are.
4. `i256` — after `i259` (same package file; reads the names it adds to a finding).
5. `i197b` — after `i-pause-facts`; makes `retry` a way out of an environmental pause.
6. `i206b` — fixes a regression (a same-branch rerun reviews an empty change and passes).
7. `i204b` — engine only; removes the judge-gap pause that the briefs still let through.
8. `i196b` — first of the three filing requests: it changes what a create is.
9. `i-filing-baserate` — second: fewer findings reach the filing step.
10. `i-filing-cap` — last before the filing hold is lifted: the bound on whatever still files.

May run in parallel (no shared file): `i189a` with any one other; `i196b` with any one of 2 to 7; `i-filing-cap` or `i-filing-baserate` with one of `i259`, `i256`, `i197b`, `i206b`.

Must not run in parallel (shared files):

| Requests | Files |
|---|---|
| `i196b`, `i-filing-cap`, `i-filing-baserate` | `improve/filing.py`, `improve/child.py`, `loop-issues.spec.md` |
| `i-pause-facts`, `i204b`, `i-filing-baserate` | `improve/causes.py`, `friction-causes.spec.md` |
| `i-pause-facts`, `i197b`, `i204b`, `i206b` | `run/nodes.py` |
| `i-pause-facts`, `i197b`, `i259` | `check-contract-and-command-runs.spec.md` (at its budget) |
| `i197b`, `i259`, `i206b` | `run/checks.py`, `run/check_worker.py` |
| `i259`, `i256` | `workflow/temperspec/regeneration.py`, `author/verify.py`, `regeneration-failures.spec.md` |
| `i197b`, `i206b` | `workflow/temperspec/checks.py` |
| `i206b`, `i256` | `blueprint-and-scaffold.spec.md` |
| `i197b`, `i206b`, `i259`, `i256` | the package's `outcome.json` and `stamp.json` (revision renumbered at the merge) |
| `i-pause-facts`, `i204b`, `i-filing-cap` | `observe/detail.py` |

Need an issue filed first (line 1 says "to be filed"): `i-pause-facts`, `i-filing-cap`, `i-filing-baserate`. The others name an open issue: #189, #196, #197, #204, #206, #256, #259.

To settle before a start: `i-pause-facts` needs the two thread ids of the empty `pause` blocks; `i-filing-cap` the default (drafted as 3); `i196b` the token rule (drafted: one candidate binds, a listing issue never does).

Later slices named in the drafts and not drafted: `i189b` (a command ended at the limit; edits `run/checks.py`, `run/nodes.py`, `run/gate.py`), `i204c`, `i197c`, `i197d`, `i206c`.
