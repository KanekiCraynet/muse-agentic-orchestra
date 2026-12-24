#!/usr/bin/env python3
"""Sync skill-registry.json `teams` from aggregate.json (Blueprint v2, DELTA.md §1).

Background: 22 records mismatch — 18 consolidated skills with `teams: []`
plus 4 packet-fix placements (find-docs, research-lookup, solana-pro,
statistical-analysis) — because the registry was built before the packet-fix2
aggregate regeneration. aggregate.json is the ground truth for team
membership; this script copies its per_team_skills into the registry's
`teams` field for every record, preserving all other fields.

Usage: python3 sync_skill_teams.py [--dry-run]
Writes a backup (skill-registry.json.bak-<YYYYMMDD-HHMMSS>) before mutating.
Prints changed count + the changed names. Idempotent: a second run changes 0.
"""
import argparse
import json
import shutil
from datetime import datetime
from pathlib import Path

WS = Path.home() / "workspace"
CS = WS / "custom-skills"
MO = WS / "muse-orchestra"
REG = MO / "config/skill-registry.json"
AGG = CS / "roster-scratch/aggregate.json"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    agg = json.loads(AGG.read_text())
    reg = json.loads(REG.read_text())
    # skill -> teams from aggregate per_team_skills
    teams_of = {}
    for team, skills in agg["per_team_skills"].items():
        for s in skills:
            teams_of.setdefault(s, []).append(team)
    changed = []
    for rec in reg["records"]:
        name = rec["name"]
        want = sorted(teams_of.get(name, []))
        if sorted(rec.get("teams", [])) != want:
            changed.append((name, sorted(rec.get("teams", [])), want))
            if not args.dry_run:
                rec["teams"] = want
    print(f"changed: {len(changed)}")
    for name, old, new in changed:
        print(f"  {name}: {old} -> {new}")
    if changed and not args.dry_run:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        bak = REG.with_name(f"skill-registry.json.bak-{stamp}")
        shutil.copy2(REG, bak)
        REG.write_text(json.dumps(reg, indent=2) + "\n")
        print(f"backup: {bak}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
