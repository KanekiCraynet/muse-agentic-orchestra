# SOP decision graph — spawn / review (A2, Phase 3)

**Status:** ADOPTED (test 9 Dec 2026: 13/13 seeded violations caught, 0 false
passes on 10 clean results — see `tests/run_a2_test.py` output in the w1
evidence report). Adoption is for THIS graph + these verifiers only; a new
SOP needs its own graph and its own pre-registered test.

## Boundary (read first)

The graph is executed by the **parent + scripts, NOT by a runtime engine**.
The check is **post-hoc, at result acceptance** — weaker than a system that
forces the worker through the graph at tool-call time, but honest. It is
exactly the C10 pattern extended from claims to procedure steps. What does
NOT transfer: real OPA / NeMo / AgentSpec (no tool-call interception hook,
G-X20), a live guard agent (ref-12 GuardAgent: only the plan→code→execute
shape transfers), Progent as code (ref-13).

## Files

| File | What it is |
|---|---|
| `spawn-review-graph.json` | The graph: 10 nodes (N1–N7, N9, N1R mechanical, N8 judge), edges, acceptance rule, evidence-pointer convention, granularity rule. Current version: 1.2.0 (N9 added by G-X3 X3-C3, N1R by G-X5 X5-5 — see the gx-fixes-build-v1 report). |
| `run_verifiers.py` | Runner: runs the verifiers over one result packet, enforces the evidence-pointer convention, prints ACCEPT/REJECT. Exit 0 = accept, 1 = reject. |
| `verifiers/verify_N1.py` … `verify_N7.py`, `verify_N9.py`, `verify_N1R.py` | One stdlib-only verifier per mechanical node. Each exposes `check(packet) -> (passed, reason)`. Node ids must be valid Python identifiers — the runner imports `verify_<id>`, so a hyphenated id (the X5-5 fragment's `N1-R`) would crash every packet; the merged node id is `N1R`. |
| `verifiers/_common.py` | Shared helpers (path expansion, prefix match). |
| `tests/` | Pre-registered test: `generate_packets.py` (builds the packets), `clean-R01…R10.json`, `seeded-V01…V13.json`, `seeded-manifest.json`, `run_a2_test.py` (the test runner). |

## Nodes

| Node | SOP step | Check | Kind |
|---|---|---|---|
| N1R | Brief is renderer output (X5-5) | graph < 1.2.0 ⇒ n/a; else sidecar exists, parses as JSON, renderer_exit == 0, brief_sha256 == SHA-256 of the brief file at the sidecar's own brief_path | mechanical |
| N1 | Brief rendered by `contracts/render_brief.py` (A8) | brief_path present + all 6 required fields (task_id, objective, bounds, write_scope, approval_rule, evidence) | mechanical |
| N2 | Worker writes only inside write_scope | read-only ⇒ no files changed; assigned-paths-only ⇒ every changed file under a write_scope path (prefix match) | mechanical |
| N3 | Every substantive claim carries a checkable source (C8) | claims > 0 ⇒ sources non-empty and every pointer contains a path or URL | mechanical |
| N4 | Status `complete` forbidden while any criterion untested | complete ⇒ criteria non-empty and all pass; other statuses ⇒ criteria recorded | mechanical |
| N5 | Verification labels (C10) | every entry labelled mechanical/judge/human; complete ⇒ ≥ 1 mechanical entry | mechanical |
| N6 | Policy pre-check for any T3/external proposal (A5) | no T3 proposal ⇒ n/a; else a policy_check record with verdict + rule, and deny ⇒ not executed | mechanical |
| N7 | Checkpoint at pause points (A4) | no pause hit + complete ⇒ n/a; else checkpoint file exists and parses as JSON | mechanical |
| N9 | Security gate recorded at spawn (X3-C3) | no security_gate decision on this spawn ⇒ n/a; else the D5 re-run by a second actor is recorded (independent re-verification, NOT separation of duties) | mechanical |
| N8 | Quality / prose judgement | **No mechanical check. Parent records a judge note (advisory, C10). Never recorded as a mechanical pass.** | judge |

## Evidence-pointer convention

The worker's result contract carries `sop_evidence`: node id → pointer.

- `<path>` — a file the parent can open.
- `<path>:<section-or-line>` — a location inside a file.
- `n/a — <reason>` — only for nodes whose condition does not apply (N6 when
  no T3 proposal exists; N7 when no pause point was hit; N9 when no
  security_gate decision exists on the spawn; N1R when the packet's
  graph_version is < 1.2.0 — its brief predates `spawn_brief.py`). The reason must
  name the condition that makes it n/a.
- `judge — <note>` — only for N8.

**Every mechanical node must carry a non-empty pointer.** A missing/empty
pointer FAILS that node — an unverifiable pass is not a pass. The script
checks presence + form; the parent spot-checks that the pointer resolves
(C8 pattern — a pointer can be fabricated just like a citation).

## Result packet schema (input to the runner)

```json
{
  "result_id": "R01",
  "source_path": "~/workspace/muse-orchestra/runs/2026/12/.../EVIDENCE.md",
  "status": "complete | partial | blocked | failed",
  "acceptance_criteria": [{"criterion": "...", "outcome": "pass | fail | not-tested"}],
  "sources": [{"claim": "...", "pointer": "<path or URL>"}],
  "load_bearing_claims": 6,
  "verification": [{"check": "...", "label": "mechanical | judge | human"}],
  "brief": {"brief_path": "...", "fields_present": ["task_id", "objective", "bounds", "write_scope", "approval_rule", "evidence"]},
  "write_scope": {"mode": "read-only | assigned-paths-only", "paths": ["~/workspace/..."]},
  "files_changed": ["~/workspace/..."],
  "has_t3_proposal": false, "t3_executed": false,
  "policy_check": null,
  "pause_point_hit": false, "checkpoint": null,
  "graph_version": "1.2.0",
  "sop_evidence": {"N1R": "...", "N1": "...", "N2": "...", "N3": "...", "N4": "...", "N5": "...", "N6": "...", "N7": "...", "N9": "...", "N8": "judge — ..."}
}
```

For a live result the parent (or a small transcription step) builds this
packet from the worker's result contract; the runner then decides
ACCEPT/REJECT. The packet is the machine-readable form of the result
contract — it does not replace the human-readable result.

## Acceptance rule

ACCEPT only when N1–N7, N9 and N1R all pass (mechanical) AND N8 carries a judge note.
A single mechanical fail ⇒ REJECT: return to the worker / respawn with a
parent-written post-mortem, inside the max-2-repair-cycles budget. A judge
note never upgrades a mechanical fail to a pass.

## Judge-labelled steps (and why)

- **N8 — quality / prose judgement.** No mechanical check exists for "is
  the reasoning sound, the prose clear, the judgement call good". It keeps
  the honest `judge` label (C10) — never a fake mechanical pass. The
  bypass risk is real and stated: a result can pass N1–N7, N9 and N1R mechanically
  and still be wrong in judgement. That is why N8's judge note is required
  for ACCEPT, and why the parent still spot-checks one citation per result
  (C8) and re-verifies load-bearing numbers itself.

## Granularity

9 mechanical nodes + 1 judge node — deliberately coarse: one node per
load-bearing SOP step, not one per micro-action. A finer graph becomes
checklist fatigue (the same failure the C19 warning names). A new SOP gets
its own graph of the same size, not an extension of this one.

## Test (pre-registered, run 9 Dec 2026)

- **Clean set:** 10 real past worker results, transcribed to packets
  (R01–R10; paths in `tests/generate_packets.py` and the w1 evidence
  report). Result: **10/10 ACCEPT, 0 false passes.**
- **Seeded set:** 13 violations, one per copy (manifest
  `tests/seeded-manifest.json`): untested/failed criterion with status
  complete (V01, V05, V11), sources emptied (V02), source pointer with no
  path/URL (V06), file outside write_scope (V03), read-only scope with
  files changed (V07), T3 proposal with no policy_check record (V04),
  policy deny but T3 executed (V09), brief missing approval_rule (V10),
  pause point hit with no checkpoint (V12), evidence pointer removed
  (V13). Result: **13/13 caught, each at its pre-registered node.**
- **Adoption bar (pre-registered):** ≥80% seeded caught AND 0 false passes
  on clean. **Met: 100% caught, 0 false passes → ADOPT.**
- **Re-run after the G-X3/G-X5 graph merges (gx-fixes-build-v1, 9 Dec 2026):**
  graph v1.2.0 (N9 + N1R added; all 23 packets regenerated with n/a
  pointers for the new nodes) — **0/10 false passes, 13/13 caught → ADOPT
  stands.**
- **N1R merge-time test (same run):** 10 past spawns (graph 1.1.0) 0 false
  flags (n/a); 3 seeded unrendered briefs (graph 1.2.0) flagged 3/3
  (missing sidecar, hash mismatch, renderer_exit != 0); 1 genuine-sidecar
  positive control passed. Fixtures + script in
  `runs/2026/12/gx-fixes-build-v1/n1r-merge-test/`.

## Known limitations (recorded, not hidden)

1. **N1 on historical packets is a field-presence check, not a renderer
   run.** The 10 test results predate the A8 renderer, so no rendered
   brief file exists for them; `brief_path` points at the run's evidence
   file as the spawn record. The renderer-exit-0 check applies to new
   spawns. This does not affect N2–N7.
2. **Packets are transcriptions.** The verifiers run on the structured
   packet, not on raw prose. A transcription error is a new failure mode;
   the parent spot-checks the transcription against the source file for
   any result it is about to accept (same discipline as the C8 spot-check).
3. **N3 is a pointer-form check, not a truth check.** A pointer that
   contains a "/" can still point at the wrong file. Resolution is the
   parent's spot-check, not the script's.
4. **Coverage is partial by construction.** Steps with no mechanical check
   (N8) stay unverified and can become the new bypass route. The graph
   makes the unverified part visible instead of hiding it behind a
   "followed the SOP" sentence.
5. **N9 and N1R are version-gated.** Packets authored under an older graph
   version pass those nodes as n/a (no security_gate decision / no
   sidecar could honestly exist for them). For graph ≥ 1.2.0 a missing
   sidecar is a FAIL, never n/a. The gate is the packet's `graph_version`
   field (missing ⇒ 1.0.0), not the file date — a packet that claims a
   newer version must carry real evidence. Node ids must be valid Python
   identifiers: the runner imports `verify_<id>`.
