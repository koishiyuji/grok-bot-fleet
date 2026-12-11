# Case: the weekly digest with zero model calls during collection

**Problem.** A weekly public write-up needs facts about how the fleet ran. Asking N agents "what did you do this week?" wakes N agents, spends N conversations of tokens, and pushes each of them closer to its next handover.

**Pattern.**
1. A scheduled script (see [`SCHEDULE.example`](SCHEDULE.example), job `weekly-digest`) reads files that already exist: log-entry counts, turn classifications, blocker flags, boot-cap sizes, one-line lessons.
2. It writes **one bounded Markdown file** (at most 60 lines). Missing input is written as `unverified`; nothing is guessed.
3. A weekly routine wakes **one** agent that reads **only that file** and drafts the write-up. The owner reviews anything that is published.

| Stage | Model calls | Who |
|---|---|---|
| Collection and counting | **0** | script |
| Drafting from the one digest file | 1 conversation | one agent |
| Redaction scan before release | 0 | [`scripts/check-redaction.sh`](../scripts/check-redaction.sh) |
| Approval to publish | owner decision | owner |

"Zero-token" in this repository means the first and third rows only. The other rows are listed so nobody reads the claim more broadly than it is.

```mermaid
flowchart LR
  F[Existing files<br/>counts, flags, caps, lessons] --> C[collect_digest.py<br/>zero model calls]
  C --> D[digest.md<br/>max 60 lines, unverified when missing]
  D --> A[one agent drafts]
  A --> S[redaction scan]
  S --> O[owner approves]
```

**Why it is deterministic.** No clock, randomness or network: same inputs give byte-identical output. [`examples/weekly-digest-demo/`](examples/weekly-digest-demo/README.md) runs it twice and compares bytes.

**What the digest feeds.** The [weekly maintenance share](../metabolism/MULTI-LAYER-METABOLISM.md) and the 400 / 800 / 1,000 / 1,200 lifecycle signals come out of the same file, so the weekly report and the lifecycle triggers cannot disagree.

**Limits.** The demo uses synthetic data. It does not show production numbers, and the classification of a turn as "maintenance" happens upstream of this script.
