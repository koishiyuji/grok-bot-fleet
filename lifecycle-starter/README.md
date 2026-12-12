# Lifecycle starter kit (runnable offline, synthetic data)

The smallest working version of the agent lifecycle described in this repository: count chat-log entries, signal at 400 / 800 / 1,000 / 1,200, check boot size, enforce a 3-day cool-down, and block a role transfer unless the successor's **resulting state** passes a Day-1 check. Version 2 adds the checks around it: nudge planning, cap checks, skill lint, a scheduled-job inventory and a handover / pre-delete gate, plus six role playbooks and a test suite. Python 3 standard library and bash only; no network, no model calls, no install.

```
bash lifecycle-starter/run_demo.sh
```

The demo builds a **fictional** fleet in a temp directory (six agents, logs of 120 to 1,230 entries, two retired agents), runs the counter and the verifier and asserts the results (ten `PASS:` lines), then runs the unit tests, then prints `ALL PASS`.

## What is in the kit
| File | Layer | Purpose |
|---|---|---|
| [count_and_signal.py](count_and_signal.py) | bot | Read-only counter. Ledger + `.jsonl` logs + boot files in, deterministic JSON out. Never writes, never deletes |
| [plan_nudges.py](plan_nudges.py) | bot | Counter output + sent-log TSV + agent states in; only NEW (agent, threshold) nudges out. Skips retired and in-handover agents; a held proposal is re-asked only at +300; a count that goes down is an anomaly; refuses a TSV whose last byte is not a newline |
| [verify_day1.py](verify_day1.py) | bot | Grades a successor's state against a contract. Exit 0 = Day-1 PASS, 1 = FAIL. Always `role_transfer_authorized: false`, `next_required_gate: check_handover_gate`. A `self_report` field is ignored; negative numbers are exit 2 |
| [check_handover_gate.py](check_handover_gate.py) | bot | `--stage handover`: predecessor 0 enabled routines, successor exactly the expected set, every webhook repointed, boot files within caps, archive redacted with a checksum. `--stage delete`: the 6-item pre-delete gate and at least 72 h. Never deletes |
| [check_token_caps.py](check_token_caps.py) | rule | Per-file soft / hard caps in estimated tokens or bytes (the now file and handover memos: 2 KB, unit must be `bytes`, else exit 2), plus the boot total (5,000 / 6,500) |
| [lint_skills.py](lint_skills.py) | skill | Count 60 / 80, description 200 / 250 chars and "Use when", name == folder id, kebab-case, body <= 200 lines, unused > 90 days |
| [check_schedule_inventory.py](check_schedule_inventory.py) | script | Model calls, empty owner or reader, more than 3 consecutive failure days, stale jobs, the same job enabled under two agents |
| [roles/](roles/README.md) | | Six role playbooks with front matter, invariants and production pitfalls |
| [roles.yaml](roles.yaml) | | Role contracts: one compact steward, or six split roles |
| [tests/](tests/test_lifecycle_kit.py) | | `unittest` suite: every script and the scanner masking; boundaries, fail-closed, determinism, read-only |
| [examples/](examples/) | | Fictional fixtures for every script |

Common exit convention for the five new scripts: `0` = clean (or soft findings only), `1` = blocking findings, `2` = malformed input or a missing / unreadable file, with a JSON error object on stdout (fail closed). Output is JSON with sorted keys; time-dependent checks take a fixed `--as-of`.

## Quick start
```
cd lifecycle-starter
python3 count_and_signal.py --ledger examples/fleet_ledger.json --logs LOGS --boot BOOT --as-of 2026-12-12
python3 plan_nudges.py --signals examples/expected_signals.json --sent-log examples/sent_log.tsv \
  --states examples/agent_states.json --as-of 2026-12-12
python3 check_handover_gate.py --stage handover --input examples/handover_gate_fail.json   # exit 1, 4 named failures
python3 check_token_caps.py --caps examples/token_caps.json --root examples/boot_tree
python3 lint_skills.py --skills ../skills --usage examples/skill_usage.json --as-of 2026-12-12
python3 check_schedule_inventory.py --jobs examples/jobs.json --as-of 2026-12-12          # exit 1, 6 hard findings
python3 -B -m unittest discover -s tests -v    # -B: no __pycache__ for the release scanner to reject
```

**Binding the two gates.** `verify_day1.py` prints `family`, `predecessor` and `successor` (from the contract) next to its verdict. The caller copies them into `day1_receipt {family, predecessor, successor, status}` in the handover-gate input; `check_handover_gate.py` fails unless all four match this handover (status `PASS`). It checks the receipt you give it and does not re-run Day-1. The gate also requires the boot kinds in `required_boot_files` (default `core_charter`, `role_rules`, `now`), a non-placeholder checksum, and a boot total within 5,000 / 6,500 that can only be lowered. **Holds.** `plan_nudges.py` re-asks at +300 only when the agent state records `"held": true`; a sent-log row proves delivery, not the owner's answer. **Cards.** A role card is used only if its file exists under `--card-root` (default: the states file's folder), else the shared card, else exit 2. **Incomplete counts.** `count_and_signal.py` exits 1 with `incomplete_input` when a log or boot file is missing or a log has malformed lines; do not plan nudges from that run.

## Adopt it (5 to 10 bots)
1. Put one JSON row per agent in a ledger like [fleet_ledger.json](examples/fleet_ledger.json) and export each chat log as one JSON line per entry.
2. Once a day: `count_and_signal.py`, then `plan_nudges.py`. Deliver each `new` line; then append `sent_log_append` to the sent-log (the scripts never write).
3. On a proposal, show the owner a decision card. Only after approval create the successor, write the [handover sheet](../handover/HANDOVER.example.md) and replay a task.
4. `verify_day1.py`, then `check_handover_gate.py --stage handover`. On FAIL the predecessor keeps the role.
5. After 72 h, `check_handover_gate.py --stage delete`; the owner decides whether to delete.
6. Weekly: `check_token_caps.py`, `lint_skills.py`, `check_schedule_inventory.py`.

**Compact mode** (recommended to start): one steward holds the lifecycle jobs. **Split mode**: six roles, only when a pain appears. Mapping: [roles/README.md](roles/README.md).

## End-to-end walkthrough (fictional agents)
Step 1 shows the proposal for `planning-g2` (the shipped counter snapshot); steps 2-7 follow the `docs` family: predecessor `docs-g1`, successor `docs-g2`. The Day-1 fixtures (`examples/day1_*.json`) and the gate fixtures (`examples/handover_gate_*.json`) all name this same handover, so the Day-1 receipt copies into the gate input unchanged.

| Step | Tool | Input | Expected output |
|---|---|---|---|
| 1. Proposal at 1,200 entries | `plan_nudges.py` (on a counter snapshot) | `examples/expected_signals.json`, `examples/sent_log.tsv`, `examples/agent_states.json` | `planning-g2` gets `PROPOSE_HANDOVER` at 1,200, `owner_approval_required: true`, never automatic |
| 2. Owner approves | decision card (person) | the owner's own words | successor created; a relayed "OK" is not approval |
| 3. Failed replay | `verify_day1.py` | `examples/day1_contract.json` + `examples/day1_fail.json` | exit 1, `day1_gate: FAIL`, 5 named checks; the predecessor keeps the role |
| 4. Corrected replay | `verify_day1.py` | contract + `examples/day1_pass.json` | exit 0, `day1_gate: PASS`, `role_transfer_authorized: false`, `next_required_gate: check_handover_gate`, and a `receipt` object |
| 5. Handover gate | `check_handover_gate.py --stage handover` | `examples/handover_gate_pass.json` with the digest substituted and step 4's `receipt` as `day1_receipt` | exit 0 `PASS` (the raw fixture holds `@SHA256@` and fails until a real `sha256:` digest is recorded) |
| 6. Retire | registry steward (person or ledger edit; no script) | gate PASS and the owner's OK | predecessor read-only; the 72 h cool-down starts |
| 7. Delete check | `check_handover_gate.py --stage delete` | `examples/handover_gate_pass.json` (6 gate items + `retired_at`) | 71 h: exit 1 (blocked); 72 h: exit 0 = delete **proposal** only, `auto_delete: false` |

Copy-paste commands (from `lifecycle-starter/`; nothing is written inside the repository):
```
T="$(mktemp -d)"
# 1. proposal (planning-g2 at 1,230 entries -> PROPOSE_HANDOVER 1200)
python3 plan_nudges.py --signals examples/expected_signals.json --sent-log examples/sent_log.tsv \
  --states examples/agent_states.json --as-of 2026-12-12
# 3. failed replay: exit 1
python3 verify_day1.py examples/day1_contract.json examples/day1_fail.json
# 4. corrected replay: exit 0; keep the output for its receipt
python3 verify_day1.py examples/day1_contract.json examples/day1_pass.json > "$T/day1.json"
# 5a. substitute the @SHA256@ placeholder in a temp copy (record your real archive digest here)
sum="sha256:$(python3 -c 'import hashlib; print(hashlib.sha256(b"fictional archive of docs-g1").hexdigest())')"
sed "s/@SHA256@/$sum/" examples/handover_gate_pass.json > "$T/gate_sub.json"
# 5b. copy step 4's receipt verbatim into day1_receipt, then run the gate: exit 0 PASS
python3 -c 'import json,sys; g=json.load(open(sys.argv[1])); g["day1_receipt"]=json.load(open(sys.argv[2]))["receipt"]; print(json.dumps(g, indent=2))' \
  "$T/gate_sub.json" "$T/day1.json" > "$T/gate.json"
python3 check_handover_gate.py --stage handover --input "$T/gate.json" --root examples
# 7. delete check: 72 h -> exit 0 (proposal only); 71 h -> exit 1
python3 check_handover_gate.py --stage delete --input examples/handover_gate_pass.json
python3 check_handover_gate.py --stage delete --input examples/handover_gate_pass.json --as-of 2026-12-12T08:00:00Z
```

**Required binding fields.** The gate input needs `family`, `predecessor`, `successor` and `day1_receipt {family, predecessor, successor, status}`. `verify_day1.py` prints exactly that object as `receipt`; copy it verbatim. The verifier refuses (exit 2) when the contract and the submission name different handovers, and the gate fails unless all four receipt fields match. A Day-1 PASS never authorizes the transfer on its own: only Day-1 PASS plus handover-gate PASS (and the owner's OK) moves the role.

## Enforcement boundary
| Claim | Script | Non-zero condition | Caller must |
|---|---|---|---|
| Counts are complete | `count_and_signal.py` | 1: `incomplete_input`; 2: empty fleet, unknown state, duplicate id | not plan nudges from a non-zero run |
| One nudge per threshold, holds only when recorded | `plan_nudges.py` | 1: count went down; 2: bad TSV, future delivery, a delivered threshold above the count (`threshold_above_count`), incomplete snapshot, missing card | append `sent_log_append` only after delivery |
| Successor state, not self-report | `verify_day1.py` | 1: any check fails; 2: identity mismatch, padded id, non-allowed evidence path, negative metric | keep the predecessor on non-zero; on exit 0 still run the handover gate |
| Routines, webhooks, caps, archive, receipt | `check_handover_gate.py` | 1: any check fails; 2: malformed or missing evidence | retire only on exit 0 |
| Boot and file caps | `check_token_caps.py` | 1: a HARD cap; 2: missing unit, bad cap, missing file | trim before the next boot |
| Skills within caps | `lint_skills.py` | 1: a hard finding; 2: bad input or future date | fix or ask the owner to retire |
| Jobs owned, read, not duplicated | `check_schedule_inventory.py` | 1: a hard finding; 2: unknown schedule spelling, future run | fix, merge or retire the job |
| No leak in a release | `scripts/check-redaction.sh` | 1: any hit; 2: incomplete scan or bad argument | publish only after scanner exit 0, then an independent on-disk inspection of the exact tree, then the owner's OK |

## Known limits
- Duplicate raw ids are caught within one file (ledger, snapshot), not across unrelated files. In the sent-log, identical repeated delivery rows are accepted and collapsed into one (idempotent): re-appending a row never creates a second delivery.
- Ids, names and agents are compared exactly: an empty or whitespace-padded value is exit 2 (`id_whitespace`), never stripped.
- YAML reading in `lint_skills.py` is minimal: top-level keys, inline values with indented continuations, `>` / `|` blocks. A blank line inside a folded value ends the measured text (under-measures); no flow mappings.
- All data is synthetic; thresholds and caps are policy, not measured as optimal.
- Every check only blocks if the caller honours its exit code.
- Run the tests with `python3 -B` so no `__pycache__` appears for the scanner to reject.

## What is enforced, and by what
| Label | In this kit |
|---|---|
| `technically_enforced` | Every script opens inputs read-only and has no write, delete or network code path. Exit codes block: the verifier and the handover gate exit 1 on FAIL, so a router that honours the exit code cannot move the role; cap, lint and inventory checks exit 1 on hard findings; the planner drops nudges already sent and refuses a TSV that would fuse rows |
| `owner_mediated` | Approving a handover; deleting a retired agent (outputs carry `owner_approval_required: true` and `auto_delete: false`); stopping a process; publishing |
| `prompt_only` | Re-reading rules at 400 / 800, writing a good handover sheet, never hand-editing the roster, never accepting a relayed approval. Nothing here forces these |

## Limits (honest framing)
- All data in [examples/](examples/) and in the tests is **synthetic and fictional**. The suite proves the logic and its boundaries run deterministically; it does not prove outcomes (better successors, fewer incidents, lower cost).
- Thresholds (400 / 800 / 1,000 / 1,200, +300, 72 h, the caps) are **policy, not yet measured as optimal**.
- Exit codes only block if the caller honours them. The scripts measure state that your router or scheduler exports; if an agent assembles its own input, the check is only as honest as that agent.
- Known open items: the skill linter's YAML reader is minimal (top-level keys, inline values with indented continuations, `>` / `|` blocks; no flow mappings or multi-document files); the registry birth-scan, roster rebuild, stale-card and mirror-drift checks are not shipped.
- Token figures use the repository heuristic (non-ASCII characters / 2 + ASCII characters / 4, rounded up), not provider counts.
- Related: [lifecycle](../handover/lifecycle.md), [naming and ledger](../handover/NAMING-AND-LEDGER.md), [token caps](../governance/token-caps.example.yaml), [foundation team](../governance/FOUNDATION-TEAM.md).
