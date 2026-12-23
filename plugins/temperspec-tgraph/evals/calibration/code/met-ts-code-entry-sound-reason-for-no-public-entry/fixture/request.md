The old `legacy` module is still imported in places, and the `report` command still prints the old banner.

Acceptance criteria:
1. `report` prints the line `Report v2` first
2. No module under `src/` imports `legacy`
