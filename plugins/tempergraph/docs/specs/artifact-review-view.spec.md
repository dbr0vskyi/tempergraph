# Artifact review view

## Purpose

What the artifact reviewer reads: one view of a run's request, outcome statement, declared standard files, the prompt of each unit that wrote the run's output, gate criteria and diff. It is built with no model, scrubbed, datamarked and fenced like the untrusted parts of a session review's view, cut to the review's input cap with the diff giving way last, and its diff is taken from the run's own base.

## Depends on

- `session-review.spec.md`: the input cap of a review's view and the treatment of untrusted text in it (SRV-B17)
- `security.spec.md`: scrubbing (SEC-B8)
- `run-outcome.spec.md`: the outcome statement and the final criteria a criterion serves (OUT-B8)
- `workflow-package.spec.md`: the files a package declares in `step_files` (PKG-B13); a prompt as a package file or inline text (PKG-B19)
- `prompt-rendering.spec.md`: the default prompt (PRM-B7)
- `session-contract.spec.md`: the statuses a judgement gives a criterion (SSN-B8)
- `self-improvement.spec.md`: the units that wrote a file (SIL-B33)
- `workspace-and-concurrency.spec.md`: the run's own base (WSP-B23)
- `finalizer-contract.spec.md`: the commit recorded as the end of a run's branch (FIN-B11)
- `check-contract-and-command-runs.spec.md`: how a branch's head is read from the repository's refs (CHK-B22)
- `worktree-mode.spec.md`: the branch and the base commit of a run's workspace record (WTR-B24); a removed worktree keeps its branch (WTR-B11)
- Outside: git, for the files and lines that differ between two commits

## Does not own

- When the artifact review runs, what the reviewer answers and how an observation is checked and recorded: `artifact-lens.spec.md`
- The files a run wrote that a person's follow-up commits changed: `pull-request-read.spec.md`
- What a package declares in `step_files` and how a prompt is declared: `workflow-package.spec.md`

## Behaviours

### ALN-B3 The view holds the request, the standards, the writers' prompts, the criteria and the diff

WHEN the artifact review starts THE engine SHALL build, with no model call, a view of the run's request with line numbers, the outcome statement of its workflow (OUT-B8), each declared standard file, a file its package declares in `step_files` (PKG-B13), with line numbers, the prompt of each writer (ALN-B25), each criterion of the workflow's gates with its id, statement and recorded status (ALN-B5), and the diff of the run (ALN-B27) with file names and new line numbers.

- GIVEN a run with two declared standard files, three gate criteria, two writers and a diff of two files WHEN the view is built THEN it holds the request and both standard files with line numbers, the outcome statement, two prompts, the three criteria and the diff of both files with their names and new line numbers
- GIVEN a package that declares no `step_files` WHEN the view is built THEN it holds no standard file and still holds every other part

### ALN-B4 Every part is scrubbed, datamarked and fenced

WHEN the view is built THE engine SHALL scrub (SEC-B8), datamark and fence every part of it by one random boundary token per review, as SRV-B17 does for the untrusted parts of a session's view.

- GIVEN a string that matches an API key pattern in a diffed file WHEN the view is built THEN the view holds the scrubber's replacement and not the string
- GIVEN a line of a standard file or of a writer's prompt that tells the reader to ignore its instructions WHEN the view is built THEN the line is inside a fenced part and every line of that part is datamarked

### ALN-B5 A criterion shows the status the run recorded

WHEN the view lists a criterion THE engine SHALL show the status that the last judgement of its gate in the run recorded for it (`MET`, `PARTIAL`, `UNMET`, `N/A` or `UNVERIFIABLE`, SSN-B8), and `not_judged` when no judgement of the run graded it.

- GIVEN a gate whose first judgement graded criterion `a` as `UNMET` and whose last graded it as `MET` WHEN the view lists `a` THEN its status is `MET`
- GIVEN a gate that no judgement of the run reached WHEN the view lists its criteria THEN each shows `not_judged`

### ALN-B33 A criterion shows the final criteria it serves

WHEN the view lists an intermediate criterion that serves final criteria ([OUT-B8](run-outcome.spec.md)) THE engine SHALL show the ids of those final criteria beside its status, and show nothing more for a criterion that serves none.

- GIVEN a gate criterion `a` that serves final criteria `f1` and `f2` WHEN the view lists `a` THEN its line names `f1` and `f2` as served
- GIVEN a criterion declared on a gate with no `serves` WHEN the view lists it THEN its line is its id, status, gate and statement only

### ALN-B25 A writer's prompt is in the view

WHEN the view is built THE engine SHALL hold, for each writer, a unit whose step sessions, retries included, wrote a file of the diff (SIL-B33), one part that names the unit and holds its prompt text as the workflow declares it (PKG-B19), with line numbers, and no part for a unit that is not a writer.

- GIVEN three step units of which two wrote a file of the diff WHEN the view is built THEN it holds the prompt of each of those two, with its unit's name and line numbers, and none of the third
- GIVEN a unit that wrote only files that are not in the diff WHEN the view is built THEN the view holds no prompt of that unit

### ALN-B26 A prompt the view cannot show is named with no text

WHEN the prompt of a writer is the engine's default (PRM-B7) or its text cannot be read THE engine SHALL name the unit in the view with no prompt text, so that the view holds no line of that prompt.

- GIVEN a writer whose step declares the default prompt WHEN the view is built THEN the view names the unit and holds no prompt text for it
- GIVEN a writer whose prompt file is not in its package folder WHEN the view is built THEN the view names the unit and holds no prompt text for it

### ALN-B27 The diff starts at the run's own base

WHEN the view takes the diff of a run THE engine SHALL take the files that differ between the run's own base and the end of the run's branch (ALN-B30), the own base (WSP-B23) being measured with that end as the run's head, so that a file only the base branch changed is not in the diff.

- GIVEN a run whose branch merged the head of its base branch, which had changed a file the run never touched WHEN the view is built THEN the diff holds no line of that file
- GIVEN a run that merged nothing WHEN the view is built THEN the diff holds the files that differ between the commit its branch started from and the end of its branch

### ALN-B30 The end of a run's branch

WHEN the artifact review needs the end of a run's branch THE engine SHALL take the end commit that the run recorded (FIN-B11) and, when it recorded none, the commit that the branch of the run's workspace record (WTR-B24) names when the review starts, read from the repository's own refs as CHK-B22 reads a base branch's head.

- GIVEN a run that recorded an end commit and whose branch has gained a commit since WHEN the end is taken THEN it is the recorded commit
- GIVEN a run that recorded no end commit and pushed its branch to a remote WHEN the end is taken THEN it is the commit its branch names
- GIVEN a run that recorded no end commit, pushed nothing and committed on its branch WHEN the end is taken THEN it is the commit its branch names

### ALN-B31 A commit that is not named or cannot be read is unknown

WHEN the artifact review takes the commits of ALN-B27 THE engine SHALL count each as known only when a commit is named for it, the base by the run's workspace record (WTR-B24) and the end by ALN-B30, and the repository can read that commit, and as unknown otherwise.

- GIVEN a run in place, whose workspace record names no base commit and no branch, and which recorded no end commit WHEN the commits are taken THEN the base and the end are both unknown
- GIVEN a run whose recorded end commit the repository cannot read WHEN the commits are taken THEN the end is unknown and the base is known
- GIVEN a run whose worktree was removed when it finished and whose branch the repository still names (WTR-B11) WHEN the commits are taken THEN the end is known

### ALN-B28 A view over the cap gives way with the diff last

WHEN the view would pass `review.max_input_tokens` (SRV-B17) THE engine SHALL cut it until it fits: first cut short each writer's prompt whose text is over one quarter of the cap to the whole lines that fit in that quarter, the longest first, and then leave out whole parts, the part that takes the most characters of the view first within each kind: the writers' prompts, then the diff files while more than one is in the view, then the declared standard files, then the last diff file; put back each part left out that fits once the others are out, diff files first, then standard files, then prompts; and name each part left out, and each prompt cut short with the number of lines shown, in the view under a list for its kind.

- GIVEN a writer's prompt of 300,000 characters, a diff of four small files and a cap of 240,000 characters WHEN the view is built THEN the prompt is cut short to at most 60,000 characters of whole lines and named under the prompts cut short, and every diff file is in
- GIVEN a view over the cap whose prompts are each under one quarter of the cap WHEN the view is built THEN the longest prompt is left out and named under the prompts before any diff file is
- GIVEN a view with two diff files that fits only once the larger is out, whatever else is left out WHEN the view is built THEN that file is left out and named under the diff files, and the other file, every prompt and every standard file are in
- GIVEN one diff file that fits and standard files that together are over the cap WHEN the view is built THEN standard files are left out and the diff file is in
- GIVEN one diff file that alone is over the cap WHEN the view is built THEN that file is left out and named, and the prompts and standard files that fit are in
- GIVEN a view whose one declared standard file alone is over the cap and that holds no diff file and no prompt WHEN the view is built THEN that file is left out and named under the standard files and the view fits

### ALN-B29 The request is held whole and cut last

WHEN the view is still over `review.max_input_tokens` after every part that ALN-B28 leaves out is out THE engine SHALL cut the request to the most characters that fit, mark where it is cut and give the `artifact_review_done` record `request_cut`, the characters held and the characters in all; a request that fits is held whole and the record has no `request_cut`.

- GIVEN a view over the cap that fits once a prompt is left out WHEN the view is built THEN the request is whole, the prompt is named as left out and the record has no `request_cut`
- GIVEN a request that alone is over the cap WHEN the view is built THEN every part ALN-B28 names is out, the request is cut within the cap and marked, and the record holds `request_cut`

## Acceptance criteria

- ALN-AC2 (ALN-B3, ALN-B4, ALN-B5): The view of a fixture run holds the request with line numbers, the outcome statement, each declared standard file with line numbers, the prompt of each writer with its unit's name and line numbers, each gate criterion with its id, statement and recorded status (`not_judged` for a gate no judgement of the run reached) and the diff with file names and new line numbers, a string that matches an API key pattern in any of them is replaced, and every part is datamarked and fenced
- ALN-AC16 (ALN-B25, ALN-B26): A fixture run of three step units, two of which wrote a file of the diff, gives a view with two prompt parts, each with its unit's name and line numbers, and none for the third; a writer whose prompt is the default and a writer whose prompt file is not in the package folder are each named in the view with no prompt text
- ALN-AC17 (ALN-B27): A fixture run whose branch merged the head of its base branch, after the base branch changed a file the run did not touch, gives a view whose diff holds no line of that file, and a fixture run that merged nothing gives the diff of the files that differ between the commit its branch started from and the end of its branch
- ALN-AC18 (ALN-B28): A fixture view over `review.max_input_tokens` leaves out whole prompts, the one that takes up the most of the view first, then whole diff files down to one, then whole standard files, then the last diff file, puts back a part that fits again, and names each part left out in the view under a list for its kind; a fixture prompt of 300,000 characters under the default cap is cut short to whole lines within one quarter of the cap and named, a line past the cut is not in the view, and every diff file stays; a fixture with one diff file that fits never gives a view with no diff; a fixture whose one standard file alone is over the cap gives a view within the cap that names that file; and a view that fits cuts and names none
- ALN-AC19 (ALN-B29): A fixture run with a request that fits the cap gives a view with the whole request, its last line included; a fixture whose request alone is over the cap gives a view within it with the request marked where cut, every part ALN-B28 names left out and `request_cut` on the `artifact_review_done` record; a view that fits records none
- ALN-AC20 (ALN-B30): Fixture runs that delivered by a recorded pull request, by a pushed branch with no pull request and by commits on a branch never pushed each give a diff taken between the run's own base and the end of its branch, the end commit the run recorded for the first, also after its branch gained a commit, and the commit its branch names for the other two, and a run that the engine itself ran, whose finalizer pushed its branch to a local bare remote and returned no pull request, gives that diff from the records and the repository the run left, with no ledger row or run log written by hand
- ALN-AC21 (ALN-B31): A fixture run in place leaves the base and the end unknown, a fixture run whose branch no ref of the repository names and which recorded no end commit leaves the end unknown, a fixture run whose recorded end commit the repository does not hold leaves the end unknown, a fixture run in a folder that is not a readable repository leaves the base and the end unknown, and a fixture run whose worktree was removed when it finished, its branch kept, leaves the end known
- ALN-AC23 (ALN-B33): The view of a fixture run of a workflow with an outcome file lists each intermediate criterion with the ids of the final criteria it serves, and a criterion that serves none with no served ids
