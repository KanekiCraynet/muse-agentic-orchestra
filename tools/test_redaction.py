#!/usr/bin/env python3
"""Redaction suite for runs/log-writer.py (P4 fix C7).

Counting rule (fixed 7 Dec 2026): evidence = number of test METHODS passing
(15 here). The earlier "30/30" figure counted key-pattern + value-scan
assertions separately and is superseded.

Run: python3 -m unittest test_redaction -v  (from tools/)
15 tests; standard library only; no network, no credentials.
"""
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

LW = Path.home() / "workspace/muse-orchestra/runs/log-writer.py"
spec = importlib.util.spec_from_file_location("log_writer", LW)
log_writer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(log_writer)

BASE = {
    "run_id": "run-20261207-blueprint-v2-1",
    "task_id": "orchestra-blueprint-v2-20261207",
    "domain": "orchestra_maintenance",
    "risk_tier": "T2",
    "agent_id": "root",
    "brief_path": "contracts/TASK-CONTRACT.md",
    "skill_ids": ["testing-skills"],
    "tool_ids": ["read"],
    "fanout": 1,
    "delegation_depth": 0,
    "status": "completed",
    "started_at": "2026-12-07T13:00:00+07:00",
    "finished_at": "2026-12-07T13:05:00+07:00",
    "verification": "passed",
    "artifact_refs": ["registry/subagents/sa.code-reviewer.yaml"],
    "approval_receipt_ref": "",
    "error_code": "",
}


def ev(**kw):
    d = dict(BASE)
    d.update(kw)
    return d


class TestRedaction(unittest.TestCase):
    def test_valid_event_passes_validation(self):
        self.assertEqual(log_writer.validate(ev()), [])

    def test_missing_field_rejected(self):
        d = ev()
        del d["run_id"]
        self.assertTrue(any("run_id" in e for e in log_writer.validate(d)))

    def test_sensitive_key_redacted(self):
        cleaned, found = log_writer.redact({"api_key": "abc123"})
        self.assertEqual(cleaned, {"api_key": "[REDACTED]"})
        self.assertTrue(found)

    def test_all_12_key_patterns_redacted(self):
        # 12 SENSITIVE_KEY_PATTERNS: KEY TOKEN SECRET PASSWORD CREDENTIAL
        # PRIVATE SESSION COOKIE AUTH BEARER PASSPHRASE SEED
        keys = ["api_key", "access_token", "client_secret", "db_password",
                "my_credential", "private_key", "session_id", "cookie",
                "auth_header", "bearer", "passphrase", "seed_phrase"]
        for k in keys:
            cleaned, found = log_writer.redact({k: "v"})
            self.assertTrue(found, k)
            self.assertEqual(cleaned[k], "[REDACTED]", k)

    def test_nested_sensitive_key_redacted(self):
        cleaned, found = log_writer.redact({"config": {"password": "x"}})
        self.assertEqual(cleaned, {"config": {"password": "[REDACTED]"}})
        self.assertTrue(found)

    def test_sentinel_value_redacted(self):
        cleaned, found = log_writer.redact(
            {"note": "leaked TEST_SECRET_DO_NOT_STORE here"})
        self.assertNotIn("TEST_SECRET_DO_NOT_STORE", json.dumps(cleaned))
        self.assertTrue(found)

    def test_openai_key_value_redacted(self):
        cleaned, _ = log_writer.redact({"note": "key sk-abcdefghijklmnop1234"})
        self.assertNotIn("sk-abcdefghijklmnop", json.dumps(cleaned))

    def test_github_pat_value_redacted(self):
        cleaned, _ = log_writer.redact({"note": "ghp_abcdefghij1234567890"})
        self.assertNotIn("ghp_abcdefghij", json.dumps(cleaned))

    def test_pem_header_value_redacted(self):
        cleaned, _ = log_writer.redact({"note": "-----BEGIN RSA PRIVATE KEY-----"})
        self.assertNotIn("BEGIN RSA PRIVATE KEY", json.dumps(cleaned))

    def test_clean_text_unchanged(self):
        cleaned, found = log_writer.redact({"note": "all good, no secrets here"})
        self.assertEqual(cleaned, {"note": "all good, no secrets here"})
        self.assertFalse(found)

    def test_redacted_event_is_written(self):
        # redact-and-write (not reject): a redacted event lands in the log
        with tempfile.TemporaryDirectory() as td:
            log = str(Path(td) / "run-events.jsonl")
            written = log_writer.write_event(
                log, ev(note="saw TEST_SECRET_DO_NOT_STORE"))
            self.assertNotIn("TEST_SECRET_DO_NOT_STORE", json.dumps(written))
            lines = Path(log).read_text().splitlines()
            self.assertEqual(len(lines), 1)
            self.assertNotIn("TEST_SECRET_DO_NOT_STORE", lines[0])

    def test_invalid_event_not_written(self):
        with tempfile.TemporaryDirectory() as td:
            log = Path(td) / "run-events.jsonl"
            with self.assertRaises(ValueError):
                log_writer.write_event(str(log), ev(fanout="2"))
            self.assertFalse(log.exists())

    def test_fanout_string_rejected(self):
        self.assertTrue(any("fanout" in e for e in log_writer.validate(ev(fanout="2"))))

    def test_timestamp_without_timezone_rejected(self):
        self.assertTrue(any("started_at" in e for e in
                            log_writer.validate(ev(started_at="2026-12-07T13:00:00"))))

    def test_scan_finds_sentinel(self):
        with tempfile.TemporaryDirectory() as td:
            log = Path(td) / "run-events.jsonl"
            log.write_text('{"note": "clean"}\n{"note": "TEST_SECRET_DO_NOT_STORE"}\n')
            rep = log_writer.scan_log(str(log))
            self.assertEqual(rep["lines"], 2)
            self.assertEqual(len(rep["hits"]), 1)
            self.assertEqual(rep["hits"][0]["line"], 2)


if __name__ == "__main__":
    unittest.main()
