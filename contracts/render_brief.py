#!/usr/bin/env python3
"""A8 — render a spawn brief from an Agent Card + Task object.

Briefs are rendered, not hand-assembled (playbook §7). The renderer REFUSES
an incomplete brief: it exits non-zero naming the missing required field.
Free text may be added to a rendered brief; a required field may not be
deleted — hand-editing a rendered brief to delete a required field is a
violation (playbook §7).

Required fields (frozen, load-bearing few only):
  task: task_id, objective, bounds.max_wall_clock, bounds.max_tokens,
        bounds.idle_interval, write_scope, evidence, approval_rule,
        risk_tier, assigned_agent.agent_id
  card: agent_id, brief_path, write_scope.mode, approval_requirements
Plus consistency checks: task.assigned_agent.agent_id must equal
card.agent_id, and task.write_scope.mode must equal card.write_scope.mode
(both present, both in the schema enum read-only | assigned-paths-only).
Missing assigned agent / card mode / approval requirements refuse the
brief — they are never silently defaulted (fail-closed, not fail-open).
Malformed shapes (bounds as a string, card/task not objects, ...) refuse
with exit 2, never a traceback.
Optional sections (rendered only when present; never required):
  task.effort_tier (C1), task.checkpoints (A4), task.security_gate (X3-C1).

Usage:
  render_brief.py --card agent-card.json --task task.json [--out brief.md]
  A complete brief renders to stdout (or --out) and exits 0.
  An incomplete brief prints REFUSED: missing required field: <path>
  to stderr and exits 2.
"""
import argparse
import json
import sys
from pathlib import Path


def _blank(v):
    return v is None or (isinstance(v, str) and not v.strip())


WRITE_MODES = {"read-only", "assigned-paths-only"}
RISK_TIERS = {"T0", "T1", "T2", "T3"}


def _str_list(v):
    if isinstance(v, list) and v and all(isinstance(x, str) for x in v):
        return v
    return ["(see task contract)"]


def _obj(v):
    return v if isinstance(v, dict) else {}


def _str(v):
    return isinstance(v, str) and bool(v.strip())


def _paths_ok(ws):
    paths = ws.get("paths")
    if ws.get("mode") == "assigned-paths-only":
        return (isinstance(paths, list) and bool(paths)
                and all(_str(x) for x in paths))
    return paths is None or (isinstance(paths, list)
                             and all(_str(x) for x in paths))


def check(card, task):
    """Return a list of missing/invalid-field paths (empty = complete)."""
    missing = []

    def need(cond, path):
        if not cond:
            missing.append(path)

    if not isinstance(card, dict):
        return ["card (must be a JSON object)"]
    if not isinstance(task, dict):
        return ["task (must be a JSON object)"]
    need(_str(task.get("task_id")), "task.task_id")
    need(_str(task.get("objective")), "task.objective")
    bounds = _obj(task.get("bounds"))
    for field in ("max_wall_clock", "max_tokens", "idle_interval"):
        need(_str(bounds.get(field)), f"task.bounds.{field}")
    ws = _obj(task.get("write_scope"))
    need(isinstance(ws.get("mode"), str) and ws["mode"] in WRITE_MODES,
         "task.write_scope.mode (read-only | assigned-paths-only)")
    need(_paths_ok(ws), "task.write_scope.paths (non-empty when "
                         "mode is assigned-paths-only)")
    ev = _obj(task.get("evidence"))
    need(ev.get("required") is True and _str(ev.get("sources_field")),
         "task.evidence (required=true + sources_field)")
    need(_str(task.get("approval_rule")), "task.approval_rule")
    need(isinstance(task.get("risk_tier"), str)
         and task["risk_tier"] in RISK_TIERS, "task.risk_tier (T0..T3)")
    assigned = _obj(task.get("assigned_agent"))
    need(_str(assigned.get("agent_id")), "task.assigned_agent.agent_id")
    need(_str(card.get("agent_id")), "card.agent_id")
    need(_str(card.get("brief_path")), "card.brief_path")
    card_ws = _obj(card.get("write_scope"))
    need(isinstance(card_ws.get("mode"), str)
         and card_ws["mode"] in WRITE_MODES,
         "card.write_scope.mode (read-only | assigned-paths-only)")
    need(_paths_ok(card_ws), "card.write_scope.paths (non-empty when "
                              "mode is assigned-paths-only)")
    need(_str(card.get("approval_requirements")),
         "card.approval_requirements")
    # Consistency: present-but-mismatched is a refusal, and so is absent
    # (the need() checks above already refuse absence).
    if _str(assigned.get("agent_id")) and _str(card.get("agent_id")):
        need(assigned["agent_id"] == card["agent_id"],
             "task.assigned_agent.agent_id == card.agent_id")
    if isinstance(ws.get("mode"), str) and ws["mode"] in WRITE_MODES \
            and isinstance(card_ws.get("mode"), str) \
            and card_ws["mode"] in WRITE_MODES:
        need(ws["mode"] == card_ws["mode"],
             "task.write_scope.mode == card.write_scope.mode")
    return missing

def render(card, task):
    bounds = task["bounds"]
    ws = task["write_scope"]
    ev = task["evidence"]
    lines = [
        f"# Spawn brief — {task['task_id']}",
        "",
        f"**Agent:** {card['agent_id']} (`{card['brief_path']}`)",
        f"**Risk tier:** {task.get('risk_tier', 'unset')}",
        "",
        "## Objective",
        "",
        task["objective"],
        "",
        "## Bounds (C9 — no global defaults; set per task)",
        "",
        f"- max_wall_clock: {bounds['max_wall_clock']}",
        f"- max_tokens: {bounds['max_tokens']}",
        f"- idle_interval: {bounds['idle_interval']} (no new output/file for this long = stuck)",
        f"- on_timeout: {bounds.get('on_timeout', 'return partial results + blocker; do not silently continue')}",
        "",
        "## Write scope",
        "",
        f"- mode: {ws['mode']}",
        f"- paths: {', '.join(ws.get('paths') or ['(none — read-only)'])}",
        f"- card write_scope mode: {(card.get('write_scope') or {}).get('mode', '(unset)')}",
        "",
        "## Evidence (C8/C10)",
        "",
        f"- required: {ev['required']}",
        f"- sources field: `{ev['sources_field']}` — every substantive claim carries a checkable source",
        f"- verification labels: {', '.join(x for x in (ev.get('verification_labels') or []) if isinstance(x, str)) or 'mechanical, judge, human'} (mechanical first)",
        "",
        "## Approval rule",
        "",
        task["approval_rule"],
        "",
    ]
    tier = task.get("effort_tier") if isinstance(task.get("effort_tier"), dict) else {}
    if tier.get("tier"):
        lines += [
            "## Effort tier (C1)",
            "",
            f"- tier: {tier['tier']}" + (f" — {tier['reason']}" if tier.get("reason") else ""),
            "",
        ]
    ck = task.get("checkpoints") if isinstance(task.get("checkpoints"), dict) else {}
    if ck:
        lines += [
            "## Checkpoints (A4)",
            "",
            f"- checkpoint_dir: {ck.get('checkpoint_dir', '')}",
            f"- checkpoint_path: {ck.get('checkpoint_path') or '(none yet)'}",
            f"- pause points: {'; '.join(x for x in (ck.get('pause_points') or []) if isinstance(x, str))}",
            "",
        ]
    # X3-C1: optional section, rendered only when present (same pattern
    # as effort_tier / checkpoints). Required-field checks above are
    # untouched: security_gate is NOT a required field — the fail-closed
    # enforcement lives in gateway.py check-dispatch --contract, not
    # in the renderer. The coordinator passes this value to --contract;
    # once X3-C2 is active it is read back from the hash-chained log.
    if task.get("security_gate"):
        lines += [
            "## Security gate (X3-C1 — D5 comparator)",
            "",
            f"- security_gate: {task['security_gate']}",
            "",
        ]
    lines += [
        "## Scope",
        "",
        f"- in scope: {', '.join(_str_list((task.get('scope') or {}).get('in_scope')) if isinstance(task.get('scope'), dict) else ['(see task contract)'])}",
        f"- out of scope: {', '.join(_str_list((task.get('scope') or {}).get('out_of_scope')) if isinstance(task.get('scope'), dict) else ['(see task contract)'])}",
        "",
        "## Acceptance criteria",
        "",
    ]
    for c in _str_list(task.get("acceptance_criteria")):
        lines.append(f"- {c}")
    lines += [
        "",
        "## Skills",
        "",
    ]
    for s in task.get("skills") or []:
        if isinstance(s, dict):
            lines.append(f"- {s.get('name')} — `{s.get('path')}` ({s.get('reason', '')})")
    lines += [
        "",
        "## Approval requirements (card)",
        "",
        card.get("approval_requirements", ""),
        "",
        "_Rendered by contracts/render_brief.py from agent-card + task. "
        "A required field may not be deleted from this brief._",
        "",
    ]
    return "\n".join(lines)


def main(argv=None):
    p = argparse.ArgumentParser(description="A8 brief renderer")
    p.add_argument("--card", required=True, help="Agent Card JSON file")
    p.add_argument("--task", required=True, help="Task JSON file")
    p.add_argument("--out", default=None)
    args = p.parse_args(argv)
    try:
        card = json.loads(Path(args.card).read_text())
        task = json.loads(Path(args.task).read_text())
    except (OSError, json.JSONDecodeError) as e:
        print(f"REFUSED: cannot read input: {e}", file=sys.stderr)
        return 2
    missing = check(card, task)
    if missing:
        for m in missing:
            print(f"REFUSED: missing required field: {m}", file=sys.stderr)
        return 2
    text = render(card, task)
    if args.out:
        Path(args.out).write_text(text)
        print(f"rendered {task['task_id']} -> {args.out}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
