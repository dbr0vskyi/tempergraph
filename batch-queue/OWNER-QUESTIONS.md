# Questions waiting on the owner

The single list of everything that waits on the owner, in priority order.

- How to answer: reply with ids and choices, e.g. `Q1 keep, Q2 a`.
  Options are lettered; a word from the option works too.
- An answered item moves to the decisions table of `HANDOVER.md`
  and is removed here.
- The orchestrator never answers an item itself.
  Until an answer, the line "Meanwhile" is in force.
- Ids are stable: a removed id is not reused.

## A. Live for users today

### Q1. Detached-start tickets (#321)

Behaviour DTR-B11, added at landing on 2026-12-03: a detached process
refuses a ticket whose caller facts contradict its environment.

- a. keep (recommended): closes a way to record an agent's decision
  as a person's; an unusual launcher gets a refusal.
- b. relax to a warning: nothing refused; the forgery is recorded,
  not prevented.

Meanwhile: kept.

Answer:

### Q2. Operator override with the word `environment` (#372, #210)

An operator override of a failed check whose reason word was
`environment` still files a public loop issue.

- a. do not file (recommended): the operator said the machine was the
  cause; 4 of 4 such records here were noise.
- b. keep filing: a workflow fault hidden behind the word is not lost.

Meanwhile: files.

Answer:

### Q3. Daily cap on new loop issues (`loop_issue_cap`)

The default is 3 new loop issues per repository per day.

- a. keep 3 (recommended for the first week): clean-up manageable.
- b. raise for this repository only, e.g. 10: faster data for grading;
  more clean-up.

Meanwhile: 3.

Answer:

### Q4. First line and label of public loop issues (#371)

Now: "Filed by tempergraph's improvement loop, sent with no
confirmation." / "… sent after a confirmation."; labels
`tempergraph-loop` and `machine-filed`.

- a. keep (recommended).
- b. shorter line: "Written by tempergraph's improvement loop
  (unconfirmed)."
- c. label `tempergraph-loop` only.
- d. label `filed-by-tempergraph-loop`.

Meanwhile: as now.

Answer:

### Q5. Specs and records the decisions of 2026-12-03 contradict

Three contradictions:
ids-only publishing (SEC-B9, ISS-B10, record
`one-loop-issue-per-cause-read-from-the-label-list`) against the
allowed cause sentence;
the thread id leaving the machine against proposed record
`improvement-data-is-a-requirement-on-the-run-store`;
a second export route against accepted record
`own-observability-first-export-deferred`.

- a. a superseding record inside each request that builds the
  behaviour (recommended).
- b. one record now covering all three: closes the contradiction
  today, costs a run ahead of the notice and the publish check.

Meanwhile: inside each request.

Answer:

### Q7. PyPI publish: manual, or following the engine tag

The package `tempergraph` on PyPI is at 0.10.0 (published 2026-12-03
by the manual workflow; before it 0.7.1, 2026-12-02). 0.8.0, 0.8.1
and 0.9.0 were tagged and never published: the publish happens only
when the owner starts it.
This is the open question of request `rel1-releases-follow-tags`
(#276), its criterion 5; the request builds the GitHub Release part
without an answer and the PyPI part only as answered.

- a. manual stays: the owner runs the publish after each stage merge
  (the workflow is manual by design); criterion 5 is removed.
- b. the publish follows a new engine tag automatically
  (recommended; trusted publishing is already set up).
- c. as b, with an approval step in front (required reviewers on the
  environment `pypi`, set by the owner in the repository settings).

Meanwhile: the owner's manual step; criterion 5 is not built.

Answer:

### Q20. Loop issue #383 (`check_fail:expand`, graded vague)

Close #383 as not planned (mutes the cause `check_fail:expand` for
30 days) or keep it open until the per-check split lands (#389)?

- a. close as not planned now.
- b. keep open with the grade comment; close when the split request
  lands (recommended).

Meanwhile: open.

Answer:

### Q21. A judge block that one retry clears: fault or the gate working? (#396, #372)

The loop files `judge_blocked:<criterion>` as a named failing thing.
On #384 the item's next judgement no longer blocks in 27 of 38 cases;
on #382 in 32 of 34.

- a. not filed (recommended; request `m4`): the loop files a judge
  block that ends in a pause, repeats past the retry, or where the
  judge said it could not read; the rest is counted as recovered.
- b. filed as today.

Meanwhile: filed.

Answer:

### Q22. How wide may a loop proposal be? (#397)

Today: prompt, lessons, limits, model, tools, declared step files;
judge brief, criterion and check.

- a. flow changes (new unit, route, a step split into passes) and
  artifact shapes next, in that order; a step together with its gate
  after them; skills, lanes and dynamic adjustment after that
  (recommended order).
- b. another order, or a kind left out: name it.

Confirm or reorder.

Meanwhile: as today; no slice of #397 starts.

Answer:

## B. Queue and cost

### Q8. #287 and #325

#287: a session cannot read its answers file and silently takes the
defaults; fourth occurrence, on 2026-12-03 it put `page` into a spec
where the owner answered `interface`.
#325: an older accepted record fails the form check when a run adds a
pointer; it stopped `d1`.

- a. run both right after the loop-filing sequence (recommended).
- b. leave in the backlog.

Meanwhile: `i325` is drafted and placed after the loop sequence;
#287 is not queued.

Answer:

### Q9. Discovery cost on small requests (#316, parked behind #134)

Discovery costs 6 to 8 USD of a 20 USD run; the one run that skipped
it cost 3.62 USD in total.

- a. unpark #316 after the loop sequence (recommended): largest cost
  lever seen this week; risk of thinner discovery.
- b. keep parked until #134 is measured over 10 runs.

Meanwhile: parked.

Answer:

### Q10. Two test suites cannot run at once on this machine (#189)

Two runs' suites ended each other at the 1,800 s limit twice on
2026-12-03.

- a. one run at a time through code and outcome gates: in force;
  throughput about halved.
- b. queue a request to let the gates use suite sharding
  (recommended; `--shard K/N` exists since engine 0.8.0).
- c. raise the limit: hides the problem.

Meanwhile: one at a time.

Answer:

### Q11. Friction judge (#301, `i301b`)

Two parts. The money cap 0.25 USD is decided.

(a) When it runs:
- a1. paused segments only (recommended).
- a2. every final exit: about 0.08 USD a run.

(b) Who marks a filed finding actionable or noise:
- b1. the owner until 20 are graded (recommended).
- b2. an agent with spot checks.

Meanwhile: `i301b` not drafted.

Answer:

### Q12. Partial replacement of a decision record

The decision rule knows only whole replacement of a record. `d1` used
whole replacement (owner's answer). Open only as a rule question:
should the rule allow partial replacement in future?

- a. no, keep whole replacement (recommended).
- b. add partial replacement to `decision.rule.md`.

Meanwhile: whole only.

Answer:

### Q19. Loop reports, other points (#368, #369, #195)

Carried over from the hand-over's older table. Four parts; filing
itself is already enabled.

- (a) May a package or an operator add gate criteria (#368)?
  Recommended: yes, criteria that withhold or require, never loosen.
- (b) Whose grade of a report counts toward the bar (#369)?
  Recommended: the owner's; an agent's is a suggestion.
- (c) Is a first graded sample of 9 enough, or is the bar's 20
  waited for (#369)? Recommended: 9 for the first test in review
  mode; 20 before a declared dry run is dropped for good.
- (d) #195: recommended: a test with two overlapping filings of one
  cause, then close it.

For each part: accept the recommendation / say otherwise.
Priorities of these issues are in Q16.

Meanwhile: built on the recommendations (`f2b`, `f4b`).

Answer:

## C. Hygiene and actions only the owner can take

### Q13. Executor track (#35, #37, #107)

Prepared answers exist:
#35: an API key is the supported auth, own sign-in only for attended
probes.
#37: API and cloud credentials only.
#107: the gateway wrapper is a launch route of `claude`, its plugin
on step sessions only.

- a. the orchestrator posts them as the owner's decisions.
- b. the owner posts or edits them.

Meanwhile: not posted.

Answer:

### Q14. Close as completed: #173, #271, #281

All three are on main: #173 by merge `d5122a27`, #271 by `aed3ee13`,
#281 by `35490ce5`.

- a. the orchestrator closes them (recommended).
- b. leave open.

Also kept as they are unless told otherwise: #114 and #117 are not
duplicates; #39 is kept for the question counts (its probe half is #44).

Meanwhile: open.

Answer:

### Q15. Release dates of future stages in `site/blog/releases.json`

- a. the orchestrator picks the merge day each time, as for 0.10.0
  (recommended): the Pages check is red on a stage pull request until
  merge preparation.
- b. the owner gives each date.

Meanwhile: the orchestrator picks at merge preparation.

Answer:

### Q16. Triage of the issues filed 2026-12-01 to 12-03

They carry `needs-triage` with suggested priorities: #352–#358, #361,
#367–#373, #379–#381, #386–#388.

- a. accept the suggestions in bulk (recommended).
- b. review one by one.

Meanwhile: suggestions stand, label kept.

Answer:

### Q17. 54 old engine copies on this machine

- a. prune (`tempergraph update --prune-engines`): none is used by a
  run, thread or workflow.
- b. keep.

Meanwhile: kept.

Answer:

### Q18. A listening socket for the attention page (#355)

The attention page's server needs a listening socket, which record
`observers-read-files-not-sockets` forbids. By the decision rule that
record counts as accepted, so #355 writes a superseding record.

- a. confirm (recommended).
- b. treat its "proposed" status text as meaning it may be amended.

Meanwhile: superseding record.

Answer:
