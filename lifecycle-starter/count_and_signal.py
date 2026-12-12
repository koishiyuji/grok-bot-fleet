#!/usr/bin/env python3
"""Lifecycle counter: zero model calls, standard library only, READ-ONLY.

Counts chat-log entries per active agent, applies the 400 / 800 / 1000 / 1200 thresholds,
estimates boot-file size, and checks the 3-day cool-down of retired agents.
It never writes to the ledger or the logs and never deletes anything: it only prints JSON.
Same inputs plus the same --as-of date give byte-identical output (no clock, no randomness).
Log files are JSON Lines: one non-blank line that parses as JSON = one chat-log entry.
Exit: 0 = complete measurement; 1 = "incomplete_input" (a missing log or boot file, or malformed log lines; the
legacy "unverified" fields are kept); 2 = bad input (empty fleet, unknown state, unreadable ledger, bad date, an empty or whitespace-padded id).
"""
import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

THRESHOLDS = [(1200, "PROPOSE_HANDOVER_1200"), (1000, "WARN_1000"), (800, "REREAD_800"), (400, "REREAD_400")]
BOOT_SOFT, BOOT_HARD = 5000, 6500   # estimated tokens (governance/token-caps.example.yaml)
COOLDOWN_HOURS = 72
KNOWN_STATES = ("active", "handover_in_progress", "retired", "sleeping", "delete_ready")


def estimate_tokens(text):
    """Repo heuristic: non-ASCII characters / 2 + ASCII characters / 4, rounded up (integer maths)."""
    non_ascii = sum(1 for c in text if ord(c) > 127)
    ascii_n = len(text) - non_ascii
    return (2 * non_ascii + ascii_n + 3) // 4


def count_entries(path):
    """Return (entries, malformed_lines), or None when the file is missing (reported, never guessed).
    Only lines that parse as JSON count as entries; malformed lines are counted separately and block the run."""
    try:
        with open(path, "r", encoding="utf-8") as fh:
            entries = bad = 0
            for line in fh:
                if not line.strip():
                    continue
                try:
                    json.loads(line)
                    entries += 1
                except ValueError:
                    bad += 1
            return entries, bad
    except (OSError, UnicodeDecodeError):
        return None


def signal_for(entries, last_sent):
    crossed = 0
    name = None
    for limit, label in THRESHOLDS:          # highest first
        if entries >= limit:
            crossed, name = limit, label
            break
    if crossed == 0:
        return crossed, None, "below_first_threshold"
    if crossed > last_sent:
        return crossed, name, "new_signal"
    return crossed, None, "already_signaled"


def boot_report(path):
    try:
        est = estimate_tokens(Path(path).read_text(encoding="utf-8"))
    except OSError:
        return {"estimated": None, "status": "unverified", "action": "file_missing_check_ledger"}
    if est > BOOT_HARD:
        return {"estimated": est, "status": "OVER_HARD", "action": "trim_within_7_days"}
    if est > BOOT_SOFT:
        return {"estimated": est, "status": "OVER_SOFT", "action": "notify_rules_steward"}
    return {"estimated": est, "status": "OK", "action": "none"}


def active_row(a, logs, boot):
    row = {"id": a["id"], "role": a["role"], "last_signal_threshold": a.get("last_signal_threshold", 0)}
    got = count_entries(logs / a["log"])
    if got is None:
        row.update(entries=None, status="unverified", signal=None, owner_approval_required=False)
    else:
        crossed, sig, status = signal_for(got[0], row["last_signal_threshold"])
        row.update(entries=got[0], unparseable_lines=got[1], threshold_crossed=crossed, signal=sig, status=status,
                   owner_approval_required=(sig == "PROPOSE_HANDOVER_1200"),
                   next_last_signal_threshold=crossed if sig else row["last_signal_threshold"])
        if got[1]:
            row["malformed_lines"] = got[1]   # only present when non-zero, so complete fleets keep identical output
    row["boot"] = boot_report(boot / a["boot_file"])
    return row


def retired_row(a, as_of):
    t0 = datetime.strptime(a["retired_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    left = t0 + timedelta(hours=COOLDOWN_HOURS) - as_of
    hours_left = max(0, -(-int(left.total_seconds()) // 3600))
    if hours_left > 0:
        status = "COOLDOWN_ACTIVE"
    elif not (isinstance(a.get("archive_ref"), str) and a["archive_ref"].strip()):
        status = "BLOCKED_NO_ARCHIVE"
    elif a.get("custodian_safe_to_delete") is not True:   # "false", "", 1 or null never clear a delete
        status = "WAIT_CUSTODIAN"
    else:
        status = "ELIGIBLE_DELETE_PROPOSAL"
    return {"id": a["id"], "role": a["role"], "status": status, "cooldown_hours_remaining": hours_left,
            "auto_delete": False, "owner_approval_required": status == "ELIGIBLE_DELETE_PROPOSAL"}


def input_error(code, detail):
    """Fail closed: a JSON error object on stdout (and a short line on stderr), exit 2."""
    sys.stdout.write(json.dumps({"schema": "lifecycle-signals/v1", "error": code, "detail": detail}, sort_keys=True) + "\n")
    print(f"input error: {detail}", file=sys.stderr)
    return 2


class Parser(argparse.ArgumentParser):
    def error(self, message):
        sys.exit(input_error("bad_arguments", message))


def main(argv):
    p = Parser(description="Read-only lifecycle counter (zero model calls).")
    p.add_argument("--ledger", required=True)
    p.add_argument("--logs", required=True, help="directory with one .jsonl chat log per agent")
    p.add_argument("--boot", required=True, help="directory with each agent's boot file")
    p.add_argument("--as-of", help="YYYY-MM-DD (UTC midnight); omit to use today's date (not reproducible)")
    args = p.parse_args(argv)
    try:
        ledger = json.loads(Path(args.ledger).read_text(encoding="utf-8"))
        day = args.as_of or datetime.now(timezone.utc).strftime("%Y-%m-%d")
        as_of = datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    except OSError as exc:
        return input_error("ledger_unreadable", f"{args.ledger}: {type(exc).__name__}")
    except ValueError as exc:
        return input_error("bad_input", str(exc))
    if not isinstance(ledger, dict) or not isinstance(ledger.get("agents"), list) or not ledger["agents"]:
        return input_error("empty_fleet", "ledger needs a non-empty 'agents' list")
    for a in ledger["agents"]:
        if not isinstance(a, dict) or a.get("state") not in KNOWN_STATES:
            state = a.get("state") if isinstance(a, dict) else None
            return input_error("unknown_state", f"agent state {state!r} is not one of {list(KNOWN_STATES)}")
    ids = [a.get("id") for a in ledger["agents"]]
    for v in ids:   # ids are compared exactly: empty or padded ids are refused, never stripped
        if not isinstance(v, str) or not v.strip() or v != v.strip():
            return input_error("id_whitespace", "every agent id must be a non-empty string without "
                                                "leading/trailing whitespace")
    if len(set(map(str, ids))) != len(ids):   # one id = one agent: never active and retired at once
        return input_error("duplicate_id", "agent ids must be unique across ledger rows")
    try:
        agents = sorted(ledger["agents"], key=lambda a: a["id"])
        active = [active_row(a, Path(args.logs), Path(args.boot)) for a in agents if a["state"] == "active"]
        retired = [retired_row(a, as_of) for a in agents if a["state"] == "retired"]
    except (KeyError, TypeError, AttributeError) as exc:
        return input_error("malformed_input", f"ledger: {type(exc).__name__} {exc}")
    except ValueError as exc:
        return input_error("bad_date", str(exc))
    out = {"schema": "lifecycle-signals/v1", "as_of": day, "mutations": "none (read-only measure script)",
           "active": active, "retired": retired,
           "summary": {"active_agents": len(active), "new_signals": sum(1 for r in active if r.get("signal")),
                       "handover_proposals": sum(1 for r in active if r.get("signal") == "PROPOSE_HANDOVER_1200"),
                       "delete_proposals": sum(1 for r in retired if r["owner_approval_required"])}}
    gaps = []
    for r in active:
        if r.get("entries") is None:
            gaps.append({"id": r["id"], "reason": "log_missing"})
        if r.get("malformed_lines"):
            gaps.append({"id": r["id"], "reason": "log_malformed_lines"})
        if r["boot"]["status"] == "unverified":
            gaps.append({"id": r["id"], "reason": "boot_file_missing"})
    if gaps:   # blocking: a scheduler must not use these counts until the inputs are complete
        out["incomplete_input"] = gaps
    sys.stdout.write(json.dumps(out, indent=2, sort_keys=True) + "\n")
    return 1 if gaps else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
