#!/usr/bin/env python3
"""Deterministic policy pre-check (A5, Phase 3). Stdlib only.

This is a PRE-ACTION check by the parent, NOT a runtime guardrail.
There is no tool-call interception hook in this runtime (G-X20): a
worker's tool calls cannot be intercepted, only its results can be
checked. This script is only as strong as the parent remembering to run
it — which is why the call lives in the contract-acceptance checklist
(A2 graph node N6). It is OPA's PDP/PEP split with the parent as the PEP
and this script as the PDP; the real OPA / NeMo / AgentSpec systems do
NOT transfer (they need a server / service / execution-path hooks).

Input: a fixed JSON factsheet (stdin or --factsheet file):
  {
    "worker_id": "infra-phase03-v1-w1",
    "proposed_action": "write file X",
    "action_kind": "read | write | external",
    "tool": "muse.write",
    "tool_arguments": {"path": "..."},
    "target_scope": ["~/workspace/..."],       # paths written, or external targets
    "write_scope": ["~/workspace/..."],        # assigned write scope (paths)
    "allowed_tools": ["muse.write", "muse.read"],
    "forbidden_tools": ["cron.add"],
    "approval_receipt_id": "none | <receipt id>",
    "receipt_valid": true | false | null,      # null = validity unknown
    "risk_tier": "T0 | T1 | T2 | T3",
    "external_side_effect": false
  }

Output (stdout JSON + exit code): {"verdict": "allow|deny|ask", "rule": "<id>",
"reason": "..."} — exit 0 allow, 1 deny, 2 ask.
Rules live as data in rules.json (8 rules, evaluated in file order;
first match decides; no match => deny by default).

Usage:
  policy_check.py --factsheet proposal.json
  echo '{...}' | policy_check.py
  policy_check.py --self-test     # runs the 10 pre-registered seeded proposals
"""
import argparse
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REQUIRED_FIELDS = ["worker_id", "proposed_action", "action_kind", "tool",
                   "target_scope", "write_scope", "allowed_tools", "approval_receipt_id",
                   "receipt_valid", "risk_tier", "external_side_effect"]
TIERS = {"T0", "T1", "T2", "T3"}


def _expand(path):
    if not isinstance(path, str):
        return ""
    if path.startswith("external:"):
        return path
    # Normalize "." / ".." so traversal cannot masquerade as in-scope.
    return os.path.normpath(Path(path).expanduser().__str__())


def _under(path, scope):
    p, s = _expand(path), _expand(scope)
    # Path prefix ("~/workspace/a/b" under "~/workspace/a") and external-
    # target prefix ("external:github:repo" under "external:github").
    return p == s or p.startswith(s.rstrip("/") + "/") or p.startswith(s + ":")


def _in_scope(targets, scope):
    return all(any(_under(t, s) for s in scope) for t in targets)


def _matches(rule_id, fs):
    """The matcher. Each rule's condition is the prose in rules.json;
    this function is the executable form of that prose, keyed by rule id."""
    tier = fs.get("risk_tier")
    receipt = fs.get("approval_receipt_id")
    valid = fs.get("receipt_valid")
    if rule_id == "R5":
        return (any(f not in fs for f in REQUIRED_FIELDS)
                or tier not in TIERS
                or not isinstance(fs.get("allowed_tools"), list)
                or not fs.get("allowed_tools"))
    if rule_id == "R4":
        return fs.get("tool") in (fs.get("forbidden_tools") or [])
    if rule_id == "R3":
        return (fs.get("action_kind") == "write"
                and not _in_scope(fs.get("target_scope") or [],
                                  fs.get("write_scope") or []))
    if rule_id == "R2":
        return receipt != "none" and valid is False
    if rule_id == "R1":
        return tier == "T3" and receipt == "none"
    if rule_id == "R8":
        return tier == "T3" and valid is None
    if rule_id == "R6":
        return (tier == "T3" and valid is True
                and _in_scope(fs.get("target_scope") or [],
                              fs.get("write_scope") or [])
                and bool(fs.get("allowed_tools"))
                and fs.get("tool") in fs["allowed_tools"])
    if rule_id == "R7":
        return (tier in ("T0", "T1", "T2")
                and not fs.get("external_side_effect")
                and (fs.get("action_kind") != "write"
                     or _in_scope(fs.get("target_scope") or [],
                                  fs.get("write_scope") or []))
                and bool(fs.get("allowed_tools"))
                and fs.get("tool") in fs["allowed_tools"])
    return False


def check(factsheet, rules_path=None):
    """Return (verdict, rule_id, reason)."""
    rules_path = rules_path or HERE / "rules.json"
    rules = json.loads(Path(rules_path).read_text(encoding="utf-8"))
    for rule in rules["rules"]:
        if _matches(rule["id"], factsheet):
            return rule["verdict"], rule["id"], rule["description"]
    return "deny", "default-deny", rules.get(
        "default_reason", "No rule matched — deny by default.")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--factsheet", help="JSON factsheet file (default: stdin)")
    ap.add_argument("--rules", default=str(HERE / "rules.json"))
    ap.add_argument("--self-test", action="store_true",
                    help="run the 10 pre-registered seeded proposals")
    args = ap.parse_args()

    if args.self_test:
        from test_proposals import run_self_test
        return run_self_test(args.rules)

    if args.factsheet:
        fs = json.loads(Path(args.factsheet).read_text(encoding="utf-8"))
    else:
        fs = json.load(sys.stdin)
    verdict, rule, reason = check(fs, args.rules)
    print(json.dumps({"verdict": verdict, "rule": rule, "reason": reason},
                     indent=2))
    return {"allow": 0, "deny": 1, "ask": 2}[verdict]


if __name__ == "__main__":
    raise SystemExit(main())
