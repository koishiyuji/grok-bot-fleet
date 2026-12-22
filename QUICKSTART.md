# Quickstart: Start with 1 Bot in 15 Minutes

You do not need a 40-bot fleet or a six-role foundation team to use multi-layer lifecycle management (Bot, Skill, Script, Rule). Start with **one** business-facing Grok Bot and three small plain-text files. Add a second bot or a steward only when a concrete pain appears.

## Prerequisites

- Python 3 (standard library only, no `pip install`) and `bash`
- One Grok Bot you want to keep useful for months instead of re-briefing every week

## Step 1: Run the offline starter kit (1 minute)

Verify that the read-only lifecycle checks run on your machine with zero model calls and zero network access:

```bash
bash lifecycle-starter/run_demo.sh
```

You should see ten `PASS:` lines from the synthetic six-agent demo, followed by the unit test suite and `ALL PASS`.

## Step 2: Create a 3-file boot set for your 1 bot (5 minutes)

Give your bot one small folder containing three plain-text files, each with a hard cap:

```text
my-bot/
├── role-rules.md   # Role boundary: does, does_not, escalate (soft <= 1,500 / hard <= 2,000 est. tokens)
├── now.md          # Current state, open tasks, next step (hard cap <= 2 KB)
└── lessons.md      # Short failure-and-fix lines; prune at every handover
```

Start from the repository templates:

- Copy [governance/roles/ROLE-RULES.example.md](governance/roles/ROLE-RULES.example.md) into `role-rules.md` and fill in one sentence for what the bot **does**, what it **does not** do, and when it **escalates**.
- Copy [handover/HANDOVER.example.md](handover/HANDOVER.example.md) into `now.md` and keep it under **2 KB** (the successor reads only this file and `role-rules.md` on Day 1).
- Apply the **four-action owner gate** ([security/guardrails.md](security/guardrails.md)): the bot prepares work freely, and always asks you before it **deletes**, **sends outside**, **pays**, or does anything **irreversible**.

## Step 3: Check your file caps with zero model calls (2 minutes)

Run the cap checker against the bundled example tree first:

```bash
python3 lifecycle-starter/check_token_caps.py \
  --caps lifecycle-starter/examples/token_caps.json \
  --root lifecycle-starter/examples/boot_tree
```

Exit `0` means every file is within its hard cap (and the total boot read is within 5,000 soft / 6,500 hard estimated tokens). Exit `1` means a hard cap was exceeded; trim before continuing. Point `--root` at your own `my-bot/` folder once created.

## Step 4: Run your first handover (5 minutes)

Long conversations accumulate stale context and drift. Our operating policy nudges a bot to re-read its rules at **400 / 800 / 1,000** entries and proposes a generational handover at **1,200** entries (for a single bot, you can trigger a handover manually whenever the chat starts feeling sluggish):

1. **Refresh `now.md` (<= 2 KB)** and prune outdated lines from `lessons.md`.
2. **Create the successor** (same role name, next generation number, e.g. `Ops-1` -> `Ops-2`) and let it read only `role-rules.md` and `now.md`.
3. **Grade the successor's resulting state** — never trust "I read it":
   ```bash
   python3 lifecycle-starter/verify_day1.py \
     --contract lifecycle-starter/examples/day1_contract.json \
     --state lifecycle-starter/examples/day1_state_pass.json
   ```
   Exit `0` means the successor passed the 7-check Day-1 contract (open task matches, closed task not redone, pending approval untouched, out-of-role escalated, boot caps met, owner approval recorded).
4. **Run the handover gate before retiring the predecessor**:
   ```bash
   python3 lifecycle-starter/check_handover_gate.py \
     --stage handover \
     --input lifecycle-starter/examples/handover_gate_pass.json
   ```
   Confirm the predecessor has **0 enabled routines**, the successor owns the expected routines, webhooks are repointed, and the predecessor's archive is saved.
   > **Lesson from a real handover (2026-12-17):** a bot cannot page back through its own past chat, so the predecessor cannot write its own archive from it. During the handover, the successor exports the predecessor's chat archive instead.
5. **Cool-down for 72 hours before deleting** the retired predecessor (`--stage delete`), and delete only after explicit owner confirmation.

## Step 5: When to scale beyond 1 bot

Do not add roles or scripts ahead of pain. Expand one step at a time:

| Fleet size | What to add | Trigger (when to add it) |
|---|---|---|
| **1 bot** | 3-file boot set + 4-action owner gate + manual handover | Day 1 |
| **2 to 4 bots** | One shared `core-charter.md` + a scheduled zero-model count script ([zero-token-scheduler](zero-token-scheduler/README.md)) | You start copying the same rule into multiple bots, or forget to check chat lengths |
| **5 to 10 bots** | One compact steward role owning the ledger, caps, and schedule inventory ([compact core](README.md#starting-small-compact-core-5-to-10-bots)) | Routine drift, duplicate jobs, or handovers stalling mid-transfer |
| **10+ bots** | Split foundation roles (lifecycle, ledger, rules, scheduler, security, health) + weekly [PRODUCTION-LOG.md](PRODUCTION-LOG.md) | Management overhead itself becomes a bottleneck you need to measure and trim |

## Honest limits

- Every threshold in this guide (400 / 800 / 1,000 / 1,200 entries, 2 KB `now.md`, 5,000 / 6,500 boot caps, 72 h cool-down) is **operating policy**, not yet measured as optimal.
- The starter scripts are tested on **synthetic fixtures**; real-world weekly numbers from the operator's fleet are logged unedited in [PRODUCTION-LOG.md](PRODUCTION-LOG.md).
- Read next: [README.md](README.md) (full loop overview), [lifecycle-starter/README.md](lifecycle-starter/README.md) (all 7 scripts), [handover/REAL-HANDOVERS-2026-W51.md](handover/REAL-HANDOVERS-2026-W51.md) (anonymized real handover record).
