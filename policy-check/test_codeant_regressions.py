"""Regression tests for CodeAnt audit findings (PR #1)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "policy-check"))
sys.path.insert(0, str(ROOT / "reconciliation"))
sys.path.insert(0, str(ROOT / "contracts"))
from policy_check import check  # noqa: E402
import reconcile  # noqa: E402
import spawn_brief  # noqa: E402

BASE = {
    "worker_id": "w", "proposed_action": "write", "action_kind": "write",
    "tool": "muse.write", "target_scope": ["~/workspace/allowed/out.md"],
    "write_scope": ["~/workspace/allowed/"], "allowed_tools": ["muse.write"],
    "forbidden_tools": [], "approval_receipt_id": "none",
    "receipt_valid": None, "risk_tier": "T2", "external_side_effect": False,
}


class CodeAntRegressions(unittest.TestCase):
    def test_traversal_out_of_scope_denied(self):
        fs = dict(BASE, target_scope=["~/workspace/allowed/../../outside/file"])
        self.assertEqual(check(fs)[0], "deny")

    def test_missing_or_empty_allowlist_denied(self):
        for over in ({}, {"allowed_tools": []}):
            fs = dict(BASE)
            fs.pop("allowed_tools", None)
            fs.update(over)
            self.assertEqual(check(fs), ("deny", "R5", check(fs)[2]))

    def test_replay_failure_is_drift(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            manifest = td / "m.json"; snapshot = td / "s.json"
            manifest.write_text(json.dumps({"files": [{"path": "nope", "sha256": "x"}]}))
            # file missing would also drift; use existing file under HOME instead
            rel = "workspace/muse-agentic-orchestra/README.md"
            import hashlib
            digest = hashlib.sha256((Path.home() / rel).read_bytes()).hexdigest()
            manifest.write_text(json.dumps({"files": [{"path": rel, "sha256": digest}]}))
            snapshot.write_text(json.dumps({"counts": {"a": 1}}))
            with mock.patch.object(reconcile, "run_replay",
                                   return_value={"status": "check-failed", "error": "boom"}):
                report, code = reconcile.do_check(manifest, snapshot, {"a": 1}, None)
            self.assertEqual(code, 1)
            self.assertEqual(report["summary"]["verdict"], "DRIFT")
            self.assertTrue(report["summary"]["replay_check_failed"])

    def test_log_match_requires_full_path(self):
        with tempfile.TemporaryDirectory() as td:
            log = Path(td) / "log.jsonl"
            log.write_text(json.dumps({"seq": 1, "actor": "a", "kind": "k",
                                       "fact_id": "other/README.md"}) + "\n")
            with mock.patch.object(reconcile, "DEFAULT_LOG", log):
                self.assertEqual(reconcile.log_events_mentioning("docs/README.md"), [])
                self.assertEqual(len(reconcile.log_events_mentioning("other/README.md")), 1)

    def test_stale_brief_removed_on_refusal(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            out = td / "brief.md"; sidecar = Path(str(out) + ".sha256.json")
            out.write_text("stale"); sidecar.write_text("{}")
            card = td / "card.json"; task = td / "task.json"
            card.write_text("{}"); task.write_text("{}")
            code = spawn_brief.main(["--card", str(card), "--task", str(task),
                                     "--out", str(out)])
            self.assertNotEqual(code, 0)
            self.assertFalse(out.exists())
            self.assertFalse(sidecar.exists())


if __name__ == "__main__":
    unittest.main()
