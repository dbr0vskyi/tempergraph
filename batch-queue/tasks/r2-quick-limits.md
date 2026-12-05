The quick lane measures code lines and test lines apart, leaves bookkeeping lines out of its limits, and takes up to 5 criteria and 60 spec lines (issue: #83)

Ready. Third follow-up of the quick lane after `i83b.md` and `i83c.md`; it follows both and replaces neither. The area is the package `plugins/temperspec-tgraph` only.

Owner decision of 2026-12-01 (recorded on #83): the limits land now with the numbers below (5 criteria; 2 code files; 100 code lines; 400 test lines; bookkeeping lines reported and not counted; 2 spec files and 60 spec lines; 3 behaviour ids and 5 criterion ids). They are observed and tuned over time, so every quick run records the measures tuning needs (criterion 8).

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

Measured, trunk at `b02c34c8` (paths under `plugins/temperspec-tgraph` unless said; 44 finished threads of 2026-11-25 to 12-01, delivered change read with `git diff --numstat` from each run's base):

- Limits today: `workflow/temperspec/specfmt.py:48` (`QUICK_MAX`): 3 criteria, 2 code files, 200 lines, 2 spec files, 2 behaviour ids, 3 criterion ids, 30 spec lines. The code gate counts every changed line outside documents in the 200: code, tests and bookkeeping files (`workflow/temperspec/checks.py:1773-1778`).
- Test lines are 1.3 to 22.4 times the code lines in the 42 runs that changed code (median 3.5). At the median the 200-line total allows about 45 code lines.
- Thread `temperspec/i304` (2026-12-01), the second run to enter the lane and the first to leave it: 3 criteria, 2 code files with 87 changed lines, 2 test files with 137, 5 bookkeeping files with 26, 2 named spec files with 11. Total as the gate counts it: 250 against 200. Every other limit held. The run went back to triage at 2.36 USD and 9.6 minutes and then took the route `discovery`.
- Thread `temperspec/i288`: 174 test lines, 0 code files, 4 spec lines; it stayed in the lane (2.89 USD, 10.6 minutes) against a standard-lane median of 10.36 USD and 54 minutes.
- Both requests stated their size before the run and were low: 80 lines stated, 174 delivered; 60 stated, 224 delivered without bookkeeping.
- History against candidate limits (delivered size and criteria; decision records, added spec files and removed ids stay at 0): today 1 of 44; 5 criteria, 100 code lines, 400 test lines, 60 spec lines: 2 of 44 (`i285` joins); 6 criteria, 3 code files, 150 and 600 lines: 3; 8 criteria, 4 files, 200 and 800 lines: 4; 10 criteria, 5 files, 300 and 1,200 lines: 6. What keeps the other runs out is not size: the median request has 10 criteria, and 38 of 44 triage notes hold a gap row of kind `spec gap` or `decision needed`.
- Ready queue: 1 of 16 requests has under 8 criteria (`i83b`, 3). No limit set changes that; requests sliced to the lane do.
- What a quick run does not have: the discovery and plan judges, phases, and a full-suite run unless its note lists one. In the 44 runs the independent review, which the lane keeps, sent 13 of the 26 runs it read back to the code step, and none to the plan step. The code step sent a run back to plan or discovery 6 times and the outcome gate 7 times: in the quick lane those are runs that leave the lane.
- Two open findings of the merge review of `i83` let a run exempt its own files or hide lines from the measure (`checks.py:1759`, `:1771`); `i83c.md` criteria 6 and 7 close them, and its criteria 3 to 5 say when a quick run must carry the repository's full verification command.

## Acceptance criteria

1. A quick-lane change is measured on four separate counts of what the run changed: code files, changed lines in code files, changed lines in test files, and changed lines in spec files. A run whose change has at most 2 code files, 100 code lines, 400 test lines and 60 spec lines in at most 2 named spec files passes the lane's measure at the code gate, whatever the sum of those lines is.
2. Lines changed in files the repository declares as bookkeeping count against no limit of the lane. The code gate's finding and its evidence still state the number of bookkeeping lines measured.
3. The change of thread `temperspec/i304` at its code commit (2 code files and 87 lines, 2 test files and 137 lines, 5 bookkeeping files and 26 lines, 2 named spec files and 11 lines), rebuilt as a fixture, passes the lane's measure. The same fixture with 101 code lines fails naming the code-line count and its limit, and with 401 test lines fails naming the test-line count and its limit.
4. A triage note with 5 acceptance criteria may take the quick lane and one with 6 may not; a spec edit may add or reword at most 3 behaviour ids and 5 criterion ids. Decision records changed, spec files added or removed, ids removed and files removed stay at 0.
5. A failure of the lane's measure names each count that is over, with the number measured and the limit, and nothing about a count that is within its limit.
6. Triage and the code gate apply the same limits from one place: no document, prompt, rule file or criterion text of the package states a limit that differs from the one the code applies, and the existing test that reads those numbers against the code covers each new limit.
7. The quick lane's entry conditions that are not sizes are unchanged: delivery is code, no open question that blocks or shapes, gap rows only of the kinds and sort the lane takes today, a Change section, no second visit.
8. Every run that enters the quick lane leaves, in its records and readable by one command over finished runs: whether it left the lane and at which gate; each count measured (code files, code lines, test lines, spec lines, bookkeeping lines, criteria) beside its limit, and which count was over; and the number of findings of its independent review, blocking and not. Defects fixed at merge are not known to a run: the package's README says that the operator writes their number in the result comment of the issue for every quick run.
9. The specs that state the lane's limits state the new ones and stay within the spec budget; no criterion id is added or removed; each new test carries the id of the spec criterion it proves. The package's version follows the repository's version rules with one change note (`CONTRIBUTING.md`, Versions).

Generated files: stamps, `authoring.json`, the installed copy of the rules and the outcome revision are renewed by the regeneration step; the version number and the change note's id are assigned at merge. No criterion depends on a step running a command outside `tempergraph.commands.json`.

## Proposed design (not binding)

Checked: `docs/specs/triage.spec.md` (`ts-tri-route`), `docs/specs/code.spec.md` (`ts-code-lane`), `docs/specs/regeneration.spec.md` (RGN-B17, RGN-B18: RGN-B18 says a bookkeeping file's lines count toward the lane's lines and is reworded by criterion 2), `docs/specs/independent-review.spec.md` (IRV-B2, IRV-B27, unchanged). No decision record states the limits. Discovery may choose otherwise and says why.

- `QUICK_MAX` loses `lines` and gains `code_lines` 100 and `test_lines` 400; `criteria` 5, `spec_lines` 60, `behaviours` 3, `criterion_ids` 5.
- `checks._lane` classes each changed path with the one function `i83c` adds (document, test, bookkeeping, code) and sums `git diff --numstat` per class over every changed file.
- Criterion 8: facts of the code check (the counts, the limits, the count that was over) and of the triage check (criteria), beside the review's finding counts the run already records; `tempergraph facts` prints them.
- The numbers are written in `README.md` (table "Three lanes"), `rules/task-notes.rule.md`, `prompts/triage.md`, `prompts/code.md`, `outcome.json` and the two spec lines.
- Fixtures in `tests/test_quick_lane_measure.py`; the note-side limits in `tests/test_quick_lane_triage.py`.

## Out of scope

- What happens to a run that still outgrows the lane: request `r5-quick-escalation.md`.
- When the full suite is required, the one counting function, lists read at the run's base, the measure over all files: `i83c.md`. A Verify command that cannot start: `i83b.md`.
- A setting or repository file that holds the limits or forces the lane (#318).
- Any engine file; the review's brief and reader model; the arm limits of `routing/code_mode.json`.

## Later slices

- The limits read from a repository file, as the arm limits are.
- Limits tuned again once 10 quick runs are recorded, on the measures of criterion 8.
- A cap on test lines or bookkeeping lines other than the ones above (one run changed 358 bookkeeping lines): only if the measures show a need.

Likely files: `workflow/temperspec/specfmt.py`, `workflow/temperspec/checks.py`, `outcome.json`, `README.md`, `rules/task-notes.rule.md`, `prompts/triage.md`, `prompts/code.md`, `docs/specs/triage.spec.md`, `docs/specs/code.spec.md`, `docs/specs/regeneration.spec.md`, `tests/test_quick_lane_measure.py`, `tests/test_quick_lane_triage.py`, the plugin manifest and one change note.

Order: after `i83b.md` and `i83c.md` have merged (same functions of `specfmt.py` and `checks.py`, the same four documents; `i83c` supplies the guards this request leans on). Not beside `r5-quick-escalation.md`, `r3-suite-reuse.md`, `i203b`, `i197b`, `i206b`, `i256` (`checks.py`, `outcome.json`). Independent of the live run on #189 (`i189b`, engine only). Expected lane: standard (3 code files, 4 documents, 3 specs).

Measure after, from the records of criterion 8: share of quick runs that leave the lane, by the count that was over (#83, T1); review findings per quick run; defects fixed at merge per quick run; USD and minutes per quick run against the standard median. The limits are tuned on these figures once 10 quick runs are recorded.
