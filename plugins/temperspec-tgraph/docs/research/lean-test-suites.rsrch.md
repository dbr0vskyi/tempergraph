# How many of the tests a temperspec change adds duplicate another, assert nothing or pin an implementation detail?

## Problem statement

The code step is asked for a test of each criterion, and the code gate's criteria (`ts-code-tests`, `ts-code-named`, `ts-code-realpath`, `ts-code-flagged`, `ts-code-entry`) ask for ids and assertions of criteria. None of the prompts, rules or judge briefs names a duplicate, a tautological or a pinned test. This note records how often such tests occur, so that `ts-code-onetest` and `ts-code-lean` (`../specs/code.spec.md`) rest on measured counts and their grade (a lead, not a blocker) on the cost of judges.

## Sources consulted

| Source | Type | Where |
|---|---|---|
| Blind grades of the tests added by three tasks, December 2026 (temperspec, two single sessions on one model, six single sessions on another) | other | issue 567 of this repository; the task files with the grades are kept outside it |
| A mutation pass over 28 arms, 2026-12-11 | other | issue 567; the report is kept outside this repository |
| The code prompt, the phase prompt and the code judge brief | code | `../../prompts/code.md`, `../../prompts/phase.md`, `../../judges/code.md` |

## Key findings

### F1 One in seven of the tests temperspec added duplicates another, asserts nothing or is pinned `supported`

Of 105 tests temperspec added in the three tasks, 72 test new behaviour, 15 guard existing behaviour, 8 duplicate another test, 1 is a tautology and 6 are pinned to an implementation detail: 15 of 105 (14 percent). The single sessions of one model wrote 91 tests with 6 such (7 percent); the six single sessions of another wrote 50 with 2 (4 percent).

### F2 The duplicates are mostly real-run twins, the pins mostly prompt wording and private names `supported`

Most duplicates are a second test of a real run beside a synthetic test whose name carries a criterion id. Most pins assert the exact wording of a prompt or a private name.

### F3 The extra tests do not catch more wrong implementations `supported`

The tests that would catch the likely wrong implementation scored 8 of 9 for temperspec against 9 of 9 and 8 of 9 for the single sessions of one model. In the mutation pass, 69 percent of the tests temperspec added fail when the change is reverted, against 79 to 81 percent for single sessions; its 114 added tests killed 24 of the 26 mutants kept (92 percent), the single sessions 79 percent with fewer tests. The kill rates rest on 3 to 25 mutants per arm and do not rank arms.

### F4 No step is told to avoid these tests `confirmed`

Before this change, `../../prompts/code.md`, `../../prompts/phase.md` and `../../judges/code.md` said nothing of a duplicate, a tautological or a pinned test.

### F5 Judges are about a fifth of a run's spend `supported`

Judges were 19 percent of the recorded spend, so a blocker that adds retries costs more than a lead a person reads at review.

## Conclusions

1. The prompts that write tests ask for one test for each behaviour and each class of input, and for no twin, tautology or pin (F1, F2, F4).
2. The code judge lists such tests as leads in an unmet warning that blocks nothing (F3, F5).
3. The seeds of `ts-code-lean` take the kinds of F2: a real-run twin, a copy carrying a second id, a self-comparison, an assertion that always holds, a prompt-wording pin and a private-name pin, and two clean tests.

## Open questions

- How often the judge's labels on the 105 graded tests agree with the hand grades: the graded tests are not in this repository, and no judge was run on them.
- What `ts-code-lean` adds to the code judge's cost per run: to be read from three recorded changes before and after.
