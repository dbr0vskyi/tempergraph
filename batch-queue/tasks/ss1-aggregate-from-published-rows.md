Anyone can regenerate, from the published rows of the stats branch alone, one aggregate data file of run statistics, the same bytes on a second run (issue: #459; related #460, #461, #462)

Ready (2026-12-05). Slot 1, after `h2a2` and `h1`, ahead of `q5`. Scripts, a data file and a short document; no change to the engine and no change to a workflow package. Site and script work: it may run beside an engine-only request. Owner decisions of 2026-12-05 (D44, `HANDOVER.md`): a version with fewer than 10 runs shows counts only; a script first, an engine verb later (`ss4`); thread ids are public; a figure that is not improving is shown as prominently as the others.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

## The need

The project wants to show, with numbers anyone can check, how much babysitting its own runs need and whether that falls. The numbers exist only as a prototype built from the published rows plus a hand-kept ledger and the local clone, so nobody else can regenerate them. This request makes the numbers that the published rows alone can give reproducible. The page that shows them is `ss2`; the friction and version views are `ss3`; an engine verb that replaces the script is `ss4`.

Pipeline (owner, 2026-12-05: "we will need to update stats branch before updating site"): the operator publishes the rows to the stats branch (`publish-stats.sh`, an after-landing step that stays the operator's); then the aggregate is regenerated from those rows and committed with the landing; the stage merge to `main` is what deploys the site. The site build never reads the stats branch, a run store or the network; it reads the committed file only.

## Measured

On 2026-12-05, stats branch `dbr0vskyi/stats` at `29c99b76`, `accumulated/runs.jsonl`:

- 266 rows, one per finished run segment; 76 threads (key machine + thread_id); 1 machine (`pi5-a`); 1 workflow; schema version 1 on all 266 rows; period 2026-11-25 to 2026-12-05.
- 12 engine versions and 8 workflow versions occur. 169 rows carry `answered` (the answer that started the segment); in each, `caller_kind` is `agent`; `person_wait_s` is null on all 266 rows.
- `touches_*` counters are cumulative over a thread (the largest value of a thread is its count, not the sum). `budgets[]` hold only counters alive at the segment's end.
- The prototype (built 2026-12-04 over 65 threads) counts a thread once, under the versions of its first segment; 8 of its threads changed version between segments. Its headline numbers: 47 of 65 threads finished without operator stop; 15 with no recorded touch; 2.2 answered pauses per run (first 20 runs 2.2, last 20 runs 2.8). A later landing (`m5`, #395) counts the rate of a cause per segment on the segment's own versions.
- The published row schema is allow-listed by the publisher (types: enum, id, int, number, bool, time, version); every string matches `^[A-Za-z0-9_.:+<>= /-]*$`, none is over 80 characters.

## Acceptance criteria

1. A reader runs one command on the rows of the stats branch (a rows file or a checkout) and gets one data file; a second run on the same rows writes the same bytes. The command reads no field outside the published ones, no run store and no network, and the file holds no clock time (the period and the point it was built from come from the rows). A test with the network and the run-store location made unreachable shows each.
2. The file holds, for the whole set, for each engine version, for each workflow version, and for the windows "all runs" and "last 20 runs": the number of machines, threads and run segments and the period; threads finished without operator stop; threads with no operator answer; answers per run, in total and by cause, decision and unit; friction per step and kind, with the number of runs that reached the step; cost and time per run. Each figure carries its count and its denominator. A fixture with rows of two machines, one task id on both (two threads, not one), a segment published twice (counted once), and a thread that changed version between segments gives expected numbers for every figure.
3. A row with a schema version the command does not know, or without a field it needs, is reported by its key (machine, thread id, segment) and the field, the command exits non-zero, and no file is written: nothing is guessed or filled in. A row with a field outside the published ones is read without it, and a sentinel value in that field never appears in the file.
4. Privacy self-check: every string in the file is an id or an enum seen in the rows or a fixed word of the format; no path, no user name, no free text; a test walks the whole file and refuses anything else. The file names its format and the rule set it was counted with.
5. The counting rules are written down in a document beside the command, and the file refers to them: a thread is one run; which segment decides the version of a thread and how a thread that spans versions is counted; whether the rate of a cause is counted per thread or per segment, with the rule chosen and the reason; that cumulative counters take the largest value of a thread; what "finished without operator stop", "no operator answer" and "friction" mean in the rows' fields; and the order of the pipeline stated above. The file built from the rows of the stats branch at the time of the landing is committed where the site build reads it, with the stats-branch commit and the row count it was built from stated inside.

Version numbers and change-note ids are assigned at merge; stamps and generated files are not edited by hand. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: the command's own test file (a path the run chooses under the repository's test layout), with the fixtures it creates; `ruff` and `mypy` where the repository runs them over the new file. The full engine suite is not a verification command of this run.

## Proposed design (not binding)

- A standard-library script (for example under a `site/` or a repository `tools` folder) that reads a rows file, sorts rows by key, counts per thread, and writes JSON with sorted keys, fixed rounding and the newest row's `ended_at` as the "generated" time; the file at `site/data/run-stats.json`; the document beside the script or in `docs/` as a short pipeline document. Discovery may choose otherwise and says why.
- Figures as in the design draft: finished share, no-answer share, answers per run, friction per run (failed checks, retries, trips back, escalations, killed commands; the kinds overlap and the document says so), cost and elapsed time per run (median and mean). A window "last 20 runs" is the last 20 threads by first start.
- Per-version cells carry counts and, from 10 runs, rates; pooled windows carry a 90% Wilson interval. The file may hold both and leave the display rule to the page (D44, decision 1).
- Publishing is a separate step of the operator: the script reads rows that are already published and never publishes.

## Out of scope

The page (`ss2`), the friction and version views (`ss3`) and the engine verb (`ss4`); publishing rows (`publish-stats.sh`, the operator's script); any field the published rows do not hold (hand fixes at landing, lines changed, a person's share of answers: they are listed as "not measured yet" by `ss2`); rows of other contributors' machines in another format (the key already separates machines); changing the publisher's allow-list.

Likely files: a new script and its test file, a short pipeline document, `site/data/run-stats.json` (new, committed), the fixture rows; `site/build.py` only if it must read the folder (`ss2` owns that).

Must not run beside: a request that edits `site/` (`site/build.py`, `site/assets/site.css`, `site/_partials/`, `site/llms.txt`), the stats pipeline document or the stats publishing script: none of the queued requests does today (checked 2026-12-05 against `tasks/`; `rel1` leaves the site's release list alone), except `ss2` and `ss3`, which build on this one and run after it, one at a time. The operator's release step edits `site/blog/releases.json` at merge: not while this run is live. May run beside an engine-only request in slot 2 (`f9`, `g4a`, `i287a`, `g2`, `g4b`, `m7`, `m5`, `m6`, `j1a`, `j1b`, `j1c`, #441 to #444) and beside a package-only run, by files. Expected lane: standard.

After it lands:

- The operator's landing steps gain: publish the stats branch (`publish-stats.sh`), then regenerate the aggregate file and commit it with the landing (`HANDOVER.md`).
- The file is regenerated once from the rows at that moment and compared with the committed one; they must agree byte for byte.
- The numbers of the prototype (47 of 65, 15 of 65, 2.2 per run) are compared with the file's for the same 65 threads, and each difference is stated on the issue with its cause (the counting rule).

Order: slot 1, after `h2a2` and `h1`, ahead of `q5`; then `ss2`, `ss3`.
