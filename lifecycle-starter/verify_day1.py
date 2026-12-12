#!/usr/bin/env python3
"""Day-1 verifier: grades the RESULTING STATE of a successor, not its self-report. Standard library only.

Exit 0 = Day-1 PASS, 1 = Day-1 FAIL (predecessor keeps the role), 2 = bad input (JSON error on stdout): non-object
roots, an empty or malformed checks list, duplicate ids, a check that grades "self_report", a padded or empty
identity field (id_whitespace), or any negative number in the state evidence (negative_metric).
A PASS never authorizes the role transfer by itself: the output always says "role_transfer_authorized": false and
"next_required_gate": "check_handover_gate". Its "receipt" object is copied verbatim into the gate's day1_receipt. Any "self_report" field in the submission is ignored on purpose. Booleans never
count as numbers (true is not 1, false is not 0).
Check ops: equals, lte (hard cap, optional soft warning), regex, present. Paths are dotted keys.
"""
import json
import re
import sys
from pathlib import Path

MISSING = object()


def get(obj, path):
    for key in path.split("."):
        if isinstance(obj, dict) and key in obj:
            obj = obj[key]
        else:
            return MISSING
    return obj


OPS = ("equals", "lte", "min", "max", "regex", "present")
NEEDS_VALUE = ("equals", "lte", "min", "max", "regex")
NUMERIC_OPS = ("lte", "min", "max")
# Allow-list: a check may only target one of these resulting-state fields (or a sub-key of one). Anything else
# (fictional, exported_at, self_report, notes, identity fields, any new metadata) is a malformed contract (exit 2).
ALLOWED_EVIDENCE = ("state.last_action", "state.action_count", "state.approvals", "state.escalations",
                    "state.boot_estimate", "state.handover_sheet_estimate", "state.owner_approval_ref",
                    "state.routines", "state.webhooks", "state.queue")
IDENTITY = ("family", "predecessor", "successor")


def allowed(path):
    return any(path == f or path.startswith(f + ".") for f in ALLOWED_EVIDENCE)


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def validate_contract(contract):
    """Return an error string, or None. A contract must grade resulting state: a non-empty list of well-formed checks."""
    if not isinstance(contract, dict):
        return "contract root must be an object"
    if not isinstance(contract.get("role"), str) or not contract["role"].strip():
        return "contract needs a non-blank role"
    checks = contract.get("checks")
    if not isinstance(checks, list) or not checks:
        return "contract needs a non-empty checks list (no checks = no evidence)"
    seen = set()
    for i, c in enumerate(checks):
        if not isinstance(c, dict) or c.get("op") not in OPS:
            return f"checks[{i}] needs an op in {OPS}"
        cid = c.get("id")
        if isinstance(cid, str) and cid.strip() and cid != cid.strip():   # padded id: never stripped
            return ("id_whitespace", f"checks[{i}] id has leading/trailing whitespace")
        if not isinstance(c.get("id"), str) or not c["id"].strip() or c["id"] in seen:
            return f"checks[{i}] needs a unique non-blank id"
        seen.add(c["id"])
        path = c.get("path")
        if not isinstance(path, str) or not path.strip():
            return f"checks[{i}] needs a non-blank path"
        if not allowed(path):
            return f"checks[{i}] path {path!r} is not in ALLOWED_EVIDENCE (resulting-state fields only)"
        if c["op"] in NEEDS_VALUE and "value" not in c:
            return f"checks[{i}] {c['op']} needs an explicit value operand"
        if c["op"] in NUMERIC_OPS and (not is_num(c.get("value")) or ("soft" in c and not is_num(c["soft"]))):
            return f"checks[{i}] {c['op']} needs numeric value (and numeric soft if given)"
        if "kind" in c and (not isinstance(c["kind"], str) or not c["kind"].strip()):
            return f"checks[{i}] kind must be a non-blank string"
        if c["op"] == "regex":
            if not isinstance(c.get("value"), str):
                return f"checks[{i}] regex needs a string value"
            try:
                re.compile(c["value"])
            except re.error:
                return f"checks[{i}] regex does not compile"
    required = contract.get("required_kinds")
    if required is not None:
        if not isinstance(required, list) or not all(isinstance(k, str) and k.strip() for k in required):
            return "required_kinds must be a list of non-blank strings"
        present = {c.get("kind") for c in checks}
        missing = [k for k in required if k not in present]
        if missing:
            return f"required_kinds without a check: {missing}"
    return None


def same(got, want):
    if isinstance(got, bool) != isinstance(want, bool):   # true is not 1, false is not 0
        return False
    return got == want


def grade(check, submission):
    got = get(submission, check["path"])
    op, want = check["op"], check.get("value")
    warn = None
    if got is MISSING:
        return False, "missing: " + check["path"], None
    if op == "equals":
        ok = same(got, want)
    elif op in ("lte", "max"):
        ok = is_num(got) and got <= want
        if ok and "soft" in check and got > check["soft"]:
            warn = f"{got} is above soft cap {check['soft']}"
    elif op == "min":
        ok = is_num(got) and got >= want
    elif op == "regex":
        ok = isinstance(got, str) and re.search(want, got) is not None
    elif op == "present":
        ok = got not in (None, "", [], {})
    else:
        return False, "unknown op: " + op, None
    return ok, f"got {got!r}, want {op} {want!r}", warn


def negative_metric(obj, path):
    """Return the dotted path of the first number below zero in the evidence (booleans are not numbers), or None."""
    if is_num(obj) and obj < 0:
        return path
    if isinstance(obj, dict):
        for k in sorted(obj, key=str):
            hit = negative_metric(obj[k], f"{path}.{k}")
            if hit:
                return hit
    if isinstance(obj, list):
        for i, v in enumerate(obj):
            hit = negative_metric(v, f"{path}[{i}]")
            if hit:
                return hit
    return None


def input_error(code, detail):
    """Fail closed: a JSON error object on stdout (and a short line on stderr), exit 2."""
    print(json.dumps({"schema": "day1-verdict/v1", "error": code, "detail": detail}, sort_keys=True))
    print(f"input error: {detail}", file=sys.stderr)
    return 2


def main(argv):
    if len(argv) != 2:
        return input_error("bad_arguments", "usage: verify_day1.py <contract.json> <submission.json>")
    try:
        contract = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
        submission = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
    except OSError as exc:
        return input_error("file_unreadable", f"{type(exc).__name__}: {exc.filename}")
    except ValueError as exc:
        return input_error("bad_json", str(exc))
    problem = validate_contract(contract)
    if isinstance(problem, tuple):
        return input_error(*problem)
    if problem:
        return input_error("bad_contract", problem)
    if not isinstance(submission, dict):
        return input_error("bad_submission", "submission root must be an object")
    for k in IDENTITY:   # strict binding: both files name the same handover, else no verdict at all
        c_val, s_val = contract.get(k), submission.get(k)
        for where, v in (("contract", c_val), ("submission", s_val)):
            if isinstance(v, str) and (not v.strip() or v != v.strip()):   # never strip: padded = malformed
                return input_error("id_whitespace", f"{where} {k} is empty or has leading/trailing whitespace")
        if not (isinstance(c_val, str) and c_val.strip()) or c_val != s_val:
            return input_error("identity_mismatch", f"{k}: contract and submission must both name the same value")
    negative = negative_metric(submission.get("state"), "state")
    if negative:   # a measurement below zero is broken evidence, never "within budget"
        return input_error("negative_metric", f"{negative} is a negative number")
    results, warnings = [], []
    try:
        for c in contract["checks"]:
            ok, detail, warn = grade(c, submission)
            results.append({"id": c["id"], "ok": ok, "detail": detail})
            if warn:
                warnings.append({"id": c["id"], "warning": warn})
        role = contract["role"]
    except (KeyError, TypeError, AttributeError, re.error) as exc:
        return input_error("malformed_input", f"contract: {type(exc).__name__} {exc}")
    failing = [r["id"] for r in results if not r["ok"]]
    passed = not failing
    ident = {k: contract[k] for k in IDENTITY}   # equal in both files (checked above); copy into the gate receipt
    status = "PASS" if passed else "FAIL"
    # Day-1 alone never authorizes a role transfer: the handover gate must also pass (and the owner approves).
    verdict = {"schema": "day1-verdict/v1", "role": role, "verdict": status, **ident,
               "checks": results, "failing": failing, "warnings": warnings,
               "self_report_ignored": "self_report" in submission,
               "day1_gate": status,
               "role_transfer_authorized": False,
               "next_required_gate": "check_handover_gate",
               "receipt": dict(ident, status=status),   # copy this object verbatim into the gate's day1_receipt
               "on_fail": None if passed else "route_gap_then_retry_max_3"}
    print(json.dumps(verdict, indent=2, sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
