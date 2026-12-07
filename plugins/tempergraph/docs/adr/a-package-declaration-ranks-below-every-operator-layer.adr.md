# A package's declaration ranks below every layer that a person sets

## Context

No daily cap limits the loop's new issues by default, and a cap stays a setting that a person or a workflow package can set. A package states its cap in its engine manifest, and a person who runs the package must be able to replace that cap with a value of their own, in a settings file, a profile or a flag. The decision on run settings named ten fixed layers, and none of them is a rank for a value that a manifest declares.

This record replaces [`one-catalog-of-run-settings-over-fixed-layers`](one-catalog-of-run-settings-over-fixed-layers.adr.md) whole: it is the record on the same subject, the catalog of run settings and the layers a key is resolved over. It changes one part of that decision, the set of layers, which gains the rank `package`, and it restates every other part under Decision, so that it reads without the earlier record. The options that record weighed for the catalog itself, and its reasons, stay in it.

## Current state

- The owner decided that no cap is in force by default and that a person or a package can set one (the record `loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate`, point 2).
- Every overridable value is a key of one engine catalog, resolved over ten layers, layer-major, with one `settings_resolved` record for each run segment and the read-only verb `config show` (the replaced record; [RST-B16](../specs/run-settings-and-overrides.spec.md) to RST-B32).
- The layers run from `flag` to `engine`, and none of them is a package's manifest ([RST-B22](../specs/run-settings-and-overrides.spec.md); `plugins/tempergraph/engine/src/tempergraph/settings.py`, lines 39-41).
- `workflow:default` ranks above `project:defaults` and `user:defaults`, so a workflow's declared value beats a `defaults` entry of a settings file and loses to an `overrides` entry ([one catalog of run settings](one-catalog-of-run-settings-over-fixed-layers.adr.md), assumption A1).
- A workflow declares `loop_dry_run`, `daily_cap_usd` and `run_cost_cap_usd` as fields of its declaration, and the resolver reads them on `workflow:default` ([CON-B4](../specs/contracts.spec.md); `settings.py`, lines 720-722).
- A package declares the loop's options in the `improvement` object of its `tempergraph.json`, `improvement.issue_labels` ([ISS-B1](../specs/loop-issues.spec.md)) and `improvement.autonomy` ([PRP-B11](../specs/improvement-proposals.spec.md)), and the loop reads the file where it needs a key (`improve/child.py`, lines 107-116; `improve/proposals.py`, lines 75-91).
- The run setting `loop_autonomy` is combined with the declared level at the exit and is no layer over the manifest's value, so `config show` has no row for that declaration ([PRP-B31](../specs/improvement-proposals.spec.md); `improve/proposals.py`, lines 88-91).
- `config show` prints each key set above `engine` with its layer and the layers it shadows ([RST-B9](../specs/run-settings-and-overrides.spec.md), [RST-B11](../specs/run-settings-and-overrides.spec.md), [RST-B27](../specs/run-settings-and-overrides.spec.md)).

## Forces

- C1 (constraint): A value that a flag, a profile or a settings file sets, under `overrides` or under `defaults`, overrides what a package declares. Source: criterion 2 of `batch-queue/tasks/f9-no-issue-cap.md`
- C2 (constraint): `config show` shows each value in force with its layer and the layers it shadows. Source: RST-B9, RST-B11, RST-B27
- C3 (constraint): One order holds for every key. Source: RST-B1
- C4 (constraint): Every part of the replaced decision that this record does not change still holds: one catalog, layer-major resolution, validation before spend, no environment variable as a layer, one record of the values in force. Source: the replaced record; the owner's rule that a record never overrides another in part, 2026-12-04
- F1: The change to the layers is as small as it can be.
- F2: A person can tell from the layer's name that a value came from a package.

## Options considered

### A. A rank `package` between `user:defaults` and `engine` (chosen)

How it works: the resolver reads the manifest's declaration of a key whose spec says a package may declare it, and puts it on a rank of its own that sits below every layer a person can set and above the catalog's default.
For: C1, C2, C3, F2. Against: F1, the layers gain a rank and the resolver a source.

### B. The declaration on `workflow:default`

How it works: the engine reads the manifest's value into the layer that holds a workflow's declared defaults, as it reads `loop_dry_run`.
For: C2, C3, F1. Against: breaks C1, because a `defaults` entry of a settings file ranks below `workflow:default` and would lose to the package; F2, the layer's name no longer says where a value came from.

### C. A value combined at the point of use

How it works: the loop reads the manifest and the setting and takes the setting when one is set, as it does for the autonomy level.
For: C1, F1. Against: breaks C2, because `config show` has no row for the declaration and shows no cap while one is in force; and C3, because the manifest's value follows a rule of its own.

## Decision

We will take option A. A value that a package's manifest declares for a key whose spec names the declaration sits on a rank `package`, below `user:defaults` and above `engine`. The first such key is the issue cap ([ICAP-B16](../specs/loop-issue-cap.spec.md)), and [RST-B22](../specs/run-settings-and-overrides.spec.md) lists the rank.

The decision on run settings, whole, with that rank in it:

1. Every overridable value is a key in one engine catalog, `<scope>.<name>`, with a type, a range, the scopes it applies to and an engine default (unchanged).
2. Every key is resolved over the same eleven layers, highest first: flags (the options of an orchestration and of a batch included), chosen profiles, the project file's overrides, the user file's overrides, the per-unit values of a workflow-declared switch arm while the arm is in force, the unit's own workflow field, the workflow default, the project file's defaults, the user file's defaults, a package's declaration (new: the rank `package`), the engine default ([RST-B22, RST-B23](../specs/run-settings-and-overrides.spec.md)). The ten other layers and their order are unchanged.
3. Resolution is layer-major, and inside a layer the narrowest scope wins (unchanged).
4. Workflows may declare typed settings and named profiles (unchanged). A profile is used whole and never merged across files, so it means the same values wherever it is found first (RST-B24).
5. One `settings_resolved` record for each run segment and the read-only verb `config show` carry every value with its source (unchanged), the rank `package` among the sources.
6. An override that names a missing unit, a key that is not for the unit's kind or a value out of range is refused before spend (unchanged; RST-B32).
7. An environment variable is never a layer, a free-form map of dotted paths into the workflow is not accepted, and a file committed in the repository is not a layer, so a pull request cannot raise an operator's caps (unchanged; [EXI-B16](../specs/executor-interface.spec.md)).
8. An operator's file beats the workflow's own value where it says `overrides` and sits below it where it says `defaults` (unchanged). A package's declaration sits below both.

## Decision rationale

- C1 is met: the rank is below every layer that a flag, a profile or a settings file sets.
- C2 is met: the value shows as a row with the layer `package` and the manifest key as its `ref`, and an operator's value shows it as shadowed.
- C3 is met: the key resolves in the order of every other key, with one more rank.
- C4 is met: points 1 to 8 of the decision restate the replaced record's decision, its rejected options and its assumptions A1 to A3, with one rank added and nothing else changed.
- F1 is given up in part: one rank is added to the layers and one source to the resolver, which is less than a second order for one key.
- F2 is met: the layer's name is `package`, and `workflow:default` keeps the values of the workflow's own declaration.

## Consequences

- A package's cap shows in `config show` and in `settings_resolved` with its own layer, and any value a person sets replaces it.
- The layers are eleven, where the replaced record named ten, and a later key that a package may declare takes the same rank.
- As before: the earlier flags are spellings of `--set`, and the docs and tests generated from the catalog must stay in step with it ([CLI-AC7](../specs/engine-cli.spec.md)); every variation of a workflow's configuration that a person may change has one spelling and one order, and the improvement loop can tell an operator's override from a workflow's own value.
- A reader meets two kinds of declared value with two ranks: a workflow's fields, which a `defaults` entry loses to, and a package's manifest, which a `defaults` entry beats.

## Risks

- A person takes `package` for `workflow:default` and expects a `defaults` entry to lose to it. Limited by: the layer's name differs and `config show` prints the winning layer and every shadowed one. Noticed by: a report that a `defaults` entry took effect over a declared value.
- A key goes onto the rank with no spec that names it. Limited by: RST-B22 and the spec of each key say what a package may declare. Noticed by: a `package` row for a key that no spec names.

- As before: the layer-major order surprises an operator whose user file overrides a step's declared value. Limited by: `config show` prints the winning layer and every shadowed one. Noticed by: a report that a file's value took effect over a unit's own.

## Assumptions

- A1: The `improvement` object of `tempergraph.json` is where a package author looks for the loop's options. Check: the specs that name `improvement.*` keys, ISS-B1 and PRP-B11. If wrong: ICAP-B16 and PKG-B13 name another place and the rank stays.
- A2: The resolver can read a package's manifest wherever it resolves, `config show` included. Check: the resolver receives a workflow that holds its package's folder (`plugins/tempergraph/engine/src/tempergraph/contracts.py`, line 565). If wrong: the loader copies the declaration into the workflow it hands over.

## Revisit when

A team needs a shared settings file in the repository, or an organisation needs a managed ceiling above flags (the open questions of the settings spec)
A second run key accepts a declaration in a package's `tempergraph.json`
A person who runs a package asks for its declared value to outrank a `defaults` entry of a settings file
