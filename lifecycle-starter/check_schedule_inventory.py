#!/usr/bin/env python3
"""Scheduled-job inventory check: zero model calls, standard library only, READ-ONLY.

Input: a JSON list of jobs
  {"id", "owner", "reader", "model_calls", "schedule", "enabled", "runs": [{"date": "YYYY-MM-DD", "ok": bool}],
   "agent" (optional, default owner), "action" (optional, default id), "model_reason" (optional)}
schedule: hourly | daily | weekly | monthly | "every <N>d|h|m" | cron "M * * * *" / "M H * * *" / "M H * * D".
  Each is converted to a canonical interval in seconds; the stale window is that interval in days (at least 1).
  Duplicate detection compares canonical intervals, so "daily", "every 1d" and "every 24h" are the same.
Findings (hard = blocks, soft = review):
  model_calls > 0 without model_reason (hard; with a reason: soft) | empty owner or reader: orphaned (hard)
  > 3 consecutive failure days ending at the latest run (hard; 1 to 3 days: soft)
  enabled and no run within the expected window, or never ran (hard)
  duplicate: same schedule + action enabled under two or more agents (hard)
Exit: 0 = clean or soft only, 1 = at least one hard finding, 2 = malformed input or unreadable file.
"""
import argparse
import json
import re
import sys
from datetime import datetime, timedelta

SCHEMA = "schedule-inventory/v1"
MAX_FAIL_DAYS = 3
REQUIRED = ("id", "owner", "reader", "model_calls", "schedule", "enabled", "runs")


class InputError(Exception):
    def __init__(self, code, detail):
        super().__init__(detail)
        self.code, self.detail = code, detail


def emit(obj):
    sys.stdout.write(json.dumps(obj, indent=2, sort_keys=True) + "\n")


def parse_date(value, where):
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        raise InputError("bad_date", f"{where}: {value!r} is not YYYY-MM-DD")


UNIT_SECONDS = {"d": 86400, "h": 3600, "m": 60}
NAMED = {"hourly": 3600, "daily": 86400, "weekly": 604800, "monthly": 31 * 86400}


def interval_seconds(schedule, where):
    """Canonical interval in seconds, so "daily", "every 1d", "every 24h" and "0 6 * * *" compare equal.
    Accepted: hourly / daily / weekly / monthly, "every <N>d|h|m", and simple cron "M * * * *" (hourly),
    "M H * * *" (daily), "M H * * D" (weekly). Anything else is malformed (exit 2)."""
    s = (schedule or "").strip() if isinstance(schedule, str) else ""
    if s in NAMED:
        return NAMED[s]
    m = re.fullmatch(r"every (\d+)([dhm])", s)
    if m and int(m.group(1)) > 0:
        return int(m.group(1)) * UNIT_SECONDS[m.group(2)]
    f = s.split()
    if len(f) == 5 and f[2] == "*" and f[3] == "*" and f[0].isdigit() and int(f[0]) <= 59:
        if f[1] == "*" and f[4] == "*":
            return 3600
        if f[1].isdigit() and int(f[1]) <= 23:
            if f[4] == "*":
                return 86400
            if f[4].isdigit() and int(f[4]) <= 7:
                return 604800
    raise InputError("bad_schedule", f"{where}: schedule {schedule!r} is not a supported spelling")


def window_days(schedule, where):
    return max(1, -(-interval_seconds(schedule, where) // 86400))


def fail_streak(day_ok):
    """Consecutive calendar days of failure ending at the latest run day (a day is ok if any run was ok)."""
    streak, prev = 0, None
    for day in sorted(day_ok, reverse=True):
        if day_ok[day] or (prev is not None and day != prev - timedelta(days=1)):
            break
        streak, prev = streak + 1, day
    return streak


def check_job(job, idx, as_of):
    where = f"jobs[{idx}]"
    if not isinstance(job, dict):
        raise InputError("bad_job", f"{where} is not an object")
    missing = [k for k in REQUIRED if k not in job]
    if missing:
        raise InputError("missing_key", f"{where} lacks {', '.join(missing)}")
    mc = job["model_calls"]
    if not isinstance(mc, int) or isinstance(mc, bool) or mc < 0:
        raise InputError("bad_value", f"{where}.model_calls must be a non-negative integer")
    if not isinstance(job["enabled"], bool) or not isinstance(job["runs"], list):
        raise InputError("bad_value", f"{where}: enabled must be true/false and runs a list")
    window = window_days(job["schedule"], where)
    day_ok = {}
    for j, run in enumerate(job["runs"]):
        if not isinstance(run, dict) or "date" not in run or not isinstance(run.get("ok"), bool):
            raise InputError("bad_run", f"{where}.runs[{j}] needs date and ok (true/false)")
        d = parse_date(run["date"], f"{where}.runs[{j}].date")
        if d > as_of:   # evidence from after --as-of must never pass silently or hide a failure streak
            raise InputError("future_evidence", f"{where}.runs[{j}].date {run['date']} is after --as-of")
        day_ok[d] = day_ok.get(d, False) or run["ok"]
    for field in ("owner", "reader"):
        if not isinstance(job[field], str):
            raise InputError("bad_value", f"{where}.{field} must be a string")
    # ids and names are compared exactly: padded values are exit 2, never stripped. A blank owner or reader stays
    # an "orphaned" finding; a blank id or agent is malformed.
    for field in ("id", "agent", "owner", "reader"):
        v = job.get(field)
        blank_ok = field in ("owner", "reader")
        if field == "agent" and field not in job:
            continue
        if not isinstance(v, str) or (not v.strip() and not blank_ok) or (v.strip() and v != v.strip()):
            raise InputError("id_whitespace", f"{where}.{field} is empty, not a string, or has leading/trailing "
                                              "whitespace")
    if "model_reason" in job and not isinstance(job["model_reason"], str):
        raise InputError("bad_value", f"{where}.model_reason must be a string")
    jid, out = job["id"], []

    def add(severity, check, detail):
        out.append({"job": jid, "severity": severity, "check": check, "detail": detail})

    if mc > 0:
        if (job.get("model_reason") or "").strip():
            add("soft", "model_calls", f"{mc} model calls per run (reason recorded)")
        else:
            add("hard", "model_calls", f"{mc} model calls per run and no model_reason: script it first")
    for field in ("owner", "reader"):
        if not str(job[field] or "").strip():
            add("hard", "orphaned", f"empty {field}")
    streak = fail_streak(day_ok)
    if streak > MAX_FAIL_DAYS:
        add("hard", "failing", f"{streak} consecutive failure days > {MAX_FAIL_DAYS}")
    elif streak:
        add("soft", "failing", f"{streak} consecutive failure days")
    last = max(day_ok) if day_ok else None
    if job["enabled"]:
        if last is None:
            add("hard", "stale", "enabled but never ran")
        elif (as_of - last).days > window:
            add("hard", "stale", f"last run {(as_of - last).days} days ago > window {window}")
    summary = {"id": jid, "agent": job.get("agent") or job["owner"], "enabled": job["enabled"],
               "last_run": last.isoformat() if last else None, "fail_streak_days": streak,
               "model_calls": mc, "window_days": window}
    return out, summary


def run(args):
    as_of = parse_date(args.as_of, "--as-of")
    try:
        with open(args.jobs, "r", encoding="utf-8") as fh:
            jobs = json.load(fh)
    except OSError as exc:
        raise InputError("jobs_unreadable", f"{args.jobs!r}: {type(exc).__name__}")
    except ValueError as exc:
        raise InputError("bad_json", f"{args.jobs!r}: {exc}")
    if not isinstance(jobs, list):
        raise InputError("bad_jobs", "jobs JSON must be a list")
    findings, rows, groups = [], [], {}
    for idx, job in enumerate(jobs):
        f, row = check_job(job, idx, as_of)
        findings.extend(f)
        rows.append(row)
        if job["enabled"]:   # key = (canonical interval, action or command, enabled)
            key = (interval_seconds(job["schedule"], f"jobs[{idx}]"),
                   job.get("action") or job.get("command") or job["id"], True)
            groups.setdefault(key, []).append((row["agent"], job["id"]))
    for (seconds, action, _), members in sorted(groups.items()):
        agents = sorted({a for a, _ in members})
        if len(agents) > 1:
            for _, jid in sorted(members):
                findings.append({"job": jid, "severity": "hard", "check": "duplicate",
                                 "detail": f"action {action!r} every {seconds} s enabled under {', '.join(agents)}"})
    findings.sort(key=lambda x: (x["job"], x["check"], x["detail"]))
    rows.sort(key=lambda r: r["id"])
    hard = sum(1 for x in findings if x["severity"] == "hard")
    return {"schema": SCHEMA, "as_of": args.as_of, "mutations": "none (read-only inventory)",
            "jobs": rows, "findings": findings,
            "summary": {"jobs": len(rows), "hard": hard, "soft": len(findings) - hard},
            "verdict": "FAIL" if hard else "PASS"}


class Parser(argparse.ArgumentParser):
    def error(self, message):
        emit({"schema": SCHEMA, "error": "bad_arguments", "detail": message})
        sys.exit(2)


def main(argv):
    p = Parser(description="Read-only scheduled-job inventory check (zero model calls).")
    p.add_argument("--jobs", required=True, help="jobs JSON list")
    p.add_argument("--as-of", required=True, help="YYYY-MM-DD reference date")
    args = p.parse_args(argv)
    try:
        out = run(args)
    except (KeyError, TypeError, AttributeError) as exc:
        emit({"schema": SCHEMA, "error": "malformed_input", "detail": type(exc).__name__})
        return 2
    except InputError as exc:
        emit({"schema": SCHEMA, "error": exc.code, "detail": exc.detail})
        return 2
    emit(out)
    return 1 if out["verdict"] == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
