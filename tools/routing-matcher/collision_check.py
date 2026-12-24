#!/usr/bin/env python3
"""Trigger round-3 collision check — orchestra-p4-fix-round3-v1 (9 Dec 2026).

Uses the CANONICAL matcher (tools/routing-matcher/routing_matcher.py —
no local copy here) and tests every round-3 candidate trigger against
all 43 known cases (RTC 10 + holdout v1 11 + holdout v2 11 + holdout
v3 11) for collisions that would create a NEW misroute.

A candidate is REJECTED if it fires on any case whose expected domain
differs from the candidate's domain, or on a null/general_bench case.
Precautionary rejections (zero hits + a broad generic collision surface,
or redundancy / instance-specificity) are documented with reasons, in
the round-2 `policy` tradition.

Also included: the generic-trigger audit (§2 of the design note) —
firing tables for the live single-word triggers `bug`, `feature`,
`workflow`, `paper`, `report`, `network`, `build` across the 43 cases.
`build` is REMOVED on measured harm (2 collisions); `feature` and
`report` are REMOVED on zero benefit + broad generic surface;
`bug`, `workflow`, `paper`, `network` are KEPT with evidence.

Full simulation: the ACCEPTED set + the three removals, applied to the
PRE-EDIT live routing (domain-routing.yaml.before in the run dir) —
so the simulation predicts the post-edit scores the live re-runs must
then confirm.

Usage: python3 collision_check.py
Exit 0 if no accepted candidate has a measured collision; prints the
full per-candidate collision table + audit table + simulation either way.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from routing_matcher import (  # noqa: E402
    load_cases, load_triggers, score_cases, trigger_matches,
)

ORCH = os.path.expanduser("~/workspace/muse-orchestra")
RUNDIR = os.path.join(ORCH, "runs/2026/12/orchestra-p4-fix-round3-v1")
HOLD = os.path.join(RUNDIR, "holdout")

SETS = [
    ("RTC", os.path.join(ORCH, "evaluations/routing-test-cases.jsonl")),
    ("H1", os.path.join(HOLD, "holdout-v1.jsonl")),
    ("H2", os.path.join(HOLD, "holdout-v2.jsonl")),
    ("H3", os.path.join(HOLD, "holdout-v3.jsonl")),
]

# --- round-3 candidates: (domain, trigger, source, decision, reason) --------
# decision "accept" = in the proposed live edit; "reject" = documented below.
CANDIDATES = [
    # build replacements (software) — bare `build` removed, L-032
    ("software", "build release", "build-repl", "accept",
     "fires H-02 (software), the actual phrase H-02 uses"),
    ("software", "build failed", "build-repl", "accept",
     "0 hits; English counterpart of H-02 'build ... gagal' (round-2 rotate precedent)"),
    ("software", "build error", "build-repl", "accept",
     "0 hits; failure-context counterpart of 'build failed'"),
    ("software", "build script", "build-repl", "reject",
     "0 hits + 'write a build script' is a make-request in any domain (H3-10 class)"),
    ("software", "build log", "build-repl", "reject",
     "0 hits + no source-case paraphrase; revisit if a holdout uses it"),
    # H3-01 (software) — plain Indonesian, no literal trigger
    ("software", "bayar", "H3-01", "accept",
     "Indonesian counterpart of existing trigger 'payment'; fires H3-01 only"),
    ("software", "cari penyebab", "H3-01", "accept",
     "multi-word context; fires H3-01 only (prefix rule: penyebab->penyebabnya)"),
    ("software", "tombol bayar", "H3-01", "accept",
     "multi-word payment-UI context; fires H3-01 only"),
    ("software", "perbaiki kode", "H3-01", "reject",
     "0 hits — does NOT fire on its own source case: 'kodenya' != 'kode', "
     "4-letter trigger gets no prefix tolerance (matcher finding)"),
    ("software", "perbaiki", "H3-01", "reject",
     "MEASURED: 4 collisions (RTC-001, H-05, H-N1, H2-11) — the trap, quantified"),
    ("software", "error", "H3-01", "reject",
     "1 hit but generic surface ('my game shows an error'); H3-01 already fixed by 3 triggers"),
    ("software", "kasir", "H3-01", "reject",
     "instance-specific (the app happens to be a cashier app); no generalisation"),
    ("software", "aplikasi kasir", "H3-01", "reject",
     "instance-specific, same as 'kasir'"),
    # H3-03 (security) — winner-mismatch via incidental `build`
    ("security", "security", "H3-03", "accept",
     "the domain's own name (like bare 'seo'/'linux'/'password'); fires H3-03 only"),
    ("security", "security weakness", "H3-03", "accept",
     "review-context pair; plural rule covers 'security weaknesses'"),
    ("security", "login flow", "H3-03", "reject",
     "ambiguous: 'implement a login flow' is software, 'review a login flow' is security"),
    ("security", "weakness", "H3-03", "reject",
     "generic ('weaknesses of my argument'); covered by 'security weakness'"),
    # H3-05 (finance_research) — English, no literal trigger
    ("finance_research", "share price", "H3-05", "accept",
     "generic English finance phrasing; fires H3-05 only"),
    ("finance_research", "ihsg", "H3-05", "accept",
     "the Indonesian market index itself (unlike single ticker BBCA)"),
    ("finance_research", "price movement", "H3-05", "accept",
     "genuine finance-research phrase; fires H3-05 only"),
    ("finance_research", "stock", "H3-05", "reject",
     "0 hits + generic surface ('in stock', 'stock photos', 'stock up') — policy precedent"),
    ("finance_research", "bbca", "H3-05", "reject",
     "instance-specific single ticker (H-04 precedent: no instance names)"),
    ("finance_research", "index", "H3-05", "reject",
     "generic: database index (software), index page (seo) — demonstrable surface"),
    ("finance_research", "share price movement", "H3-05", "reject",
     "redundant subset of accepted 'share price'"),
]

# --- generic-trigger audit (live single-word triggers) ----------------------
# (trigger, domain, verdict) — verdict justified by the firing table below.
AUDIT = [
    ("build", "software", "REMOVE — measured harm: 2 collisions (H3-03, H3-10)"),
    ("bug", "software", "KEEP — 0 fires / 0 collisions; narrow surface (task 'bug' = defect)"),
    ("feature", "software", "REMOVE — 0 fires + prefix-matches 'featured' (press/SEO surface)"),
    ("workflow", "software", "KEEP — fires H-02 only; load-bearing after 'build' removal"),
    ("paper", "academic_nlp", "KEEP — fires H2-06 only, same domain"),
    ("report", "documentation_ops", "REMOVE — 0 fires + verb use + prefix 'reporting' (any domain)"),
    ("network", "linux_android", "KEEP — 0 fires / 0 collisions; domain-subject word"),
]


def main():
    cases = load_cases(SETS)
    print(f"{len(cases)} cases loaded (RTC + holdout v1 + v2 + v3)\n")

    print("Per-candidate collision table (fires = cases where the trigger matches):")
    print("  COLLISION = fires on a case whose expected domain differs, or on a")
    print("  null/general_bench case (a new misroute / false positive).\n")
    measured_rejections = []
    accepted = []
    for dom, trig, src, decision, reason in CANDIDATES:
        fires = [c for c in cases if trigger_matches(trig, c["_tokens"])]
        collisions = [c for c in fires if c.get("expected_domain") != dom]
        fire_str = ", ".join(f"{c['_set']}:{c['task_id']}({c.get('expected_domain')})"
                             for c in fires) or "—"
        coll_str = ", ".join(f"{c['_set']}:{c['task_id']}({c.get('expected_domain')})"
                             for c in collisions) or "—"
        status = decision.upper()
        if decision == "accept":
            accepted.append((dom, trig))
            if collisions:
                measured_rejections.append((dom, trig))
        print(f"[{status:6}] {dom:18} {trig!r:24} src={src:10} "
              f"fires=[{fire_str}] collisions=[{coll_str}]")
        print(f"         reason: {reason}")

    print("\nGeneric-trigger audit (live single-word triggers, 43 cases):")
    for trig, dom, verdict in AUDIT:
        fires = [c for c in cases if trigger_matches(trig, c["_tokens"])]
        coll = [c for c in fires if c.get("expected_domain") != dom]
        fire_str = ", ".join(f"{c['_set']}:{c['task_id']}({c.get('expected_domain')})"
                             for c in fires) or "—"
        coll_str = ", ".join(f"{c['_set']}:{c['task_id']}({c.get('expected_domain')})"
                             for c in coll) or "—"
        print(f"  {dom:18} {trig!r:12} fires=[{fire_str}] collisions=[{coll_str}] -> {verdict}")

    # --- full simulation: accepted set + removals, on PRE-EDIT routing -----
    print("\nFull simulation (accepted set + removals, pre-edit routing):")
    trig = load_triggers(os.path.join(RUNDIR, "domain-routing.yaml.before"))
    for dom, t in accepted:
        trig[dom].append(t)
    trig["software"] = [t for t in trig["software"] if t not in ("build", "feature")]
    trig["documentation_ops"] = [t for t in trig["documentation_ops"] if t != "report"]
    ok_all = True
    for set_name, _ in SETS:
        rows = [c for c in cases if c["_set"] == set_name]
        scored, wm = score_cases(trig, rows)
        passed = sum(1 for r in scored if r["passed"])
        ok_all &= passed == len(rows) and not wm
        for r in scored:
            print(f"  {'PASS' if r['passed'] else 'FAIL'} {set_name} {r['task_id']:6} "
                  f"exp={str(r['expected']):20} hits={r['hits'] if r['hits'] else '{}'}"
                  f" winner={r['winner'] if r['winner'] else ('TIE' if r['tie'] else 'none')}")
        print(f"  {set_name}: {passed}/{len(rows)} passed; winner mismatches: {wm if wm else 'none'}")

    print(f"\nAccepted: {len(accepted)}  "
          f"Measured collisions in accepted set: {measured_rejections or 'none'}")
    print(f"Simulation all-43 pass: {ok_all}")
    sys.exit(0 if not measured_rejections and ok_all else 1)


if __name__ == "__main__":
    main()
