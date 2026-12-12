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
| **Bot** | 400 / 800 entries re-read; 1,000 warn; 1,200 proposal | Boot 5,000 soft / 6,500 hard (estimated tokens); handover sheet 600 / 900 | Successor created, graded by the [Day-1 check](../handover/DAY1-CHECK.example.yaml); predecessor retired once Day-1 and the handover gate pass, then a 3-day (72 h) cool-down, then the owner alone decides deletion | Ledger row, Day-1 result ([ledger](../handover/ledger.example.yaml)) |
| **Skill** | Weekly lint; unused 90 days; overlap with another skill | 60 soft / 80 hard skills; description 200 / 250 characters | Merge or archive; one canonical skill per job; fixed repeats move to scripts | Lint report, merge note |
| **Script** | Weekly; no reader of its output for 4 weeks; failing 3 days | Each job: measure-only, idempotent, timeout, `KEEP_DAYS` | Retire, or fix and re-register; old outputs expire | Job inventory, last-run table |
| **Rule** | Weekly cap check; a lesson repeated 3 times | Operating rules 1,200 / 1,600; role rules 1,500 / 2,000; summary card 1,000 / 1,300 (estimated tokens) | Distill into one article or one skill step; history to a wiki; never renumber articles | Cap report, amendment note |

## Fleet-level number: weekly maintenance share
`maintenance share = maintenance turns / in-scope turns`, for a named cohort and week (named by its Monday date).
- **Numerator:** conversation turns spent on lifecycle, infrastructure, cleanup or rules upkeep.
- **Denominator:** all conversation turns of that cohort in that week.
- **Target:** at most 20 percent (soft; review after two consecutive weeks above it).
- **Caveat:** turn share is a proxy for effort. Read it with the Day-1 pass rate; a quiet but less productive fleet must not look better by arithmetic alone. "Weekly turnover" is deliberately not used: it reads as the fraction of agents replaced, which is a different number (a count that may be published separately).
- **Status:** the definition and the [offline demo](../zero-token-scheduler/examples/weekly-digest-demo/README.md) run on synthetic data. One **real** recorded week exists (below); the weekly series is now appended by a scheduled job and is not yet long enough to publish as a trend.

## Production snapshot
Measured on 2026-12-11 in the operator's deployment, counts only: no names, identifiers or business domains. Each row says how it was measured. Nothing here is estimated unless the row says so.

| Measure | Value | How it was measured |
|---|---|---|
| Active agents | **43** | Daily counter script (one row per agent per morning), today's rows |
| Output-facing roles | **22** (operations 7, research 9, development 6) | Role label in each agent's name |
| Foundation roles | **14** | Role label in each agent's name |
| Other | **7** (1 general assistant, 1 app-maintenance role, 5 pilot-team roles) | Same |
| Agents mid-handover / marked retired | **2** / **0** | Name markers; retired agents are deleted after the 3-day cool-down, so 0 is the normal state |
| Role families in the ledger | **46** (41 active, 5 retired) | Generated ledger file |
| Agents with a numbered address | **37** of 43 | Address = family letters + generation number |
| Of those, generation 2 or higher | **24** of 37 (highest generation: 8) | Parsed from the address |
| Completed handovers (implied) | **69** | Sum of generation numbers (106) minus the 37 first generations. *Inferred from the naming convention, not read from an event log* |
| Scheduled jobs | **54 distinct jobs** in **913 daily slots** | Scheduler config parsed on 2026-12-11. 41 run daily, 13 weekly (10 Monday, 2 Sunday, 1 Thursday). Eight daily jobs repeat several times a day (every 5 minutes to every few hours), which is why slots exceed jobs |
| Jobs with no model call | **53** of 54 | Script review. The other one is a weekly skill-health check whose scripted check is followed by one model-judgement step |
| Scheduler runs on 2026-12-11 (to 20:21 JST) | **464** slots executed; **318** slots coalesced or missed after one scheduler gap earlier that day | Scheduler run ledger. The gap was handled by the catch-up policy, and is listed because it happened. Jobs always exit 0 by design and report their own status line instead (next row) |
| Morning status reports on 2026-12-11 | **41**: 26 normal, 7 attention, 2 abnormal, 6 unverified | Status line of each job's report. The monitors raise problems; they are not all green |
| Skills | **58** against 60 soft / 80 hard | Directory count of the skill folder |
| Last weekly cap check (2026-12-07) | **9 hard** and **71 soft** breaches, 54 skills then | Cap-check script output. Hard breaches were rule files over their cap. Caps are policy with a weekly report, **not** a state the fleet always meets |

### Weekly maintenance share: the one recorded week
The weekly line is derived from the daily counter ledger: growth in each agent's chat-log entries over 7 days. The line below was written by an agent routine; a scheduled script that applies the same rule (agents missing at either end of the window, or reset by a handover, are skipped) was added on 2026-12-07.

| Week starting | Entries added | Lifecycle upkeep | Other foundation | Output-facing |
|---|---|---|---|---|
| 11/29 | 12,566 | **7%** | **34%** | **59%** |

Classes, by current role label: *lifecycle upkeep* = the lifecycle-support and patrol role families plus anything marked mid-handover or retired; *other foundation* = remaining foundation roles; *output-facing* = everything else. The 20 percent target and its alert apply to **lifecycle upkeep only**. Read plainly: upkeep for the agent lifecycle was small that week, but all foundation work together was about 41 percent of activity, which is more than the headline suggests and is the number to watch when you copy this design. **The next scheduled line is Sunday 2026-12-13**, and a multi-week series will be published here once it exists.

### What is still not measured here
- **Token share.** The share above counts chat-log entries. Tokens per class are not measured; any "under 10 percent of tokens" statement would be an operator estimate and is not made here.
- **Day-1 pass rate.** Real pass or fail counts of the Day-1 check are not yet tallied.
- **Handover count from events.** The 69 is inferred from addresses.
- **Business outcome.** No claim about output quality or revenue.
- **Cap compliance over time.** One weekly cap report is quoted; no trend.
- **Independent verification.** All numbers are the operator's own measurements, reproducible only inside the private deployment.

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

## Relation to Agent Lifespan Engineering
[AgingBench](https://arxiv.org/abs/2605.26302) names four ways deployed agents age. The layers above were designed from operating experience, not from this paper; the table only shows where each mechanism is addressed here. The mapping is a design correspondence, not a measured result.

| Aging mechanism (AgingBench) | Where this metabolism addresses it |
|---|---|
| **Compression aging** | Bot layer: decisions are kept in files, and the one-sheet handover is all that crosses a generation ([lifecycle](../handover/lifecycle.md)) |
| **Interference aging** | Skill and script layers: caps, merge, archive and retirement keep similar items from piling up |
| **Revision aging** | Rule layer: capped canonical rule files, re-reads at 400 / 800 entries, lessons distilled into one article |
| **Maintenance aging** | Day-1 state check before a successor takes the role; separated foundation roles and the read-only health dock review changes |

See also the research context section in the [README](../README.md).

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
