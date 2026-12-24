#!/usr/bin/env python3
"""Validate the sub-agent registry (Blueprint v2, Fase 1) — Lampiran B checklist.

Checks (adapted from blueprint Lampiran B; roster render is a drift report,
not an overwrite — see tools/render_docs.py):
 1. 310/310 definitions: 289 subagent YAMLs + 21 doc YAMLs; every catalog
    agent has exactly one YAML; no YAML without a catalog agent.
 2. Every YAML source.brief exists on disk and is non-empty.
 3. Every skill in l0/l1/l2.pin exists as a live dir with SKILL.md.
 4. No absorbed/deleted skill name in any loadout (218 audit-deleted +
    6 Appendix-A names).
 5. Team membership == aggregate.json per_team_agents (exact).
 6. l1 <= 6; l0+l1+l2 <= 10.
 7. Every lane has a pack or is router-only.
 8. tools.deny includes publish, wallet, shopping for every subagent YAML.
 9. Restricted agents carry preconditions/approval notes.
10. No [PAID] skill in L0/L1 without a flag (curated list = error;
    description scan = warning).
11. Every team has lead + trigger + gate-pool reference (quality: gate_pool
    true; other teams: non-empty gates list; bench exempt).
12. Core counts == blueprint §5 Inti + D1 remedy.
13. Team member partition: every aggregate member is exactly one of
    core / gate_members / on_call / docs.
14. Drift report exists and lists only known documented diffs.

Usage: python3 validate_registry.py [--registry DIR]
Exit 0 iff zero failures (warnings do not fail).
"""
import argparse
import json
import re
import sys
from pathlib import Path

import yaml

WS = Path.home() / "workspace"
CS = WS / "custom-skills"
MO = WS / "muse-orchestra"
REG = MO / "registry"
CATALOG = WS / "user/files/muse-subagent-catalog.md"
BLUEPRINT = WS / "user/files/muse-orchestra-blueprint.md"
AGG = CS / "roster-scratch/aggregate.json"
AUDIT = WS / "your_files/skill-audit-20261206.md"
DRIFT_REPORT = MO / "runs/2026/12/orchestra-blueprint-v2/drift-report.json"

# [PAID] skills: require an API key / paid per use. No SKILL.md carries a
# literal [PAID] marker, so the validator uses a curated list + description
# scan (DELTA.md §3).
PAID_CURATED = {"generate-image", "imagegen", "stable-diffusion"}
PAID_DESC_PATTERNS = [re.compile(p, re.I) for p in
                      (r"requires an API key", r"paid per", r"requires a paid")]

RESTRICTED = {"security-penetration-tester",
              "accounts-payable-agent", "engineering-payments-billing-engineer"}

# blueprint §5 Inti counts + D1 remedy (games/webapps/dashboards +2 each)
EXPECTED_CORE = {"bounty-news-image": 5, "facebook-content": 6, "bounty-quality": 7,
                 "bounty-webapps": 8, "bounty-dashboards": 7, "bounty-games": 7,
                 "bounty-simulations": 3, "bounty-research": 5, "literate-android": 5,
                 "crypto-research": 4, "umkaba-academic": 6, "security-pentest": 6,
                 "general-bench": 0}

APPENDIX_A = {"test-driven-development": "testing-skills",
              "debugging-and-error-recovery": "testing-skills",
              "agent-skill-evaluation": "testing-skills",
              "code-quality-standards": "code-review-skills",
              "bug-fixes": "code-review-skills",
              "dev-commands-and-standards": "code-review-skills"}


def skill_live(name):
    d = CS / name
    return d.is_dir() and (d / "SKILL.md").is_file()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--registry", default=str(REG))
    args = ap.parse_args()
    reg = Path(args.registry)
    failures, warnings = [], []

    def fail(msg):
        failures.append(msg)

    def warn(msg):
        warnings.append(msg)

    # --- deleted names (audit report §5) + Appendix A ---
    # Names deleted as old members but REUSED for a consolidated skill
    # (e.g. pentest-skills, reused 6 Dec) are live and therefore NOT banned.
    audit_text = AUDIT.read_text()
    sec = audit_text.split("## 5. Penghapusan")[1].split("## 6.")[0]
    deleted = set(re.findall(r"\| `([a-z0-9][a-z0-9\-]*)` \|", sec))
    live_names = {d.name for d in CS.iterdir()
                  if d.is_dir() and (d / "SKILL.md").is_file()}
    banned = (deleted | set(APPENDIX_A)) - live_names

    agg = json.loads(AGG.read_text())
    cat_text = CATALOG.read_text()

    # catalog agent names — same row pattern as tools/build_registry.py
    catalog_agents = set(re.findall(r"^\| `sa\.([^`]+)` \|", cat_text, re.M))

    sa_files = sorted((reg / "subagents").glob("sa.*.yaml"))
    doc_files = sorted((reg / "doc").glob("*.yaml"))
    print(f"subagent yamls: {len(sa_files)}, doc yamls: {len(doc_files)}")

    # --- 1. 310/310 definitions ---
    sa_names = [f.name[len("sa."):-len(".yaml")] for f in sa_files]
    if len(sa_files) != 289:
        fail(f"subagent yaml count {len(sa_files)} != 289")
    if len(doc_files) != 21:
        fail(f"doc yaml count {len(doc_files)} != 21")
    if len(set(sa_names)) != len(sa_names):
        fail("duplicate subagent yaml names")
    missing_yaml = sorted(a for a in catalog_agents if a not in sa_names)
    extra_yaml = sorted(a for a in sa_names if a not in catalog_agents)
    if missing_yaml:
        fail(f"catalog agents without yaml: {missing_yaml}")
    if extra_yaml:
        fail(f"yamls without catalog agent: {extra_yaml}")

    # --- per-YAML checks ---
    for f in sa_files:
        try:
            d = yaml.safe_load(f.read_text())
        except Exception as e:
            fail(f"{f.name}: unparseable ({e})")
            continue
        name = d.get("id", "").removeprefix("sa.")
        # 2. brief exists and non-empty (briefs live under custom-skills/)
        brief = d.get("source", {}).get("brief", "")
        bp = (CS / brief) if brief and not brief.startswith("/") else Path(brief)
        if not brief or not bp.is_file() or bp.stat().st_size == 0:
            fail(f"{name}: brief missing/empty: {brief}")
        # 3. skills live
        skills = d.get("skills", {})
        l0 = skills.get("l0", [])
        l1 = skills.get("l1", [])
        l2 = skills.get("l2", {})
        l2pins = l2.get("pin", []) if isinstance(l2, dict) else []
        all_skills = list(l0) + list(l1) + list(l2pins)
        for s in all_skills:
            if not skill_live(s):
                fail(f"{name}: skill not live: {s}")
        # 4. banned names
        for s in all_skills:
            if s in banned:
                fail(f"{name}: banned skill in loadout: {s}")
        for team, ov in (skills.get("l1_overrides") or {}).items():
            for s in ov:
                if not skill_live(s):
                    fail(f"{name}: override skill not live: {team}:{s}")
                if s in banned:
                    fail(f"{name}: banned skill in override: {team}:{s}")
        # 6. loadout size
        if len(l1) > 6:
            fail(f"{name}: l1 size {len(l1)} > 6")
        total = len(l0) + len(l1) + len(l2pins)
        if total > 10:
            fail(f"{name}: total loadout {total} > 10")
        # 8. deny list
        deny = d.get("tools", {}).get("deny", [])
        for t in ("publish", "wallet", "shopping"):
            if t not in deny:
                fail(f"{name}: tools.deny missing {t}")
        # 9. restricted agents
        if name in RESTRICTED and not d.get("preconditions"):
            fail(f"{name}: restricted agent without preconditions")
        # 10. paid skills
        for s in l0 + l1:
            if s in PAID_CURATED:
                fail(f"{name}: [PAID] skill in loadout without flag: {s}")
            sd = CS / s / "SKILL.md"
            if sd.is_file():
                desc = sd.read_text(errors="ignore")[:2000]
                for pat in PAID_DESC_PATTERNS:
                    if pat.search(desc):
                        warn(f"{name}: skill {s} description matches paid pattern '{pat.pattern}'")
                        break
        # teams valid
        for t in d.get("teams", []):
            if t not in agg["per_team_agents"]:
                fail(f"{name}: unknown team {t}")

    # --- doc yamls ---
    for f in doc_files:
        d = yaml.safe_load(f.read_text())
        if d.get("spawn") is not False:
            fail(f"doc {f.name}: spawn must be false")
        if d.get("tier") != "doc":
            fail(f"doc {f.name}: tier must be doc")

    # --- 5. team membership == aggregate ---
    for team, members in agg["per_team_agents"].items():
        tf = reg / "teams" / f"{team}.yaml"
        if not tf.is_file():
            fail(f"team yaml missing: {team}")
            continue
        d = yaml.safe_load(tf.read_text())
        if sorted(d.get("members", [])) != sorted(members):
            fail(f"{team}: members != aggregate "
                 f"(only_registry={sorted(set(d.get('members', [])) - set(members))[:5]}, "
                 f"only_aggregate={sorted(set(members) - set(d.get('members', [])))[:5]})")
        # 11. lead + trigger + gate-pool reference
        if team != "general-bench":
            if not d.get("lead"):
                fail(f"{team}: no lead")
            if not d.get("trigger"):
                fail(f"{team}: no trigger")
            if team == "bounty-quality":
                if d.get("gate_pool") is not True:
                    fail(f"{team}: gate_pool must be true")
            elif not d.get("gates"):
                fail(f"{team}: no gates list")
        # 12. core counts
        want = EXPECTED_CORE.get(team)
        if want is not None and len(d.get("core", [])) != want:
            fail(f"{team}: core count {len(d.get('core', []))} != {want} (§5+D1)")
        # 13. partition: core + gate_members + on_call + docs + lead == members.
        # core ∩ gate_members overlap is ALLOWED (a gate-tier agent can be
        # core in a team, e.g. test-engineer in bounty-quality); the other
        # buckets must be disjoint.
        parts = [set(d.get("core", [])), set(d.get("gate_members", [])),
                 set(d.get("on_call", [])), set(d.get("docs", []))]
        union = set().union(*parts) | ({d["lead"]} if d.get("lead") else set())
        if union != set(members):
            fail(f"{team}: partition union != members "
                 f"(missing={sorted(set(members) - union)[:5]}, "
                 f"extra={sorted(union - set(members))[:5]})")
        overlap = set()
        for i, p in enumerate(parts):
            for q in parts[i + 1:]:
                if i == 0 and q is parts[1]:
                    continue  # core ∩ gate allowed
                overlap |= p & q
        if overlap:
            fail(f"{team}: partition overlap: {sorted(overlap)[:5]}")
        # lead must be a member
        if d.get("lead") and d["lead"] not in members:
            fail(f"{team}: lead {d['lead']} not a member")

    # --- 7. lanes ---
    lanes = yaml.safe_load((reg / "lanes.yaml").read_text())["lanes"]
    if len(lanes) != 45:
        fail(f"lane count {len(lanes)} != 45")
    for lid, l in lanes.items():
        if not l.get("pins_l1") and not l.get("router_only"):
            fail(f"lane {lid}: no pack and not router-only")
        if len(l.get("pins_l1", [])) > 6:
            fail(f"lane {lid}: pack size {len(l['pins_l1'])} > 6")
        for s in l.get("pins_l1", []):
            if not skill_live(s):
                fail(f"lane {lid}: skill not live: {s}")
            if s in banned:
                fail(f"lane {lid}: banned skill: {s}")

    # --- 14. drift report ---
    if not DRIFT_REPORT.is_file():
        fail(f"drift report missing: {DRIFT_REPORT}")
    else:
        dr = json.loads(DRIFT_REPORT.read_text())
        if dr.get("unknown_diffs"):
            fail(f"drift report has unknown diffs: {dr['unknown_diffs'][:5]}")

    print(f"FAILURES: {len(failures)}")
    for m in failures:
        print("  FAIL:", m)
    print(f"WARNINGS: {len(warnings)}")
    for m in warnings:
        print("  WARN:", m)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
