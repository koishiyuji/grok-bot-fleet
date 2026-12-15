# Real handovers, week starting 2026-12-14 (W51)

Unlike [HANDOVER-WORKED-TRACE.md](HANDOVER-WORKED-TRACE.md), which is synthetic, this is an anonymized record of real handovers in the running fleet. Agent names, role families and generation numbers are replaced with generic descriptions. Times are JST. The weekly numbers they feed into are in [PRODUCTION-LOG.md](../PRODUCTION-LOG.md).

Honest note on how these two are counted: they are recorded through the registration (birth) records and the roster ledger showing the predecessor archived, not through a final sign-off in the stage log. They are counted as completed in [PRODUCTION-LOG.md](../PRODUCTION-LOG.md), and their first-try / failure split is `unmeasured`.

States and ledger fields follow [NAMING-AND-LEDGER.md](NAMING-AND-LEDGER.md); the stages follow [lifecycle.md](lifecycle.md).

## What happened

Two generational handovers completed on 2026-12-14 and 2026-12-15. Both followed the same stages: owner approval on a decision card, successor registered in the roster ledger, welcome message to the successor, cleanup role confirms the predecessor is safe to archive, predecessor archived.

| | Handover A | Handover B |
|---|---|---|
| Who | an operations agent, generation N -> N+1 | a second operations agent, generation N -> N+1 |
| Owner approval on the decision card | 2026-12-14 17:56 | 2026-12-15 07:08 |
| Successor registered in the roster ledger | after owner approval | after owner approval |
| Welcome message to the successor | sent | sent |
| Cleanup role: "safe to delete" confirmed, predecessor archived | 2026-12-14 20:15 | 2026-12-15 07:33 |
| Ledger trail | roster ledger git history | roster ledger git history |

```mermaid
sequenceDiagram
  participant PRED as Predecessor (gen N)
  participant OWN as Owner
  participant LED as Roster ledger
  participant SUCC as Successor (gen N+1)
  participant CLN as Cleanup role
  PRED->>OWN: decision card: hand over now?
  OWN-->>PRED: approve
  PRED->>SUCC: handoff note (with house-rules slip)
  LED->>LED: register successor (git commit)
  LED->>SUCC: welcome message
  CLN->>CLN: check predecessor: nothing left that only it holds
  CLN-->>LED: "safe to delete"
  LED->>LED: archive predecessor (git commit)
```

## The next morning's ledger run

The automated daily ledger run at 2026-12-15 07:43 recorded:

| Field | Value |
|---|---|
| Live agents | 44 |
| Agents counted | 44 |
| Status | ok |
| Anomalies | 1 |

The one anomaly was the newly registered successor having no activity count yet on its first day. That gap is expected on a first day; it is still recorded as an anomaly rather than suppressed.

## New this week (process)

- **House-rules slip in the handoff note.** The predecessor now writes three short fields into the handoff note: checks to keep, rules to retire, lessons.
- **House-rules tidy-up at every handover, for all role families.** The rule layer is reviewed whenever a bot is renewed.
- **Skill versions** (internal copies; the public skills in [`skills/`](../skills/) are separate and unchanged): lifecycle skill 1.4.2 -> 1.5.0, handoff skill 1.1.0.

## Lessons from the week

- **Do not run whole-file rewriters blind on a ledger.** A ledger tool rewrote ledger files wholesale and one row was dropped. Lesson: edit rows; do not rewrite whole ledger files blind.
- **A scheduler loop that reads its config only at startup will not see new jobs.** Jobs were added to a scheduler config and were not picked up, because the loop reads the config only when it starts. Lesson: a config change to that loop takes effect only after a restart.

These are recorded as facts of the week. No claim is made here that the process changes above caused any movement in the weekly numbers; see "How to read" in [PRODUCTION-LOG.md](../PRODUCTION-LOG.md).
