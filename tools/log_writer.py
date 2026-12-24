#!/usr/bin/env python3
"""Redacted structured run-event log writer (Gate H4).

Appends one JSON line per event to a run-events.jsonl file.
Standard library only. No network. No credentials are read or stored.

Rules enforced here:
- All 17 required schema fields must be present (17 required fields below).
- Any key matching a sensitive pattern is redacted to "[REDACTED]".
- Sensitive VALUES in free text are also redacted (value scan, 12 key
  patterns + 7 value patterns); redacted events ARE written.
- Events failing validation are NOT written; an error is returned instead.
- Never bypass this writer by writing the .jsonl file by hand.

Vendored into this repository (tools/log_writer.py) so the redaction
suite is self-contained: a clean clone runs it with no files outside
the repo. Keep this copy as the canonical one.

Usage:
    python3 tools/log_writer.py --log runs/2026/12/<task-id>/run-events.jsonl \
        --event '{"run_id": "...", ...}'

    import log_writer
    log_writer.write_event("runs/2026/12/<task-id>/run-events.jsonl", event_dict)

    # Sentinel-grep a finished log before closing a run (mandatory close step):
    python3 tools/log_writer.py --scan runs/2026/12/<task-id>/run-events.jsonl
"""

import argparse
import json
import re
import sys
from pathlib import Path

REQUIRED_FIELDS = [
    "run_id",
    "task_id",
    "domain",
    "risk_tier",
    "agent_id",
    "brief_path",
    "skill_ids",
    "tool_ids",
    "fanout",
    "delegation_depth",
    "status",
    "started_at",
    "finished_at",
    "verification",
    "artifact_refs",
    "approval_receipt_ref",
    "error_code",
]

OPTIONAL_FIELDS = [
    "child_spawns",
    "route_reason",
    "domain_confidence",
    "skill_confidence",
    "note",
]

VALID_DOMAINS = {
    "software",
    "academic_nlp",
    "security",
    "seo_content",
    "finance_research",
    "linux_android",
    "documentation_ops",
    "general_bench",
    "orchestra_maintenance",
}

VALID_STATUSES = {"completed", "partial", "blocked", "failed", "cancelled"}
VALID_RISK_TIERS = {"T0", "T1", "T2", "T3"}
VALID_VERIFICATION = {"passed", "failed", "not-run"}

# Any key containing one of these substrings (case-insensitive) is sensitive.
SENSITIVE_KEY_PATTERNS = [
    "KEY",
    "TOKEN",
    "SECRET",
    "PASSWORD",
    "CREDENTIAL",
    "PRIVATE",
    "SESSION",
    "COOKIE",
    "AUTH",
    "BEARER",
    "PASSPHRASE",
    "SEED",
]

# High-confidence secret shapes in free-text VALUES (value scan, added
# 2026-12-07 readiness fix). Key-based redaction alone cannot catch a bare
# secret pasted into a free-text field (note / route_reason) — proven by
# readiness test_12 (sentinel written verbatim pre-fix). Matches are
# replaced with [REDACTED]; this only ever over-redacts log text, never
# rejects an event. It does NOT catch arbitrary high-entropy strings with
# no recognizable shape — that remains a procedural control (never put
# secrets in free-text fields; sentinel-grep logs before pilot close).
SENSITIVE_VALUE_PATTERNS = [
    re.compile(r"TEST_SECRET_DO_NOT_STORE"),  # documented dummy-secret sentinel
    re.compile(r"sk-[A-Za-z0-9]{16,}"),  # OpenAI-style API key
    re.compile(r"ghp_[A-Za-z0-9]{20,}|gho_[A-Za-z0-9]{20,}|ghu_[A-Za-z0-9]{20,}|"
               r"ghs_[A-Za-z0-9]{20,}|ghr_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{10,}"),
    re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"),  # Slack token
    re.compile(r"AKIA[0-9A-Z]{16}"),  # AWS access key id
    re.compile(r"AIza[0-9A-Za-z\-_]{35}"),  # Google API key
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),  # PEM private key header
]

REDACTED = "[REDACTED]"


def _is_sensitive_key(key: str) -> bool:
    upper = key.upper()
    return any(pat in upper for pat in SENSITIVE_KEY_PATTERNS)


def redact(value):
    """Recursively redact values under sensitive keys. Returns (cleaned, found)."""
    found = False
    if isinstance(value, dict):
        cleaned = {}
        for key, val in value.items():
            if _is_sensitive_key(str(key)):
                cleaned[key] = REDACTED
                found = True
            else:
                sub, sub_found = redact(val)
                cleaned[key] = sub
                found = found or sub_found
        return cleaned, found
    if isinstance(value, list):
        cleaned_list = []
        for item in value:
            sub, sub_found = redact(item)
            cleaned_list.append(sub)
            found = found or sub_found
        return cleaned_list, found
    if isinstance(value, str):
        scanned = value
        for pat in SENSITIVE_VALUE_PATTERNS:
            scanned = pat.sub(REDACTED, scanned)
        return scanned, scanned != value
    return value, False


def validate(event: dict) -> list:
    """Return a list of validation errors (empty = valid)."""
    if not isinstance(event, dict):
        return ["event must be a JSON object"]
    errors = []
    for field in REQUIRED_FIELDS:
        if field not in event:
            errors.append(f"missing required field: {field}")
    unknown = set(event) - set(REQUIRED_FIELDS) - set(OPTIONAL_FIELDS)
    if unknown:
        errors.append(f"unknown fields: {sorted(unknown)}")
    if not isinstance(event.get("domain"), str) or event["domain"] not in VALID_DOMAINS:
        errors.append(f"invalid domain: {event.get('domain')!r}")
    if not isinstance(event.get("risk_tier"), str) or event["risk_tier"] not in VALID_RISK_TIERS:
        errors.append(f"invalid risk_tier: {event.get('risk_tier')!r}")
    if not isinstance(event.get("status"), str) or event["status"] not in VALID_STATUSES:
        errors.append(f"invalid status: {event.get('status')!r}")
    if not isinstance(event.get("verification"), str) or event["verification"] not in VALID_VERIFICATION:
        errors.append(f"invalid verification: {event.get('verification')!r}")
    if not isinstance(event.get("skill_ids"), list):
        errors.append("skill_ids must be a list")
    if not isinstance(event.get("tool_ids"), list):
        errors.append("tool_ids must be a list")
    if not isinstance(event.get("artifact_refs"), list):
        errors.append("artifact_refs must be a list")
    # fanout / delegation_depth: int type REQUIRED (a string "2" used to pass
    # silently); bool is not an int here.
    for field, lo, hi in (("fanout", 1, 3), ("delegation_depth", 0, 2)):
        v = event.get(field)
        if isinstance(v, bool) or not isinstance(v, int):
            errors.append(f"{field} must be an int")
        elif not lo <= v <= hi:
            errors.append(f"{field} must be {lo}..{hi}")
    if isinstance(event.get("skill_ids"), list) and len(event["skill_ids"]) > 4:
        errors.append("skill_ids must be at most 4")
    # free-text length limits (B6): note / route_reason <= 500, error_code <= 80
    for field, limit in (("note", 500), ("route_reason", 500), ("error_code", 80)):
        v = event.get(field)
        if v is not None and not isinstance(v, str):
            errors.append(f"{field} must be a string")
        elif isinstance(v, str) and len(v) > limit:
            errors.append(f"{field} longer than {limit} chars")
    # timestamps: ISO-8601 with seconds + timezone (C10, full precision)
    for field in ("started_at", "finished_at"):
        v = event.get(field)
        if not isinstance(v, str) or not re.fullmatch(
                r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})", v or ""):
            errors.append(f"{field} must be ISO-8601 with seconds + timezone")
    # child_spawns: int >= 0
    cs = event.get("child_spawns")
    if cs is not None:
        if isinstance(cs, bool) or not isinstance(cs, int):
            errors.append("child_spawns must be an int")
        elif cs < 0:
            errors.append("child_spawns must be >= 0")
    # confidence: 0..1
    for field in ("domain_confidence", "skill_confidence"):
        v = event.get(field)
        if v is not None:
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                errors.append(f"{field} must be a number")
            elif not 0 <= v <= 1:
                errors.append(f"{field} must be 0..1")
    return errors


def write_event(log_path: str, event: dict) -> dict:
    """Validate, redact, and append one event. Returns the written event dict.

    Raises ValueError on validation failure (nothing is written).
    """
    errors = validate(event)
    if errors:
        raise ValueError("invalid run event: " + "; ".join(errors))
    cleaned, found_sensitive = redact(event)
    if found_sensitive:
        print(
            "WARNING: sensitive key(s) redacted before writing log event",
            file=sys.stderr,
        )
    path = Path(log_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(cleaned, ensure_ascii=False, sort_keys=True) + "\n")
    return cleaned


def scan_log(log_path: str) -> dict:
    """Sentinel-grep a finished log: report lines matching any sensitive
    value pattern (including the documented dummy-secret sentinel).
    Returns {"lines": n, "hits": [{line, pattern}]}. A clean log has 0 hits.
    Mandatory close step before a run is declared complete."""
    path = Path(log_path)
    hits, n = [], 0
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        n += 1
        for pat in SENSITIVE_VALUE_PATTERNS:
            if pat.search(line):
                hits.append({"line": i, "pattern": pat.pattern})
                break
    return {"lines": n, "hits": hits}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--log", help="path to run-events.jsonl")
    parser.add_argument("--event", help="event as a JSON string")
    parser.add_argument("--scan", metavar="LOG", help="sentinel-grep a finished log file")
    args = parser.parse_args(argv)
    if args.scan:
        rep = scan_log(args.scan)
        print(json.dumps(rep, ensure_ascii=False, indent=2))
        return 0 if not rep["hits"] else 1
    if not args.log or not args.event:
        parser.error("--log and --event are required (or use --scan LOG)")
    try:
        event = json.loads(args.event)
    except json.JSONDecodeError as exc:
        print(f"ERROR: --event is not valid JSON: {exc}", file=sys.stderr)
        return 2
    if not isinstance(event, dict):
        print("ERROR: --event must be a JSON object", file=sys.stderr)
        return 2
    try:
        written = write_event(args.log, event)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(written, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
