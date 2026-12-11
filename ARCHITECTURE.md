# Architecture

How a team of about 40 Grok Bots stays governed, cheap to run, and replaceable, with one non-engineer owner at the centre. Everything here is shown as sanitized templates; see the [README](README.md) for the tour.

## 1. Rule hierarchy (4 layers, bounded boot cost)

Higher layers win. Lower layers hold detail. Everything read at boot is capped, so a new bot boots on a bounded budget: **5,000 estimated tokens soft, 6,500 hard** (soft = notify the owning role; hard = trim within one week).

```mermaid
flowchart TB
  C["Core Charter<br/>purpose, 10 principles, amendment rule<br/>(owner-only changes)"]
  O["Operating Rules<br/>short shared articles (1-2 lines each)"]
  F["Role Rules + summary card + handover sheet<br/>role, does / does-not, escalation"]
  S["Skills<br/>procedures loaded on demand"]
  C --> O --> F --> S
  B["Boot read order:<br/>Core Charter -> Operating Rules -> Role Rules -> handover sheet<br/>total 5,000 soft / 6,500 hard"] -.-> C
  K["Weekly zero-token cap check<br/>token-caps.example.yaml"] -.-> B
```

- Priority: Core Charter > Operating Rules > Role Rules > Skills.
- Caps (soft / hard): Core Charter 600 / 800, Operating Rules 1,200 / 1,600, summary card 1,000 / 1,300, role rules 1,500 / 2,000, `HANDOVER.md` 600 / 900, total boot 5,000 / 6,500. See [token-caps.example.yaml](governance/token-caps.example.yaml).
- Overflow goes to a wiki or archive, never into the always-read files. Articles are never renumbered; removed ones are marked "replaced by".
- A generated one-page [summary card](governance/roles/SUMMARY-CARD.example.md) lets a bot refresh the essentials before risky work without re-reading everything.

## 2. Lifecycle state machine (chat-length driven)

Bots are deliberately short-lived. A daily zero-token script counts chat-log entries; the counts drive the cycle. See [handover/lifecycle.md](handover/lifecycle.md).

```mermaid
stateDiagram-v2
  [*] --> Created
  Created --> Active: id + name + roster
  Active --> Reread: 400 / 800 entries
  Reread --> Active: Core Charter + summary card re-read, handover sheet rewritten
  Active --> Proposal: 1,200 entries
  Proposal --> Handover: owner approves
  Proposal --> Active: owner declines (ask again later)
  Handover --> Retired: successor passes the Day-1 state check
  Retired --> DeleteOK: 3 days + custodian says safe
  DeleteOK --> Deleted: owner only
  Deleted --> Recreated: product restarted
  Recreated --> Active: next generation number
```

Handover artifact: one [`HANDOVER.md`](handover/HANDOVER.example.md) (role, decisions, in progress, locations, closed). The successor starts from that sheet plus targeted search, never from full chat history. Before deletion the full chat is exported to a per-role archive.

## 3. Zero-token scheduling flow (cutting baseline token cost)

Fixed repeats (measure, count, check, watch) are scripts. An LLM is woken only for judgement. See [zero-token-scheduler/](zero-token-scheduler/README.md).

```mermaid
flowchart LR
  subgraph Scripts["No LLM, 0 tokens"]
    SCH[SCHEDULE list] --> LOOP[scheduler loop]
    LOOP --> JOB[idempotent job<br/>measure only]
    JOB --> REP["reports/date/ID.md<br/>value or 'unverified'"]
    JOB --> CNT[chat-log counter<br/>400 / 800 / 1200]
    JOB --> CAP[boot-cap checker]
  end
  CNT -->|threshold| BRD[notice-board entry]
  CAP -->|breach only| BRD
  JOB -->|owner-allowed anomaly| BRD
  REP --> MR[one morning report<br/>read once by an LLM]
  BRD -->|read at boot; unread next day: one wake| BOT[agent]
```

Notice-board entries ([notice-board/](notice-board/README.md)) replace bot-to-bot wakes: a fixed message is written as one TSV row and read when the recipient is next awake anyway. Stops are made visible with [`blocker-flag`](skills/blocker-flag/SKILL.md), a one-line "I am stopped, waiting on X" that a zero-token watcher forwards to the right party.

## 4. Human-in-the-loop approval flow

The owner reads short Japanese reports (the skills are English) and decides through one-click cards. Only four action types need approval; everything else is done and reported afterwards. See [security/guardrails.md](security/guardrails.md).

```mermaid
flowchart TD
  T[Task arrives] --> R{Research / decide<br/>myself?}
  R -->|yes| D[Do it]
  D --> Q{delete / send outside /<br/>pay / irreversible?}
  Q -->|no| REP[Report afterwards<br/>bullets + decision line]
  Q -->|yes| P["Decision card<br/>1st option = recommended,<br/>delete never first"]
  P -->|owner clicks approve| X[Execute + log]
  P -->|decline| STOP[Stop, record answer]
  X --> REP
  REP --> L["Report ends with<br/>'Owner decision: yes (card) / no'"]
```

- Agents never accept another agent's claim of owner approval; they verify the owner's own words.
- Retry cap: 3, then `blocker-flag` and stop.
- Credentials: a vault for account logins, a separate password manager for banks and cards, a login audit line after every login, and zero usage-billed API keys.

## 5. Devices (planners and workers)

Agents plan and keep records in a small shared cloud workspace; heavy work goes to coding agents and always-on assistants on desktop computers, reached through documented, idempotent wrappers and one-at-a-time queues. An experiment running **one Windows PC with two Grok Bot accounts** is in progress (not yet a finished feature). See [devices/multi-account-pc.md](devices/multi-account-pc.md).

## 6. Releasing safely

Nothing here is published until [`scripts/check-redaction.sh`](scripts/check-redaction.sh) exits 0, a security review passes, and the owner explicitly says yes.
