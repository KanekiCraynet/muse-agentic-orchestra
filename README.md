# Muse Agentic Orchestra

A parent-led multi-agent orchestration standard for Muse: one root agent owns decisions, dispatches domain workers, routes skills, and closes work with evidence, not claims. Adopted 7 December 2026 and used daily.

Standar orkestrasi multi-agent untuk Muse: bagaimana satu agent utama (root)
memimpin worker, membagi tugas per domain, dan menutup pekerjaan dengan bukti,
bukan klaim. Versi 1.0, diadopsi 7 Desember 2026, dipakai harian di VM
pemiliknya dan direplikasi dari repo ini sebagai sumber kebenaran.

Prinsipnya satu kalimat: **parent-led, domain-dispatched, skill-routed,
evidence-gated.**

## Aturan inti

- **Root pemilik keputusan.** Worker mengerjakan scope-nya, root memverifikasi
  bukti dan mengambil keputusan akhir.
- **Kedalaman delegasi maks 2.** Worker level terdalam tidak spawn lagi.
- **Fan-out default 1-2 worker.** Tiga hanya untuk tugas ringan independen
  setelah resource preflight; training/ML berat satu worker.
- **Satu write owner per artifact.** Reviewer read-only kecuali diberi scope
  tulis terpisah.
- **Kontrak wajib.** Setiap spawn membawa task contract, setiap hasil memakai
  result contract, setiap handoff memakai handoff packet 9 item.
- **Risk tier T0-T3.** T3 (deploy, publish, hapus data, ubah akun, transaksi,
  pentest aktif) wajib approval manusia eksplisit plus approval receipt,
  sebelum aksi.
- **Evidence gate.** Klaim penting harus didukung file, log, test, output
  tool, atau sumber yang bisa diperiksa. Status `complete` dilarang bila
  acceptance criteria utama belum diuji.
- **Skill secukupnya.** Muat 1-3 skill inti per worker, maks 4 lintas
  disiplin. Verifikasi skill ada di disk sebelum dipakai, jangan preload
  seluruh katalog.
- **Tool preflight.** Baca dokumentasi connector, cek status/auth connector
  itu saja, bedakan read vs write, catat hasil yang diamati.

## Isi repo

| Folder / file | Isi |
|---|---|
| `ORCHESTRA-PLAYBOOK.md` | Playbook lengkap. Baca ini dulu. |
| `AGENTS.md` | Kebijakan singkat untuk root dan semua worker. |
| `config/` | Policy mesin, domain routing, skill routing map, lint registry. |
| `contracts/` | Task, handoff, result, approval receipt, universal wrapper, schema, renderer brief. |
| `workflows/` | 10 workflow per domain: software, akademik/NLP, security, SEO/konten, finansial, Linux/Android, bounty, Facebook, maintenance. |
| `tools/` | Guardrails, generator registry mesin, validasi registry, resume run, redaction log. |
| `policy-check/` | Pemeriksa kebijakan T3/scope/allowlist, fail-closed, dengan test regresi. |
| `sop-graph/` | Graph review spawn dan verifier-nya. |
| `registry/` | Registry tim, lane, dan policy. |
| `skill-manifest/` | Manifest skill dan pemeriksanya. |
| `reconciliation/` | Rekonsiliasi inventaris live vs tercatat. |
| `retry/` | Retry dengan re-check approval sesudah backoff. |
| `healthchecks/` | Definisi dan runner healthcheck. |
| `record-schemas/` | Schema record penyelesaian cron dan validatornya. |

Yang sengaja **tidak** ikut repo publik: run log, artefak evaluasi, lessons,
checkpoint, secret, dan data pribadi. Registry mesin (inventaris agent, skill,
connector di satu VM) juga tidak dipublish karena isinya spesifik mesin dan
cepat basi; generatornya ada di `tools/generate_machine_registries.py`, jadi
setiap mesin generate registry-nya sendiri.

## Cara pakai

Clone, lalu verifikasi checkout bersih jalan:

```bash
git clone https://github.com/KanekiCraynet/muse-agentic-orchestra.git
cd muse-agentic-orchestra
python3 config/lint-registries.py
python3 -m unittest discover -s tools -p 'test_*.py'
python3 -m unittest discover -s retry -p 'test_*.py'
python3 policy-check/test_codeant_regressions.py
```

Lint registry melaporkan tiga registry mesin sebagai SKIP eksplisit di
checkout publik. Di VM live, generate dulu registry-nya lalu jalankan mode
ketat:

```bash
python3 tools/generate_machine_registries.py
python3 config/lint-registries.py --require-machine-registries
```

Untuk memakai standarnya: baca `ORCHESTRA-PLAYBOOK.md`, salin `AGENTS.md`
sebagai kebijakan worker, sesuaikan `config/domain-routing.yaml` dengan
agent dan skill yang benar-benar ada di mesinmu, dan pakai kontrak di
`contracts/` untuk setiap delegasi.

Catatan jujur: file YAML di repo ini adalah doktrin yang dibaca dan diikuti
agent utama, bukan konfigurasi yang dieksekusi runtime. Penegakannya lewat
kontrak, guardrail, dan policy-check yang bisa ditest di atas.

## Review

Kode dan workflow repo ini direview eksternal oleh CodeAnt lewat PR; temuan
diperbaiki di PR terpisah dan di-merge sesudah review ulang acc. Riwayatnya
ada di tab Pull requests.

## Lisensi

Apache-2.0, lihat `LICENSE`.
