#!/usr/bin/env python3
"""Generate the machine registries from the live VM disk.

agent-registry.json, skill-registry.json and tool-registry.json are
inventories of one machine (agent briefs, skills, connector docs), so they
are generated locally and never shipped in the public repo. Sources:

  - agents: registry/subagents/sa.*.yaml in the live tree (brief paths are
    resolved under the skills root; the 5 agent-skills personas keep their
    VALIDATED spawn status from the 2026-12-07 smoke tests)
  - skills: every <skills-root>/<name>/SKILL.md; teams come from
    roster-scratch/aggregate.json when present (new skills get [] until the
    aggregate is regenerated); consolidated = frontmatter declares aliases
  - tools: connector docs under the system and custom connector roots;
    doc presence is checked, connection status is NOT probed here, so
    verified_status stays "unverified" until a connector preflight updates it

Usage:
  python3 generate_machine_registries.py [--live-root DIR] [--skills-root DIR]
      [--system-connectors DIR] [--custom-connectors DIR] [--out DIR]

Defaults target the live VM layout. Output defaults to <live-root>/config.
Validate with: config/lint-registries.py --require-machine-registries
"""
import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

import yaml

PERSONAS = {"accessibility-auditor", "code-reviewer", "security-auditor",
            "test-engineer", "web-performance-auditor"}

# Runtime tool namespaces (excluding the core `muse` namespace).
TOOL_NAMESPACES = [
    "artifact", "avatar", "browser", "chat", "connection", "credentials",
    "cron", "device", "feed", "hooks", "idea", "map", "media",
    "permissions", "process", "shopping", "social", "subagent",
    "tool_search", "tracking", "trash", "ui", "user_goal", "wallet",
    "widget", "workflow",
]


def home_rel(path):
    """Store paths home-relative like the registries always have."""
    try:
        # No resolve(): keep the logical path, symlinked skills stay under
        # their skills-root name (manifest keeps realpath separate).
        return str(path.absolute().relative_to(Path.home()))
    except ValueError:
        return str(path)


def build_agents(live_root, skills_root):
    records = []
    for p in sorted((live_root / "registry" / "subagents").glob("sa.*.yaml")):
        d = yaml.safe_load(p.read_text(encoding="utf-8"))
        name = d["source"]["agent"]
        brief = skills_root / d["source"]["brief"]
        if not brief.is_file():
            raise SystemExit(f"agent {name}: brief missing on disk: {brief}")
        skills = d.get("skills", {})
        capabilities = list(skills.get("l1") or []) or [d.get("lane", "general")]
        rec = {
            "agent_id": name,
            "agent_type": "persona_profile" if name in PERSONAS else "spawnable_brief",
            "brief_path": home_rel(brief),
            "domain": d.get("teams") or ["general-bench"],
            "capabilities": capabilities,
            "triggers": [d["trigger"]] if d.get("trigger") else [d.get("mission", name)],
            "allowed_actions": (d.get("tools") or {}).get("allow", ["read"]),
            "forbidden_actions": (d.get("tools") or {}).get("deny", []),
            "write_scope": ["runs/"],
            "max_delegation_depth": 1 if d.get("tier") == "lead" else 0,
            "requires_human_approval_for": ["T3"],
            "tier": d.get("tier"),
            "lane": d.get("lane"),
            "classification": "classified",
        }
        if name in PERSONAS:
            rec["spawn_mechanism_status"] = "VALIDATED"
            rec["spawn_validation"] = {
                "evidence": "smoke test 2026-12-07, config/p4-allowlist.md §3",
                "smoke_run": f"smoke-20261207-persona-{name}",
            }
        records.append(rec)
    return {"count": len(records), "generated": date.today().isoformat(),
            "source": "registry/subagents/sa.*.yaml + live brief check",
            "records": records}


def frontmatter(text):
    m = re.match(r"---\n(.*?)\n---", text, re.S)
    return m.group(1) if m else ""


def skill_description(text, name):
    fm = frontmatter(text)
    if fm:
        try:
            desc = (yaml.safe_load(fm) or {}).get("description")
        except yaml.YAMLError:
            desc = None
        if isinstance(desc, str) and desc.strip():
            return " ".join(desc.split())[:300]
    m = re.search(r"^#\s+(.+)$", text, re.M)
    return (m.group(1).strip() if m else name)[:300]


def build_skills(skills_root):
    teams_of = {}
    agg_path = skills_root / "roster-scratch" / "aggregate.json"
    if agg_path.is_file():
        agg = json.loads(agg_path.read_text(encoding="utf-8"))
        for team, skills in agg.get("per_team_skills", {}).items():
            for s in skills:
                teams_of.setdefault(s, []).append(team)
    records = []
    for skill_md in sorted(skills_root.glob("*/SKILL.md")):
        if skill_md.parent.name == "roster-scratch":
            continue  # scratch dir, not a live skill (check-manifest definition)
        name = skill_md.parent.name
        text = skill_md.read_text(encoding="utf-8", errors="ignore")[:8000]
        records.append({
            "name": name,
            "path": home_rel(skill_md),
            "description": skill_description(text, name),
            "teams": sorted(teams_of.get(name, [])),
            "consolidated": bool(re.search(r"^aliases:", frontmatter(text), re.M)),
        })
    return {"count": len(records), "generated": date.today().isoformat(),
            "source": "live SKILL.md scan + aggregate.json teams",
            "records": records}


def build_tools(system_root, custom_root):
    connectors = []
    for root, kind in ((system_root, "system"), (custom_root, "custom")):
        if not root.is_dir():
            continue
        for doc in sorted(root.glob("*/CONNECTOR.md")):
            connectors.append({
                "name": doc.parent.name,
                "doc_path": home_rel(doc),
                "type": kind,
                "verified_status": "unverified",
                "last_check": None,  # doc scan only, no status probe
            })
    connectors.sort(key=lambda c: c["name"])
    return {"count": len(connectors), "generated": date.today().isoformat(),
            "source": "live connector doc scan (status not probed)",
            "connectors": connectors, "tool_namespaces": TOOL_NAMESPACES}


def main():
    home = Path.home()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--live-root", default=str(home / "workspace/muse-orchestra"))
    ap.add_argument("--skills-root", default=str(home / "workspace/custom-skills"))
    ap.add_argument("--system-connectors", default="/opt/hatch/connectors")
    ap.add_argument("--custom-connectors",
                    default=str(home / "workspace/custom-connectors"))
    ap.add_argument("--out", default=None, help="default: <live-root>/config")
    args = ap.parse_args()
    live_root = Path(args.live_root).expanduser()
    out = Path(args.out).expanduser() if args.out else live_root / "config"
    out.mkdir(parents=True, exist_ok=True)
    registries = {
        "agent-registry.json": build_agents(live_root, Path(args.skills_root).expanduser()),
        "skill-registry.json": build_skills(Path(args.skills_root).expanduser()),
        "tool-registry.json": build_tools(Path(args.system_connectors).expanduser(),
                                          Path(args.custom_connectors).expanduser()),
    }
    for name, data in registries.items():
        (out / name).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                                encoding="utf-8")
        print(f"{name}: {data['count']} records -> {out / name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
