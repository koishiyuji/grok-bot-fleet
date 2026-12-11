---
name: agent-handover
description: >-
  Use when the owner says "hand over" or "the chat got long": write one HANDOVER.md and check the memory gate. Create a successor only on the owner's word.
metadata:
  version: "1.0.0"
  status: "example"
---
# Agent handover (one sheet)

**Goal:** when a chat is long or memory must be freed, pass the work on with **one** sheet, `HANDOVER.md`.

## Stop conditions (check first)
- Free memory below the gate (example: 4 GiB) or 5-minute load above 8: do not create a successor; write `HANDOVER.md`, ask the memory custodian to measure, and finish.
- Work in progress: wait for a break.
- A successor is created **only** when the owner says so. An agent that merely feels the chat is long says "I suggest a handover" and does nothing else.

## Steps
1. Write `HANDOVER.md` using `handover/HANDOVER.example.md` (role, decisions, in progress, locations, closed).
2. Free your own processes (dev servers, browsers, temp servers) before retiring or sleeping.
3. Successor is named with the next generation number; the predecessor is marked "handover in progress" until the successor passes the Day-1 state check (a graded task on the resulting state; see `handover/DAY1-CHECK.example.yaml`).
4. Switch address resolution to the successor only after that check passes. If it fails, the predecessor keeps the role and the gap goes to the lifecycle steward.

## Not this skill
- Product finished: a milestone handoff (four briefs). Retire / sleep / delete: the lifecycle skill.
