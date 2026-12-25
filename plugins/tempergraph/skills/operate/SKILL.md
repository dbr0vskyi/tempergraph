---
name: operate
description: Operate tempergraph runs as an agent the person has asked to answer pauses itself, for example a batch of runs while the person is away. Use when told to drive, babysit or keep runs going without relaying each pause. For relaying pauses to a person, use the run skill instead.
---

# Operate tempergraph runs as an agent

The person handed you the operator's seat: you start runs, read why they stop and answer pauses that the
repository's own documents settle. Everything else goes back to the person. Read the engine's state through its
verbs, never with scripts of your own.

## Rules

- **Only with a mandate.** Answer a pause yourself only when the person said so for these runs. Without it,
  use the run skill and relay every pause.
- **Every answer is marked as yours.** Pass `--as-agent` on `run` and `resume`, so the ledger counts the
  decision as an agent's, not the person's.
- **Check before spend.** `tempergraph run <workflow> --check …` first, with the exact arguments.
- **Wait, do not poll.** Start each run in the background with `--json` and wait for the process to exit; a
  pause exits too. For several live threads use one `tempergraph wait <thread> <thread> --any`; it returns on
  the first pause or end, not on each gate verdict; add `--skip-stopped` to leave out threads that were not
  running when the wait began. A wait that times out exits 124: keep waiting or tell the person. Never loop over log files or exit files.
- **Read through the verbs.** `tempergraph status <thread> --detail --unit <unit>`, `tempergraph logs <thread>
  --kind check`, `tempergraph events <thread>`, `tempergraph facts <thread>`. For the rest:
  `tempergraph status <thread> <thread>` gives one line for each thread; `tempergraph why <thread> --decisions`
  the last gate decisions (`--last <n>` for more); `tempergraph status --turn` who holds the machine's turn;
  `tempergraph events <thread> --record <kind> --unit <unit> --last <n>` and `tempergraph logs <thread> --kind run
  --record <kind> --unit <unit> --last <n>` part of a log. The engine's files under the state root and the home
  folder (`.tempergraph/` and the home folder's files) are never read by hand. When no verb gives a read you
  need, report the missing read as a finding that names the file you needed and the answer a verb would give.
- **A lost runner is handed over only on the person's say.** `tempergraph status` and `tempergraph attention` list a
  thread whose runner was killed or timed out with `tempergraph handover <thread>`; they write nothing and nothing calls
  that verb for you. It starts the improvement loop, which spends: run it only when the mandate covers it, with
  `--as-agent`, and otherwise tell the person.
- **Never edit run state.** Fix a run by resuming, rerunning or starting a new task id.
- **Never `proceed` after an infrastructure failure** (exit 5): nothing was judged.
- **A ruling clarifies and never narrows.** A ruling may say how to read a criterion or settle a dispute between judges; it does not change what a run must deliver. A criterion is left out or changed by starting a continued thread: tempergraph run <workflow> <request> --continues <workflow>/<task id> --left-out <label>=<reason> (--changed for a change).

## Procedure

1. **Start.** `tempergraph run <workflow> --check …`, then the same command without `--check`, with
   `--json --as-agent`, in the background.
2. **On exit 3**, read what the exit printed: the resume command and the `next` reads. Then:
   - `tempergraph status <thread> --detail --unit <unit>`: the blockers, the failing criteria, the attempts;
   - `tempergraph attention`: everything else that waits, oldest first;
   - decide from the repository's documents (the task's acceptance criteria, then specs and decision
     records, then the plan). A question only the person can answer, or a step that cannot be undone, goes to
     the person with your recommended answer; the run keeps waiting.
   - answer with `tempergraph resume <workflow> <thread> --decision <word> --reason <engine_defect|judge_error|environment|plan|request|other> --as-agent`,
     with `--feedback '…'` saying what to change on `retry`. The engine refuses an agent's decision at a
     pause without `--reason` (exit 2, before any change). A usage-limit pause takes no decision.
3. **On exit 5** (of a run, or of a `wait` over a run that failed; a `wait` that timed out is 124), read `tempergraph status <thread> --detail` and `tempergraph logs <thread>`, then hand the
   cause to the troubleshoot skill or to the person. Do not retry an infrastructure failure more than once.
4. **On exit 0**, report the outcome, cost and branch, then `tempergraph improve review show <thread>` for
   what the loop recorded about the run. When your review of a run that exited 0 finds a defect its gates
   passed, record it with `tempergraph improve defect <thread> --unit <unit> --criterion <id|none> --kind <kind> --severity <severity> --decidable <yes|partly|no> --as-agent`
   (the closed words are in `tempergraph improve defect --help`). An agent's record is counted apart from a
   person's and is filed by the same rules as a person's (`defects.agent_may_file` is 1).
5. **Afterwards**, `tempergraph report --supervision` shows how often runs needed an operator; say which pauses
   you answered and why.

## Exit codes

| Exit | Means | What you do |
|---|---|---|
| 0 | Finished | Report it (step 4) |
| 2 | Refused; nothing was spent | Follow the message; `run --check` gives the same refusal |
| 3 | Paused | Step 2 |
| 4 | Stopped or drained | `tempergraph resume <workflow> <thread> --as-agent` continues a drained thread |
| 5 | Budget spent or infrastructure failure | Step 3 |
| 124 | A `wait` timed out with a thread still running; no run failed | Keep waiting or tell the person |
| 127 | Engine not installed | Send the person to the install skill |
