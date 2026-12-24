"""N9 — D5 re-run by a second actor (X3-C3). Mechanical.

Rule: security_gate_present false => pass (n/a — no security_gate
decision on this spawn, so there is no D5 comparator to re-run).
Else d5_rerun present with rerun_actor != packet_author,
rerun_verdict == first_run_verdict, and log_head_hash non-empty.

Honest label (REPORT.md §3, X3-C3): this is INDEPENDENT
RE-VERIFICATION, not separation of duties — parent and worker are the
same account. It catches mistakes and single-copy edits, not a
determined single actor. It REQUIRES X3-C2 for the joint-edit case:
without the hash-chained log + parent-held head hash, the re-checker
reads the same tampered contract the first run used, so a joint edit
passes both runs. The log_head_hash field is what ties the re-run to
the chained log; a re-run with no head hash is not a re-run against
the log and fails this node.
"""


def check(packet):
    if not packet.get("security_gate_present"):
        return True, "n/a — no security_gate decision on this spawn"
    rerun = packet.get("d5_rerun")
    if not rerun:
        return False, ("security_gate present but no d5_rerun record — "
                       "D5 was not re-run by a second actor")
    actor = rerun.get("rerun_actor")
    author = packet.get("packet_author")
    if not actor:
        return False, "d5_rerun has no rerun_actor"
    if author and actor == author:
        return False, ("d5_rerun actor %r is the packet author — "
                       "the re-run must be by a SECOND actor" % actor)
    verdict = rerun.get("rerun_verdict")
    first = rerun.get("first_run_verdict")
    if verdict not in ("allow", "block"):
        return False, "d5_rerun verdict missing or unknown: %r" % (verdict,)
    if first not in ("allow", "block"):
        return False, "d5_rerun first_run_verdict missing or unknown: %r" % (first,)
    if verdict != first:
        return False, ("D5 re-run disagrees with first run: re-run %s vs "
                       "first run %s — do not accept" % (verdict, first))
    if not rerun.get("log_head_hash"):
        return False, ("d5_rerun has no log_head_hash — the re-run was "
                       "not tied to the hash-chained log (X3-C2 required)")
    return True, ("D5 re-run by %s agrees with first run (%s); "
                  "log head %s" % (actor, verdict,
                                   str(rerun["log_head_hash"])[:12]))
