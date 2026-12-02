## Examples

```sh
tempergraph wait <thread>                   # block until the run ends or pauses
tempergraph wait <thread> <thread> --any    # block until the first of them ends or pauses
```

`wait` also returns when a running thread records a new gate verdict; `wait --any` returns only when a thread pauses or ends. Use it instead of polling a run's files or logs.
