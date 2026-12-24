#!/usr/bin/env python3
"""Pre-dispatch guardrail checker (Blueprint v2, decision 10 — P4 fix B4/C9).

Honest limit (DELTA.md §2/#10): the Muse runtime has NO enforcement
primitive for tool allowlists, so this is a PRE-DISPATCH checker + coordinator
policy, not runtime enforcement. The coordinator runs it before every spawn;
a FAIL blocks the dispatch until fixed.

Checks a dispatch dict:
  - agent exists in the registry and its brief_path exists on disk (C9)
  - every requested skill is live and not banned (deleted/absorbed names)
  - loadout size: l1 <= 6, total <= 10
  - requested tools do not intersect the agent's deny list
  - risk tier T3 requires an approval receipt id
  - fan_out <= 2 (policy default; 3 only for light tasks after preflight)
  - delegation_depth <= 2
  - no [PAID] skill without an explicit flag

Usage: python3 guardrails.py --dispatch <file.json>
       python3 guardrails.py --check-agent sa.<name> --skills a,b --tools x,y --tier T1
       (--check-agent accepts both "sa.<name>" and the bare "<name>".)
Exit 0 = PASS, 1 = FAIL (reasons printed as JSON).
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
AUDIT = WS / "your_files/skill-audit-20261206.md"

PAID_CURATED = {"generate-image", "imagegen", "stable-diffusion"}
APPENDIX_A = {"test-driven-development", "debugging-and-error-recovery",
              "agent-skill-evaluation", "code-quality-standards", "bug-fixes",
              "dev-commands-and-standards"}


def load_banned():
    try:
        sec = AUDIT.read_text().split("## 5. Penghapusan")[1].split("## 6.")[0]
    except (IndexError, FileNotFoundError) as e:
        raise RuntimeError(
            "load_banned: cannot parse audit file (expected '## 5. Penghapusan' "
            "and '## 6.' sections in skill-audit-20261206.md); refusing to guess "
            "the banned set — fix the audit file or this parser") from e
    deleted = set(re.findall(r"\| `([a-z0-9][a-z0-9\-]*)` \|", sec))
    live = {d.name for d in CS.iterdir() if d.is_dir() and (d / "SKILL.md").is_file()}
    return (deleted | APPENDIX_A) - live


def skill_live(name):
    d = CS / name
    return d.is_dir() and (d / "SKILL.md").is_file()


def check(dispatch, banned):
    problems = []
    agent = dispatch.get("agent", "")
    yf = REG / "subagents" / f"sa.{agent}.yaml"
    if not yf.is_file():
        return [f"agent not in registry: {agent}"]
    d = yaml.safe_load(yf.read_text())
    # brief exists (C9)
    brief = d.get("source", {}).get("brief", "")
    bp = (CS / brief) if brief else Path()
    if not brief or not bp.is_file():
        problems.append(f"brief_path missing on disk: {brief}")
    # skills
    skills = dispatch.get("skills", []) or d.get("skills", {}).get("l1", [])
    l1 = [s for s in skills]
    if len(l1) > 6:
        problems.append(f"l1 size {len(l1)} > 6")
    l0 = dispatch.get("l0", []) or d.get("skills", {}).get("l0", [])
    if len(l0) + len(l1) > 10:
        problems.append(f"total loadout {len(l0) + len(l1)} > 10")
    for s in l0 + l1:
        if not skill_live(s):
            problems.append(f"skill not live: {s}")
        if s in banned:
            problems.append(f"banned skill: {s}")
        if s in PAID_CURATED and not dispatch.get("paid_approved"):
            problems.append(f"[PAID] skill without approval flag: {s}")
    # tools
    deny = set(d.get("tools", {}).get("deny", []))
    for t in dispatch.get("tools", []):
        if t in deny:
            problems.append(f"tool denied for {agent}: {t}")
    # tier
    tier = dispatch.get("tier", "T1")
    if tier == "T3" and not dispatch.get("approval_receipt"):
        problems.append("T3 dispatch requires approval_receipt")
    # fan-out / depth
    if dispatch.get("fan_out", 1) > 2 and not dispatch.get("light_task_preflight"):
        problems.append("fan_out > 2 requires light-task preflight")
    if dispatch.get("delegation_depth", 1) > 2:
        problems.append("delegation_depth > 2")
    # restricted agents need preconditions met
    if d.get("preconditions") and not dispatch.get("preconditions_met"):
        problems.append(f"restricted agent {agent}: preconditions not met")
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dispatch", help="JSON file with the dispatch")
    ap.add_argument("--check-agent")
    ap.add_argument("--skills", default="")
    ap.add_argument("--tools", default="")
    ap.add_argument("--tier", default="T1")
    args = ap.parse_args()
    banned = load_banned()
    if args.dispatch:
        dispatch = json.loads(Path(args.dispatch).read_text())
    else:
        # --check-agent documents the "sa.<name>" form; check() expects the
        # bare name (it builds sa.{agent}.yaml itself). Strip the prefix so
        # the documented invocation works (F-G1: previously every sa.-prefixed
        # call failed with "agent not in registry").
        agent = (args.check_agent or "").removeprefix("sa.")
        dispatch = {"agent": agent,
                    "skills": [s for s in args.skills.split(",") if s],
                    "tools": [t for t in args.tools.split(",") if t],
                    "tier": args.tier}
    problems = check(dispatch, banned)
    print(json.dumps({"pass": not problems, "problems": problems}, indent=2))
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
