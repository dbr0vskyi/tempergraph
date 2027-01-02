# Triage: s6b

## Task

`batch-queue/tasks/s6b-the-ci-source-reads-an-ended-jobs-log-while-its-run-still-works-and-an-answer-line-holds-a-test-id-only.md`: the CI source asks for a failed job's log through the run view, which the host refuses while the run works, and a failing-test line puts any tail into the answer as a test id.

## Acceptance criteria

1. The log of a failed job of the command is read once that job has ended, whether or not the run it belongs to has ended. A log the host gives is read in its own line format (time stamps and any other prefix of the host removed) before any failing test is looked for in it.
2. A line of the answer that names a failing test holds a test id and nothing else of the log. It is a path inside the command's folder, followed only by test parts and parameters that hold no whitespace, no absolute or home path and no `..` part, and it is no longer than a bound the spec states. The answer holds at most a number of such lines that the spec states. A log line that looks like a failing-test line but whose id does not keep these rules names no test, and its job counts as naming none (`no failing test named` when no test of the job is left). The same test keeps the same name as a machine run of the command gives it.
3. A failing-test line whose message holds a tab keeps its test.
4. Every behaviour id keeps the meaning it was defined with. A behaviour whose rule changed in `s6` so that its id now means something else is retired, and the rule it now states has a new id. Tests and comments name only ids that exist.
5. Tests, without a network, with a stand-in code host: a failed job of a run still in progress whose log is read and names its test; a log in the host's own line format; a failing-test line whose id holds a token-like text, one whose parameter holds a home path, and one over the length bound, none of which enters the answer; a message with a tab. Each new test fails at this run's base. Every existing test stays unchanged, or its change is explained.
6. Checked once for real at the landing review, not by a step: the same side commit with one deliberately failing test, asked through the program while other jobs of the run still work, answers with that test's name.

## Intent

- Goal: a whole-suite command asked of the CI source while other jobs of the run still work answers a fail that names the failing tests, and no log text other than a bounded test id reaches the answer.
- In scope: how the program asks the host for a failed job's log; reading the host's line format; the shape, length and number of test-id lines; a tab in a message; retiring ids whose meaning changed in `s6` and the spec and guide text for these; tests with the stand-in host.
- Out of scope: the declared `names` and `pattern` in `tempergraph.commands.json`; the engine's comparison of failing tests; which runs are cancelled or left to end; the trust rules; any engine or package source; a change note; running tests at the base (landing review).
- Assumptions:
  - A1: the log of a job of a run in progress is asked of the host's API for one job's log, which the task's start note says gives the log at that moment. If wrong: the request form is another and CSA-B4's single request is rewritten.
  - A2: the bound on an id's length and the count of lines are numbers the spec picks (a few hundred characters, and a count of lines of the order of a hundred). If wrong: the spec and the tests carry other numbers.
  - A3: the task's architectural specs (engine and package neutrality) are not touched, since no engine or package source changes. If wrong: a conflict row is needed.

## Existing documents

- `plugins/tempergraph/docs/specs/ci-suite-answer-text.spec.md`: CSA-B1 (names only a `/` start and `..` in the file part), CSA-B2 (time stamp and colour removed), CSA-B3 (log words), CSA-B4 (one request per failed job) and the three behaviours of the CIS prefix numbered 20, 25 and 26; says nothing on whitespace or home paths in an id, an id length, a number of lines, a tab, or a log of a run in progress
- `plugins/tempergraph/docs/specs/ci-suite-results.spec.md`: CIS-B5, CIS-B6, CIS-B13, CIS-B27, CIS-B28 (when the source answers and what is left to end); does not state how a job's log is asked for
- `tempergraph.commands.json`: `test_file_failures` names the form (`^(?:FAILED|ERROR) ([^\s:]+\.py(?:::.+?)?)(?: - |$)`) and the count pattern
- `.github/ci-suite-source.py` (`job_log`, `names_in`): uses `run view --job --log`; `names_in` keeps the text after the last tab only and checks `/` and `..` in the file part only
- `docs/tasks/s6.handoff.md`: records that the CIS behaviours numbered 20, 25 and 26 moved with their ids "and rewritten"

## Architectural behaviours

- EWB-B2: meets. The change is repository tooling and holds no identifier a package declares; the program reads `names` and `pattern` from the file of commands.
- PNT-B1: meets. No package text is touched.

## Uncertainties

- U1 existing behaviour: which ids did `s6` change in meaning (the CIS behaviours numbered 20, 25 and 26 moved and rewritten; CIS-B5, CIS-B6, CIS-B8 to CIS-B13, CIS-B23 reworded), so that criterion 4 retires them and gives new ids to their present rules. Shapes which behaviours are retired and written new. Route: code
- U2 limits: the two bounds (length of an id, lines in an answer) that the spec must state. Detail the plan can settle. Route: plan

## Gaps

- G1 spec update: a failed job's log is asked for once that job has ended, also while its run works, and is read in the host's line format with a tab in a message. Owner capability `plugins/tempergraph/docs/specs/ci-suite-answer-text.spec.md` (CSA-B2, CSA-B4 state the prefix and one request, not the run in progress or the tab). Searched the specs for "in progress", "tab", "still works": nothing in that sense. Findable
- G2 spec update: a test id holds only test parts and parameters with no whitespace, no absolute or home path and no `..` part, is bounded in length, and the answer holds at most a number of such lines; an id that breaks this names no test. Owner capability `plugins/tempergraph/docs/specs/ci-suite-answer-text.spec.md` (CSA-B1 and the CIS behaviour numbered 20 state only `/` and `..`). Searched for "whitespace", "length", "bound", "at most": nothing on ids. Findable
- G3 spec update: ids whose meaning `s6` changed are retired and their present rules take new ids. Owner capability `plugins/tempergraph/docs/specs/ci-suite-answer-text.spec.md` and `plugins/tempergraph/docs/specs/ci-suite-results.spec.md`; `spec.rule.md` says an id keeps its meaning. Searched `docs/tasks/s6.handoff.md` for the changed ids. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
