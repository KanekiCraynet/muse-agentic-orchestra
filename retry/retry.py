#!/usr/bin/env python3
"""Retry discipline helper (B6). Stdlib only.

One retry loop, configured in one place. Never stack two retry loops
(helper + caller, helper + worker) -- the caller configures this one and
does not add its own.

Rules implemented (doctrine: muse-config/modules/muse-connectors.md,
"Retry discipline (B6)"):
  - Classify first: transient (network blip, 5xx, timeout) -> retry with
    capped full-jitter exponential backoff; permanent -> fail fast, no retry.
  - delay_n = min(max_delay, base_delay * 2 ** (n - 1)), full jitter:
    the actual sleep is uniform(0, delay_n). Defaults: base 1 s, cap 300 s
    (5 min); max_attempts default 3.
  - After the last attempt, a clear final failed state is recorded via the
    on_final_failure hook (and/or written to a file), then RetryExhausted
    is raised. The caller alerts from that record; the helper never sends
    mail or chat itself.
  - Idempotency: one key is generated (or supplied) per logical operation
    and the SAME key is passed to every attempt. A retried operation must
    be harmless because the key dedupes it -- the helper guarantees the
    key is stable across attempts; the operation itself must honour it.
  - T3 retries re-check approval before re-executing: pass approval_check,
    a callable returning True/False; it is called before every retry
    attempt, not just the first. A False answer stops the loop with
    RetryAborted -- no re-execution without a fresh approval check.
  - L-047 stands: a RAM-blocked retry is single-attempt by rule. Do not
    use this helper to re-attempt a RAM-blocked model load in a busy
    window; that failure is permanent for the window, not transient.

The helper is transport-agnostic: it retries a callable. Classification of
an exception is by type (TransientError / PermanentError wrappers, or the
caller's classifier) and, for message-based errors, by marker substrings
via classify_message().
"""

import json
import random
import time
import uuid
from pathlib import Path


class TransientError(Exception):
    """A failure that may succeed on retry (network blip, 5xx, timeout)."""


class PermanentError(Exception):
    """A failure that will not succeed on retry (4xx, bad input, bad protocol)."""


class RetryExhausted(Exception):
    """All attempts failed. Carries the final failed state."""

    def __init__(self, message, *, attempts, last_error, idempotency_key,
                 final_state):
        super().__init__(message)
        self.attempts = attempts
        self.last_error = last_error
        self.idempotency_key = idempotency_key
        self.final_state = final_state


class RetryAborted(Exception):
    """Stopped before exhausting attempts (e.g. T3 approval re-check failed)."""

    def __init__(self, message, *, attempts, last_error, idempotency_key):
        super().__init__(message)
        self.attempts = attempts
        self.last_error = last_error
        self.idempotency_key = idempotency_key


# Message markers for errors that carry no type (e.g. McpError strings).
TRANSIENT_MARKERS = (
    "did not complete",   # mem0 client: URLError / timeout path
    "timed out",
    "timeout",
    "connection reset",
    "connection refused",
    "temporarily unavailable",
    "HTTP 429",
    "HTTP 500",
    "HTTP 502",
    "HTTP 503",
    "HTTP 504",
)
PERMANENT_MARKERS = (
    "HTTP 400",
    "HTTP 401",
    "HTTP 403",
    "HTTP 404",
    "HTTP 422",
    "redirected",
    "invalid JSON-RPC",
    "wrong request ID",
    "did not accept",
    "not negotiate",
)


def classify_message(message):
    """Classify a plain error message. Returns 'transient', 'permanent', or None."""
    text = str(message).casefold()
    for marker in PERMANENT_MARKERS:
        if marker.casefold() in text:
            return "permanent"
    for marker in TRANSIENT_MARKERS:
        if marker.casefold() in text:
            return "transient"
    return None


def classify(exc, *, classifier=None):
    """Classify an exception. Returns 'transient' or 'permanent'.

    Order: explicit wrapper types first, then the caller's classifier,
    then message markers, then the builtin type table. Unknown errors are
    'permanent' -- fail fast rather than retrying something unexamined.
    """
    if isinstance(exc, PermanentError):
        return "permanent"
    if isinstance(exc, TransientError):
        return "transient"
    if classifier is not None:
        verdict = classifier(exc)
        if verdict in ("transient", "permanent"):
            return verdict
    verdict = classify_message(exc)
    if verdict is not None:
        return verdict
    if isinstance(exc, (TimeoutError, ConnectionError)):
        return "transient"
    return "permanent"


def backoff_delay(attempt, *, base_delay=1.0, max_delay=300.0, rng=None):
    """Full-jitter exponential backoff for retry number `attempt` (1-based).

    delay_n = min(max_delay, base_delay * 2 ** (n - 1)); actual sleep is
    uniform(0, delay_n). Returns 0.0 for attempt < 1 (no wait before the
    first attempt).
    """
    if attempt < 1:
        return 0.0
    cap = min(max_delay, base_delay * (2 ** (attempt - 1)))
    source = rng if rng is not None else random
    return source.uniform(0, cap)


def write_final_state(path, record):
    """Append one final-failed-state record (JSON line) to `path`."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    return path


def retry(fn, *, max_attempts=3, base_delay=1.0, max_delay=300.0,
          classifier=None, idempotency_key=None, on_attempt=None,
          on_final_failure=None, approval_check=None,
          sleep=time.sleep, rng=None):
    """Run fn(attempt, idempotency_key) with the B6 retry discipline.

    fn is called as fn(attempt, idempotency_key) where attempt is 1-based
    and idempotency_key is the same string on every attempt. fn must use
    that key so a retried side effect dedupes to one logical operation.

    Returns fn's return value on success. On permanent failure, or after
    max_attempts transient failures, raises RetryExhausted with the final
    state (also delivered to on_final_failure, if given). If approval_check
    is given it is called before every retry attempt; a False answer raises
    RetryAborted without re-executing.
    """
    if max_attempts < 1:
        raise ValueError("max_attempts must be >= 1")
    key = idempotency_key if idempotency_key is not None else str(uuid.uuid4())
    last_error = None
    for attempt in range(1, max_attempts + 1):
        if on_attempt is not None:
            on_attempt(attempt, key)
        try:
            return fn(attempt, key)
        except Exception as error:  # noqa: BLE001 - classification decides
            last_error = error
            if classify(error, classifier=classifier) == "permanent":
                state = {
                    "status": "failed",
                    "kind": "permanent",
                    "attempts": attempt,
                    "idempotency_key": key,
                    "error": str(error),
                }
                if on_final_failure is not None:
                    on_final_failure(state)
                raise RetryExhausted(
                    f"permanent failure on attempt {attempt}: {error}",
                    attempts=attempt, last_error=error,
                    idempotency_key=key, final_state=state,
                ) from error
            if attempt >= max_attempts:
                state = {
                    "status": "failed",
                    "kind": "transient-exhausted",
                    "attempts": attempt,
                    "idempotency_key": key,
                    "error": str(error),
                }
                if on_final_failure is not None:
                    on_final_failure(state)
                raise RetryExhausted(
                    f"transient failure, {attempt} attempts exhausted: {error}",
                    attempts=attempt, last_error=error,
                    idempotency_key=key, final_state=state,
                ) from error
            sleep(backoff_delay(attempt, base_delay=base_delay,
                                max_delay=max_delay, rng=rng))
            # Fresh check AFTER backoff, immediately before re-execution:
            # approval revoked during the sleep must stop the retry.
            if approval_check is not None and not approval_check():
                raise RetryAborted(
                    "approval re-check failed before retry; not re-executing",
                    attempts=attempt, last_error=error,
                    idempotency_key=key,
                ) from error
    raise AssertionError("unreachable")  # pragma: no cover
