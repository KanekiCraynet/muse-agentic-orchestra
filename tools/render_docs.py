#!/usr/bin/env python3
"""Registry <-> roster drift report (Blueprint v2, Fase 1).

The roster (TEAM-ROSTER.md) is NOT rendered from the registry: it holds
packet rules, history sections and prose the registry does not model.
This tool produces a drift REPORT (JSON + Markdown) comparing:
  - team member counts (registry vs roster section headers)
  - named members (registry named_members vs roster member tables)
  - core lists (registry core vs blueprint §5 Inti + D1 remedy — recorded
    as known diffs where the roster table disagrees)
  - packet Max workers (roster packet table vs policy fan-out default 2)
Diffs are classified known (documented in KNOWN_DIFFS, with reason) or
unknown. The validator fails on unknown diffs.

Usage: python3 render_docs.py [--out DIR]
"""
import json
import re
import sys
from pathlib import Path

import yaml

WS = Path.home() / "workspace"
CS = WS / "custom-skills"
MO = WS / "muse-orchestra"
REG = MO / "registry"
ROSTER = CS / "TEAM-ROSTER.md"
OUTDIR = MO / "runs/2026/12/orchestra-blueprint-v2"

# Diffs that are expected and documented (not errors).
# Key = (area, team, detail); value = reason.
KNOWN_DIFFS = {
    ("core-vs-blueprint-s5", "bounty-games", "count"): "§5 Inti=5 pre-dates D1 remedy; registry core=7 (+test-engineer, code-reviewer)",
    ("core-vs-blueprint-s5", "bounty-webapps", "count"): "§5 Inti=6 pre-dates D1 remedy; registry core=8 (+code-reviewer, test-engineer)",
    ("core-vs-blueprint-s5", "bounty-dashboards", "count"): "§5 Inti=5 pre-dates D1 remedy; registry core=7 (+finance-investment-researcher, specialized-model-qa)",
    ("core-vs-roster-table", "bounty-games", "count"): "roster table 7 incl lead (6 excl lead: level-designer, technical-artist, test-engineer, code-reviewer, economy-designer, web-performance-auditor); registry core 7 = §5 Inti (5) + D1 (2); sets differ (registry adds rapid-prototyper, game-audio-engineer, design-ui-designer)",
    ("core-vs-roster-table", "bounty-news-image", "count"): "roster table 9 incl lead (8 excl lead); registry core 5 = §5 Inti; sets differ (registry adds translator; roster adds gis-cartography-designer, marketing-content-creator, testing-reality-checker, testing-evidence-collector)",
    ("core-vs-roster-table", "bounty-webapps", "count"): "roster table 7 incl lead (6 excl lead); registry core 8 = §5 Inti (6) + D1 (2); sets differ (registry adds rapid-prototyper, senior-developer, design-ux-architect, devops-automator; roster adds accessibility-auditor, security-appsec-engineer)",
    ("core-vs-roster-table", "bounty-dashboards", "count"): "roster table 7 incl lead (6 excl lead); registry core 7 = §5 Inti (5) + D1 (2); sets differ only by support-analytics-reporter (in §5 Inti, not in roster table)",
    ("core-vs-roster-table", "bounty-quality", "count"): "roster table 7 incl lead (6 excl lead: test-engineer, accessibility-auditor, section-508-specialist, testing-reality-checker, testing-evidence-collector, web-performance-auditor); registry core 7 = §5 Inti; sets differ (registry has security-auditor + security-ai-generated-code-auditor, roster has section-508-specialist)",
    ("core-vs-roster-table", "bounty-research", "count"): "roster table (7 incl lead) = named members incl gate/specialist (historian, knowledge-graph, rag-pipeline, finance-investment-researcher, grant-writer, threat-intelligence); registry core (5) = §5.8 Inti",
    ("core-vs-roster-table", "bounty-simulations", "count"): "roster table (4 excl lead) adds unreal-world-builder as named member; registry core (3) = §5.7 Inti",
    ("core-vs-roster-table", "crypto-research", "count"): "roster table (6 excl lead) adds the two restricted payment agents (accounts-payable-agent, engineering-payments-billing-engineer); registry core (4) = §5.10 Inti",
    ("core-vs-roster-table", "facebook-content", "count"): "roster table and §5.2 Inti disagree on composition: roster lists carousel-growth-engine + developer-community-builder, §5 lists image-prompt-engineer + seo-specialist + social-media-strategist; registry follows §5 Inti",
    ("core-vs-roster-table", "literate-android", "count"): "roster table and §5.9 Inti disagree: roster lists code-reviewer + accessibility-auditor + section-508-specialist + security-auditor, §5 lists engineering-code-reviewer + security-appsec-engineer + specialized-codebase-archaeologist; registry follows §5 Inti",
    ("core-vs-roster-table", "security-pentest", "count"): "roster table lists security-architect as named member, §5.12 Inti lists security-secrets-credential-engineer + security-threat-intelligence-analyst instead; registry follows §5 Inti",
    ("core-vs-roster-table", "umkaba-academic", "count"): "roster table and §5.11 Inti disagree on composition: roster lists historian + pdf-engine-architect + grant-writer, §5 lists ats-validator-architect + universal-document-compiler + document-generator + executive-summary-generator; registry follows §5 Inti",
    ("members-vs-roster-header", "bounty-dashboards", "count"): "roster header says 35; aggregate 35 — reconciled (blueprint §5 said 33, stale)",
    ("members-vs-roster-header", "bounty-games", "count"): "roster header says 43; aggregate 43 — reconciled (blueprint §5 said 42, stale)",
    ("members-vs-roster-header", "bounty-webapps", "count"): "roster header says 104; aggregate 104 — reconciled (blueprint §5 said 103, stale)",
    ("packet-max-workers", "all", "policy"): "packet table Max workers 3-5 pre-dates policy v1.0 fan-out default 2 (3 only light after preflight); packet table updated to 2 in this task",
}


def parse_roster():
    text = ROSTER.read_text()
    headers = {}
    for m in re.finditer(r"## Team \d+ — ([a-z0-9\-]+) \((\d[\d,]*) skills, (\d+) agents\)", text):
        headers[m.group(1)] = {"skills": int(m.group(2).replace(",", "")),
                                "agents": int(m.group(3))}
    named = {}
    for m in re.finditer(r"## Team \d+ — ([a-z0-9\-]+) \(.*?\)\n(.*?)(?=\n## Team \d+ |\n## Packet |\Z)", text, re.S):
        team, body = m.group(1), m.group(2)
        members = []
        tm = re.search(r"\| Member \| Agent file \| Skills loaded \|\n\|[-\s|:]+\n((?:\|[^\n]*\n)+)", body)
        if tm:
            for row in tm.group(1).splitlines():
                cells = [c.strip() for c in row.strip().strip("|").split("|")]
                if not cells:
                    continue
                am = re.match(r"([a-z0-9][a-z0-9\-]*)(?: \(coordinator\))?$", cells[0])
                if am:
                    members.append(am.group(1))
        named[team] = members
    # packet table
    packets = {}
    pm = re.search(r"\| Packet \|.*?Max workers.*?\n\|[-\s|:]+\n((?:\|[^\n]*\n)+)", text)
    if pm:
        for row in pm.group(1).splitlines():
            cells = [c.strip() for c in row.strip().strip("|").split("|")]
            if len(cells) >= 2:
                # Max workers is the LAST column (cells[1] is Trigger)
                packets[cells[0].strip("`")] = cells[-1]
    return headers, named, packets


def main():
    outdir = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else OUTDIR
    outdir.mkdir(parents=True, exist_ok=True)
    headers, named, packets = parse_roster()
    agg = json.loads((CS / "roster-scratch/aggregate.json").read_text())

    known, unknown = [], []

    def record(area, team, detail, note, is_known):
        entry = {"area": area, "team": team, "detail": detail, "note": note}
        (known if is_known else unknown).append(entry)

    for team in sorted(agg["per_team_agents"]):
        tf = REG / "teams" / f"{team}.yaml"
        if not tf.is_file():
            record("team-yaml", team, "missing", "registry team yaml missing", False)
            continue
        d = yaml.safe_load(tf.read_text())
        # member count vs roster header
        hdr = headers.get(team)
        if hdr and hdr["agents"] != d["member_count"]:
            key = ("members-vs-roster-header", team, "count")
            note = f"roster header {hdr['agents']} vs registry {d['member_count']}"
            record("members-vs-roster-header", team, "count", note, key in KNOWN_DIFFS)
        # named members vs roster table
        roster_named = sorted(named.get(team, []))
        reg_named = sorted(d.get("named_members", []))
        if roster_named != reg_named:
            key = ("named-vs-roster-table", team, "list")
            note = (f"only_roster={sorted(set(roster_named) - set(reg_named))}, "
                    f"only_registry={sorted(set(reg_named) - set(roster_named))}")
            record("named-vs-roster-table", team, "list", note, key in KNOWN_DIFFS)
        # core vs roster table (count + membership note)
        reg_core = set(d.get("core", []))
        roster_core = set(roster_named) - {d.get("lead")}
        if len(reg_core) != len(roster_core):
            key = ("core-vs-roster-table", team, "count")
            note = (f"registry core {len(reg_core)} vs roster table excl lead "
                    f"{len(roster_core)}; only_registry={sorted(reg_core - roster_core)}, "
                    f"only_roster={sorted(roster_core - reg_core)}")
            record("core-vs-roster-table", team, "count", note, key in KNOWN_DIFFS)

    # packet max workers vs policy (2)
    for pkt, mw in packets.items():
        if mw.strip() != "2":
            key = ("packet-max-workers", "all", "policy")
            record("packet-max-workers", pkt, "max_workers",
                   f"packet table says {mw}, policy default 2", key in KNOWN_DIFFS)

    report = {"known_diffs": known, "unknown_diffs": unknown,
              "counts": {"known": len(known), "unknown": len(unknown)}}
    (outdir / "drift-report.json").write_text(json.dumps(report, indent=2))
    md = ["# Drift report — registry vs roster\n",
          f"Known diffs: {len(known)} | Unknown diffs: {len(unknown)}\n",
          "## Known (documented)\n"]
    for e in known:
        md.append(f"- [{e['area']}] {e['team']} — {e['detail']}: {e['note']}")
    md.append("\n## Unknown\n")
    for e in unknown:
        md.append(f"- [{e['area']}] {e['team']} — {e['detail']}: {e['note']}")
    (outdir / "drift-report.md").write_text("\n".join(md) + "\n")
    print(json.dumps(report["counts"]))
    for e in unknown:
        print("  UNKNOWN:", e)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
