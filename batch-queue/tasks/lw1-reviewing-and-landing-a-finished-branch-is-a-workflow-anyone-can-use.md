Reviewing and landing a finished branch is a tempergraph workflow of its own that anyone can use on their repository, so that what a landing finds, repairs and misses is measured and improved by the loop like every other step (owner's agreement of 2026-12-24; issues: #322, #545, parts of #315 and #313)

In preparation (2026-12-24). A NEW PACKAGE. It is authored with the engine's own authoring session (`tempergraph author`), not by a temperspec run: the outcome, the criteria and the steps are drafted from the record of past landings and each phase is approved by the owner, which is a person's act. Engine or temperspec changes that turn out to be needed become requests of their own.

Start note (operator, 2026-12-24). The question put to the owner: "Landing reviews are the biggest thing I still do outside tempergraph … I'd like to turn that into a tempergraph workflow anyone can use to review and land a branch. Should I write that request? It would be a new package, so I'd like your OK first." The owner's answer, verbatim: "Ok". Before it, verbatim: "In case it's not suitable we should make it suitable for us and generic enough for anyone". The rest is an agent's.

## The need

- A finished change is merged with the shared branch, attacked, repaired, proven and handed over by a sub-agent that no engine sees. 122 such reviews exist. Their findings, the briefs they were given and the faults they missed are in private notes: the loop can neither count nor improve them.
- They find what the workflow that wrote the change passed: of the last four changes with blocking findings at a later look, all had green suites. They miss things too, and nothing measures how often.
- Nothing in it belongs to this repository alone except the version and note duties: anybody whose agents, or colleagues, finish branches has the same need.

## What the package must do (to be made exact in the authoring session)

1. Take a branch and a target branch of any git repository, with the request or acceptance criteria when there are any, whoever or whatever wrote the change, and leave a merged, proven head on a side branch with a report a person can decide from, or a clear "do not land" with the reasons.
2. Find what the author's own checks cannot: what the merge breaks in meaning, what the change does beyond or short of its request, what it publishes or spends by default, tests that would pass without the change, records or names used in a form nothing real produces.
3. Repair what is small and in the spirit of the change, say each repair, and have a look by somebody other than the repairer before it says "land".
4. Never by itself push the shared branch, merge a pull request, tag, release, or close an issue. The decision to land is a person's, or that of an operator the person has appointed.
5. Take whole test suites from the repository's CI where there is one, do the cheap checks first, and run nothing for hours that settles nothing.
6. Take the duties of one repository (versions, notes, stamps, generated files) from a declaration of that repository, never from the package.
7. Record each defect it finds in a change that a tempergraph run wrote against that run (`improve defect`), so that the loop of the writing workflow learns from it; and be measured itself by the defects found after it said "land".
8. Ship with cases built from neutral rewrites of past landings, right and wrong ones, for its checks and its judges.

## Steps to it

1. A study of the past landings (started 2026-12-24): what was really done, every finding with its kind, what was missed, draft criteria with examples.
2. The authoring session, phase by phase, with the owner's yes on: the outcome, the criteria and who verifies each, the steps, start and routing, the whole drawing.
3. Scaffold, verify, cases; a paid measurement of its judges with a cap.
4. Used beside the present way on the next three landings, both results compared, then instead of it.
