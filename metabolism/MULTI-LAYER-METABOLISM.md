# Multi-layer metabolism

## Purpose
The foundation work in this repository (governance, lifecycle, cleanup, scheduled checks) has one job: **keep the output-facing roles (operations, research, publishing) running at full performance for months and years, inside a bounded maintenance budget.** Maintenance that does not serve that goal is trimmed.

**Body metaphor (kept because it is accurate).** Think of the fleet as a body. The *organs* are the foundation: rules, lifecycle, scheduled checks, cleanup, metabolism. The *limbs and senses* are the output-facing Grok Bots that do real operations, research and publishing. Organs exist only so the limbs and senses perform at their best over the long term; an organ that grows for its own sake is a defect, and the budgets below are how it is kept small.

| Organs (foundation) | Limbs and senses (output-facing bots) |
|---|---|
| Rules, lifecycle, scheduler, ledger, health dock | Operations, research, publishing, reporting |
| Judged by: how little it costs and how rarely it is noticed | Judged by: finished work the owner can use |
| Budget: bounded maintenance share (kept small, not a goal) | Budget: everything the organs leave free |

## Thesis, in three steps
1. **Agents degrade with age, so replacing them is scheduled.** A long chat forgets and costs more per useful answer. Replacement is driven by rules (entry counts, a one-sheet handover, a graded Day-1 check, a cool-down), not by someone noticing a problem. Slow and regular is smoother than rare and urgent.
2. **The things that support agents degrade too.** Skills multiply and overlap. Scripts keep running after nobody reads their output. Rules accrete exceptions until the boot read is large. Each layer therefore gets its own cap, trigger, action and audit artifact.
3. **The goal is durability.** A partner that works for years needs its own upkeep to be cheap, visible and bounded. The numbers below make the upkeep checkable.

## The matrix
Values are the example values in [`metabolism-budget.example.yaml`](metabolism-budget.example.yaml).

| Layer | Trigger | Cap | Action | Audit artifact |
|---|---|---|---|---|
| **Bot** | 400 / 800 entries re-read; 1,000 warn; 1,200 proposal | Boot 5,000 soft / 6,500 hard (estimated tokens); handover sheet 600 / 900 | Successor created, graded by the [Day-1 check](../handover/DAY1-CHECK.example.yaml); predecessor retired after a 3-day cool-down; owner alone deletes | Ledger row, Day-1 result ([ledger](../handover/ledger.example.yaml)) |
| **Skill** | Weekly lint; unused 90 days; overlap with another skill | 60 soft / 80 hard skills; description 200 / 250 characters | Merge or archive; one canonical skill per job; fixed repeats move to scripts | Lint report, merge note |
| **Script** | Weekly; no reader of its output for 4 weeks; failing 3 days | Each job: measure-only, idempotent, timeout, `KEEP_DAYS` | Retire, or fix and re-register; old outputs expire | Job inventory, last-run table |
| **Rule** | Weekly cap check; a lesson repeated 3 times | Operating rules 1,200 / 1,600; role rules 1,500 / 2,000; summary card 1,000 / 1,300 (estimated tokens) | Distill into one article or one skill step; history to a wiki; never renumber articles | Cap report, amendment note |

## Fleet-level number: weekly maintenance share
`maintenance share = maintenance turns / in-scope turns`, for a named cohort and week (named by its Monday date).
- **Numerator:** conversation turns spent on lifecycle, infrastructure, cleanup or rules upkeep.
- **Denominator:** all conversation turns of that cohort in that week.
- **Target:** at most 20 percent (soft; review after two consecutive weeks above it).
- **Caveat:** turn share is a proxy for effort. Read it with the Day-1 pass rate; a quiet but less productive fleet must not look better by arithmetic alone. "Weekly turnover" is deliberately not used: it reads as the fraction of agents replaced, which is a different number (a count that may be published separately).
- **Status:** the definition and the [offline demo](../zero-token-scheduler/examples/weekly-digest-demo/README.md) run on synthetic data. A multi-week series from production has not been published yet.

## How each layer is kept lean
### Bots
See [lifecycle](../handover/lifecycle.md), [worked trace](../handover/HANDOVER-WORKED-TRACE.md) and [naming and ledger](../handover/NAMING-AND-LEDGER.md). The handover sheet is the only thing that crosses a generation; everything else is re-derived from rules.

### Skills
- **One skill, one job.** A weekly lint checks description length and count against the caps, and flags overlaps.
- **Script or skill?** Use the one yardstick in [SKILL-VS-SCRIPT.md](SKILL-VS-SCRIPT.md): judgement needed is a skill; the same steps with the same result 3 times is a script; a fixed measurement feeding a rare decision is a hybrid.
- **Archive, do not delete silently.** Merged skills leave a one-line "replaced by" pointer.

### Scripts
- Every job declares: measure-only, idempotent, timeout, retention. See [zero-token-scheduler](../zero-token-scheduler/README.md).
- A job whose output nobody reads is retired. A failing job produces a blocker flag, not a retry loop.

### Rules
- Always-read files are capped (see [token caps](../governance/token-caps.example.yaml)). Overflow goes to a wiki.
- **Lessons loop:** an agent records a one-line lesson. When the same lesson appears three times it is promoted into a rule, a skill step, or a script (script if it is a fixed repeat). Once absorbed, the original lesson line is retired.

## Who runs this
The layers are kept by a small set of foundation roles with one writer per artifact and no self-approval; see the [foundation team](../governance/FOUNDATION-TEAM.md) for roles, boundaries and the closed loop.

## Read-only health dock
A monthly auditor reads the ledger, job inventory, cap report and lint report and writes one bounded report. It **proposes and stops**: it has no write access to rules, skills, scripts or bots. Stewards mutate, the owner approves anything irreversible. Because it runs monthly and is idle between runs, it is exempt from daily patrols and from idle auto-retirement (otherwise the lifecycle collector would retire it). The exemption is listed in the ledger, not implied. See [external bot onboarding](../external-bots/EXTERNAL-BOT-ONBOARDING.md) for how a specialist diagnostic bot is admitted into this role.

## Enforcement, stated honestly
| Control | Enforcement |
|---|---|
| Entry counts, cap checks, job inventory, maintenance share | `technically_enforced` (scripts, zero model calls during collection) |
| Day-1 check result gates routing | `technically_enforced` when the router reads the check result; the example check is policy until run in a real fleet |
| Deletion after cool-down | `owner_mediated` |
| Health dock may not write | `owner_mediated` (account permissions plus steward review); `prompt_only` where the platform cannot restrict it |
| Lessons promotion | `owner_mediated` (rules steward reviews) |

## What is not claimed
No claim is made that 1,200 entries or 20 percent is optimal. They are local operating thresholds. Production effect on business outcomes is not published here.
