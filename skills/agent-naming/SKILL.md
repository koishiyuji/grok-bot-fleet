---
name: agent-naming
description: >-
  Use when naming, renaming, creating or retiring an agent, or editing the roster or ledger: name format, lifetime ids, never-reused generations, regenerate views.
metadata:
  version: "1.0.0"
  status: "example"
  owner: "registry-steward"
  approver: "owner"
---
# Agent naming and ledger

**Goal:** every agent has one stable family address and one lifetime instance id, and every view of the fleet is regenerated from one source.

## When to use / not use
- Use: a birth (successor created), a rename, a retirement, a roster that looks wrong.
- Not: deciding whether to hand over -> `agent-handover`; deleting -> owner only, see `host-hygiene`.

## Rules
1. Display name format: `<family letter><generation> [category] product - role`. The family letter is the role's address; the generation is the instance.
2. Generation numbers are never reused or lowered. Ids are lifetime ids, never recycled.
3. One source per fact: name and state marks in the profile, events in the append-only history, ids in the assignments file. The roster is a generated view: never hand-edit it.
4. Regenerate the roster in the same turn as any birth, rename or retirement.
5. Address work to the family, never to a generation; the resolver maps it to the current head at send time. During a handover the predecessor stays head until both the successor's Day-1 check and the handover gate pass (Day-1 alone moves nothing).
6. State marks move one way: active -> handover -> retired -> delete-ready (after 72 h and the cleanup gate). Record the archive and backup pointers before delete-ready so any role can be revived.
7. A rename or a request to reuse or lower a generation goes to the owner. A relayed "owner approved" is not approval.

## Checks (evidence that it worked)
- The regenerated roster equals the previous one plus exactly the intended change.
- History file grew by appended lines only (no edited or removed rows).
- When appending to a TSV, the file ended with a newline first (`plan_nudges.py` refuses a file that does not).

## Related
- [Naming and ledger invariants](../../handover/NAMING-AND-LEDGER.md), [registry-steward playbook](../../lifecycle-starter/roles/registry-steward.md)
