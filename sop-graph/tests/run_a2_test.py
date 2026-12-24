#!/usr/bin/env python3
"""A2 pre-registered test runner.

Runs run_verifiers.py over the 10 clean packets (expect ACCEPT, i.e.
0 false passes) and the 13 seeded-violation packets (expect REJECT with
exactly the pre-registered node failing). Prints the summary and exits
0 only if: clean false-pass count == 0 AND seeded catch rate >= 80%.

Usage: run_a2_test.py [--json]
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
GRAPH_DIR = HERE.parent


def run_packet(path):
    proc = subprocess.run(
        [sys.executable, str(GRAPH_DIR / "run_verifiers.py"),
         "--packet", str(path), "--json"],
        capture_output=True, text=True)
    try:
        return json.loads(proc.stdout)
    except ValueError:
        return {"verdict": "ERROR", "nodes": {}, "stderr": proc.stderr}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    clean_rows, seeded_rows = [], []
    for path in sorted(HERE.glob("clean-*.json")):
        rep = run_packet(path)
        clean_rows.append({"packet": path.name, "verdict": rep.get("verdict"),
                           "mechanical": "%s/%s" % (rep.get("mechanical_pass"),
                                                    rep.get("mechanical_total"))})
    manifest = json.loads((HERE / "seeded-manifest.json").read_text(encoding="utf-8"))
    for entry in manifest:
        rep = run_packet(HERE / ("seeded-%s.json" % entry["id"]))
        nodes = rep.get("nodes", {})
        failed = sorted(n for n, r in nodes.items() if r.get("verdict") == "fail")
        caught = rep.get("verdict") == "REJECT" and entry["expected_fail_node"] in failed
        seeded_rows.append({"seeded": entry["id"], "base": entry["base"],
                            "expected_fail_node": entry["expected_fail_node"],
                            "failed_nodes": failed, "caught": caught,
                            "violation": entry["violation"]})

    false_passes = sum(1 for r in clean_rows if r["verdict"] != "ACCEPT")
    caught_n = sum(1 for r in seeded_rows if r["caught"])
    catch_rate = caught_n / len(seeded_rows) if seeded_rows else 0.0
    adopt = false_passes == 0 and catch_rate >= 0.80
    summary = {"clean_total": len(clean_rows), "clean_accepted": len(clean_rows) - false_passes,
               "false_passes_on_clean": false_passes,
               "seeded_total": len(seeded_rows), "seeded_caught": caught_n,
               "seeded_catch_rate": round(catch_rate, 4),
               "adoption_bar": "catch >= 80% AND 0 false passes on clean",
               "adoption_verdict": "ADOPT" if adopt else "NOT ADOPTED",
               "clean": clean_rows, "seeded": seeded_rows}
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        for r in clean_rows:
            print("CLEAN  %-18s %s (%s mechanical pass)" % (r["packet"], r["verdict"], r["mechanical"]))
        for r in seeded_rows:
            print("SEEDED %-5s base=%s expect_fail=%s failed=%s caught=%s  (%s)"
                  % (r["seeded"], r["base"], r["expected_fail_node"],
                     ",".join(r["failed_nodes"]), r["caught"], r["violation"]))
        print("false passes on clean: %d/%d" % (false_passes, len(clean_rows)))
        print("seeded catch rate: %d/%d = %.1f%%" % (caught_n, len(seeded_rows), catch_rate * 100))
        print("adoption verdict: %s (bar: >=80%% caught AND 0 false passes)"
              % summary["adoption_verdict"])
    return 0 if adopt else 1


if __name__ == "__main__":
    raise SystemExit(main())
