# Review: h2c

## Findings

1. `plugins/tempergraph/engine/src/tempergraph/run/runner.py:460` not blocking: `shape =diagram_model(spec)["digest"]` lacks the space after `=` (ruff E225 when preview rules are on); the line was only touched by this change.
2. `plugins/tempergraph/engine/src/tempergraph/run/continuation.py:147` not blocking: a relative request-file path is resolved against the cwd of the `resume` or `rerun` call, while the start digested it against the cwd of the start. A call from another directory reads another file or none, so it refuses wrongly or lets a changed file through, because an unreadable file counts as unchanged.
3. `plugins/tempergraph/engine/src/tempergraph/cli/main.py:155` not blocking: `run --reason` without `--continues` is accepted and ignored with no message, although the help text says it is for `--continues`.
