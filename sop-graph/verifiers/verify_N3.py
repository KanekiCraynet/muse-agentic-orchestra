"""N3 — Sources present for load-bearing claims (C8). Mechanical.

Rule: load_bearing_claims == 0 => pass (n/a, no claims).
Else sources non-empty AND every source pointer contains a path or URL
(contains '/' or 'http'). A pointer with neither is not a source.
"""
from _common import expand  # noqa: F401  (kept for symmetry; not used)


def _has_pointer(pointer):
    return isinstance(pointer, str) and ("/" in pointer or "http" in pointer)


def check(packet):
    claims = packet.get("load_bearing_claims", 0)
    sources = packet.get("sources") or []
    if not claims:
        return True, "n/a — no load-bearing claims in this result"
    if not sources:
        return False, "load-bearing claims present (%d) but sources empty" % claims
    bad = [s.get("claim", "?") for s in sources
           if not _has_pointer(s.get("pointer", ""))]
    if bad:
        return False, "source(s) without a path/URL pointer: " + "; ".join(bad)
    return True, "%d source(s), every pointer a path or URL" % len(sources)
