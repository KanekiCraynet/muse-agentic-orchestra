#!/usr/bin/env python3
"""Resume-run state inspector (Blueprint v2, decision 7 — checkpoint/resume).

Reads a run directory (runs/YYYY/MM/<task-id>/) and reports what is done,
what is next, and whether the run is resumable. This is a STATE INSPECTOR,
not an auto-resume: it never re-spawns agents or re-runs work. The
coordinator decides the next step from the report.

A run is resumable when: TASK-CONTRACT.md exists, the tracker (if any) is
parseable, and the last checkpoint is a completed stage (not a half-written
artifact). Half-written artifacts are listed as blockers.

Usage: python3 resume_run.py <run-dir>
Exit 0 = resumable (or complete), 1 = not resumable / blocker found.
"""
import json
import sys
from pathlib import Path

EXPECTED_ARTIFACTS = ["TASK-CONTRACT.md", "DELTA.md", "build-report.json"]


def inspect(run_dir):
    run = Path(run_dir)
    report = {"run": str(run), "exists": run.is_dir(), "resumable": False,
              "complete": False, "blockers": [], "done": [], "next": None,
              "files": []}
    if not run.is_dir():
        report["blockers"].append(f"run dir missing: {run}")
        return report
    for f in sorted(run.iterdir()):
        if f.is_file():
            report["files"].append(f.name)
    if not (run / "TASK-CONTRACT.md").is_file():
        report["blockers"].append("TASK-CONTRACT.md missing — cannot resume without a contract")
        return report
    report["done"].append("contract present")
    # tracker (JSON or MD) if present
    tracker = run / "tracker.json"
    if tracker.is_file():
        try:
            t = json.loads(tracker.read_text())
            report["done"].append(f"tracker: stage {t.get('stage')} / {t.get('stages')}")
            report["next"] = t.get("next")
        except Exception as e:
            report["blockers"].append(f"tracker.json unparseable: {e}")
    # half-written artifacts: zero-byte files or .tmp leftovers
    for f in run.iterdir():
        if f.is_file() and f.stat().st_size == 0:
            report["blockers"].append(f"zero-byte artifact: {f.name}")
        if f.suffix == ".tmp":
            report["blockers"].append(f"leftover temp file: {f.name}")
    # redacted logs present?
    logs = list(run.glob("*.log")) + list((run / "logs").glob("*.log")) if (run / "logs").is_dir() else list(run.glob("*.log"))
    report["log_files"] = len(logs)
    if not report["blockers"]:
        report["resumable"] = True
    if (run / "RESULT-CONTRACT.md").is_file():
        report["complete"] = True
        report["next"] = None
    elif report["next"] is None:
        report["next"] = "resume from the last completed stage in the tracker / DELTA.md"
    return report


def main():
    if len(sys.argv) < 2:
        print("usage: resume_run.py <run-dir>", file=sys.stderr)
        return 2
    rep = inspect(sys.argv[1])
    print(json.dumps(rep, indent=2))
    return 0 if rep["resumable"] or rep["complete"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
