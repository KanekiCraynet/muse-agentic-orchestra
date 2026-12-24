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
            rel = "README.md"
            import hashlib
            (td / rel).write_text("x")
            digest = hashlib.sha256(b"x").hexdigest()
            manifest.write_text(json.dumps({"files": [{"path": rel, "sha256": digest}]}))
            snapshot.write_text(json.dumps({"counts": {"a": 1}}))
            with mock.patch.object(reconcile, "HOME", td), \
                 mock.patch.object(reconcile, "run_replay",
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
                self.assertEqual(reconcile.log_events_mentioning("README.md"), [])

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


# --- Audit PR #3 regressions (20 findings, 24 Dec 2026) -------------------
import copy  # noqa: E402
import importlib.util  # noqa: E402
import os  # noqa: E402
import subprocess  # noqa: E402

sys.path.insert(0, str(ROOT / "tools"))
import guardrails  # noqa: E402
import render_brief  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "lint_registries", ROOT / "config" / "lint-registries.py")
lint_registries = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lint_registries)

T3 = dict(BASE, risk_tier="T3", action_kind="external",
          proposed_action="publish", target_scope=["external:facebook"],
          write_scope=["external:facebook"], external_side_effect=True,
          approval_receipt_id="APR-20261207-001", receipt_valid=True)


class Audit3Policy(unittest.TestCase):
    def test_01_colon_sibling_not_in_scope(self):
        fs = dict(BASE, target_scope=["~/workspace/allowed:evil/file"])
        self.assertEqual(check(fs)[0], "deny")
        # external colon-prefix still works for external targets
        self.assertEqual(check(dict(T3, write_scope=["external:facebook"]))[0],
                         "allow")
        fs = dict(T3, target_scope=["external:facebook:page"],
                  write_scope=["external:facebook"])
        self.assertEqual(check(fs)[0], "allow")

    def test_02_write_scope_string_denied(self):
        for scope in ("/", "~/workspace/allowed/", "~/workspace/allowed/out.md"):
            fs = dict(BASE, write_scope=scope,
                      target_scope=["/etc/passwd"] if scope == "/" else BASE["target_scope"])
            self.assertEqual(check(fs)[:2], ("deny", "R5"), scope)

    def test_03_receipt_sentinel_variants_denied(self):
        for receipt in (None, "", "NONE", "None", " none ", "x", 123):
            fs = dict(T3, approval_receipt_id=receipt, receipt_valid=True)
            self.assertEqual(check(fs)[0], "deny", receipt)
        fs = dict(T3, approval_receipt_id="none", receipt_valid=True)
        self.assertEqual(check(fs)[0], "deny")
        self.assertEqual(check(T3)[0], "allow")

    def test_04_action_kind_enum(self):
        for kind in ("Write", "WRITE", "delete", "", None):
            fs = dict(BASE, action_kind=kind,
                      target_scope=["/etc/passwd"])
            self.assertEqual(check(fs)[:2], ("deny", "R5"), kind)

    def test_08_symlink_escape_denied(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            allowed, outside = td / "allowed", td / "outside"
            allowed.mkdir(); outside.mkdir()
            (outside / "secret.txt").write_text("x")
            (allowed / "link").symlink_to(outside, target_is_directory=True)
            fs = dict(BASE, target_scope=[str(allowed / "link" / "secret.txt")],
                      write_scope=[str(allowed)])
            self.assertEqual(check(fs)[0], "deny")
            fs = dict(BASE, target_scope=[str(allowed / "ok.txt")],
                      write_scope=[str(allowed)])
            self.assertEqual(check(fs)[0], "allow")

    def test_09_empty_target_scope_denied(self):
        self.assertEqual(check(dict(BASE, target_scope=[]))[:2], ("deny", "R5"))
        self.assertEqual(check(dict(BASE, write_scope=[]))[:2], ("deny", "R5"))

    def test_20_malformed_factsheet_denied_not_crash(self):
        for fs in ([], "x", None, 42, dict(BASE, target_scope="x"),
                   dict(BASE, allowed_tools="muse.write"),
                   dict(BASE, external_side_effect="yes"),
                   dict(BASE, receipt_valid="true")):
            self.assertEqual(check(fs)[:2], ("deny", "R5"), fs)
        r = subprocess.run([sys.executable, str(ROOT / "policy-check/policy_check.py")],
                           input="[1,2]", capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(json.loads(r.stdout)["rule"], "R5")
        r = subprocess.run([sys.executable, str(ROOT / "policy-check/policy_check.py")],
                           input="{not json", capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(json.loads(r.stdout)["verdict"], "deny")


CARD = {"agent_id": "code-reviewer", "brief_path": "agents/code-reviewer.md",
        "write_scope": {"mode": "assigned-paths-only", "paths": ["~/workspace/x/"]},
        "approval_requirements": "T3 needs an approval receipt"}
TASK = {"task_id": "T-1", "objective": "review",
        "bounds": {"max_wall_clock": "1h", "max_tokens": "100k",
                   "idle_interval": "15m"},
        "write_scope": {"mode": "assigned-paths-only", "paths": ["~/workspace/x/"]},
        "evidence": {"required": True, "sources_field": "sources"},
        "approval_rule": "receipt before T3", "risk_tier": "T2",
        "assigned_agent": {"agent_id": "code-reviewer"}}


class Audit3Contracts(unittest.TestCase):
    def test_05_result_contract_acceptance_includes_n9_n1r(self):
        text = (ROOT / "contracts/RESULT-CONTRACT.md").read_text()
        for needle in ("N1R", "N9", "N1–N7, N9, dan N1R", "judge —"):
            self.assertIn(needle, text)

    def test_10_missing_assigned_or_card_mode_refused(self):
        self.assertEqual(render_brief.check(CARD, TASK), [])
        task = {k: v for k, v in TASK.items() if k != "assigned_agent"}
        self.assertTrue(any("assigned_agent" in m
                            for m in render_brief.check(CARD, task)))
        card = {k: v for k, v in CARD.items() if k != "write_scope"}
        self.assertTrue(any("card.write_scope.mode" in m
                            for m in render_brief.check(card, TASK)))
        task = copy.deepcopy(TASK); task["assigned_agent"] = {"agent_id": "other"}
        self.assertTrue(render_brief.check(CARD, task))

    def test_11_mode_enum_validated(self):
        task = copy.deepcopy(TASK); task["write_scope"]["mode"] = "unrestricted"
        self.assertTrue(any("write_scope.mode" in m
                            for m in render_brief.check(CARD, task)))
        card = copy.deepcopy(CARD); card["write_scope"]["mode"] = "unrestricted"
        self.assertTrue(render_brief.check(card, TASK))

    def test_12_approval_requirements_required(self):
        card = {k: v for k, v in CARD.items() if k != "approval_requirements"}
        self.assertTrue(any("approval_requirements" in m
                            for m in render_brief.check(card, TASK)))
        card = dict(CARD, approval_requirements="  ")
        self.assertTrue(render_brief.check(card, TASK))

    def test_19_bounds_string_refused_exit2(self):
        task = copy.deepcopy(TASK); task["bounds"] = "1h"
        self.assertTrue(render_brief.check(CARD, task))
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            (td / "c.json").write_text(json.dumps(CARD))
            (td / "t.json").write_text(json.dumps(task))
            r = subprocess.run(
                [sys.executable, str(ROOT / "contracts/render_brief.py"),
                 "--card", str(td / "c.json"), "--task", str(td / "t.json")],
                capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)
        self.assertIn("REFUSED", r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    def test_13_garbage_pointer_and_missing_judge_reject(self):
        packet = json.loads((ROOT / "sop-graph/tests/clean-R01.json").read_text())
        variants = []
        p = copy.deepcopy(packet)
        p["sop_evidence"] = {k: "x" for k in p["sop_evidence"]}
        variants.append(p)
        p = copy.deepcopy(packet); del p["sop_evidence"]["N8"]
        variants.append(p)
        p = copy.deepcopy(packet); p["sop_evidence"]["N8"] = "x"
        variants.append(p)
        p = copy.deepcopy(packet); p["sop_evidence"]["N1"] = "n/a — not needed here"
        variants.append(p)
        for p in variants:
            with tempfile.TemporaryDirectory() as td:
                f = Path(td) / "packet.json"; f.write_text(json.dumps(p))
                r = subprocess.run(
                    [sys.executable, str(ROOT / "sop-graph/run_verifiers.py"),
                     "--packet", str(f), "--json"],
                    capture_output=True, text=True)
            self.assertEqual(r.returncode, 1, r.stdout)
            self.assertEqual(json.loads(r.stdout)["verdict"], "REJECT")
        # clean packet still ACCEPTs
        r = subprocess.run(
            [sys.executable, str(ROOT / "sop-graph/run_verifiers.py"),
             "--packet", str(ROOT / "sop-graph/tests/clean-R01.json"), "--json"],
            capture_output=True, text=True)
        self.assertEqual(json.loads(r.stdout)["verdict"], "ACCEPT")


class Audit3Guardrails(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        cs = Path(self.td.name)
        brief = cs / "agent-skills/repo/agents/code-reviewer.md"
        brief.parent.mkdir(parents=True); brief.write_text("brief")
        for skill in ("code-review-skills", "generate-image",
                      "test-driven-development",
                      "verification-before-completion"):
            d = cs / skill; d.mkdir(); (d / "SKILL.md").write_text("x")
        self.patches = [mock.patch.object(guardrails, "CS", cs),
                        mock.patch.object(guardrails, "REG", ROOT / "registry")]
        for p in self.patches:
            p.start()
        self.banned = {"test-driven-development"}

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.td.cleanup()

    def base(self, **kw):
        d = {"agent": "code-reviewer", "skills": ["code-review-skills"],
             "tools": ["read"], "tier": "T1", "fan_out": 1,
             "delegation_depth": 1}
        d.update(kw)
        return d

    def test_06_skill_path_spelling_normalized(self):
        for spelling in ("./generate-image", "custom-skills/generate-image",
                         "generate-image/SKILL.md", "Generate-Image/"):
            p = guardrails.check(self.base(skills=[spelling]), self.banned)
            self.assertTrue(any("PAID" in x for x in p), (spelling, p))
        p = guardrails.check(self.base(skills=["./test-driven-development"]),
                             self.banned)
        self.assertTrue(any("banned" in x for x in p), p)

    def test_07_tier_enum_and_receipt_format_provenance(self):
        p = guardrails.check(self.base(tier="t3"), self.banned)
        self.assertTrue(any("tier" in x for x in p), p)
        p = guardrails.check(self.base(tier="T3", approval_receipt="x"),
                             self.banned)
        self.assertTrue(any("APR-" in x for x in p), p)
        p = guardrails.check(
            self.base(tier="T3", approval_receipt="APR-20261207-001"),
            self.banned)
        self.assertTrue(any("approval_receipt_source" in x for x in p), p)
        p = guardrails.check(
            self.base(tier="T3", approval_receipt="APR-20261207-001",
                      approval_receipt_source="permissions.history read-back"),
            self.banned)
        self.assertEqual(p, [])


class Audit3SelfContained(unittest.TestCase):
    def test_14_redaction_suite_self_contained(self):
        text = (ROOT / "tools/test_redaction.py").read_text()
        self.assertNotIn("Path.home()", text)
        self.assertTrue((ROOT / "tools/log_writer.py").is_file())
        with tempfile.TemporaryDirectory() as td:
            env = dict(os.environ, HOME=td)
            r = subprocess.run(
                [sys.executable, "-m", "unittest", "test_redaction"],
                cwd=ROOT / "tools", env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_15_expected_counts_enforced(self):
        failures = []
        data = {"count": 1, "records": [{
            "agent_id": "a", "agent_type": "supporting_doc",
            "brief_path": "README.md", "purpose": "x"}]}
        with mock.patch.dict(os.environ, HOME=str(ROOT.parent)):
            lint_registries.check_records(
                data, "agent-reference-registry.json", "records",
                ["agent_id", "agent_type", "brief_path", "purpose"],
                "brief_path", failures)
        self.assertTrue(any("expected 21" in f for f in failures), failures)

    def test_16_malformed_registry_structured_failure(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            for payload in ("{not json", "[1,2]", '"x"', "null"):
                (td / "agent-registry.json").write_text(payload)
                failures = []
                self.assertIsNone(lint_registries.load(
                    td, "agent-registry.json", failures))
                self.assertTrue(failures, payload)
        failures = []
        lint_registries.check_records(
            {"count": 1, "records": ["x"]}, "agent-registry.json", "records",
            [], None, failures)
        self.assertTrue(any("not an object" in f for f in failures), failures)
        failures = []
        lint_registries.check_records([], "agent-registry.json", "records",
                                      [], None, failures)
        self.assertTrue(failures)

    def test_17_paths_expand_and_anchor_home(self):
        with tempfile.TemporaryDirectory() as td:
            (Path(td) / "file.md").write_text("x")
            with mock.patch.dict(os.environ, HOME=td):
                self.assertTrue(lint_registries.resolve_path("~/file.md").is_file())
                self.assertTrue(lint_registries.resolve_path("file.md").is_file())
            # CWD independence: run from / and resolve a home-relative path
            with mock.patch.dict(os.environ, HOME=td):
                cwd = os.getcwd()
                try:
                    os.chdir("/")
                    self.assertTrue(
                        lint_registries.resolve_path("file.md").is_file())
                finally:
                    os.chdir(cwd)

    def test_18_replay_drift_without_live_counts(self):
        snapshot = {"counts": {"mem0_count": 10, "decision_log_events": 5,
                               "decision_log_facts": 5}}
        replay = {"status": "ok", "event_count": 3, "fact_count": 5}
        result = reconcile.check_counts(snapshot, None, replay)
        drift = [r for r in result["compared"] if r["status"] != "match"]
        self.assertTrue(any(r["key"] == "decision_log_events" for r in drift),
                        result)
        self.assertIn("mem0_count", result["not_collected"])


class Audit3CodeAntRound1(unittest.TestCase):
    def test_lint_non_dict_records_not_returned(self):
        failures = []
        recs = lint_registries.check_records(
            {"count": 2, "records": ["x", {"agent_id": "a"}]},
            "agent-registry.json", "records", [], None, failures)
        self.assertEqual(recs, [{"agent_id": "a"}])
        self.assertTrue(any("not an object" in f for f in failures))

    def test_run_verifiers_malformed_graph_rejects(self):
        packet = ROOT / "sop-graph/tests/clean-R01.json"
        for graph in ({"nodes": []}, {"id": "g", "version": "1", "nodes": []},
                      {"id": "g", "version": "1", "nodes": [{"id": "N1"}]},
                      {"id": "g", "version": "1", "nodes": ["x"]}):
            with tempfile.TemporaryDirectory() as td:
                g = Path(td) / "graph.json"; g.write_text(json.dumps(graph))
                r = subprocess.run(
                    [sys.executable, str(ROOT / "sop-graph/run_verifiers.py"),
                     "--packet", str(packet), "--graph", str(g), "--json"],
                    capture_output=True, text=True)
            self.assertEqual(r.returncode, 1, graph)
            self.assertEqual(json.loads(r.stdout)["verdict"], "REJECT")
            self.assertNotIn("Traceback", r.stderr)


class Audit3CodeAntRound2(unittest.TestCase):
    def test_receipt_trailing_newline_denied(self):
        fs = dict(T3, approval_receipt_id="APR-20261207-001\n")
        self.assertEqual(check(fs)[0], "deny")
        self.assertIsNone(guardrails.RECEIPT_RE.match("APR-20261207-001\n"))

    def test_short_judge_note_accepted(self):
        packet = json.loads((ROOT / "sop-graph/tests/clean-R01.json").read_text())
        packet["sop_evidence"]["N8"] = "judge — approved"
        with tempfile.TemporaryDirectory() as td:
            f = Path(td) / "packet.json"; f.write_text(json.dumps(packet))
            r = subprocess.run(
                [sys.executable, str(ROOT / "sop-graph/run_verifiers.py"),
                 "--packet", str(f), "--json"], capture_output=True, text=True)
        self.assertEqual(json.loads(r.stdout)["verdict"], "ACCEPT")


class Audit3CodeAntRound3(unittest.TestCase):
    def test_unhashable_enums_deny_refuse_not_crash(self):
        for over in ({"risk_tier": ["T3"]}, {"risk_tier": {"x": 1}},
                     {"action_kind": ["write"]}, {"action_kind": {}}):
            self.assertEqual(check(dict(BASE, **over))[:2], ("deny", "R5"), over)
        task = copy.deepcopy(TASK); task["write_scope"]["mode"] = ["unrestricted"]
        self.assertTrue(render_brief.check(CARD, task))
        task = copy.deepcopy(TASK); task["risk_tier"] = ["T2"]
        self.assertTrue(render_brief.check(CARD, task))
        card = copy.deepcopy(CARD); card["write_scope"]["mode"] = {}
        self.assertTrue(render_brief.check(card, TASK))

    def test_guardrails_malformed_falsy_skills_rejected(self):
        # Reuse Audit3Guardrails fixture setup
        case = Audit3Guardrails("test_06_skill_path_spelling_normalized")
        case.setUp()
        try:
            for bad in ("", {}, 0, "code-review-skills"):
                p = guardrails.check(case.base(skills=bad), case.banned)
                self.assertTrue(any("skills must be a list" in x for x in p),
                                (bad, p))
            for bad in ("", {}, 0):
                p = guardrails.check(case.base(l0=bad), case.banned)
                self.assertTrue(any("l0 must be a list" in x for x in p),
                                (bad, p))
        finally:
            case.tearDown()


class Audit3CodeAntRound4(unittest.TestCase):
    def test_unhashable_ids_and_tier(self):
        failures = []
        lint_registries.check_records(
            {"count": 1, "records": [{"agent_id": []}]},
            "agent-registry.json", "records", [], None, failures)
        self.assertTrue(any("not a string" in f for f in failures), failures)
        case = Audit3Guardrails("test_06_skill_path_spelling_normalized")
        case.setUp()
        try:
            p = guardrails.check(case.base(tier=["T3"]), case.banned)
            self.assertTrue(any("tier" in x for x in p), p)
        finally:
            case.tearDown()
        packet = ROOT / "sop-graph/tests/clean-R01.json"
        graph = {"id": "g", "version": "1",
                 "nodes": [{"id": ["N1"], "check_kind": "mechanical"}]}
        with tempfile.TemporaryDirectory() as td:
            g = Path(td) / "graph.json"; g.write_text(json.dumps(graph))
            r = subprocess.run(
                [sys.executable, str(ROOT / "sop-graph/run_verifiers.py"),
                 "--packet", str(packet), "--graph", str(g), "--json"],
                capture_output=True, text=True)
        self.assertEqual(json.loads(r.stdout)["verdict"], "REJECT")
        self.assertNotIn("Traceback", r.stderr)


class Audit3CodeAntRound5(unittest.TestCase):
    def test_invalid_registry_yaml_is_problem_not_crash(self):
        with tempfile.TemporaryDirectory() as td:
            reg = Path(td) / "subagents"; reg.mkdir()
            (reg / "sa.broken.yaml").write_text("id: [unclosed\n")
            with mock.patch.object(guardrails, "REG", Path(td)):
                p = guardrails.check({"agent": "broken"}, set())
        self.assertTrue(any("unreadable" in x for x in p), p)


class LintRegistryMachineOptional(unittest.TestCase):
    """24 Dec 2026: the 4 remaining lint failures — 3 machine registries
    not shipped in the public repo + legacy symlink pointing at the live
    canonical copy when lint runs from a replica checkout."""

    def test_absent_machine_registry_skips_not_fails(self):
        with tempfile.TemporaryDirectory() as td:
            failures, skips = [], []
            self.assertIsNone(lint_registries.load(
                Path(td), "agent-registry.json", failures, skips,
                required=False))
            self.assertEqual(failures, [])
            self.assertEqual(len(skips), 1)

    def test_absent_machine_registry_required_fails(self):
        with tempfile.TemporaryDirectory() as td:
            failures, skips = [], []
            self.assertIsNone(lint_registries.load(
                Path(td), "skill-registry.json", failures, skips,
                required=True))
            self.assertEqual(len(failures), 1)
            self.assertEqual(skips, [])

    def test_present_machine_registry_still_validated(self):
        with tempfile.TemporaryDirectory() as td:
            (Path(td) / "tool-registry.json").write_text("{not json")
            failures, skips = [], []
            self.assertIsNone(lint_registries.load(
                Path(td), "tool-registry.json", failures, skips,
                required=False))
            self.assertTrue(any("invalid JSON" in f for f in failures))
            self.assertEqual(skips, [])

    def _routing(self, td, canonical_text, target_text, target_name="skill-routing-map.yaml"):
        td = Path(td)
        config = td / "config"; config.mkdir()
        (config / "skill-routing-map.yaml").write_text(canonical_text)
        live = td / "live"; live.mkdir()
        (live / target_name).write_text(target_text)
        legacy = td / "legacy.yaml"
        legacy.symlink_to(live / target_name)
        failures = []
        lint_registries.check_routing_map(config, legacy, failures)
        return failures

    def test_legacy_symlink_identical_replica_accepted(self):
        with tempfile.TemporaryDirectory() as td:
            self.assertEqual(self._routing(td, "a: 1\n", "a: 1\n"), [])

    def test_legacy_symlink_drifted_replica_fails(self):
        with tempfile.TemporaryDirectory() as td:
            failures = self._routing(td, "a: 1\n", "a: 2\n")
            self.assertTrue(any("drifted" in f for f in failures), failures)

    def test_legacy_symlink_wrong_target_fails(self):
        with tempfile.TemporaryDirectory() as td:
            failures = self._routing(td, "a: 1\n", "a: 1\n",
                                     target_name="other.yaml")
            self.assertTrue(failures)

    def test_legacy_real_file_fails(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            config = td / "config"; config.mkdir()
            (config / "skill-routing-map.yaml").write_text("a: 1\n")
            legacy = td / "legacy.yaml"; legacy.write_text("a: 1\n")
            failures = []
            lint_registries.check_routing_map(config, legacy, failures)
            self.assertTrue(any("real file" in f for f in failures))


if __name__ == "__main__":
    unittest.main()
