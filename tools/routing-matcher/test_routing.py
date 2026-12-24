#!/usr/bin/env python3
"""Combined routing test (RTC + holdout) — orchestra-p4-fix-round3-v1.

Same lexical semantics as P4-A run_p4a.py (canonical matcher from
tools/routing-matcher/routing_matcher.py), plus:
- reads orchestration_support.triggers as domain "orchestra-maintenance"
  (P4-A's matcher only reads routing.* — that gap is itself a finding);
- --normalize: accepted for compatibility; the round-2 matcher always
  normalises ("_" and "-" -> " "), so the flag is now a no-op.

Usage:
    python3 test_routing.py [--routing PATH] [--normalize] [--out STEM]
Defaults: live domain-routing.yaml, no normalisation, writes
routing-combined.json + routing-combined.md into the round's holdout/ dir.

Exit 0 only if ALL cases pass; otherwise 1.
"""
import argparse
import json
import os
import sys


HERE = os.path.dirname(os.path.abspath(__file__))
ORCH = os.path.expanduser("~/workspace/muse-orchestra")
# Combined set = RTC + the round's holdout.jsonl (holdout v1 copy, as in
# round 2); results go to the round's run dir, not next to this script.
RUNDIR = os.environ.get("ORCHESTRA_ROUND_DIR") or os.path.join(
    ORCH, "runs/2026/12/orchestra-p4-fix-round3-v1")

ap = argparse.ArgumentParser()
ap.add_argument("--routing", default=os.path.join(ORCH, "config/domain-routing.yaml"))
ap.add_argument("--normalize", action="store_true",
                help="replace '_' with ' ' in triggers before matching")
ap.add_argument("--out", default=os.path.join(RUNDIR, "holdout/routing-combined"))
args = ap.parse_args()

sets = [
    ("RTC", os.path.join(ORCH, "evaluations/routing-test-cases.jsonl")),
    ("HOLDOUT", os.path.join(RUNDIR, "holdout/holdout.jsonl")),
]
# --- matcher: CANONICAL, imported from tools/routing-matcher/ -----------
# Round 3 decision (TRIGGER-ROUND3-DESIGN.md §5): one matcher copy in
# routing_matcher.py next to this script; semantics are round 2's.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from routing_matcher import (  # noqa: E402
    hits_for, load_triggers, tokens,
)

trig = load_triggers(args.routing)

all_rows = []
multi_hit = []
for set_name, path in sets:
    with open(path) as f:
        cases = [json.loads(line) for line in f if line.strip()]
    for c in cases:
        tid = c["task_id"]
        text_tokens = tokens(c["task_text"])
        exp = c.get("expected_domain")
        hits = hits_for(trig, text_tokens)
        if exp is None or exp == "general_bench":
            ok = len(hits) == 0
            detail = f"expected no squad triggers; hits={hits if hits else '{}'}"
        else:
            ok = exp in hits
            detail = f"expected={exp}; hits={hits if hits else '{}'}"
        if len(hits) > 1:
            multi_hit.append(tid)
        all_rows.append({"set": set_name, "task_id": tid, "passed": bool(ok),
                         "detail": detail})
        print(("PASS " if ok else "FAIL ") + f"{set_name} {tid}" + " — " + detail)

summary = {}
for set_name, _ in sets:
    rows = [r for r in all_rows if r["set"] == set_name]
    summary[set_name] = {"total": len(rows),
                         "passed": sum(1 for r in rows if r["passed"])}
summary["ALL"] = {"total": len(all_rows),
                  "passed": sum(1 for r in all_rows if r["passed"])}
summary["multi_hit_cases"] = multi_hit
print(f"\nRTC: {summary['RTC']['passed']}/{summary['RTC']['total']}  "
      f"HOLDOUT: {summary['HOLDOUT']['passed']}/{summary['HOLDOUT']['total']}  "
      f"ALL: {summary['ALL']['passed']}/{summary['ALL']['total']}")
print(f"Multi-hit cases (expected domain fires AND another domain fires): {multi_hit if multi_hit else 'none'}")
with open(args.out + ".json", "w") as f:
    json.dump({"routing": args.routing, "normalize": args.normalize,
               "cases": all_rows, "summary": summary}, f, indent=2, ensure_ascii=False)
with open(args.out + ".md", "w") as f:
    f.write("# Combined routing results\n\n")
    f.write(f"Routing file: `{args.routing}` — normalize={args.normalize}\n\n")
    f.write(f"**RTC: {summary['RTC']['passed']}/{summary['RTC']['total']} · "
            f"HOLDOUT: {summary['HOLDOUT']['passed']}/{summary['HOLDOUT']['total']} · "
            f"ALL: {summary['ALL']['passed']}/{summary['ALL']['total']}**\n\n")
    f.write(f"Multi-hit cases: {multi_hit if multi_hit else 'none'}\n\n")
    f.write("| Set | Case | Result | Detail |\n|---|---|---|---|\n")
    for r in all_rows:
        f.write(f"| {r['set']} | {r['task_id']} | {'PASS' if r['passed'] else 'FAIL'} | {r['detail']} |\n")
print("wrote", args.out + ".json", "and", args.out + ".md")
sys.exit(0 if summary["ALL"]["passed"] == summary["ALL"]["total"] else 1)
