"""Offline tests for the lifecycle kit: stdlib unittest, subprocess against the scripts, temp dirs only.

Run: python3 -B -m unittest discover -s lifecycle-starter/tests -v   (from the repository root, or any folder with
the right -s path). Every test data file is synthetic and written to a temp dir; nothing in the repo is written.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
REPO = KIT.parent
EX = KIT / "examples"
SCANNER = REPO / "scripts" / "check-redaction.sh"
IDENT = {"family": "docs", "predecessor": "docs-g1", "successor": "docs-g2"}


def digest_value():
    """A real-looking archive checksum built at runtime (never a literal in the repo)."""
    return "sha256:" + hashlib.sha256(b"fictional archive of docs-g1").hexdigest()


def run(script, *args):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    return subprocess.run([sys.executable, str(KIT / script), *map(str, args)],
                          capture_output=True, env=env, timeout=60)


def tree_digest(root):
    out = {}
    for dirpath, _, files in os.walk(root):
        for name in files:
            p = Path(dirpath) / name
            try:
                out[str(p.relative_to(root))] = hashlib.sha256(p.read_bytes()).hexdigest()
            except OSError:
                out[str(p.relative_to(root))] = "unreadable"
    return out


class KitCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        for dirpath, dirs, files in os.walk(self.tmp):
            for n in dirs + files:
                try:
                    os.chmod(Path(dirpath) / n, 0o700)
                except OSError:
                    pass
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write(self, rel, text):
        p = self.tmp / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text.encode("utf-8") if isinstance(text, str) else text)
        return p

    def wjson(self, rel, obj):
        return self.write(rel, json.dumps(obj))

    def ok(self, script, *args, code=0):
        """Run twice; assert exit code, byte-identical output, JSON, and an untouched temp tree."""
        before = tree_digest(self.tmp)
        r1, r2 = run(script, *args), run(script, *args)
        self.assertEqual(r1.returncode, code, r1.stdout.decode() + r1.stderr.decode())
        self.assertEqual(r1.stdout, r2.stdout, "output is not deterministic")
        self.assertEqual(before, tree_digest(self.tmp), "an input file changed")
        return json.loads(r1.stdout)

    def err(self, script, *args, error=None):
        r = run(script, *args)
        self.assertEqual(r.returncode, 2, r.stdout.decode() + r.stderr.decode())
        self.assertNotIn(b"Traceback", r.stderr)
        doc = json.loads(r.stdout)
        self.assertIn("error", doc)
        if error:
            self.assertEqual(doc["error"], error)
        return doc


# === count_and_signal.py
class CountAndSignal(KitCase):
    def fleet(self, entries, boot_est=100, retired_at=None):
        self.write("logs/a-g1.jsonl", "".join('{"n": %d}\n' % i for i in range(entries)))
        self.write("boot/a-g1.md", "x" * (4 * boot_est))
        agents = [{"id": "a-g1", "role": "a", "state": "active", "log": "a-g1.jsonl", "boot_file": "a-g1.md",
                   "last_signal_threshold": 0}]
        if retired_at:
            agents.append({"id": "b-g1", "role": "b", "state": "retired", "retired_at": retired_at,
                           "archive_ref": "archive/b", "custodian_safe_to_delete": True})
        self.wjson("ledger.json", {"agents": agents})
        return ["--ledger", self.tmp / "ledger.json", "--logs", self.tmp / "logs", "--boot", self.tmp / "boot",
                "--as-of", "2026-12-12"]

    def signal(self, entries):
        return self.ok("count_and_signal.py", *self.fleet(entries))["active"][0]

    def test_entry_boundaries(self):
        expect = {399: None, 400: "REREAD_400", 799: "REREAD_400", 800: "REREAD_800", 1199: "WARN_1000",
                  1200: "PROPOSE_HANDOVER_1200"}
        for n, sig in expect.items():
            with self.subTest(entries=n):
                self.assertEqual(self.signal(n)["signal"], sig)
        self.assertTrue(self.signal(1200)["owner_approval_required"])
        self.assertFalse(self.signal(1199)["owner_approval_required"])

    def test_boot_boundaries(self):
        for est, status in {5000: "OK", 5001: "OVER_SOFT", 6500: "OVER_SOFT", 6501: "OVER_HARD"}.items():
            with self.subTest(estimate=est):
                row = self.ok("count_and_signal.py", *self.fleet(10, boot_est=est))["active"][0]
                self.assertEqual((row["boot"]["estimated"], row["boot"]["status"]), (est, status))

    def test_cooldown_71_72_hours(self):
        # as_of = 2026-12-12T00:00Z; 71 h before = 2026-12-09T01:00Z, 72 h before = 2026-12-09T00:00Z
        for ts, status in {"2026-12-09T01:00:00Z": "COOLDOWN_ACTIVE", "2026-12-09T00:00:00Z": "ELIGIBLE_DELETE_PROPOSAL"}.items():
            with self.subTest(retired_at=ts):
                row = self.ok("count_and_signal.py", *self.fleet(10, retired_at=ts))["retired"][0]
                self.assertEqual(row["status"], status)
                self.assertFalse(row["auto_delete"])

    def test_string_clearance(self):
        # review finding 7: "false" or blank clearance never becomes a delete proposal
        args = self.fleet(10, retired_at="2026-12-01T00:00:00Z")
        ledger = json.loads((self.tmp / "ledger.json").read_text())
        for archive, clear, status in [("archive/b", "false", "WAIT_CUSTODIAN"), ("archive/b", 1, "WAIT_CUSTODIAN"),
                                       ("  ", True, "BLOCKED_NO_ARCHIVE")]:
            ledger["agents"][1].update(archive_ref=archive, custodian_safe_to_delete=clear)
            self.wjson("ledger.json", ledger)
            row = self.ok("count_and_signal.py", *args)["retired"][0]
            self.assertEqual((row["status"], row["owner_approval_required"]), (status, False))

    def test_demo_fleet_unchanged(self):
        """Same synthetic fleet as run_demo.sh: output must still equal examples/expected_signals.json."""
        sizes = {"docs-g1": 120, "intake-g1": 430, "research-g3": 415, "ops-g2": 850, "support-g5": 1050,
                 "planning-g2": 1230}
        for agent, n in sizes.items():
            rows = "".join(json.dumps({"n": i, "role": "user" if i % 2 else "agent", "text": "synthetic entry"},
                                      sort_keys=True) + "\n" for i in range(1, n + 1))
            self.write(f"logs/{agent}.jsonl", rows + ("\n" if agent == "docs-g1" else ""))
        boots = {"research-g3": (16000, 0), "ops-g2": (20800, 0), "docs-g1": (8000, 2000), "support-g5": (24000, 400),
                 "planning-g2": (26400, 0), "intake-g1": (12000, 0)}
        for agent, (ascii_chars, non_ascii) in boots.items():
            body = ("boot rule filler. " * (ascii_chars // 18 + 1))[: ascii_chars - 1] + "\n"
            self.write(f"boot/{agent}.boot.md", body + "あ" * non_ascii)
        r = run("count_and_signal.py", "--ledger", EX / "fleet_ledger.json", "--logs", self.tmp / "logs",
                "--boot", self.tmp / "boot", "--as-of", "2026-12-12")
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout, (EX / "expected_signals.json").read_bytes())

    def test_fail_closed(self):
        args = self.fleet(10)
        args[1] = self.tmp / "missing.json"
        self.err("count_and_signal.py", *args, error="ledger_unreadable")
        self.write("bad.json", "{not json")
        args[1] = self.tmp / "bad.json"
        self.err("count_and_signal.py", *args)
        self.wjson("nokeys.json", {"agents": [{"id": "x"}]})
        args[1] = self.tmp / "nokeys.json"
        self.err("count_and_signal.py", *args, error="unknown_state")

    def test_incomplete_fleet(self):
        # round-2 item D: empty fleet, unknown state, malformed lines and missing boot files never pass quietly
        args = self.fleet(10)
        self.wjson("ledger.json", {"agents": []})
        self.err("count_and_signal.py", *args, error="empty_fleet")
        args = self.fleet(10)
        self.wjson("ledger.json", {"agents": [{"id": "z-g1", "role": "z", "state": "paused"}]})
        self.err("count_and_signal.py", *args, error="unknown_state")
        args = self.fleet(400)
        with open(self.tmp / "logs/a-g1.jsonl", "a", encoding="utf-8") as fh:
            fh.write("not json\n")
        row_out = self.ok("count_and_signal.py", *args, code=1)
        row = row_out["active"][0]
        self.assertEqual((row["entries"], row["malformed_lines"], row["signal"]), (400, 1, "REREAD_400"))
        self.assertEqual(row_out["incomplete_input"], [{"id": "a-g1", "reason": "log_malformed_lines"}])
        args = self.fleet(10)
        os.remove(self.tmp / "boot/a-g1.md")
        out = self.ok("count_and_signal.py", *args, code=1)
        self.assertEqual(out["incomplete_input"], [{"id": "a-g1", "reason": "boot_file_missing"}])
        args = self.fleet(10)
        args[-1] = "2026-13-01"
        self.err("count_and_signal.py", *args)


# === verify_day1.py
class VerifyDay1(KitCase):
    def test_pass_and_fail(self):
        self.assertEqual(run("verify_day1.py", EX / "day1_contract.json", EX / "day1_pass.json").returncode, 0)
        r = run("verify_day1.py", EX / "day1_contract.json", EX / "day1_fail.json")
        self.assertEqual(r.returncode, 1)
        self.assertEqual((json.loads(r.stdout)["day1_gate"], json.loads(r.stdout)["role_transfer_authorized"]),
                         ("FAIL", False))

    def test_fail_closed(self):
        self.err("verify_day1.py", EX / "day1_contract.json", self.tmp / "missing.json", error="file_unreadable")
        self.write("bad.json", "[")
        self.err("verify_day1.py", EX / "day1_contract.json", self.tmp / "bad.json", error="bad_json")
        self.wjson("c.json", {"checks": [{"path": "x"}]})
        self.err("verify_day1.py", self.tmp / "c.json", EX / "day1_pass.json", error="bad_contract")

    def test_state_evidence_only(self):
        # round-2 item B: metadata-only checks, omitted operands and missing required kinds are malformed
        meta = {"role": "docs", "checks": [{"id": "f", "op": "equals", "path": "fictional", "value": True}]}
        self.wjson("meta.json", meta)
        self.err("verify_day1.py", self.tmp / "meta.json", EX / "day1_fail.json", error="bad_contract")
        self.wjson("noval.json", {"role": "docs", "checks": [{"id": "a", "op": "equals", "path": "state.x"}]})
        self.err("verify_day1.py", self.tmp / "noval.json", EX / "day1_pass.json", error="bad_contract")
        kinds = {"role": "docs", "required_kinds": ["routing", "budget"],
                 "checks": [{"id": "b", "kind": "budget", "op": "max", "path": "state.boot_estimate", "value": 6500}]}
        self.wjson("kinds.json", kinds)
        self.err("verify_day1.py", self.tmp / "kinds.json", EX / "day1_pass.json", error="bad_contract")
        r = run("verify_day1.py", EX / "day1_contract.json", EX / "day1_pass.json")
        doc = json.loads(r.stdout)
        self.assertEqual((doc["family"], doc["predecessor"], doc["successor"]),
                         ("docs", "docs-g1", "docs-g2"))

    def test_no_evidence_no_pass(self):
        # review finding 3: empty checks, a self_report check, booleans as numbers, non-object roots
        self.wjson("empty.json", {"role": "docs", "checks": []})
        self.err("verify_day1.py", self.tmp / "empty.json", EX / "day1_fail.json", error="bad_contract")
        self.wjson("self.json", {"role": "docs", "checks": [{"id": "a", "op": "present", "path": "self_report.done"}]})
        self.err("verify_day1.py", self.tmp / "self.json", EX / "day1_pass.json", error="bad_contract")
        self.wjson("null.json", None)
        self.err("verify_day1.py", EX / "day1_contract.json", self.tmp / "null.json", error="bad_submission")
        self.wjson("num.json", dict(IDENT, role="docs", checks=[
            {"id": "n", "op": "lte", "path": "state.boot_estimate", "value": 5},
            {"id": "z", "op": "equals", "path": "state.action_count.closed", "value": 0}]))
        self.wjson("sub.json", dict(IDENT, state={"boot_estimate": False, "action_count": {"closed": False}}))
        r = run("verify_day1.py", self.tmp / "num.json", self.tmp / "sub.json")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(json.loads(r.stdout)["failing"], ["n", "z"])


# === check_token_caps.py
class TokenCaps(KitCase):
    def caps(self, files, boot=None):
        doc = {"files": files}
        if boot:
            doc["boot_total"] = boot
        self.wjson("caps.json", doc)
        return ["--caps", self.tmp / "caps.json", "--root", self.tmp / "t"]

    def test_estimate_boundaries(self):
        for est, status, code in [(1000, "OK", 0), (1001, "SOFT", 0), (1300, "SOFT", 0), (1301, "HARD", 1)]:
            with self.subTest(estimate=est):
                self.write("t/rules.md", "y" * (4 * est))
                out = self.ok("check_token_caps.py", *self.caps({"rules.md": {"soft": 1000, "hard": 1300, "unit": "tokens"}}), code=code)
                self.assertEqual((out["files"][0]["estimate"], out["files"][0]["status"]), (est, status))

    def test_now_file_bytes(self):
        cap = {"now.md": {"soft": 1536, "hard": 2048, "unit": "bytes"}}
        for size, status, code in [(2048, "SOFT", 0), (2049, "HARD", 1)]:
            with self.subTest(bytes=size):
                self.write("t/now.md", "z" * size)
                out = self.ok("check_token_caps.py", *self.caps(cap), code=code)
                self.assertEqual(out["files"][0]["status"], status)

    def test_non_ascii_estimate(self):
        self.write("t/a.md", "あ" * 6 + "abcd")   # 6 / 2 + 4 / 4 = 4
        out = self.ok("check_token_caps.py", *self.caps({"a.md": {"soft": 10, "hard": 20, "unit": "tokens"}}))
        self.assertEqual(out["files"][0]["estimate"], 4)

    def test_boot_total(self):
        self.write("t/one.md", "a" * 4 * 2500)
        self.write("t/two.md", "a" * 4 * 2501)
        args = self.caps({"*.md": {"soft": 9000, "hard": 9000, "unit": "tokens"}},
                         boot={"soft": 5000, "hard": 6500, "files": ["one.md", "two.md"]})
        out = self.ok("check_token_caps.py", *args)
        self.assertEqual((out["boot_total"]["estimate"], out["boot_total"]["status"]), (5001, "SOFT"))

    def test_kit_examples(self):
        self.ok("check_token_caps.py", "--caps", EX / "token_caps.json", "--root", EX / "boot_tree")
        out = self.ok("check_token_caps.py", "--caps", EX / "role_playbook_caps.json", "--root", KIT)
        self.assertGreaterEqual(out["summary"]["files"], 7)

    def test_fail_closed(self):
        self.write("t/x.md", "x")
        self.err("check_token_caps.py", *self.caps({"gone.md": {"soft": 1, "hard": 2, "unit": "tokens"}}), error="file_missing")
        self.err("check_token_caps.py", *self.caps({"*.txt": {"soft": 1, "hard": 2, "unit": "tokens"}}),
                 error="pattern_matched_nothing")
        self.err("check_token_caps.py", *self.caps({"x.md": {"soft": "a", "hard": 2, "unit": "tokens"}}), error="bad_cap")
        self.err("check_token_caps.py", "--caps", self.tmp / "none.json", error="caps_unreadable")
        self.write("broken.json", "{")
        self.err("check_token_caps.py", "--caps", self.tmp / "broken.json", error="bad_json")

    def test_empty_or_bad_unit(self):
        # review finding 6: an empty cap map or an unknown unit never passes
        self.write("t/x.md", "x")
        self.err("check_token_caps.py", *self.caps({}), error="missing_key")
        self.err("check_token_caps.py", *self.caps({"x.md": {"soft": 1, "hard": 2, "unit": "byte"}}), error="bad_cap")

    def test_unreadable_file(self):
        p = self.write("t/locked.md", "x")
        os.chmod(p, 0)
        if os.access(p, os.R_OK):
            self.skipTest("running with privileges that ignore file modes")
        self.err("check_token_caps.py", *self.caps({"locked.md": {"soft": 1, "hard": 2, "unit": "tokens"}}), error="file_unreadable")


# === lint_skills.py
class LintSkills(KitCase):
    def skill(self, sid, desc=None, body_lines=5, name=None):
        desc = desc if desc is not None else "Use when testing the lint."
        body = "\n".join("line" for _ in range(body_lines))
        self.write(f"s/{sid}/SKILL.md", f"---\nname: {name or sid}\ndescription: \"{desc}\"\n---\n{body}\n")

    def lint(self, *extra, code=0):
        return self.ok("lint_skills.py", "--skills", self.tmp / "s", "--as-of", "2026-12-12", *extra, code=code)

    def checks(self, out):
        return {(f["skill"], f["check"], f["severity"]) for f in out["findings"]}

    def test_description_length(self):
        base = "Use when "
        for n, expect, code in [(200, None, 0), (201, "desc_over_soft", 0), (250, "desc_over_soft", 0),
                                (251, "desc_over_hard", 1)]:
            with self.subTest(chars=n):
                shutil.rmtree(self.tmp / "s", ignore_errors=True)
                self.skill("demo-skill", base + "x" * (n - len(base)))
                out = self.lint(code=code)
                self.assertEqual(out["skills"][0]["description_chars"], n)
                found = {c for _, c, _ in self.checks(out)}
                self.assertEqual(found, {expect} if expect else set())

    def test_skill_count(self):
        for n, expect, code in [(60, None, 0), (61, "count_over_soft", 0), (80, "count_over_soft", 0),
                                (81, "count_over_hard", 1)]:
            with self.subTest(count=n):
                shutil.rmtree(self.tmp / "s", ignore_errors=True)
                for i in range(n):
                    self.skill("skill-" + "abcdefghij"[i // 10] + "abcdefghij"[i % 10])
                out = self.lint(code=code)
                found = {c for s, c, _ in self.checks(out) if s == "*"}
                self.assertEqual(found, {expect} if expect else set())

    def test_body_lines(self):
        self.skill("short-one", body_lines=200)
        self.lint()
        self.skill("long-one", body_lines=201)
        self.assertIn(("long-one", "body_too_long", "hard"), self.checks(self.lint(code=1)))

    def test_stale_days(self):
        self.skill("fresh-one")
        self.skill("old-one")
        self.skill("unused-one")
        as_of = date(2026, 12, 12)
        self.wjson("usage.json", {"fresh-one": str(as_of - timedelta(days=90)),
                                  "old-one": str(as_of - timedelta(days=91)), "unused-one": None})
        out = self.lint("--usage", self.tmp / "usage.json")
        self.assertEqual(self.checks(out), {("old-one", "stale", "soft"), ("unused-one", "never_used", "soft")})

    def test_folded_description(self):
        # round-2 item F: an inline plain scalar continued on indented lines is measured in full (274 chars)
        first = "Use when " + "a" * 9
        rest = ["b" * 63, "c" * 63, "d" * 63, "e" * 63]   # 18 + 4 * (1 + 63) = 274
        text = "---\nname: long-desc\ndescription: " + first + "\n" + "".join("  " + r + "\n" for r in rest)
        self.write("s/long-desc/SKILL.md", text + "---\nbody\n")
        out = self.lint(code=1)
        self.assertEqual(out["skills"][0]["description_chars"], 274)
        self.assertIn(("long-desc", "desc_over_hard", "hard"), self.checks(out))

    def test_future_last_use(self):
        # review finding 10: a last-use date after --as-of never reads as fresh
        self.skill("a-skill")
        self.wjson("usage.json", {"a-skill": "2027-01-01"})
        self.err("lint_skills.py", "--skills", self.tmp / "s", "--usage", self.tmp / "usage.json",
                 "--as-of", "2026-12-12", error="future_evidence")

    def test_shape_rules(self):
        self.skill("good-one")
        self.skill("bad-name", name="other-name")
        self.skill("no-use-when", desc="Helps with things.")
        self.skill("Bad_Case")
        self.skill("step-12")
        self.write("s/no-front/SKILL.md", "# no front matter\n")
        (self.tmp / "s" / "empty-dir").mkdir()
        got = {(s, c) for s, c, _ in self.checks(self.lint(code=1))}
        for pair in [("bad-name", "name_mismatch"), ("no-use-when", "desc_not_use_when"), ("Bad_Case", "id_not_kebab"),
                     ("step-12", "id_numeric"), ("no-front", "front_matter_missing"), ("empty-dir", "skill_md_missing")]:
            self.assertIn(pair, got)
        self.assertNotIn("good-one", {s for s, _ in got})

    def test_repo_skills_pass(self):
        out = self.ok("lint_skills.py", "--skills", REPO / "skills", "--usage", EX / "skill_usage.json",
                      "--as-of", "2026-12-12")
        self.assertEqual(out["summary"]["hard"], 0)

    def test_fail_closed(self):
        self.err("lint_skills.py", "--skills", self.tmp / "nope", "--as-of", "2026-12-12", error="skills_dir_missing")
        self.skill("a-skill")
        self.err("lint_skills.py", "--skills", self.tmp / "s", "--as-of", "12/12/2026", error="bad_date")
        self.wjson("u.json", {"a-skill": "yesterday"})
        self.err("lint_skills.py", "--skills", self.tmp / "s", "--usage", self.tmp / "u.json", "--as-of", "2026-12-12",
                 error="bad_date")
        self.write("u2.json", "{")
        self.err("lint_skills.py", "--skills", self.tmp / "s", "--usage", self.tmp / "u2.json", "--as-of", "2026-12-12",
                 error="bad_json")
        self.err("lint_skills.py", "--skills", self.tmp / "s", error="bad_arguments")


# === check_schedule_inventory.py
class ScheduleInventory(KitCase):
    def job(self, **kw):
        base = {"id": "job-a", "owner": "monitor", "reader": "owner", "model_calls": 0, "schedule": "daily",
                "enabled": True, "runs": [{"date": "2026-12-12", "ok": True}]}
        base.update(kw)
        return base

    def inv(self, jobs, code=0):
        self.wjson("jobs.json", jobs)
        return self.ok("check_schedule_inventory.py", "--jobs", self.tmp / "jobs.json", "--as-of", "2026-12-12", code=code)

    def found(self, out):
        return {(f["job"], f["check"], f["severity"]) for f in out["findings"]}

    def test_clean(self):
        self.assertEqual(self.inv([self.job()])["verdict"], "PASS")

    def test_failure_streak(self):
        def runs(n_fail):
            return [{"date": str(date(2026, 12, 12) - timedelta(days=i)), "ok": i >= n_fail} for i in range(6)]
        out = self.inv([self.job(runs=runs(3))])
        self.assertEqual(self.found(out), {("job-a", "failing", "soft")})
        out = self.inv([self.job(runs=runs(4))], code=1)
        self.assertEqual(self.found(out), {("job-a", "failing", "hard")})

    def test_flags(self):
        jobs = [self.job(id="llm", model_calls=1), self.job(id="why", model_calls=1, model_reason="judgement"),
                self.job(id="nobody", owner="", reader=" "),
                self.job(id="old", runs=[{"date": "2026-12-10", "ok": True}]),
                self.job(id="ok-lag", runs=[{"date": "2026-12-11", "ok": True}]),
                self.job(id="never", runs=[]), self.job(id="off", enabled=False, runs=[])]
        got = self.found(self.inv(jobs, code=1))
        self.assertEqual(got, {("llm", "model_calls", "hard"), ("why", "model_calls", "soft"),
                               ("nobody", "orphaned", "hard"), ("old", "stale", "hard"), ("never", "stale", "hard")})

    def test_duplicate(self):
        jobs = [self.job(id="one", agent="ops-g1", action="count"), self.job(id="two", agent="ops-g2", action="count"),
                self.job(id="three", agent="ops-g3", action="count", enabled=False)]
        got = self.found(self.inv(jobs, code=1))
        self.assertEqual(got, {("one", "duplicate", "hard"), ("two", "duplicate", "hard")})

    def test_future_evidence(self):
        # review finding 10: a run dated after --as-of never passes silently
        self.wjson("jobs.json", [self.job(runs=[{"date": "2026-12-20", "ok": True}])])
        self.err("check_schedule_inventory.py", "--jobs", self.tmp / "jobs.json", "--as-of", "2026-12-12",
                 error="future_evidence")
        self.wjson("jobs.json", [self.job(reader=1)])
        self.err("check_schedule_inventory.py", "--jobs", self.tmp / "jobs.json", "--as-of", "2026-12-12",
                 error="bad_value")
        got = self.found(self.inv([self.job(model_calls=1, model_reason="  ")], code=1))
        self.assertEqual(got, {("job-a", "model_calls", "hard")})

    def test_kit_example(self):
        out = self.ok("check_schedule_inventory.py", "--jobs", EX / "jobs.json", "--as-of", "2026-12-12", code=1)
        self.assertEqual(out["summary"]["hard"], 6)

    def test_fail_closed(self):
        args = ["--jobs", self.tmp / "jobs.json", "--as-of", "2026-12-12"]
        self.err("check_schedule_inventory.py", *args, error="jobs_unreadable")
        self.write("jobs.json", "[{")
        self.err("check_schedule_inventory.py", *args, error="bad_json")
        self.wjson("jobs.json", [{"id": "x"}])
        self.err("check_schedule_inventory.py", *args, error="missing_key")
        self.wjson("jobs.json", [self.job(runs=[{"date": "2026-02-30", "ok": True}])])
        self.err("check_schedule_inventory.py", *args, error="bad_date")
        self.wjson("jobs.json", [self.job(schedule="sometimes")])
        self.err("check_schedule_inventory.py", *args, error="bad_schedule")


# === plan_nudges.py
class PlanNudges(KitCase):
    def plan(self, counts, sent="", states=None, previous=None, code=0):
        self.wjson("signals.json", {"counts": counts})
        self.write("sent.tsv", sent)
        states = states or {a: {"state": "active", "card": f"cards/{a}.md"} for a in counts}
        self.write("cards/shared.md", "shared card\n")
        for info in states.values():
            if info.get("card"):
                self.write(info["card"], "role card\n")
        self.wjson("states.json", {"shared_card": "cards/shared.md", "agents": states})
        args = ["--signals", self.tmp / "signals.json", "--sent-log", self.tmp / "sent.tsv",
                "--states", self.tmp / "states.json", "--as-of", "2026-12-12"]
        if previous is not None:
            self.wjson("prev.json", {"counts": previous})
            args += ["--previous", self.tmp / "prev.json"]
        return self.ok("plan_nudges.py", *args, code=code)

    def due(self, n, sent="", held=False):
        states = {"a-g1": {"state": "active", "card": "cards/a.md", "held": held}}
        new = self.plan({"a-g1": n}, sent, states=states)["new"]
        return (new[0]["threshold"], new[0]["kind"]) if new else None

    def test_cards_and_history(self):
        # round-2 item E: card files must exist, unknown thresholds and duplicate ids are malformed,
        # and the snapshot's last_signal_threshold counts as delivered history
        base = ["--sent-log", self.tmp / "sent.tsv", "--states", self.tmp / "states.json", "--as-of", "2026-12-12"]
        self.write("sent.tsv", "")
        self.wjson("states.json", {"shared_card": "cards/none.md", "agents": {"a-g1": {"state": "active",
                                                                                      "card": "cards/gone.md"}}})
        self.wjson("sig.json", {"counts": {"a-g1": 450}})
        self.err("plan_nudges.py", "--signals", self.tmp / "sig.json", *base, error="card_missing")
        self.write("sent.tsv", "a-g1\t999\t2026-12-01\n")
        self.err("plan_nudges.py", "--signals", self.tmp / "sig.json", *base, error="tsv_bad_threshold")
        self.write("sent.tsv", "")
        self.wjson("dup.json", {"active": [{"id": "a-g1", "entries": 450}, {"id": "a-g1", "entries": 460}]})
        self.err("plan_nudges.py", "--signals", self.tmp / "dup.json", *base, error="duplicate_id")
        self.write("dupkey.json", '{"counts": {"a-g1": 450, "a-g1": 900}}')
        self.err("plan_nudges.py", "--signals", self.tmp / "dupkey.json", *base, error="duplicate_id")
        self.wjson("snap.json", {"active": [{"id": "a-g1", "entries": 450, "last_signal_threshold": 400}]})
        out = self.ok("plan_nudges.py", "--signals", self.tmp / "snap.json", *base)
        self.assertEqual((out["new"], out["skipped"][0]["reason"]), ([], "already_sent"))
        out = self.ok("plan_nudges.py", "--signals", EX / "expected_signals.json", "--sent-log", self.tmp / "sent.tsv",
                      "--states", EX / "agent_states.json", "--as-of", "2026-12-12")
        self.assertEqual({(n["agent"], n["card"], n["card_fallback"]) for n in out["new"]},
                         {("intake-g1", "cards/intake-card.md", False), ("ops-g2", "cards/shared-card.md", True),
                          ("planning-g2", "cards/shared-card.md", True)})

    def test_no_invented_hold(self):
        # review finding 8: first sighting at 1,500 is a first proposal; a sent row is delivery, not a hold
        self.assertEqual(self.due(1500), (1500, "PROPOSE_HANDOVER"))
        out = self.plan({"a-g1": 1500}, "a-g1\t1200\t2026-12-01\n")
        self.assertEqual(out["new"], [])
        self.assertEqual(out["skipped"][0]["reason"], "awaiting_owner_answer")

    def test_threshold_boundaries(self):
        self.assertIsNone(self.due(399))
        self.assertEqual(self.due(400), (400, "REREAD"))
        self.assertEqual(self.due(1199), (1000, "EARLY_NOTICE"))
        self.assertEqual(self.due(1200), (1200, "PROPOSE_HANDOVER"))

    def test_hold_reask_at_300(self):
        sent = "a-g1\t1200\t2026-12-01\n"
        self.assertIsNone(self.due(1499, sent, held=True))
        self.assertEqual(self.due(1500, sent, held=True), (1500, "REASK_HANDOVER"))
        self.assertIsNone(self.due(1799, sent + "a-g1\t1500\t2026-12-05\n", held=True))
        self.assertEqual(self.due(1800, sent + "a-g1\t1500\t2026-12-05\n", held=True), (1800, "REASK_HANDOVER"))

    def test_dedup_and_duplicates(self):
        sent = "agent\tthreshold\tdate\na-g1\t400\t2026-12-01\na-g1\t400\t2026-12-01\n"
        out = self.plan({"a-g1": 450, "b-g1": 450}, sent)
        self.assertEqual([n["agent"] for n in out["new"]], ["b-g1"])
        self.assertEqual(out["sent_log_append"], ["b-g1\t400\t2026-12-12"])
        self.assertFalse(out["wake_model"])

    def test_skip_states_and_card(self):
        states = {"r-g1": {"state": "retired"}, "h-g1": {"state": "handover_in_progress"},
                  "new-g1": {"state": "active"}}
        out = self.plan({"r-g1": 900, "h-g1": 1300, "new-g1": 400, "ghost-g1": 800}, states=states)
        self.assertEqual([n["agent"] for n in out["new"]], ["new-g1"])
        self.assertEqual((out["new"][0]["card"], out["new"][0]["card_fallback"]), ("cards/shared.md", True))
        reasons = {s["agent"]: s["reason"] for s in out["skipped"]}
        self.assertEqual(reasons, {"r-g1": "state_retired", "h-g1": "state_handover_in_progress",
                                   "ghost-g1": "state_unknown"})

    def test_count_drift_anomaly(self):
        out = self.plan({"a-g1": 500}, previous={"a-g1": 900}, code=1)
        self.assertEqual(out["anomalies"][0]["check"], "count_decreased")
        self.assertEqual(out["new"], [])
        self.assertTrue(out["wake_model"])

    def test_kit_example(self):
        out = self.ok("plan_nudges.py", "--signals", EX / "expected_signals.json", "--sent-log", EX / "sent_log.tsv",
                      "--states", EX / "agent_states.json", "--as-of", "2026-12-12")
        self.assertEqual([(n["agent"], n["threshold"]) for n in out["new"]],
                         [("intake-g1", 400), ("ops-g2", 800), ("planning-g2", 1200)])

    def test_tsv_without_newline(self):
        self.wjson("signals.json", {"counts": {"a-g1": 450}})
        self.wjson("states.json", {"agents": {"a-g1": {"state": "active"}}})
        self.write("sent.tsv", "a-g1\t400\t2026-12-01")
        doc = self.err("plan_nudges.py", "--signals", self.tmp / "signals.json", "--sent-log", self.tmp / "sent.tsv",
                       "--states", self.tmp / "states.json", "--as-of", "2026-12-12")
        self.assertEqual(doc["error"], "tsv_missing_" + "trailing_newline")

    def test_fail_closed(self):
        self.wjson("signals.json", {"counts": {"a-g1": 450}})
        self.wjson("states.json", {"agents": {}})
        self.write("sent.tsv", "")
        base = {"--signals": self.tmp / "signals.json", "--sent-log": self.tmp / "sent.tsv",
                "--states": self.tmp / "states.json", "--as-of": "2026-12-12"}

        def call(error, **over):
            args = dict(base, **over)
            self.err("plan_nudges.py", *[x for kv in args.items() for x in kv], error=error)
        call("sent_log_unreadable", **{"--sent-log": self.tmp / "missing.tsv"})
        call("signals_unreadable", **{"--signals": self.tmp / "missing.json"})
        self.write("bad.json", "{")
        call("bad_json", **{"--states": self.tmp / "bad.json"})
        self.wjson("nokey.json", {"rows": []})
        call("missing_key", **{"--signals": self.tmp / "nokey.json"})
        call("bad_date", **{"--as-of": "2026-12-32"})
        self.write("bad.tsv", "a-g1\tfour hundred\t2026-12-01\n")
        call("tsv_bad_row", **{"--sent-log": self.tmp / "bad.tsv"})
        self.write("bad2.tsv", "a-g1\t400\t2026/12/01\n")
        call("bad_date", **{"--sent-log": self.tmp / "bad2.tsv"})


# === check_handover_gate.py
class HandoverGate(KitCase):
    def gate(self, stage, doc, code=0, root=None):
        self.wjson("gate.json", doc)
        out = self.ok("check_handover_gate.py", "--stage", stage, "--input", self.tmp / "gate.json",
                      "--root", root or EX, code=code)
        self.assertIs(out["owner_approval_required"], True)
        self.assertIs(out["auto_delete"], False)
        return out

    def base(self):
        doc = json.loads((EX / "handover_gate_pass.json").read_text(encoding="utf-8"))
        doc["archive"]["archive_checksum"] = digest_value()   # substitute the @SHA256@ placeholder in memory
        return doc

    def test_examples(self):
        self.gate("handover", self.base())
        r = run("check_handover_gate.py", "--stage", "delete", "--input", EX / "handover_gate_pass.json")
        self.assertEqual(r.returncode, 0, r.stdout)
        # the checked-in fixture still holds the placeholder: run directly, it must FAIL and say why
        r = run("check_handover_gate.py", "--stage", "handover", "--input", EX / "handover_gate_pass.json")
        self.assertEqual(r.returncode, 1, r.stdout)
        doc = json.loads(r.stdout)
        self.assertEqual(doc["failing"], ["archive_verified"])
        self.assertIn("placeholder", [c for c in doc["checks"] if c["id"] == "archive_verified"][0]["detail"])
        r = run("check_handover_gate.py", "--stage", "handover", "--input", EX / "handover_gate_fail.json")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(json.loads(r.stdout)["failing"],
                         ["pred_routines_off", "succ_routines_exact", "webhooks_repointed", "archive_verified"])
        r = run("check_handover_gate.py", "--stage", "delete", "--input", EX / "handover_gate_fail.json")
        self.assertEqual(json.loads(r.stdout)["failing"], ["enabled_routines", "offsite_backup", "cooldown_72h"])

    def test_routine_rules(self):
        doc = self.base()
        doc["routines"].append({"id": "extra-poll", "agent": "docs-g2", "enabled": True})
        self.assertEqual(self.gate("handover", doc, code=1)["failing"], ["succ_routines_exact"])
        doc = self.base()
        doc["routines"][0]["enabled"] = True
        self.assertEqual(self.gate("handover", doc, code=1)["failing"], ["pred_routines_off"])

    def test_webhook_and_archive(self):
        doc = self.base()
        doc["webhooks"][1]["target"] = "docs-g1"
        doc["archive"]["redaction_passed"] = False
        self.assertEqual(self.gate("handover", doc, code=1)["failing"], ["webhooks_repointed", "archive_verified"])

    def test_boot_cap_boundary(self):
        doc = self.base()
        self.write("now.md", "n" * 2048)
        doc["required_boot_files"] = ["now"]
        doc["boot_files"] = {"now.md": {"kind": "now", "soft": 1536, "hard": 2048, "unit": "bytes"}}
        self.gate("handover", doc, root=self.tmp)
        self.write("now.md", "n" * 2049)
        self.assertEqual(self.gate("handover", doc, code=1, root=self.tmp)["failing"], ["boot_within_caps"])

    def test_cooldown_boundary(self):
        doc = self.base()
        doc["as_of"] = "2026-12-12T09:00:00Z"
        doc["retired_at"] = "2026-12-09T10:00:00Z"   # 71 h
        self.assertEqual(self.gate("delete", doc, code=1)["failing"], ["cooldown_72h"])
        doc["retired_at"] = "2026-12-09T09:00:00Z"   # 72 h
        self.assertEqual(self.gate("delete", doc)["verdict"], "PASS")

    def test_delete_items(self):
        for item in ("handover_doc", "memory_captured", "open_items_moved", "offsite_backup"):
            doc = self.base()
            doc["delete_gate"][item] = False
            self.assertEqual(self.gate("delete", doc, code=1)["failing"], [item])
        doc = self.base()
        doc["delete_gate"]["host_processes"] = 2
        self.assertEqual(self.gate("delete", doc, code=1)["failing"], ["host_processes"])

    def test_strict_evidence(self):
        # review findings 4 to 6: strict booleans, unique ids, blank checksum, boot inventory, unit, total, receipt
        def bad(mutate, stage="handover", error="bad_value"):
            doc = self.base()
            mutate(doc)
            self.wjson("g.json", doc)
            self.err("check_handover_gate.py", "--stage", stage, "--input", self.tmp / "g.json", "--root", EX,
                     error=error)
        bad(lambda d: d["routines"][0].update(enabled=1))
        bad(lambda d: d["expected_successor_routines"].append("docs-weekly-index"))
        bad(lambda d: d["boot_files"]["boot_tree/now.md"].update(unit="byte"), error="bad_cap")
        bad(lambda d: d["delete_gate"].update(offsite_backup="false"), stage="delete")
        bad(lambda d: d.pop("predecessor"), stage="delete", error="missing_key")
        for mutate, failing in [(lambda d: d["archive"].update(archive_checksum="   "), ["archive_verified"]),
                                (lambda d: d.update(boot_files={}),
                                 ["boot_within_caps", "boot_inventory_complete", "boot_total_within_cap"]),
                                (lambda d: d.update(boot_total={"soft": 10, "hard": 20, "unit": "tokens"}), ["boot_total_within_cap"]),
                                (lambda d: d["day1_receipt"].update(successor="research-g4"), ["day1_receipt_bound"])]:
            doc = self.base()
            mutate(doc)
            self.assertEqual(self.gate("handover", doc, code=1)["failing"], failing)

    def test_receipt_and_inventory(self):
        # round-2 item C: receipt bound to predecessor too, placeholder checksums, required boot kinds, capped total
        for mutate, failing in [(lambda d: d["day1_receipt"].update(predecessor="docs-g0"), ["day1_receipt_bound"]),
                                (lambda d: d["archive"].update(archive_checksum="pending"), ["archive_verified"]),
                                (lambda d: d["archive"].update(archive_checksum="checksum-not-" + "generated"),
                                 ["archive_verified"]),
                                (lambda d: d["archive"].update(archive_checksum=digest_value().upper()),
                                 ["archive_verified"]),
                                (lambda d: d["boot_files"].pop("boot_tree/role-rules.md"),
                                 ["boot_inventory_complete"])]:
            doc = self.base()
            mutate(doc)
            self.assertEqual(self.gate("handover", doc, code=1)["failing"], failing)
        for total in ({"soft": 5000, "hard": 7000}, {"soft": 6000, "hard": 5000}):
            doc = self.base()
            doc["boot_total"] = total
            self.wjson("g.json", doc)
            out = self.err("check_handover_gate.py", "--stage", "handover", "--input", self.tmp / "g.json",
                           "--root", EX, error="bad_cap")
            self.assertEqual((out["owner_approval_required"], out["auto_delete"]), (True, False))

    def test_fail_closed(self):
        def bad(doc, stage, error):
            self.wjson("g.json", doc)
            out = self.err("check_handover_gate.py", "--stage", stage, "--input", self.tmp / "g.json",
                           "--root", EX, error=error)
            self.assertIs(out["auto_delete"], False)
        doc = self.base()
        del doc["delete_gate"]["offsite_backup"]
        bad(doc, "delete", "missing_key")
        doc = self.base()
        doc["retired_at"] = "yesterday"
        bad(doc, "delete", "bad_date")
        doc = self.base()
        doc["boot_files"] = {"gone.md": {"soft": 1, "hard": 2, "unit": "tokens"}}
        bad(doc, "handover", "file_unreadable")
        doc = self.base()
        del doc["webhooks"]
        bad(doc, "handover", "missing_key")
        self.write("g.json", "{")
        self.err("check_handover_gate.py", "--stage", "delete", "--input", self.tmp / "g.json", error="bad_json")
        self.err("check_handover_gate.py", "--stage", "delete", "--input", self.tmp / "nope.json",
                 error="input_unreadable")
        self.err("check_handover_gate.py", "--stage", "maybe", "--input", self.tmp / "g.json", error="bad_arguments")


# === scripts/check-redaction.sh
class ScannerMasking(KitCase):
    def scan(self, *extra):
        before = tree_digest(self.tmp)
        r = subprocess.run(["bash", str(SCANNER), str(self.tmp / "r"), *map(str, extra)], capture_output=True,
                           timeout=120)
        self.assertEqual(before, tree_digest(self.tmp))
        # both streams are returned, so every "value not echoed" assertion covers stdout AND stderr
        return r.returncode, r.stdout.decode("utf-8", "replace") + "\n[stderr]\n" + r.stderr.decode("utf-8", "replace")

    def test_banlist_line_masked(self):
        # round-2 item A-one: a banlisted line is sensitive for every label, not only for [banlist]
        word = "Quill" + "beck"
        contact = "desk" + "@" + "example" + ".org"
        self.write("r/a.md", "ask " + contact + " about " + word + "\n")
        self.write("ban.txt", word + "\n")
        code, out = self.scan("--banlist", self.tmp / "ban.txt")
        self.assertEqual(code, 1, out)
        self.assertIn("a.md:1: [email]\n", out)
        self.assertNotIn(contact, out)
        self.assertNotIn(word, out)

    def test_read_error_fails(self):
        # round-2 item A-two: a file that cannot be read makes the scan incomplete (exit 2), never CLEAN
        self.write("r/ok.md", "fine\n")
        p = self.write("r/locked.md", "text\n")
        os.chmod(p, 0)
        if os.access(p, os.R_OK):
            self.skipTest("running with privileges that ignore file modes")
        code, out = self.scan()
        self.assertEqual(code, 2, out)
        self.assertNotIn("\nCLEAN", out)

    def test_bad_argument_hidden(self):
        # round-2 item A-three: an unexpected argument is never echoed
        self.write("r/a.md", "fine\n")
        value = "gh" + "p_" + "Rt8" * 9
        code, out = self.scan(value)
        self.assertEqual(code, 2, out)
        self.assertNotIn(value, out)
        self.assertIn("usage:", out)

    def test_markdown_symlinks(self):
        # round-2 item A-four: a Markdown symlink is link-checked; a dangling one is reported; targets never printed
        self.write("r/real.txt", "see [page](missing-page.md)\n")
        os.symlink("real.txt", self.tmp / "r" / "link.md")
        os.symlink("nowhere.md", self.tmp / "r" / "dangle.md")
        code, out = self.scan()
        self.assertEqual(code, 1, out)
        self.assertIn("link.md:1: [broken-link]\n", out)
        self.assertIn("dangle.md:0: [broken-link]\n", out)
        self.assertNotIn("missing-page", out)

    def test_clean_tree(self):
        self.write("r/a.md", "# fine\nnothing to see\n")
        code, out = self.scan()
        self.assertEqual(code, 0, out)
        self.assertIn("CLEAN", out)

    def test_empty_tree_not_clean(self):
        (self.tmp / "r").mkdir()
        code, out = self.scan()
        self.assertEqual(code, 2, out)
        self.assertNotIn("\nCLEAN", out)

    def test_mixed_line_masked(self):
        # review finding 1: a non-secret label on a secret line, and a broken link on it, must not echo the line
        fake_key = "s" + "k-" + "Wy5" * 8
        contact = "ops" + "@" + "example" + ".net"
        self.write("r/conf.md", "mail " + contact + " key " + fake_key + " [x](gone-" + fake_key[:6] + ".md)\n")
        code, out = self.scan()
        self.assertEqual(code, 1, out)
        self.assertNotIn(fake_key, out)
        self.assertNotIn(contact, out)
        for label in ("secret-token", "email", "broken-link"):
            self.assertIn("conf.md:1: [" + label + "]\n", out)

    def test_banlist_paths(self):
        # review findings 1 and 2: banlist hits never echo the line; a requested missing banlist fails closed
        word = "Quill" + "beck"
        self.write("r/a.md", "meeting with " + word + " today\n")
        self.write("ban.txt", word.lower() + "\n")
        code, out = self.scan("--banlist", self.tmp / "ban.txt")
        self.assertEqual(code, 1, out)
        self.assertIn("a.md:1: [banlist]\n", out)
        self.assertNotIn(word, out)
        code, out = self.scan("--banlist", self.tmp / "missing.txt")
        self.assertEqual(code, 2, out)
        self.assertNotIn("CLEAN", out)

    def test_secret_values_masked(self):
        fake_key = "s" + "k-" + "Zq7" * 8                     # built at runtime: never a literal in this file
        fake_pw = "Mv" + "4x" * 6
        contact = "someone" + "@" + "example" + ".org"
        self.write("r/notes.md", "intro\nkey " + fake_key + "\n" + "pass" + "word = " + fake_pw + "\n"
                   + "write to " + contact + "\n")
        code, out = self.scan()
        self.assertNotEqual(code, 0, out)
        self.assertNotIn(fake_key, out)
        self.assertNotIn(fake_pw, out)
        self.assertIn("notes.md:2: [secret-token]\n", out)
        self.assertIn("notes.md:3: [secret-assign]\n", out)
        self.assertIn("notes.md:4: [email]\n", out)   # every label prints location and label only
        self.assertNotIn(contact, out)
        self.assertIn("NOT CLEAN", out)


# === round-3 regressions (one per review item)
class RoundThree(KitCase):
    def test_scanner_no_text(self):
        # item D: a connection string matches only the email rule; its password must never be printed
        pw = "Lk" + "9q" * 5
        self.write("r/db.md", "url pg://app:" + pw + "@" + "db.example" + ".org/main\n")
        r = subprocess.run(["bash", str(SCANNER), str(self.tmp / "r")], capture_output=True, timeout=120)
        out = r.stdout.decode() + r.stderr.decode()
        self.assertEqual(r.returncode, 1, out)
        self.assertIn("db.md:1: [email]\n", out)
        self.assertNotIn(pw, out)
        self.assertNotIn("example", out)

    def test_schedule_spellings(self):
        # item E: equivalent spellings are one interval, so the duplicate is found; unknown spelling is exit 2
        base = {"owner": "monitor", "reader": "owner", "model_calls": 0, "enabled": True, "action": "count",
                "runs": [{"date": "2026-12-12", "ok": True}]}
        jobs = [dict(base, id="a", agent="ops-g1", schedule="daily"),
                dict(base, id="b", agent="ops-g2", schedule="every 1d"),
                dict(base, id="c", agent="ops-g3", schedule="every 24h"),
                dict(base, id="d", agent="ops-g4", schedule="0 6 * * *")]
        self.wjson("jobs.json", jobs)
        out = self.ok("check_schedule_inventory.py", "--jobs", self.tmp / "jobs.json", "--as-of", "2026-12-12", code=1)
        self.assertEqual({f["job"] for f in out["findings"] if f["check"] == "duplicate"}, {"a", "b", "c", "d"})
        self.wjson("jobs.json", [dict(base, id="x", agent="ops-g1", schedule="every 2w")])
        self.err("check_schedule_inventory.py", "--jobs", self.tmp / "jobs.json", "--as-of", "2026-12-12",
                 error="bad_schedule")

    def test_day1_identity_bound(self):
        # items 4 and 3: identity must match in both files; only ALLOWED_EVIDENCE paths may be graded
        sub = json.loads((EX / "day1_pass.json").read_text(encoding="utf-8"))
        sub["successor"] = "docs-g9"
        self.wjson("sub.json", sub)
        self.err("verify_day1.py", EX / "day1_contract.json", self.tmp / "sub.json", error="identity_mismatch")
        contract = dict(IDENT, role="docs", checks=[{"id": "t", "op": "present", "path": "exported_at"}])
        self.wjson("c.json", contract)
        self.err("verify_day1.py", self.tmp / "c.json", EX / "day1_fail.json", error="bad_contract")

    def test_units_required(self):
        # item 6: a cap without an explicit unit never defaults (caps checker and gate)
        self.write("t/now.md", "z" * 2824)
        self.wjson("caps.json", {"files": {"now.md": {"soft": 1536, "hard": 2048}}})
        self.err("check_token_caps.py", "--caps", self.tmp / "caps.json", "--root", self.tmp / "t", error="bad_cap")
        doc = json.loads((EX / "handover_gate_pass.json").read_text(encoding="utf-8"))
        doc["archive"]["archive_checksum"] = digest_value()
        del doc["boot_files"]["boot_tree/now.md"]["unit"]
        self.wjson("g.json", doc)
        self.err("check_handover_gate.py", "--stage", "handover", "--input", self.tmp / "g.json", "--root", EX,
                 error="bad_cap")
        doc["boot_files"]["boot_tree/now.md"]["unit"] = "bytes"
        doc["boot_total"] = {"soft": 6000, "hard": 6500}   # soft above the 5,000 example: may only be lowered
        self.wjson("g.json", doc)
        self.err("check_handover_gate.py", "--stage", "handover", "--input", self.tmp / "g.json", "--root", EX,
                 error="bad_cap")

    def test_ledger_duplicate_id(self):
        # extra: one id on an active and a retired row is malformed
        self.write("logs/a-g1.jsonl", '{"n": 1}\n')
        self.write("boot/a-g1.md", "x")
        self.wjson("ledger.json", {"agents": [
            {"id": "a-g1", "role": "a", "state": "active", "log": "a-g1.jsonl", "boot_file": "a-g1.md"},
            {"id": "a-g1", "role": "a", "state": "retired", "retired_at": "2026-12-01T00:00:00Z",
             "archive_ref": "archive/a", "custodian_safe_to_delete": True}]})
        self.err("count_and_signal.py", "--ledger", self.tmp / "ledger.json", "--logs", self.tmp / "logs",
                 "--boot", self.tmp / "boot", "--as-of", "2026-12-12", error="duplicate_id")

    def test_planner_evidence(self):
        # extra: future delivery, delivery above the count, and a snapshot with incomplete_input are exit 2
        self.write("cards/shared.md", "shared\n")
        self.wjson("states.json", {"shared_card": "cards/shared.md", "agents": {"a-g1": {"state": "active"}}})
        self.wjson("sig.json", {"counts": {"a-g1": 1230}})
        args = ["--states", self.tmp / "states.json", "--sent-log", self.tmp / "sent.tsv", "--as-of", "2026-12-12"]
        for row, error in (("a-g1\t1200\t2026-12-13\n", "inconsistent_evidence"),
                           ("a-g1\t1500\t2026-12-10\n", "threshold_above_count")):
            self.write("sent.tsv", row)
            self.err("plan_nudges.py", "--signals", self.tmp / "sig.json", *args, error=error)
        self.write("sent.tsv", "")
        self.wjson("snap.json", {"active": [{"id": "a-g1", "entries": 1230}], "incomplete_input": [{"id": "a-g1"}]})
        self.err("plan_nudges.py", "--signals", self.tmp / "snap.json", *args, error="incomplete_snapshot")


# === polish-1 regressions (one per item)
class PolishOne(KitCase):
    def gate_doc(self):
        doc = json.loads((EX / "handover_gate_pass.json").read_text(encoding="utf-8"))
        doc["archive"]["archive_checksum"] = digest_value()
        return doc

    def gate_err(self, doc, error):
        self.wjson("g.json", doc)
        out = self.err("check_handover_gate.py", "--stage", "handover", "--input", self.tmp / "g.json",
                       "--root", EX, error=error)
        self.assertEqual((out["owner_approval_required"], out["auto_delete"]), (True, False))

    def test_item1_padded_ids(self):
        # item 1: a trailing space on an enabled predecessor routine's agent is exit 2, never a silent PASS
        doc = self.gate_doc()
        doc["routines"][0].update(enabled=True, agent="docs-g1 ")
        self.gate_err(doc, "id_whitespace")
        for mutate in (lambda d: d.update(successor=" docs-g2"), lambda d: d["webhooks"][0].update(target="docs-g2 "),
                       lambda d: d["expected_successor_routines"].append("docs-extra\t")):
            doc = self.gate_doc()
            mutate(doc)
            self.gate_err(doc, "id_whitespace")
        # counter, planner, Day-1, schedule inventory, skill lint
        self.write("logs/a-g1.jsonl", '{"n": 1}\n')
        self.write("boot/a-g1.md", "x")
        self.wjson("ledger.json", {"agents": [{"id": "a-g1 ", "role": "a", "state": "active", "log": "a-g1.jsonl",
                                               "boot_file": "a-g1.md"}]})
        self.err("count_and_signal.py", "--ledger", self.tmp / "ledger.json", "--logs", self.tmp / "logs",
                 "--boot", self.tmp / "boot", "--as-of", "2026-12-12", error="id_whitespace")
        self.write("cards/shared.md", "shared\n")
        self.wjson("states.json", {"shared_card": "cards/shared.md", "agents": {"a-g1": {"state": "active"}}})
        self.wjson("sig.json", {"counts": {"a-g1": 450}})
        self.write("sent.tsv", "a-g1 \t400\t2026-12-01\n")
        self.err("plan_nudges.py", "--signals", self.tmp / "sig.json", "--sent-log", self.tmp / "sent.tsv",
                 "--states", self.tmp / "states.json", "--as-of", "2026-12-12", error="id_whitespace")
        sub = json.loads((EX / "day1_pass.json").read_text(encoding="utf-8"))
        contract = json.loads((EX / "day1_contract.json").read_text(encoding="utf-8"))
        sub["successor"] = contract["successor"] = "docs-g2 "
        self.wjson("c.json", contract)
        self.wjson("s.json", sub)
        self.err("verify_day1.py", self.tmp / "c.json", self.tmp / "s.json", error="id_whitespace")
        self.wjson("jobs.json", [{"id": "job-a", "agent": " ops-g1", "owner": "monitor", "reader": "owner",
                                  "model_calls": 0, "schedule": "daily", "enabled": True,
                                  "runs": [{"date": "2026-12-12", "ok": True}]}])
        self.err("check_schedule_inventory.py", "--jobs", self.tmp / "jobs.json", "--as-of", "2026-12-12",
                 error="id_whitespace")
        self.write("s/a-skill/SKILL.md", '---\nname: "a-skill "\ndescription: "Use when testing."\n---\nbody\n')
        self.err("lint_skills.py", "--skills", self.tmp / "s", "--as-of", "2026-12-12", error="id_whitespace")

    def test_item2_now_unit_bytes(self):
        # item 2: the 2,824-byte now file can no longer pass by declaring "tokens"
        self.write("t/now.md", "z" * 2824)
        self.wjson("caps.json", {"files": {"now.md": {"soft": 1536, "hard": 2048, "unit": "tokens"}}})
        self.err("check_token_caps.py", "--caps", self.tmp / "caps.json", "--root", self.tmp / "t",
                 error="now_unit_must_be_bytes")
        self.wjson("caps.json", {"files": {"memo.md": {"kind": "handover_memo", "soft": 1, "hard": 2, "unit": "tokens"}}})
        self.err("check_token_caps.py", "--caps", self.tmp / "caps.json", "--root", self.tmp / "t",
                 error="now_unit_must_be_bytes")
        doc = self.gate_doc()
        doc["boot_files"]["boot_tree/now.md"]["unit"] = "tokens"
        self.gate_err(doc, "now_unit_must_be_bytes")

    def test_item3_above_count(self):
        # item 3: a ledger last_signal_threshold of 1,500 with 1,230 entries is exit 2, not "already_sent"
        self.write("cards/shared.md", "shared\n")
        self.wjson("states.json", {"shared_card": "cards/shared.md", "agents": {"a-g1": {"state": "active"}}})
        self.write("sent.tsv", "")
        self.wjson("snap.json", {"active": [{"id": "a-g1", "entries": 1230, "last_signal_threshold": 1500}]})
        self.err("plan_nudges.py", "--signals", self.tmp / "snap.json", "--sent-log", self.tmp / "sent.tsv",
                 "--states", self.tmp / "states.json", "--as-of", "2026-12-12", error="threshold_above_count")

    def test_item4_day1_no_transfer(self):
        # item 4: Day-1 PASS is a gate result, not a transfer; negative measurements are malformed
        out = self.ok("verify_day1.py", EX / "day1_contract.json", EX / "day1_pass.json")
        self.assertEqual((out["day1_gate"], out["role_transfer_authorized"], out["next_required_gate"]),
                         ("PASS", False, "check_handover_gate"))
        self.assertNotIn("role_transfer", out)
        self.assertNotIn("predecessor_keeps_role", out)
        fail = self.ok("verify_day1.py", EX / "day1_contract.json", EX / "day1_fail.json", code=1)
        self.assertEqual((fail["day1_gate"], fail["role_transfer_authorized"]), ("FAIL", False))
        for mutate in (lambda s: s["state"].update(boot_estimate=-1),
                       lambda s: s["state"]["action_count"].update({"T-closed": -2})):
            sub = json.loads((EX / "day1_pass.json").read_text(encoding="utf-8"))
            mutate(sub)
            self.wjson("s.json", sub)
            self.err("verify_day1.py", EX / "day1_contract.json", self.tmp / "s.json", error="negative_metric")

    def test_item5_receipt_copies(self):
        # item 5: the shipped Day-1 PASS receipt, copied verbatim, binds the shipped gate fixture
        receipt = self.ok("verify_day1.py", EX / "day1_contract.json", EX / "day1_pass.json")["receipt"]
        doc = self.gate_doc()
        doc["day1_receipt"] = receipt
        self.wjson("g.json", doc)
        out = self.ok("check_handover_gate.py", "--stage", "handover", "--input", self.tmp / "g.json", "--root", EX)
        self.assertEqual(out["verdict"], "PASS")
        self.assertEqual(receipt, json.loads((EX / "handover_gate_pass.json").read_text(encoding="utf-8"))["day1_receipt"])


# === polish-2 regressions
class PolishTwo(KitCase):
    def test_previous_padded_id(self):
        # item 1: a padded id in --previous is exit 2, never a silently skipped count-drift check
        self.write("cards/shared.md", "shared\n")
        self.wjson("states.json", {"shared_card": "cards/shared.md", "agents": {"a-g1": {"state": "active"}}})
        self.write("sent.tsv", "")
        self.wjson("sig.json", {"counts": {"a-g1": 1230}})
        self.wjson("prev.json", {"counts": {"a-g1 ": 1300}})
        self.err("plan_nudges.py", "--signals", self.tmp / "sig.json", "--sent-log", self.tmp / "sent.tsv",
                 "--states", self.tmp / "states.json", "--previous", self.tmp / "prev.json", "--as-of", "2026-12-12",
                 error="id_whitespace")
        self.wjson("prev.json", {"active": [{"id": "a-g1\t", "entries": 1300}]})
        self.err("plan_nudges.py", "--signals", self.tmp / "sig.json", "--sent-log", self.tmp / "sent.tsv",
                 "--states", self.tmp / "states.json", "--previous", self.tmp / "prev.json", "--as-of", "2026-12-12",
                 error="id_whitespace")

    def test_day1_padded_check_id(self):
        # item 2: a padded check id is exit 2 id_whitespace
        contract = json.loads((EX / "day1_contract.json").read_text(encoding="utf-8"))
        contract["checks"][0]["id"] = "correct_next_step "
        self.wjson("c.json", contract)
        self.err("verify_day1.py", self.tmp / "c.json", EX / "day1_pass.json", error="id_whitespace")

    def test_gate_padded_receipt(self):
        # item 3: a padded receipt identity is exit 2 id_whitespace, not a plain FAIL
        for k in ("family", "predecessor", "successor", "status"):
            doc = json.loads((EX / "handover_gate_pass.json").read_text(encoding="utf-8"))
            doc["archive"]["archive_checksum"] = digest_value()
            doc["day1_receipt"][k] += " "
            self.wjson("g.json", doc)
            out = self.err("check_handover_gate.py", "--stage", "handover", "--input", self.tmp / "g.json",
                           "--root", EX, error="id_whitespace")
            self.assertEqual((out["owner_approval_required"], out["auto_delete"]), (True, False))


if __name__ == "__main__":
    unittest.main()
