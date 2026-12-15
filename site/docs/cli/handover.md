## Examples

```sh
tempergraph handover                 # every lost runner of the state root
tempergraph handover <workflow>      # the lost runners of one workflow
tempergraph handover <thread>        # one thread
```

A lost runner is a thread whose process was killed, crashed or timed out and left no exit. `status`, `attention`, `why` and `stop` write nothing and start nothing for it: `status` shows `hand_over` with this command and `attention` lists an item of kind `lost_runner`. `handover` records the thread as exit 5 with reason `runner_lost` and starts the improvement loop for it, once per thread; that loop spends.

Nothing runs `handover` for you: run it yourself, ask an agent that has a mandate to keep runs going, or set a job of your operating system's scheduler to run it. A lost runner is listed for 7 days after its newest record; a thread resumed before it is handed over keeps its lost segment unrecorded.

It prints one entry for each lost runner it met, with `result` `handed_over`, `already_handed_over` or `failed`. It exits 0, 5 when an entry reads `failed`, and 2, before any write, when the selector names no thread.
