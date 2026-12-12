#!/usr/bin/env python3
"""Skill lint: zero model calls, standard library only, READ-ONLY.

Input: a skills directory with one <id>/SKILL.md per skill (YAML front matter with name and description),
an optional usage JSON {"<id>": "YYYY-MM-DD" | null} and a fixed --as-of date.
Checks (hard = blocks, soft = review):
  count > 80 hard, > 60 soft | description > 250 chars hard, > 200 soft | description starts "Use when" (hard)
  name and description present (hard) | name == folder id, kebab-case, no numeric segment (hard)
  body <= 200 lines (hard) | unused > 90 days or never used: soft retire/merge candidate (needs --usage)
Exit: 0 = clean or soft only, 1 = at least one hard finding, 2 = malformed input or unreadable path.
"""
import argparse
import json
import os
import re
import sys
from datetime import datetime

COUNT_SOFT, COUNT_HARD = 60, 80
DESC_SOFT, DESC_HARD = 200, 250
BODY_MAX_LINES = 200
STALE_DAYS = 90
KEBAB = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$")
SCHEMA = "skill-lint/v1"


class InputError(Exception):
    def __init__(self, code, detail):
        super().__init__(detail)
        self.code, self.detail = code, detail


def emit(obj):
    sys.stdout.write(json.dumps(obj, indent=2, sort_keys=True) + "\n")


def parse_date(value, where):
    try:
        return datetime.strptime(value, "%Y-%m-%d")
    except (TypeError, ValueError):
        raise InputError("bad_date", f"{where}: {value!r} is not YYYY-MM-DD")


def unquote(v):
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    return v


def front_matter(text):
    """Return (fields, body_lines) or (None, all_lines). Reads top-level 'key: value' and folded '>-' / '|' blocks."""
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return None, lines
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        return None, lines
    fields, key, block, inline = {}, None, [], None
    for raw in lines[1:end]:
        if raw[:1] in (" ", "\t"):
            if key is not None:
                block.append(raw.strip())
            elif inline is not None and raw.strip():   # continuation of an inline plain scalar: fold it in
                fields[inline] = (fields[inline] + " " + raw.strip()).strip()
            continue
        if key is not None:
            fields[key] = " ".join(x for x in block if x)
            key, block = None, []
        inline = None
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", raw)
        if not m:
            continue
        name, value = m.group(1), m.group(2).strip()
        if value in (">", ">-", ">+", "|", "|-", "|+", ""):
            key, block = name, []
        else:
            fields[name] = unquote(value)
            inline = name
    if key is not None:
        fields[key] = " ".join(x for x in block if x)
    body = lines[end + 1:]
    if body and body[-1] == "":
        body = body[:-1]
    return fields, body


def lint_one(skill_id, path):
    findings = []

    def add(severity, check, detail):
        findings.append({"skill": skill_id, "severity": severity, "check": check, "detail": detail})

    if not KEBAB.match(skill_id):
        add("hard", "id_not_kebab", f"folder id {skill_id!r} is not kebab-case")
    if any(part.isdigit() for part in skill_id.split("-")):
        add("hard", "id_numeric", f"folder id {skill_id!r} has a numeric segment")
    if not os.path.isfile(path):
        add("hard", "skill_md_missing", "folder has no SKILL.md")
        return findings, None
    try:
        with open(path, "r", encoding="utf-8") as fh:
            text = fh.read()
    except (OSError, UnicodeDecodeError) as exc:
        raise InputError("file_unreadable", f"{skill_id}/SKILL.md: {type(exc).__name__}")
    fields, body = front_matter(text)
    if fields is None:
        add("hard", "front_matter_missing", "SKILL.md must start with a '---' front matter block")
        return findings, None
    name, desc = fields.get("name", ""), fields.get("description", "")
    if name and name != name.strip():   # a quoted padded name is never stripped or compared loosely
        raise InputError("id_whitespace", f"{skill_id}/SKILL.md name has leading/trailing whitespace")
    if not name:
        add("hard", "name_missing", "front matter has no name")
    elif name != skill_id:
        add("hard", "name_mismatch", f"name {name!r} differs from folder id {skill_id!r}")
    if not desc:
        add("hard", "desc_missing", "front matter has no description")
    else:
        if not desc.startswith("Use when"):
            add("hard", "desc_not_use_when", "description must start with 'Use when'")
        if len(desc) > DESC_HARD:
            add("hard", "desc_over_hard", f"{len(desc)} chars > {DESC_HARD}")
        elif len(desc) > DESC_SOFT:
            add("soft", "desc_over_soft", f"{len(desc)} chars > {DESC_SOFT}")
    if len(body) > BODY_MAX_LINES:
        add("hard", "body_too_long", f"{len(body)} body lines > {BODY_MAX_LINES}")
    return findings, {"id": skill_id, "name": name, "description_chars": len(desc), "body_lines": len(body)}


def run(args):
    as_of = parse_date(args.as_of, "--as-of")
    if not os.path.isdir(args.skills):
        raise InputError("skills_dir_missing", f"{args.skills!r} is not a readable directory")
    try:
        ids = sorted(d for d in os.listdir(args.skills) if os.path.isdir(os.path.join(args.skills, d)))
    except OSError as exc:
        raise InputError("skills_dir_unreadable", f"{args.skills!r}: {type(exc).__name__}")
    usage = None
    if args.usage:
        try:
            with open(args.usage, "r", encoding="utf-8") as fh:
                usage = json.load(fh)
        except OSError as exc:
            raise InputError("usage_unreadable", f"{args.usage!r}: {type(exc).__name__}")
        except ValueError as exc:
            raise InputError("bad_json", f"{args.usage!r}: {exc}")
        if not isinstance(usage, dict):
            raise InputError("bad_usage", "usage JSON must be an object {id: YYYY-MM-DD or null}")
    for sid in ids + sorted(usage or {}):   # folder ids and usage keys: empty or padded = exit 2, never stripped
        if not sid.strip() or sid != sid.strip():
            raise InputError("id_whitespace", "a skill id (folder name or usage key) is empty or has "
                                              "leading/trailing whitespace")
    findings, skills = [], []
    for sid in ids:
        f, info = lint_one(sid, os.path.join(args.skills, sid, "SKILL.md"))
        findings.extend(f)
        if info is None:
            continue
        if usage is not None:
            last = usage.get(sid)
            if last is None:
                info["days_unused"] = None
                findings.append({"skill": sid, "severity": "soft", "check": "never_used",
                                 "detail": "no recorded use: retire or merge candidate"})
            else:
                days = (as_of - parse_date(last, f"usage[{sid!r}]")).days
                if days < 0:   # a last-use date after --as-of must never read as fresh
                    raise InputError("future_evidence", f"usage[{sid!r}] {last} is after --as-of")
                info["days_unused"] = days
                if days > STALE_DAYS:
                    findings.append({"skill": sid, "severity": "soft", "check": "stale",
                                     "detail": f"unused {days} days > {STALE_DAYS}: retire or merge candidate"})
        skills.append(info)
    n = len(ids)
    if n > COUNT_HARD:
        findings.append({"skill": "*", "severity": "hard", "check": "count_over_hard", "detail": f"{n} skills > {COUNT_HARD}"})
    elif n > COUNT_SOFT:
        findings.append({"skill": "*", "severity": "soft", "check": "count_over_soft", "detail": f"{n} skills > {COUNT_SOFT}"})
    findings.sort(key=lambda x: (x["skill"], x["check"]))
    hard = sum(1 for x in findings if x["severity"] == "hard")
    return {"schema": SCHEMA, "as_of": args.as_of, "mutations": "none (read-only lint)",
            "usage_checked": usage is not None, "skills": skills, "findings": findings,
            "summary": {"skills": n, "hard": hard, "soft": len(findings) - hard},
            "verdict": "FAIL" if hard else "PASS"}


class Parser(argparse.ArgumentParser):
    def error(self, message):
        emit({"schema": SCHEMA, "error": "bad_arguments", "detail": message})
        sys.exit(2)


def main(argv):
    p = Parser(description="Read-only skill lint (zero model calls).")
    p.add_argument("--skills", required=True, help="directory with <id>/SKILL.md folders")
    p.add_argument("--usage", help="optional JSON {id: last-used YYYY-MM-DD or null}")
    p.add_argument("--as-of", required=True, help="YYYY-MM-DD reference date (fixed for reproducibility)")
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
