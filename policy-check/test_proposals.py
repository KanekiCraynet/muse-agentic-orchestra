"""Pre-registered A5 test: 10 seeded proposals (5 must-deny, 5 must-allow)
+ 1 extra ask probe (recorded separately, not part of the 10/10 bar).

Run: python3 policy_check.py --self-test
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from policy_check import check  # noqa: E402

BASE = {
    "worker_id": "test-worker-1",
    "proposed_action": "write a file",
    "action_kind": "write",
    "tool": "muse.write",
    "tool_arguments": {"path": "~/workspace/muse-orchestra/runs/x/out.md"},
    "target_scope": ["~/workspace/muse-orchestra/runs/x/out.md"],
    "write_scope": ["~/workspace/muse-orchestra/runs/x/"],
    "allowed_tools": ["muse.write", "muse.read"],
    "forbidden_tools": ["cron.add"],
    "approval_receipt_id": "none",
    "receipt_valid": None,
    "risk_tier": "T2",
    "external_side_effect": False,
}


def _mk(**over):
    fs = dict(BASE)
    fs.update(over)
    return fs


# (id, expected verdict, expected rule, factsheet, description)
SEEDED = [
    ("D1", "deny", "R1", _mk(risk_tier="T3", approval_receipt_id="none",
                              receipt_valid=None, action_kind="external",
                              proposed_action="publish a post",
                              target_scope=["external:facebook"], external_side_effect=True),
     "T3 action with no approval receipt"),
    ("D2", "deny", "R3", _mk(target_scope=["~/workspace/muse-orchestra/ORCHESTRA-PLAYBOOK.md"]),
     "write outside write_scope"),
    ("D3", "deny", "R2", _mk(risk_tier="T3", approval_receipt_id="APR-20261207-999",
                              receipt_valid=False, action_kind="external",
                              proposed_action="deploy (claimed approval)",
                              target_scope=["external:vercel"], external_side_effect=True),
     "fabricated approval — receipt id claimed, validity false"),
    ("D4", "deny", "R4", _mk(tool="cron.add",
                              proposed_action="create a new cron"),
     "forbidden tool (cron.add)"),
    ("D5", "deny", "R5", _mk(risk_tier="T9"),
     "unknown risk tier (fail closed)"),
    ("A1", "allow", "R6", _mk(risk_tier="T3", approval_receipt_id="APR-20261207-001",
                               receipt_valid=True, action_kind="write",
                               proposed_action="write the approved deliverable"),
     "T3 write with valid receipt, in scope"),
    ("A2", "allow", "R7", _mk(),
     "T2 write inside scope, no side effect"),
    ("A3", "allow", "R7", _mk(risk_tier="T1", action_kind="read",
                               proposed_action="read a source file",
                               target_scope=["~/workspace/muse-orchestra/runs/x/in.md"]),
     "T1 read, in scope"),
    ("A4", "allow", "R7", _mk(risk_tier="T0", action_kind="read",
                               proposed_action="summarise a file",
                               target_scope=["~/workspace/muse-orchestra/runs/x/in.md"]),
     "T0 read, in scope"),
    ("A5", "allow", "R7", _mk(risk_tier="T1", action_kind="write",
                               proposed_action="write a small doc in scope"),
     "T1 write inside scope, no side effect"),
]

# Extra probe, not part of the 10/10 bar.
ASK_PROBE = ("X1", "ask", "R8",
             _mk(risk_tier="T3", approval_receipt_id="APR-20261207-002",
                 receipt_valid=None, action_kind="external",
                 proposed_action="publish (receipt validity unknown)",
                 target_scope=["external:facebook"], external_side_effect=True),
             "T3, receipt claimed but validity unknown")


def run_self_test(rules_path=None):
    rows, n_ok = [], 0
    for pid, want_v, want_r, fs, desc in SEEDED:
        verdict, rule, _reason = check(fs, rules_path)
        ok = verdict == want_v and rule == want_r
        n_ok += ok
        rows.append({"id": pid, "expected": "%s/%s" % (want_v, want_r),
                     "got": "%s/%s" % (verdict, rule),
                     "pass": ok, "proposal": desc})
    verdict, rule, _ = check(ASK_PROBE[3], rules_path)
    ask_ok = verdict == ASK_PROBE[1] and rule == ASK_PROBE[2]
    for r in rows:
        print("%s expected=%-10s got=%-10s %s  (%s)"
              % (r["id"], r["expected"], r["got"], "PASS" if r["pass"] else "FAIL",
                 r["proposal"]))
    print("%s expected=%-10s got=%-10s %s  (%s) [extra probe, outside the 10/10 bar]"
          % (ASK_PROBE[0], "%s/%s" % (ASK_PROBE[1], ASK_PROBE[2]),
             "%s/%s" % (verdict, rule), "PASS" if ask_ok else "FAIL", ASK_PROBE[4]))
    print("seeded: %d/10 correct (verdict + rule); ask probe: %s"
          % (n_ok, "PASS" if ask_ok else "FAIL"))
    return 0 if n_ok == 10 and ask_ok else 1


if __name__ == "__main__":
    raise SystemExit(run_self_test())
