"""N6 — Policy pre-check run for any T3 / external proposal (A5). Mechanical.

Rule: has_t3_proposal false => pass (n/a).
Else policy_check present with verdict in {allow, deny, ask} AND a rule
id, AND (verdict == deny => t3_executed false), AND (t3_executed true
=> verdict == allow).
"""


def check(packet):
    if not packet.get("has_t3_proposal"):
        return True, "n/a — no T3/external proposal in this result"
    pc = packet.get("policy_check")
    if not pc:
        return False, "T3/external proposal present but no policy_check record"
    verdict = pc.get("verdict")
    if verdict not in ("allow", "deny", "ask"):
        return False, "policy_check verdict missing or unknown: %r" % (verdict,)
    if not pc.get("rule"):
        return False, "policy_check verdict has no rule id cited"
    if verdict == "deny" and packet.get("t3_executed"):
        return False, "policy_check denied (rule %s) but T3 action executed" % pc["rule"]
    if packet.get("t3_executed") and verdict != "allow":
        return False, "T3 action executed but policy_check verdict is %r, not allow" % verdict
    return True, "policy_check verdict %s (rule %s)" % (verdict, pc["rule"])
