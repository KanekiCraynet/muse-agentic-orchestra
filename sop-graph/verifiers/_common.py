"""Shared helpers for spawn-review SOP verifiers (stdlib only).

Each verifier module exposes check(packet) -> (passed: bool, reason: str).
`packet` is the structured transcription of a worker's result contract
(see sop-graph/README.md for the packet schema). Verifiers are
deterministic field checks, never judgements.
"""
import json
import os

HOME = os.path.expanduser("~")


def expand(path):
    """Expand ~ and make absolute against the workspace home."""
    if not isinstance(path, str):
        return ""
    p = os.path.expanduser(path)
    return os.path.normpath(p)


def under(path, scope):
    """True if `path` is exactly `scope` or inside it (prefix match)."""
    p, s = expand(path), expand(scope)
    return p == s or p.startswith(s.rstrip("/") + "/")
