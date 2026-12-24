# tools/routing-matcher/ — canonical lexical routing matcher

**Decision (P4 fix round 3, 9 Dec 2026): this directory is the single
canonical home of the routing matcher.** Before round 3 the matcher
existed only as copies inside run directories (pilot, re-pilot,
verification v1, fix round 2); round 2 found no canonical matcher
outside run dirs and left the location decision open
(`TRIGGER-ROUND2-DESIGN.md` §5/§8). Round 3 closes it.

## Why here

- `tools/` already holds the orchestra's shared instruments
  (`guardrails.py`, `test_guardrails.py`, `build_registry.py`,
  `validate_registry.py`, …) — the matcher is a shared instrument of
  the same kind, not run output and not config.
- `config/` was rejected: it holds declarative routing data
  (`domain-routing.yaml`, policy), not code; putting the matcher there
  would mix code with data and invite a second copy next to the YAML.
- A run dir was rejected: that is exactly the drift round 2
  documented — each round copying the previous round's instruments.
- `evaluations/` was rejected: it holds test cases and the rubric,
  not the matcher.

## Contents

- `routing_matcher.py` — the matcher (`normalize` / `tokens` /
  `trigger_matches`) plus shared helpers (`load_triggers`,
  `load_cases`, `hits_for`, `winner_of`, `score_cases`). Import-safe;
  `python3 routing_matcher.py` runs a self-test.
- `run_p4a.py`, `run_holdout.py`, `test_routing.py`,
  `collision_check.py` — the round-3 runners. They import the matcher
  from this directory (via `sys.path`) and contain **no** copy of the
  matcher functions.

## Rules going forward

1. **One copy.** Any future round edits the matcher HERE and re-runs
   the round's instruments against it. Do not copy the matcher into a
   run dir; a run dir holds results, the design doc, diff/backup, and
   a pointer to this location.
2. **Semantics frozen unless a design note says otherwise.** The
   matcher semantics are round 2's (token-sequence, plural/prefix
   tolerance). Changing them requires a design note + an isolation
   test (old triggers + new matcher) proving behaviour-neutrality or
   documenting the intended change.
3. **The YAML is data, this is code.** Trigger lists live in
   `config/domain-routing.yaml`; matching logic lives here. Neither
   file duplicates the other.
4. **Playbook reference update is a coordinator follow-up** (round 3
   did not edit `ORCHESTRA-PLAYBOOK.md`): the playbook should point
   at this directory as the canonical matcher location.
