# Route arm share

## Purpose

How often each arm of each route and switch is taken across the runs of one workflow version, and the loop's rule that shows a person an arm that is rarely reached. A route taken as designed is no fault, so a lane that runs almost never makes no friction finding; counting the arms from the route records ([OBS-B8](observability-and-cost.spec.md)) tells a lane that is rarely needed from one that is rarely reachable, and the finding asks for a measurement, never a removal. Operators who read `report` and workflow authors who read the loop's issues depend on it.

## Depends on

- `observability-and-cost.spec.md`: the route record with its alternatives (OBS-B8)
- `loop-cost-rules.spec.md`: the cost lens's turn and the filing path of its findings (LCR-B1, LCR-B5, LCR-B6)

## Behaviours

### RAS-B1 The report gives each arm's share per workflow version

WHEN an operator runs `report` THE engine SHALL print, and `--json` SHALL give under `route_share`, for each workflow version and each route or switch unit, the runs whose records hold a pick of that unit and, for each arm, the runs that took it (the arm of the unit's first pick in the run), its share of those runs and the mean cost of those runs where their sessions are priced.

- GIVEN twenty runs of a version of which two took arm `c` and eighteen arm `b` WHEN `report` runs THEN the route's line gives `c` 2 of 20 at a share of 0.1 and `b` 18 of 20 at 0.9, each with its cost per run
- GIVEN three runs that all took `b` of a route whose records name `c` as an alternative WHEN `report` runs THEN `c` is listed with no runs and no cost

### RAS-B2 A run recorded without alternatives leaves the arm set unknown

WHEN a route's runs include one whose route record names no `alternatives` THE engine SHALL list the arms the runs took and named and mark the route's arm set `unknown`, so an arm no run took is never read as absent.

- GIVEN a run recorded before route records named their alternatives and one recorded after WHEN the share is read THEN both runs count and the route says its other arms are unknown

### RAS-B3 Share is counted per run

WHEN a run picks on the same route unit more than once THE engine SHALL count the run once, for the arm of its first pick.

- GIVEN a run whose route unit picked `b` and, on a later visit, `c` WHEN the share is read THEN the run counts once, for `b`

### RAS-B4 A rare arm is a finding for a person

WHEN the cost lens's turn comes ([LCR-B1](loop-cost-rules.spec.md)) and a route unit has a pick in at least `route.min_runs` (20) of the version's last `route.recent_runs` (50) runs THE loop SHALL make one finding `route_rare_arm:<arm>` on the unit for each arm taken in a share below `route.rare_share` (0.1) of those runs, with every arm's share and cost per run as figures and a remedy, kept on the finding, that says the share may be right and asks for a measurement and not a removal (the issue's remedy line follows [LRR-B1](loop-remedy-rules.spec.md)).

- GIVEN twenty runs of which one took arm `c` WHEN the lens runs THEN one finding `route_rare_arm:c` gives the shares 0.05 and 0.95 and each arm's cost per run
- GIVEN nineteen runs of which one took `c`, or twenty of which two took `c` WHEN the lens runs THEN no finding is made

### RAS-B5 A rare-arm finding files through the loop's filing path

WHEN a rare-arm finding is made THE loop SHALL record and file it as a finding of the cost rules ([LCR-B5, LCR-B6](loop-cost-rules.spec.md)), one issue per arm and a "seen again" comment at a later turn.

- GIVEN a rare-arm finding and a code host with no issue of its cause WHEN the loop child ends THEN one issue holds the shares and the costs per run

## Acceptance criteria

- RAS-AC1 (RAS-B3): A fixture run that picks on a route unit twice counts once in the share, for its first arm
- RAS-AC2 (RAS-B1): `report` and `report --json` over twenty fixture runs of an engine fixture workflow with a two-arm route give each arm's runs, share and cost per run for the version and the unit, and list an arm no run took with no runs
- RAS-AC3 (RAS-B2): Route records without `alternatives` beside records with them count every run and mark the arm set `unknown`
- RAS-AC4 (RAS-B4, RAS-B5): Against a fake code host, the loop child at the twentieth of twenty fixture runs of which one took the rare arm records one `route_rare_arm` finding with every arm's share and cost per run and opens one issue that holds them and says the share may be right; nineteen runs, or a share of exactly 0.1, give no finding
- RAS-AC5 (RAS-B4): `route.min_runs`, `route.rare_share` and `route.recent_runs` are parameters with provenance `default_no_data`
