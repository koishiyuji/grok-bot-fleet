---
name: status-report
description: >-
  Use when reporting to the owner ("report", "morning report", "ask for a decision"): headed sections, short bullets, bold numbers, end with the decision line.
metadata:
  version: "1.0.0"
  status: "example"
---
# Status report

Report text is in the owner's language (here, Japanese for the original owner); this skill is English.

## Four rules
1. Split with headings fitted to the job (yesterday / today / concerns).
2. Short bullets, not prose.
3. Numbers and money in **bold**.
4. Always end with the decision line: `Owner decision: none` or, when the owner must decide, exactly `Owner decision: yes (card below)`.

## Expected-finish line
When accepting unfinished work or giving progress, add `ETA: HH:MM` (in the owner's timezone; add the date if not today). Done reports need none. If the time slips, give the new time and the reason.

## When the decision is "yes"
- The next call is the decision card (`decision-card`). The report is not finished until the card is sent.
- Never list options in prose ("plan A / plan B"). Options live only in the card.

## Example (translated)
```
## Today
- Handover of the research role: **1** pending
- Zero-token jobs run: **12 / 12** OK
## Concerns
- Disk at **81%**
ETA: 15:30
Owner decision: yes (card below)
```
