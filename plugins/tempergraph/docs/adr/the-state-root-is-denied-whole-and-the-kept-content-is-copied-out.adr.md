# A session in place is denied the whole state root and reads its kept content from a copy

Stands beside [`a-thread-keeps-the-package-content-it-started-on`](a-thread-keeps-the-package-content-it-started-on.adr.md): the kept content stays where that record puts it; this record decides how a session in place reads it.

Stands beside [`judge-isolation-per-executor`](judge-isolation-per-executor.adr.md): `denies_judge_paths` is declared per executor as that record decides; this record decides what `claude`'s launch sends for it.

Status: accepted.

## Context

A session on `claude` that works in a folder holding the state root reaches every run's records through its allow rule `Read(./**)` unless its launch denies them ([GRD-B16](../specs/independence-guard.spec.md), [WSP-B25](../specs/workspace-and-concurrency.spec.md)). The content a thread keeps lies inside the state root and a session must still read it ([GRD-B11](../specs/independence-guard.spec.md), [ECC-B7](../specs/executor-claude-code.spec.md)). The CLI lets a deny rule beat an allow rule, so one folder cannot be denied as a whole and opened for one path inside it. A rule for each entry present at the launch leaves a run folder made while the session runs readable. This record decides how the launch covers entries made later. It replaces none and stands beside two accepted records, named above.

## Current state

- The launch sends one `Read` deny rule for the whole state root when the working folder holds it strictly inside, and names no folder inside the state root but the plugin folder of the judge's own thread (`plugins/tempergraph/engine/src/tempergraph/executors/claude.py`, `state_deny_rules` and `_judge_folders`).
- The rules go into the one `--disallowedTools` value, and a read rule has the form `Read(/<abs>/**)` (`plugins/tempergraph/engine/src/tempergraph/executors/claude.py`, `read_rule`, `judge_argv` and `step_argv`).
- The content a thread keeps is the folder `content/<workflow>/` of the run's folder under the state root, made by a copy of the package's inventory files ([LOS-B8](../specs/local-observability-store.spec.md), `plugins/tempergraph/engine/src/tempergraph/package/held.py`, lines 25-31, 34-48 and 113-115).
- A step's request and a gate judge's request name that held folder as their plugin folder (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py`, lines 266-280 and 812-818).
- The engine already makes a folder for one session and removes it on every exit path, as it does the judge's private MCP config (`plugins/tempergraph/engine/src/tempergraph/executors/mcpconfig.py`, lines 10-12; [WSP-B5](../specs/workspace-and-concurrency.spec.md)).
- The CLI evaluates deny, then ask, then allow and takes the first match, an allow rule cannot carve an exception out of a deny rule, a `!` carve-out cannot reopen a file inside a directory that a rule blocks as a whole, a `Read` deny reaches Grep and Glob on a best-effort basis, and a shell command can still read a file it does not name ([Claude Code permissions](https://code.claude.com/docs/en/permissions)).
- The table of `claude` versions lists 2.1.329 to 2.1.332 for its other facts and 2.1.358, the version of the probe of 2026-12-28, under `judge_reach_recorded` (`plugins/tempergraph/engine/src/tempergraph/data/executor_compat.json`).

## Forces

- C1 (constraint): a session in a folder that holds the state root reads, searches and lists no path inside it, one made after the session started included. Source: criterion 1 of the task and [GRD-B16](../specs/independence-guard.spec.md)
- C2 (constraint): no read a session needs is lost, the content its thread keeps included. Source: criteria 2 and 6 of the task and the skill scenario of [ECC-B7](../specs/executor-claude-code.spec.md)
- C3 (constraint): the launch's own argv holds the rule. Source: criterion 3 of the task and [ECC-B2](../specs/executor-claude-code.spec.md)
- F1: a name the engine does not know in the state root is denied too, so the rule fails closed
- F2: the rule reads the same on every recorded version, with no syntax that only a later version reads
- F3: the argv does not grow with the number of runs in the store
- F4: little work for each launch and little code to keep

## Options considered

### A. Deny each entry present at the launch

How it works: one `Read` deny rule for each entry of the state root, and of each folder on the way to the kept content, that is not on that way, as a build of one rule for each entry would.
For: F2, F4 (built). Against: breaks C1, since an entry made later has no rule; F1; F3.

### B. Deny every child on the way by wildcard and carve the way out with `!`

How it works: at each level on the way to the kept content a rule `*` denies every child and a `!` rule carves the child on the way out, so later entries are denied and the kept folder stays open.
For: C1, C2, F3. Against: F2, as no recorded probe covers a `!` carve-out (`plugins/tempergraph/engine/src/tempergraph/data/executor_compat.json`, line 9) and it cannot reopen what a rule blocks as a whole, so each version needs its own probe.

### C. Deny the record folders by name and leave the rest open

How it works: patterns for the folders [LOS-B8](../specs/local-observability-store.spec.md) and [LOS-B9](../specs/local-observability-store.spec.md) name (`sessions`, `evidence`, `answers` and so on) under every run, leaving `content` readable.
For: C2, F2, F3. Against: breaks C1 for every entry the list does not name and for another thread's kept content; F1.

### D. Deny the whole state root and give the kept content from a copy outside it

How it works: one `Read` deny rule covers the whole state root, and a session whose request names the kept content gets a copy made for it in a folder outside the state root, named as its plugin folder and removed when it ends.
For: C1, C2, C3, F1, F2, F3. Against: F4, as each launch copies the content and removes the copy.

### E. Keep the thread's content outside the state root

How it works: a thread's content lives in a folder outside the state root from its start, so no rule has to leave it open.
For: C1, C2, C3, F1, F2, F3. Against: F4, as the place of every thread's content, its removal and the threads that hold content already all change.

## Decision

We will deny a session in a folder that holds the state root the whole state root with one rule, and give it the content its thread keeps as a copy made for it outside the state root and removed when the session ends (option D).

## Decision rationale

- C1: met. One pattern is matched against each call's path when the call is made, so a path made later is covered.
- C2: met. The copy holds the files the thread keeps, so a read of a reference file of the plugin succeeds.
- C3: met. The rule is one value in the launch's `--disallowedTools`.
- F1: met. Nothing in the state root is named, so nothing in it is left open.
- F2: met. The rule has the form the engine already sends for its read rules.
- F3: met. The argv holds one rule whatever the store holds.
- F4: given up. A launch copies the package content and removes the copy, which a model session costs far more than and which follows the private config's lifecycle. Option E costs more, and options A to C do not meet C1.

## Consequences

- The launch's deny set is one rule, whatever the store holds.
- The rule governs the file tools. A command a session is granted can open a file the rule does not name: a step with a shell ([WSP-B25](../specs/workspace-and-concurrency.spec.md)) and a judge whose views hold a command tool ([GRD-B16](../specs/independence-guard.spec.md)); the shipped packages grant their judges none.
- A launch whose request names kept content in a folder holding the state root makes and removes a copy, for a judge and for a step.
- A step in place loads its plugin from the copy, so a path its skills name as the plugin root is the copy's.
- The live row of [GRD-AC16](../specs/independence-guard.spec.md) shows the one rule, a folder made after the launch and a read of the copy.

## Risks

- The folder of the copy cannot be read by the session on a machine whose temp folder is sandboxed. Limited by: the live check reads a file of the copy, so a pass is recorded only where it can be read. Noticed by: a refused read of the plugin's file in the live check, or a grade marked unread.
- A copy is left behind after a crash. Limited by: removal on every exit path, as for the private config. Noticed by: a leftover folder in the copy's parent.
- A later CLI version matches the rule differently. Limited by: the warning for a version the live check was not recorded on ([GRD-B18](../specs/independence-guard.spec.md)). Noticed by: that warning at preflight.

## Assumptions

- A1: a `Read` deny rule with a `**` pattern is matched against each call's path when it is made, so it covers a path made after the launch. Check: the live check of [GRD-AC16](../specs/independence-guard.spec.md) makes a run folder after the launch. If wrong: the rule covers only what existed at launch and option B or E is taken
- A2: a plugin loaded and read from a copy behaves as it does from the kept folder. Check: [GRD-AC19](../specs/independence-guard.spec.md) and [WSP-AC36](../specs/workspace-and-concurrency.spec.md) read a file of the copy. If wrong: a plugin that names its own folder by a stored path fails in place
- A3: the files a thread keeps hold no record of any run, as the copy takes only the package's inventory files (`plugins/tempergraph/engine/src/tempergraph/package/held.py`, lines 34-48). Check: the inventory of a package. If wrong: a copy outside the state root hands a session a record

## Revisit when

A Claude Code version fails the live check `L-46`, or the folder of the copy cannot be read by a session on a machine where the engine can read it
