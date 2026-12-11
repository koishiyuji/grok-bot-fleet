---
name: unattended-run
description: >-
  Use when the owner says "I'm going to sleep, it's yours" or gives you several unattended hours: state file, real checks per checkpoint, zero-token watchdog.
metadata:
  version: "1.0.0"
  status: "example"
---
# Unattended run

Scope: an agent's own multi-hour unattended plan.

## 1. Start (same turn as the trigger)
- Confirm scope in one line.
- Ask **all** owner-only decisions now, on one card, before the owner leaves; list what must wait for morning.
- Write the state file `unattended/<agent-id>/<date>-<slug>.md`. The file, not the chat, is the truth.

## 2. State file (fixed format; the watchdog parses it)
```
START: YYYY-MM-DD HH:MM
GOAL: <one line>
CP-1 | 02:00 | status: todo | evidence: <path>
CP-2 | 06:00 | status: todo | evidence: <path>
ROUTINE: CP-1 <name> <next run>
HOLD: <who> <why>        (optional; the ONLY stop signal)
```

## 3. Rules
- Each checkpoint (CP) is closed only with real evidence (a file, a command output), never "looks fine".
- A one-off routine shown as "paused" at fire time is normal: run it. Only `HOLD` in the state file or an owner stop before the time halts it.
- A zero-token watchdog flags any CP with no routine behind it.
- Morning line: one report in the status-report format. Outside AI work is watched via a separate follow-through skill.
