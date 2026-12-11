# Grok Bot Fleet

**A governed team of about 40 Grok Bots, run by one non-engineer founder.**

Each agent (one Grok Bot) has a role, a bounded memory, a short life, and a clear boundary on what it may do alone. The founder reads short reports in Japanese and taps one-click decision cards; the bots do the rest. This repository is a **sanitized, generic template** of how that system is organized: rules, lifecycle, token-saving scripts, and guardrails. It contains no real people, customers, hosts, or credentials.

> Built and operated with Grok Bot. Documents are in short English Markdown on purpose (token-light); only the owner-facing layer is Japanese.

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
| 1 | **4-layer governance** | Core Charter > Operating Rules > Role Rules > Skills. Always-read files are capped so total boot reading is **<= 5,000 tokens** ([caps](governance/token-caps.example.yaml)). |
| 2 | **Chat-length lifecycle** | A zero-token script counts chat-log entries: the agent re-reads its rules and rewrites its handover sheet at **400 / 800** entries; a handover is proposed at **1,200**. One-sheet [handover](handover/HANDOVER.example.md), retire, **3-day** delete, re-creation ([lifecycle](handover/lifecycle.md)). |
| 3 | **Zero-token scheduler (baseline token cost)** | Fixed repeats (checks, counts, watches) run as scripts at **zero LLM tokens**; an LLM wakes only for judgement ([zero-token-scheduler](zero-token-scheduler/README.md)). |
| 4 | **Notice board, not wake-ups** | Fixed messages are TSV rows read at boot, replacing bot-to-bot wake-ups ([notice board](notice-board/README.md)). |
| 5 | **Four-action human approval** | Only delete / send outside / pay / irreversible need the owner. Agents' claims of "owner OK" are never accepted as approval ([guardrails](security/guardrails.md)). |
| 6 | **Vault vs password-manager split** | Account logins in a vault; banks and cards in a password manager; every login audit-logged; **zero usage-billed API keys**. |
| 7 | **Owner interface** | Short Japanese reports ending in a decision line, plus one-click decision cards ([status-report](skills/status-report/SKILL.md), [decision-card](skills/decision-card/SKILL.md)). |
| 8 | **Stop flags** | `blocker-flag`: one line when a bot stops; a zero-token watcher routes it ([blocker-flag](skills/blocker-flag/SKILL.md)). |
| 9 | **Multi-account dedicated PC (ongoing experiment)** | Testing whether **one Windows PC can run two Grok Bot accounts at once**, with isolated profiles. Started 2026-12-11; **no results claimed yet** ([devices](devices/multi-account-pc.md)). |

## Architecture diagram
```mermaid
flowchart TB
  OWNER(["Owner<br/>reads short reports, taps cards"])
  subgraph GOV["Governance (boot read <= 5,000 tokens)"]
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
    PCwin[Windows PC<br/>2-account experiment in progress]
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
| [governance/CORE-CHARTER.example.md](governance/CORE-CHARTER.example.md) | Core principles and the amendment rule |
| [governance/OPERATING-RULES.example.md](governance/OPERATING-RULES.example.md) | Shared operating articles (zero-token scripts, blocker flag, decision cards, caps, role addressing, notice board) |
| [governance/roles/ROLE-RULES.example.md](governance/roles/ROLE-RULES.example.md) | A role's rules with name / does / does_not / escalate front matter |
| [governance/roles/SUMMARY-CARD.example.md](governance/roles/SUMMARY-CARD.example.md) | Compact generated summary card |
| [governance/token-caps.example.yaml](governance/token-caps.example.yaml) | Boot token caps per file (total <= 5,000) |
| [handover/HANDOVER.example.md](handover/HANDOVER.example.md) | One-sheet handover template |
| [handover/lifecycle.md](handover/lifecycle.md) | Created > active > re-read > handover > retire > delete > re-creation |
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
| [devices/multi-account-pc.md](devices/multi-account-pc.md) | Device principles + the ongoing 2-account Windows PC experiment |
| [security/guardrails.md](security/guardrails.md) | Approval gate, credential split, audit log, zero API keys, release review |
| [scripts/check-redaction.sh](scripts/check-redaction.sh) | Pre-release leak scanner (exit 0 only when clean) |

## Status and honesty notes
- The governance, lifecycle, and `zero-token-scheduler` ideas are in daily production use in the author's private deployment; files here are **rewritten examples**, not exports.
- The two-account Windows PC setup is an **active experiment**, not a finished feature.

## Before publishing a fork
Run `bash scripts/check-redaction.sh` (must print `CLEAN`), then have a security review and an explicit owner OK. See [security/guardrails.md](security/guardrails.md).

## License
MIT. See [LICENSE](LICENSE).
