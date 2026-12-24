#!/usr/bin/env python3
"""C4 — sha256 skill manifest + description pinning (Phase 2, roadmap §4).

The manifest records the sha256 of every live skill's SKILL.md. The
routing index and the frozen holdout reference skills BY HASH: a skill
whose hash changes after review needs re-approval before it re-enters
the routing pool (doctrine: muse-jobs.md, "Skill hash manifest (C4)").

Live-skill definition (identical to roster-scratch/aggregate.py, the
machine-verified catalog): every top-level entry under
~/workspace/custom-skills/ that is a directory (real or symlink)
containing SKILL.md, excluding `roster-scratch`. Nested SKILL.md files
inside repo clones are NOT routing-pool skills and are NOT hashed.

Re-hash is part of the skill-edit procedure, not a separate chore:
after a legitimate skill edit (e.g. an adopted #3 alias rewrite), run
  check-manifest.py --init
before the skill re-enters the routing pool. A changed skill that trips
the check without a re-hash is reported as a mismatch, never silently
accepted.

Usage:
  check-manifest.py --check [--manifest PATH]
  check-manifest.py --init  [--manifest PATH]   # rebuild after legitimate edits
Exit codes: 0 = clean; 1 = mismatch found (exact path + hash reported);
2 = check error. Stdlib only.
Environment: SKILLS_ROOT overrides ~/workspace/custom-skills (scratch tests).
"""

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

HOME = Path(os.environ.get("RECONCILE_HOME", Path.home()))
SKILLS_ROOT = Path(os.environ.get("SKILLS_ROOT", HOME / "workspace" / "custom-skills"))
DEFAULT_MANIFEST = (HOME / "workspace" / "muse-orchestra"
                    / "skill-manifest" / "manifest.json")
EXCLUDED_TOP_LEVEL = {"roster-scratch"}


def live_skills(root: Path) -> list[str]:
    """Top-level dirs (real or symlink) containing SKILL.md."""
    names = []
    for entry in sorted(os.listdir(root)):
        if entry in EXCLUDED_TOP_LEVEL:
            continue
        full = root / entry
        if os.path.isdir(full) and os.path.isfile(full / "SKILL.md"):
            names.append(entry)
    return names


def sha256_file(path: Path, cache: dict) -> str:
    real = str(path.resolve())
    if real in cache:
        return cache[real]
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    cache[real] = h.hexdigest()
    return cache[real]


def build_manifest(root: Path) -> dict:
    cache: dict = {}
    entries = []
    for name in live_skills(root):
        p = root / name / "SKILL.md"
        real = p.resolve()
        try:
            rel_real = str(real.relative_to(HOME))
        except ValueError:
            rel_real = str(real)
        entries.append({
            "name": name,
            "path": f"custom-skills/{name}/SKILL.md",
            "sha256": sha256_file(p, cache),
            "bytes": p.stat().st_size,
            "realpath": rel_real,
        })
    entries.sort(key=lambda e: e["name"])
    return {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "method": "sha256 of ~/workspace/custom-skills/<name>/SKILL.md for "
                  "every top-level dir containing SKILL.md (aggregate.py "
                  "definition), excluding roster-scratch; rebuild with "
                  "check-manifest.py --init after a legitimate skill edit",
        "skills_root": str(root),
        "skill_count": len(entries),
        "distinct_targets_hashed": len(cache),
        "skills": entries,
    }


def load_manifest(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise SystemExit(f"CHECK ERROR: skill manifest not found: {path}")
    except json.JSONDecodeError as e:
        raise SystemExit(f"CHECK ERROR: skill manifest is malformed JSON ({e}): {path}")
    if not isinstance(data, dict) or not isinstance(data.get("skills"), list):
        raise SystemExit("CHECK ERROR: skill manifest has no 'skills' list")
    return data


def check(manifest: dict, root: Path) -> tuple[dict, int]:
    cache: dict = {}
    live = {n: root / n / "SKILL.md" for n in live_skills(root)}
    recorded = {e["name"]: e for e in manifest["skills"]}
    changed, missing, new, ok = [], [], [], 0
    for name, entry in sorted(recorded.items()):
        p = live.get(name)
        if p is None:
            missing.append({"name": name, "path": entry["path"],
                            "expected_sha256": entry["sha256"]})
            continue
        actual = sha256_file(p, cache)
        if actual == entry["sha256"]:
            ok += 1
        else:
            changed.append({"name": name, "path": entry["path"],
                            "expected_sha256": entry["sha256"],
                            "actual_sha256": actual})
    for name in sorted(set(live) - set(recorded)):
        new.append({"name": name, "path": f"custom-skills/{name}/SKILL.md",
                    "actual_sha256": sha256_file(live[name], cache)})
    n_drift = len(changed) + len(missing) + len(new)
    report = {
        "job": "C4 skill hash manifest check",
        "run_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "manifest_skill_count": manifest.get("skill_count"),
        "live_skill_count": len(live),
        "ok": ok,
        "changed": changed,
        "missing": missing,
        "new_unrecorded": new,
        "summary": {
            "changed": len(changed),
            "missing": len(missing),
            "new_unrecorded": len(new),
            "total_drift_items": n_drift,
            "verdict": "DRIFT" if n_drift else "ZERO DRIFT",
        },
        "note": "A changed skill needs re-approval before re-entering the "
                "routing pool. Re-hash (check-manifest.py --init) only after "
                "the parent confirms the change is legitimate.",
    }
    return report, (1 if n_drift else 0)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="C4 skill hash manifest check")
    p.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    p.add_argument("--check", action="store_true")
    p.add_argument("--init", action="store_true")
    args = p.parse_args(argv)
    if args.init:
        manifest = build_manifest(SKILLS_ROOT)
        args.manifest.parent.mkdir(parents=True, exist_ok=True)
        tmp = args.manifest.with_suffix(".tmp")
        tmp.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                       encoding="utf-8")
        tmp.replace(args.manifest)
        print(f"skill manifest written: {args.manifest} "
              f"({manifest['skill_count']} skills, "
              f"{manifest['distinct_targets_hashed']} distinct targets hashed)")
        return 0
    if args.check:
        manifest = load_manifest(args.manifest)
        report, code = check(manifest, SKILLS_ROOT)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return code
    p.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
