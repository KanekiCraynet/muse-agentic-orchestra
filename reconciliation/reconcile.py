#!/usr/bin/env python3
"""B3/B8 — weekly bounded-drift reconciliation job (Phase 2, roadmap §4).

What it does (and does NOT do):
  (a) sha256 manifest diff of the canonical inventory/config files against
      live disk (manifest: inventory-manifest.json, same directory);
  (b) live-count diffs — mem0 count, cron count, Linear issue count,
      Calendar deadline count, and the B2 decision-log replay count —
      each supplied by the calling agent (a script cannot call the
      connector/tool CLIs) via --live-counts, compared against
      count-snapshot.json;
  (c) reports a NUMBER (N files changed / N records missing) with a hard
      bound: undetected drift <= 7 days (the weekly host cron's interval).

Drifted items are REPORTED, never auto-"fixed". Nothing in this script
writes to a watched file except --update-snapshot, which advances the
count watermark — and only AFTER the report for that run has been
written (watermark-advanced-last, ref-16).

Watcher discipline without a daemon (B8):
  - debounce-equivalent: a file whose mtime is < SETTLE_SECONDS old is
    reported as "unsettled", not as drift — only settled changes count.
  - pre-check-before-act: the manifest and snapshot are parsed and
    validated BEFORE any comparison runs (the `nginx -t` pattern); a
    malformed manifest/snapshot is a check error (exit 2), never a
    silent pass.
  - timeout + captured output: the replay.py subprocess runs under a
    timeout and its stdout/stderr are captured; a timeout/failure is
    reported as "check-failed", not as drift and not as clean.

System-made vs user/parent-made changes: for every changed file the
script searches the B2 decision log (decisions.jsonl) for events whose
text mentions the file path. A match with actor
`system-proactive-pipeline` classifies the change as SYSTEM-MADE (the
proactive pipeline can mutate scheduled tasks — roadmap §1.4); a match
with actor `user`/`parent` classifies it as EXPLAINED (log seq cited);
no match classifies it as UNEXPLAINED. The classification is a report
field only — the parent judges it; nothing is auto-accepted.

Delete rule (ref-17): every sync states how deletes are handled. Here:
a file present in the manifest but absent on disk is reported as
MISSING; a live count LOWER than the snapshot is reported as N RECORDS
MISSING with exact numbers. The decision log is the tombstone record —
a count drop with no matching retract/decision event in the log is
reported as UNEXPLAINED LOSS. A count HIGHER than the snapshot is
reported as N RECORDS ADDED (also a discrepancy until the snapshot is
advanced, because an unrecorded addition is drift too).

Usage (run by the host cron agent, config-validate-weekly):
  reconcile.py --check [--live-counts '{"mem0_count":116,...}']
                   [--report PATH]
  reconcile.py --check --live-counts ... --update-snapshot [--report PATH]
                   # check first, report written, snapshot advanced LAST
  reconcile.py --init-manifest [--manifest PATH]
                   # rebuild inventory-manifest.json after a LEGITIMATE edit
                   # (re-hash is part of the edit procedure, not a chore)
  reconcile.py --init-snapshot --live-counts ... [--snapshot PATH]
                   # first-time snapshot creation

Exit codes: 0 = zero drift; 1 = drift found (reported); 2 = check error.
Environment: RECONCILE_HOME overrides $HOME (scratch tests only).
Stdlib only; no new dependencies.
"""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

HOME = Path(os.environ.get("RECONCILE_HOME", Path.home()))
RECON_DIR = HOME / "workspace" / "muse-orchestra" / "reconciliation"
DEFAULT_MANIFEST = RECON_DIR / "inventory-manifest.json"
DEFAULT_SNAPSHOT = RECON_DIR / "count-snapshot.json"
DEFAULT_LOG = HOME / "workspace" / "muse-orchestra" / "decision-log" / "decisions.jsonl"
DEFAULT_REPLAY = HOME / "workspace" / "muse-orchestra" / "decision-log" / "replay.py"

SETTLE_SECONDS = 600          # debounce-equivalent: changes younger than this are unsettled
REPLAY_TIMEOUT_SECS = 60      # timeout for the replay.py subprocess
DRIFT_BOUND_DAYS = 7          # hard bound: undetected drift <= 7 days (weekly host cron)

# Canonical inventory/config files, relative to $HOME. Single source of
# truth for the manifest; --init-manifest rebuilds from this list.
# Rationale (see PHASE2-W1-EVIDENCE.md): files whose silent mutation
# would break doctrine, routing, contracts or the record itself.
MANIFEST_FILES = [
    # muse-config: the modular config itself (validated by validate.py)
    "workspace/muse-config/manifest.yaml",
    "workspace/muse-config/schema.json",
    "workspace/muse-config/validate.py",
    "workspace/muse-config/README.md",
    "workspace/muse-config/BACKLOG.md",
    "workspace/muse-config/modules/muse-communication.md",
    "workspace/muse-config/modules/muse-connectors.md",
    "workspace/muse-config/modules/muse-identity.md",
    "workspace/muse-config/modules/muse-jobs.md",
    "workspace/muse-config/modules/muse-memory-workflow.md",
    "workspace/muse-config/modules/muse-orchestra.md",
    "workspace/muse-config/modules/muse-safety-gates.md",
    "workspace/muse-config/modules/muse-skills-registry.md",
    # orchestra doctrine + policy + routing
    "workspace/muse-orchestra/ORCHESTRA-PLAYBOOK.md",
    "workspace/muse-orchestra/AGENTS.md",
    "workspace/muse-orchestra/README.md",
    "workspace/muse-orchestra/BACKLOG.md",
    "workspace/muse-orchestra/lessons/LESSONS.md",
    "workspace/muse-orchestra/config/orchestra-policy.yaml",
    "workspace/muse-orchestra/config/domain-routing.yaml",
    "workspace/muse-orchestra/config/skill-routing-map.yaml",
    "workspace/muse-orchestra/config/skill-registry.json",
    "workspace/muse-orchestra/config/agent-registry.json",
    "workspace/muse-orchestra/config/tool-registry.json",
    # contracts (A8) + decision log design (B2) + board readme (A1)
    "workspace/muse-orchestra/contracts/TASK-CONTRACT.md",
    "workspace/muse-orchestra/contracts/HANDOFF-PACKET.md",
    "workspace/muse-orchestra/contracts/RESULT-CONTRACT.md",
    "workspace/muse-orchestra/contracts/APPROVAL-RECEIPT.md",
    "workspace/muse-orchestra/contracts/UNIVERSAL-WRAPPER.md",
    "workspace/muse-orchestra/contracts/agent-card.schema.json",
    "workspace/muse-orchestra/contracts/task.schema.json",
    "workspace/muse-orchestra/contracts/render_brief.py",
    "workspace/muse-orchestra/decision-log/DESIGN.md",
    "workspace/muse-orchestra/decision-log/replay.py",
    "workspace/muse-orchestra/board/README.md",
    "workspace/muse-orchestra/board/board.py",
    # skill registry docs (the C4 manifest itself is covered, not its source tree)
    "workspace/custom-skills/INDEX.md",
    "workspace/custom-skills/TEAM-ROSTER.md",
    # this job's own artifacts (self-hash; the manifest never lists itself)
    "workspace/muse-orchestra/reconciliation/reconcile.py",
    "workspace/muse-orchestra/skill-manifest/manifest.json",
    "workspace/muse-orchestra/skill-manifest/check-manifest.py",
]

# Files deliberately EXCLUDED from the hash manifest (each would fire
# every run by design) — recorded here, not silently omitted:
#   board/board.db               — SQLite state, rewritten every turn
#   decision-log/decisions.jsonl — append-only log, grows by design;
#                                  integrity is the replay seq-gap check
#   MEMORY.md                    — background consolidation rewrites it
#                                  within hours (measured 20,523 -> 21,252
#                                  chars in 8 min, 9 Dec 2026)
#   reconciliation/count-snapshot.json — the watermark itself; it advances
#                                  every run by design (ref-16)
#   reconciliation/inventory-manifest.json — self-reference
#   custom-skills/<skill>/SKILL.md (3,426 files) — covered by the C4
#                                  skill manifest, not duplicated here
#   workspace/goals/*/crons/*.md + workspace/cron.d/*.md — read-only
#                                  copies of saved cron bodies; cron-body
#                                  drift is checked by comparing cron.view
#                                  output against the copy, not by hash
#   runs/ + cron-completion logs — dated run records, append-only

COUNT_KEYS = ("mem0_count", "cron_count", "linear_issues",
              "calendar_deadlines", "decision_log_events", "decision_log_facts")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def build_manifest() -> dict:
    entries = []
    missing = []
    for rel in MANIFEST_FILES:
        p = HOME / rel
        if not p.is_file():
            missing.append(rel)
            continue
        entries.append({
            "path": rel,
            "sha256": sha256_file(p),
            "bytes": p.stat().st_size,
        })
    return {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "method": "sha256 of each file in MANIFEST_FILES (reconcile.py); "
                  "rebuild with reconcile.py --init-manifest after a legitimate edit",
        "file_count": len(entries),
        "missing_at_build": missing,
        "files": sorted(entries, key=lambda e: e["path"]),
    }


def load_json(path: Path, what: str) -> dict:
    """Pre-check: parse + validate before any comparison runs."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise SystemExit(f"CHECK ERROR: {what} not found: {path}")
    except json.JSONDecodeError as e:
        raise SystemExit(f"CHECK ERROR: {what} is malformed JSON ({e}): {path}")
    if not isinstance(data, dict):
        raise SystemExit(f"CHECK ERROR: {what} is not a JSON object: {path}")
    return data


def validate_manifest(data: dict) -> None:
    files = data.get("files")
    if not isinstance(files, list) or not files:
        raise SystemExit("CHECK ERROR: manifest has no 'files' list")
    for e in files:
        if not isinstance(e, dict) or "path" not in e or "sha256" not in e:
            raise SystemExit(f"CHECK ERROR: malformed manifest entry: {e!r}")


def validate_snapshot(data: dict) -> None:
    counts = data.get("counts")
    if not isinstance(counts, dict) or not counts:
        raise SystemExit("CHECK ERROR: snapshot has no 'counts' object")
    for k, v in counts.items():
        if not isinstance(v, int) or isinstance(v, bool):
            raise SystemExit(f"CHECK ERROR: snapshot count {k!r} is not an integer: {v!r}")


def log_events_mentioning(path_rel: str) -> list:
    """Search the B2 decision log for events mentioning a file path.

    Returns [{seq, actor, kind, fact_id}] — the evidence for the
    system-made / explained / unexplained classification.
    """
    hits = []
    if not DEFAULT_LOG.is_file():
        return hits
    needle = path_rel
    try:
        for line in DEFAULT_LOG.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            hay = json.dumps(ev, ensure_ascii=False)
            # Full-path match with boundaries: docs/README.md must not
            # match other/docs/README.md or docs/README.md.bak.
            if re.search(r"(?<![\w./-])" + re.escape(needle) + r"(?![\w./-])", hay):
                hits.append({"seq": ev.get("seq"), "actor": ev.get("actor"),
                             "kind": ev.get("kind"), "fact_id": ev.get("fact_id")})
    except OSError:
        pass
    return hits


def run_replay() -> dict:
    """Run B2 replay.py under a timeout; capture output. Never raises
    into a false clean: failures are reported as check-failed."""
    if not DEFAULT_REPLAY.is_file():
        return {"status": "check-failed", "error": f"replay.py not found: {DEFAULT_REPLAY}"}
    try:
        proc = subprocess.run(
            [sys.executable, str(DEFAULT_REPLAY), "--log", str(DEFAULT_LOG),
             "--out", "/tmp/reconcile-replay-out.json"],
            capture_output=True, text=True, timeout=REPLAY_TIMEOUT_SECS)
    except subprocess.TimeoutExpired:
        return {"status": "check-failed",
                "error": f"replay.py timed out after {REPLAY_TIMEOUT_SECS}s"}
    except OSError as e:
        return {"status": "check-failed", "error": f"replay.py could not run: {e}"}
    if proc.returncode != 0:
        return {"status": "check-failed",
                "error": f"replay.py exit {proc.returncode}: {(proc.stderr or proc.stdout).strip()[:300]}"}
    try:
        out = json.loads(Path("/tmp/reconcile-replay-out.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        return {"status": "check-failed", "error": f"replay output unreadable: {e}"}
    return {"status": "ok", "event_count": out.get("event_count"),
            "fact_count": out.get("fact_count")}


def check_files(manifest: dict) -> dict:
    now = time.time()
    changed, missing, unsettled, ok = [], [], [], 0
    for e in manifest["files"]:
        rel = e["path"]
        p = HOME / rel
        if not p.is_file():
            missing.append({"path": rel, "expected_sha256": e["sha256"]})
            continue
        actual = sha256_file(p)
        if actual == e["sha256"]:
            ok += 1
            continue
        age = now - p.stat().st_mtime
        entry = {"path": rel, "expected_sha256": e["sha256"],
                 "actual_sha256": actual, "bytes": p.stat().st_size,
                 "mtime_age_seconds": round(age)}
        log_hits = log_events_mentioning(rel)
        if log_hits:
            actors = {h["actor"] for h in log_hits}
            if "system-proactive-pipeline" in actors:
                entry["classification"] = "system-made"
            else:
                entry["classification"] = "explained"
            entry["log_events"] = log_hits
        else:
            entry["classification"] = "unexplained"
        if age < SETTLE_SECONDS:
            entry["settled"] = False
            unsettled.append(entry)
        else:
            entry["settled"] = True
            changed.append(entry)
    return {"ok": ok, "changed": changed, "missing": missing, "unsettled": unsettled}


def check_counts(snapshot: dict, live: dict | None, replay: dict) -> dict:
    """Compare live counts vs snapshot. `live` comes from the calling
    agent (connector/tool reads); None means 'not collected this run'.
    The decision-log replay comparison runs either way: returning early
    on live=None used to skip it, so replay drift could report
    ZERO DRIFT. Uncollected counts are reported in not_collected and
    counted as drift by do_check — an unchecked count is not a match."""
    result = {"compared": [], "not_collected": [], "replay": replay}
    snap_counts = snapshot.get("counts", {}) if isinstance(snapshot, dict) else {}
    live = live if isinstance(live, dict) else None
    for key in sorted(snap_counts.keys()):
        if key in ("decision_log_events", "decision_log_facts"):
            continue  # covered by the replay check below, not by live input
        if live is None or key not in live:
            result["not_collected"].append(key)
            continue
        snap_v, live_v = snap_counts[key], live[key]
        if not isinstance(live_v, int) or isinstance(live_v, bool) \
                or not isinstance(snap_v, int) or isinstance(snap_v, bool):
            result["compared"].append(
                {"key": key, "snapshot": snap_v, "live": live_v,
                 "delta": None, "status": "invalid-live-count"})
            continue
        delta = live_v - snap_v
        row = {"key": key, "snapshot": snap_v, "live": live_v, "delta": delta,
               "status": "match" if delta == 0 else
                         ("records-missing" if delta < 0 else "records-added")}
        if delta < 0:
            # Delete rule: a drop with no tombstone in the log is unexplained loss.
            hits = log_events_mentioning(key)
            row["tombstone_in_log"] = bool(hits)
            row["classification"] = "explained" if hits else "unexplained-loss"
        result["compared"].append(row)
    # Decision-log replay cross-check (the deeper fix, B2): the replay
    # count must equal the snapshot AND be gapless; replay itself reports
    # gaps via event_count vs fact_count only when retracts exist, so also
    # compare against the live-supplied values when present. This runs
    # regardless of whether live counts were collected.
    if replay.get("status") == "ok":
        for key, rkey in (("decision_log_events", "event_count"),
                          ("decision_log_facts", "fact_count")):
            snap_v = snap_counts.get(key)
            live_v = replay.get(rkey)
            if snap_v is None:
                continue
            if not isinstance(live_v, int) or isinstance(live_v, bool) \
                    or not isinstance(snap_v, int) or isinstance(snap_v, bool):
                result["compared"].append({
                    "key": key, "snapshot": snap_v, "live": live_v,
                    "delta": None, "status": "invalid-replay-count",
                    "source": "decision-log replay (replay.py)"})
                continue
            delta = live_v - snap_v
            result["compared"].append({
                "key": key, "snapshot": snap_v, "live": live_v, "delta": delta,
                "status": "match" if delta == 0 else
                          ("records-missing" if delta < 0 else "records-added"),
                "source": "decision-log replay (replay.py)"})
    # replay check-failed: do_check already counts it as a drift item;
    # listing the decision-log keys as not_collected too would double-count.
    result["not_collected"] = sorted(set(result["not_collected"]))
    return result

def do_check(manifest_path: Path, snapshot_path: Path,
             live: dict | None, report_path: Path | None) -> tuple[dict, int]:
    manifest = load_json(manifest_path, "inventory manifest")
    validate_manifest(manifest)
    snapshot = load_json(snapshot_path, "count snapshot")
    validate_snapshot(snapshot)
    files = check_files(manifest)
    replay = run_replay()
    counts = check_counts(snapshot, live, replay)
    n_file_drift = len(files["changed"]) + len(files["missing"])
    n_count_drift = (sum(1 for r in counts["compared"] if r["status"] != "match")
                     + len(counts["not_collected"]))
    n_replay_failed = 1 if replay.get("status") == "check-failed" else 0
    report = {
        "job": "B3/B8 weekly bounded-drift reconciliation",
        "run_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "drift_bound": f"undetected drift <= {DRIFT_BOUND_DAYS} days (weekly host cron)",
        "manifest_file_count": manifest.get("file_count"),
        "files": files,
        "counts": counts,
        "summary": {
            "files_changed_settled": len(files["changed"]),
            "files_missing": len(files["missing"]),
            "files_unsettled_not_counted_as_drift": len(files["unsettled"]),
            "files_ok": files["ok"],
            "count_discrepancies": n_count_drift,
            "counts_not_collected": counts["not_collected"],
            "replay_check_failed": bool(n_replay_failed),
            "total_drift_items": n_file_drift + n_count_drift + n_replay_failed,
            "verdict": "DRIFT" if (n_file_drift + n_count_drift + n_replay_failed) else "ZERO DRIFT",
        },
        "note": "Drift is REPORTED, never auto-fixed. Re-hash (reconcile.py "
                "--init-manifest / check-manifest.py --init) only after the "
                "parent confirms a change is legitimate.",
    }
    if report_path is not None:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                               encoding="utf-8")
    return report, (1 if (n_file_drift + n_count_drift + n_replay_failed) else 0)


def do_update_snapshot(snapshot_path: Path, live: dict, replay: dict,
                       report: dict) -> dict:
    """Watermark-advanced-last (ref-16): called ONLY after the report
    for this run has been written. The snapshot advances in the same run
    as the report commit, never before it."""
    counts = dict(live)
    if replay.get("status") == "ok":
        counts["decision_log_events"] = replay["event_count"]
        counts["decision_log_facts"] = replay["fact_count"]
    snap = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "advanced_after_report": report.get("run_at"),
        "method": {
            "mem0_count": "mem0 hosted MCP get_memories, filters "
                          '{"AND":[{"user_id":"dzakri"}]}, page 1, page_size 100; '
                          "read the `count` field; verify by paging (sum of "
                          "page results must equal count)",
            "cron_count": "cron.list, enabled user crons only "
                          "(is_system=false, heartbeat excluded)",
            "linear_issues": "Linear MCP list_issues, project P-QUA-1 "
                             "('make.fun Bounties'), limit 100; count issues",
            "calendar_deadlines": "Google Calendar events list, calendarId "
                                  "primary, current month window, singleEvents; "
                                  "count events whose summary starts with "
                                  "'Deadline bounty:'",
            "decision_log_events": "B2 replay.py event_count (replay of "
                                   "decisions.jsonl)",
            "decision_log_facts": "B2 replay.py fact_count",
        },
        "counts": {k: counts[k] for k in COUNT_KEYS if k in counts},
        "checkpoint": {
            "source": "live-state",
            "entity": "counts",
            "scope": "mem0+crons+linear+calendar+decision-log",
            "status": "idle",
            "note": "watermark advanced last, after the report commit (ref-16)",
        },
    }
    snapshot_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = snapshot_path.with_suffix(".tmp")
    tmp.write_text(json.dumps(snap, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(snapshot_path)  # atomic write-then-rename
    return snap


def parse_live_counts(raw: str) -> dict:
    if raw.startswith("@"):
        data = json.loads(Path(raw[1:]).read_text(encoding="utf-8"))
    else:
        data = json.loads(raw)
    if not isinstance(data, dict):
        raise SystemExit("CHECK ERROR: --live-counts is not a JSON object")
    out = {}
    for k, v in data.items():
        if k not in COUNT_KEYS:
            raise SystemExit(f"CHECK ERROR: unknown live-count key: {k!r}")
        if not isinstance(v, int) or isinstance(v, bool):
            raise SystemExit(f"CHECK ERROR: live-count {k!r} is not an integer: {v!r}")
        out[k] = v
    return out


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="B3/B8 weekly bounded-drift reconciliation")
    p.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    p.add_argument("--snapshot", type=Path, default=DEFAULT_SNAPSHOT)
    p.add_argument("--check", action="store_true")
    p.add_argument("--init-manifest", action="store_true")
    p.add_argument("--init-snapshot", action="store_true")
    p.add_argument("--live-counts", default=None,
                   help="JSON object (or @file) with live counts, e.g. "
                        "'{\"mem0_count\":116,\"cron_count\":13}'")
    p.add_argument("--report", type=Path, default=None)
    p.add_argument("--update-snapshot", action="store_true",
                   help="advance the count watermark AFTER the report is written")
    args = p.parse_args(argv)

    if args.init_manifest:
        manifest = build_manifest()
        args.manifest.parent.mkdir(parents=True, exist_ok=True)
        tmp = args.manifest.with_suffix(".tmp")
        tmp.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                       encoding="utf-8")
        tmp.replace(args.manifest)
        print(f"manifest written: {args.manifest} "
              f"({manifest['file_count']} files, "
              f"missing at build: {manifest['missing_at_build'] or 'none'})")
        return 0

    live = parse_live_counts(args.live_counts) if args.live_counts else None

    if args.init_snapshot:
        if live is None:
            print("CHECK ERROR: --init-snapshot needs --live-counts", file=sys.stderr)
            return 2
        replay = run_replay()
        snap = do_update_snapshot(args.snapshot, live, replay, {"run_at": "init"})
        print(f"snapshot written: {args.snapshot} (counts: {snap['counts']})")
        return 0

    if args.check:
        if args.update_snapshot and live is None:
            print("CHECK ERROR: --update-snapshot needs --live-counts", file=sys.stderr)
            return 2
        report, code = do_check(args.manifest, args.snapshot, live, args.report)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        if args.update_snapshot:
            replay = report["counts"]["replay"]
            snap = do_update_snapshot(args.snapshot, live, replay, report)
            print(f"snapshot advanced (watermark-advanced-last): {snap['counts']}")
        return code

    p.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
