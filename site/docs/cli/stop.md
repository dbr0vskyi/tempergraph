## Examples

```sh
tempergraph stop <thread>         # drain: stop after the current step
tempergraph stop <thread> --now   # stop now
```

A stopped thread shows in `tempergraph status` as `unfinished` with its resume command, and `tempergraph resume <workflow> <thread>` with no `--decision` continues it.
