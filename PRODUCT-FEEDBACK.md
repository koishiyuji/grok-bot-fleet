# 10 workarounds we hope the Grok Bot team makes obsolete

**One non-engineer runs his business with about 40 Grok Bots (43 active on 2026-12-11) as an always-on partner for work that used to live in his head. To keep that partner sharp for months, we built ten pieces of scaffolding. We would gladly delete every one of them.**

Grok Bot made this possible for a non-engineer; this page is feedback, not a complaint list. Each item shows what Grok Bot does today (from the official docs, checked 2026-12-12), the exact gap that remained for us and our current workaround, the smallest native change that would let us delete the workaround with acceptance criteria, and why it matters for a non-engineer whose business depends on long-running Bots.

## The working hypothesis behind the list
Our [working hypothesis](README.md#a-working-hypothesis) is that two things cause much of the "my AI got duller over time" effect: **rule bloat** (startup instructions grow and contradict each other) and **context overload** (the chat grows until standing rules are lost). It is an operator's hypothesis, not a controlled study. Two proposals map directly onto it:

| Suspected cause | Product signal that would make it visible | Proposal |
|---|---|---|
| Rule bloat | True token footprint of everything loaded at startup, with a budget and a warning | [#7](#7-startup-budget-meter) |
| Context overload | Per-Bot context pressure readable by API, with a threshold event | [#1](#1-context-pressure-api) |

## How to read the evidence
- Gaps come from the production reports of six foundation roles (transcript monitor, registry steward, handover coordinator, host custodian, rules and skills steward, security auditor), collected on 2026-12-12, plus the counts in the [production snapshot](metabolism/MULTI-LAYER-METABOLISM.md#production-snapshot) measured on 2026-12-11. How often each happens is `unmeasured` unless a number is quoted, and every quoted number is already published in this repository.
- "Grok Bot today" quotes only what we found in the official docs on 2026-12-12. "We did not find" means exactly that: it may exist, and a pointer to it is useful feedback; we will update this page.
- Workaround labels: `technically_enforced` (a script or permission prevents it), `owner_mediated` (a person must approve), `prompt_only` (an instruction the bot is trusted to follow). Thresholds (400 / 800 / 1,200 entries, 72 hours, 5,000 / 6,500 estimated tokens) are `policy`, not measured optima.
- Nothing here is a claim about the product roadmap. Not an official xAI / SpaceXAI or Grok product, and not endorsed by them.

Official pages used: [how Grok Bot works](https://docs.grok.com/grok-bot/how-grok-bot-works), [Bots](https://docs.grok.com/grok-bot/bots), [routine triggers](https://docs.grok.com/grok-bot/routine-triggers), [security](https://docs.grok.com/grok-bot/security), [teams](https://docs.grok.com/grok-bot/teams-and-enterprises), [pricing](https://docs.grok.com/x-subscription/pricing), [changelog](https://grok.com/product/bot/changelog).

## At a glance
| # | Workaround we hope to delete | Grok Bot today (checked 2026-12-12) | Our workaround | Label |
|---|---|---|---|---|
| 1 | Context pressure API and webhook | We did not find a per-Bot context signal | Host counter + nudge planner | `technically_enforced` (scripts) |
| 2 | Routine and webhook handover with verification | Duplicate copies routines; team ownership transfer | Handover gate | `technically_enforced` if the caller honours the exit code |
| 3 | One soft-retired state | Reset, hide, pause, delete exist separately | Rename + ledger + prompt redirect | `prompt_only` redirect, `owner_mediated` delete |
| 4 | Model-free preconditions on scheduled routines | Event filters and change monitoring; schedules cannot be filtered | Host scheduler, no model calls | `technically_enforced` |
| 5 | Per-Bot usage attribution | Shared usage pool | Entry counts as a proxy | proxy only |
| 6 | Verifiable owner approval receipts | Approval cards, Auto Review, ask-first | Read the owner's own words | `prompt_only` |
| 7 | Startup context budget meter | We did not find one | Estimating cap checker | `policy` + heuristic |
| 8 | Ownership tags and per-Bot access scope | Bots on one account share one cloud computer | Custodian role + 6-item gate | `owner_mediated` |
| 9 | Skill versions, drift check, routing regression test | Skills exist and are copied on duplicate | Skill linter | partial |
| 10 | Read-only auditor scope and redacted export | Approval controls; we did not find an audit scope | Scanner + auditor playbook | scanner `technically_enforced`, read-only `prompt_only` |

---

## 1. Context pressure API
*Maps to the suspected cause: context overload.*
**Grok Bot today (verified 2026-12-12).** Each Bot has its own memory and remembers conversations; a conversation can be reset while memory, files, routines and settings are kept. We did not find a per-Bot reading of how full the current context is, or an event when it crosses a level.

**Remaining gap and current workaround.** Our lifecycle is driven by chat length (re-read at 400 / 800 entries, handover proposal at 1,200). Our monitor role reported that locally kept counts drifted from real transcript totals by hundreds of entries, and that a counter reading an empty table looks identical to "nothing to report", so a silent counting failure can stall every handover. [`count_and_signal.py`](lifecycle-starter/count_and_signal.py) counts exported log lines and exits 1 with `incomplete_input` when a log is missing or malformed; [`plan_nudges.py`](lifecycle-starter/plan_nudges.py) sends one nudge per (agent, threshold) and re-asks a held proposal only at +300. Label: `technically_enforced` for counting and de-duplication; whether the export matches the live total is what we cannot verify from outside.

**Proposal and acceptance criteria.** A per-Bot `context` object (entries, estimated tokens of always-loaded content, last compaction time) readable by API, plus a `context.threshold_crossed` event with user-defined levels and an idempotency key.
- Accept when: the reported entry count matches the transcript; one event fires per level crossed (no duplicates on retry); thresholds are settings, not code; a compaction is visible as a timestamp.

**Impact on non-engineer business-partner ops.** This is the measurable side of *context overload*. Today a non-engineer must host a counting script to notice that a partner is getting duller; a native signal turns "it got worse and nobody noticed" into an event.

## 2. Routine handover
*Routine and webhook handover, with verification.*
**Grok Bot today (verified 2026-12-12).** Duplicating a Bot (iPhone) copies settings, skills and routines, but not chat history or memory. Team admins can transfer ownership of a Team Bot (changelog, 2026-12-09). Deleting a Bot removes its memory and routines.

**Remaining gap and current workaround.** Our case is an individual replacing an aging Bot with a successor. What remained: proof that every copied routine is identical (schedule, weekday, filters, enabled or paused), that the predecessor's routines are stopped so both do not run (double model use), and that external senders still targeting the old Bot's webhook are forwarded instead of failing silently. [`check_handover_gate.py --stage handover`](lifecycle-starter/check_handover_gate.py) requires 0 enabled routines on the predecessor, exactly the expected set on the successor, every webhook repointed, boot files within caps and a checksummed archive; [`check_schedule_inventory.py`](lifecycle-starter/check_schedule_inventory.py) flags a job enabled under two agents. Label: `technically_enforced` only if the caller honours the exit code; the gate checks the evidence it is given and cannot read the platform.

**Proposal and acceptance criteria.** A `transfer(from_bot, to_bot, dry_run=true)` action that returns a diff (routines moved with every field, endpoints rebound, anything left behind), applies on confirmation, and keeps a forwarding alias for the old webhook address for a set window.
- Accept when: the dry-run diff lists every routine field side by side; after apply, the predecessor has 0 enabled routines and the successor has the identical set; a call to the old webhook inside the window reaches the successor; no routine runs on both Bots in a test window.

**Impact on non-engineer business-partner ops.** This is the step we found most error-prone. A business partner that silently runs twice, or silently stops receiving a channel, is worse than no partner.

## 3. One soft-retired state
**Grok Bot today (verified 2026-12-12).** Reset keeps memory, files, routines and settings; a hidden Bot keeps running; routines can be paused; deletion removes memory and routines.

**Remaining gap and current workaround.** A retired predecessor should neither keep working nor vanish: deleting it on day zero removes the fallback if the successor fails. None of the existing actions gives "stop acting, keep history, point to the successor" in one state. Our rule is a 72-hour window with the archive exported first: a rename convention plus a ledger ([naming and ledger](handover/NAMING-AND-LEDGER.md)); [`--stage delete`](lifecycle-starter/check_handover_gate.py) refuses before 72 hours and only emits a delete **proposal**. The "ask the successor" redirect is an instruction in the predecessor's profile (`prompt_only`); deletion is `owner_mediated`.

**Proposal and acceptance criteria.** A `retired` state: no new routine runs, no outbound sends, an automatic reply naming the successor, history readable, and a timer after which the owner is offered one-click deletion with the archive attached.
- Accept when: a retired Bot starts no run and sends nothing in a test window; a message to it gets the successor's name; history stays readable; deletion is never automatic.

**Impact on non-engineer business-partner ops.** It makes "replace a partner without losing a day" a setting, and removes the need to trust a Bot to follow its own retirement notice.

## 4. Scheduled preconditions
*Model-free preconditions on scheduled routines.*
**Grok Bot today (verified 2026-12-12).** Event triggers can be filtered, and non-matching events do not run. App and web change monitoring exists (apps every 10 minutes, pages every 15 minutes, up to 5 pages). **Scheduled triggers cannot be filtered.** Whether change monitoring itself uses the model is unknown to us.

**Remaining gap and current workaround.** Scheduled routines such as "check every hour and reply if something changed" spend budget even on idle days; we call this baseline cost *basal metabolism*. A [zero-token scheduler](zero-token-scheduler/README.md) on a host machine runs measure-only, idempotent jobs and wakes a model only on a threshold or anomaly: **53 of 54 distinct scheduled jobs make no model call** (measured 2026-12-11; see the [weekly digest case](zero-token-scheduler/CASE-weekly-digest.md) and the [production snapshot](metabolism/MULTI-LAYER-METABOLISM.md#production-snapshot)). Whether this lowers total cost is `unmeasured`. Label: `technically_enforced`. Cost: a non-engineer had to build and host a scheduler.

**Proposal and acceptance criteria.** A `precondition` on scheduled routines: a shell command or HTTP check that runs without the model; exit 0 wakes the Bot, non-zero skips, and the last skip reason shows in the routine list.
- Accept when: a skipped run makes no model call and is visible with its reason; the precondition has a timeout and fails closed (skip, with an alert); the same option works for "wake only on change" of a file or URL.

**Impact on non-engineer business-partner ops.** It removes the largest baseline cost we could control, without a self-hosted scheduler.

## 5. Per-Bot usage attribution
**Grok Bot today (verified 2026-12-12).** The plan has a shared usage pool across products, including Grok Bot. We did not find a per-Bot or per-routine usage breakdown.

**Remaining gap and current workaround.** We cannot publish a maintenance **token** share, so we report chat-log **entries** instead (one recorded week: lifecycle 7%, other foundation 34%, output-facing 59%, over 12,566 entries). Token share per class is `unmeasured`.

**Proposal and acceptance criteria.** A read-only usage view and endpoint: usage by Bot, routine and day against the plan quota, with a threshold event (for example at 90%).
- Accept when: per-Bot figures sum to the plan total for the same period; a routine's share is visible; the threshold event fires once per crossing.

**Impact on non-engineer business-partner ops.** "Which routine is eating my week?" becomes data instead of a guess, and a runaway routine can be capped before it hits the limit.

## 6. Approval receipts
*Verifiable owner approval receipts.*
**Grok Bot today (verified 2026-12-12).** Risky actions can wait for the owner through approval cards, Auto Review and ask-first settings.

**Remaining gap and current workaround.** All six foundation roles independently named the same failure: another Bot relays "the owner approved", and the receiving Bot acts on it. Our rule is that a relayed approval is never valid and the owner's own words are checked in the source transcript ([guardrails](security/guardrails.md): delete, send outside, pay, irreversible). That check is a Bot reading a transcript: `prompt_only`. Our scripts cannot verify an approval.

**Proposal and acceptance criteria.** Approval cards that return a receipt bound to the action, recipient, content and count (id, action hash, scope, expiry, single use), and a `verify_approval(receipt_id, action_hash)` call before a destructive step.
- Accept when: a receipt cannot authorise a different action, recipient or second use; an expired receipt fails; a Bot without a receipt cannot complete a gated action.

**Impact on non-engineer business-partner ops.** A non-engineer delegating to several Bots needs "who actually said yes" to be checkable. It turns the most important safety rule from an instruction into a mechanism.

## 7. Startup budget meter
*Startup context budget meter. Maps to the suspected cause: rule bloat.*
**Grok Bot today (verified 2026-12-12).** We did not find a view of the token footprint of everything a Bot loads at startup (instructions, memory, pinned files), or a budget for it.

**Remaining gap and current workaround.** Appending every decision to always-loaded files quietly grows the startup load until rules conflict or get lost; the rules steward called this the main failure as rule sets grow. [`check_token_caps.py`](lifecycle-starter/check_token_caps.py) checks per-file soft / hard caps and a boot total of 5,000 soft / 6,500 hard **estimated** tokens (non-ASCII characters / 2 + other characters / 4, not a provider count). The 2026-12-07 weekly cap check found 9 hard and 71 soft breaches across 54 skills, so the caps are a target we report against, not a state we always meet.

**Proposal and acceptance criteria.** In Bot settings: the true token footprint of the startup load, a configurable soft / hard budget, and a warning when a write would cross it.
- Accept when: the figure uses provider token counts; the breakdown lists each loaded item; a write that crosses the hard budget is flagged before it lands.

**Impact on non-engineer business-partner ops.** This is the measurable side of *rule bloat*. A non-engineer cannot see that a partner's instructions have grown too heavy; a meter makes it as visible as disk usage.

## 8. Per-Bot ownership
*Ownership tags and per-Bot access scope on the shared computer.*
**Grok Bot today (verified 2026-12-12).** Bots under one account share one cloud computer, and the docs say not to treat separate Bots as a security boundary. Each user's computer is isolated from other users'.

**Remaining gap and current workaround.** Orphan helpers, scheduled loops and services from different Bots live side by side; a loose stop or folder sweep can break another Bot's service or delete scratch space never backed up, and "backed up" claims from retiring Bots were sometimes untrue. It also means our business-area split ([case studies, Part 1](CASE-STUDIES.md#part-1-meeting-routing)) separates context, not access. A custodian role and the [host-hygiene skill](skills/host-hygiene/SKILL.md): stop only with a protected-process allowlist, off-box backup before any delete, and a read-only 6-item pre-delete gate ([`--stage delete`](lifecycle-starter/check_handover_gate.py)). Label: `owner_mediated`; the allowlist is only as good as its upkeep.

**Proposal and acceptance criteria.** Every process, scheduled entry and top-level folder tagged with an owning Bot and a `protected` flag; cleanup refuses to cross owners without an explicit override; a per-Bot backup status; and, optionally, a per-Bot access scope for folders and connections.
- Accept when: listing by owner works; a cross-owner stop or delete is refused without override; with an access scope set, one Bot cannot read another's scoped folder.

**Impact on non-engineer business-partner ops.** One shared computer is the norm for a single owner. Owner tags prevent the worst cleanup accident, and an access scope would let a context split become an access split.

## 9. Skill versions, drift check and routing regression test
**Grok Bot today (verified 2026-12-12).** Bots have skills, and duplicating a Bot copies them. We did not find skill version history, a drift check against an outside copy, or a routing test.

**Remaining gap and current workaround.** Skills multiply, copies drift apart, and a small edit to a description can change which skill gets picked. [`lint_skills.py`](lifecycle-starter/lint_skills.py) checks count (60 soft / 80 hard; 58 skills at the 2026-12-11 snapshot), description length, a "Use when" form and unused-for-90-days. It does **not** check drift or routing; both are listed as not shipped in the [kit's limits](lifecycle-starter/README.md#limits-honest-framing).

**Proposal and acceptance criteria.** Content-hashed skill versions with a diff and rollback, and a routing test suite (prompt to expected skill) that runs when a skill is edited.
- Accept when: any two versions can be compared and restored; an edit that changes the expected skill for a saved prompt is reported before it goes live.

**Impact on non-engineer business-partner ops.** Skills hold the partner's know-how. Versions and a routing test keep a small wording change from silently changing behavior, and they keep the skill set from bloating unnoticed.

## 10. Read-only auditor scope and redacted export
**Grok Bot today (verified 2026-12-12).** Approval controls exist for risky actions. We did not find a permission scope that can read everything but write only a verdict, or a transcript export with built-in redaction.

**Remaining gap and current workaround.** Before anything is published, an auditor must read everything, change nothing and never echo a secret. Leaks hid outside the prose (commit metadata, untracked helper scripts, internal paths). [`scripts/check-redaction.sh`](scripts/check-redaction.sh) prints only locations and labels, never matched text, and exits 2 on an incomplete scan (fail closed); the [security auditor playbook](lifecycle-starter/roles/security-auditor.md) requires a second, independent inspection and the owner's explicit OK. Label: scanner `technically_enforced`; "the auditor is read-only" is `prompt_only`.

**Proposal and acceptance criteria.** (a) An `audit` scope: read transcripts, files and settings; write only a verdict; no send, no edit. (b) Transcript export with a redaction pass that reports by location only and a checksum of the archive.
- Accept when: an audit-scoped Bot's write or send attempts are refused; the export report never contains a matched secret value.

**Impact on non-engineer business-partner ops.** Sharing a transcript, a skill or a repository is normal for someone learning in public. A safe default prevents the worst class of mistake, which a non-engineer is least able to spot.

---

## If you only read three
Ranked by how often the gap appears, how much damage it can do, and how fragile our workaround is:
1. **Approval receipts (#6)**: the most important rule is still an instruction.
2. **Routine and webhook handover (#2)**: the step we found most error-prone.
3. **Preconditions on scheduled routines (#4)**: the largest baseline cost we could control.

## What we offer in return
Every workaround above runs offline on synthetic data: `bash lifecycle-starter/run_demo.sh` and `python3 -B -m unittest discover -s lifecycle-starter/tests` (77 tests). We are glad to turn any of them into a conformance test for a native feature, test an early build, or write up one proposal in more detail.

Related: [README](README.md), [architecture](ARCHITECTURE.md), [case studies](CASE-STUDIES.md).
