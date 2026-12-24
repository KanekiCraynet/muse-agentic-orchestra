#!/usr/bin/env python3
"""Run the spawn-review SOP graph verifiers over one result packet.

Usage:
  run_verifiers.py --packet <packet.json> [--graph spawn-review-graph.json]
  run_verifiers.py --packet <packet.json> --json   # machine-readable output

A packet is the structured transcription of a worker's result contract
(see README.md for the packet schema). The parent runs this BEFORE
accepting a result. Exit 0 = all mechanical nodes pass; exit 1 = at
least one mechanical node fails (REJECT); node N8 is judge-only and is
reported, never scored.

Besides the per-node verifier, the runner enforces the evidence-pointer
convention: every mechanical node must carry a non-empty pointer in
`sop_evidence`. A missing/empty pointer FAILS that node — an
unverifiable pass is not a pass.
"""
import argparse
import importlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "verifiers"))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--packet", required=True, help="result packet JSON")
    ap.add_argument("--graph", default=str(HERE / "spawn-review-graph.json"))
    ap.add_argument("--json", action="store_true", help="emit JSON report")
    args = ap.parse_args()

    graph = json.loads(Path(args.graph).read_text(encoding="utf-8"))
    packet = json.loads(Path(args.packet).read_text(encoding="utf-8"))
    evidence = packet.get("sop_evidence") or {}

    results = {}
    for node in graph["nodes"]:
        nid = node["id"]
        if node["check_kind"] == "judge":
            results[nid] = {"verdict": "judge",
                            "reason": "no mechanical check; parent judge note required",
                            "pointer": evidence.get(nid, "")}
            continue
        mod = importlib.import_module("verify_" + nid)
        passed, reason = mod.check(packet)
        pointer = evidence.get(nid, "")
        if not isinstance(pointer, str) or not pointer.strip():
            if passed:
                reason = reason + " | MISSING evidence pointer in sop_evidence"
            else:
                reason = reason + " | ALSO missing evidence pointer in sop_evidence"
            passed = False
        results[nid] = {"verdict": "pass" if passed else "fail",
                        "reason": reason, "pointer": pointer}

    mechanical = [r for n, r in results.items() if r["verdict"] in ("pass", "fail")]
    n_pass = sum(1 for r in mechanical if r["verdict"] == "pass")
    verdict = "ACCEPT" if n_pass == len(mechanical) else "REJECT"
    report = {"packet": packet.get("result_id"),
              "graph": graph["id"], "graph_version": graph["version"],
              "verdict": verdict,
              "mechanical_pass": n_pass, "mechanical_total": len(mechanical),
              "nodes": results}
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print("packet: %s  graph: %s v%s" % (report["packet"], report["graph"],
                                             report["graph_version"]))
        for nid in sorted(results):
            r = results[nid]
            print("  %s %-6s %s" % (nid, r["verdict"].upper(), r["reason"]))
        print("verdict: %s (%d/%d mechanical pass)" % (verdict, n_pass, len(mechanical)))
    return 0 if verdict == "ACCEPT" else 1


if __name__ == "__main__":
    raise SystemExit(main())
