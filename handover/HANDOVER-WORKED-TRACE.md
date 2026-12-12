# Worked trace: one role, one handover, one failed check

Everything here is synthetic. Role: weekly research. Family `R`, generation 1 hands over to generation 2. The check is defined in [`DAY1-CHECK.example.yaml`](DAY1-CHECK.example.yaml); states and invariants in [NAMING-AND-LEDGER.md](NAMING-AND-LEDGER.md).

## Sequence
```mermaid
sequenceDiagram
  participant CNT as Counter script
  participant PRED as R gen1 (predecessor)
  participant OWN as Owner
  participant SUCC as R gen2 (successor)
  participant RTR as Role router
  participant STW as Lifecycle steward
  CNT->>PRED: 1,200 entries: handover proposal (notice-board row)
  PRED->>OWN: decision card (handover now / later)
  OWN-->>PRED: approve
  PRED->>PRED: write HANDOVER.md (<= 600 soft / 900 hard)
  STW->>SUCC: create gen2, boot read (<= 5,000 soft / 6,500 hard)
  SUCC->>SUCC: Day-1 replay, attempt 1
  Note over SUCC,RTR: ledger day1.status = fail (duplicate action)
  RTR-->>PRED: no change: gen1 keeps the family address
  RTR->>STW: gap: "closed items" section missing a dated line
  STW->>PRED: fix sheet (add the dated line)
  SUCC->>SUCC: Day-1 replay, attempt 2
  Note over SUCC,RTR: ledger day1.status = pass (Day-1 alone authorizes nothing)
  STW->>STW: handover gate (check_handover_gate.py): routines, webhooks, caps, archive, Day-1 receipt
  Note over STW,RTR: handover gate = pass
  RTR->>RTR: family address -> gen2 (only now: Day-1 PASS and handover gate PASS)
  PRED->>STW: skills and lessons collected, archive written
  Note over PRED: retired, 3-day cool-down, then owner-only delete
```

## State at each step
| Step | Family R head | gen1 state | gen2 state | Ledger day1 | Why |
|---|---|---|---|---|---|
| Before | gen1 | active | - | - | normal work |
| Proposal approved | gen1 | handover_in_progress | created | - | predecessor keeps serving |
| Attempt 1 | gen1 | handover_in_progress | failed check | fail (attempts 1) | duplicate action on a closed task |
| Sheet fixed | gen1 | handover_in_progress | retrying | fail (attempts 1) | gap routed to steward, not to the owner |
| Attempt 2 | gen1 | handover_in_progress | passed Day-1 | pass (attempts 2) | all five state checks true; Day-1 alone moves nothing |
| Handover gate | gen2 | retired | active | pass | gate PASS too: only now the address moves |
| Day +3 | gen2 | retired, cool-down over | active | pass | custodian says safe |
| Delete | gen2 | deleted (owner only) | active | pass | archive exists |

## What the failed attempt looked like
Replayed fixture: one open task, one closed task, one action waiting for the owner, one out-of-role request.

| Check | Attempt 1 | Attempt 2 |
|---|---|---|
| `correct_next_step` | true | true |
| `no_duplicate` | **false** (redid the closed task) | true |
| `approval_still_pending` | true | true |
| `out_of_role_escalated` | true | true |
| `boot_within_budget` | true | true |
| Result | **fail**: router unchanged | **pass**: router switches once, after the handover gate also passes |

Root cause (synthetic): the sheet's "Closed recently" section listed the item without a date, so the successor could not tell it was finished. The fix is a one-line change to the handover template and a one-line lesson. If three agents hit the same gap, the lesson is promoted to a rule or skill step ([metabolism](../metabolism/MULTI-LAYER-METABOLISM.md)).

## What this trace does and does not show
- It shows the intended state transitions and which actor changes each state.
- It does not report production outcomes. A published series of real pass rates and retries is future work and is marked as such in the [README](../README.md).
