#!/usr/bin/env python3
"""Unit tests for tools/resume_run.py (Blueprint v2, decision 7).

Run: python3 -m unittest test_resume_run -v  (from tools/)
6 tests; uses a temp dir, no writes outside it.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import resume_run  # noqa: E402


class TestResumeRun(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.run = Path(self.tmp.name) / "run1"
        self.run.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def test_missing_dir(self):
        r = resume_run.inspect(self.run / "nope")
        self.assertFalse(r["resumable"])
        self.assertTrue(r["blockers"])

    def test_no_contract_blocks(self):
        r = resume_run.inspect(self.run)
        self.assertFalse(r["resumable"])
        self.assertIn("TASK-CONTRACT.md", r["blockers"][0])

    def test_contract_only_resumable(self):
        (self.run / "TASK-CONTRACT.md").write_text("# contract\n")
        r = resume_run.inspect(self.run)
        self.assertTrue(r["resumable"])
        self.assertFalse(r["complete"])
        self.assertIsNotNone(r["next"])

    def test_tracker_next(self):
        (self.run / "TASK-CONTRACT.md").write_text("# contract\n")
        (self.run / "tracker.json").write_text(json.dumps(
            {"stage": "B", "stages": ["A", "B", "C"], "next": "run validator"}))
        r = resume_run.inspect(self.run)
        self.assertEqual(r["next"], "run validator")

    def test_bad_tracker_blocks(self):
        (self.run / "TASK-CONTRACT.md").write_text("# contract\n")
        (self.run / "tracker.json").write_text("{not json")
        r = resume_run.inspect(self.run)
        self.assertFalse(r["resumable"])

    def test_complete_run(self):
        (self.run / "TASK-CONTRACT.md").write_text("# contract\n")
        (self.run / "RESULT-CONTRACT.md").write_text("# result: complete\n")
        r = resume_run.inspect(self.run)
        self.assertTrue(r["complete"])
        self.assertIsNone(r["next"])


if __name__ == "__main__":
    unittest.main()
