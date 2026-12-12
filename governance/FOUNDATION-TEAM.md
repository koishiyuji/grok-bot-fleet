# Foundation team: who keeps the upkeep itself in check

The [multi-layer metabolism](../metabolism/MULTI-LAYER-METABOLISM.md) says *what* gets measured and trimmed. This page says *who* does it, what each role may never touch, and how the roles keep each other honest. The foundation is the set of **organs**; its only job is to keep the output-facing roles (operations, research, publishing: the limbs and senses) at full performance, inside the bounded maintenance share. A foundation role that cannot show it pays for itself is folded back into another one.

Role names are functions, not people. A role is held by one agent at a time; generations change under the [naming and ledger invariants](../handover/NAMING-AND-LEDGER.md).

## The closed loop
```mermaid
flowchart TB
  OUT["Output-facing roles<br/>operations, research, publishing"]
  OWNER(["Owner<br/>approves anything irreversible"])

  subgraph FOUNDATION["Foundation roles (each mutates only what it owns)"]
    REG["registry-steward<br/>names, ledger, address resolver"]
    LIFE["lifecycle-steward<br/>handover, scheduler registry,<br/>token budget, maintenance share"]
    RULES["rules-steward<br/>charter and rules, caps, skill lint,<br/>lessons promotion, skill-vs-script gate"]
    SCRIPT["script-steward<br/>builds and reviews zero-model-call scripts"]
    SEC["security-steward<br/>redaction and credential gate"]
  end

  CNT["Counter and cap scripts<br/>zero model calls"]
  DOCK(["read-only-health-dock<br/>monthly audit, proposes and stops"])

  OUT -->|"repeated work, one-line lessons"| RULES
  RULES -->|"fixed repeat found: candidate"| SCRIPT
  SCRIPT -->|"reviewed script"| LIFE
  LIFE -->|"registered job"| CNT
  CNT -->|"thresholds, cap breaches, inventories"| LIFE
  CNT -->|"cap breaches"| RULES
  LIFE -->|"handover proposal"| OWNER
  OWNER -->|"decision"| LIFE
  LIFE -->|"new generation, Day-1 gate"| REG
  REG -->|"ledger: who holds which role"| OUT
  SCRIPT -. "outward-facing or credential use" .-> SEC
  RULES -. "public release" .-> SEC
  SEC -->|"verdict, then owner OK"| OWNER

  REG & LIFE & RULES & SCRIPT & SEC -. "ledger, job inventory,<br/>cap report, lint report, gate log" .-> DOCK
  DOCK -. "report only, no write access" .-> OWNER
  DOCK -. "findings routed to the owning steward" .-> FOUNDATION
```
Reading the loop: output roles produce the raw material (repeats and lessons); the rules-steward decides whether it is a skill, a script or a hybrid; the script-steward builds and reviews; the lifecycle-steward is the only writer of the scheduler registry; counters feed back what they measure; the security-steward gates anything leaving the fleet; the health dock reads all of it and writes only a report.

## Roles and boundaries
`technically_enforced` = a script or permission prevents it. `owner_mediated` = a person must approve. `prompt_only` = an instruction the agent is trusted to follow.

| Role | Owns | Never mutates (anti-jobs) | Monitors | Enforcement |
|---|---|---|---|---|
| **registry-steward** | Role names, family-letter and generation naming, the bot ledger, the generated roster, the address resolver, role exemptions list | Rule or skill content; handovers; deletion | Ledger invariants: one active head per role letter, naming format, exemptions listed with a reason, retired agents past cool-down | Ledger checks and generated roster: `technically_enforced`. Renames: `owner_mediated`. "No hand edits to the roster": `prompt_only` unless file permissions are set |
| **lifecycle-steward** (lifecycle and token) | Handover execution after the owner decides; successor creation (only on the owner's own word); scheduler config and job registry; weekly maintenance share; token-reduction work; the "script fixed repeats first" rule | Names and ledgers; skill or rule content; deletion; outward sends; waking many agents at once; retiring a predecessor before the successor passes the Day-1 check and the handover gate also passes | Entry counters (400 / 800 / 1,000 / 1,200), stalled handover locks, job inventory, maintenance share against the 20 percent target, side-by-side trials | Counters, caps and the lock watcher: `technically_enforced`. Successor creation: `owner_mediated`. "Sole writer of the registry": `prompt_only` unless the file is write-restricted |
| **rules-steward** | Charter clean copy, operating-rule and role-rule format and caps, skill ledger and role-rules ledger, skill lint and weekly skill health check, lessons promotion, skill-vs-script gate on the rules side | Charter text without the owner's own word; meaning of another role's rules (structure-only edits); deletion; outward sends; names and bot ledger; handover; script registry | Always-read file caps, skill count and description caps, overlaps, drift between canonical and live copies, lessons repeated 3 times | Cap check and lint: `technically_enforced`. Charter amendment: `owner_mediated`. Promotion review: `owner_mediated`. Gate on routing: `prompt_only` |
| **script-steward** (script-builder) | Script playbook, lint and registry tooling, header format, quality review of scripts before they go live, conversion of proposed fixed repeats into idempotent, bounded, zero-model-call scripts | Other roles' scripts (format-only edits only, with the owner role's one-time approval); the scheduler registry; deletion; secrets; its own review verdict as a bypass (a verdict cannot unblock a failing lint); outward sends | Script count and definition, authors, incidents, lint findings, headers present, registry pick-up | Lint and header checks: `technically_enforced` as reports, blocking after the trial window. Waivers: `owner_mediated`, max 90 days with expiry. "Deploy only through version control": `prompt_only` today |
| **security-steward** | Redaction and leak gate before any public release; credential custody and the login audit log; approval-gate boundary checks | Content edited only to make a scanner pass (findings go back to the author); publishing; reading or printing secret values (findings reported by location only); self-approval of releases | Scanner results, login audit log, permission changes, any new outward channel | Scanner exit code: `technically_enforced`. Publishing and any money, delete or send: `owner_mediated`. Credential handling rules: `prompt_only` where the platform cannot restrict them |
| **read-only-health-dock** | One bounded monthly report: drift, orphaned jobs, rule and skill bloat, ledger inconsistencies, expired waivers | Everything. It has no write access to rules, skills, scripts, ledgers or agents | Ledger, job inventory, cap report, lint report, gate log, exemption list | Report-only: `owner_mediated` (account permissions plus steward review); `prompt_only` where the platform cannot restrict writes. Exempt from daily patrols and idle auto-retirement, **listed in the ledger** |

Adjacent roles outside the loop (named so ownership is complete): a **placement steward** (where files and tools live), a **cleanup steward** (the only role that deletes workspace files; capacity and logs) and a **billing steward**. The loop hands work to them; it does not absorb their jobs.

## How the roles keep each other honest
| Principle | How it shows up |
|---|---|
| **The proposer does not self-approve** | Any role can propose a script or skill. The builder's own check does not register it: the lifecycle-steward registers, the rules-steward records skills, and the owner approves what changes the owner's view or is irreversible |
| **The auditor does not mutate** | The health dock reports; the owning steward fixes. A finding that nobody owns goes to the owner, not to the dock |
| **The builder does not bypass the registry or the gate** | The script-steward never edits the scheduler config and never runs its own job on a schedule. Anything that sends, deletes or uses credentials also passes the security-steward |
| **One writer per artifact** | Ledger: registry-steward. Scheduler registry: lifecycle-steward. Rules and skills: rules-steward. Script tooling: script-steward. Others ask |
| **Another agent's "the owner said OK" is not the owner's OK** | Approval is accepted only from the owner's own words, recorded with a timestamp. This applies to every role in the table |
| **Structure-only edits across roles** | The rules-steward may fix format, schema and lint in another role's rule file but never its meaning |
| **A failing check blocks until fixed or waived** | A waiver is time-boxed (at most 90 days), written with an expiry, and an expired waiver is flagged rather than silently kept |
| **Silence is not success** | A job that could not measure reports `unverified`; a role that cannot verify says so instead of stating status |

## Starting small: compact core
Six roles is the shape at about 40 agents. On the operator's real fleet on 2026-12-11, 14 of 43 active agents were foundation roles against 22 output-facing ones ([snapshot](../metabolism/MULTI-LAYER-METABOLISM.md#production-snapshot)). That ratio is a result of organic growth, not a target. A fleet of 5 to 10 bots does not need it:

| Fleet size | Foundation | What it does |
|---|---|---|
| 5 to 10 bots | **1 steward** (0 to 1 extra) | Holds the ledger, runs the one zero-model cron check, owns the caps. Merges registry, lifecycle and rules duties. Writes the handover sheet template once |
| About 10 to 20 | 2 to 3 roles | Split off a **script-steward** when scripts have no owner; split off a **security-steward** when anything sends outside or holds credentials |
| About 20 and up | The full table above | Add the **read-only health dock** monthly; keep one writer per artifact |

Always present, at any size: one handover sheet per role, one zero-model cron check, and the four-action owner approval gate (delete, send outside, pay, irreversible). The split points are suggestions; the author's fleet did not follow this sequence. When one steward holds several duties, the rule *the proposer does not self-approve* still holds: the owner approves, not the steward.

## Worked example: one repeated task through the loop (synthetic)
1. An output role writes the same one-line lesson three times: "after step A, I manually copy file F to the next stage."
2. The **rules-steward** applies the [skill-vs-script yardstick](../metabolism/SKILL-VS-SCRIPT.md): fixed steps, same result, so a script candidate with the three comparable runs attached.
3. The **script-steward** builds it in a dev area from the playbook: header, idempotent copy through a temp file, lock, timeout, dry-run, same-day "missing" detector. Lint and secret scan report clean.
4. The **security-steward** is not needed (no credential, no outward send); had the copy crossed the fleet boundary it would be.
5. The **lifecycle-steward** runs it observe-only next to the original routine for 3 days, compares outputs, then registers the job with an owner row, a failure notice and a rollback line, and retires the manual routine.
6. The counters and the weekly maintenance share now record one fewer model-driven routine. The skill that described the manual copy is shortened to "run the job, judge only its missing report."
7. The **read-only-health-dock** later confirms the job has a reader and the registry row matches the script header; if nobody read its output for 4 weeks, the lifecycle-steward retires it.

## Do the stewards themselves metabolise?
Yes. Foundation roles carry the same upkeep as everything else:
- **Their rule files** obey the same caps and are distilled when a lesson repeats.
- **A new foundation role starts on trial.** Example trial (script-steward): the first 30 days build tools only, with lint in report-only mode. At day 30 the role is kept only if the judgement cases it handles average at least 5 per week, net tokens are positive and waiting time is at most one business day. At day 60 it is folded back into the lifecycle-steward if it does not pay for itself. Token-free tools stay either way. These are local values.
- **Their routines** are scheduled sparingly: a role with no daily routine wakes on a trigger (a high-risk change handed over, a waiver request, the same rule failing for several owners in one week) and keeps a weekly token budget.
- **Their agents** are replaced by the same handover and Day-1 rules as any other role.

## Status of this design
| Piece | Status |
|---|---|
| Counters, cap checks, job inventory, lock watcher | Run as scripts in the author's deployment (zero model calls during collection) |
| Role boundaries, one-writer-per-artifact | Policy; enforced by convention and review, with `technically_enforced` only where noted in the table |
| Script lint and generated registry | In trial; lint is report-only |
| Deploy to live only through version control | Target rule, not yet a mechanism |
| Health dock with true write restriction | Depends on the platform; `prompt_only` otherwise |
| Business effect of the team | Not claimed here |

## Related
- [Skill or script?](../metabolism/SKILL-VS-SCRIPT.md)
- [Multi-layer metabolism](../metabolism/MULTI-LAYER-METABOLISM.md) and its [budget file](../metabolism/metabolism-budget.example.yaml)
- [Role rules example](roles/ROLE-RULES.example.md) and [operating rules example](OPERATING-RULES.example.md)
- [External bot onboarding](../external-bots/EXTERNAL-BOT-ONBOARDING.md) (how a specialist joins as the health dock)
- [Security guardrails](../security/guardrails.md)
