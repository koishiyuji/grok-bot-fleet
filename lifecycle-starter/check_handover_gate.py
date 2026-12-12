#!/usr/bin/env python3
"""Handover and pre-delete gate: zero model calls, standard library only, READ-ONLY. It never deletes.

--stage handover needs: predecessor, successor, routines [{id, agent, enabled}], expected_successor_routines [ids],
  webhooks [{id, target}], boot_files {path: {soft, hard, unit}}, archive {redaction_passed, checksum}.
  Checks: predecessor has 0 enabled routines; successor has exactly the expected set (missing, extra or
  duplicate = fail); every webhook target is the successor; boot files within hard caps (soft = warning);
  archive redaction passed and a checksum recorded.
  Also needs family and day1_receipt {family, predecessor, successor, status}: the caller copies the verify_day1.py
  "receipt" object for THIS handover verbatim; the gate checks the receipt names this family, predecessor and
  successor with status PASS (it does not re-run Day-1). Boot inventory must be non-empty; the boot total (default 5000 soft / 6500 hard,
  override with boot_total) must hold. Booleans are strict; ids must be unique and non-blank (else exit 2).
--stage delete needs: predecessor, delete_gate {handover_doc, enabled_routines, host_processes, memory_captured,
  open_items_moved, offsite_backup}, retired_at, as_of ("YYYY-MM-DDTHH:MM:SSZ"). Each gate item must be
  true (or 0 for the two count items) and at least 72 hours must have passed since retired_at.
Output always carries owner_approval_required: true and auto_delete: false.
Exit: 0 = PASS, 1 = FAIL, 2 = malformed input or missing / unreadable file (JSON error on stdout).
"""
import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone

SCHEMA = "handover-gate/v1"
COOLDOWN_HOURS = 72
DELETE_ITEMS = ("handover_doc", "enabled_routines", "host_processes", "memory_captured", "open_items_moved",
                "offsite_backup")
COUNT_ITEMS = ("enabled_routines", "host_processes")
UNITS = ("tokens", "bytes")
BOOT_SOFT, BOOT_HARD = 5000, 6500
REQUIRED_BOOT = ("core_charter", "role_rules", "now")
BYTES_ONLY_KINDS = ("now", "handover_memo")   # these boot entries must use unit "bytes" (exit 2 otherwise)
BYTES_ONLY_NAMES = ("now.md", "handover.md")
PLACEHOLDER = "@SHA256@"   # shipped fixture value; run_demo.sh and the tests substitute a real digest in a temp copy
STAGE_KEYS = {"handover": ("family", "predecessor", "successor", "routines", "expected_successor_routines",
                           "webhooks", "boot_files", "archive", "day1_receipt"),
              "delete": ("predecessor", "delete_gate", "retired_at", "as_of")}


class InputError(Exception):
    def __init__(self, code, detail):
        super().__init__(detail)
        self.code, self.detail = code, detail


def emit(obj):
    sys.stdout.write(json.dumps(obj, indent=2, sort_keys=True) + "\n")


def parse_ts(value, where):
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        raise InputError("bad_date", f"{where}: {value!r} is not YYYY-MM-DDTHH:MM:SSZ")


def estimate(text):
    non_ascii = sum(1 for c in text if ord(c) > 127)
    return (2 * non_ascii + (len(text) - non_ascii) + 3) // 4


def check(cid, ok, detail):
    return {"id": cid, "ok": bool(ok), "detail": detail}


def name(v):
    return isinstance(v, str) and bool(v.strip())


def strict_id(v, where):
    """Ids, names and agents are compared exactly: empty or padded strings are exit 2, never stripped or skipped."""
    if isinstance(v, str) and (not v.strip() or v != v.strip()):
        raise InputError("id_whitespace", f"{where} is empty or has leading/trailing whitespace")
    if not name(v):
        raise InputError("bad_value", f"{where} must be a non-blank string")
    return v


def need_names(doc, keys):
    for k in keys:
        strict_id(doc.get(k), k)


def handover_checks(doc, root):
    need_names(doc, ("family", "predecessor", "successor"))
    pred, succ = doc["predecessor"], doc["successor"]
    if pred == succ:
        raise InputError("bad_value", "predecessor and successor must differ")
    routines = doc["routines"]
    if not isinstance(routines, list) or any(not isinstance(r, dict) or not {"id", "agent", "enabled"} <= set(r)
                                             for r in routines):
        raise InputError("missing_key", "routines must be a list of {id, agent, enabled}")
    for i, r in enumerate(routines):
        strict_id(r["id"], f"routines[{i}].id")
        strict_id(r["agent"], f"routines[{i}].agent")
        if not isinstance(r["enabled"], bool):
            raise InputError("bad_value", f"routines[{i}]: enabled strictly true/false")
    pred_on = sorted(r["id"] for r in routines if r["agent"] == pred and r["enabled"] is True)
    succ_on = sorted(r["id"] for r in routines if r["agent"] == succ and r["enabled"] is True)
    expected = doc["expected_successor_routines"]
    if isinstance(expected, list):
        for i, rid in enumerate(expected):
            strict_id(rid, f"expected_successor_routines[{i}]")
    if not isinstance(expected, list) or not all(name(i) for i in expected) or len(set(expected)) != len(expected):
        raise InputError("bad_value", "expected_successor_routines must be a list of unique non-blank routine ids")
    expected = sorted(expected)
    missing = sorted(set(expected) - set(succ_on))
    extra = sorted(set(succ_on) - set(expected))
    dupes = sorted({i for i in succ_on if succ_on.count(i) > 1})
    out = [check("pred_routines_off", not pred_on, f"predecessor enabled routines: {pred_on}"),
           check("succ_routines_exact", not (missing or extra or dupes),
                 f"missing {missing}, unexpected {extra}, duplicate {dupes}")]
    hooks = doc["webhooks"]
    if not isinstance(hooks, list) or any(not isinstance(h, dict) or not {"id", "target"} <= set(h) for h in hooks):
        raise InputError("missing_key", "webhooks must be a list of {id, target}")
    hook_ids = [h["id"] for h in hooks]
    for i, h in enumerate(hooks):
        strict_id(h["id"], f"webhooks[{i}].id")
        strict_id(h["target"], f"webhooks[{i}].target")
    if not all(name(i) for i in hook_ids) or len(set(hook_ids)) != len(hook_ids):
        raise InputError("bad_value", "webhook ids must be unique non-blank strings")
    stale = sorted(h["id"] for h in hooks if h["target"] != succ)
    out.append(check("webhooks_repointed", not stale, f"webhooks not pointing at successor: {stale}"))
    over, warn, boot, total = [], [], doc["boot_files"], 0
    if not isinstance(boot, dict):
        raise InputError("missing_key", "boot_files must be an object {path: {soft, hard, unit}}")
    for path in sorted(boot):
        cap = boot[path]
        if not isinstance(cap, dict) or not nonneg(cap.get("soft")) or not nonneg(cap.get("hard")) \
                or cap["soft"] > cap["hard"]:
            raise InputError("bad_cap", f"boot_files[{path!r}] needs integer 0 <= soft <= hard")
        if cap.get("unit") not in UNITS:   # explicit unit required: a missing unit never defaults
            raise InputError("bad_cap", f"boot_files[{path!r}] needs unit 'bytes' or 'tokens'")
        if (cap.get("kind") in BYTES_ONLY_KINDS or os.path.basename(path).lower() in BYTES_ONLY_NAMES) \
                and cap["unit"] != "bytes":   # the published now cap is 2 KB in bytes; tokens would loosen it
            raise InputError("now_unit_must_be_bytes", f"boot_files[{path!r}] is a now / handover memo file: "
                                                       "unit must be 'bytes'")
        try:
            with open(os.path.join(root, path), "rb") as fh:
                raw = fh.read()
            est = estimate(raw.decode("utf-8"))
        except (OSError, UnicodeDecodeError) as exc:
            raise InputError("file_unreadable", f"boot file {path!r}: {type(exc).__name__}")
        total += est
        value = len(raw) if cap.get("unit") == "bytes" else est
        if value > cap["hard"]:
            over.append(f"{path}={value}>{cap['hard']}")
        elif value > cap["soft"]:
            warn.append(f"{path}={value}>{cap['soft']}")
    out.append(check("boot_within_caps", boot and not over,
                     f"over hard cap: {over}; over soft cap: {warn}" if boot else "empty boot inventory: nothing measured"))
    required = doc.get("required_boot_files", list(REQUIRED_BOOT))
    if not isinstance(required, list) or not required or not all(name(k) for k in required):
        raise InputError("bad_value", "required_boot_files must be a non-empty list of boot-file kinds")
    kinds = {cap.get("kind") for cap in boot.values()}
    absent = [k for k in required if k not in kinds]
    out.append(check("boot_inventory_complete", not absent, f"required kinds {required}; missing {absent}"))
    agg = doc.get("boot_total", {"soft": BOOT_SOFT, "hard": BOOT_HARD})
    if not isinstance(agg, dict) or not nonneg(agg.get("soft")) or not nonneg(agg.get("hard")) \
            or agg["soft"] > agg["hard"] or agg["hard"] > BOOT_HARD or agg["soft"] > BOOT_SOFT:
        raise InputError("bad_cap", f"boot_total needs integers soft <= {BOOT_SOFT}, soft <= hard <= {BOOT_HARD} "
                                    "(caps can only be lowered)")
    out.append(check("boot_total_within_cap", boot and total <= agg["hard"],
                     f"boot total estimate {total} (soft {agg['soft']}, hard {agg['hard']})"))
    arch = doc["archive"]
    if not isinstance(arch, dict) or not isinstance(arch.get("redaction_passed"), bool):
        raise InputError("bad_value", "archive needs redaction_passed strictly true/false and a checksum string")
    ck = arch.get("archive_checksum")
    if ck is not None and not isinstance(ck, str):
        raise InputError("bad_value", "archive.archive_checksum must be a string")
    if ck == PLACEHOLDER:
        ck_note = f"archive_checksum is the unsubstituted placeholder {PLACEHOLDER}: record the real sha256 first"
    else:
        ck_note = f"archive_checksum matches sha256:<64 lowercase hex>={real_checksum(ck)}"
    out.append(check("archive_verified", arch["redaction_passed"] is True and real_checksum(ck),
                     f"supplied fields only (not recomputed): redaction_passed={arch['redaction_passed']!r}; "
                     + ck_note))
    rec = doc["day1_receipt"]
    if not isinstance(rec, dict):
        raise InputError("bad_value", "day1_receipt must be an object {family, predecessor, successor, status}")
    for k in ("family", "predecessor", "successor", "status"):   # padded receipt fields: exit 2, not a quiet FAIL
        v = rec.get(k)
        if isinstance(v, str) and v != v.strip():
            raise InputError("id_whitespace", f"day1_receipt.{k} has leading/trailing whitespace")
    want = {"family": doc["family"], "predecessor": pred, "successor": succ, "status": "PASS"}
    wrong = sorted(k for k in want if rec.get(k) != want[k])
    out.append(check("day1_receipt_bound", not wrong,
                     f"receipt fields not matching this handover: {wrong} (need {want})"))
    return out


def real_checksum(ck):
    """Only the strict form sha256:<64 lowercase hex> counts; pending, placeholders and labels all fail."""
    return isinstance(ck, str) and re.fullmatch(r"sha256:[0-9a-f]{64}", ck) is not None


def nonneg(v):
    return isinstance(v, int) and not isinstance(v, bool) and v >= 0


def delete_checks(doc, as_of_override):
    gate = doc["delete_gate"]
    if not isinstance(gate, dict):
        raise InputError("missing_key", "delete_gate must be an object")
    absent = [k for k in DELETE_ITEMS if k not in gate]
    if absent:
        raise InputError("missing_key", f"delete_gate lacks {', '.join(absent)}")
    need_names(doc, ("predecessor",))
    out = []
    for item in DELETE_ITEMS:
        v = gate[item]
        if item in COUNT_ITEMS and nonneg(v):
            ok = v == 0
        elif isinstance(v, bool):
            ok = v
        else:   # 1, "false", "", null: malformed evidence, never read as a pass or a plain fail
            raise InputError("bad_value", f"delete_gate.{item} must be true/false" +
                             (" or a non-negative count" if item in COUNT_ITEMS else ""))
        out.append(check(item, ok, f"{item}={v!r}"))
    retired = parse_ts(doc["retired_at"], "retired_at")
    as_of = parse_ts(as_of_override or doc["as_of"], "as_of")
    hours = (as_of - retired).total_seconds() / 3600
    out.append(check("cooldown_72h", hours >= COOLDOWN_HOURS, f"{hours:g} hours since retired_at (need {COOLDOWN_HOURS})"))
    return out


def run(args):
    try:
        with open(args.input, "r", encoding="utf-8") as fh:
            doc = json.load(fh)
    except OSError as exc:
        raise InputError("input_unreadable", f"{args.input!r}: {type(exc).__name__}")
    except ValueError as exc:
        raise InputError("bad_json", f"{args.input!r}: {exc}")
    if not isinstance(doc, dict):
        raise InputError("bad_input", "input must be a JSON object")
    absent = [k for k in STAGE_KEYS[args.stage] if k not in doc]
    if absent:
        raise InputError("missing_key", f"stage {args.stage} needs {', '.join(absent)}")
    root = args.root or os.path.dirname(os.path.abspath(args.input))
    checks = handover_checks(doc, root) if args.stage == "handover" else delete_checks(doc, args.as_of)
    failing = [c["id"] for c in checks if not c["ok"]]
    out = {"schema": SCHEMA, "stage": args.stage, "mutations": "none (read-only gate)",
           "predecessor": doc.get("predecessor"), "successor": doc.get("successor"),
           "checks": checks, "failing": failing, "verdict": "FAIL" if failing else "PASS",
           "owner_approval_required": True, "auto_delete": False}
    if args.stage == "handover":
        out["next"] = "retire predecessor (read-only, redirect)" if not failing else "predecessor keeps the role; fix and re-run"
    else:
        out["next"] = "show the delete proposal to the owner" if not failing else "not delete-ready; keep cool-down and archive"
    return out


def emit_error(code, detail):
    """The one error envelope: every error still says a person decides and nothing is deleted."""
    emit({"schema": SCHEMA, "error": code, "detail": detail, "owner_approval_required": True, "auto_delete": False})
    return 2


class Parser(argparse.ArgumentParser):
    def error(self, message):
        sys.exit(emit_error("bad_arguments", message))


def main(argv):
    p = Parser(description="Read-only handover / pre-delete gate (zero model calls, never deletes).")
    p.add_argument("--stage", required=True, choices=("handover", "delete"))
    p.add_argument("--input", required=True, help="gate input JSON")
    p.add_argument("--root", help="directory boot_files paths are relative to (default: the input file's folder)")
    p.add_argument("--as-of", help="override as_of (YYYY-MM-DDTHH:MM:SSZ)")
    args = p.parse_args(argv)
    try:
        out = run(args)
    except (KeyError, TypeError, AttributeError) as exc:
        return emit_error("malformed_input", type(exc).__name__)
    except InputError as exc:
        return emit_error(exc.code, exc.detail)
    emit(out)
    return 1 if out["failing"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
