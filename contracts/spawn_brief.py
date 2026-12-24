#!/usr/bin/env python3
"""spawn_brief.py — X5-1 fail-closed brief entry point (G-X5 mitigation, NOT closure).

Render-or-nothing: runs contracts/render_brief.py on an Agent Card + Task JSON.
On renderer exit != 0 this script exits with the SAME code and writes NOTHING
(no brief file, no sidecar). A missing brief artifact is a hard failure for the
downstream spawn step — there is no brief to attach, and a spawn without a
renderer sidecar fails the acceptance check (X5-5).

On renderer exit 0 it writes the brief file (--out) AND a sidecar receipt
(<out>.sha256.json) containing the SHA-256 of the brief bytes, the SHA-256 of
the renderer itself, and the input hashes, so acceptance can verify the brief
on disk instead of trusting a footer string (a footer is pastable text; a
sidecar hash on disk is not).

Honest ceiling (REPORT.md §5, G-X5): this wrapper cannot stop a spawn. The
spawn is a tool call by the parent, not a shell command, so no shell pipeline
can gate it. A parent that ignores a missing artifact and hand-writes a brief
has bypassed this wrapper entirely. What this buys is visibility: the bypass
leaves a missing sidecar, which the acceptance node (X5-5) and the weekly
reconciliation scan flag within one acceptance check / one cron cycle.
Variant (a) (worker-side) is closed by the parent re-render rule (X5-4);
variant (b) (parent-side, parent ignores exit 2) cannot be prevented
in-system — only detected fast. G-X5 is therefore "mitigated, not closed".

Usage:
  spawn_brief.py --card agent-card.json --task task.json --out brief.md
  Exit codes: 0 = brief + sidecar written; 2 = renderer refused (brief
  incomplete / input unreadable / mismatch) — nothing written; 1 = this
  wrapper itself broke (renderer missing/not executable, output unwritable).
  The exit code is part of the design: callers must NOT swallow it
  (no `|| true`, no ignoring $?).

Stdlib only. No network, no secrets.
"""
import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
RENDERER = HERE / "render_brief.py"


def _sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def main(argv=None):
    p = argparse.ArgumentParser(description="X5-1 fail-closed brief entry point")
    p.add_argument("--card", required=True, help="Agent Card JSON file")
    p.add_argument("--task", required=True, help="Task JSON file")
    p.add_argument("--out", required=True, help="Brief output file to write")
    p.add_argument("--sidecar", default=None,
                   help="Sidecar receipt path (default: <out>.sha256.json)")
    args = p.parse_args(argv)

    out = Path(args.out)
    sidecar = Path(args.sidecar) if args.sidecar else Path(str(out) + ".sha256.json")

    def _remove_stale():
        for stale in (out, sidecar):
            try:
                stale.unlink()
            except OSError:
                pass

    if not RENDERER.is_file():
        _remove_stale()
        print(f"FAIL: renderer missing: {RENDERER}", file=sys.stderr)
        return 1

    # Run the renderer into a temp buffer in memory only: nothing is written
    # to disk until the renderer has exited 0.
    try:
        proc = subprocess.run(
            [sys.executable, str(RENDERER), "--card", args.card, "--task", args.task],
            capture_output=True, text=True)
    except OSError as e:
        _remove_stale()
        print(f"FAIL: cannot run renderer: {e}", file=sys.stderr)
        return 1

    if proc.returncode != 0:
        # Fail closed: propagate refusal, remove any stale brief/sidecar pair
        # so it cannot be mistaken for a current render.
        _remove_stale()
        sys.stderr.write(proc.stderr)
        if proc.stdout:
            sys.stdout.write(proc.stdout)
        return proc.returncode

    brief_text = proc.stdout
    try:
        task_id = json.loads(Path(args.task).read_text()).get("task_id")
    except (OSError, json.JSONDecodeError) as e:
        _remove_stale()
        print(f"FAIL: cannot re-read task JSON for sidecar: {e}", file=sys.stderr)
        return 1

    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(brief_text)
    except OSError as e:
        print(f"FAIL: cannot write brief: {e}", file=sys.stderr)
        return 1

    receipt = {
        "task_id": task_id,
        "brief_path": str(out),
        "brief_sha256": _sha256_bytes(brief_text.encode()),
        "renderer": "contracts/render_brief.py",
        "renderer_sha256": _sha256(RENDERER),
        "renderer_exit": 0,
        "card_sha256": _sha256(args.card),
        "task_sha256": _sha256(args.task),
        "issued_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    try:
        sidecar.write_text(json.dumps(receipt, indent=2) + "\n")
    except OSError as e:
        # Brief is written but the sidecar is not: that state must not pass as
        # a rendered brief. Remove the brief and fail rather than emit half.
        try:
            out.unlink()
        except OSError:
            pass
        print(f"FAIL: cannot write sidecar, brief removed: {e}", file=sys.stderr)
        return 1

    print(f"rendered {task_id} -> {out} (+ sidecar {sidecar})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
