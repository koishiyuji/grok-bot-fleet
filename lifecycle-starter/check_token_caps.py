#!/usr/bin/env python3
"""Token and byte cap check: zero model calls, standard library only, READ-ONLY.

Caps JSON:
  {"files": {"<path or glob>": {"soft": N, "hard": N, "unit": "tokens" | "bytes"}, ...},   (unit is required)
   "boot_total": {"soft": 5000, "hard": 6500, "files": ["<path or glob>", ...]}}   (boot_total optional)
A now file or handover memo (kind "now" / "handover_memo", or file name now.md / handover.md) must use unit
"bytes"; "tokens" there is exit 2 (now_unit_must_be_bytes).
Paths are relative to --root. A file matched by several patterns is graded by the first one listed.
Status per file: value <= soft -> OK; soft < value <= hard -> SOFT; value > hard -> HARD.
Estimate = ceil(non-ASCII chars / 2 + ASCII chars / 4) (repository heuristic, not provider counts).
Exit: 0 = no HARD (SOFT only is fine), 1 = at least one HARD, 2 = malformed caps, a pattern that matches
nothing, or a missing / unreadable file (fail closed; a JSON error object is printed on stdout).
"""
import argparse
import glob
import json
import os
import sys

UNITS = ("tokens", "bytes")   # tokens = the repository estimate; no default: a missing unit is exit 2
# The now file and handover memos have published BYTE caps (2 KB now): "tokens" there would loosen the cap ~4x.
BYTES_ONLY_KINDS = ("now", "handover_memo")
BYTES_ONLY_NAMES = ("now.md", "handover.md")


def bytes_only(name, cap):
    """True for a now / handover memo entry: by its kind field, or by the file name of the path or pattern."""
    base = os.path.basename(str(name)).lower()
    return cap.get("kind") in BYTES_ONLY_KINDS or base in BYTES_ONLY_NAMES


def check_bytes_unit(name, cap):
    if bytes_only(name, cap) and cap.get("unit") != "bytes":
        raise InputError("now_unit_must_be_bytes", f"{name!r} is a now / handover memo file: unit must be 'bytes'")


class InputError(Exception):
    def __init__(self, code, detail):
        super().__init__(detail)
        self.code, self.detail = code, detail


def emit(obj):
    sys.stdout.write(json.dumps(obj, indent=2, sort_keys=True) + "\n")


def estimate(text):
    non_ascii = sum(1 for c in text if ord(c) > 127)
    ascii_n = len(text) - non_ascii
    return (2 * non_ascii + ascii_n + 3) // 4


def status(value, soft, hard):
    if value > hard:
        return "HARD"
    if value > soft:
        return "SOFT"
    return "OK"


def is_int(v):
    return isinstance(v, int) and not isinstance(v, bool) and v >= 0


def check_cap(name, cap, need_unit=True):
    if not isinstance(cap, dict) or not is_int(cap.get("soft")) or not is_int(cap.get("hard")):
        raise InputError("bad_cap", f"cap for {name!r} needs integer soft and hard")
    if cap["soft"] > cap["hard"]:
        raise InputError("bad_cap", f"cap for {name!r} has soft > hard")
    if need_unit and cap.get("unit") not in UNITS:
        raise InputError("bad_cap", f"cap for {name!r} needs unit 'tokens' or 'bytes'")


def expand(root, pattern):
    if any(ch in pattern for ch in "*?["):
        hits = sorted(os.path.relpath(p, root) for p in glob.glob(os.path.join(root, pattern), recursive=True)
                      if os.path.isfile(p))
        if not hits:
            raise InputError("pattern_matched_nothing", f"pattern {pattern!r} matched no file")
        return [h.replace(os.sep, "/") for h in hits]
    if not os.path.exists(os.path.join(root, pattern)):
        raise InputError("file_missing", f"{pattern!r} does not exist")
    return [pattern]


def measure(root, rel):
    try:
        with open(os.path.join(root, rel), "rb") as fh:
            raw = fh.read()
        text = raw.decode("utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise InputError("file_unreadable", f"{rel!r}: {type(exc).__name__}")
    return estimate(text), len(raw)


def run(args):
    try:
        with open(args.caps, "r", encoding="utf-8") as fh:
            caps = json.load(fh)
    except OSError as exc:
        raise InputError("caps_unreadable", f"{args.caps!r}: {type(exc).__name__}")
    except ValueError as exc:
        raise InputError("bad_json", f"{args.caps!r}: {exc}")
    if not isinstance(caps, dict) or not isinstance(caps.get("files"), dict):
        raise InputError("missing_key", "caps JSON needs an object under 'files'")
    if not caps["files"]:
        raise InputError("missing_key", "caps 'files' is empty: nothing would be measured")
    if not os.path.isdir(args.root):
        raise InputError("root_missing", f"{args.root!r} is not a directory")
    rows, seen = [], set()
    for pattern, cap in caps["files"].items():
        check_cap(pattern, cap)
        check_bytes_unit(pattern, cap)
        unit = cap["unit"]
        for rel in expand(args.root, pattern):
            if rel in seen:
                continue
            seen.add(rel)
            if unit != "bytes" and os.path.basename(rel).lower() in BYTES_ONLY_NAMES:   # a glob that caught now.md
                raise InputError("now_unit_must_be_bytes", f"{rel!r} matched by {pattern!r}: unit must be 'bytes'")
            est, size = measure(args.root, rel)
            value = est if unit == "tokens" else size
            rows.append({"path": rel, "pattern": pattern, "unit": unit, "estimate": est, "bytes": size,
                         "soft": cap["soft"], "hard": cap["hard"], "status": status(value, cap["soft"], cap["hard"])})
    rows.sort(key=lambda r: r["path"])
    out = {"schema": "token-caps-report/v1", "mutations": "none (read-only measure script)", "files": rows}
    boot = caps.get("boot_total")
    if boot is not None:
        check_cap("boot_total", boot, need_unit=False)
        if not isinstance(boot.get("files"), list) or not boot["files"]:
            raise InputError("missing_key", "boot_total needs a non-empty 'files' list")
        members = []
        for pattern in boot["files"]:
            for rel in expand(args.root, pattern):
                if rel not in members:
                    members.append(rel)
        total = sum(measure(args.root, rel)[0] for rel in members)
        out["boot_total"] = {"files": sorted(members), "estimate": total, "soft": boot["soft"], "hard": boot["hard"],
                             "status": status(total, boot["soft"], boot["hard"])}
    statuses = [r["status"] for r in rows] + ([out["boot_total"]["status"]] if "boot_total" in out else [])
    out["summary"] = {"files": len(rows), "ok": statuses.count("OK"), "soft": statuses.count("SOFT"),
                      "hard": statuses.count("HARD")}
    out["verdict"] = "FAIL" if "HARD" in statuses else "PASS"
    return out


class Parser(argparse.ArgumentParser):
    def error(self, message):
        emit({"schema": "token-caps-report/v1", "error": "bad_arguments", "detail": message})
        sys.exit(2)


def main(argv):
    p = Parser(description="Read-only token / byte cap check (zero model calls).")
    p.add_argument("--caps", required=True, help="caps JSON file")
    p.add_argument("--root", default=".", help="directory the cap paths are relative to (default: .)")
    args = p.parse_args(argv)
    try:
        out = run(args)
    except (KeyError, TypeError, AttributeError) as exc:
        emit({"schema": "token-caps-report/v1", "error": "malformed_input", "detail": type(exc).__name__})
        return 2
    except InputError as exc:
        emit({"schema": "token-caps-report/v1", "error": exc.code, "detail": exc.detail})
        return 2
    emit(out)
    return 1 if out["verdict"] == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
