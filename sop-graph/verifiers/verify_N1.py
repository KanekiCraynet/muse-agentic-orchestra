"""N1 — Brief complete (rendered, not hand-assembled). Mechanical.

Rule: brief.brief_path non-empty AND all six required brief fields
present: task_id, objective, bounds, write_scope, approval_rule, evidence.
"""
REQUIRED_FIELDS = ["task_id", "objective", "bounds", "write_scope",
                   "approval_rule", "evidence"]


def check(packet):
    brief = packet.get("brief") or {}
    if not isinstance(brief.get("brief_path"), str) or not brief["brief_path"].strip():
        return False, "brief_path missing or empty"
    present = brief.get("fields_present") or []
    missing = [f for f in REQUIRED_FIELDS if f not in present]
    if missing:
        return False, "brief missing required field(s): " + ", ".join(missing)
    return True, "brief_path present; all 6 required fields present"
