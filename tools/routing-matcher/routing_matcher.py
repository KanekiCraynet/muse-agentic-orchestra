"""Canonical lexical routing matcher — Muse Agentic Orchestra.

Single canonical copy of the routing matcher, created in P4 fix round 3
(9 Dec 2026, run dir ``runs/2026/12/orchestra-p4-fix-round3-v1/``).
Before round 3 the matcher existed only as divergent copies inside run
directories (pilot, re-pilot, verification v1, fix round 2); round 2
found no canonical home for it and flagged the decision as open
(TRIGGER-ROUND2-DESIGN.md §5/§8). Round 3 decides: THIS module is the
canonical matcher. All round-3 instruments import from here; no
round-3 instrument contains its own copy of ``normalize`` / ``tokens`` /
``trigger_matches``.

Matcher semantics (unchanged from round 2 — relocation only, no
behaviour change; see the isolation test in the round-3 design note):
token-sequence matching, NOT raw substring. Normalise: lowercase,
``_`` -> `` ``, ``-`` -> `` ``. Tokenise text and trigger with
``[a-z0-9]+``. A trigger matches iff its word sequence appears as a
consecutive subsequence of the text tokens, where each trigger word
matches a text token by exact equality, plural (``+s`` / ``+es``), or —
only for trigger words of length >= 5 — as a prefix of the token
(``model`` -> ``modeling``, needed by RTC-006 ``threat model`` vs
"threat modeling").

History: round 1 used raw substring (``trigger in text.lower()``);
round 2 replaced it after bare ``api`` misrouted both ways (L-031)
and removed bare ``api`` in favour of multi-word context triggers;
round 3 did the same for bare ``build`` (L-032).

Tie-break (live header decision 7 Dec 2026, unchanged): most-hits-wins;
tie -> coordinator decides from semantic judgment.

Status: lexical auto-routing stays OFF. These triggers are a
coordinator routing aid, not autonomous dispatch. Baseline retriever
default untouched.

Usage (import-safe; running the file prints a self-test)::

    python3 routing_matcher.py
    from routing_matcher import trigger_matches, tokens, load_triggers

No external calls, no credentials, no writes.
"""
import json
import os
import re

import yaml

ORCH = os.path.expanduser("~/workspace/muse-orchestra")
DEFAULT_ROUTING = os.path.join(ORCH, "config/domain-routing.yaml")

# --- matcher (semantics frozen since round 2) -------------------------------


def normalize(text):
    return text.lower().replace("_", " ").replace("-", " ")


def tokens(text):
    return re.findall(r"[a-z0-9]+", normalize(text))


def _word_match(tword, word):
    """One trigger word vs one text token: exact, plural (+s/+es), or a
    >=5-letter trigger word as a prefix of a longer token (model->modeling)."""
    if tword == word:
        return True
    if word == tword + "s" or word == tword + "es":
        return True
    if len(tword) >= 5 and word.startswith(tword):
        return True
    return False


def trigger_matches(trigger, text_tokens):
    tw = tokens(trigger)
    if not tw:
        return False
    n = len(tw)
    for i in range(len(text_tokens) - n + 1):
        if all(_word_match(tw[j], text_tokens[i + j]) for j in range(n)):
            return True
    return False


# --- routing / case helpers (shared by all instruments) ---------------------


def load_triggers(routing_path=DEFAULT_ROUTING):
    """Domain -> [trigger, ...] (lowercased) from a domain-routing.yaml.

    ``orchestration_support.triggers`` is read as domain
    ``orchestra-maintenance`` (it lives outside ``routing.*``).
    """
    with open(routing_path) as f:
        routing = yaml.safe_load(f)
    trig = {}
    for dom, spec in (routing.get("routing") or {}).items():
        trig[dom] = [t.lower() for t in spec.get("triggers", [])]
    orch = routing.get("orchestration_support") or {}
    if orch.get("triggers"):
        trig["orchestra-maintenance"] = [t.lower() for t in orch["triggers"]]
    return trig


def load_cases(paths):
    """Load (set_name, path) JSONL case files; each case gains ``_set``
    and pre-tokenised ``_tokens``."""
    cases = []
    for set_name, path in paths:
        with open(path) as f:
            for line in f:
                if line.strip():
                    c = json.loads(line)
                    c["_set"] = set_name
                    c["_tokens"] = tokens(c["task_text"])
                    cases.append(c)
    return cases


def hits_for(trig, text_tokens):
    """{domain: [matched triggers]} for one case (empty domains dropped)."""
    hits = {d: [t for t in ts if trigger_matches(t, text_tokens)]
            for d, ts in trig.items()}
    return {d: ts for d, ts in hits.items() if ts}


def winner_of(hits):
    """most-hits-wins; returns (winner_or_None, is_tie). No hits -> (None, False)."""
    if not hits:
        return None, False
    best = max(len(ts) for ts in hits.values())
    leaders = sorted(d for d, ts in hits.items() if len(ts) == best)
    if len(leaders) == 1:
        return leaders[0], False
    return None, True


def score_cases(trig, cases):
    """Membership semantics (headline checks): a case passes iff its
    expected domain is among the hit domains, or — for expected None /
    general_bench — iff no domain fires. Returns (rows, winner_mismatches).
    A winner-mismatch is recorded when a winner exists and != expected."""
    rows = []
    winner_mismatch = []
    for c in cases:
        exp = c.get("expected_domain")
        hits = hits_for(trig, c["_tokens"])
        win, tie = winner_of(hits)
        if exp not in (None, "general_bench") and win is not None and win != exp:
            winner_mismatch.append(c["task_id"])
        ok = (len(hits) == 0) if exp in (None, "general_bench") else (exp in hits)
        rows.append({"task_id": c["task_id"], "set": c["_set"],
                     "passed": bool(ok), "expected": exp, "hits": hits,
                     "winner": win, "tie": tie})
    return rows, winner_mismatch


def main():
    # Self-test: the matcher cases the design note relies on.
    assert trigger_matches("threat model", tokens("threat modeling review"))
    assert trigger_matches("unit test", tokens("cover it with unit tests"))
    assert not trigger_matches("api", tokens("rapid capital"))  # no longer a trigger; substring must not fire
    assert trigger_matches("build failed", tokens("the build failed in CI"))
    assert not trigger_matches("build failed", tokens("build me a game"))
    assert not trigger_matches("perbaiki kode", tokens("perbaiki kodenya"))
    assert trigger_matches("cari penyebab", tokens("cari penyebabnya dan perbaiki"))
    assert trigger_matches("share price", tokens("BBCA's share price movement"))
    print("routing_matcher self-test: all assertions passed "
          "(matcher semantics = round 2, relocated to canonical home)")


if __name__ == "__main__":
    main()
