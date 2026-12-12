---
name: skill-or-script
description: >-
  Use when a task repeats, a new skill or scheduled job is proposed, or a routine wakes a model: decide skill, script or hybrid with one yardstick before building.
metadata:
  version: "1.0.0"
  status: "example"
  owner: "rule-skill-curator"
  approver: "owner"
---
# Skill or script?

**Goal:** fixed repeats run as zero-model-call scripts; a model is woken only for judgement.

## When to use / not use
- Use: the same lesson written twice, a request "make this a skill", a new scheduled routine, a routine that calls a model.
- Not: writing the skill text itself -> `skill-authoring`; building the job -> `zero-token-scheduler`.

## Steps
1. Apply the yardstick in [SKILL-VS-SCRIPT.md](../../metabolism/SKILL-VS-SCRIPT.md) (the single source; do not copy it here).
2. Count, measure, check, copy, compare: script first. Judgement, wording, choosing: skill. Both: a script collects, a skill judges only its output.
3. For a script: name an owner and a reader before it is scheduled.
4. Before registering, run `check_schedule_inventory.py` on the job list: no model calls without a recorded reason, no empty owner or reader, no duplicate job under two agents.
5. For a skill: run `lint_skills.py` (description starts "Use when", <= 200 chars, count within 60 / 80).

## Checks (evidence that it worked)
- Inventory and lint exit 0 (soft findings reviewed).
- The weekly inventory shows the job ran and someone read it.

## Related
- [Routing data](../../metabolism/skill-vs-script.example.yaml), [rule-skill-curator playbook](../../lifecycle-starter/roles/rule-skill-curator.md)
