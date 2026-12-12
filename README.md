# Grok Bot Fleet

**An operating model for long-lived business roles on Grok Bot: how one non-engineer operator keeps about 40 Grok Bots (43 on 2026-12-11) productive across generations.**

Each agent (one Grok Bot) has a role, a bounded memory, a short life, and a clear boundary on what it may do alone. The operator reads short reports in Japanese and taps one-click decision cards; the bots do the rest. This repository is a **sanitized, generic template** of how that system is organized: rules, lifecycle, token-saving scripts, and guardrails. The example templates contain no real people, customers, hosts, or credentials.

> Built and operated with Grok Bot. Documents are in short English Markdown on purpose (token-light); only the owner-facing layer is Japanese.

## Purpose: organs serve the limbs
Think of the fleet as a body. The **organs** are the foundation: rules, lifecycle, scheduled checks, cleanup. The **limbs and senses** are the output-facing Grok Bots that do real operations, research, development and publishing. Organs exist for one reason: to keep the limbs and senses performing at their best for months and years, at a small and measured upkeep cost. Foundation work that does not serve that goal gets trimmed.

## Is about 40 bots just bureaucracy?
Measured on the operator's real fleet on 2026-12-11 (counts only, no names; method in the [production snapshot](metabolism/MULTI-LAYER-METABOLISM.md#production-snapshot)):

| Group | Agents | Share |
|---|---|---|
| **Output-facing roles** (operations 7, research 9, development 6) | 22 | 51% |
| **Foundation roles** (lifecycle, ledger, rules, scheduler, security, health) | 14 | 33% |
| Other (1 general assistant, 1 app-maintenance role, 5 pilot-team roles) | 7 | 16% |
| **Total active** | **43** | |

Honest reading: about one foundation role for every 1.6 output roles is **not small**. The fleet grew organically, and a new fleet should not copy that ratio. It is also why upkeep is pushed into scripts: **53 of 54 distinct scheduled jobs run with zero model calls**, and the foundation team page lists which roles can be merged at small scale.

## Starting small: compact core (5 to 10 bots)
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

## The loop at a glance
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
| Day-1 state check with failed and passing attempts | Synthetic worked trace and check definition; real pass rates not yet published | [trace](handover/HANDOVER-WORKED-TRACE.md), [check](handover/DAY1-CHECK.example.yaml) |
| Digest collection with zero model calls | Runnable offline example; two runs byte-identical | [case](zero-token-scheduler/CASE-weekly-digest.md) |
| Lifecycle counter, Day-1 verifier, role contracts | Runnable offline code on **synthetic fictional data**; deterministic and read-only; proves the logic, not production performance or optimal thresholds | [starter kit](lifecycle-starter/README.md) |
| Release scanner | Executable script; exit 0 only when clean | [scanner](scripts/check-redaction.sh) |
| Weekly maintenance share | **One real recorded week** (log-entry growth, week of 11/29: lifecycle 7%, other foundation 34%, output-facing 59%); a scheduled weekly job now appends the series; multi-week series not yet published; token share not measured | [snapshot](metabolism/MULTI-LAYER-METABOLISM.md#production-snapshot) |
| Fleet composition, handovers, scheduled jobs, skill count | **Measured 2026-12-11** from the operator's deployment (counts only); method and gaps listed | [snapshot](metabolism/MULTI-LAYER-METABOLISM.md#production-snapshot) |
| Skill-versus-script routing and foundation roles | Written rule and role table; scripts and counters run in the author's deployment, role boundaries are policy with enforcement labelled per row; no measured effect published | [skill or script](metabolism/SKILL-VS-SCRIPT.md), [foundation team](governance/FOUNDATION-TEAM.md) |
| External bot admission | Contract and synthetic worked example; no real marketplace trial published | [external bots](external-bots/EXTERNAL-BOT-ONBOARDING.md) |
| Daily production use | Operator report plus the counts above; not independently verifiable from this repository | [snapshot](metabolism/MULTI-LAYER-METABOLISM.md#production-snapshot) |

Enforcement labels used across the documents: `technically_enforced` (a script or permission prevents it), `owner_mediated` (a person must approve), `prompt_only` (an instruction the bot is trusted to follow).

## What this is not
- Not an official xAI or Grok product, and not affiliated with or endorsed by xAI.
- Not a framework to install: it is a set of rules, schemas and small scripts, with synthetic examples.
- Not a claim of autonomy: bots propose; stewards mutate; the owner approves anything irreversible.
- Not a data dump: counts in example files are fictional; the only real numbers are in the labelled [production snapshot](metabolism/MULTI-LAYER-METABOLISM.md#production-snapshot).

**Units.** An *entry* is one message in an agent's chat log (counted by a script). A *turn* is one user-or-agent message exchange. The production maintenance share is measured on entry growth (a proxy for turns). Token figures are estimates (Japanese characters / 2 + other characters / 4), not provider counts.

**Re-check the executable parts:** `make verify` runs the release scanner, the offline digest demo and the lifecycle starter demo.

## Terms used here
- **Agent**: one Grok Bot instance with a role. **Role**: a job area shared by successive agents (e.g. research).
- **Core Charter > Operating Rules > Role Rules > Skills**: the four rule layers, highest priority first.
- **Summary card**: a short generated digest of the rules an agent re-reads before risky work.
- **Handover sheet**: the single file that carries an agent's state to its successor.
- **Zero-token scheduler**: scheduled scripts that do routine checks without calling an LLM.
- **Blocker flag**: a one-line record that an agent is stopped and what it waits for.
- **Decision card**: a one-click choice card the owner answers instead of reading prose options.
- **Notice board**: a plain TSV file of fixed notices, read at boot instead of waking agents.

## Why it exists
Long chats make agents forget and burn tokens, and more agents means nobody knows who does what. This project answers with **governance + lifecycle + zero-token routines** instead of bigger prompts.

## Architecture highlights
| # | Idea | What it does |
|---|---|---|
| 1 | **4-layer governance** | Core Charter > Operating Rules > Role Rules > Skills. Always-read files are capped: total boot reading **5,000 estimated tokens soft / 6,500 hard** ([caps](governance/token-caps.example.yaml)). |
| 2 | **Chat-length lifecycle** | A zero-token script counts chat-log entries: the agent re-reads its rules and rewrites its handover sheet at **400 / 800** entries; a handover is proposed at **1,200**. One-sheet [handover](handover/HANDOVER.example.md), graded Day-1 check, retire, **3-day** cool-down before the owner deletes ([lifecycle](handover/lifecycle.md), [naming and ledger](handover/NAMING-AND-LEDGER.md)). |
| 3 | **Zero-token scheduler (baseline token cost)** | Fixed repeats (checks, counts, watches, weekly digest collection) run as scripts with **zero model calls during collection**; an LLM wakes only for judgement ([zero-token-scheduler](zero-token-scheduler/README.md)). |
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
| [ARCHITECTURE.md](ARCHITECTURE.md) | Rule hierarchy, lifecycle, zero-token scheduling, approval flow, devices |
| [LICENSE](LICENSE) | MIT |
| [Makefile](Makefile) | `make verify`: release scanner + offline digest and lifecycle demos |
| [lifecycle-starter/README.md](lifecycle-starter/README.md) | Runnable lifecycle kit: seven read-only checks across bot, rule, skill and script layers, six role playbooks, unit tests, synthetic fixtures |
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
