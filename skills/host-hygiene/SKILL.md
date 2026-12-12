---
name: host-hygiene
description: >-
  Use when memory or disk runs low, a helper process looks orphaned, or someone asks to delete files or a retired bot: checks, stop proposals, 6-item pre-delete gate.
metadata:
  version: "1.0.0"
  status: "example"
  owner: "host-custodian"
  approver: "owner"
---
# Host hygiene

**Goal:** the shared host stays healthy and nothing is lost: measure by script, propose stops and deletes, and let only the owner approve a delete.

## When to use / not use
- Use: the daily memory check, the weekly disk check, the monthly deep clean (or the shared workspace over its size threshold, example 80 GB), an orphaned helper process, a delete request.
- Not: handing a role over -> `agent-handover`; renaming -> `agent-naming`.

## Steps
1. Memory (daily) and disk (weekly) checks are zero-model scripts; they report and never delete.
2. Orphaned helper process: propose a stop with its id, owner and age. Stop only with the owner's OK, by SIGTERM, and never a process on the protected allowlist. Never a blind SIGKILL; never a loose pattern kill on a shared host.
3. Other roles never delete files: they ask the custodian.
4. Before any delete: off-box backup first (never including secret or environment files), and the owner's direct OK in the owner's own words.
5. Retired bot: run the 6-item pre-delete gate read-only (`check_handover_gate.py --stage delete`): handover doc present, 0 enabled routines, 0 host processes, shared memory and notes captured, open items moved out of chat, off-box code backup present. Then at least 72 h since retirement.
6. Present the delete as a decision card (delete never first). Keep production tools apart from dev, data, log and archive folders.

## Checks (evidence that it worked)
- Gate output: `verdict: PASS`, `auto_delete: false`, `owner_approval_required: true`.
- The backup is listed off-box, not only on the host.

## Related
- [host-custodian playbook](../../lifecycle-starter/roles/host-custodian.md), [guardrails](../../security/guardrails.md)
