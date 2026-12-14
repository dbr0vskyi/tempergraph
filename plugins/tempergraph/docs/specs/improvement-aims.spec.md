# Improvement aims

## Purpose

What a workflow tells the self-improvement loop it is aiming for, so that the loop can measure against the author's figures instead of the engine's own defaults: per-run targets, a one-line purpose and a cost share per unit, and the places where the target repository declares its boundaries. The block `improvement.aims` of the engine manifest `tempergraph.json` ([PKG-B13](workflow-package.spec.md)) is optional in every part; a workflow that declares none runs and improves as if the block did not exist. The cost lens reads the targets ([SIL-B10](self-improvement.spec.md)), the session reviewer reads each unit's purpose and share ([SRV-B52](review-unit-declaration.spec.md)), and the artifact reviewer reads the boundaries ([ALN-B3](artifact-review-view.spec.md)).

## Depends on

- `workflow-package.spec.md`: the engine manifest (PKG-B13)
- `self-improvement.spec.md`: the cost lens (SIL-B10)
- `review-unit-declaration.spec.md`: the part of a session's view that says what its unit serves (SRV-B52)
- `artifact-review-view.spec.md`: the artifact reviewer's view (ALN-B3)
- `improvement-data.spec.md`: a figure printed beside its provenance (IMD-B23)
- `run-outcome.spec.md`: the outcome met rate (OUT-B19)
- `supervision-metrics.spec.md`: touches counted per resume (SUP-B3)
- `engine-cli.spec.md`: the warnings of `run --check` (CLI-B1)

## Behaviours

### AIM-B1 The block's fields

WHEN `tempergraph.json` declares `improvement.aims` THE engine SHALL read, each optional, `targets` with `cost_usd`, `wall_minutes` and `touches` (numbers of 0 or more, per run) and `met_share` (a number from 0 to 1, the share of runs whose outcome is met), `units` mapping a unit name to `purpose` (one line of at most 200 characters) and `cost_share` (a number above 0 and at most 1, the unit's share of a run's cost), and `invariants` (a list of glob patterns relative to the target repository, with no absolute pattern and no `..`).

- GIVEN a block with only `targets.cost_usd` 4 WHEN the manifest is read THEN the cost target is 4 and every other aim is undeclared
- GIVEN no `improvement.aims` WHEN the manifest is read THEN no aim is declared

### AIM-B2 A field the block does not know is an error with its path

WHEN `improvement.aims` holds a key that AIM-B1 does not name, or a value of the wrong kind or out of its range THE engine SHALL refuse the manifest with the error `manifest-field-invalid` whose message names the field's full path in `tempergraph.json`.

- GIVEN `improvement.aims.targets.cost` WHEN the manifest is read THEN the error names `improvement.aims.targets.cost` as unknown
- GIVEN `improvement.aims.units.a.cost_share` of 1.5 WHEN the manifest is read THEN the error names `improvement.aims.units.a.cost_share`

### AIM-B3 A declared run target is a cost finding

WHEN the cost lens runs over its window ([SIL-B10](self-improvement.spec.md)) for a workflow that declares `targets.cost_usd` or `targets.wall_minutes` THE engine SHALL record the finding `run_over_target` or `wall_over_target` when the window's mean per run is above the target, the cost finding's monthly saving being the mean's excess over the target times the window's runs scaled to 30 days.

- GIVEN a cost target of 1.00 USD and five runs of the window costing 1.50 USD each over 30 days WHEN the cost lens runs THEN it records `run_over_target` with a monthly saving of 2.50 USD
- GIVEN the same runs and a cost target of 2.00 USD WHEN the cost lens runs THEN no finding is `run_over_target`

### AIM-B4 A unit above its declared cost share is a finding

WHEN the cost lens runs for a workflow that declares `units.<unit>.cost_share` THE engine SHALL record the finding `unit_over_share` on that unit when its share of the window's cost is above the declared share, the monthly saving being the excess share times the window's cost scaled to 30 days.

- GIVEN a unit declared at 0.30 that took 0.60 of a window's cost of 10 USD over 30 days WHEN the cost lens runs THEN it records `unit_over_share` on that unit with a monthly saving of 3.00 USD
- GIVEN a unit declared at 0.70 that took 0.60 WHEN the cost lens runs THEN no finding names that unit as over its share

### AIM-B5 A finding says which figure decided it

WHEN the cost lens records a finding THE engine SHALL give it a `provenance`: `declared`, with the field's path in `tempergraph.json` and its value, for a finding a declared aim decided, and `default_no_data` with the names of the engine's parameters for any other ([IMD-B23](improvement-data.spec.md)).

- GIVEN a `unit_over_share` finding WHEN it is read THEN its provenance is `declared` with the path `improvement.aims.units.<unit>.cost_share` and the declared value
- GIVEN a `repeat_share` finding WHEN it is read THEN its provenance is `default_no_data` with the parameter names it used

### AIM-B6 A unit's purpose and share reach the session reviewer

WHEN the view of a session is built for a unit that declares a `purpose` or a `cost_share` THE engine SHALL put them first in the part of [SRV-B52](review-unit-declaration.spec.md), datamarked and fenced, the part existing for such a unit even when it has no intermediate outcome.

- GIVEN a unit declared with the purpose "Turn the request into a plan" and no intermediate outcome WHEN a session of it is reviewed THEN the view's part holds the purpose and the share
- GIVEN a workflow with no `improvement.aims` WHEN a session is reviewed THEN the part holds no purpose and no share

### AIM-B7 The invariant globs reach the artifact reviewer

WHEN the artifact review's view is built for a workflow that declares `invariants` THE engine SHALL add a part, datamarked and fenced, that says the target repository declares its boundaries in the files these patterns match and lists each pattern with the paths of the files it matches in the repository that holds the run's state root, relative to it, at most 50 in all.

- GIVEN the pattern `docs/adr/*.adr.md` and a repository with two decision records WHEN the view is built THEN the part lists the pattern and the two paths
- GIVEN a workflow that declares no invariants WHEN the view is built THEN it holds no such part

### AIM-B8 A pattern that matches nothing is a warning

WHEN `run --check` ([CLI-B1](engine-cli.spec.md)) runs in a repository for a workflow whose `invariants` hold a pattern that matches no file of that repository THE engine SHALL add the warning `aims_invariant_unmatched` that names the pattern.

- GIVEN the pattern `docs/specs/*.spec.md` in a repository with no such file WHEN `run --check` runs THEN its warnings hold `aims_invariant_unmatched` naming the pattern
- GIVEN a pattern that matches one file WHEN `run --check` runs THEN no such warning is given

### AIM-B9 A target no recent run came under is a warning

WHEN `run --check` runs for a workflow that declares a target and the state root holds at least one finished run of the workflow in the last 30 days THE engine SHALL add the warning `aims_target_stale` for each of `cost_usd`, `wall_minutes` and `touches` that no such run came under or met, and for `met_share` when the share of those runs that reached the outcome gate with a met verdict ([OUT-B19](run-outcome.spec.md)) is under it, touches being counted as [SUP-B3](supervision-metrics.spec.md) counts rescue and steer touches.

- GIVEN a cost target of 1.00 USD and three runs in the last 30 days that each cost 2.00 USD WHEN `run --check` runs THEN its warnings hold `aims_target_stale` naming `cost_usd`
- GIVEN the same target and one of those runs costing 0.80 USD WHEN `run --check` runs THEN no warning names `cost_usd`
- GIVEN a workflow with no finished run in the last 30 days WHEN `run --check` runs THEN no warning is `aims_target_stale`

## Acceptance criteria

- AIM-AC1 (AIM-B1, AIM-B2): A fixture package with every field of the block loads with those aims; one with no block loads with none; one with an unknown key in each object of the block, a `cost_share` of 1.5, a `met_share` of 2 or an invariant with `..` is refused with `manifest-field-invalid` naming the field's path
- AIM-AC2 (AIM-B3, AIM-B4, AIM-B5): Fixture runs of an engine fixture workflow that declares a cost target, a wall target and a unit's cost share below what the runs spent give the cost lens's findings `run_over_target`, `wall_over_target` and `unit_over_share` with provenance `declared`, the field's path and its value; the same runs with no block give none of them, and every finding of the lens carries a provenance
- AIM-AC3 (AIM-B6): The reviewer prompt of a fixture review of a unit that declares a purpose and a cost share holds both inside the fenced, datamarked part; a fixture workflow with no block gives a prompt with neither
- AIM-AC4 (AIM-B7): The artifact view of a fixture run of a workflow that declares invariant patterns lists each pattern with the files it matches in the run's repository inside a fenced, datamarked part; a workflow with no patterns gives a view with no such part
- AIM-AC5 (AIM-B8, AIM-B9): `run --check` of a fixture workflow warns `aims_invariant_unmatched` for a pattern that matches nothing and `aims_target_stale` for a cost target under every recent fixture run, and gives neither for a matching pattern, a target a run came under, or a workflow with no block
