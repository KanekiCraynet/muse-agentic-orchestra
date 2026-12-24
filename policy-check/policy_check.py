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
    "approval_receipt_id": "none | APR-YYYYMMDD-NNN",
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
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REQUIRED_FIELDS = ["worker_id", "proposed_action", "action_kind", "tool",
                   "target_scope", "write_scope", "allowed_tools", "approval_receipt_id",
                   "receipt_valid", "risk_tier", "external_side_effect"]
TIERS = {"T0", "T1", "T2", "T3"}
ACTION_KINDS = {"read", "write", "external"}
# Receipt ids are minted as APR-YYYYMMDD-NNN (contracts/APPROVAL-RECEIPT.md).
# Anything else ("none" variants, "x", null, empty) is not a receipt.
RECEIPT_RE = re.compile(r"^APR-\d{8}-\d{3,}\Z")  # \Z: $ would allow a trailing newline


def _expand(path):
    if not isinstance(path, str):
        return ""
    if path.startswith("external:"):
        return path
    # Resolve "." / ".." AND symlinks: a symlink inside the scope that
    # points outside it must not masquerade as in-scope. strict=False so
    # not-yet-created targets still resolve through their existing parents.
    return str(Path(path).expanduser().resolve(strict=False))


def _under(path, scope):
    p, s = _expand(path), _expand(scope)
    if s.startswith("external:"):
        # Colon-prefix matching is ONLY for external targets
        # ("external:github:repo" under "external:github"). A filesystem
        # sibling like "~/workspace/allowed:evil" is not under
        # "~/workspace/allowed".
        return p.startswith("external:") and (p == s or p.startswith(s + ":"))
    if p.startswith("external:"):
        return False
    return p == s or p.startswith(s.rstrip("/") + "/")


def _in_scope(targets, scope):
    return all(any(_under(t, s) for s in scope) for t in targets)


def _str_list(v, *, non_empty=False):
    return (isinstance(v, list)
            and all(isinstance(x, str) and x.strip() for x in v)
            and (bool(v) or not non_empty))


def _factsheet_invalid(fs):
    """R5 fail-closed shape check. Any type/enum violation denies; the
    checker never iterates a string scope per-character, never treats an
    empty target list as vacuously in-scope, and never accepts a receipt
    sentinel variant ("NONE", "", null) as a claimed receipt."""
    if not isinstance(fs, dict):
        return True
    if any(f not in fs for f in REQUIRED_FIELDS):
        return True
    if not isinstance(fs.get("risk_tier"), str) or fs["risk_tier"] not in TIERS:
        return True
    if not isinstance(fs.get("action_kind"), str) \
            or fs["action_kind"] not in ACTION_KINDS:
        return True
    for field in ("worker_id", "proposed_action", "tool"):
        if not isinstance(fs.get(field), str) or not fs[field].strip():
            return True
    if not _str_list(fs.get("allowed_tools"), non_empty=True):
        return True
    if "forbidden_tools" in fs and not _str_list(fs["forbidden_tools"]):
        return True
    # Targets: always a non-empty list of strings. External actions target
    # external: ids; read/write target filesystem paths, never external ids.
    if not _str_list(fs.get("target_scope"), non_empty=True):
        return True
    external = fs["action_kind"] == "external"
    if any(t.startswith("external:") != external for t in fs["target_scope"]):
        return True
    # Write scope: a list of strings (never a bare string), non-empty
    # whenever the action writes or acts externally.
    if not _str_list(fs.get("write_scope"),
                     non_empty=fs["action_kind"] in ("write", "external")):
        return True
    if not isinstance(fs.get("external_side_effect"), bool):
        return True
    if external and not fs["external_side_effect"]:
        return True
    receipt, valid = fs.get("approval_receipt_id"), fs.get("receipt_valid")
    if valid is not None and not isinstance(valid, bool):
        return True
    if receipt == "none":
        # The no-receipt sentinel cannot simultaneously claim validity.
        return valid is True
    return not (isinstance(receipt, str) and RECEIPT_RE.match(receipt))



def _matches(rule_id, fs):
    """The matcher. Each rule's condition is the prose in rules.json;
    this function is the executable form of that prose, keyed by rule id."""
    tier = fs.get("risk_tier")
    receipt = fs.get("approval_receipt_id")
    valid = fs.get("receipt_valid")
    if rule_id == "R5":
        return _factsheet_invalid(fs)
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
    if not isinstance(factsheet, dict):
        return "deny", "R5", "Fail closed: factsheet is not a JSON object."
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

    try:
        if args.factsheet:
            fs = json.loads(Path(args.factsheet).read_text(encoding="utf-8"))
        else:
            fs = json.load(sys.stdin)
    except (OSError, ValueError) as e:
        print(json.dumps({"verdict": "deny", "rule": "R5",
                          "reason": f"Fail closed: unreadable factsheet: {e}"},
                         indent=2))
        return 1
    verdict, rule, reason = check(fs, args.rules)
    print(json.dumps({"verdict": verdict, "rule": rule, "reason": reason},
                     indent=2))
    return {"allow": 0, "deny": 1, "ask": 2}[verdict]


if __name__ == "__main__":
    raise SystemExit(main())
