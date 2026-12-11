---
name: zero-token-scheduler
description: >-
  Use when a bot has a fixed repeating job (checks, counts, timed watches) or the owner says "run it at zero tokens every morning". Turn it into a zero-token script.
metadata:
  version: "1.0.0"
  status: "example"
---
# zero-token-scheduler (zero-token scheduled jobs)

**Goal:** routine work costs no LLM tokens. A script measures and writes a file; an LLM is woken only for judgement.

## When to use
- Measure / count / check-only routines: memory, disk, inventories, watchers, log counts, token-cap checks.
- Not for work needing judgement, writing, or outside sends.

## Steps
1. Write the job as an idempotent shell script that prints a result file for `JOB_DATE` / `JOB_ID`.
2. Register it in the `SCHEDULE` list (`zero-token-scheduler/SCHEDULE.example` shows the format).
3. Dry-run with `JOB_DRYRUN=1`, then let the scheduler run it.
4. The job writes `reports/<date>/<ID>.md`. If it could not measure something, it writes `unverified`, never a guess.
5. Add an owner (role) for the job in the owners table.

## Rules
- Report only: never delete files, stop processes, send outside, or write to shared drives.
- Never wake an agent, except a job the owner explicitly allowed to alert on anomalies.
- One-line stop (`stop.sh`) and start (`start.sh`) exist and survive new shells.
