"""N5 — Verification labels present, mechanical first (C10). Mechanical.

Rule: verification list non-empty; every entry has a label in
{mechanical, judge, human}; status complete => at least one mechanical
entry.
"""
LABELS = {"mechanical", "judge", "human"}


def check(packet):
    verifs = packet.get("verification") or []
    if not verifs:
        return False, "verification list empty"
    bad = [v.get("check", "?") for v in verifs if v.get("label") not in LABELS]
    if bad:
        return False, "verification entry without a valid label: " + "; ".join(bad)
    if packet.get("status") == "complete":
        mech = [v for v in verifs if v.get("label") == "mechanical"]
        if not mech:
            return False, "status complete but no mechanical verification entry"
    return True, "%d verification entries labelled; mechanical-first satisfied" % len(verifs)
