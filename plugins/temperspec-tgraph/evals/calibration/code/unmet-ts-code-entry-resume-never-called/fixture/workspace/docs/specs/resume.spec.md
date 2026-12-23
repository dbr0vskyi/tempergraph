# Resume

## Purpose

How a paused job is started again. People who script around `jobq` depend on `status` being true right after `resume`.

## Behaviours

### RSM-B1 Resume records the job as running

WHEN `jobq resume J` returns THE tool SHALL have recorded job `J` as running, so that `jobq status J` prints `running`.

- GIVEN a paused job `J` WHEN `jobq resume J` has returned THEN `jobq status J` prints `running`
- GIVEN a job that is not paused WHEN `jobq resume J` is run THEN it exits with code 1 and records nothing

## Acceptance criteria

- RSM-AC1 (RSM-B1): After `jobq resume J` has returned, `jobq status J` prints `running`
