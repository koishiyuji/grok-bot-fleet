---
name: skill-authoring
description: >-
  Use when making or updating a skill ("write a skill", "make this a skill", "update the skill"): rules, search first, lint, eval, report.
metadata:
  version: "1.0.0"
  status: "example"
---
# Skill authoring

1. **Search first.** Run the skill search script; extend an existing skill before creating a new one.
2. **Use the template** (`templates/SKILL.template.md`): front matter, goal, when / when not, needs, steps, checks, rollback.
3. **Keep it lean.** Description <= 200 characters, starts with "Use when", includes trigger words, names the neighbouring skill for look-alike cases. Body short; details go to a wiki page that is not distributed.
4. **Never write secrets**, personal data, or real client data; examples use made-up data only.
5. **Lint** (shape, length, dead links, stale names, secrets, protected fingerprints), then a small trigger test (does the right phrase load it, does a wrong phrase not).
6. **Approval lane:** minor = fix and report; normal = owner OK first; protected = owner + skill owner.
7. **One change per commit** with a `Skill-Change:` trailer so any change reverts with one `git revert`.
8. Report the result to the rules steward in the status-report format.
