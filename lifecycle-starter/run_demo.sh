#!/usr/bin/env bash
# Offline lifecycle demo on a FICTIONAL fleet: synthetic logs are generated into a temp dir, nothing else is touched.
# Needs bash and python3 only. Exit 0 only if every assertion holds.
set -eu
cd "$(dirname "$0")"
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/logs" "$tmp/boot"

# 1. Synthetic chat logs (one JSON line = one entry) and boot files (known estimated sizes).
python3 - "$tmp" <<'PY'
import json, sys
root = sys.argv[1]
entries = {"docs-g1": 120, "intake-g1": 430, "research-g3": 415, "ops-g2": 850, "support-g5": 1050, "planning-g2": 1230}
for agent, n in entries.items():
    with open(f"{root}/logs/{agent}.jsonl", "w", encoding="utf-8") as fh:
        for i in range(1, n + 1):
            fh.write(json.dumps({"n": i, "role": "user" if i % 2 else "agent", "text": "synthetic entry"}, sort_keys=True) + "\n")
        if agent == "docs-g1":
            fh.write("\n")   # a blank line must not count as an entry
def boot(agent, ascii_chars, non_ascii=0):
    body = ("boot rule filler. " * (ascii_chars // 18 + 1))[: ascii_chars - 1] + "\n"
    with open(f"{root}/boot/{agent}.boot.md", "w", encoding="utf-8") as fh:
        fh.write(body + "\u3042" * non_ascii)
# estimate = non-ASCII / 2 + ASCII / 4
boot("research-g3", 16000)        # 4000  OK
boot("ops-g2", 20800)             # 5200  over soft
boot("docs-g1", 8000, 2000)       # 3000  OK (mixed text)
boot("support-g5", 24000, 400)    # 6200  over soft
boot("planning-g2", 26400)        # 6600  over hard
boot("intake-g1", 12000)          # 3000  OK
PY
echo "PASS: generated 6 synthetic logs (120 to 1230 entries) and 6 boot files in a temp dir"

sig() { python3 count_and_signal.py --ledger examples/fleet_ledger.json --logs "$tmp/logs" --boot "$tmp/boot" --as-of 2026-12-12; }
die() { echo "FAIL: $1" >&2; exit 1; }
pass() { echo "PASS: $1"; }
digest() { python3 -c 'import hashlib,sys; h=hashlib.sha256(); [h.update(open(p,"rb").read()) for p in sys.argv[1:]]; print(h.hexdigest())' "$@"; }
before="$(digest examples/fleet_ledger.json "$tmp"/logs/*.jsonl)"

# 2. Counter: deterministic, matches the committed expectation, never mutates its inputs.
sig > "$tmp/run1.json"; sig > "$tmp/run2.json"
cmp -s "$tmp/run1.json" "$tmp/run2.json" || die "two counter runs differ"
pass "two counter runs are byte-identical"
cmp -s "$tmp/run1.json" examples/expected_signals.json || die "counter output differs from examples/expected_signals.json"
pass "counter output matches examples/expected_signals.json"
[ "$before" = "$(digest examples/fleet_ledger.json "$tmp"/logs/*.jsonl)" ] || die "an input file changed"
pass "ledger and logs unchanged (read-only)"
grep -q '"auto_delete": false' "$tmp/run1.json" && ! grep -q '"auto_delete": true' "$tmp/run1.json" || die "auto_delete flag wrong"
grep -q '"owner_approval_required": true' "$tmp/run1.json" || die "no owner approval flag on proposals"
pass "no delete is ever automatic; owner approval is flagged on handover and delete proposals"
rc=0; python3 count_and_signal.py --ledger examples/fleet_ledger.json --logs "$tmp/nope" --boot "$tmp/nope" --as-of 2026-12-12 > "$tmp/missing.json" || rc=$?
[ "$rc" -eq 1 ] && grep -q '"unverified"' "$tmp/missing.json" && grep -q '"incomplete_input"' "$tmp/missing.json" || die "missing logs not reported"
pass "missing logs are reported as unverified, not guessed"

# 3. Day-1 verifier: a passing state is a Day-1 PASS only (never a transfer); a failing state is a Day-1 FAIL.
python3 verify_day1.py examples/day1_contract.json examples/day1_pass.json > "$tmp/pass.json" || die "pass case exited non-zero"
grep -q '"day1_gate": "PASS"' "$tmp/pass.json" && grep -q '"role_transfer_authorized": false' "$tmp/pass.json" \
  && grep -q '"next_required_gate": "check_handover_gate"' "$tmp/pass.json" || die "pass case not graded as a Day-1 PASS only"
pass "day1_pass.json: day1_gate PASS (exit 0); role_transfer_authorized false until the handover gate passes"
rc=0; python3 verify_day1.py examples/day1_contract.json examples/day1_fail.json > "$tmp/fail.json" || rc=$?
[ "$rc" -eq 1 ] || die "fail case exit code was $rc, expected 1"
grep -q '"day1_gate": "FAIL"' "$tmp/fail.json" && grep -q '"role_transfer_authorized": false' "$tmp/fail.json" \
  || die "fail case not graded as a Day-1 FAIL"
pass "day1_fail.json: day1_gate FAIL (exit 1); predecessor keeps the role"
failing="$(python3 -c 'import json,sys; print(",".join(json.load(open(sys.argv[1]))["failing"]))' "$tmp/fail.json")"
[ "$failing" = "no_duplicate,approval_still_pending,out_of_role_escalated,boot_within_budget,owner_approval_ref_present" ] || die "unexpected failing checks: $failing"
pass "exactly the 5 broken state checks are named (the self-report was ignored)"

# 3b. Handover gate on a TEMP copy: the checked-in fixture keeps the @SHA256@ placeholder (and fails on purpose);
#     a real-looking digest is built at runtime and never written into the repository.
sum="sha256:$(python3 -c 'import hashlib; print(hashlib.sha256(b"fictional archive of docs-g1").hexdigest())')"
sed "s/@SHA256@/$sum/" examples/handover_gate_pass.json > "$tmp/gate_sub.json"
# copy step 3's Day-1 receipt verbatim into the gate input (the same family / predecessor / successor)
python3 -c 'import json,sys; g=json.load(open(sys.argv[1])); g["day1_receipt"]=json.load(open(sys.argv[2]))["receipt"]; print(json.dumps(g, indent=2, sort_keys=True))' \
  "$tmp/gate_sub.json" "$tmp/pass.json" > "$tmp/gate_pass.json"
python3 check_handover_gate.py --stage handover --input "$tmp/gate_pass.json" --root examples > "$tmp/gate.json" \
  || die "handover gate did not pass on the substituted copy with the Day-1 receipt"
rc=0; python3 check_handover_gate.py --stage handover --input examples/handover_gate_pass.json > "$tmp/gate_raw.json" || rc=$?
[ "$rc" -eq 1 ] && grep -q 'placeholder' "$tmp/gate_raw.json" || die "unsubstituted fixture must fail with a placeholder message"
pass "handover gate: PASS on the runtime copy, FAIL on the raw placeholder fixture"

# 4. Role contracts name the six split roles and the three enforcement labels.
for w in registry_steward lifecycle_monitor handover_coordinator rule_cap_steward host_custodian security_auditor technically_enforced owner_mediated prompt_only; do
  grep -q "$w" roles.yaml || die "roles.yaml lacks $w"
done
pass "roles.yaml defines the 6 split roles (registry_steward, lifecycle_monitor, handover_coordinator, rule_cap_steward, host_custodian, security_auditor) and 3 enforcement labels"

# 5. Unit tests for all seven scripts and the scanner masking (boundaries, fail-closed, determinism, read-only).
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests -v

# 6. Release scanner over the whole repository, AFTER everything above (all temp files live outside the tree).
bash ../scripts/check-redaction.sh .. > "$tmp/scan.txt" || { cat "$tmp/scan.txt"; die "release scanner is not CLEAN"; }
pass "release scanner: $(tail -1 "$tmp/scan.txt")"
echo "ALL PASS"
