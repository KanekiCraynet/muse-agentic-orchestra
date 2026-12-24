#!/usr/bin/env python3
"""Lint/check for the Agentic Orchestra registries — S2, 2026-12-07.

Checks, stdlib only, read-only (never modifies the registries):
  - every path in agent-registry.json, agent-reference-registry.json,
    skill-registry.json and tool-registry.json exists on disk;
  - every agent record has the required blueprint §5.2 fields;
  - every skill record points at a live SKILL.md;
  - every connector record has a doc path that exists;
  - registry counts match their record lists; agent_ids / skill names unique;
  - skill-routing-map.yaml exists at its canonical location and the
    custom-skills/ copy is a symlink to it (no second copy to drift).

Usage:
  python3 lint-registries.py [--config DIR] [--require-machine-registries]
Exit 0 iff zero failures; otherwise exit 1 and print a per-item failure list.

agent-registry.json, skill-registry.json and tool-registry.json are
machine registries: generated inventories of one live VM (agent briefs,
skills and connector docs on that disk), deliberately not shipped in the
public repo (playbook: while they do not exist, live disk is the source of
truth). When absent they are reported as SKIP, never silently passed, and
when present they are validated in full. --require-machine-registries
turns an absent machine registry into a failure (live-VM strict mode).
agent-reference-registry.json ships in the repo and is always required.

Expected counts (2026-12-07 snapshot): 289 agents (284 briefs + 5 personas),
21 supporting docs, 3426 skills, 224 connectors, 18 map routes. EXPECTED is
enforced: a registry that shrinks together with its declared count still
fails until EXPECTED is deliberately updated in the same change.
Malformed registries (invalid JSON, JSON that is not an object, non-object
records) are structured failures, never tracebacks. Record paths expand
~/ and resolve relative paths against $HOME (the registries store
home-relative paths like workspace/custom-skills/...), never against the
caller's CWD.
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_CONFIG = HERE

AGENT_REQUIRED = [
    "agent_id", "agent_type", "brief_path", "domain", "capabilities",
    "triggers", "allowed_actions", "forbidden_actions", "write_scope",
    "max_delegation_depth", "requires_human_approval_for",
]
SKILL_REQUIRED = ["name", "path", "description", "teams", "consolidated"]
CONNECTOR_REQUIRED = ["name", "doc_path", "type", "verified_status", "last_check"]

EXPECTED = {
    "agent-registry.json": 289,
    "agent-reference-registry.json": 21,
    "skill-registry.json": 3426,
    "tool-registry.json": 224,
}


def resolve_path(path):
    """Expand ~/ and anchor relative paths at $HOME, not the CWD."""
    p = Path(path).expanduser()
    return p if p.is_absolute() else Path.home() / p


MACHINE_REGISTRIES = ("agent-registry.json", "skill-registry.json",
                      "tool-registry.json")


def load(config, name, failures, skips=None, required=True):
    p = config / name
    if not p.is_file():
        if required:
            failures.append(f"{name}: registry file missing: {p}")
        elif skips is not None:
            skips.append(f"{name}: machine registry not in this checkout "
                         "(generated on the live VM, not shipped in the "
                         "repo); pass --require-machine-registries to "
                         "make its absence a failure")
        return None
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeDecodeError) as exc:
        failures.append(f"{name}: invalid JSON: {exc}")
        return None
    if not isinstance(data, dict):
        failures.append(f"{name}: registry JSON is not an object "
                        f"(got {type(data).__name__})")
        return None
    return data


def check_records(data, name, key, required, path_field, failures):
    if not isinstance(data, dict):
        failures.append(f"{name}: registry JSON is not an object "
                        f"(got {type(data).__name__})")
        return []
    records = data.get(key)
    if not isinstance(records, list):
        failures.append(f"{name}: missing or non-list '{key}'")
        return []
    if data.get("count") != len(records):
        failures.append(
            f"{name}: declared count {data.get('count')} != records {len(records)}")
    expected = EXPECTED.get(name)
    if expected is not None and len(records) != expected:
        failures.append(
            f"{name}: {len(records)} records != expected {expected} "
            "(registry shrank/grew without updating EXPECTED)")
    seen = set()
    id_field = "agent_id" if "agent" in name else "name"
    for i, rec in enumerate(records):
        if not isinstance(rec, dict):
            failures.append(f"{name}: record #{i} is not an object")
            continue
        rid = rec.get(id_field, f"#{i}")
        if not isinstance(rid, str):
            failures.append(f"{name}: record #{i}: {id_field} is not a string")
            rid = f"#{i}"
        if rid in seen:
            failures.append(f"{name}: duplicate {id_field} '{rid}'")
        seen.add(rid)
        for field in required:
            if field not in rec:
                failures.append(f"{name}: {rid}: missing required field '{field}'")
        path = rec.get(path_field)
        if path_field and path:
            if not isinstance(path, str) or not resolve_path(path).is_file():
                failures.append(f"{name}: {rid}: path missing on disk: {path}")
        elif path_field:
            failures.append(f"{name}: {rid}: no '{path_field}' value")
    # Callers iterate the result with rec.get(...): hand back dicts only,
    # non-object records already recorded as failures above.
    return [rec for rec in records if isinstance(rec, dict)]


def main():
    parser = argparse.ArgumentParser(description="Lint the orchestra registries.")
    parser.add_argument("--config", default=str(DEFAULT_CONFIG),
                        help="config dir holding the registry JSONs")
    parser.add_argument("--require-machine-registries", action="store_true",
                        help="fail when a machine registry "
                             "(agent/skill/tool) is absent instead of "
                             "skipping it; use on the live VM")
    args = parser.parse_args()
    # --config is a caller-supplied CLI path: expand ~/ but keep relative
    # paths CWD-relative (only record paths anchor at $HOME).
    config = Path(args.config).expanduser()
    failures = []
    skips = []
    machine_required = args.require_machine_registries

    agents = load(config, "agent-registry.json", failures, skips,
                  required=machine_required)
    if agents is not None:
        recs = check_records(agents, "agent-registry.json", "records",
                             AGENT_REQUIRED, "brief_path", failures)
        for rec in recs:
            if rec.get("agent_type") not in ("spawnable_brief", "persona_profile"):
                failures.append(f"agent-registry.json: {rec.get('agent_id')}: "
                                f"bad agent_type {rec.get('agent_type')!r}")
            if rec.get("max_delegation_depth") not in (0, 1):
                failures.append(f"agent-registry.json: {rec.get('agent_id')}: "
                                f"max_delegation_depth must be 0 or 1, "
                                f"got {rec.get('max_delegation_depth')!r}")
            if rec.get("agent_type") == "persona_profile":
                status = rec.get("spawn_mechanism_status")
                if status == "NEEDS_VALIDATION":
                    pass
                elif status == "VALIDATED" and rec.get("spawn_validation"):
                    pass
                else:
                    failures.append(f"agent-registry.json: {rec.get('agent_id')}: "
                                    "persona spawn_mechanism_status must be "
                                    "NEEDS_VALIDATION, or VALIDATED with a "
                                    "spawn_validation evidence block; got "
                                    f"{status!r}")
            if rec.get("classification") == "unclassified":
                failures.append(f"agent-registry.json: {rec.get('agent_id')}: "
                                "unclassified (empty capabilities/triggers)")

    ref = load(config, "agent-reference-registry.json", failures)
    if ref is not None:
        recs = check_records(ref, "agent-reference-registry.json", "records",
                             ["agent_id", "agent_type", "brief_path", "purpose"],
                             "brief_path", failures)
        for rec in recs:
            if rec.get("agent_type") != "supporting_doc":
                failures.append(f"agent-reference-registry.json: {rec.get('agent_id')}: "
                                f"bad agent_type {rec.get('agent_type')!r}")
            if rec.get("never_spawn") is not True:
                failures.append(f"agent-reference-registry.json: {rec.get('agent_id')}: "
                                "never_spawn must be true")

    skills = load(config, "skill-registry.json", failures, skips,
                  required=machine_required)
    if skills is not None:
        recs = check_records(skills, "skill-registry.json", "records",
                             SKILL_REQUIRED, "path", failures)
        for rec in recs:
            if not str(rec.get("path", "")).endswith("SKILL.md"):
                failures.append(f"skill-registry.json: {rec.get('name')}: "
                                f"path is not a SKILL.md: {rec.get('path')}")

    tools = load(config, "tool-registry.json", failures, skips,
                  required=machine_required)
    if tools is not None:
        conns = tools.get("connectors")
        if not isinstance(conns, list):
            failures.append("tool-registry.json: missing or non-list 'connectors'")
        else:
            if tools.get("count") != len(conns):
                failures.append(f"tool-registry.json: declared count "
                                f"{tools.get('count')} != connectors {len(conns)}")
            if len(conns) != EXPECTED["tool-registry.json"]:
                failures.append(f"tool-registry.json: {len(conns)} connectors "
                                f"!= expected {EXPECTED['tool-registry.json']} "
                                "(registry shrank/grew without updating EXPECTED)")
            seen = set()
            for conn in conns:
                if not isinstance(conn, dict):
                    failures.append("tool-registry.json: connector record "
                                    "is not an object")
                    continue
                name = conn.get("name", "?")
                if not isinstance(name, str):
                    failures.append("tool-registry.json: connector name "
                                    "is not a string")
                    name = "?"
                if name in seen:
                    failures.append(f"tool-registry.json: duplicate connector '{name}'")
                seen.add(name)
                for field in CONNECTOR_REQUIRED:
                    if field not in conn:
                        failures.append(f"tool-registry.json: {name}: "
                                        f"missing required field '{field}'")
                doc = conn.get("doc_path")
                if doc and (not isinstance(doc, str)
                            or not resolve_path(doc).is_file()):
                    failures.append(f"tool-registry.json: {name}: doc missing: {doc}")
                if conn.get("verified_status") not in (
                        "verified", "degraded", "unverified"):
                    failures.append(f"tool-registry.json: {name}: bad "
                                    f"verified_status {conn.get('verified_status')!r}")
        if not isinstance(tools.get("tool_namespaces"), list) or \
                len(tools.get("tool_namespaces", [])) != 25:
            failures.append("tool-registry.json: tool_namespaces must list 25 namespaces")

    # Routing map: one canonical copy, symlink at the old location.
    legacy = Path.home() / "workspace" / "custom-skills" / "skill-routing-map.yaml"
    check_routing_map(config, legacy, failures)

    for s in skips:
        print(f"SKIP: {s}")
    if failures:
        print(f"FAIL: {len(failures)} failure(s)")
        for f in failures:
            print(f"  - {f}")
        return 1
    if skips:
        print(f"PASS: shipped registries valid (0 failures, "
              f"{len(skips)} machine registries skipped)")
    else:
        print("PASS: all registries valid (0 failures)")
    return 0


def check_routing_map(config, legacy, failures):
    """Canonical routing map in config/; the legacy custom-skills/ path
    must be a symlink, never a second real copy. The symlink normally
    points at the live VM's canonical copy, so when lint runs from a
    replica checkout it resolves to a different path than this config/;
    that is accepted only while the two files are byte-identical, so any
    drift between replica and live still fails."""
    canonical = config / "skill-routing-map.yaml"
    if not canonical.is_file():
        failures.append(f"skill-routing-map.yaml: canonical file missing: {canonical}")
        return
    if legacy.is_symlink():
        target = legacy.resolve()
        if target == canonical.resolve():
            return
        if target.name != "skill-routing-map.yaml" or not target.is_file():
            failures.append(f"skill-routing-map.yaml: legacy symlink points at "
                            f"{target}, not {canonical}")
        elif target.read_bytes() != canonical.read_bytes():
            failures.append(f"skill-routing-map.yaml: legacy symlink target "
                            f"{target} has drifted from {canonical}")
    elif legacy.exists():
        failures.append("skill-routing-map.yaml: legacy copy at custom-skills/ is a "
                        "real file, not a symlink — two copies can drift")


if __name__ == "__main__":
    sys.exit(main())
