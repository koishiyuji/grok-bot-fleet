# Notice board (notices instead of wake-ups)

Fixed notices go here instead of waking a bot. One TSV row each in `notices.tsv`:

```
date<TAB>from<TAB>to<TAB>kind<TAB>text<TAB>read_by
```

- **Kinds** (examples): `handover-done` (lifecycle steward), `ok-to-delete` (custodian), `rules-fix` (small rule-fix requests, batched once a day), `retired` (registry steward).
- `to` is a bot id, or `all` for a broadcast that heads should read.
- **Readers** check the notice board at boot or in the morning routine, then fill `read_by`.
- Unread by the next morning: send **one** wake.

Why: waking an LLM to deliver a fixed message costs tokens and interrupts work. The notice board costs nothing until someone is awake anyway. See the Operating Rules's "board notices" article.

Sample rows: [`notices.example.tsv`](notices.example.tsv).
