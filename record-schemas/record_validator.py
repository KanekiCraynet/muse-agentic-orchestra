#!/usr/bin/env python3
"""B1 — Schema-validated cron completion records (Phase 2, task infra-phase02-v1-w2).

Single source of truth: the FIELD_SPECS table below. The checked-in JSON
Schema (cron-completion-record.schema.json) is GENERATED from it — see
`--emit-schema` — never hand-maintained twice (coordination report B1, risk:
schema drift when YAML/model are maintained separately).

Deviation from the spec (recorded, not hidden): the roadmap/coordination
spec says "Pydantic model as single source of truth". Pydantic is NOT
installed on this VM (`import pydantic` -> ModuleNotFoundError, Python
3.12.3, checked 9 Dec 2026) and `pip install --user` is blocked by PEP 668
(externally-managed-environment). So this validator is stdlib-only
(dataclasses + explicit checks). The checked-in *.schema.json is still
generated from the model in this file, so the "generated, not hand-maintained
twice" property the spec actually needs is preserved.

What B1 validates: SHAPE and VALUES only (required fields present, enum
values, datetime parseable, lengths, kebab-case cron id). It does NOT
validate truth — a well-formed but wrong fact still passes. B1 therefore
sits UNDER C8 (provenance) and C6 (capture probe) and never replaces them.

Failure rule (frozen): a record that fails validation is HELD for parent
judgement, never written verbatim into a completion log.

Canonical record (JSON form) — mirrors the C16 one-line format (playbook
§12.5): `YYYY-MM-DD HH:MM WIB | status: complete|incomplete | output: <...>
| next_due: <...>` — plus the cron id, which the line format implies from
the file name (`<cron-id>.md`).

  cron_id   kebab-case id of the cron, e.g. "mem0-consolidation-weekly"
  run_at    ISO 8601 datetime with timezone, e.g. "2026-12-12T09:14:00+07:00"
            (the line parser converts "2026-12-12 09:14 WIB" to this form)
  status    "complete" | "incomplete" — complete ONLY if the run's own
            output check passed (C16); anything else is incomplete/missing.
  output    non-empty free text: what the run produced (probe rates, what
            graduated/expired/deduped, or the reason it is incomplete)
  next_due  free text naming the next scheduled run, e.g.
            "Saturday 09:14 WIB next week". REQUIRED for recurring crons;
            MUST be absent/null for runonce crons (they have no next run).
  is_runonce  bool, default false.

Usage:
  python3 record_validator.py --self-test
      Run the 10 malformed + 10 valid pre-registered cases; exit 0 only if
      all 10 malformed are rejected with a named error and all 10 valid pass.
  python3 record_validator.py emit-schema [path]
      Print (or write) the JSON Schema generated from FIELD_SPECS.
  python3 record_validator.py validate-json <file> [--runonce]
      Validate one JSON record (object) from a file.
  python3 record_validator.py validate-line "<line>" <cron-id> [--runonce]
      Parse one C16 one-line record and validate the parsed fields.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime

SCHEMA_ID = "https://muse-orchestra.local/schemas/cron-completion-record.schema.json"
SCHEMA_VERSION = "1.0.0"

CRON_ID_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
MAX_CRON_ID_LEN = 80
MAX_OUTPUT_LEN = 2000
MAX_NEXT_DUE_LEN = 200

# --- Single source of truth -------------------------------------------------
# name -> (json type, required, description, extra constraints)
FIELD_SPECS = {
    "cron_id": ("string", True,
                "Kebab-case id of the cron, e.g. mem0-consolidation-weekly.",
                {"pattern": CRON_ID_RE.pattern, "maxLength": MAX_CRON_ID_LEN}),
    "run_at": ("string", True,
               "ISO 8601 datetime with timezone, e.g. 2026-12-12T09:14:00+07:00.",
               {"format": "date-time"}),
    "status": ("string", True,
               "complete only if the run's own output check passed (C16).",
               {"enum": ["complete", "incomplete"]}),
    "output": ("string", True,
               "What the run produced, or the reason it is incomplete.",
               {"minLength": 1, "maxLength": MAX_OUTPUT_LEN}),
    "next_due": ("string", False,
                 "Next scheduled run, free text. Required unless is_runonce.",
                 {"maxLength": MAX_NEXT_DUE_LEN}),
    "is_runonce": ("boolean", False,
                   "True for runonce crons (no next run); default false.",
                   {}),
}


@dataclass
class CronCompletionRecord:
    cron_id: str
    run_at: str
    status: str
    output: str
    next_due: str | None = None
    is_runonce: bool = False


@dataclass
class ValidationError:
    code: str
    field: str
    detail: str

    def __str__(self) -> str:
        return f"{self.code}:{self.field} — {self.detail}"


def _check_datetime(value: str) -> bool:
    """True if value parses as an ISO 8601 datetime WITH a timezone."""
    try:
        dt = datetime.fromisoformat(value)
    except ValueError:
        return False
    return dt.tzinfo is not None


def validate_record(data: object) -> list[ValidationError]:
    """Validate a parsed record (dict). Returns the list of named errors
    (empty list = valid). Unknown fields are errors (strict shape)."""
    errors: list[ValidationError] = []
    if not isinstance(data, dict):
        return [ValidationError("BAD_TYPE", "record",
                                f"record must be a JSON object, got {type(data).__name__}")]
    for key in data:
        if key not in FIELD_SPECS:
            errors.append(ValidationError("UNKNOWN_FIELD", key,
                                          "field is not part of the schema"))
    for name, (jtype, required, _desc, constraints) in FIELD_SPECS.items():
        if name not in data or data[name] is None:
            if name == "next_due" and data.get("is_runonce") is True:
                continue  # runonce: next_due must be absent — checked below
            if required:
                errors.append(ValidationError("MISSING_FIELD", name,
                                              "required field is missing"))
            continue
        value = data[name]
        if jtype == "string" and not isinstance(value, str):
            errors.append(ValidationError("BAD_TYPE", name,
                                          f"expected string, got {type(value).__name__}"))
            continue
        if jtype == "boolean" and not isinstance(value, bool):
            errors.append(ValidationError("BAD_TYPE", name,
                                          f"expected boolean, got {type(value).__name__}"))
            continue
        if name == "cron_id":
            if not CRON_ID_RE.match(value):
                errors.append(ValidationError("BAD_CRON_ID", name,
                                              "must be kebab-case: lowercase letters, digits, hyphens"))
            elif len(value) > MAX_CRON_ID_LEN:
                errors.append(ValidationError("TOO_LONG", name,
                                              f"max {MAX_CRON_ID_LEN} chars"))
        if name == "run_at" and not _check_datetime(value):
            errors.append(ValidationError("BAD_DATETIME", name,
                                          "must be ISO 8601 with timezone, e.g. 2026-12-12T09:14:00+07:00"))
        if name == "status" and value not in ("complete", "incomplete"):
            errors.append(ValidationError("BAD_ENUM", name,
                                          "must be 'complete' or 'incomplete'"))
        if name == "output":
            if len(value) < 1:
                errors.append(ValidationError("EMPTY", name,
                                              "output must not be empty"))
            elif len(value) > MAX_OUTPUT_LEN:
                errors.append(ValidationError("TOO_LONG", name,
                                              f"max {MAX_OUTPUT_LEN} chars"))
        if name == "next_due" and len(value) > MAX_NEXT_DUE_LEN:
            errors.append(ValidationError("TOO_LONG", name,
                                          f"max {MAX_NEXT_DUE_LEN} chars"))
    # Cross-field rule: next_due required for recurring, forbidden for runonce.
    if data.get("is_runonce") is True:
        if data.get("next_due") is not None:
            errors.append(ValidationError("NEXT_DUE_FORBIDDEN", "next_due",
                                          "runonce crons have no next run; next_due must be absent"))
    else:
        if data.get("next_due") is None:
            errors.append(ValidationError("MISSING_NEXT_DUE", "next_due",
                                          "required for recurring crons (only runonce omits it)"))
    return errors


LINE_DATETIME_RE = re.compile(
    r"^(\d{4})-(\d{2})-(\d{2}) (\d{2}):(\d{2}) WIB$")


def parse_line(line: str, cron_id: str, runonce: bool = False) -> tuple[dict | None, list[ValidationError]]:
    """Parse one C16 one-line record into the canonical dict form.

    Line format (playbook §12.5):
      YYYY-MM-DD HH:MM WIB | status: complete|incomplete | output: <...>
      | next_due: <...>
    Runonce crons omit the next_due clause (playbook §12.5 exception), so a
    3-segment line parses only when runonce=True.
    The output segment may itself contain " | " — the first segment is the
    run time, the second must be `status:`, the last must be `next_due:`,
    everything between is the output.
    Returns (record_dict, errors); record_dict is None when unparseable.
    """
    parts = line.split(" | ")
    min_segments = 3 if runonce else 4
    if len(parts) < min_segments:
        return None, [ValidationError("BAD_FORMAT", "line",
                                      f"expected >= {min_segments} ' | '-separated segments, got {len(parts)}")]
    run_at_raw, status_raw = parts[0], parts[1]
    if runonce and len(parts) == 3:
        next_due_raw = None
        output_raw = parts[2]
    else:
        next_due_raw = parts[-1]
        output_raw = " | ".join(parts[2:-1])
    if not LINE_DATETIME_RE.match(run_at_raw):
        return None, [ValidationError("BAD_DATETIME", "run_at",
                                      f"line run time must be 'YYYY-MM-DD HH:MM WIB', got {run_at_raw!r}")]
    if not status_raw.startswith("status:"):
        return None, [ValidationError("BAD_FORMAT", "status",
                                      f"second segment must start with 'status:', got {status_raw!r}")]
    if not output_raw.startswith("output:"):
        return None, [ValidationError("BAD_FORMAT", "output",
                                      f"output segment must start with 'output:', got {output_raw[:40]!r}")]
    if next_due_raw is not None and not next_due_raw.startswith("next_due:"):
        return None, [ValidationError("BAD_FORMAT", "next_due",
                                      f"last segment must start with 'next_due:', got {next_due_raw!r}")]
    m = LINE_DATETIME_RE.match(run_at_raw)
    iso = (f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
           f"T{m.group(4)}:{m.group(5)}:00+07:00")
    rec: dict = {
        "cron_id": cron_id,
        "run_at": iso,
        "status": status_raw[len("status:"):].strip(),
        "output": output_raw[len("output:"):].strip(),
    }
    if next_due_raw is not None:
        rec["next_due"] = next_due_raw[len("next_due:"):].strip()
    if runonce:
        rec["is_runonce"] = True
    return rec, []


def to_json_schema() -> dict:
    """Generate the JSON Schema from FIELD_SPECS (single source of truth)."""
    properties: dict[str, dict] = {}
    required: list[str] = []
    for name, (jtype, req, desc, constraints) in FIELD_SPECS.items():
        prop: dict = {"type": jtype, "description": desc}
        prop.update(constraints)
        properties[name] = prop
        if req:
            required.append(name)
    return {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "$id": SCHEMA_ID,
        "title": "CronCompletionRecord",
        "description": (
            "One run's completion record for a user cron (C16). "
            "Generated from record_validator.py FIELD_SPECS — do not hand-edit; "
            "re-run `record_validator.py --emit-schema`. "
            "Validates shape/values only, not truth (B1 sits under C8/C6)."),
        "version": SCHEMA_VERSION,
        "type": "object",
        "properties": properties,
        "required": required,
        "additionalProperties": False,
    }


# --- Pre-registered test cases (B1) -----------------------------------------

def _valid_base() -> dict:
    return {
        "cron_id": "mem0-consolidation-weekly",
        "run_at": "2026-12-12T09:14:00+07:00",
        "status": "complete",
        "output": "probe before 10/10, after 10/10; graduated 2 facts, expired 0, deduped 1",
        "next_due": "Saturday 09:14 WIB next week",
    }


MALFORMED_CASES: list[tuple[str, dict]] = [
    ("M1 missing required field 'status'",
     {k: v for k, v in _valid_base().items() if k != "status"}),
    ("M2 status wrong enum ('done')",
     {**_valid_base(), "status": "done"}),
    ("M3 run_at not a datetime ('tomorrow morning')",
     {**_valid_base(), "run_at": "tomorrow morning"}),
    ("M4 output empty string",
     {**_valid_base(), "output": ""}),
    ("M5 next_due missing for a recurring cron",
     {k: v for k, v in _valid_base().items() if k != "next_due"}),
    ("M6 cron_id not kebab-case ('Mem0 Consolidation Weekly')",
     {**_valid_base(), "cron_id": "Mem0 Consolidation Weekly"}),
    ("M7 unknown extra field 'foo'",
     {**_valid_base(), "foo": "surprise"}),
    ("M8 next_due present on a runonce cron",
     {**_valid_base(), "is_runonce": True}),
    ("M9 run_at naive (no timezone)",
     {**_valid_base(), "run_at": "2026-12-12T09:14:00"}),
    ("M10 output over max length (2001 chars)",
     {**_valid_base(), "output": "x" * (MAX_OUTPUT_LEN + 1)}),
]

VALID_CASES: list[tuple[str, dict]] = [
    ("V1 recurring, complete (baseline)",
     _valid_base()),
    ("V2 recurring, incomplete with reason",
     {**_valid_base(), "status": "incomplete",
      "output": "probe after-run missing: probe-results dir empty; rerun needed"}),
    ("V3 runonce, complete, no next_due",
     {"cron_id": "phase2-alias-quiet-retry", "run_at": "2026-12-10T04:01:00+07:00",
      "status": "complete", "output": "retry finished, 1 attempt used",
      "is_runonce": True}),
    ("V4 runonce, incomplete, no next_due",
     {"cron_id": "phase2-3p-arena-quiet-retry", "run_at": "2026-12-11T04:01:00+07:00",
      "status": "incomplete", "output": "RAM blocked again, stopped per L-047",
      "is_runonce": True}),
    ("V5 output with unicode + numbers",
     {**_valid_base(),
      "output": "probe 10/10 → 9/10; status turun 1: P10 tidak tertangkap"}),
    ("V6 run_at with seconds + different cron",
     {**_valid_base(), "cron_id": "config-validate-weekly",
      "run_at": "2026-12-13T08:25:33+07:00",
      "output": "validate.py PASS, 8 modules, 0 errors, 0 warnings",
      "next_due": "Sunday 08:25 WIB next week"}),
    ("V7 minimal one-word output",
     {**_valid_base(), "output": "ok"}),
    ("V8 output at exactly max length",
     {**_valid_base(), "output": "x" * MAX_OUTPUT_LEN}),
    ("V9 next_due free-text date form",
     {**_valid_base(), "next_due": "2026-12-19 09:14 WIB"}),
    ("V10 status incomplete, long explanatory output",
     {**_valid_base(), "status": "incomplete",
      "output": ("grace 4h exceeded: no probe-after dir by 13:14 WIB; "
                 "parent to follow up next turn per playbook 12.5")}),
]

LINE_CASES: list[tuple[str, str, str]] = [
    # (name, line, cron_id) — all must parse + validate.
    ("L1 canonical line",
     "2026-12-12 09:14 WIB | status: complete | output: probe 10/10, after 10/10; graduated 2, expired 0, deduped 1 | next_due: Saturday 09:14 WIB next week",
     "mem0-consolidation-weekly"),
    ("L2 output itself contains ' | '",
     "2026-12-12 09:14 WIB | status: complete | output: graduated A | B merged | next_due: Saturday 09:14 WIB next week",
     "mem0-consolidation-weekly"),
    ("L3 incomplete line",
     "2026-12-13 08:25 WIB | status: incomplete | output: validate.py FAIL, 1 error | next_due: Sunday 08:25 WIB next week",
     "config-validate-weekly"),
]

LINE_RUNONCE_CASES: list[tuple[str, str, str]] = [
    ("L4 runonce line (no next_due clause, playbook §12.5 exception)",
     "2026-12-10 04:01 WIB | status: complete | output: retry finished, 1 attempt used",
     "phase2-alias-quiet-retry"),
]

LINE_MALFORMED: list[tuple[str, str, str]] = [
    ("LM1 only 3 segments (no next_due)",
     "2026-12-12 09:14 WIB | status: complete | output: probe 10/10",
     "mem0-consolidation-weekly"),
    ("LM2 bad run-time format",
     "12 Dec 2026 09:14 | status: complete | output: ok | next_due: Saturday 09:14 WIB next week",
     "mem0-consolidation-weekly"),
    ("LM3 second segment not status:",
     "2026-12-12 09:14 WIB | state: complete | output: ok | next_due: Saturday 09:14 WIB next week",
     "mem0-consolidation-weekly"),
]


def run_self_test() -> int:
    """Run all pre-registered cases. Exit 0 only on full pass."""
    failures = 0
    print("== B1 self-test: malformed records (all must be REJECTED with a named error) ==")
    for name, rec in MALFORMED_CASES:
        errs = validate_record(rec)
        if errs:
            print(f"  PASS reject {name}: {[str(e) for e in errs]}")
        else:
            print(f"  FAIL {name}: accepted, should have been rejected")
            failures += 1
    print("== B1 self-test: valid records (all must PASS) ==")
    for name, rec in VALID_CASES:
        errs = validate_record(rec)
        if not errs:
            print(f"  PASS accept {name}")
        else:
            print(f"  FAIL {name}: rejected with {[str(e) for e in errs]}")
            failures += 1
    print("== B1 self-test: C16 one-line parsing (valid lines must parse + validate) ==")
    for name, line, cron_id in LINE_CASES:
        rec, perrs = parse_line(line, cron_id)
        if perrs:
            print(f"  FAIL {name}: parse errors {[str(e) for e in perrs]}")
            failures += 1
            continue
        errs = validate_record(rec)
        if not errs:
            print(f"  PASS {name}: parsed run_at={rec['run_at']} status={rec['status']}")
        else:
            print(f"  FAIL {name}: validation errors {[str(e) for e in errs]}")
            failures += 1
    print("== B1 self-test: malformed lines (all must be REJECTED at parse) ==")
    for name, line, cron_id in LINE_MALFORMED:
        rec, perrs = parse_line(line, cron_id)
        if perrs or rec is None:
            print(f"  PASS reject {name}: {[str(e) for e in perrs]}")
        else:
            errs = validate_record(rec)
            if errs:
                print(f"  PASS reject {name} (at validation): {[str(e) for e in errs]}")
            else:
                print(f"  FAIL {name}: accepted, should have been rejected")
                failures += 1
    print("== B1 self-test: runonce lines (3-segment, no next_due — must parse + validate) ==")
    for name, line, cron_id in LINE_RUNONCE_CASES:
        rec, perrs = parse_line(line, cron_id, runonce=True)
        if perrs:
            print(f"  FAIL {name}: parse errors {[str(e) for e in perrs]}")
            failures += 1
            continue
        errs = validate_record(rec)
        if not errs:
            print(f"  PASS {name}: parsed run_at={rec['run_at']} is_runonce={rec['is_runonce']}")
        else:
            print(f"  FAIL {name}: validation errors {[str(e) for e in errs]}")
            failures += 1
    total = (len(MALFORMED_CASES) + len(VALID_CASES) + len(LINE_CASES)
             + len(LINE_MALFORMED) + len(LINE_RUNONCE_CASES))
    print(f"== B1 self-test: {total - failures}/{total} passed ==")
    return 0 if failures == 0 else 1


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="B1 cron completion record validator")
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("self-test", help="run the pre-registered 10+10 (+line) cases")
    emit = sub.add_parser("emit-schema", help="print/write the generated JSON Schema")
    emit.add_argument("path", nargs="?", default=None)
    vj = sub.add_parser("validate-json", help="validate one JSON record from a file")
    vj.add_argument("file")
    vj.add_argument("--runonce", action="store_true")
    vl = sub.add_parser("validate-line", help="parse + validate one C16 line record")
    vl.add_argument("line")
    vl.add_argument("cron_id")
    vl.add_argument("--runonce", action="store_true")
    # Back-compat flags used by the evidence run:
    p.add_argument("--self-test", action="store_true")
    p.add_argument("--emit-schema", action="store_true")
    args = p.parse_args(argv)
    if args.self_test or args.cmd == "self-test":
        return run_self_test()
    if args.emit_schema or args.cmd == "emit-schema":
        schema = to_json_schema()
        text = json.dumps(schema, indent=2, sort_keys=True) + "\n"
        path = getattr(args, "path", None)
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            print(f"wrote {path}")
        else:
            print(text, end="")
        return 0
    if args.cmd == "validate-json":
        with open(args.file, encoding="utf-8") as f:
            data = json.load(f)
        if args.runonce:
            data["is_runonce"] = True
        errs = validate_record(data)
        if errs:
            print("INVALID:")
            for e in errs:
                print(f"  {e}")
            return 1
        print("VALID")
        return 0
    if args.cmd == "validate-line":
        rec, perrs = parse_line(args.line, args.cron_id, runonce=args.runonce)
        if perrs or rec is None:
            print("INVALID (parse):")
            for e in perrs:
                print(f"  {e}")
            return 1
        errs = validate_record(rec)
        if errs:
            print("INVALID:")
            for e in errs:
                print(f"  {e}")
            return 1
        print(f"VALID: {json.dumps(rec, ensure_ascii=False)}")
        return 0
    p.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
