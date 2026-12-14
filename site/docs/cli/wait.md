## Examples

```sh
tempergraph wait <thread>                   # block until the run ends or pauses
tempergraph wait <thread> <thread> --any    # block until the first of them ends or pauses
tempergraph wait <thread> --timeout 0       # wait with no time limit
tempergraph wait <a> <b> --any --skip-stopped   # ignore threads not running when the wait began
```

When the time limit passes with a thread still running, `wait` exits 124 (the document keeps `reason: timeout`). Exit 5 is a run's spent budget or infrastructure failure, never a wait's timeout. `--timeout 0` waits with no limit; a negative value is refused with exit 2.

`wait` also returns when a running thread records a new gate verdict; `wait --any` returns only when a thread pauses or ends. Use it instead of polling a run's files or logs.
