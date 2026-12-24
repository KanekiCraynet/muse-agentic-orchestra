#!/usr/bin/env python3
"""Fixture test for generate_machine_registries (no live disk needed)."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


class GenerateMachineRegistriesTest(unittest.TestCase):
    def test_fixture_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            live = root / "live"
            (live / "registry" / "subagents").mkdir(parents=True)
            skills = root / "skills"
            (skills / "demo-skill").mkdir(parents=True)
            (skills / "demo-skill" / "SKILL.md").write_text(
                "---\ndescription: Demo skill\naliases: [demo]\n---\n# Demo\n")
            (skills / "roster-scratch").mkdir()
            (skills / "roster-scratch" / "aggregate.json").write_text(json.dumps(
                {"per_team_skills": {"general-bench": ["demo-skill"]}}))
            (skills / "briefs").mkdir()
            (skills / "briefs" / "demo.md").write_text("# brief\n")
            (live / "registry" / "subagents" / "sa.demo.yaml").write_text(
                "id: sa.demo\nsource: {agent: demo, brief: briefs/demo.md}\n"
                "tier: core\nlane: demo-lane\nteams: [general-bench]\n"
                "mission: Demo\ntrigger: demo task\n"
                "skills: {l1: [demo-skill]}\n"
                "tools: {allow: [read], deny: [publish]}\n")
            sys_conn = root / "sysconn"
            (sys_conn / "demo-conn").mkdir(parents=True)
            (sys_conn / "demo-conn" / "CONNECTOR.md").write_text("# conn\n")
            out = root / "out"
            subprocess.run(
                [sys.executable, str(HERE / "generate_machine_registries.py"),
                 "--live-root", str(live), "--skills-root", str(skills),
                 "--system-connectors", str(sys_conn),
                 "--custom-connectors", str(root / "none"),
                 "--out", str(out)], check=True, capture_output=True, text=True)
            agents = json.loads((out / "agent-registry.json").read_text())
            self.assertEqual(agents["count"], 1)
            self.assertEqual(agents["records"][0]["agent_type"], "spawnable_brief")
            skill_reg = json.loads((out / "skill-registry.json").read_text())
            self.assertEqual(skill_reg["count"], 1)
            self.assertTrue(skill_reg["records"][0]["consolidated"])
            self.assertEqual(skill_reg["records"][0]["teams"], ["general-bench"])
            tools = json.loads((out / "tool-registry.json").read_text())
            self.assertEqual(tools["count"], 1)
            self.assertEqual(len(tools["tool_namespaces"]), 26)


if __name__ == "__main__":
    unittest.main()
