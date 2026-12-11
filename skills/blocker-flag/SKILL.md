---
name: blocker-flag
description: >-
  Use when you stop and cannot continue: waiting on the owner, another bot, or an outside failure. Leave one line with reason and question; clear it on resume.
metadata:
  version: "1.0.0"
  status: "example"
---
# Stall flags (blocker-flag)

When you stop, leave ONE line saying why and what you wait for. A zero-token watcher reads the lines.

| Type | Meaning | Who is told |
|---|---|---|
| 1 | Waiting on the owner (a question, OK, choice, login, 2FA, approval) | The watcher notifies the owner (urgent after 2 h, normal after 24 h) |
| 2 | Waiting on another bot | Forwarded to that bot; shown in the morning report; the owner is not notified |
| 3 | Outside fault (service down, login expired, PC unreachable) | Forwarded to the owning bot; morning report; the owner is not notified |

## Commands
```
blocker-flag add --type <1|2|3> --bot-id <id> --bot-name "<name>" --question "<one line>" [--waiting-on "<who>"]
blocker-flag clear
```
- The bot that stops writes the flag and clears it itself when work resumes.
- Combine with the retry cap: at most 3 retries, then flag and stop.
