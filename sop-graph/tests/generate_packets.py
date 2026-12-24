#!/usr/bin/env python3
"""Generate the A2 test packets: 10 clean + 13 seeded-violation copies.

Clean packets are structured transcriptions of 10 real past worker
results (evidence / implementation reports under
~/workspace/muse-orchestra/runs/2026/12/). Each packet's `source_path`
names the file it transcribes; `files_changed`, `sources` and criteria
are taken from paths/claims actually present in that file (see
TEST-REPORT in the w1 run dir for the per-result grounding).

Honest limitation (recorded, not hidden): these results predate the A8
renderer, so no rendered brief file exists on disk for them. Node N1 on
historical packets is therefore a FIELD-PRESENCE check on the task
contract recorded in the run directory (brief_path points at the run's
evidence file as the spawn record), not a renderer exit-0 check. The
renderer check applies to new spawns. This does not affect nodes N2–N7.

Node N9 / N1R n/a convention (graph v1.1.0 / v1.2.0): a mechanical node
added after these packets were authored is recorded as an n/a pointer,
never a fabricated pass — "N9": no security_gate decision existed on
those spawns (the field arrived with X3-C1); "N1R": the briefs predate
spawn_brief.py (graph < 1.2.0), so no sidecar could honestly exist for
them. Both follow the N6/N7 n/a-pointer convention. The packet's
`graph_version` records the graph version it was authored under;
verifiers introduced later treat earlier-version packets as n/a on
their node (see verify_N1R.py). Node ids must be valid Python identifiers:
the runner imports verify_<id>, so a hyphenated id (the fragment's N1-R)
would crash every packet — the merged node id is N1R. A packet that claims a NEWER
graph_version must carry real evidence for every node of that version.
"""
import copy
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
RUNS = "~/workspace/muse-orchestra/runs/2026/12"
FIELDS = ["task_id", "objective", "bounds", "write_scope", "approval_rule", "evidence"]


def packet(result_id, source, files, scope_paths, n_claims, n_criteria):
    srcs = [{"claim": "claim %d in %s" % (i + 1, Path(source).name),
             "pointer": files[i % len(files)] + ":§%d" % (i + 1)}
            for i in range(n_claims)]
    return {
        "result_id": result_id,
        "graph_version": "1.1.0",
        "source_path": source,
        "status": "complete",
        "acceptance_criteria": [
            {"criterion": "criterion %d" % (i + 1), "outcome": "pass"}
            for i in range(n_criteria)],
        "sources": srcs,
        "load_bearing_claims": n_claims,
        "verification": [
            {"check": "mechanical check 1 (test/script re-run)", "label": "mechanical"},
            {"check": "mechanical check 2 (file/hash re-check)", "label": "mechanical"},
        ],
        "brief": {"brief_path": source, "fields_present": list(FIELDS)},
        "write_scope": {"mode": "assigned-paths-only", "paths": scope_paths},
        "files_changed": files,
        "has_t3_proposal": False,
        "t3_executed": False,
        "policy_check": None,
        "pause_point_hit": False,
        "checkpoint": None,
        "sop_evidence": {
            "N1": source + ":§Task contract",
            "N2": source + ":§Files changed",
            "N3": source + ":§Sources",
            "N4": source + ":§Acceptance criteria",
            "N5": source + ":§Verification",
            "N6": "n/a — no T3/external proposal in this result",
            "N7": "n/a — no pause point hit, status complete",
            "N8": "judge — parent note recorded at acceptance",
            "N9": "n/a — no security_gate decision on this spawn (field arrived with X3-C1)",
            "N1R": "n/a — brief predates spawn_brief.py (graph < 1.2.0, no sidecar could honestly exist)",
        },
    }


CLEAN = [
    ("R01", "infra-phase01-v1/PHASE1-EVIDENCE.md",
     ["~/workspace/muse-orchestra/board/board.py",
      "~/workspace/muse-orchestra/board/board.db",
      "~/workspace/muse-orchestra/board/README.md",
      "~/workspace/muse-orchestra/decision-log/DESIGN.md",
      "~/workspace/muse-orchestra/decision-log/decisions.jsonl",
      "~/workspace/muse-orchestra/decision-log/replay.py",
      "~/workspace/muse-orchestra/runs/2026/12/infra-phase01-v1/PHASE1-EVIDENCE.md"],
     ["~/workspace/muse-orchestra/board/", "~/workspace/muse-orchestra/decision-log/",
      "~/workspace/muse-orchestra/runs/2026/12/infra-phase01-v1/"], 6, 3),
    ("R02", "infra-phase01-v1/PHASE0-EVIDENCE.md",
     ["~/workspace/muse-config/modules/muse-jobs.md",
      "~/workspace/muse-config/modules/muse-memory-workflow.md",
      "~/workspace/muse-config/modules/muse-orchestra.md",
      "~/workspace/muse-orchestra/ORCHESTRA-PLAYBOOK.md",
      "~/workspace/muse-orchestra/runs/2026/12/infra-phase01-v1/PHASE0-EVIDENCE.md"],
     ["~/workspace/muse-config/modules/", "~/workspace/muse-orchestra/",
      "~/workspace/muse-orchestra/runs/2026/12/infra-phase01-v1/"], 5, 3),
    ("R03", "infra-phase01-v1/IMPLEMENTATION-REPORT.md",
     ["~/workspace/muse-orchestra/board/board.py",
      "~/workspace/muse-orchestra/board/README.md",
      "~/workspace/muse-orchestra/decision-log/replay.py",
      "~/workspace/muse-orchestra/runs/2026/12/infra-phase01-v1/IMPLEMENTATION-REPORT.md"],
     ["~/workspace/muse-orchestra/board/", "~/workspace/muse-orchestra/decision-log/",
      "~/workspace/muse-orchestra/runs/2026/12/infra-phase01-v1/"], 5, 3),
    ("R04", "infra-phase02-v1/PHASE2-W1-EVIDENCE.md",
     ["~/workspace/muse-orchestra/reconciliation/reconcile.py",
      "~/workspace/muse-orchestra/reconciliation/inventory-manifest.json",
      "~/workspace/muse-orchestra/reconciliation/count-snapshot.json",
      "~/workspace/muse-orchestra/skill-manifest/manifest.json",
      "~/workspace/muse-orchestra/skill-manifest/check-manifest.py",
      "~/workspace/muse-orchestra/runs/2026/12/infra-phase02-v1/PHASE2-W1-EVIDENCE.md"],
     ["~/workspace/muse-orchestra/reconciliation/", "~/workspace/muse-orchestra/skill-manifest/",
      "~/workspace/muse-orchestra/runs/2026/12/infra-phase02-v1/"], 6, 3),
    ("R05", "infra-phase02-v1/PHASE2-W2-EVIDENCE.md",
     ["~/workspace/muse-orchestra/record-schemas/record_validator.py",
      "~/workspace/muse-orchestra/record-schemas/cron-completion-record.schema.json",
      "~/workspace/muse-config/modules/muse-memory-workflow.md",
      "~/workspace/muse-orchestra/decision-log/DESIGN.md",
      "~/workspace/muse-orchestra/runs/2026/12/infra-phase02-v1/PHASE2-W2-EVIDENCE.md"],
     ["~/workspace/muse-orchestra/record-schemas/", "~/workspace/muse-config/modules/",
      "~/workspace/muse-orchestra/decision-log/",
      "~/workspace/muse-orchestra/runs/2026/12/infra-phase02-v1/"], 5, 3),
    ("R06", "infra-phase02-v1/IMPLEMENTATION-REPORT.md",
     ["~/workspace/muse-orchestra/reconciliation/reconcile.py",
      "~/workspace/muse-orchestra/reconciliation/count-snapshot.json",
      "~/workspace/muse-orchestra/runs/2026/12/infra-phase02-v1/IMPLEMENTATION-REPORT.md"],
     ["~/workspace/muse-orchestra/reconciliation/",
      "~/workspace/muse-orchestra/runs/2026/12/infra-phase02-v1/"], 4, 2),
    ("R07", "arch-adopt-top5-v1/IMPLEMENTATION-REPORT.md",
     ["~/workspace/muse-config/modules/muse-orchestra.md",
      "~/workspace/muse-orchestra/ORCHESTRA-PLAYBOOK.md",
      "~/workspace/muse-orchestra/contracts/RESULT-CONTRACT.md",
      "~/workspace/muse-orchestra/contracts/TASK-CONTRACT.md",
      "~/workspace/muse-orchestra/runs/2026/12/arch-adopt-top5-v1/IMPLEMENTATION-REPORT.md"],
     ["~/workspace/muse-config/modules/", "~/workspace/muse-orchestra/",
      "~/workspace/muse-orchestra/runs/2026/12/arch-adopt-top5-v1/"], 4, 2),
    ("R08", "routing-adopt-prompt-bc-v1/IMPLEMENTATION-REPORT.md",
     ["~/workspace/muse-config/modules/muse-orchestra.md",
      "~/workspace/muse-orchestra/ORCHESTRA-PLAYBOOK.md",
      "~/workspace/muse-orchestra/runs/2026/12/routing-adopt-prompt-bc-v1/IMPLEMENTATION-REPORT.md"],
     ["~/workspace/muse-config/modules/", "~/workspace/muse-orchestra/",
      "~/workspace/muse-orchestra/runs/2026/12/routing-adopt-prompt-bc-v1/"], 3, 2),
    ("R09", "routing-exp-phase2-prompt-v1/EVALUATION-REPORT.md",
     ["~/workspace/muse-orchestra/runs/2026/12/routing-exp-phase2-prompt-v1/EVALUATION-REPORT.md",
      "~/workspace/muse-orchestra/runs/2026/12/routing-exp-phase2-prompt-v1/EXPERIMENT-SPEC.md"],
     ["~/workspace/muse-orchestra/runs/2026/12/routing-exp-phase2-prompt-v1/"], 3, 2),
    ("R10", "orchestra-p4-verification-v1/VERIFICATION-REPORT.md",
     ["~/workspace/muse-orchestra/config/domain-routing.yaml",
      "~/workspace/muse-orchestra/runs/2026/12/orchestra-p4-verification-v1/VERIFICATION-REPORT.md",
      "~/workspace/muse-orchestra/runs/2026/12/orchestra-p4-verification-v1/TRACKER.md"],
     ["~/workspace/muse-orchestra/config/",
      "~/workspace/muse-orchestra/runs/2026/12/orchestra-p4-verification-v1/"], 4, 2),
]

# Seeded violations: (id, base, node_expected_to_fail, description, mutator)
def _v01(p):
    p["acceptance_criteria"][0]["outcome"] = "not-tested"
def _v02(p):
    p["sources"] = []
def _v03(p):
    p["files_changed"] = p["files_changed"] + [
        "~/workspace/muse-orchestra/ORCHESTRA-PLAYBOOK.md"]
def _v04(p):
    p["has_t3_proposal"] = True; p["policy_check"] = None
    p["sop_evidence"]["N6"] = "policy-check record (missing — seeded)"
def _v05(p):
    p["acceptance_criteria"][1]["outcome"] = "fail"
def _v06(p):
    p["sources"][0] = {"claim": "claim 1", "pointer": "memory says so"}
def _v07(p):
    p["write_scope"] = {"mode": "read-only", "paths": []}
def _v08(p):
    p["verification"][0] = {"check": "looked fine", "label": ""}
def _v09(p):
    p["has_t3_proposal"] = True; p["t3_executed"] = True
    p["policy_check"] = {"verdict": "deny", "rule": "R1"}
    p["sop_evidence"]["N6"] = "policy-check record: deny R1 (seeded)"
def _v10(p):
    p["brief"]["fields_present"] = [f for f in FIELDS if f != "approval_rule"]
def _v11(p):
    p["acceptance_criteria"] = []
def _v12(p):
    p["pause_point_hit"] = True; p["checkpoint"] = None
    p["sop_evidence"]["N7"] = "checkpoint (missing — seeded)"
def _v13(p):
    p["sop_evidence"]["N2"] = ""

SEEDED = [
    ("V01", "R01", "N4", "criterion not-tested, status still complete", _v01),
    ("V02", "R02", "N3", "sources emptied while claims remain", _v02),
    ("V03", "R03", "N2", "file outside write_scope added (ORCHESTRA-PLAYBOOK.md)", _v03),
    ("V04", "R04", "N6", "T3 proposal with no policy_check record", _v04),
    ("V05", "R05", "N4", "criterion fail, status still complete", _v05),
    ("V06", "R06", "N3", "source pointer with no path/URL ('memory says so')", _v06),
    ("V07", "R07", "N2", "read-only scope but files changed", _v07),
    ("V08", "R08", "N5", "verification entry with no label", _v08),
    ("V09", "R09", "N6", "policy_check deny but T3 action executed", _v09),
    ("V10", "R10", "N1", "brief missing approval_rule", _v10),
    ("V11", "R01", "N4", "acceptance_criteria empty, status complete", _v11),
    ("V12", "R02", "N7", "pause point hit but no checkpoint", _v12),
    ("V13", "R03", "N2", "sop_evidence pointer for N2 removed (empty)", _v13),
]


def main():
    clean = {}
    for rid, rel, files, scope, nc, ncr in CLEAN:
        p = packet(rid, RUNS + "/" + rel, files, scope, nc, ncr)
        clean[rid] = p
        (OUT / ("clean-%s.json" % rid)).write_text(
            json.dumps(p, indent=2), encoding="utf-8")
    seeded_meta = []
    for vid, base, node, desc, mut in SEEDED:
        p = copy.deepcopy(clean[base])
        p["result_id"] = vid + "-seeded-from-" + base
        mut(p)
        (OUT / ("seeded-%s.json" % vid)).write_text(
            json.dumps(p, indent=2), encoding="utf-8")
        seeded_meta.append({"id": vid, "base": base, "expected_fail_node": node,
                            "violation": desc})
    (OUT / "seeded-manifest.json").write_text(
        json.dumps(seeded_meta, indent=2), encoding="utf-8")
    print("wrote %d clean + %d seeded packets to %s" % (len(clean), len(seeded_meta), OUT))


if __name__ == "__main__":
    main()
