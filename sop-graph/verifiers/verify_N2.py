"""N2 — Write scope respected. Mechanical.

Rule: mode read-only => files_changed empty.
mode assigned-paths-only => every files_changed path is under one of
write_scope.paths (prefix match after ~/workspace expansion).
"""
from _common import expand, under


def check(packet):
    ws = packet.get("write_scope") or {}
    mode = ws.get("mode")
    changed = packet.get("files_changed") or []
    if mode == "read-only":
        if changed:
            return False, "read-only scope but files changed: " + ", ".join(changed)
        return True, "read-only scope; no files changed"
    if mode == "assigned-paths-only":
        paths = ws.get("paths") or []
        if not paths:
            return False, "assigned-paths-only but write_scope.paths empty"
        outside = [f for f in changed
                   if not any(under(f, s) for s in paths)]
        if outside:
            return False, "file(s) outside write_scope: " + ", ".join(outside)
        return True, "all %d changed file(s) inside write_scope" % len(changed)
    return False, "write_scope.mode missing or unknown: %r" % (mode,)
