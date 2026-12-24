# Review observations

## Purpose

Split from [session review](session-review.spec.md) by capability, keeping its ids: what the engine makes of the observations a reviewer returns. It holds the closed category catalog, the reason a dropped observation carries, and how observations are listed, counted and re-checked. `judge_out_of_reach` needs no claim of the reviewer's beyond the category: the judge's own UNVERIFIABLE grade or `gap` says that something was beyond it, and the limit that goes with it is read from the engine's record of the session. A call outside the judge's workspace is such a limit only when it did not succeed: a judge that read a folder the gate granted it could reach that folder.

## Depends on

- `session-review.spec.md`: the session digest (SRV-B11), the condensed view and its cap (SRV-B17), the citation check (SRV-B20), the review records (SRV-B22), the review verbs (SRV-B23)
- `judge-read-share.spec.md`: the share of a change a judge must have read (SRV-B31)
- `unverified-session-end.spec.md`: the fact of `false_completion` (SRV-B48)
- `review-unit-declaration.spec.md`: the tools a judge session had (SRV-B54)
- `session-contract.spec.md`: the judgement block (SSN-B8)

## Does not own

- What a kept observation files, and the label it gives a finding: `session-review.spec.md`
- A category kept in several sessions or runs: `review-repeats.spec.md`
- Which tools a judge session had: `review-unit-declaration.spec.md`

## Behaviours

### SRV-B19 Category catalog

WHEN an observation is read THE engine SHALL accept only these categories with their remedy classes and facts: `prompt_misread` (`prompt`, `lessons`; needs corroboration); `instruction_ignored` (`prompt`, `lessons`; cited turns exist); `skill_not_used` and `subagent_misused` (`prompt`, `tools`, `lessons`; `declared_unused[]` or `subagents{}`); `tool_thrash` (`prompt`, `tools`, `lessons`; a `repeats[]` entry overlapping the turns); `wasted_turns` (`prompt`, `lessons`, `flow`; an `idle_spans[]` entry or at least 10 cited read-only turns); `dead_end_repeated` (`prompt`, `lessons`, `brief`; `prior_overlap` at least 0.5); `context_bloat` (`flow`, `prompt`; `turns_over_200k` or `files_reread`); `environment_fault` (none, recorded as infra; an error class in the cited turns); `judge_unread` and `judge_trusts_report` (`brief`, `criterion`, `judge_model`; `changed_read` under the share of `changed_total` that [SRV-B31](judge-read-share.spec.md) sets, `changed_total` above 0); `judge_shallow` (`brief`, `criterion`, `judge_model`; needs corroboration); `judge_out_of_reach` (`judge_view`, what the gate gives its judge: its tools and what it is given to read; SRV-B57); `false_completion` ([SRV-B48](unverified-session-end.spec.md)); and `request_ambiguous` (none, routed to the outcome lens); a step session's observation naming only producer classes and a judge's only grader classes, `judge_view` among them ([ADR `steps-and-their-graders-change-apart`](../adr/steps-and-their-graders-change-apart.adr.md)).

- GIVEN a step session's observation naming `brief` WHEN checked THEN it is `unsupported`
- GIVEN a judge that opened 1 of 12 changed paths WHEN its `judge_unread` observation naming `brief` is checked THEN it is `kept`
- GIVEN a judge of a step that changes no file WHEN its `judge_unread` observation is checked THEN it is `unsupported`, a claim of an unread change not being that category's case

### SRV-B57 A judge that could not reach

WHEN a `judge_out_of_reach` observation is checked THE engine SHALL keep it only when the session's judgement (SSN-B8) holds an UNVERIFIABLE grade or sets `gap` and the session shows a limit: a refused call; a failed call outside its workspace; or, while its tools ([SRV-B54](review-unit-declaration.spec.md)) are known and hold neither `web_fetch` nor `web_search`, an `http` or `https` address in the `place`, `evidence` or `fix` of an UNVERIFIABLE grade or in the summary of a `gap` judgement. A search call's summary is its pattern and not its path, so a failed search outside the workspace shows no limit here.

- GIVEN a judge with file tools only that grades a criterion UNVERIFIABLE and cites a web address for it WHEN its observation is checked THEN it is `kept`
- GIVEN that judge with `web_fetch` among its tools, no refused call, and a read of a granted folder outside its workspace that succeeded WHEN it is checked THEN it is `unsupported`
- GIVEN a judge with no UNVERIFIABLE grade and `gap` unset, one of whose calls was refused WHEN it is checked THEN it is `unsupported`

### SRV-B58 A dropped observation names its reason

WHEN the citation check ([SRV-B20](session-review.spec.md)) drops an observation THE engine SHALL record with it, as one word, the first of these checks that it failed: `unknown_category`; `turn_not_in_view` (a cited turn outside the view, or none cited); `remedy_not_allowed` (a remedy class the category or the session's side does not allow); `fact_not_held` (the category's fact).

- GIVEN an observation that names a category outside the catalog and cites a turn outside the view WHEN it is checked THEN its reason is `unknown_category`
- GIVEN an observation that cites no turn WHEN it is checked THEN its reason is `turn_not_in_view`
- GIVEN a `judge_unread` observation of a judge of a step that changes no file WHEN it is checked THEN its reason is `fact_not_held`

### SRV-B59 Dropped observations are listed

WHEN `improve review show <selector>` ([SRV-B23](session-review.spec.md)) runs THE engine SHALL list for each session every dropped observation with its category (`unknown` for one outside the catalog), its turns and its reason word and nothing else of it, in the text form and in `--json`, beside how many were dropped.

- GIVEN a dropped `judge_unread` observation that has a note WHEN it is shown THEN its turns and `fact_not_held` are listed and its note is not
- GIVEN a dropped observation whose category is not in the catalog WHEN it is shown THEN its category reads `unknown`
- GIVEN a stored review that holds no reason word WHEN it is shown THEN its dropped observations read `not_recorded`

### SRV-B60 Counts per category and side

WHEN `improve review summary [workflow] [--window <30d|7d|24h|all>]` runs (`all` when no window is given) THE engine SHALL print, naming the window, from the stored reviews done in it and with no model call, how many observations of each category and side (`judge` for a judge, re-ask, re-read or reader session, `step` otherwise) were made, kept, and dropped for each reason word.

- GIVEN stored reviews of judge sessions with two `judge_unread` observations, one kept and one dropped for `fact_not_held` WHEN summed THEN that category on the judge side shows 2 made, 1 kept and 1 `fact_not_held`
- GIVEN a window of `7d` and a review done 8 days before WHEN summed THEN none of its observations is counted
- GIVEN a dropped observation of a stored review with no reason word WHEN summed THEN it counts as dropped `not_recorded`

### SRV-B61 Sessions with nothing kept

WHEN `improve review summary` counts observations THE engine SHALL print, for judge sessions and for step sessions apart, the share of the sessions reviewed in the window for which no review of the window kept an observation.

- GIVEN four judge sessions reviewed in the window, one of them with a kept observation WHEN summed THEN the judge share with nothing kept is 3 of 4
- GIVEN a judge session reviewed twice in the window, once with nothing kept and once with one kept WHEN summed THEN it counts once, as having a kept observation

### SRV-B62 Stored observations are re-checked

WHEN `improve review recheck [workflow] [--version <v>] [--window <30d|7d|24h|all>] [--json]` runs THE engine SHALL apply the current citation check to every stored observation of the reviews these name, with no model call, and print for each category how many change from dropped to kept and from kept to dropped.

- GIVEN a dropped observation that names `judge_out_of_reach` on a judge session that meets SRV-B57 WHEN re-checked THEN it counts as one change from dropped to kept
- GIVEN a dropped `judge_unread` observation on a judge of a step that changes no file WHEN re-checked THEN it counts as no change
- GIVEN a stored observation whose fact needs session logs that have been pruned WHEN re-checked THEN it is counted as not checked and as no change

### SRV-B63 A re-check writes nothing

WHEN a re-check runs THE engine SHALL leave every stored record as it was.

- GIVEN a re-check that counts an observation as dropped to kept WHEN `improve review show` runs after it THEN that observation is listed as dropped with its stored reason

### SRV-B64 A view that cannot be told

WHEN a re-check would keep an observation only if the view held a turn the stored review cannot tell (it tells by `view_turns`; by `intent_cut`, that no turn was held; else a planned turn at or after one a kept observation cites, and every planned turn of a latest view whose `view_chars`, longest turn and 4,000 characters stay within 240,000) THE engine SHALL count it under `view_unknown`, in the text and in `--json`, and as no change.

- GIVEN a stored review with no `view_turns` whose view was cut for size WHEN an observation that cites its first turn, and whose fact holds, is re-checked THEN it counts as `view_unknown`
- GIVEN such a review whose view left room for its longest turn WHEN that observation is re-checked THEN it counts as one change from dropped to kept
- GIVEN a stored review with `intent_cut` WHEN its observation that cites a turn is re-checked THEN it counts as no change and not as `view_unknown`

## Acceptance criteria

- SRV-AC59 (SRV-B19): Fixture observations keep `judge_unread` naming `brief` for a judge that opened 1 of 12 changed paths, drop it with `fact_not_held` for the judge of a step that changes no file, and drop a step session's observation that names `brief` or `judge_view`
- SRV-AC60 (SRV-B57): Fixture reviews keep `judge_out_of_reach` for a judge with file tools only that grades a blocker UNVERIFIABLE over a web address, and for one that has a refused or failed call over a path outside its workspace, and drop it for a judge that had `web_fetch` with no refused and no failed call, and for one that read a folder outside its workspace with success and shows no other limit, with no model call
- SRV-AC61 (SRV-B58, SRV-B59): A fixture run whose review drops observations for each of the four reasons lists each in `improve review show`, in both forms, with its category, turns and reason word and no note, beside their count, and lists those of a stored review with no reason word as `not_recorded`
- SRV-AC62 (SRV-B60, SRV-B61): Fixture review records give `improve review summary`, over a stated window and with no model call, the made, kept and per-reason dropped counts of each category and side, and the shares of judge and of step sessions with nothing kept
- SRV-AC63 (SRV-B62, SRV-B63): A re-check of fixture records of three judges of steps that change no file and meet SRV-B57, each with a dropped `judge_unread` and a dropped `judge_out_of_reach` observation, and of one kept observation whose fact does not hold, counts three changes from dropped to kept for `judge_out_of_reach`, none for `judge_unread` and one from kept to dropped, and leaves every file of the state root as it was
- SRV-AC66 (SRV-B64): A re-check of fixture reviews stored without `view_turns` counts as `view_unknown` the observation that needs a turn cut for size, moves nothing for a review with `intent_cut`, and moves to kept the observations of a view that held every turn
