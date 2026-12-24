"""N1R — Brief is renderer output (sidecar verified on disk) (X5-5). Mechanical.

Rule (fragment x5-5-a2-node-fragment.json proposed id N1-R; merged as N1R by the coordinator
  because the runner imports verify_<id> and a hyphenated id is not a valid module name):
  * Packet graph_version < 1.2.0 (or missing) => pass (n/a — the packet
    predates spawn_brief.py, so no sidecar could honestly exist for it).
    The n/a follows the N6/N7/N9 pointer convention; the runner still
    requires a non-empty sop_evidence.N1R pointer. A packet that claims
    a NEWER graph_version must carry real sidecar evidence.
  * Else (graph_version >= 1.2.0): the sop_evidence.N1R pointer must be
    the sidecar path. The sidecar file must exist on disk, parse as JSON,
    have renderer_exit == 0, and its brief_sha256 must equal the SHA-256
    of the brief file bytes at the sidecar's own brief_path. Any of:
    sidecar missing, sidecar unparseable, renderer_exit != 0, brief
    missing, hash mismatch => node FAILS. A brief with no sidecar is a
    fail, never n/a, for graph >= 1.2.0.
  * renderer_sha256 is NOT pinned to the live renderer: render_brief.py
    is edited legitimately (X3-C1 did so in this same build), and the
    sidecar attests the brief was renderer output at render time.
    Pinning it would invalidate every sidecar on each renderer edit.

Honest ceiling: detection at acceptance, NOT a runtime stop. The worker
has already run by the time this node is checked; a REJECT does not
un-spawn it or un-spend its tokens. The parent-side variant (b) — a
parent spawning past exit 2 — is caught here and by the weekly
reconciliation scan, not prevented. G-X5 stays 'mitigated, not closed'
after this merge.
"""
import hashlib
import json
from pathlib import Path

INTRODUCED_IN = (1, 2, 0)


def _version_tuple(value):
    """'1.2.0' -> (1, 2, 0); unparseable -> None."""
    if not isinstance(value, str):
        return None
    parts = value.strip().split(".")
    if len(parts) != 3:
        return None
    try:
        return tuple(int(p) for p in parts)
    except ValueError:
        return None


def check(packet):
    version = packet.get("graph_version")
    if version is None:
        return True, ("n/a — packet predates spawn_brief.py "
                      "(no graph_version; graph < 1.2.0)")
    parsed = _version_tuple(version)
    if parsed is None:
        return False, "graph_version unparseable: %r" % (version,)
    if parsed < INTRODUCED_IN:
        return True, ("n/a — packet predates spawn_brief.py "
                      "(graph %s < 1.2.0)" % (version,))
    evidence = packet.get("sop_evidence") or {}
    pointer = evidence.get("N1R", "")
    if not isinstance(pointer, str) or not pointer.strip():
        return False, ("no sidecar pointer in sop_evidence.N1R — "
                       "brief has no renderer sidecar")
    if pointer.strip().startswith("n/a"):
        return False, ("N1R pointer is an n/a note on a graph >= 1.2.0 "
                       "packet — a sidecar is required, not an n/a note")
    sidecar_path = Path(pointer)
    try:
        sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return False, "sidecar missing: %s" % (pointer,)
    except (OSError, ValueError) as exc:
        return False, "sidecar unparseable (%s): %s" % (pointer, exc)
    if not isinstance(sidecar, dict):
        return False, "sidecar is not a JSON object: %s" % (pointer,)
    if sidecar.get("renderer_exit") != 0:
        return False, ("sidecar renderer_exit != 0 (%r) — the brief was "
                       "not renderer output" % (sidecar.get("renderer_exit"),))
    brief_path = sidecar.get("brief_path")
    if not brief_path:
        return False, "sidecar has no brief_path: %s" % (pointer,)
    try:
        brief_bytes = Path(brief_path).read_bytes()
    except FileNotFoundError:
        return False, "brief file missing: %s" % (brief_path,)
    except OSError as exc:
        return False, "brief file unreadable (%s): %s" % (brief_path, exc)
    actual = hashlib.sha256(brief_bytes).hexdigest()
    if sidecar.get("brief_sha256") != actual:
        return False, ("sidecar brief_sha256 != SHA-256 of brief bytes "
                       "(hash mismatch): %s" % (brief_path,))
    return True, ("sidecar verified: renderer_exit 0, brief_sha256 "
                  "matches %s" % (brief_path,))
