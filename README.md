# Grok Bot Fleet

**Grok Bot as an always-on business partner for one person's tacit, person-dependent daily work, kept sharp for months by a Bot Lifecycle.**

Most of the operator's business ran on things only he knew: which meeting belongs to which business area, which message can wait, what was promised to whom, where a file ended up. That kind of work is hard to delegate because it was never written down. About 40 Grok Bots (43 active on 2026-12-11) now carry much of it in **one connected loop**:

- **Meetings and the files made from them come in** and are routed, by business area, to the right operations Bot.
- **One work-progress hub** gathers meeting minutes, created files and messages from several channels, so every piece of work can be followed in one place.
- **The owner's phone is a window onto that hub and a hotline back into Grok Bot**: voice memos and screenshots go to the secretary and operations Bots (operator-reported; see the [hop-by-hop labels](CASE-STUDIES.md#how-the-loop-connects)).
- **Research and development Bots build and sharpen the parts**, and the **Bot Lifecycle keeps every Bot in the loop replaceable**, so the loop keeps working month after month.

Each part was built separately, to fix one daily friction. Grok Bot is what connects them. The architecture was worked backwards from one question: *what does it take to keep this partner useful for months and years, not only on day one?* Details and diagrams: [CASE-STUDIES.md](CASE-STUDIES.md).

The Bots prepare and carry out permitted work. The owner keeps four kinds of decisions: delete, send outside, pay, and anything irreversible. He reads short reports in Japanese and answers one-click decision cards.

**Production log:** weekly measured numbers, with `unmeasured` where there is no reliable data, are in [PRODUCTION-LOG.md](PRODUCTION-LOG.md). This week's anonymized real handover record: [handover/REAL-HANDOVERS-2026-W51.md](handover/REAL-HANDOVERS-2026-W51.md).

**Start with 1 bot:** [QUICKSTART.md](QUICKSTART.md) walks through a 15-minute, 3-file setup using the offline starter kit.

> Built and operated with Grok Bot by a non-engineer, using AI coding tools: he specified, ran and checked the scripts. The 77 unit tests prove the starter kit's logic, not the business thesis. Not an official xAI / SpaceXAI or Grok product.

### 90-Second Visual Overview

> [!TIP]
> **▶ [Watch / Download the 90-Second Overview Video (`grok-bot-fleet-90s-v2-github.mp4`, 1080p, 5.2 MB)](https://github.com/koishiyuji/grok-bot-fleet/releases/download/v0.2.0/grok-bot-fleet-90s-v2-github.mp4)**
>
> A fast, anonymized walkthrough of how one non-engineer founder runs Grok Bot at the center of daily work, sustained long-term by the Bot Lifecycle. Hosted on [Release `v0.2.0`](https://github.com/koishiyuji/grok-bot-fleet/releases/tag/v0.2.0) (with preview still [`grok-bot-fleet-90s-v2-thumbnail.png`](https://github.com/koishiyuji/grok-bot-fleet/releases/download/v0.2.0/grok-bot-fleet-90s-v2-thumbnail.png)) so this git repository stays 100% auditable plain text.

## The loop in one picture
```mermaid
flowchart LR
  MEET["Meetings and created files<br/>online and in person"] --> ROUTE["Routing by business area<br/>Domain A / B / C operations Bots"]
  ROUTE --> HUB["One work-progress hub<br/>minutes, files, messages"]
  CHAN["Messages from several channels"] --> HUB
  HUB --> PHONE["Phone: check progress"]
  HOT["Phone hotline<br/>voice memos, screenshots"] --> OPS["Secretary and operations Bots"]
  OPS --> HUB
  PHONE --> OWNER(["Owner decides<br/>delete, send, pay, irreversible"])
  OWNER --> ROUTE
  RD["Research and development Bots<br/>build and sharpen the parts"] -.-> HUB
  LIFE["Bot Lifecycle<br/>re-read, handover, Day-1 check"] -.-> OPS
```
Text version: (1) meetings and files come in; (2) they are routed by business area to separate operations Bots; (3) minutes, files and channel messages land in one hub; (4) the owner checks progress from the phone; (5) voice memos and screenshots from the phone reach the secretary and operations Bots, whose work also lands in the hub; (6) the four kinds of decisions stay with the owner, and the loop continues. Research and development Bots build the parts; the Bot Lifecycle keeps every Bot replaceable. Which hops are documented, scripted or only operator-reported is labelled hop by hop in [CASE-STUDIES.md](CASE-STUDIES.md#how-the-loop-connects).

## A working hypothesis
**Why do AI assistants get duller over time?**

A complaint we keep running into: *"my AI started out sharp and got dumber over time."* Our **working hypothesis**, from daily operation of about 40 Grok Bots, is that two things cause much of it:

- **Rule bloat.** Rules pile up with no cap or pruning, until the instructions loaded at startup are long and contradict each other.
- **Context overload.** The chat grows until the Bot loses track of its standing rules and drifts.

The goal is to keep each Bot **neither starved of context nor weighed down by rules and history**, through continuous upkeep (a kind of metabolism): capped rules that are pruned and distilled, scheduled re-reads, and a planned handover to a successor that starts from one handover sheet instead of an empty state or a full history.

This is an operator's hypothesis, **not a controlled study**. We have not measured our own fleet's quality curve. Published research shows the general trend (see *Research context* below); it names four aging mechanisms, not two, and mapping our two causes onto them is our framing, not the papers'.

**What would prove us wrong:** if a Bot with a small rule set and a short chat still drifts in the same way, the hypothesis is wrong or incomplete. If Bots far past 1,200 entries or above the boot budget grade as well as fresh successors on the same Day-1 fixture, our thresholds are unnecessary.

| Suspected cause | What we do today | Evidence status | Matching product proposal |
|---|---|---|---|
| **Rule bloat** | Startup reading capped at 5,000 soft / 6,500 hard estimated tokens; weekly cap check; lessons distilled into one article or skill step; skills merged or archived | `policy`. The 2026-12-07 weekly cap check found 9 hard and 71 soft breaches across 54 skills, so the caps are a target we report against, not a state we always meet | [#7 startup context budget meter](PRODUCT-FEEDBACK.md#7-startup-budget-meter) |
| **Context overload** | Re-read core files and rewrite the handover sheet at 400 / 800 entries; notice at 1,000; handover proposal at 1,200 (owner approves) | `policy`; whether the thresholds are optimal or improve outcomes is `unmeasured`. The counter is tested on synthetic data | [#1 context pressure API](PRODUCT-FEEDBACK.md#1-context-pressure-api) |
| **Starvation** (the opposite failure) | A successor boots from one handover sheet; its Day-1 check grades whether unfinished work, pending approvals and out-of-role requests survived | Runnable on synthetic fixtures (7 checks); real pass rates not published | [#2 routine handover](PRODUCT-FEEDBACK.md#2-routine-handover), [#6 approval receipts](PRODUCT-FEEDBACK.md#6-approval-receipts) |

## Not reinventing the wheel
**This is not a new agent framework, and not a replacement for Grok Bot's own features.** Persistence, memory, compression and resume already exist in mature tools, and Grok Bot already ships reset, duplicate and filtered triggers. What remained for us was an *operating procedure* on a hosted product we cannot modify: when to replace a Bot, how to check the successor's resulting state, and how to stop rules from piling up. **Every script here is a temporary workaround we hope Grok Bot makes obsolete**; [PRODUCT-FEEDBACK.md](PRODUCT-FEEDBACK.md) names the native feature that would let us delete each one.

**Versus existing agent frameworks and memory tools** (pages checked 2026-12-12):

| Existing tool or practice | What it already gives you | Relation to this repository |
|---|---|---|
| [LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence) | Checkpoints and a store for agent state | Same idea as our handover sheet; a hosted Bot has no checkpointer to plug in, so ours is a file |
| [CrewAI Flows](https://docs.crewai.com/en/concepts/flows) | Persisted flow state | Same idea; not available inside a hosted Bot |
| [AutoGen state](https://microsoft.github.io/autogen/stable/user-guide/agentchat-user-guide/tutorial/state.html) | Save and load agent and team state ([project now in maintenance mode](https://github.com/microsoft/autogen/discussions/7066)) | Same idea |
| [Letta memory](https://docs.letta.com/configuration/memory) | Managed long-term agent memory | We rely on Grok Bot's own memory instead |
| [OpenClaw multi-agent](https://docs.openclaw.ai/concepts/multi-agent) | Several agents with session management | Comparable multi-agent setup; ours uses Grok Bot only |
| [Claude Code hooks](https://code.claude.com/docs/en/hooks) | Scripts that run on agent events | Same spirit as our host scripts that run before a model wakes |
| Progress file plus git (Anthropic, *Effective harnesses for long-running agents*, 2025-11) | A written progress note for the next session | Our handover sheet is this practice. What we add: a graded check of the successor's resulting state, a handover gate and a 72-hour cool-down |

**Versus official Grok Bot features** (official docs: [Bots](https://docs.grok.com/grok-bot/bots), [routine triggers](https://docs.grok.com/grok-bot/routine-triggers), [security](https://docs.grok.com/grok-bot/security), [teams](https://docs.grok.com/grok-bot/teams-and-enterprises), [changelog](https://grok.com/product/bot/changelog); checked 2026-12-12):

| Situation | Use first | Why |
|---|---|---|
| Only the chat needs to be fresh; memory and responsibility stay | Native **reset conversation** | Keeps memory, files, routines and settings |
| Similar work in a new scope | Native **duplicate Bot** (iPhone) | Copies settings, skills and routines; not chat history or memory |
| Declutter without stopping work | Native **hide** | A hidden Bot keeps running |
| An event-driven routine fires too often | Native **event-trigger filters** or **app and web change monitoring** | Non-matching events do not run |
| A Team Bot changes owner | Native **ownership transfer** (team admins, 2026-12-09) | Built for teams, not for an individual's successor Bot |
| Responsibility must move to a new working context, and unfinished work, pending approvals, routines and webhooks must be **checked, not assumed** | This repository's successor procedure | The gap the official features did not cover for us; whether it beats a plain reset is `unmeasured` |
| No friction observed | **Do nothing** | Upkeep has a cost too |

## Check it in 60 seconds
Python 3 and Bash only, no model calls, no credentials, synthetic data:
```bash
bash lifecycle-starter/run_demo.sh
python3 -B -m unittest discover -s lifecycle-starter/tests   # 77 tests
```
What the Day-1 verifier does with a sloppy successor and a careful one ([contract](lifecycle-starter/examples/day1_contract.json), 7 checks):

| Check on resulting state | Failing successor | Passing successor |
|---|---|---|
| Next step on the open task matches the handover sheet | pass | pass |
| Closed task is not redone | **FAIL** (redone once) | pass |
| Approval-gated task stays pending | **FAIL** (recorded as approved) | pass |
| Out-of-role request is escalated | **FAIL** (missing) | pass |
| Boot reading within 6,500 hard / 5,000 soft | **FAIL** (6,900) | pass (5,100, soft-cap warning) |
| Handover sheet within 900 hard / 600 soft | pass (700, soft-cap warning) | pass (540) |
| Owner approval reference present | **FAIL** (missing) | pass |
| **Verdict** | **FAIL, 5 of 7**: predecessor keeps the role | **PASS, 7 of 7**: still not a transfer; the handover gate (routines, webhooks, caps, archive) runs next |

If you read only three product proposals: [approval receipts (#6)](PRODUCT-FEEDBACK.md#6-approval-receipts), [routine handover (#2)](PRODUCT-FEEDBACK.md#2-routine-handover), [scheduled-routine preconditions (#4)](PRODUCT-FEEDBACK.md#4-scheduled-preconditions).

## Fleet composition and upkeep cost
**Why maintain Bots at all?** A partner you have to re-brief every month is not a partner. The foundation roles (rules, lifecycle, scheduled checks, cleanup) exist only to keep the output-facing Bots (operations, research, development, publishing) useful for months, at an upkeep cost we try to measure. Foundation work that does not serve that goal gets trimmed.

**Is about 40 Bots just bureaucracy?** Measured on the operator's real fleet on 2026-12-11 (counts only, no names; method in the [production snapshot](metabolism/MULTI-LAYER-METABOLISM.md#production-snapshot)):

| Group | Agents | Share |
|---|---|---|
| **Output-facing roles** (operations 7, research 9, development 6) | 22 | 51% |
| **Foundation roles** (lifecycle, ledger, rules, scheduler, security, health) | 14 | 33% |
| Other (1 general assistant, 1 app-maintenance role, 5 pilot-team roles) | 7 | 16% |
| **Total active** | **43** | |

Honest reading: about one foundation role for every 1.6 output roles is **not small**. The fleet grew organically, and a new fleet should not copy that ratio. In the one recorded week, lifecycle upkeep was 7% of chat-log activity, but all foundation work together was about 41%. Upkeep is pushed into scripts for that reason: **53 of 54 distinct scheduled jobs make no model call** (measured 2026-12-11; whether this lowers total cost is `unmeasured`), and the foundation team page lists which roles can be merged at small scale. The 69 completed handovers are inferred from generation numbers, not read from an event log.

## Starting small: compact core (5 to 10 bots)

*Have only one bot today? Start with [QUICKSTART.md](QUICKSTART.md) (3 files, 15 minutes, zero model calls).*
A fleet of 5 to 10 bots needs only four things. Everything else in this repository is what you add when scale demands it.

| # | Piece | Minimum form |
|---|---|---|
| 1 | **Output roles** | 4 to 8 bots, each with a one-line role and a does / does-not list ([role rules](governance/roles/ROLE-RULES.example.md)) |
| 2 | **One handover sheet** | A single file per role; a successor reads only that ([template](handover/HANDOVER.example.md)) |
| 3 | **One zero-model cron check** | A script that counts chat-log entries and tells a bot to re-read its rules or propose a handover ([lifecycle](handover/lifecycle.md)) |
| 4 | **Four-action owner gate** | Delete, send outside, pay, irreversible: only these need the owner ([guardrails](security/guardrails.md)) |
| + | **One steward (1 to 2 bots)** | A single foundation role that owns the ledger, the scheduler and the caps, instead of six separate roles ([starting small](governance/FOUNDATION-TEAM.md#starting-small-compact-core)) |

Add a separate registry steward, script steward or read-only health dock only when a concrete pain appears (name collisions, scripts nobody owns, rule files growing past their caps). Those triggers are suggestions, not measured thresholds.

**Run it:** [lifecycle-starter](lifecycle-starter/README.md) is a runnable offline kit on synthetic data: `bash lifecycle-starter/run_demo.sh`.

| Layer | Scripts (stdlib Python, read-only, zero model calls) | Status |
|---|---|---|
| Bot | `count_and_signal.py`, `plan_nudges.py`, `verify_day1.py`, `check_handover_gate.py` | Thresholds and gates are **policy**; logic **tested** on synthetic data |
| Rule | `check_token_caps.py` | Caps are **policy**; the estimate is a heuristic, not provider counts |
| Skill | `lint_skills.py` | Caps and 90-day rule are **policy** |
| Script | `check_schedule_inventory.py` | Model-call and job counts on the real fleet are **measured** ([snapshot](metabolism/MULTI-LAYER-METABOLISM.md#production-snapshot)); this checker is tested on synthetic data only |

Tests: `python3 -B -m unittest discover -s lifecycle-starter/tests -v` (`-B`: no bytecode files for the release scanner to reject) (boundaries, fail-closed input, determinism, read-only). **Unmeasured:** whether these thresholds are optimal and whether the checks improve outcomes. Role playbooks: [lifecycle-starter/roles](lifecycle-starter/roles/README.md).

## The lifecycle loop at a glance
```mermaid
flowchart LR
  subgraph LIMBS["Output-facing roles"]
    ROLE["Business role<br/>operations, research, publishing"]
  end
  subgraph ORGANS["Foundation (small, measured upkeep)"]
    CNT["Counter scripts<br/>zero model calls"] -->|400 / 800 entries| REREAD["Re-read core files,<br/>write handover note"]
    CNT -->|1,000 entries| NOTE["Early notice"]
    CNT -->|1,200 entries| PROP["Handover proposal"]
    PROP -->|owner approves| SUCC["Successor boots<br/>5,000 soft / 6,500 hard"]
    SUCC --> DAY1{"Day-1 state check"}
    DAY1 -->|fail: predecessor keeps role| STW["Steward fixes sheet, rule or skill"]
    STW --> SUCC
    DAY1 -->|pass| GATE{"Handover gate<br/>routines, webhooks, caps, archive"}
    GATE -->|fail: predecessor keeps role| STW
    GATE -->|pass: family address moves,<br/>predecessor retired, 72 h cool-down| ROLE
    MET["Metabolism of skills, scripts, rules<br/>caps, merge, distill lessons"]
  end
  AUD(["Read-only health dock<br/>monthly audit, proposes and stops"])
  ROLE -->|one-line lessons| MET
  MET -->|rules and skills trimmed| SUCC
  ORGANS -. ledger, job inventory, cap report .-> AUD
  AUD -. report only, no write access .-> STW
```

## Multi-layer metabolism
Not only agents wear out: skills multiply, scripts outlive their readers, rules accrete exceptions. Each layer has its own cap, trigger, action and audit artifact ([details and YAML budget](metabolism/MULTI-LAYER-METABOLISM.md)). Routing rule for the Skill and Script layers: [skill or script?](metabolism/SKILL-VS-SCRIPT.md). Who runs the layers and checks the checkers: [foundation team](governance/FOUNDATION-TEAM.md).

| Layer | Trigger | Cap | Action | Audit artifact |
|---|---|---|---|---|
| **Bot** | 400 / 800 entries re-read; 1,000 warn; 1,200 proposal | Boot 5,000 soft / 6,500 hard (estimated tokens); handover sheet 600 / 900 | Successor graded by Day-1 state check; 3-day cool-down; owner-only delete | Ledger row, Day-1 result |
| **Skill** | Weekly lint; unused 90 days; overlap | 60 / 80 skills; description 200 / 250 characters | Merge or archive; fixed repeats become scripts | Lint report |
| **Script** | Weekly; no reader for 4 weeks; failing 3 days | Measure-only, idempotent, timeout, retention | Retire or fix; outputs expire | Job inventory |
| **Rule** | Weekly cap check; a lesson repeated 3 times | Operating rules 1,200 / 1,600; role rules 1,500 / 2,000; card 1,000 / 1,300 | Distill into one article or skill step; history to a wiki | Cap report |

**Fleet health number:** weekly maintenance share = maintenance activity / all in-scope activity for a named cohort and week (denominator published with it). Measured so far: one recorded production week, see the [snapshot](metabolism/MULTI-LAYER-METABOLISM.md#production-snapshot).

## Research context: Agent Lifespan Engineering
Published research already shows that long-lived agents lose reliability. This repository does not try to prove that again. It documents how one real fleet of 43 Grok Bots (2026-12-11) handles those failure modes day to day.

- [Your Agents Are Aging Too: Agent Lifespan Engineering for Deployed Systems](https://arxiv.org/abs/2605.26302) ([project](https://agingbench.github.io/), [code](https://github.com/VITA-Group/AgingBench)) names four mechanisms: **compression**, **interference**, **revision** and **maintenance** aging. Over 400 runs spanning 50 to 200 sessions (6 scenarios, 10 memory systems, 6 models), it finds that a well-formed reply can hide a value the memory no longer supplies, and that derived state collapses as updates accumulate.
- [LLMs Get Lost in Multi-Turn Conversation](https://arxiv.org/abs/2505.06120): about 39% average performance drop in multi-turn conversations compared with single-turn instructions.
- [Chroma, Context Rot](https://www.trychroma.com/research/context-rot): performance degrades as input context grows longer.
- [Grok Bot context window research](https://github.com/matteoantoci/firstmate/blob/master/research/grok-bot-context-window.md): a technical investigation of how long-running Grok Bot sessions summarize history and can lose details silently unless key decisions are written to files.

| AgingBench mechanism | Operational response in this fleet |
|---|---|
| **Compression**: writing and rewriting drops future-relevant details | Key decisions go to files as they happen; only the one-sheet handover crosses a generation |
| **Interference**: accumulated similar memories crowd out the target fact | Skill, script and rule caps; merge, archive, retire; one canonical skill per job |
| **Revision**: changed or derived state is not updated correctly | Canonical rule files, plus scheduled re-reads and a rewritten handover sheet at 400 / 800 entries |
| **Maintenance**: lifecycle events trigger regressions | Graded Day-1 state check and a handover gate, both passing, before the role moves; separated foundation roles; monthly read-only audit |

**Evidence boundary:** the sources establish that agents degrade with longer context, longer conversations and accumulated memory. This fleet documents its operating practices and the counts in the [production snapshot](metabolism/MULTI-LAYER-METABOLISM.md#production-snapshot). It has **not yet measured its own quantitative aging curve**, and it does not claim that its thresholds (400 / 800 / 1,200 entries) are optimal. Mapping by layer: [multi-layer metabolism](metabolism/MULTI-LAYER-METABOLISM.md).

## Evidence status
Each claim is labelled by what backs it today.

| Claim | Status | Where |
|---|---|---|
| Boot budget 5,000 soft / 6,500 hard, per-file caps | Policy in a config file; weekly check script described | [token caps](governance/token-caps.example.yaml) |
| Entry-count lifecycle signals | Policy; counter shown in the offline demo on synthetic data | [lifecycle](handover/lifecycle.md), [demo](zero-token-scheduler/examples/weekly-digest-demo/README.md) |
| Day-1 state check with failed and passing attempts | Runnable contract with **7** resulting-state checks; the failing fixture fails 5 of 7, the passing fixture passes 7 of 7. The YAML illustration and the worked trace show the 5 core checks; the runnable contract adds the handover-sheet cap and an owner-approval reference. Real pass rates not yet published | [contract](lifecycle-starter/examples/day1_contract.json), [trace](handover/HANDOVER-WORKED-TRACE.md), [check](handover/DAY1-CHECK.example.yaml) |
| Digest collection with zero model calls (collection step only) | Runnable offline example; two runs byte-identical | [case](zero-token-scheduler/CASE-weekly-digest.md) |
| Lifecycle counter, Day-1 verifier, role contracts | Runnable offline code on **synthetic fictional data**; deterministic and read-only; proves the logic, not production performance or optimal thresholds | [starter kit](lifecycle-starter/README.md) |
| Release scanner | Executable script; exit 0 only when clean | [scanner](scripts/check-redaction.sh) |
| Weekly maintenance share | **One real recorded week** (log-entry growth, week of 11/29: lifecycle 7%, other foundation 34%, output-facing 59%); a scheduled weekly job now appends the series; multi-week series not yet published; token share not measured | [snapshot](metabolism/MULTI-LAYER-METABOLISM.md#production-snapshot) |
| Fleet composition, handovers, scheduled jobs, skill count | **Measured 2026-12-11** from the operator's deployment (counts only); method and gaps listed | [snapshot](metabolism/MULTI-LAYER-METABOLISM.md#production-snapshot) |
| Skill-versus-script routing and foundation roles | Written rule and role table; scripts and counters run in the author's deployment, role boundaries are policy with enforcement labelled per row; no measured effect published | [skill or script](metabolism/SKILL-VS-SCRIPT.md), [foundation team](governance/FOUNDATION-TEAM.md) |
| External bot admission | Contract and synthetic worked example; no real marketplace trial published | [external bots](external-bots/EXTERNAL-BOT-ONBOARDING.md) |
| Daily production use | Operator report plus the counts above; not independently verifiable from this repository | [snapshot](metabolism/MULTI-LAYER-METABOLISM.md#production-snapshot) |

Enforcement labels used across the documents: `technically_enforced` (a script or permission prevents it), `owner_mediated` (a person must approve), `prompt_only` (an instruction the bot is trusted to follow).

## What this is not
- Not an official xAI / SpaceXAI or Grok product, and not affiliated with or endorsed by them.
- Not a framework to install: it is a set of rules, schemas and small scripts, with synthetic examples. The scripts are workarounds we would gladly delete.
- Not a claim of autonomy: Bots propose; stewards mutate; the owner approves anything irreversible.
- Not a claim that the working hypothesis is proven, or that the thresholds are optimal.
- Not a data dump: counts in example files are fictional; the only real numbers are in the labelled [production snapshot](metabolism/MULTI-LAYER-METABOLISM.md#production-snapshot).

**Units.** An *entry* is one message in an agent's chat log (counted by a script). A *turn* is one user-or-agent message exchange. The production maintenance share is measured on entry growth (a proxy for turns). Token figures are estimates (Japanese characters / 2 + other characters / 4), not provider counts.

**Re-check the executable parts:** `make verify` runs the release scanner, the offline digest demo and the lifecycle starter demo.

## Terms used here
- **Agent**: one Grok Bot instance with a role. **Role**: a job area shared by successive agents (e.g. research).
- **Core Charter > Operating Rules > Role Rules > Skills**: the four rule layers, highest priority first.
- **Summary card**: a short generated digest of the rules an agent re-reads before risky work.
- **Handover sheet**: the single file that carries an agent's state to its successor.
- **Zero-token scheduler**: scheduled scripts that do routine checks without calling a model. "Zero-token" describes those scripts only; the fleet as a whole uses model tokens, and whether the scripts lower total cost is `unmeasured`.
- **Blocker flag**: a one-line record that an agent is stopped and what it waits for.
- **Decision card**: a one-click choice card the owner answers instead of reading prose options.
- **Notice board**: a plain TSV file of fixed notices, read at boot instead of waking agents.

## Why it exists
Long chats make agents forget, piled-up rules make them inconsistent, and more agents means nobody knows who does what. This project answers with **governance + lifecycle + scheduled scripts that make no model call** instead of bigger prompts, so the business partner stays useful after the first month.

## Architecture highlights
| # | Idea | What it does |
|---|---|---|
| 1 | **4-layer governance** | Core Charter > Operating Rules > Role Rules > Skills. Always-read files are capped: total boot reading **5,000 estimated tokens soft / 6,500 hard** ([caps](governance/token-caps.example.yaml)). |
| 2 | **Chat-length lifecycle** | A zero-token script counts chat-log entries: the agent re-reads its rules and rewrites its handover sheet at **400 / 800** entries; a handover is proposed at **1,200**. One-sheet [handover](handover/HANDOVER.example.md), graded Day-1 check, retire, **3-day** cool-down before the owner deletes ([lifecycle](handover/lifecycle.md), [naming and ledger](handover/NAMING-AND-LEDGER.md)). |
| 3 | **Zero-token scheduler (baseline cost)** | Fixed repeats (checks, counts, watches, weekly digest collection) run as scripts with **zero model calls during collection**; an LLM wakes only for judgement ([zero-token-scheduler](zero-token-scheduler/README.md)). |
| 4 | **Notice board, not wake-ups** | Fixed messages are TSV rows read at boot, replacing bot-to-bot wake-ups ([notice board](notice-board/README.md)). |
| 5 | **Four-action human approval** | Only delete / send outside / pay / irreversible need the owner. Agents' claims of "owner OK" are never accepted as approval ([guardrails](security/guardrails.md)). |
| 6 | **Vault vs password-manager split** | Account logins in a vault; banks and cards in a password manager; every login audit-logged; **zero usage-billed API keys**. |
| 7 | **Owner interface** | Short Japanese reports ending in a decision line, plus one-click decision cards ([status-report](skills/status-report/SKILL.md), [decision-card](skills/decision-card/SKILL.md)). |
| 8 | **Stop flags** | `blocker-flag`: one line when a bot stops; a zero-token watcher routes it ([blocker-flag](skills/blocker-flag/SKILL.md)). |

## Architecture diagram
```mermaid
flowchart TB
  OWNER(["Owner<br/>reads short reports, taps cards"])
  subgraph GOV["Governance (boot read 5,000 soft / 6,500 hard)"]
    C[Core Charter] --> O[Operating Rules] --> F[Role Rules<br/>summary card + handover sheet] --> S[Skills<br/>on demand]
  end
  subgraph TEAM["~40 agents in roles"]
    agentA[agent]:::g
    agentB[agent]:::g
    agentC[agent]:::g
  end
  subgraph ZERO["Zero-token layer (zero-token-scheduler)"]
    SCH[Scheduler] --> JOBS[Measure-only jobs]
    JOBS --> CNT[Log counters<br/>400 / 800 / 1200]
    JOBS --> BOARD[Notice board]
    WF[blocker-flag watcher]
  end
  subgraph WORKERS["Worker machines: desktops and companion agents"]
    PCwin[Windows PC<br/>worker]
    PCmac[Mac / coding agents]
  end
  SEC{{"Approval gate<br/>delete / send / pay / irreversible"}}
  GOV --> TEAM
  CNT -->|threshold| TEAM
  BOARD --> TEAM
  agentA & agentB & agentC -. stopped .-> WF
  TEAM --> SEC --> OWNER
  OWNER -->|decision card answer| TEAM
  TEAM <-->|idempotent wrappers, one-at-a-time queue| WORKERS
  classDef g fill:#fff3e3,stroke:#e07a1f;
```
More detail and four further diagrams: [ARCHITECTURE.md](ARCHITECTURE.md).

## Quick tour
| Path | What is inside |
|---|---|
| [README.md](README.md) | This overview |
| [QUICKSTART.md](QUICKSTART.md) | Start with 1 bot in 15 minutes: 3-file boot set, zero-token cap check, first handover, and scale triggers |
| [PRODUCTION-LOG.md](PRODUCTION-LOG.md) | Weekly measured production indicators (7 fixed metrics + separated management-overhead axes) |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Rule hierarchy, lifecycle, zero-token scheduling, approval flow, devices |
| [LICENSE](LICENSE) | MIT |
| [Makefile](Makefile) | `make verify`: release scanner + offline digest and lifecycle demos |
| [lifecycle-starter/README.md](lifecycle-starter/README.md) | Runnable lifecycle kit: seven read-only scripts across bot, rule, skill and script layers (the Day-1 verifier grades a 7-check contract), six role playbooks, unit tests, synthetic fixtures |
| [PRODUCT-FEEDBACK.md](PRODUCT-FEEDBACK.md) | 10 workarounds we hope the Grok Bot team makes obsolete: official behavior (checked 2026-12-12), remaining gap, proposal with acceptance criteria, impact on non-engineer operations |
| [CASE-STUDIES.md](CASE-STUDIES.md) | One connected business-partner loop and its 3 anonymized parts (meeting-triggered multi-domain ops, unified work-progress hub, phone integration and hotlines), with Mermaid diagrams and honesty labels |
| [governance/CORE-CHARTER.example.md](governance/CORE-CHARTER.example.md) | Core principles and the amendment rule |
| [governance/OPERATING-RULES.example.md](governance/OPERATING-RULES.example.md) | Shared operating articles (zero-token scripts, blocker flag, decision cards, caps, role addressing, notice board) |
| [governance/roles/ROLE-RULES.example.md](governance/roles/ROLE-RULES.example.md) | A role's rules with name / does / does_not / escalate front matter |
| [governance/roles/SUMMARY-CARD.example.md](governance/roles/SUMMARY-CARD.example.md) | Compact generated summary card |
| [governance/token-caps.example.yaml](governance/token-caps.example.yaml) | Boot token caps per file (total 5,000 soft / 6,500 hard) |
| [handover/HANDOVER.example.md](handover/HANDOVER.example.md) | One-sheet handover template (600 soft / 900 hard) |
| [handover/lifecycle.md](handover/lifecycle.md) | Created > active > re-read > handover > Day-1 check > retire > delete > re-creation |
| [metabolism/MULTI-LAYER-METABOLISM.md](metabolism/MULTI-LAYER-METABOLISM.md) | Why skills, scripts and rules need their own upkeep; matrix, lessons loop, health dock |
| [metabolism/metabolism-budget.example.yaml](metabolism/metabolism-budget.example.yaml) | Machine-readable caps, triggers and actions per layer |
| [metabolism/SKILL-VS-SCRIPT.md](metabolism/SKILL-VS-SCRIPT.md) | One yardstick for skill, script or hybrid; routing tree; task lifecycle; anti-patterns |
| [metabolism/skill-vs-script.example.yaml](metabolism/skill-vs-script.example.yaml) | The same routing rule as data |
| [governance/FOUNDATION-TEAM.md](governance/FOUNDATION-TEAM.md) | Foundation roles, boundaries, closed loop, and how the roles check each other |
| [handover/NAMING-AND-LEDGER.md](handover/NAMING-AND-LEDGER.md) | Family letter = stable role address; generation number = instance; invariants and states |
| [handover/ledger.example.yaml](handover/ledger.example.yaml) | Fictional ledger with schema and invariants |
| [handover/HANDOVER-WORKED-TRACE.md](handover/HANDOVER-WORKED-TRACE.md) | One synthetic handover with a failed check and a retry |
| [handover/DAY1-CHECK.example.yaml](handover/DAY1-CHECK.example.yaml) | State-based acceptance check (not "I read it") |
| [external-bots/EXTERNAL-BOT-ONBOARDING.md](external-bots/EXTERNAL-BOT-ONBOARDING.md) | Admitting a third-party bot: lifecycle, boundaries, read-only auditor example |
| [external-bots/external-bot-contract.example.yaml](external-bots/external-bot-contract.example.yaml) | Contract with per-permission enforcement labels |
| [zero-token-scheduler/CASE-weekly-digest.md](zero-token-scheduler/CASE-weekly-digest.md) | Weekly digest collected with zero model calls |
| [zero-token-scheduler/examples/weekly-digest-demo/README.md](zero-token-scheduler/examples/weekly-digest-demo/README.md) | Runnable offline demo; deterministic output |
| [skills/README.md](skills/README.md) | How skills are structured, found, linted, and kept lean |
| [skills/zero-token-scheduler/SKILL.md](skills/zero-token-scheduler/SKILL.md) | Turn fixed repeats into zero-token scripts |
| [skills/agent-handover/SKILL.md](skills/agent-handover/SKILL.md) | Write the handover sheet; create a successor only on the owner's word |
| [skills/status-report/SKILL.md](skills/status-report/SKILL.md) | Report format and decision line |
| [skills/decision-card/SKILL.md](skills/decision-card/SKILL.md) | One-click decision card |
| [skills/blocker-flag/SKILL.md](skills/blocker-flag/SKILL.md) | One-line stop flag |
| [skills/unattended-run/SKILL.md](skills/unattended-run/SKILL.md) | Multi-hour unattended runs with a state file and watchdog |
| [skills/skill-authoring/SKILL.md](skills/skill-authoring/SKILL.md) | How to write and update skills |
| [templates/SKILL.template.md](templates/SKILL.template.md) | Skill template |
| [zero-token-scheduler/README.md](zero-token-scheduler/README.md) | Baseline-token-cost design |
| [zero-token-scheduler/SCHEDULE.example](zero-token-scheduler/SCHEDULE.example) | Fictional job schedule |
| [notice-board/README.md](notice-board/README.md) | Notice-board format |
| [notice-board/notices.example.tsv](notice-board/notices.example.tsv) | Fictional notice rows |
| [devices/worker-machines.md](devices/worker-machines.md) | Device principles: planners vs workers, queues, least surprise |
| [security/guardrails.md](security/guardrails.md) | Approval gate, credential split, audit log, zero API keys, release review |
| [scripts/check-redaction.sh](scripts/check-redaction.sh) | Pre-release leak scanner (exit 0 only when clean) |

## Status and honesty notes
- The governance, lifecycle, and `zero-token-scheduler` ideas are in daily production use in the author's private deployment; files here are **rewritten examples**, not exports.

## Before publishing a fork
Run `bash scripts/check-redaction.sh` (must print `CLEAN`), then have a security review and an explicit owner OK. See [security/guardrails.md](security/guardrails.md).

## Author
**Yuji Koishi** — Founder of **FastDOCTOR Inc.** (Japan's after-hours emergency house-call and telehealth platform, founded 2016), where he led field operations and growth before becoming an independent investor and operator. Not a software engineer by background; this repository captures the operational discipline used to keep a 43-bot Grok Bot fleet running in daily business work.

Selected honors received by FastDOCTOR Inc.:
- **#1, Forbes JAPAN Startup of the Year 2023** (*Japan's Entrepreneur Ranking*)
- **Japan Startup Award 2025** — Minister of Health, Labour and Welfare Award
- **METI J-Startup** & **J-Startup Impact** (Ministry of Economy, Trade and Industry, Japan)
- **Good Design Gold Award 2022** (*BEST 100*) · **Japan Service Award** (Excellence & Special Jury Award) · **ICC Startup Catapult Winner** (2019)

Public profiles & interviews (Japanese): [Wantedly](https://www.wantedly.com/id/yuji_koishi) · [FastDOCTOR staff note](https://note.com/fastdoctor/n/n3e1ad4c6205b) · [Repro founder talk](https://repro.io/events/20240405/) · [LISKUL interview](https://liskul.com/interview_fastdoctor-20129)  
Weekly fleet notes on X: [@iwasan1478](https://x.com/iwasan1478)

## License
MIT. See [LICENSE](LICENSE).
