# Reconciliation reports

One JSON report per weekly reconciliation run, written by `reconcile.py`
(`--report reports/<YYYY-MM-DD>.json`), as invoked by the
`config-validate-weekly` cron (step 6, live 9 Dec 2026; first run with
reconciliation attached: Sun 13 Dec 2026 08:25 WIB).

Reports are dated records, never edited after writing. A report's verdict is
`ZERO DRIFT` (exit 0) or `DRIFT` (exit 1, with exact paths/counts).
The count watermark (`count-snapshot.json`) advances ONLY after the report
file is written (watermark-advanced-last).
