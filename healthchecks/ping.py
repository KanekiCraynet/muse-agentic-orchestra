#!/usr/bin/env python3
"""Healthchecks.io dead-man's switch ping client (B5).

Sends a completion/start/failure ping to Healthchecks.io for one cron check,
after that cron's C16 validated-output check has passed.

Usage:
    ping.py <check-name> <event>
    ping.py gmail-calendar-digest-daily complete
    ping.py makefun-hunt-cycle start
    ping.py bounty-monitor-daily fail

Events: start | complete | fail
  start    -- ping <url>/start at the beginning of a run (distinguishes
              "never started" from "started and hung").
  complete -- ping <url> at the end, ONLY after the C16 validated-output
              check passed. A run that fails validation does NOT ping.
  fail     -- ping <url>/fail on an explicit failure.

The ping URL is read from the mapping file by check name and is NEVER
printed: not in stdout, not in stderr, not in any error message. All
errors name the check, never the URL.

Exit codes:
  0  ping accepted (HTTP 200)
  2  usage error (bad arguments) or unknown check name in the mapping
  3  check has no ping URL configured yet (account not created / URL not
     handed over) -- the mapping entry exists but ping_url is null
  4  ping failed (network error, timeout, non-200 response)

Choice recorded: stdlib urllib only, no shell curl dependency. A cron body
calls `python3 <path>/ping.py <check-name> <event>`; if python3 is
available the ping works regardless of whether curl is installed.
The mapping file is expected at mode 600; a looser mode prints a warning
to stderr (no URL) but does not block the ping, because the file is
still only readable on this VM.
"""

import argparse
import json
import os
import stat
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

DEFAULT_MAPPING = Path(__file__).resolve().parent / "checks.json"
EXPECTED_HOST = "hc-ping.com"
TIMEOUT_SECONDS = 10

EVENTS = ("start", "complete", "fail")


def load_mapping(path):
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except FileNotFoundError:
        print(f"error: mapping file not found: {path}", file=sys.stderr)
        return None
    except (OSError, ValueError) as error:
        print(f"error: mapping file unreadable: {error}", file=sys.stderr)
        return None
    mode = stat.S_IMODE(os.stat(path).st_mode)
    if mode & 0o077:
        print(
            "warning: mapping file is readable beyond its owner "
            f"(mode {mode:03o}); expected 600",
            file=sys.stderr,
        )
    if not isinstance(data, dict) or not isinstance(data.get("checks"), list):
        print("error: mapping file has no 'checks' list", file=sys.stderr)
        return None
    return data


def find_check(data, check_name):
    for entry in data["checks"]:
        if isinstance(entry, dict) and entry.get("check_name") == check_name:
            return entry
    return None


def ping_url_for(entry, event):
    """Build the ping URL for an event. Returns None if not configured."""
    url = entry.get("ping_url")
    if not url:
        return None
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname != EXPECTED_HOST:
        return "invalid"
    if not parsed.path or parsed.path == "/":
        return "invalid"
    if event == "start":
        return url.rstrip("/") + "/start"
    if event == "fail":
        return url.rstrip("/") + "/fail"
    return url


def send_ping(url, check_name):
    request = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            if response.status != 200:
                print(
                    f"error: ping for check '{check_name}' "
                    f"returned HTTP {response.status}",
                    file=sys.stderr,
                )
                return 4
    except urllib.error.HTTPError as error:
        print(
            f"error: ping for check '{check_name}' "
            f"returned HTTP {error.code}",
            file=sys.stderr,
        )
        return 4
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        print(
            f"error: ping for check '{check_name}' failed: {error}",
            file=sys.stderr,
        )
        return 4
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Ping Healthchecks.io for one cron check (B5)."
    )
    parser.add_argument("check_name", help="check name (== cron id)")
    parser.add_argument("event", choices=EVENTS, help="start | complete | fail")
    parser.add_argument(
        "--mapping",
        type=Path,
        default=DEFAULT_MAPPING,
        help="path to checks.json (default: next to this script)",
    )
    args = parser.parse_args(argv)

    data = load_mapping(args.mapping)
    if data is None:
        return 2
    entry = find_check(data, args.check_name)
    if entry is None:
        print(
            f"error: no check named '{args.check_name}' in the mapping",
            file=sys.stderr,
        )
        return 2
    url = ping_url_for(entry, args.event)
    if url is None:
        print(
            f"error: check '{args.check_name}' has no ping URL configured yet "
            "(Healthchecks.io account not created / URL not handed over)",
            file=sys.stderr,
        )
        return 3
    if url == "invalid":
        print(
            f"error: check '{args.check_name}' has a malformed ping URL "
            "(expected https://hc-ping.com/<uuid>)",
            file=sys.stderr,
        )
        return 2
    return send_ping(url, args.check_name)


if __name__ == "__main__":
    raise SystemExit(main())
