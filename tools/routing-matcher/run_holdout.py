#!/usr/bin/env python3
"""Holdout routing test — orchestra-p4-fix-round3-v1 (9 Dec 2026).

Runs the CANONICAL lexical matcher (tools/routing-matcher/routing_matcher.py)
against a holdout set. No local copy of the matcher lives in this file.
Winner per case is most-hits-wins (diagnostic; headline checks keep
their membership semantics).

Usage:
    python3 run_holdout.py [--routing PATH] [--cases PATH] [--out PATH]
Defaults: live domain-routing.yaml, the round's holdout-v3.jsonl,
writes holdout-v3-results.json + .md into the round's holdout/ dir
(or --out stem). Pass --cases/--out explicitly for v1/v2.

Exit 0 only if ALL cases pass; otherwise 1 (a finding, not a crash).
"""
import argparse
import json
import os
import sys


HERE = os.path.dirname(os.path.abspath(__file__))
ORCH = os.path.expanduser("~/workspace/muse-orchestra")
# Results live in the round's run dir, not next to this canonical script.
# A future round points RUNDIR at its own run dir (or sets
# ORCHESTRA_ROUND_DIR); the matcher itself never moves.
RUNDIR = os.environ.get("ORCHESTRA_ROUND_DIR") or os.path.join(
    ORCH, "runs/2026/12/orchestra-p4-fix-round3-v1")

ap = argparse.ArgumentParser()
ap.add_argument("--routing", default=os.path.join(ORCH, "config/domain-routing.yaml"))
ap.add_argument("--cases", default=os.path.join(RUNDIR, "holdout/holdout-v3.jsonl"))
ap.add_argument("--out", default=os.path.join(RUNDIR, "holdout/holdout-v3-results"))
args = ap.parse_args()

with open(args.cases) as f:
    cases = [json.loads(line) for line in f if line.strip()]
# --- matcher: CANONICAL, imported from tools/routing-matcher/ -----------
# Round 3 decision (TRIGGER-ROUND3-DESIGN.md §5): one matcher copy in
# routing_matcher.py next to this script; semantics are round 2's.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from routing_matcher import (  # noqa: E402
    hits_for, load_triggers, tokens, winner_of,
)

trig = load_triggers(args.routing)

winner_mismatch = []

rows = []
for c in cases:
    tid = c["task_id"]
    text_tokens = tokens(c["task_text"])
    exp = c.get("expected_domain")
    hits = hits_for(trig, text_tokens)
    win, tie = winner_of(hits)
    win_note = f"; winner={win if win else ('TIE ' + str(sorted(hits)) if tie else 'none')}"
    if exp not in (None, "general_bench") and win is not None and win != exp:
        winner_mismatch.append(tid)
        win_note += " (WINNER-MISMATCH)"
    if exp is None or exp == "general_bench":
        ok = len(hits) == 0
        detail = f"expected no squad triggers; hits={hits if hits else '{}'}{win_note}"
    else:
        ok = exp in hits
        detail = f"expected={exp}; hits={hits if hits else '{}'}{win_note}"
    rows.append({"task_id": tid, "passed": bool(ok), "detail": detail})
    print(("PASS " if ok else "FAIL ") + tid + " — " + detail)

passed = sum(1 for r in rows if r["passed"])
print(f"\nHoldout: {passed}/{len(rows)} passed")
print(f"Winner mismatches (winner exists and != expected domain): {winner_mismatch if winner_mismatch else 'none'}")
with open(args.out + ".json", "w") as f:
    json.dump({"cases": rows, "summary": {"total": len(rows), "passed": passed,
              "failed": len(rows) - passed, "winner_mismatch": winner_mismatch}}, f, indent=2, ensure_ascii=False)
with open(args.out + ".md", "w") as f:
    f.write("# Holdout routing results\n\n")
    f.write(f"**{passed}/{len(rows)} passed.** Routing file: `{args.routing}`\n\n")
    f.write("| Case | Result | Detail |\n|---|---|---|\n")
    for r in rows:
        f.write(f"| {r['task_id']} | {'PASS' if r['passed'] else 'FAIL'} | {r['detail']} |\n")
print("wrote", args.out + ".json", "and", args.out + ".md")
sys.exit(0 if passed == len(rows) else 1)
