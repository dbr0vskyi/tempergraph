## Answer a pause

`tempergraph attention` lists everything waiting on a person. A pause says which step paused, why, and which decisions it accepts: `proceed`, `retry` (optionally with `--feedback`), `back:<step>` or `stop`.

```sh
tempergraph attention
tempergraph resume <workflow> <thread> --decision retry --feedback 'Keep the table, shorten the intro'
tempergraph resume <workflow> <thread> --answers answers.json
tempergraph resume <workflow> <thread> --decision proceed --unit <step>   # when two parallel gates wait
```

`--reason` says why you decided. A person may leave it out; an agent that decides at a pause must give it, and the engine refuses its decision without one (exit 2, `reason_missing`, nothing changed). Use `--ruling` with your feedback when it should hold on every later attempt, not just the next one.

A thread stopped by `stop` continues with a plain `tempergraph resume <workflow> <thread>`, with no `--decision`. Every kind of pause and its answer is in [Running workflows](../running-workflows#answer-a-pause).
