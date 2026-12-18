# Review: TASK-22

## Findings

1. `src/buildturn/progress.py:16` not blocking: a timeout in `wait_first` still produces a result with no row, and each entry carries just a job id and a state. Someone waiting on several jobs learns nothing about a job that is queued for the turn, though the single-job wait shows it, and the handbook recommends the several-job form.
2. `docs/specs/overview.spec.md:19` not blocking: room for the command-turn line was made by rewriting this entry, which the task does not touch. The writing rule wants such an edit reported. The file has also hit its size limit, so whatever is added next will not fit.
3. `src/buildturn/turn.py:26` not blocking: `give_back` swallows the busy error that the file lock raises once 8 s have passed. The token of a release that loses this race stays in the turn file, and as long as the job lock of that holder is held, all other jobs queue for a turn that is not in use. The window is short; still, there is no retry and no record.
4. `tests/test_turn_texts.py:6` not blocking: `test_the_changelog_lists_each_proof` and its three neighbours are tagged with a task criterion and with no criterion of the spec. One of them inspects the changelog's list of proofs; none proves a spec criterion. Criterion 5 expects the proven id on every new test.

## Earlier review

1. `src/buildturn/turn.py:16` blocking: which job holds the turn is ignored by `taken_by_other`: a held job lock on the holder's side is enough, and the runner of a job holds its own job lock all the time. So a job's second long command, say the following item of a batch processed one by one, queues behind the first command of the same job, sits out the whole wait limit and pauses as busy on an otherwise idle machine. Any job with two long commands violates criterion 4. The test only has an item that is finished and still holds the turn. Visit: built
2. `src/buildturn/worker.py:11` not blocking: when the worker ends during a wait, `close_wait` writes state `expired` together with a waited time under the limit. By the spec `expired` implies the limit was reached. In the log the two situations look alike.
3. `src/buildturn/driver.py:11` not blocking: `remaining_commands` gets lost if a single run uses up its time after an earlier command of that retry had been killed a second time: only commands that ran are kept among the killed ones, and the used-up list is emptied. The check then treats the commands still to run as ordinary ones.
4. `docs/specs/machine-turns.spec.md:10` not blocking: four outcomes share one `SHALL` sentence in this behaviour, and a behaviour further up is built the same way. The spec rule allows one outcome per behaviour.
