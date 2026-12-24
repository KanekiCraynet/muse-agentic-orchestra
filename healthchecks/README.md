# B5 — Healthchecks.io dead-man's switch

**Status: BUILT, awaiting account.** The ping client, the per-cron mapping, and
the cron-body template below are done. No Healthchecks.io account exists yet,
so no ping URL exists anywhere and the live test is UNRUN. See "Exact user
step" at the bottom.

## What problem this closes

C16's completion records live inside the same runtime they monitor, so they
cannot catch a dead runtime (gap G-B3). A Healthchecks.io check lives outside
the runtime: if a cron's ping is late past period + grace, Healthchecks.io
alerts by email even if the whole runtime is down. A ping proves the cron
*ran and reported success* — never that its output was correct. That is why
the ping is sent only **after** the C16 validated-output check passes; alone,
a ping reintroduces "empty success".

## Files

| File | What it is |
|---|---|
| `ping.py` | Ping client, stdlib only (urllib, no curl dependency). Args: check name + event (`start` / `complete` / `fail`). Reads the ping URL from `checks.json` by check name. Never prints the URL — not in stdout, stderr, or any error message. Exit codes: 0 ok, 2 usage/unknown check/malformed URL, 3 URL not configured yet, 4 ping failed. Warns (stderr, no URL) if the mapping file mode is looser than 600. |
| `checks.json` | Per-cron mapping, **mode 600**. Check name (== cron id) → cron id, kind, schedule, period (seconds), grace (seconds), ping URL. All 13 `ping_url` fields are `null` until the account exists. |

## Live cron coverage (enumerated 2026-12-09 ~17:30 WIB)

Source: `cron.list`, enabled user crons only (`is_system=false`, heartbeat
excluded). Cross-check: B3 `reconciliation/count-snapshot.json` records
`cron_count: 13` the same day. The roadmap report said "12 live + 2 runonce";
the live count is **13 enabled user crons: 10 recurring + 3 runonce** — do not
cite the roadmap's stale count.

Recurring (10, each gets a check): `agentman-skill-check-weekly` (weekly,
period 604800, grace 14400), `bounty-monitor-daily` (daily, 86400, 7200),
`config-validate-weekly` (weekly, 604800, 14400),
`connector-live-recheck-weekly` (weekly, 604800, 14400),
`gmail-calendar-digest-daily` (daily, 86400, 7200),
`jadwal-pagi-harian` (daily, 86400, 7200), `makefun-hunt-cycle` (6h, 21600,
10800), `makefun-payout-watch` (2h, 7200, 3600), `makefun-top20-watch` (2h,
7200, 3600), `mem0-consolidation-weekly` (weekly, 604800, 14400).

Runonce (3, no check by default): `cpns-2026-registration-reminder`
(2026-12-19 09:00), `phase2-alias-quiet-retry` (2026-12-10 04:01),
`phase2-3p-arena-quiet-retry` (2026-12-11 04:01). A Healthchecks check needs a
period and a runonce has none; create a check for one only if that single run
matters enough to monitor (period ~ until the run date, delete the check after
it fires).

Excluded: the `heartbeat` job (mode=heartbeat, the runtime's own) and the 24
`feed-pulse-*` + `profile-image` system crons (runtime-managed, out of C16
scope).

Periods come from each cron's live schedule; grace values are the C16
per-cron values (arch-adopt-top5-v1 report: 2h watches 1h, 6h hunt 3h,
daily 2h, weekly 4h).

## Secret handling

- The ping URL is a secret: anyone holding it can send fake pings. It is
  handled like any credential — Secure Vault / connector flow, **never in a
  brief, a log file, or a chat message**.
- The mapping file `checks.json` is mode 600 and is referenced **by path**
  from cron bodies, never by URL. A cron body runs
  `python3 ~/workspace/muse-orchestra/healthchecks/ping.py <check-name>
  <event>`; the URL never appears in the body.
- `ping.py` never prints the URL. Its errors name the check, never the URL.
- When the user hands a URL over, the parent writes it into `checks.json`
  (mode 600 preserved) — one field per check, nothing else changes.

## Per-cron body addition (template — NOT applied yet)

Apply to each recurring user cron's body, at its C16 closing, **only after
the account exists and that cron's URL is in `checks.json`**:

```text
B5 dead-man's switch (Healthchecks.io), after the C16 closing above:
- At the start of the run:
    python3 ~/workspace/muse-orchestra/healthchecks/ping.py <cron-id> start
- After the C16 validated-output check passes (and ONLY then):
    python3 ~/workspace/muse-orchestra/healthchecks/ping.py <cron-id> complete
- On an explicit failure (validation failed, or the run aborts):
    python3 ~/workspace/muse-orchestra/healthchecks/ping.py <cron-id> fail
  A run that fails validation does NOT send `complete`.
- If ping.py exits 3 (URL not configured yet), continue the run and note it
  in the completion record; the missing ping is a setup gap, not a run
  failure. If it exits 4 (ping failed), note it in the completion record
  and let the parent follow up — the run itself already happened.
```

Do NOT edit any cron body in this phase. The pings go in only after the
account exists (coordinator decision; the bodies are user-approved job
definitions).

## The 20-check cap

Free Hobbyist plan: 20 checks. We need 10 recurring (+3 optional runonce) =
13 at most, inside the cap. A 21st cron needs a paid tier or a second
account — a known ceiling, not a surprise. If a cron is removed, delete its
Healthchecks check too, so the cap is never spent on dead crons.

## Residual, recorded honestly

- A ping proves run + reported success, not correct output (paired with C16,
  sound; alone, empty success).
- **Any shell agent on this VM can read a mode-600 file** — the same fact as
  G-X2 (gateway token forgeable by any agent with shell access). Mode 600
  keeps the URL out of briefs/logs/chat and out of other *users'* reach; it
  does not keep it from another agent on this one VM. That is accepted, not
  solved, and is why the URL still never appears in a brief, log, or chat
  message: the mapping file is the one place it lives.
- Healthchecks.io is a new external dependency (free SaaS; self-hosting is
  excluded — it would put the monitor back on the same host, defeating the
  purpose).
- Alert delivery is email; a human still acts on it. Nothing auto-heals.

## Live test (UNRUN — account does not exist)

Pre-registered test, to run once the account exists: create one check for a
test cron, let it miss a window (or pause it), confirm the alert arrives by
email within period + grace; confirm a run that fails validation does NOT
ping. Until then the test is UNRUN — it has not passed, and B5 is not
complete.

## Exact user step (account creation is a USER step, not a worker step)

The browser cannot register accounts, and signup needs the user's email.
the owner must do this himself:

1. Create a free account at **healthchecks.io** (Hobbyist plan — free,
   20 checks). Use his own email; the agent cannot sign up for him.
2. Create one check per recurring cron below, with exactly this period +
   grace (seconds). Name each check after its cron id:
   - `agentman-skill-check-weekly` — period 604800, grace 14400
   - `bounty-monitor-daily` — period 86400, grace 7200
   - `config-validate-weekly` — period 604800, grace 14400
   - `connector-live-recheck-weekly` — period 604800, grace 14400
   - `gmail-calendar-digest-daily` — period 86400, grace 7200
   - `jadwal-pagi-harian` — period 86400, grace 7200
   - `makefun-hunt-cycle` — period 21600, grace 10800
   - `makefun-payout-watch` — period 7200, grace 3600
   - `makefun-top20-watch` — period 7200, grace 3600
   - `mem0-consolidation-weekly` — period 604800, grace 14400
   (Runonce crons get no check by default — see above.)
3. Set the alert channel to email (his email) on each check.
4. Hand each ping URL over via the **Secure Vault flow — never in chat**.
   The parent will write each URL into `checks.json` (mode 600) and then
   apply the per-cron body addition above to each cron.
5. After the first URL lands, the parent runs the live test (miss a window,
   confirm the email alert) and only then calls B5 complete.
