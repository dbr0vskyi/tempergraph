# A deny list given by `--settings` serves the operator's own home and replaces no part of the isolated home

Stands beside [`isolated-config-home-for-antigravity`](isolated-config-home-for-antigravity.adr.md), which decides the isolated session home; this record decides what a `--settings` deny list serves.

Status: proposed. The operating agent proposes it; the owner has not decided it.

## Context

[The accepted record](isolated-config-home-for-antigravity.adr.md) rests on `agy` offering no flag that gives settings for one invocation, and says to revisit when `agy` documents per-invocation settings. The official command reference now lists `--settings`, and a proof of concept on `agy` 1.5.15 gave a deny list through it in the operator's own home (issue #86). This record decides what that flag serves. It does not replace [the accepted record](isolated-config-home-for-antigravity.adr.md): no part of that decision changes.

## Current state

- The accepted record says `agy` offers no flag to point elsewhere, puts the engine's settings, permission rules, MCP config, hook entry and credentials in a fresh owner-only session home, and says "Revisit when `agy` documents a config-directory flag or per-invocation settings" (`plugins/tempergraph/docs/adr/isolated-config-home-for-antigravity.adr.md`, Context, Decision and Revisit when).
- Issue #86 quotes the help text of `agy` 1.5.15 for `--settings`: "Settings for this session only, never saved: a JSON object of settings.json keys, inline or as a file path". The command reference page words it "Override `settings.json` keys for this session only (never saved to disk)" and the permissions page does not mention it (https://antigravity.google/docs/cli/reference and https://antigravity.google/docs/permissions.md, both read 2026-12-28, read from the pages, not observed); research row A15, read 2026-11-19, said no such flag exists (`plugins/tempergraph/docs/research/antigravity-cli-headless.rsrch.md`).
- A proof of concept on `agy` 1.5.15 (macOS, 2026-11-23) gave `{"permissions":{"deny":["write_file(<ws>/)","command(*)"]}}` through `--settings` with the operator's own home and saw writes and commands blocked; it records no run of `--settings` under a changed `HOME` (issue #86, drift point 3).
- Captures of `agy` 1.6.0 (probe of 2026-12-18) show the denies `write_file(*)`, `edit_file(*)` and `command(*)` holding in 4 of 4 runs and no deny of a path or `regex:` pattern holding (`plugins/tempergraph/engine/tests/fixtures/agy/README.md`, third table; AGC-B6, AGC-B7).
- Every command line the executor gives carries `--settings` with those deny spellings and no hook, allow rule or other key (AGC-B3 and AGC-B6 in `plugins/tempergraph/docs/specs/executor-antigravity-command.spec.md`).
- EAG-B10 puts a `permissions.deny` into the isolated home's `settings.json` and EAG-B11 describes the operator's own home (user mode), in which the executor writes nothing (`plugins/tempergraph/docs/specs/executor-antigravity.spec.md`).
- Five capabilities of isolation and enforcement (`step_allow_rules`, `restricts_judge_tools`, `enforces_step_tools`, `isolates_user_config`, `judge_mcp`) are declared false until P-AG-1 to P-AG-3 are recorded (EAG-B33; `plugins/tempergraph/engine/src/tempergraph/executors/capabilities.py`, lines 65-83), and P-AG-1 and P-AG-2 are partial (`plugins/tempergraph/docs/research/rationale-carried-from-the-engine-specs.rsrch.md`, EAG probe table).
- No source read says whether `--settings` can carry hooks (probe P-AG-11 of issue #87) or whether its `permissions` object adds to the operator's own rules or replaces them (research rows A15 and A38 of `plugins/tempergraph/docs/research/antigravity-cli-headless.rsrch.md`).

## Forces

- C1 (constraint): A session writes nothing into the operator's own configuration. Source: [the accepted record](isolated-config-home-for-antigravity.adr.md), Context
- C2 (constraint): A flag, a settings key or a rule spelling is given only as a probe observed it take effect. Source: AGC-B18 in `plugins/tempergraph/docs/specs/executor-antigravity-command.spec.md`
- C3 (constraint): No declaration of isolation or of enforcement rests on a probe that is not recorded. Source: EAG-B33 in `plugins/tempergraph/docs/specs/executor-antigravity.spec.md`
- C4 (constraint): No part of [the accepted record](isolated-config-home-for-antigravity.adr.md) is changed by this record. Source: criterion 6 of `batch-queue/tasks/ag5-the-antigravity-records-and-spec-say-what-the-tool-was-seen-to-do.md`; the decision rule says a record never overrides another in part
- F1: The deny rules of a session are stated in one place.
- F2: The deny rules hold whichever home the session runs in.
- F3: What a session relies on was seen to work as it is used.
- F4: A session in the operator's own home gets its deny rules with nothing saved there.

## Options considered

### A. The list serves the operator's own home and the isolated home is left as it is (chosen)

How it works: a session in the operator's own home gets its deny rules in `--settings`, as AGC-B3, AGC-B6 and AGC-B7 state. An isolated session keeps the `settings.json`, hook entry, MCP config and credentials of the accepted record. Whether `--settings` is also given under a changed `HOME`, and what it adds there, is decided when a probe sees it there.
For: nothing is saved in the operator's home (C1, F4); only observed spellings are given (C2); no declaration changes (C3); the accepted decision stands (C4); the one use that was seen is the one relied on (F3). Against: two places state deny rules while the isolated home is unbuilt, the flag in AGC and the home in EAG-B10 (F1); the isolated case is not claimed (F2).

### B. The list replaces the deny part of the isolated home

How it works: the isolated home's `settings.json` stops carrying `permissions.deny` and every session gets its deny rules in `--settings`.
For: one statement of the rules (F1); one way for every home (F2). Against: it changes what the accepted record's home holds, so it would have to replace that record whole (C4); the flag was not seen under a changed `HOME` (F3); the home's list holds path and secrets spellings that no probe observed to take effect through the flag (C2).

### C. The same list in the isolated home and in `--settings`

How it works: an isolated session carries the list in its home and again in its arguments.
For: the rules hold if either is read (F2). Against: two lists that can disagree for one session (F1); the use under a changed `HOME` was not seen (F3).

### D. No `--settings`

How it works: the executor gives no inline settings, and the operator's own home gets no deny rules.
For: no flag whose merge with the operator's rules is unknown (C2, F3). Against: it turns down a capability of the tool that was seen to work and that AGC-B3 already uses (F4); it leaves a session in the operator's home with no deny rule (F2).

## Decision

We will give a session's deny rules by `--settings`, as AGC-B3, AGC-B6 and AGC-B7 state, and treat that list as serving the operator's own home: it replaces no part of the isolated home, whose settings, hook entry, MCP config and credentials stay as [the accepted record](isolated-config-home-for-antigravity.adr.md) decides. We will not rely on `--settings` under a changed `HOME` until a probe sees it there, and we leave open whether `--settings` can carry hooks (probe P-AG-11 of issue #87).

## Decision rationale

- C1 is met: the flag saves nothing, so the operator's home is not written. C2 is met: the list holds the three spellings a probe observed. C3 is met: this record declares no capability true. C4 is met: option A changes no part of the accepted decision.
- F3 and F4 are met: the only use relied on is the one seen, in the operator's own home.
- F1 is given up while the isolated home is unbuilt: two places state deny rules, and no launch gives the home's list yet (EAG-B10 is not built). A later record decides the isolated case once a probe sees `--settings` under a changed `HOME`.
- F2 is given up for the isolated case until that probe: the list is claimed only where it was seen.

## Consequences

- A session in the operator's own home gets its deny rules by `--settings` and nothing is saved in that home; EAG-B11 says so.
- The work on the isolated home is not blocked: it starts from the accepted record as it is, and a probe of `--settings` under a changed `HOME` is its first check.
- Two statements of deny rules stand until that probe, one in the command spec and one in EAG-B10, and a reader of either has to know the other.

## Risks

- `--settings` replaces the operator's own `permissions` for the session instead of adding to them, so the operator's own deny rules are dropped for that session. Limited by: the executor gives deny rules only, and the session records `isolation = user`. Noticed by: a probe that runs `--settings` against a home that holds its own deny rule.
- The path deny that blocked writes on 1.5.15 and the 1.6.0 captures, in which no path deny held, disagree, and a later list adds a path spelling on the strength of the first. Limited by: AGC-B6 gives only the three spellings the 1.6.0 captures observed. Noticed by: a capture of a path deny that does not hold.
- A release changes or removes the flag. Limited by: the executor records the `agy` version with every session (EAG-B7). Noticed by: a version warning and the third table of the fixtures' README.

## Assumptions

- A1: A `--settings` given in the operator's own home saves nothing there. Check: list the home's files before and after a run. If wrong: C1 is broken and option D is reconsidered.
- A2: Under a changed `HOME` the flag works as in the operator's own home. Check: a probe of `--settings` under a changed `HOME`. If wrong: the isolated home has to keep carrying the deny list, which option A already allows.
- A3: Nothing seen on the `agy` that is installed today (1.6.4) is relied on here. Check: a live reading of 1.6.4, a later step. If wrong: the 1.6.0 captures cited under Current state are re-read against it.

## Revisit when

Issue #87 is closed
A probe of `agy` records `--settings` under a changed `HOME`
