#!/usr/bin/env python3
"""Nudge planner: zero model calls, standard library only, READ-ONLY.

Inputs
  --signals  count_and_signal.py output ({"active": [{"id", "entries"}, ...]}) or {"counts": {"<agent>": N}}
  --sent-log TSV rows "agent<TAB>threshold<TAB>YYYY-MM-DD" (optional header row starting with "agent").
             A non-empty file whose last byte is not a newline is refused (exit 2): appending to it would
             fuse two rows. Identical repeated rows are accepted and collapsed into one (idempotent).
Any delivered threshold (sent-log row or the snapshot's last_signal_threshold) above the agent's current count is
exit 2 (threshold_above_count), checked before already_sent suppression. Padded or empty agent ids are exit 2
(id_whitespace).
  --states   {"shared_card": "<path>", "agents": {"<agent>": {"state": "active", "card": "<path>"}}}
  --previous optional earlier signals file: a count that went DOWN is an anomaly (count drift).
Due threshold = the highest one crossed: 400 / 800 = re-read core files and write the handover note
(never "hand over"); 1,000 = early notice; 1,200 = propose a handover to the owner (never automatic);
a held proposal is re-asked only every +300 entries (1,500, 1,800, ...), and only when the agent's state says
"held": true (the owner's recorded answer). A sent-log row proves delivery, never a hold: with a proposal sent and
no hold recorded, the agent is skipped as "awaiting_owner_answer". First sighting at >= 1,500 = PROPOSE_HANDOVER.
Output only NEW (agent, threshold) pairs, i.e. not in the sent-log and above the highest threshold already sent.
Agents not "active" (retired, handover_in_progress, ...) or unknown are skipped. An agent with no role card
falls back to the shared card. The deliverer appends "sent_log_append" after delivery; this script never writes.
Exit: 0 = plan made, 1 = anomaly found (count drift: verify the counter before sending), 2 = malformed input.
"""
import argparse
import json
import os
import sys
from datetime import datetime

SCHEMA = "nudge-plan/v1"
REREAD, WARN, PROPOSE, STEP = (400, 800), 1000, 1200, 300


class InputError(Exception):
    def __init__(self, code, detail):
        super().__init__(detail)
        self.code, self.detail = code, detail


def emit(obj):
    sys.stdout.write(json.dumps(obj, indent=2, sort_keys=True) + "\n")


def parse_date(value, where):
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except (TypeError, ValueError):
        raise InputError("bad_date", f"{where}: {value!r} is not YYYY-MM-DD")
    return value


def no_dup_keys(pairs):
    keys = [k for k, _ in pairs]
    if len(set(keys)) != len(keys):
        raise InputError("duplicate_id", f"duplicate key in JSON object: {sorted({k for k in keys if keys.count(k) > 1})}")
    return dict(pairs)


def load_json(path, label):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh, object_pairs_hook=no_dup_keys)
    except OSError as exc:
        raise InputError(f"{label}_unreadable", f"{path!r}: {type(exc).__name__}")
    except ValueError as exc:
        raise InputError("bad_json", f"{path!r}: {exc}")


def strict_id(v, where):
    """Agent ids are compared exactly: empty or padded strings are exit 2, never stripped or silently unmatched."""
    if not isinstance(v, str) or not v.strip() or v != v.strip():
        raise InputError("id_whitespace", f"{where} is empty, not a string, or has leading/trailing whitespace")
    return v


def known_threshold(t):
    return t in REREAD or t == WARN or (t >= PROPOSE and (t - PROPOSE) % STEP == 0)


def counts_from(doc, label, delivered=None):
    """Return {agent: entries or None}. With a counter snapshot, its last_signal_threshold values are added to
    `delivered` as already-delivered history (so an empty sent-log never re-issues an already_signaled nudge)."""
    if isinstance(doc, dict) and "incomplete_input" in doc:
        raise InputError("incomplete_snapshot", f"{label} carries incomplete_input: re-run the counter on complete inputs")
    if isinstance(doc, dict) and isinstance(doc.get("active"), list):
        out = {}
        for i, row in enumerate(doc["active"]):
            if not isinstance(row, dict) or "id" not in row or "entries" not in row:
                raise InputError("missing_key", f"{label}.active[{i}] needs id and entries")
            strict_id(row["id"], f"{label}.active[{i}].id")
            if row["id"] in out:
                raise InputError("duplicate_id", f"{label}: agent {row['id']!r} appears twice in the snapshot")
            out[row["id"]] = row["entries"]
            last = row.get("last_signal_threshold", 0)
            if not isinstance(last, int) or isinstance(last, bool) or (last != 0 and not known_threshold(last)):
                raise InputError("bad_value", f"{label}: last_signal_threshold for {row['id']!r} is not a known threshold")
            if delivered is not None and last:
                delivered.setdefault(row["id"], set()).add(last)
    elif isinstance(doc, dict) and isinstance(doc.get("counts"), dict):
        out = dict(doc["counts"])
    else:
        raise InputError("missing_key", f"{label} needs an 'active' list or a 'counts' object")
    for agent, n in out.items():
        strict_id(agent, f"{label} agent id")   # same validation for the current and the --previous snapshot
        if n is not None and (not isinstance(n, int) or isinstance(n, bool) or n < 0):
            raise InputError("bad_value", f"{label}: entries for {agent!r} must be a non-negative integer or null")
    return out


def read_sent_log(path, as_of=None):
    try:
        with open(path, "rb") as fh:
            raw = fh.read()
    except OSError as exc:
        raise InputError("sent_log_unreadable", f"{path!r}: {type(exc).__name__}")
    if raw and not raw.endswith(b"\n"):
        raise InputError("tsv_missing_" + "trailing_newline", f"{path!r}: last byte is not a newline; "
                         "fix the file before anything appends to it")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise InputError("sent_log_unreadable", f"{path!r}: not UTF-8")
    sent = {}
    for n, line in enumerate(text.split("\n")[:-1] if text else [], 1):
        if not line.strip() or (n == 1 and line.startswith("agent\t")):
            continue
        cols = line.split("\t")
        if len(cols) != 3 or not cols[1].isdigit():
            raise InputError("tsv_bad_row", f"{path!r} line {n}: want agent<TAB>threshold<TAB>date")
        parse_date(cols[2], f"{path!r} line {n}")
        if as_of is not None and cols[2] > as_of:   # ISO dates compare as strings
            raise InputError("inconsistent_evidence", f"{path!r} line {n}: delivery dated after --as-of")
        if not known_threshold(int(cols[1])):
            raise InputError("tsv_bad_threshold", f"{path!r} line {n}: threshold is not 400 / 800 / 1000 / 1200 + 300k")
        strict_id(cols[0], f"{path!r} line {n} agent")
        sent.setdefault(cols[0], set()).add(int(cols[1]))   # identical repeated rows collapse into one (idempotent)
    return sent


def due_threshold(entries):
    if entries >= PROPOSE:
        return PROPOSE + STEP * ((entries - PROPOSE) // STEP)
    if entries >= WARN:
        return WARN
    for t in sorted(REREAD, reverse=True):
        if entries >= t:
            return t
    return 0


def kind_of(t):
    if t in REREAD:
        return "REREAD", "re-read core files and write the handover note (not a handover)", False
    if t == WARN:
        return "EARLY_NOTICE", "early notice: handover proposal comes at 1,200 entries", False
    if t == PROPOSE:
        return "PROPOSE_HANDOVER", "propose a handover to the owner; never automatic", True
    return "REASK_HANDOVER", "owner held the proposal; re-ask once at this +300 step", True


def run(args):
    as_of = parse_date(args.as_of, "--as-of")
    sent = read_sent_log(args.sent_log, as_of)
    signals = load_json(args.signals, "signals")
    # merge ALL delivery history (sent-log rows + the snapshot's last_signal_threshold) first, then check it against
    # the current count BEFORE any already_sent suppression: a delivery above the count cannot have happened.
    counts = counts_from(signals, "signals", delivered=sent)   # strict_id runs inside counts_from
    for agent, ts in sorted(sent.items()):
        n = counts.get(agent)
        if isinstance(n, int) and max(ts) > n:
            raise InputError("threshold_above_count", f"delivered threshold {max(ts)} for {agent!r} is above its "
                                                      f"current count {n}")
    states = load_json(args.states, "states")
    if not isinstance(states, dict) or not isinstance(states.get("agents"), dict):
        raise InputError("missing_key", "states needs an 'agents' object")
    for agent in states["agents"]:
        strict_id(agent, "states agent id")
    card_root = args.card_root or os.path.dirname(os.path.abspath(args.states))
    shared = states.get("shared_card") or ""

    def pick_card(info):
        """Role card if the file exists under card_root, else the shared card if it exists, else exit 2."""
        own = info.get("card")
        if isinstance(own, str) and own and os.path.isfile(os.path.join(card_root, own)):
            return own, False
        if isinstance(shared, str) and shared and os.path.isfile(os.path.join(card_root, shared)):
            return shared, True
        raise InputError("card_missing", "neither the role card nor the shared card exists under the card root")
    previous = counts_from(load_json(args.previous, "previous"), "previous") if args.previous else {}
    new, skipped, anomalies = [], [], []
    for agent in sorted(counts):
        entries = counts[agent]
        info = states["agents"].get(agent)
        state = info.get("state") if isinstance(info, dict) else None
        if state != "active":
            skipped.append({"agent": agent, "reason": f"state_{state}" if state else "state_unknown"})
            continue
        if entries is None:
            skipped.append({"agent": agent, "reason": "count_unverified"})
            continue
        before = previous.get(agent)
        if isinstance(before, int) and entries < before:
            anomalies.append({"agent": agent, "check": "count_decreased", "previous": before, "now": entries})
            continue
        due = due_threshold(entries)
        done = sent.get(agent, set())
        if due == 0:
            continue
        if due in done or (done and max(done) >= due):
            skipped.append({"agent": agent, "reason": "already_sent", "threshold": due})
            continue
        kind, action, owner = kind_of(due)
        if due > PROPOSE:
            proposed_before = any(t >= PROPOSE for t in done)   # a sent row = delivered, NOT the owner's answer
            if not proposed_before:
                kind, action, owner = kind_of(PROPOSE)          # first sighting at >= 1,500: a first proposal
            elif info.get("held") is not True:
                skipped.append({"agent": agent, "reason": "awaiting_owner_answer", "threshold": due})
                continue
        card, fallback = pick_card(info)
        new.append({"agent": agent, "entries": entries, "threshold": due, "kind": kind, "action": action,
                    "owner_approval_required": owner, "auto_handover": False,
                    "card": card, "card_fallback": fallback})
    return {"schema": SCHEMA, "as_of": as_of, "mutations": "none (read-only planner)",
            "new": new, "skipped": skipped, "anomalies": anomalies,
            "sent_log_append": [f"{n['agent']}\t{n['threshold']}\t{as_of}" for n in new],
            "wake_model": bool(anomalies) or any(n["owner_approval_required"] for n in new),
            "summary": {"new": len(new), "skipped": len(skipped), "anomalies": len(anomalies),
                        "proposals": sum(1 for n in new if n["owner_approval_required"])}}


class Parser(argparse.ArgumentParser):
    def error(self, message):
        emit({"schema": SCHEMA, "error": "bad_arguments", "detail": message})
        sys.exit(2)


def main(argv):
    p = Parser(description="Read-only nudge planner (zero model calls).")
    p.add_argument("--signals", required=True)
    p.add_argument("--sent-log", required=True)
    p.add_argument("--states", required=True)
    p.add_argument("--previous")
    p.add_argument("--card-root", help="folder the card paths are relative to (default: the states file's folder)")
    p.add_argument("--as-of", required=True, help="YYYY-MM-DD; written into suggested sent-log rows")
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
    return 1 if out["anomalies"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
