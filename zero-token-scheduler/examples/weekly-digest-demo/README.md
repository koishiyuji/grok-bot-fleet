# Weekly digest demo (offline, synthetic)

A runnable example of the pattern in [CASE-weekly-digest.md](../../CASE-weekly-digest.md). Standard-library Python 3 only; no network, no clock, no model calls.

```
bash run_demo.sh
```

| File | Role |
|---|---|
| `fixtures/` | Frozen synthetic inputs for the week starting 2026-12-07: per-family turn counts, blocker rows, boot-cap sizes, one-line lessons |
| `collect_digest.py` | Reads the fixtures, writes one bounded Markdown digest (max 60 lines) to stdout |
| `expected/digest_2026-12-07.md` | The committed expected output |
| `run_demo.sh` | Runs twice, checks byte-identical output, compares with the expected file, checks that missing inputs print `unverified` |

All names, counts and dates are fictional. The numbers show the format, not production results.
