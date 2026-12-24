# Sub-agent registry — Blueprint v2 (Fase 1)

Generated registry dari sumber live (bukan tulisan tangan). Dibangun 7 Des 2026
oleh `tools/build_registry.py` dari:

- `~/workspace/custom-skills/roster-scratch/aggregate.json` — **ground truth
  keanggotaan tim** (sudah memuat remedy D1 7 Des yang tidak ada di kolom Tim
  katalog)
- `~/workspace/user/files/muse-subagent-catalog.md` — tier, lane, brief,
  core-in, restricted
- `~/workspace/user/files/muse-orchestra-blueprint.md` — §5 trigger/gate/loadout
  per tim
- `~/workspace/muse-orchestra/config/skill-registry.json` — nama skill live

## Isi

| Path | Isi |
|---|---|
| `subagents/sa.<agent>.yaml` | 289 definisi (284 brief + 5 persona) |
| `doc/<name>.yaml` | 21 dokumen pendukung — `spawn: false`, tidak pernah di-spawn |
| `lanes.yaml` | 45 lane pack (L1, maks 6 skill per lane) |
| `teams/<team>.yaml` | 13 tim (12 bounty/domain + general-bench) |
| `policies.yaml` | risk classes R0–R3, deny lists, budget, autonomy ladder |
| `build-report.json` | laporan generator (counts, unmatched, overrides, warnings) |

## Aturan loadout (tiga lapis, blueprint §4.1)

- **L0** — skill konteks (mis. `makefun`, `spec-driven-development`); maks 1.
- **L1** — lane pack katalog (maks 6) + `l1_overrides` per tim bila loadout
  §5 tim berbeda dari lane pack (73 override).
- **L2** — maks 3 skill tambahan via router (maks total L0+L1+L2 = 10).
- Loadout adalah **candidate pool**, bukan preload: setiap worker mengambil
  maks 3 skill saat spawn (aturan bounty core sequence, TEAM-ROSTER.md).
- **Ponytail TIDAK di-pin per agent.** Ponytail adalah tambahan L0 saat
  dispatch untuk tugas tulis-kode (default mode user: full,
  `~/.config/ponytail/config.json`).

## Core vs named members (teams/*.yaml)

- `core` = blueprint §5 Inti + remedy D1 7 Des (games/webapps/dashboards +2
  tiap tim: `code-reviewer`, `test-engineer`, `finance-investment-researcher`,
  `specialized-model-qa`). Lead TIDAK dihitung sebagai core.
- `named_members` = tabel Member TEAM-ROSTER.md (termasuk lead + gate member)
  — dicatat terpisah karena tabel roster dan §5 Inti tidak selalu sama
  (lihat `runs/2026/12/orchestra-blueprint-v2/drift-report.md`).
- `gate_pool: true` hanya pada `bounty-quality` — shared gate pool tinggal
  di file tim itu (`registry/teams/bounty-quality.yaml`), bukan file
  terpisah. Tim lain mereferensikannya lewat `gates` + `gate_members`.

## Regenerasi & validasi

```bash
python3 tools/build_registry.py        # deterministik + idempotent
python3 tools/render_docs.py           # drift report registry <-> roster
python3 tools/validate_registry.py     # 0 failures = PASS
python3 tools/guardrails.py --check-agent sa.code-reviewer --skills code-review-skills --tier T1
cd tools && python3 -m unittest test_guardrails test_redaction test_resume_run
```

Validator (Lampiran B, diadaptasi): roster TIDAK di-render dari registry —
TEAM-ROSTER.md memuat packet rules, history, dan prosa yang tidak dimodelkan
registry; `render_docs.py` menghasilkan drift report, bukan overwrite.

## Batas jujur

- Registry adalah **referensi + pre-dispatch check**, bukan enforcement
  runtime: runtime tidak punya primitif untuk memaksa tool allowlist atau
  loadout. `tools/guardrails.py` adalah checker sebelum dispatch.
- Publisher = parent (hanya setelah gate PASS + approval receipt +
  verifikasi post-condition). Tidak ada primitif Publisher di runtime.
- Tiga tim [usul] (`kuromanga-seo`, `cloud-ops`, swing lens) TIDAK ada di
  registry — menunggu keputusan user (BACKLOG.md D-25).
