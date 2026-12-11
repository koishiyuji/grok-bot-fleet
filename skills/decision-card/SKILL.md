---
name: decision-card
description: >-
  Use when a decision is needed or a report ends "Owner decision: yes": send one clickable decision card, never prose options.
metadata:
  version: "1.0.0"
  status: "example"
---
# Decision card (one-click decision card)

**Card = an interactive card with buttons**, not a bullet list or "A or B?" in prose.

## Hard rule
Every `Owner decision: yes (card below)` is followed, in the same turn, by the card. No prose-only questions and no options in the text.

## Steps
1. Short prose first: what and why, 1-3 bullets, bold numbers. End with one line `Recommended: <option>` and 2-3 lines of reasoning. Do not list the options here.
2. Send the card as its own call; it ends the turn.
3. Card rules:
   - One question by default; several independent questions may be steps on one card.
   - 2-4 real options; the recommended one is first and labelled `Recommended:`.
   - Bundle several items into whole-plan options.
   - Use full bot names, not only IDs.
   - Delete / retire options are marked dangerous and are never first; "other" is last.
4. Record the owner's answer where the work is tracked.
