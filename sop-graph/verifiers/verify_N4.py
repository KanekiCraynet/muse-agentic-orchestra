"""N4 — Status matches acceptance criteria. Mechanical.

Rule: status complete => acceptance_criteria non-empty AND every
outcome == pass. Any other status => acceptance_criteria non-empty
(criteria must be recorded even when failed/untested).
"""


def check(packet):
    status = packet.get("status")
    criteria = packet.get("acceptance_criteria") or []
    if not criteria:
        return False, "acceptance_criteria empty (status %r)" % (status,)
    if status == "complete":
        bad = [c.get("criterion", "?") for c in criteria
               if c.get("outcome") != "pass"]
        if bad:
            return False, "status complete but criterion not passed: " + "; ".join(bad)
        return True, "status complete; all %d criteria pass" % len(criteria)
    if status in ("partial", "blocked", "failed"):
        return True, "status %s; %d criteria recorded" % (status, len(criteria))
    return False, "status missing or unknown: %r" % (status,)
