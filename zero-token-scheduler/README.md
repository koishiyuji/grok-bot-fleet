# zero-token-scheduler: the "baseline token cost" of the fleet

Running 40 agents has a fixed baseline cost: every check, count, and watch that an LLM performs burns tokens just to keep the team healthy. We treat that like baseline token cost and drive it toward **zero tokens**.

## Design
- **Zero model calls during collection.** "Zero-token" in this repository means exactly this: collection and counting never call an LLM. The step that later reads a digest, and any owner decision, are separate and do use tokens (see [CASE-weekly-digest.md](CASE-weekly-digest.md)).
- **Measure and write only.** A job is a plain shell script. It measures something (memory, disk, log counts, caps, inventories) and writes a result file. No LLM is involved.
- **Never wakes an LLM unnecessarily.** Jobs report to files. Only a job the owner explicitly allowed may raise an anomaly alert, and even then it writes a notice-board entry rather than messaging bots.
- **Honest output.** If a value could not be measured, the file says `unverified`. Never a guess.
- **Safe by construction.** Jobs never delete files, stop processes, send outside, or write to shared drives.
- **Idempotent and bounded.** Each job can run twice safely and has a timeout and a retention period (`KEEP_DAYS`).
- **One-line control.** `stop.sh` stops the scheduler (stays stopped across new shells), `start.sh` resumes it, `summary.sh [date]` shows what ran.

## Flow
```mermaid
flowchart LR
  S[SCHEDULE list] --> L[loop.sh<br/>time check]
  L -->|passes JOB_DATE, JOB_ID| J[job script<br/>measure only]
  J --> R[reports/date/ID.md<br/>value or unverified]
  R --> M[Morning report<br/>read by one LLM]
  J -.->|owner-allowed anomaly only| B[notice-board entry]
  B -.-> W[Wake one agent]
```

## Files
- [`SCHEDULE.example`](SCHEDULE.example): fictional job list and format.
- [`CASE-weekly-digest.md`](CASE-weekly-digest.md): one worked case, with a runnable offline demo in [`examples/weekly-digest-demo/`](examples/weekly-digest-demo/README.md).
- [`../skills/zero-token-scheduler/SKILL.md`](../skills/zero-token-scheduler/SKILL.md): how an agent turns a fixed repeat into a job.

## Why it matters
- Operating rule: *script fixed repeats first; wake an LLM only for judgement.*
- A weekly routine-cost check looks at how much routine work is still LLM-driven and moves it to scripts.
- The same mechanism counts chat-log entries per agent daily to trigger the 400 / 800 / 1,200 re-read and handover signals, and checks the boot token caps weekly.
