# Agent lifecycle

Each agent has a short life on purpose: long chats cause forgetting and burn tokens. The cycle is driven by **chat-log length** and a **one-sheet handover**.

| Stage | Trigger | What happens | Who |
|---|---|---|---|
| Created | An agent is created | Gets an identifier (role name + generation number) and a descriptive name; added to the generated roster | registry steward |
| Active | - | Works normally; a daily zero-token script counts log entries | - |
| 400 / 800 entries | Counter | Re-read Core Charter + summary card, rewrite `HANDOVER.md` | the agent itself |
| 1,000 entries | Counter | One warning line, no proposal | handover steward |
| 1,200 entries | Counter | Handover **proposed**; the owner decides | handover steward |
| Handover | Owner says yes | Predecessor writes one `HANDOVER.md`; successor is created with the next number; predecessor is marked "handover in progress" and **keeps the role** until the successor passes the [Day-1 state check](DAY1-CHECK.example.yaml) (a graded task on the resulting state, not an acknowledgment that the sheet was read) **and** the handover gate (`check_handover_gate.py --stage handover`) passes; Day-1 alone authorizes nothing | lifecycle steward |
| Retired | Successor ready | Skills and lessons collected; the full chat is exported to an archive; marked retired | rules steward + custodian |
| Delete | 3 days after retirement + custodian "safe to delete" | **Only the owner approves deletion**; the custodian executes it after the owner's OK and never deletes on its own | owner (approves), custodian (executes) |
| Recreated | A product needs restarting | New agent with the next generation number (generation 1 -> generation 2), seeded from records | registry steward |

Also: **sleep** (owner puts an agent to rest; leftover processes are checked) and **completed-and-released** (a development-manager agent that completes a product is marked done and writes handoff briefs for the maintenance role).

```mermaid
stateDiagram-v2
  [*] --> Created
  Created --> Active: id, name, roster
  Active --> Reread: 400 / 800 entries
  Reread --> Active: handover sheet rewritten
  Active --> Proposal: 1200 entries
  Proposal --> Active: owner declines
  Proposal --> Handover: owner approves
  Handover --> Retired: Day-1 state check PASS and handover gate PASS
  Handover --> Active: Day-1 check or handover gate fails, predecessor keeps role, gap routed to steward
  Active --> Sleep: owner request
  Sleep --> Active: wake
  Retired --> DeleteOK: 3 days + custodian OK
  DeleteOK --> Deleted: owner only
  Deleted --> Recreated: product restarted
  Recreated --> Active: next generation number
```

Related: [worked trace](HANDOVER-WORKED-TRACE.md), [naming and ledger](NAMING-AND-LEDGER.md), [metabolism of skills, scripts and rules](../metabolism/MULTI-LAYER-METABOLISM.md).

Principles: never delete without the owner; the chat archive is written before deletion; a successor starts from `HANDOVER.md` plus targeted search, never from the full chat history.
