#!/usr/bin/env python3
"""A8 — render a spawn brief from an Agent Card + Task object.

Briefs are rendered, not hand-assembled (playbook §7). The renderer REFUSES
an incomplete brief: it exits non-zero naming the missing required field.
Free text may be added to a rendered brief; a required field may not be
deleted — hand-editing a rendered brief to delete a required field is a
violation (playbook §7).

Required fields (frozen, load-bearing few only):
  task: task_id, objective, bounds.max_wall_clock, bounds.max_tokens,
        bounds.idle_interval, write_scope, evidence, approval_rule
  card: agent_id, brief_path
Plus two consistency checks: task.assigned_agent.agent_id must equal
card.agent_id, and task.write_scope.mode must equal card.write_scope.mode.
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


def check(card, task):
    """Return a list of missing-field paths (empty = complete)."""
    missing = []

    def need(cond, path):
        if not cond:
            missing.append(path)

    need(not _blank(task.get("task_id")), "task.task_id")
    need(not _blank(task.get("objective")), "task.objective")
    bounds = task.get("bounds") or {}
    need(not _blank(bounds.get("max_wall_clock")), "task.bounds.max_wall_clock")
    need(not _blank(bounds.get("max_tokens")), "task.bounds.max_tokens")
    need(not _blank(bounds.get("idle_interval")), "task.bounds.idle_interval")
    ws = task.get("write_scope") or {}
    need(not _blank(ws.get("mode")), "task.write_scope.mode")
    ev = task.get("evidence") or {}
    need(ev.get("required") is True and not _blank(ev.get("sources_field")),
         "task.evidence (required=true + sources_field)")
    need(not _blank(task.get("approval_rule")), "task.approval_rule")
    need(not _blank(card.get("agent_id")), "card.agent_id")
    need(not _blank(card.get("brief_path")), "card.brief_path")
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
        f"- verification labels: {', '.join(ev.get('verification_labels') or ['mechanical', 'judge', 'human'])} (mechanical first)",
        "",
        "## Approval rule",
        "",
        task["approval_rule"],
        "",
    ]
    tier = task.get("effort_tier") or {}
    if tier.get("tier"):
        lines += [
            "## Effort tier (C1)",
            "",
            f"- tier: {tier['tier']}" + (f" — {tier['reason']}" if tier.get("reason") else ""),
            "",
        ]
    ck = task.get("checkpoints") or {}
    if ck:
        lines += [
            "## Checkpoints (A4)",
            "",
            f"- checkpoint_dir: {ck.get('checkpoint_dir', '')}",
            f"- checkpoint_path: {ck.get('checkpoint_path') or '(none yet)'}",
            f"- pause points: {'; '.join(ck.get('pause_points') or [])}",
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
        f"- in scope: {', '.join((task.get('scope') or {}).get('in_scope') or ['(see task contract)'])}",
        f"- out of scope: {', '.join((task.get('scope') or {}).get('out_of_scope') or ['(see task contract)'])}",
        "",
        "## Acceptance criteria",
        "",
    ]
    for c in task.get("acceptance_criteria") or ["(see task contract)"]:
        lines.append(f"- {c}")
    lines += [
        "",
        "## Skills",
        "",
    ]
    for s in task.get("skills") or []:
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
    if task.get("assigned_agent", {}).get("agent_id") not in (None, card["agent_id"]):
        print("REFUSED: mismatch: task.assigned_agent.agent_id != card.agent_id",
              file=sys.stderr)
        return 2
    card_ws = (card.get("write_scope") or {}).get("mode")
    if card_ws and card_ws != task["write_scope"]["mode"]:
        print("REFUSED: mismatch: task.write_scope.mode != card.write_scope.mode",
              file=sys.stderr)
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
