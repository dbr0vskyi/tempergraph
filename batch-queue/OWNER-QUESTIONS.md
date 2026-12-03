# Questions waiting on the owner

The single list of everything that waits on the owner, in priority order.

- How to answer: reply with ids and choices, e.g. `Q1 keep, Q5 a`.
  Options are lettered; a word from the option works too.
- An answered item moves to the decisions table of `HANDOVER.md`
  and is removed here.
- The orchestrator never answers an item itself.
  Until an answer, the line "Meanwhile" is in force.
- Ids are stable: a removed id is not reused.

## A. Live for users today

### Q1. Detached-start tickets (#321)

Asked again in plainer words on 2026-12-03 (the owner: "I don't
understand this one").

When a run is started in the background, the engine writes a small
file (a ticket) that tells the background process who started it: a
person or an agent. Someone could write such a file by hand and say
"a person", so that an agent's decision is recorded as a person's.
Since 2026-12-03 the background process checks the ticket against
what it can see itself and refuses to start if they disagree
(DTR-B11). Keep that refusal, or only warn?

- a. keep the refusal (recommended): an agent's decision cannot be
  recorded as a person's this way; an unusual way of starting a run
  may be refused.
- b. only warn: nothing is refused; the false ticket is recorded,
  not prevented.

Meanwhile: kept.

Answer:

### Q5. When the paperwork for three decisions of 2026-12-03 is done

Asked again in plainer words on 2026-12-03 (the owner: "I don't
understand this one").

Three of your decisions of 2026-12-03 say something different from
what older written rules say:

1. A report may carry a cause sentence. An older rule says reports
   carry ids and numbers only (SEC-B9, ISS-B10, record
   `one-loop-issue-per-cause-read-from-the-label-list`).
2. A report keeps the thread id everywhere. An older rule says
   anything that leaves a machine uses digests (proposed record
   `improvement-data-is-a-requirement-on-the-run-store`).
3. Reports go upstream by default. An older record says only
   metadata rows leave a machine (accepted record
   `own-observability-first-export-deferred`).

Your decisions win. The question is only when the paperwork is done:

- a. a new record written inside each request that builds the
  behaviour (recommended; no extra run).
- b. one new record now for all three: one extra run before the
  notice and the publish check.

Meanwhile: inside each request.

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
