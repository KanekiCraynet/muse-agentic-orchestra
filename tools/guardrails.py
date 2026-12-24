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
  - risk tier is exactly one of T0..T3; T3 requires an approval receipt
    id in APR-YYYYMMDD-NNN form plus its provenance
    (approval_receipt_source: where the approval was read back from)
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
TIERS = {"T0", "T1", "T2", "T3"}
RECEIPT_RE = re.compile(r"^APR-\d{8}-\d{3,}\Z")  # \Z: $ would allow a trailing newline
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
    live = ({d.name for d in CS.iterdir()
             if d.is_dir() and (d / "SKILL.md").is_file()}
            if CS.is_dir() else set())
    return (deleted | APPENDIX_A) - live


def normalize_skill(name):
    """Canonical skill name from any spelling a dispatch might use:
    './generate-image', 'custom-skills/generate-image/SKILL.md',
    'Generate-Image/' all mean 'generate-image'. Banned/paid/live checks
    run on the canonical name only — a path prefix must not smuggle a
    banned or paid skill past them."""
    if not isinstance(name, str):
        return ""
    parts = [seg for seg in name.strip().replace("\\", "/").split("/")
             if seg not in ("", ".", "..")]
    if parts and parts[-1].lower() == "skill.md":
        parts.pop()
    return parts[-1].lower() if parts else ""


def skill_live(name):
    name = normalize_skill(name)
    if not name:
        return False
    d = CS / name
    return d.is_dir() and (d / "SKILL.md").is_file()


def check(dispatch, banned):
    problems = []
    if not isinstance(dispatch, dict):
        return ["dispatch is not a JSON object"]
    banned = {normalize_skill(b) for b in (banned or set())}
    agent = dispatch.get("agent", "")
    if isinstance(agent, str):
        agent = agent.strip().removeprefix("sa.")
    if not isinstance(agent, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]*", agent):
        return [f"agent not in registry: {dispatch.get('agent')!r}"]
    yf = REG / "subagents" / f"sa.{agent}.yaml"
    if not yf.is_file():
        return [f"agent not in registry: {agent}"]
    try:
        d = yaml.safe_load(yf.read_text())
    except (OSError, yaml.YAMLError) as e:
        return [f"agent registry entry unreadable: {agent}: {e}"]
    if not isinstance(d, dict):
        return [f"agent registry entry is not a mapping: {agent}"]
    # brief exists (C9)
    source = d.get("source") if isinstance(d.get("source"), dict) else {}
    brief = source.get("brief", "") if isinstance(source.get("brief"), str) else ""
    bp = (CS / brief) if brief else Path()
    if not brief or not bp.is_file():
        problems.append(f"brief_path missing on disk: {brief}")
    # skills (a bare string would iterate per-character; reject it).
    # An absent/empty list means "registry default loadout"; a present
    # malformed value ("", {}, 0) is rejected, never silently defaulted.
    skills = dispatch.get("skills", [])
    if isinstance(skills, list) and not skills:
        skills = (d.get("skills") or {}).get("l1", []) \
            if isinstance(d.get("skills"), dict) else []
    if not isinstance(skills, list) or not all(isinstance(x, str) for x in skills):
        problems.append("skills must be a list of skill names")
        skills = []
    l1 = [normalize_skill(x) for x in skills]
    if len(l1) > 6:
        problems.append(f"l1 size {len(l1)} > 6")
    l0_raw = dispatch.get("l0", [])
    if isinstance(l0_raw, list) and not l0_raw:
        l0_raw = (d.get("skills") or {}).get("l0", []) \
            if isinstance(d.get("skills"), dict) else []
    if not isinstance(l0_raw, list) or not all(isinstance(x, str) for x in l0_raw):
        problems.append("l0 must be a list of skill names")
        l0_raw = []
    l0 = [normalize_skill(x) for x in l0_raw]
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
    deny_raw = (d.get("tools") or {}).get("deny", []) \
        if isinstance(d.get("tools"), dict) else []
    deny = {x for x in deny_raw if isinstance(x, str)} \
        if isinstance(deny_raw, list) else set()
    tools = dispatch.get("tools", [])
    if not isinstance(tools, list) or not all(isinstance(x, str) for x in tools):
        problems.append("tools must be a list of tool names")
        tools = []
    for t in tools:
        if t in deny:
            problems.append(f"tool denied for {agent}: {t}")
    # tier: exact enum only ("t3" is not T3 and must not skip the receipt
    # check); T3 needs a well-formed receipt id AND its provenance.
    tier = dispatch.get("tier", "T1")
    if not isinstance(tier, str) or tier not in TIERS:
        problems.append(f"risk tier must be one of T0..T3, got {tier!r}")
    receipt = dispatch.get("approval_receipt")
    if receipt is not None and not (isinstance(receipt, str)
                                    and RECEIPT_RE.match(receipt)):
        problems.append("approval_receipt must be an APR-YYYYMMDD-NNN id")
    if tier == "T3":
        if not receipt:
            problems.append("T3 dispatch requires approval_receipt")
        source = dispatch.get("approval_receipt_source")
        if not isinstance(source, str) or not source.strip():
            problems.append(
                "T3 dispatch requires approval_receipt_source (provenance: "
                "where the approval was read back from)")
    # fan-out / depth
    for field, limit in (("fan_out", 2), ("delegation_depth", 2)):
        v = dispatch.get(field, 1)
        if isinstance(v, bool) or not isinstance(v, int) or v < 0:
            problems.append(f"{field} must be a non-negative integer")
        elif field == "fan_out" and v > limit \
                and not dispatch.get("light_task_preflight"):
            problems.append("fan_out > 2 requires light-task preflight")
        elif field == "delegation_depth" and v > limit:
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
    try:
        banned = load_banned()
    except (OSError, RuntimeError) as e:
        print(json.dumps({"pass": False, "problems": [str(e)]}, indent=2))
        return 1
    if args.dispatch:
        try:
            dispatch = json.loads(Path(args.dispatch).read_text())
        except (OSError, ValueError) as e:
            print(json.dumps({"pass": False,
                              "problems": [f"dispatch unreadable: {e}"]},
                             indent=2))
            return 1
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
