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
convention: every mechanical node must carry a well-formed pointer in
`sop_evidence` — a path (optionally `:<section>`) the parent can open, or
`n/a — <reason>` for the nodes whose condition may not apply
(N6/N7/N9/N1R). A missing, empty, or garbage pointer (e.g. "x") FAILS
that node — an unverifiable pass is not a pass. ACCEPT additionally
requires the judge node N8 to carry a `judge — <note>` pointer; without
it the verdict is REJECT even when every mechanical node passes.
"""
import argparse
import importlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "verifiers"))


NA_ALLOWED = {"N6", "N7", "N9", "N1R"}
# A pointer is a path the parent can open: contains a "/" (or is a bare
# file name with an extension), optionally followed by ":<section>".
_PATH_RE = re.compile(
    r"^(~|\.|/|[\w.-]+/)[^\s:]*\.[\w]+(:.*)?$|^[\w.-]+\.[A-Za-z0-9]+(:.*)?$")


def pointer_ok(nid, pointer):
    """Form check only (graph rule: the script checks presence + form,
    the parent spot-checks resolution). Garbage like "x" is not a form."""
    if not isinstance(pointer, str):
        return False
    text = pointer.strip()
    if nid == "N8":
        return bool(re.match(r"^judge\s*[—-]\s*\S.*\Z", text))
    if text.lower().startswith("n/a"):
        if nid not in NA_ALLOWED:
            return False
        m = re.match(r"^n/a\s*[—-]\s*(.+)$", text, re.IGNORECASE)
        return bool(m and len(m.group(1).split()) >= 3)
    return bool(_PATH_RE.match(text)) and len(text) >= 3



def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--packet", required=True, help="result packet JSON")
    ap.add_argument("--graph", default=str(HERE / "spawn-review-graph.json"))
    ap.add_argument("--json", action="store_true", help="emit JSON report")
    args = ap.parse_args()

    try:
        graph = json.loads(Path(args.graph).read_text(encoding="utf-8"))
        packet = json.loads(Path(args.packet).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(json.dumps({"verdict": "REJECT", "error": f"unreadable input: {e}"}))
        return 1
    nodes = graph.get("nodes") if isinstance(graph, dict) else None
    if not isinstance(packet, dict) or not isinstance(graph, dict) \
            or not isinstance(graph.get("id"), str) or not graph["id"] \
            or not isinstance(graph.get("version"), str) or not graph["version"] \
            or not isinstance(nodes, list) or not nodes \
            or not all(isinstance(n, dict)
                       and isinstance(n.get("id"), str) and n["id"]
                       and n.get("check_kind") in ("mechanical", "judge")
                       for n in nodes):
        print(json.dumps({"verdict": "REJECT",
                          "error": "packet/graph malformed: graph needs id, "
                                   "version and non-empty nodes with "
                                   "id + check_kind"}))
        return 1
    evidence = packet.get("sop_evidence")
    if not isinstance(evidence, dict):
        evidence = {}

    results = {}
    for node in graph["nodes"]:
        nid = node["id"]
        if node["check_kind"] == "judge":
            pointer = evidence.get(nid, "")
            if pointer_ok(nid, pointer):
                results[nid] = {"verdict": "judge",
                                "reason": "judge note recorded (advisory only)",
                                "pointer": pointer}
            else:
                results[nid] = {
                    "verdict": "fail",
                    "reason": "missing/invalid judge note: N8 must carry "
                              "'judge — <note>'; ACCEPT requires it",
                    "pointer": pointer}
            continue
        try:
            mod = importlib.import_module("verify_" + nid)
            passed, reason = mod.check(packet)
        except Exception as e:  # malformed packet fields: fail, no traceback
            passed, reason = False, f"verifier error: {type(e).__name__}: {e}"
        pointer = evidence.get(nid, "")
        if not pointer_ok(nid, pointer):
            if passed:
                reason = reason + " | MISSING/invalid evidence pointer in sop_evidence"
            else:
                reason = reason + " | ALSO missing/invalid evidence pointer in sop_evidence"
            passed = False
        results[nid] = {"verdict": "pass" if passed else "fail",
                        "reason": reason, "pointer": pointer}

    mechanical = [r for n, r in results.items()
                  if n != "N8" and r["verdict"] in ("pass", "fail")]
    n_pass = sum(1 for r in mechanical if r["verdict"] == "pass")
    judge_ok = results.get("N8", {}).get("verdict") == "judge"
    verdict = "ACCEPT" if (mechanical and n_pass == len(mechanical)
                           and judge_ok) else "REJECT"
    report = {"packet": packet.get("result_id"),
              "graph": graph["id"], "graph_version": graph["version"],
              "verdict": verdict,
              "mechanical_pass": n_pass, "mechanical_total": len(mechanical),
              "judge_note_present": judge_ok,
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
