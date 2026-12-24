#!/usr/bin/env python3
"""Unit tests for tools/guardrails.py (Blueprint v2, decision 10).

Run: python3 -m unittest test_guardrails -v  (from tools/)
17 tests; no external side effects, no credentials.
"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guardrails  # noqa: E402


class TestGuardrails(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.banned = guardrails.load_banned()

    def base(self, **kw):
        d = {"agent": "code-reviewer", "skills": ["code-review-skills"],
             "tools": ["read"], "tier": "T1", "fan_out": 1, "delegation_depth": 1}
        d.update(kw)
        return d

    def test_valid_dispatch_passes(self):
        self.assertEqual(guardrails.check(self.base(), self.banned), [])

    def test_unknown_agent(self):
        p = guardrails.check(self.base(agent="no-such-agent"), self.banned)
        self.assertTrue(any("not in registry" in x for x in p))

    def test_banned_skill(self):
        p = guardrails.check(self.base(skills=["test-driven-development"]), self.banned)
        self.assertTrue(any("banned" in x for x in p))

    def test_dead_skill(self):
        p = guardrails.check(self.base(skills=["no-such-skill-xyz"]), self.banned)
        self.assertTrue(any("not live" in x for x in p))

    def test_l1_too_big(self):
        p = guardrails.check(self.base(skills=["testing-skills", "code-review-skills",
                                               "frontend-skills", "antislop", "antislop-ui",
                                               "find-docs", "blog-factcheck"]), self.banned)
        self.assertTrue(any("l1 size" in x for x in p))

    def test_denied_tool(self):
        p = guardrails.check(self.base(tools=["publish"]), self.banned)
        self.assertTrue(any("denied" in x for x in p))

    def test_wallet_denied(self):
        p = guardrails.check(self.base(tools=["wallet"]), self.banned)
        self.assertTrue(any("denied" in x for x in p))

    def test_t3_needs_receipt(self):
        p = guardrails.check(self.base(tier="T3"), self.banned)
        self.assertTrue(any("approval_receipt" in x for x in p))

    def test_t3_with_receipt_passes(self):
        self.assertEqual(guardrails.check(
            self.base(tier="T3", approval_receipt="APR-20261207-001",
                      approval_receipt_source="permissions.history read-back"),
            self.banned), [])

    def test_fanout_over_2_blocked(self):
        p = guardrails.check(self.base(fan_out=3), self.banned)
        self.assertTrue(any("fan_out" in x for x in p))

    def test_fanout_3_light_with_preflight_passes(self):
        self.assertEqual(guardrails.check(
            self.base(fan_out=3, light_task_preflight=True), self.banned), [])

    def test_depth_over_2_blocked(self):
        p = guardrails.check(self.base(delegation_depth=3), self.banned)
        self.assertTrue(any("delegation_depth" in x for x in p))

    def test_restricted_agent_needs_preconditions(self):
        p = guardrails.check(self.base(agent="security-penetration-tester",
                                       skills=["pentest-skills"]), self.banned)
        self.assertTrue(any("preconditions" in x for x in p))

    def test_paid_skill_needs_flag(self):
        p = guardrails.check(self.base(skills=["generate-image"]), self.banned)
        self.assertTrue(any("PAID" in x for x in p))

    def test_brief_missing_branch_f1(self):
        # F1: the C9 brief-exists branch was untested (every live agent has a
        # brief). Fixture registry entry with a bogus brief, via a patched
        # REG so the live registry is untouched.
        with tempfile.TemporaryDirectory() as td:
            reg = Path(td) / "subagents"
            reg.mkdir()
            (reg / "sa.fixture-bogus-brief.yaml").write_text(
                "id: fixture-bogus-brief\nsource:\n  brief: no-such-dir/no-such-brief.md\n")
            with mock.patch.object(guardrails, "REG", Path(td)):
                p = guardrails.check(
                    self.base(agent="fixture-bogus-brief", skills=[]), self.banned)
        self.assertTrue(any("brief_path missing" in x for x in p))

    def test_total_loadout_over_10_f2(self):
        # F2: l1 = 6 live skills (at the limit, no "l1 size" problem) +
        # l0 = 5 live skills -> total 11 > 10.
        p = guardrails.check(self.base(
            skills=["testing-skills", "code-review-skills", "frontend-skills",
                    "antislop", "antislop-ui", "find-docs"],
            l0=["blog-factcheck", "desain-skills", "accessibility-skills",
                "webapp-testing", "document-formats-skills"]), self.banned)
        self.assertTrue(any("total loadout" in x for x in p))
        self.assertTrue(any("11 > 10" in x for x in p))

    def test_cli_check_agent_sa_prefix_fg1(self):
        # F-G1: the documented CLI invocation (--check-agent sa.<name>) used
        # to fail with "agent not in registry" because check() builds
        # sa.{agent}.yaml from a bare name. Exercise the real CLI path.
        r = subprocess.run(
            [sys.executable, str(Path(__file__).resolve().parent / "guardrails.py"),
             "--check-agent", "sa.code-reviewer",
             "--skills", "code-review-skills", "--tools", "read", "--tier", "T1"],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        import json
        self.assertTrue(json.loads(r.stdout)["pass"])


if __name__ == "__main__":
    unittest.main()
