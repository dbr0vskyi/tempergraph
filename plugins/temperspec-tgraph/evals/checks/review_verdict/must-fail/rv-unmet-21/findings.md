# Review: TASK-51

## Findings

1. `diagram/chart.json:4` blocking: `outline` and `design` are now ways back from the checkpoint of the `build` stage, which means two additional edges leaving that checkpoint; the new compiler test asserts one of them. In the committed chart there is still the previous digest and neither edge, and the picture rendered from it was not touched. The chart is generated and the suite compares it with the flow, so this change fails that comparison, and anyone consulting the chart sees a flow lacking the return path the task introduces. Criterion 3 is unmet. Regenerating the chart is necessary, the plan has no row for it, and that is where the omission starts.
2. `docs/research/stages-against-releases.md:18` not blocking: this note continues to claim that mapping stages refuse ways back and that nothing leads back from a build stage; both changed behaviours now say otherwise.
