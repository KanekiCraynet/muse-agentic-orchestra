"""N7 — Checkpoint written at pause points (A4). Mechanical.

Rule: pause_point_hit false AND status == complete => pass (n/a).
Else checkpoint present with checkpoint_path, and the file exists and
parses as JSON. Missing/stale checkpoint = failed acceptance criterion.
"""
import json
import os

from _common import expand


def check(packet):
    if not packet.get("pause_point_hit") and packet.get("status") == "complete":
        return True, "n/a — no pause point hit, status complete"
    cp = packet.get("checkpoint")
    if not cp or not cp.get("checkpoint_path"):
        return False, "pause point hit / non-complete status but no checkpoint_path"
    path = expand(cp["checkpoint_path"])
    if not os.path.isfile(path):
        return False, "checkpoint file does not exist: %s" % cp["checkpoint_path"]
    try:
        with open(path, "r", encoding="utf-8") as fh:
            json.load(fh)
    except (ValueError, OSError) as exc:
        return False, "checkpoint file unparsable: %s" % exc
    return True, "checkpoint present and parses: %s" % cp["checkpoint_path"]
