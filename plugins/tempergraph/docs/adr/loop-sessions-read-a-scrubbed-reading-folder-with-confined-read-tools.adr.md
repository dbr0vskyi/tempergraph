# Loop sessions read a scrubbed reading folder with confined read tools

## Context

The owner (2026-11-30, #299): the loop's sessions and the judges get the tools to read what they need, and no character cut decides what they see. The self-improvement loop is one of the most important parts of the system.

This record replaces [ADR `the-reviewer-is-tool-less-and-reads-a-condensed-datamarked-view`](the-reviewer-is-tool-less-and-reads-a-condensed-datamarked-view.adr.md). That record gave the session reviewer no tools, to keep injected text in a session log from steering a reviewer that has tools.

## Current state

- The session reviewer and the artifact lens launch with no tools ([SRV-B18](../specs/session-review.spec.md)). They read pasted views (`improve/review.py`, `improve/artifact.py`) cut at fixed sizes: the prompt at 12,000 characters, turn text at 600, error tails at 400, the request at 12,000 and standards at 20,000. Tool output is left out, and the earliest turns or the longest diff files are dropped to fit 60,000 tokens (`improve/review.py`, `improve/artifact.py`; [SRV-B17, SRV-B18](../specs/session-review.spec.md), [ALN-B5, ALN-B6](../specs/artifact-lens.spec.md); research `how-loop-sessions-and-judges-get-their-material` F2, F3).
- The cause analysis reads the package (and the engine source for an engine-side cluster) through read roots, not the runs ([CAN-B5, CAN-B20](../specs/cause-analysis.spec.md)). The proposer gets its notes pasted with no cap (`improve/proposals.py`, `_observations_block`).
- Judge launches send a pathless `Read,Grep,Glob` allow rule that admits every path on the machine (`executors/claude.py`, `judge_argv`; research F8; #300).
- [SEC-B11](../specs/security.spec.md) says a model that reads session content gets no tools.

## Forces

- C1 (constraint): no unscrubbed session content and no file outside the run's material reaches a loop session. Source: [SEC-B9](../specs/security.spec.md), [SEC-B11](../specs/security.spec.md)
- C2 (constraint): a loop session cannot write, run a command, reach the network or an MCP server. Source: SEC-B11, [CAN-B5](../specs/cause-analysis.spec.md)
- C3 (constraint): a loop observation files nothing on a model's word alone. Source: [ADR `review-observations-are-candidates-corroborated-before-they-file`](review-observations-are-candidates-corroborated-before-they-file.adr.md)
- F1: the session sees all of what it is asked about. Fixed cuts hide a large share of the evidence (about 45% of a discovery prompt).
- F2: injected text in the material has as little effect as possible.
- F3: cost per session stays bounded and predictable.
- F4: one mechanism serves the reviewer, the lens, the analysis, the proposer and the judges.
- F5: it works on the executors the engine supports, or degrades to today's behaviour.

## Options considered

### A. Keep the pasted views and raise the cuts

How it works: raise or drop `INTENT_CHARS` and the other cuts, keep no tools, and rely on the token cap.
For: no injection surface beyond today's (F2); cheapest change (F3). Against: the cap still decides what is seen in a long session, and tool output and diffs stay out (F1). The analysis and proposer gain nothing (F4).

### B. A reading folder of scrubbed copies, read with read-only tools held to it

How it works: the engine writes the run material a session needs (whole prompt, whole turn text, scrubbed tool output, check output, diff, standards, notes) as files with data marks and an index, under the run's evidence. The session's working folder is that folder, and other roots are added only by path rule. It gets `Read`, `Grep` and `Glob` and nothing else, plus a money cap and the timeout. Its prompt holds the brief, the index and the answer schema.
For: whole material (F1); reads cannot leave the folder, which is shown on the installed CLI (research F8), so injection can only change which in-scope files are opened (F2); a money cap bounds cost (F3); one builder and one launch serve every session (F4); an executor that cannot confine reads falls back to the pasted view (F5). Against: more turns per review, cost not measured (F3).

### C. Read tools over the raw run folder

How it works: the session gets read tools over `runs/<workflow>/<task>/` as written.
Against: breaks C1, because `raw.jsonl` is verbatim and unscrubbed.

### D. Two models: a quarantined reader summarises, a tool-less judge decides

How it works: one tool-less session condenses the raw material, and a second one reasons over the summary.
For: strong isolation (F2). Against: doubles sessions (F3); the summary is a new cut chosen by a model (F1).

## Decision

We will build option B: a reading folder of whole, scrubbed, marked copies, read with `Read`, `Grep` and `Glob` held to that folder and named roots, with a money cap per session in place of fixed cuts.

- The session reviewer (#302), the artifact lens (#124), the cause analysis (#278), the proposer and the proposal judge (#283) and the friction judge (#300) read through it.
- Gate judges keep their workspace and gain the attempt's evidence folder as a read root (#303).
- Every judge launch loses its pathless allow rule (#300).
- The whole-prompt fix (#304) ships first, on today's view.

Behaviours: SRV-B17, SRV-B18, SEC-B11, ECC-B10, CAN-B7 and ALN-B5 to ALN-B7 change in the issues named; the folder itself is specified under #301.

## Decision rationale

| Force | Answer |
|---|---|
| C1 | Met: the folder holds scrubbed copies only; `raw.jsonl` is never a root |
| C2 | Met: three read tools, no others, no setting source, strict MCP config |
| C3 | Met: the citation check and corroboration stay as they are |
| F1 | Met: nothing is cut to a fixed size; the money cap decides how much is read, and the session chooses what |
| F2 | Mostly met: reads cannot leave the folder; an injected instruction can still steer which in-scope files are opened and what is answered, as it could already steer the answer |
| F3 | Given up in part: a review costs more turns; the cap bounds it, and #302 measures it before the cap is fixed |
| F4 | Met: one builder, one launch shape |
| F5 | Met on `claude` (probed); other executors fall back to the pasted view until shown to confine reads |

## Consequences

- The reviewer can check an observation against the tool output and the whole prompt, and the lens against the whole diff.
- The analysis and the proposer read the runs they explain, not a pasted bundle.
- Every loop session's input is a folder on disk that a person can open after the fact, beside the session's record of what it opened.
- Review cost per session rises by an amount not yet known.
- SEC-B11 changes from "no tools" to "confined read tools over scrubbed copies".

## Risks

- A confinement that a CLI version stops enforcing. Limited by: no pathless rule is ever sent, and the working folder holds only scrubbed copies. Noticed by: the live probe row (#301) run on each CLI version move.
- A secret the pattern scrubber misses reaches a session. Limited by: only the same provider that produced the session reads it (SRV-B18), and the answer's free text stays local. Noticed by: the scrubber's own tests; the same risk exists in today's view.
- Review cost grows past the daily loop cap. Limited by: the per-session money cap and the stable-mode session cap (SRV-B21). Noticed by: `report --loop`.

## Assumptions

- A1: `--permission-mode dontAsk` with only path rules refuses Read, Grep and Glob outside the working folder and the named roots on every CLI version the engine supports. Check: the live probe row of #301 on each version. If wrong: a session could read the machine, as judges can today.
- A2: an index plus files costs less than pasting the same material whole. Check: the before and after comparison of #302. If wrong: raise the cap or paste the parts every review opens.

## Revisit when

Claude Code version reaches 3.0.0
Issue #302 is closed
