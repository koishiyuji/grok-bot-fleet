# Production log

Multi-layer lifecycle management for long-running Grok Bot fleets: the Bot, Skill, Script and Rule layers each have a lifespan, caps, renewal conditions and a verification step, and the cost of managing them is measured continuously. This file is where that measurement is written down, once a week.

## What is logged

Every week (weeks start on Monday, JST) the same seven indicators are recorded: active bots, handovers completed, first-try handover successes, handover failures / retries, human corrections, management overhead, and deliverables created. Management overhead is also split into separate axes (headcount, routines, token-0 share, activity, token / cost) that are never blended into one number.

The rows are produced by a token-0 script (no language-model calls) from local ledgers and logs, and pasted here unedited.

## Honesty rules

- `0` is a measured zero, never a placeholder.
- Failures and retries are shown as they happened, including weeks that look bad.
- `unmeasured` means there is no reliable local data for that cell yet. Nothing is estimated or interpolated.
- `*` marks a value computed on a smaller tracked subset; it is not comparable with unstarred weeks.
- Past rows are not rewritten when counting rules improve; a rule change is noted in the week it happens.
- Published rows are never rewritten. When a week first logged mid-week as partial closes, its final figures are appended as a separate row labelled `(closed)`, and the published partial row stays as it was.

## How to read

An intervention is judged only by the before / after movement of these same fixed numbers, never by a new metric invented for it. When several things changed in the same week, they are listed together as "Concurrent changes: A, B", and no single change is credited with the movement. The week of 2026-12-14 is a partial week (data up to 2026-12-15), so its activity counts are much smaller than full weeks and its percentages can swing. Its published partial row is kept unchanged; the closed-week figures are in the separate `2026-12-14 (closed)` row. The week of 2026-12-21 is also a partial week (data up to 2026-12-22), so its activity counts are much smaller than full weeks and its percentages can swing.

## Weekly indicators

| Week starting (Mon, JST) | Active Bots | Handovers Completed | First-Try Handover Successes | Handover Failures / Retries | Human Corrections | Management Overhead (activity share) | Deliverables Created |
|---|---|---|---|---|---|---|---|
| 2026-11-23 | 33* | 2 | unmeasured | unmeasured | unmeasured | 42.5% (5250/12354) | unmeasured |
| 2026-11-30 | 33* | 14 | unmeasured | unmeasured | unmeasured | 45.6% (5490/12028) | unmeasured |
| 2026-12-07 | 44* | 6 | 6 | 0 | unmeasured | 39.2% (6848/17477) | unmeasured |
| 2026-12-14 | 44 | 2 | unmeasured | unmeasured | unmeasured | 61.0% (981/1609) | unmeasured |
| 2026-12-14 (closed) | 45* | 2 | unmeasured | unmeasured | unmeasured | 52.8% (6399/12130) | unmeasured |
| 2026-12-21 | 46 | 0 | 0 | 0 | unmeasured | 18.4% (282/1534) | unmeasured |
| 2026-12-21 (closed) | 49* | 5 | unmeasured | unmeasured | unmeasured | 28.0% (5735/20473) | unmeasured |
| 2026-12-28 | 51 | 0 | 0 | 0 | unmeasured | 27.2% (2028/7453) | unmeasured |

Management overhead = the share of agents' conversation activity spent on infrastructure/management roles versus all activity (each agent is classified by its role tag at the end of the week). The axes below are measured separately and never blended.

| Week starting | Headcount share (mgmt agents / all) | Routine share (mgmt LLM routines / all active LLM routines) | Token-0 share of mgmt routines | Activity share | Token / cost share | Handovers still in progress at week end |
|---|---|---|---|---|---|---|
| 2026-11-23 | 36.4% (12/33)* | unmeasured | unmeasured | 42.5% (5250/12354) | unmeasured | 0 |
| 2026-11-30 | 36.4% (12/33)* | unmeasured | unmeasured | 45.6% (5490/12028) | unmeasured | 0 |
| 2026-12-07 | 29.5% (13/44)* | unmeasured | unmeasured | 39.2% (6848/17477) | unmeasured | 4 |
| 2026-12-14 | 31.8% (14/44) | 44.7% (17/38) | 66.0% (33/50) | 61.0% (981/1609) | unmeasured | 4 |
| 2026-12-14 (closed) | 33.3% (15/45)* | unmeasured | unmeasured | 52.8% (6399/12130) | unmeasured | 6 |
| 2026-12-21 | 32.6% (15/46) | 51.2% (22/43) | 60.7% (34/56) | 18.4% (282/1534) | unmeasured | 6 |
| 2026-12-21 (closed) | 30.6% (15/49)* | unmeasured | unmeasured | 28.0% (5735/20473) | unmeasured | 13 |
| 2026-12-28 | 29.4% (15/51) | 37.3% (25/67) | 59.7% (37/62) | 27.2% (2028/7453) | unmeasured | 14 |

Counting rules: a handover is *completed* when its stage log reaches the final sign-off or, when no stage-log sign-off exists, when the birth/registration record shows the predecessor archived. Such birth-record-only completions are counted, but their first-try/failure split is `unmeasured`. A handover whose predecessor is archived but whose stage log has no final sign-off yet is not counted as completed; it appears in the 'still in progress' column. *first-try* = completed with a stage log and no repeated stage, no in-pair fix and no failure keyword anywhere in its log; failures/retries = all other stage-logged completed or aborted handovers. Stage logs exist since 2026-12-02; earlier weeks are counted from birth records only, so the first-try/failure split is unmeasured there.

\* = tracked-agent subset only (no roster snapshot existed for that week; the tracked set grew from 33 to 45 agents on 2026-12-09, so starred values are not comparable with later weeks). The `2026-12-14 (closed)` and `2026-12-21 (closed)` rows carry `*` because their bot counts come from the tracked-agent count, not from a full roster snapshot.

unmeasured = no reliable local data yet (never estimated); 0 means measured zero. Human corrections and deliverables are recorded only through an explicit log hook; routine and headcount snapshots exist only for weeks in which they were saved.

## Week notes

### Week starting 2026-12-07

- All 6 completed handovers are backed by a stage-log final sign-off, which is why the first-try (6) and failure (0) cells are measured for this week. Four handovers started this week had not reached a stage-log final sign-off by the end of the week (column "still in progress": 4).

### Week starting 2026-12-14 (partial, as of 2026-12-15)

- Two generational handovers counted as completed; the record is in [handover/REAL-HANDOVERS-2026-W51.md](handover/REAL-HANDOVERS-2026-W51.md). Both are birth-record-only completions: the registration record shows the predecessor archived, but there is no stage-log final sign-off for them. They are counted, and their first-try / failure split is `unmeasured`.
- Counting-rule wording clarified this week (birth-record-only completions are now stated explicitly); no past number was changed.
- Four other handovers (the same four still in progress in the previous week) have an archived predecessor but no stage-log final sign-off yet. They are not counted as completed and appear in the "still in progress" column (4).
- Concurrent changes: a three-field house-rules slip added to the handoff note; house-rules tidy-up made part of every handover for all role families.
- Not yet measured: first-try / failure split for this week, human corrections, deliverables, token / cost share.

### Week starting 2026-12-14 (closed; appended separately, the published partial row above is kept)

- The published partial row above (`2026-12-14`, logged mid-week on 2026-12-15: 61.0% activity share on 1,609 entries; routine snapshot 44.7% mgmt LLM routine share and 66.0% token-0 share) is left unchanged. The closed-week figures are appended as the `2026-12-14 (closed)` row: management activity share finished at **52.8% (6399/12130)**, compared with 39.2% in 2026-12-07. Because no archived routine snapshot was saved at week close, the routine-share and token-0 columns for the closed row are `unmeasured`.
- Two generational handovers counted as completed; the record is in [handover/REAL-HANDOVERS-2026-W51.md](handover/REAL-HANDOVERS-2026-W51.md). Both are birth-record-only completions, so their first-try / failure split is `unmeasured`.
- Six handovers ended the week still in progress without a stage-log final sign-off (up from 4 the prior week).
- Concurrent changes: house-rules tidy-up made part of every handover across all role families; Day-1 record check added to the lifecycle skill; 1,200-entry handover policy clarified to cover research roles as well; daily automated ledger snapshots wired into the morning zero-token job.
- Not yet measured: first-try / failure split for this week, routine snapshot at week close, human corrections, deliverables, token / cost share.

### Week starting 2026-12-21 (partial, as of 2026-12-22)

- Partial week (two days of activity: 282 / 1,534 entries, 18.4% management activity share; percentages can swing until the week closes).
- Live fleet count rose to **46 active bots** (15 in management/infrastructure roles, 32.6% headcount share). Management LLM routine share is **51.2% (22/43)**, and **60.7% (34/56)** of management routines run at zero tokens.
- Six handovers remain in progress from prior weeks; 0 completed so far this week.
- Concurrent changes: unified local-executor rule update across the charter, operating rules, skills, and role rules; automated daily ledger snapshots ran 7 consecutive days with 0 anomalies.
- Not yet measured: human corrections, deliverables, token / cost share.

### Week starting 2026-12-21 (closed; appended separately, the published partial row above is kept)

- The published partial row (18.4% activity share on 1,534 entries, logged on 2026-12-22) is left unchanged. Management activity share finished the week at **28.0% (5735/20473)**, down from 52.8% in the closed 2026-12-14 week. Activity volume also grew (20,473 entries vs 12,130), so the share fell partly because non-management activity rose; we do not claim a cause.
- **5 generational handovers completed** (0 were counted at the partial snapshot). Their first-try / failure split is `unmeasured`. Handovers still in progress at week end rose to **13** (from 6): several roles were handed over in batches, and more were started than were signed off.
- No routine snapshot was saved at week close, so routine-share and token-0 columns are `unmeasured`.
- Two small real failures from this week are written up in [POSTMORTEMS-2026-W52.md](POSTMORTEMS-2026-W52.md); one is fixed, one is still open.
- Concurrent changes: batch handovers across several management roles; new-bot intake rules tightened; two lightweight security checks added to the skill-writing and file-audit procedures.
- Not yet measured: first-try / failure split, routine snapshot at week close, human corrections, deliverables, token / cost share.

### Week starting 2026-12-28 (partial, as of 2026-12-29)

- Partial week (two days of activity: 2,028 / 7,453 entries, 27.2% management activity share; percentages can swing until the week closes).
- Live fleet count is **51 active bots** (15 in management/infrastructure roles, 29.4% headcount share). Management LLM routine share is **37.3% (25/67)**, down from 51.2% (22/43) a week earlier, mostly because non-management LLM routines grew; **59.7% (37/62)** of management routines run at zero tokens.
- 0 handovers completed so far this week; 14 in progress.
- The daily automated ledger ran every morning this week so far with status `ok`; newly created bots not yet mapped to a role are flagged as anomalies each day until they are mapped.
- Not yet measured: human corrections, deliverables, token / cost share.

