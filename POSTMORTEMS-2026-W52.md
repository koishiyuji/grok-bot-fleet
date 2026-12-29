# Postmortems: week starting 2026-12-21

Two small, real operational failures from a long-running fleet of about 50 chat-based bots run by one non-engineer owner. Names, schedules and tooling are generalized; dates and counts are as logged. Nothing here is a success story yet: one fix is in place, one is still open.

## 1. Burst of identical alerts would have spent the whole wake budget

- **Date:** 2026-12-26 (overnight).
- **Context:** A newly created bot ran an unattended overnight job with four checkpoints. A watcher bot receives a webhook when a checkpoint has no scheduled follow-up attached, and may nudge the bot that owns it. Bot-to-bot wake-ups are capped at a small number per night so that bots cannot keep each other awake.
- **What happened:** All four checkpoint alerts arrived with the same timestamp. Handled one by one, they would have woken the same bot four times for one underlying cause and used up the nightly wake budget on duplicates.
- **Fix:** Alerts from the same source with the same timestamp are now bundled into one nudge; the other alerts in the burst are logged as `skip` instead of being dropped silently. The watcher's rules also state that a nudge must never tell a bot to create new scheduled jobs on its own, because new schedules go through the owner's approval step.
- **Status:** Rule in place. Recurrence since then: not measured.
- **Lesson:** Deduplicate by cause, not by message. A rate limit protects you only if duplicates don't count against it.

## 2. Weekly restart job has no "already restarted today" check

- **Date:** 2026-12-27.
- **Context:** A zero-token scheduled job restarts the owner's desktop machine once a week to clear slow memory build-up.
- **What happened:** That day the machine was restarted earlier in the day for another reason. The weekly job does not check whether a restart already happened that day, so it would restart the machine a second time at its scheduled slot.
- **Mitigation used:** The owner unloads the job for that day only. Its configuration file is left untouched and is reloaded at the next boot; the next-day check confirms the reload.
- **Status:** **Open.** The permanent fix (a same-day guard inside the job) is not implemented yet.
- **Lesson:** Any scheduled job with a disruptive effect (restart, delete, send) should first check "has this already happened in this window?". A one-day manual workaround is acceptable only if the next check verifies that the job came back.

## What these two have in common

Both failures came from automation that was correct for a single event and wrong for a repeated one: four copies of one alert, or a second restart on the same day. Proposed lesson (not yet a formal rule): when reviewing a new scheduled or event-driven job, also ask "is this a repeat?".
