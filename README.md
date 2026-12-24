# Muse Agentic Orchestra

**Versi:** 1.0 (adopsi 7 Desember 2026) · **Status:** standar aktif setelah adopsi — menggantikan cap lama Orchestra (maks 5 worker).

Direktori ini adalah rumah standar Agentic Orchestra: kebijakan, kontrak, workflow, konfigurasi routing, dan evaluasi. Semua dokumen user-facing di sini berbahasa Indonesia.

## Apa isinya

| File / folder | Isi |
|---|---|
| `AGENTS.md` | Kebijakan singkat untuk root dan semua worker — file yang diterima worker saat di-spawn. |
| `ORCHESTRA-PLAYBOOK.md` | Playbook lengkap (adaptasi blueprint ke workspace nyata). Baca ini dulu bila baru. |
| `config/orchestra-policy.yaml` | Kebijakan mesin: depth, fan-out, risk tier, approval. |
| `config/domain-routing.yaml` | Trigger → domain lead → worker pool (semua nama agent/skill terverifikasi live). |
| `config/skill-routing-map.yaml` | Pemetaan skill kanonis — **dimiliki S2** (lihat `config/README.md`). |
| `contracts/` | Kontrak yang wajib dipakai: task, handoff, result, approval receipt, universal wrapper. |
| `workflows/` | 7 workflow per domain (software, akademik/NLP, security, SEO/konten, finansial, Linux/Android, maintenance orchestra). |
| `evaluations/` | Test case routing, eval retrieval skill, dan rubrik kualitas agent. |
| `runs/` | Log per task: `runs/YYYY/MM/<task-id>/`. |
| `lessons/` | `LESSONS.md` — pelajaran yang terbukti dari pekerjaan nyata. |

## Standar baru dalam satu halaman

- **Parent-led, domain-dispatched, skill-routed, evidence-gated.** Root (Muse) pemilik konteks dan keputusan akhir.
- **Kedalaman delegasi maks 2** di bawah root. Worker level terdalam tidak boleh spawn lagi.
- **Fan-out default 1–2 worker.** 3 hanya untuk tugas ringan yang independen dan setelah resource preflight. Tugas training/ML berat: 1 worker.
- **Satu write owner per artifact.** Reviewer/evidence collector read-only kecuali diberi scope tulis terpisah.
- **Kontrak wajib:** setiap spawn membawa task contract; setiap hasil memakai result contract; setiap handoff memakai handoff packet (9 item).
- **Risk tier T0–T3.** T3 (deploy, publish, hapus data, ubah akun, transaksi, pentest aktif) wajib approval manusia eksplisit sebelum aksi, dengan approval receipt.
- **Evidence gate:** klaim penting harus didukung file, log, test, output tool, atau sumber yang bisa diperiksa. Status `complete` dilarang bila acceptance criteria utama belum diuji.
- **Skill live-first:** muat 1–3 skill inti per worker, maksimal 4 bila lintas-disiplin. Verifikasi `SKILL.md` ada di disk sebelum dipakai. Jangan preload 3.426 skill.
- **Tool preflight:** baca `CONNECTOR.md`, cek status/auth connector itu saja, bedakan read vs write, catat hasil yang diamati.

## Yang masih butuh validasi (jangan diklaim sudah jalan)

- Mekanisme spawn 5 persona pada runtime Muse — **tervalidasi 7 Des 2026 (12/12 smoke test)**. Persona lain masih NEEDS_VALIDATION; gunakan brief persona sebagai role instruction pada worker.
- Runner-specific spawn adapter — blueprint menyatakan schema spawn belum resmi; adaptasikan field registry pada runtime yang benar-benar dipakai.
- 216 system connector — dokumentasi ada, status login live belum terverifikasi.
- `custom.makefun` endpoint MCP — terverifikasi live 8 Des 2026: public 25 tool, auth 87 tool, gate G7.
- `custom.parallel` — HTTP 402, kredit tidak mencukupi.
- Binary `rea` dan `ctx7` — terverifikasi live 8 Des 2026: REA 7.0.0 (274 tool), ctx7 CLI 0.13.1 (+ context7-mcp 4.9.7).
- `custom.openrouter` — model gratis (`:free`) saja, kecuali user mengubah eksplisit.

## Catatan transisi

Tugas implementasi standardisasi ini sendiri berjalan di bawah **cap lama** (maks 5 worker termasuk koordinator), karena kebijakan baru berlaku hanya setelah adopsi. Semua tugas setelah adopsi memakai cap baru di atas.

## Batasan cakupan

Standardisasi ini hanya menata lapisan organisasi (agent/skill/connector/tim/registry/kontrak/workflow). Artefak konten **tidak** direstrukturisasi oleh tugas ini: workdir bounty, modul CPNS, KomikStream, dan user files tetap di tempatnya.

## Registry sumber kebenaran

- Agent registry dan skill registry: dimiliki S1/S2 — lihat `~/workspace/custom-skills/TEAM-ROSTER.md`, `~/workspace/custom-skills/ORCHESTRA-HANDOFF-PROTOCOL.md`, dan `~/workspace/custom-skills/INDEX.md`.
- Inventaris sumber: `~/workspace/your_files/agents-skills-tools.md` (regenerasi 7 Des 2026: 310 agent — 5 persona + 305 agency, 284 brief spawnable + 21 supporting docs; 3.426 skill live; 224 connector).
- Blueprint sumber (read-only, jangan dipindah/diedit): `~/workspace/user/files/muse-agentic-orchestra-blueprint.md`.

## Edisi publik

Repo ini edisi publik untuk code review: kode, workflow, config, contracts, tools, registry, dan playbook. Run log, artefak evaluasi, secret, dan data pribadi sengaja tidak disertakan. Lisensi Apache-2.0, lihat `LICENSE`.
