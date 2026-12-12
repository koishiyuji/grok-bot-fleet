# Skills

A skill is a short procedure document that an agent loads **on demand** (not at boot). The boot budget is reserved for the Core Charter, Operating Rules, and role files.

## Structure
- One folder per skill: `skills/<name>/SKILL.md` with YAML front matter (`name`, `description`, `metadata`). Never nest another `SKILL.md` inside a skill.
- `description` starts with "Use when ..." and includes the trigger phrases; <= 200 characters (soft cap), 250 (hard cap).
- Slugs are lower-case `<layer>-<what>-<object>`; version numbers and bot names never appear in a slug.
- Layers: `core` (all bots), `dev`, `ops`, `mkt`, `biz`.
- Template: `../templates/SKILL.template.md`.

## Discovery
- A zero-token search script (`skill-search "words"`) searches names and descriptions first, so an agent never loads every skill.

## Quality gates
- A linter checks shape, length, dead links, stale bot names, secrets, and protected-skill fingerprints.
- Approval lanes: **minor** (typo, path) = fix then report; **normal** (procedure, description, new skill) = owner OK first; **protected** = owner plus the skill's owner. Retire, merge, rename, delete always need the owner.
- One change per commit, ending with `Skill-Change: <name> <reason>`.
- Skill count is capped (soft 60, hard 80) so discovery stays cheap.

## Included examples (sanitized)
| Skill | Purpose |
|---|---|
| [zero-token-scheduler](zero-token-scheduler/SKILL.md) | Turn fixed repeats into zero-token scripts |
| [agent-handover](agent-handover/SKILL.md) | One-sheet `HANDOVER.md` handover |
| [status-report](status-report/SKILL.md) | Report format for the owner |
| [decision-card](decision-card/SKILL.md) | One-click decision card |
| [blocker-flag](blocker-flag/SKILL.md) | One-line "I am stopped" flag |
| [unattended-run](unattended-run/SKILL.md) | Multi-hour unattended runs |
| [skill-authoring](skill-authoring/SKILL.md) | How to write and update skills |
| [agent-naming](agent-naming/SKILL.md) | Name format, lifetime ids, generated roster, one source per fact |
| [skill-or-script](skill-or-script/SKILL.md) | Route a repeat to a skill, a script or a hybrid before building |
| [host-hygiene](host-hygiene/SKILL.md) | Memory and disk checks, stop proposals, 6-item pre-delete gate, owner-only delete |

Lint any skills folder offline: `python3 lifecycle-starter/lint_skills.py --skills skills --as-of YYYY-MM-DD` ([kit](../lifecycle-starter/README.md)).
