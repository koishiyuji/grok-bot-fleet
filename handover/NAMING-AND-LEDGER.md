# Naming and ledger: a stable address and a replaceable instance

Every agent identifier has two parts: a **family letter** and a **generation number**. The two parts exist so that replacing an agent is routine for the routing layer.

| Part | Meaning | Changes at handover? | Used for |
|---|---|---|---|
| **Family letter** | Stable logical address of a role (research, publishing, a steward, an auditor) | **No** | Bot-to-bot addressing, rule ownership, notices |
| **Generation number** | One concrete instance of that role | **Yes, increases by one** | Handover, audit trail, Day-1 check, cleanup, deletion |

Example: family `X`, generation 7 hands over to family `X`, generation 8. Everyone who addressed family `X` keeps working. The display form is the letter and number written together; this repository shows the two parts separately in examples, because its release scanner rejects the joined form on purpose (joined forms are what real internal identifiers look like).

## Why this makes metabolism cheap
- **No routing drift.** Senders name the family. A zero-model-call resolver maps the family to the current head at send time ([Art.5](../governance/OPERATING-RULES.example.md)).
- **Clean audit.** Each generation has one ledger row: who it replaced, when, which Day-1 result, where its archive is.
- **Deterministic cleanup.** "Retired for 3 days and custodian says safe" is a query on the ledger, not a judgement.
- **Role-scoped exemptions** (for example the monthly read-only auditor) are recorded per family, so the cleanup script does not retire an agent that is idle by design.

## Invariants
1. **One head per family.** At most one agent holds a family's address (during handover the predecessor holds it until the Day-1 check and the handover gate both pass).
2. **Generation is monotonic.** Numbers are never reused or lowered.
3. **Switch requires both gates.** The resolver changes the head only when the successor's `day1.status` is `pass` **and** `check_handover_gate.py --stage handover` has passed. Day-1 PASS alone authorizes nothing.
4. **The ledger is generated.** Agents never hand-edit it; they ask the registry steward ([Art.11](../governance/OPERATING-RULES.example.md)).
5. **Delete is owner-only,** and only after the cool-down and a custodian "safe to delete" ([guardrails](../security/guardrails.md)).
6. **Archive before delete.** The `archive_ref` must exist.

## Agent states
| State | Entered when | Leaves when | Actor | Enforcement |
|---|---|---|---|---|
| `active` | Created, or a failed handover rolls back | Owner approves handover; or owner puts it to sleep | registry steward script | `technically_enforced` |
| `handover_in_progress` | Owner approves the proposal; successor created | Day-1 PASS **and** handover gate PASS (successor becomes head; predecessor retired), or either fails (back to `active`) | lifecycle steward | `technically_enforced` (resolver) |
| `retired` | Day-1 PASS and handover gate PASS; skills and lessons collected; archive written | 3 days plus custodian OK | rules steward and custodian | `owner_mediated` |
| `deleted` | Owner deletes | terminal | owner | `owner_mediated` |

Optional: `sleeping` (owner request; leftover processes checked), reachable from and returning to `active`.

```mermaid
stateDiagram-v2
  [*] --> active
  active --> handover_in_progress: owner approves proposal
  handover_in_progress --> active: Day-1 check or handover gate fails
  handover_in_progress --> retired: Day-1 PASS and handover gate PASS (successor takes the family address)
  retired --> deleted: 3 days + custodian OK + owner
  active --> sleeping: owner request
  sleeping --> active: wake
  deleted --> [*]
```

Schema and a fictional ledger: [`ledger.example.yaml`](ledger.example.yaml). Worked example: [HANDOVER-WORKED-TRACE.md](HANDOVER-WORKED-TRACE.md).
