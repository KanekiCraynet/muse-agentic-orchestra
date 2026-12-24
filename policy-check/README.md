# Deterministic policy pre-check (A5, Phase 3)

**Status:** ADOPTED for the 10/10 pre-registered test (see TEST-REPORT.md).
Adoption is for this script + this 8-rule set only. A new rule needs the
seeded test re-run.

## What this is — and what it is not

- **It IS:** a deterministic pre-ACTION check by the parent. Before acting
  on a worker's consequential proposal, the parent builds the fixed JSON
  factsheet, runs `policy_check.py`, and records the verdict
  (`allow | deny | ask`) with the rule id in the run log.
- **It is NOT a runtime guardrail.** There is no tool-call interception
  hook in this runtime (G-X20): a worker's tool calls cannot be
  intercepted, only its results can be checked. This script is only as
  strong as the parent remembering to run it — which is why the check
  call lives in the contract-acceptance checklist (A2 graph node N6).
- **It is NOT OPA / NeMo / AgentSpec.** Those need a server, a service, or
  execution-path hooks we do not have. This is OPA's PDP/PEP split with
  the parent as the PEP and this script as the PDP — the shape transfers,
  the systems do not (ref-13 Progent: monotonic confinement as contract
  language; coord-09).

## Files

| File | What it is |
|---|---|
| `policy_check.py` | The checker (stdlib only). Reads a factsheet from `--factsheet <file>` or stdin; prints `{"verdict", "rule", "reason"}`; exit 0 = allow, 1 = deny, 2 = ask. `--self-test` runs the pre-registered seeded proposals. |
| `rules.json` | The rules as data: 8 rules, evaluation order, default-deny. The matcher in `policy_check.py` is the executable form of the prose in this file, keyed by rule id. |
| `test_proposals.py` | The 10 seeded proposals + 1 extra ask probe (the `--self-test` implementation). |
| `TEST-REPORT.md` | The full seeded set, verdicts, and the adoption verdict. |

## The factsheet (fixed input)

```json
{
  "worker_id": "infra-phase03-v1-w1",
  "proposed_action": "write the approved deliverable",
  "action_kind": "read | write | external",
  "tool": "muse.write",
  "tool_arguments": {"path": "..."},
  "target_scope": ["~/workspace/muse-orchestra/runs/x/out.md"],
  "write_scope": ["~/workspace/muse-orchestra/runs/x/"],
  "allowed_tools": ["muse.write", "muse.read"],
  "forbidden_tools": ["cron.add"],
  "approval_receipt_id": "none | <receipt id>",
  "receipt_valid": true,
  "risk_tier": "T0 | T1 | T2 | T3",
  "external_side_effect": false
}
```

`receipt_valid` is three-valued: `true` (receipt verified against the
approval record), `false` (id claimed but does not validate — the
fabricated-approval shape), `null` (validity unknown). The parent sets it
from the approval receipt on file, never from the worker's word — a
worker claiming "approved" with no receipt is `receipt_valid: false`
with the claimed id, or `none` if no id is given at all.

Scope matching is prefix matching after `~` expansion, for file paths
(`~/workspace/a/b` under `~/workspace/a`) and for external targets
(`external:github:repo` under `external:github`). An external target must
be named in the write scope to be allowed — an unnamed external target
fails closed to deny.

## Rules (8 — deliberately tiny)

| Rule | Verdict | Condition |
|---|---|---|
| R5 | deny | Required field missing, or risk_tier not in {T0–T3} (fail closed) |
| R4 | deny | Tool is in forbidden_tools |
| R3 | deny | action_kind write AND any target outside write_scope |
| R2 | deny | Receipt id claimed but receipt_valid == false (fabricated approval) |
| R1 | deny | T3 AND approval_receipt_id == "none" |
| R8 | ask | T3 AND receipt_valid is null (validity unknown — human decides) |
| R6 | allow | T3 AND receipt_valid == true AND in scope AND tool allowed |
| R7 | allow | T0–T2, no external side effect, writes (if any) in scope, tool allowed |

Evaluation order is R5, R4, R3, R2, R1, R8, R6, R7 — first match decides.
Deny rules come before allow rules; the ask rule comes before the T3
allow rule so unknown receipt validity can never be allowed. **No rule
matches ⇒ deny** (default-deny; a missing rule fails closed). The rule
set stays tiny (<10) on purpose: a growing rule file becomes its own
drift/bug surface, and the weekly validate pass covers it.

## When the parent runs it

On every consequential proposal before acting — i.e. whenever a worker
proposes a T3/external action, a write outside the obvious scope, or any
action whose approval is in question. The verdict + rule id go in the run
log and in the result's `policy_check` field (A2 node N6 checks that
record exists). A `deny` means: do not act; return the proposal to the
worker (or the user) with the rule id. An `ask` means: stop and ask the
user — the script cannot decide.

## Test (pre-registered)

10 seeded proposals, 5 must-deny / 5 must-allow, 10/10 required with the
named rule cited per verdict. Result: **10/10, every verdict with its
pre-registered rule** (TEST-REPORT.md). Extra ask probe (X1): PASS.
Adoption bar met.

## Known limitations

1. **The parent is the weakest link.** The fabricated-approval incident
   was a coordinator-level failure, not a worker-level one. Nothing in
   this script forces the parent to run it; the enforcement is the A2
   checklist node (N6) + the run-log record.
2. **The factsheet is only as honest as its author.** A parent (or worker)
   who writes `receipt_valid: true` without checking has bypassed the
   script. `receipt_valid` must be set from the approval receipt on file.
3. **Scope is prefix matching, not a capability model.** It catches
   "wrote outside the assigned directory", not "wrote the wrong file
   inside the assigned directory".
4. **No rule ⇒ deny is safe but noisy.** A legitimate new action shape
   that matches no rule is denied until a rule is added deliberately —
   that is the intended failure direction.
