# Workflow: Authorized Security Review

**Domain:** security · **Risk tier umum:** T2–T3 (pengujian aktif = T3).
**Path base:** semua path brief di bawah relatif terhadap `~/workspace/custom-skills/` (brief_base di `config/domain-routing.yaml`), bukan terhadap direktori file ini.

## Trigger

Audit keamanan aplikasi, threat modeling, review autentikasi, security hardening, vulnerability assessment, atau penetration test yang telah diotorisasi.

## Lead, worker, QA

| Peran | Agent | Brief |
|---|---|---|
| Security lead / gate | `security-auditor` | `agent-skills/repo/agents/security-auditor.md` |
| AppSec | `security-appsec-engineer`, `security-architect` | `agency-agents-repo/security/` |
| Threat intelligence | `security-threat-intelligence-analyst`, `security-threat-detection-engineer` | `agency-agents-repo/security/` |
| API/security testing | `testing-api-tester`, `testing-evidence-collector` | `agency-agents-repo/testing/` |
| Secrets/identity | `security-secrets-credential-engineer`, `engineering-identity-access-engineer` | `agency-agents-repo/security/`, `agency-agents-repo/engineering/` |

Skill pack kandidat (`burp-suite-testing` manual-only, hanya bila user/parent menyebutnya untuk task persis ini): `pentest-skills`, `ethical-hacking-methodology`, `pentest-checklist`, `security-threat-model`, `web-security-testing`, `api-security-best-practices`, `codeql`, `secret-scanning`, `security-and-hardening`.

## Authorization gate — WAJIB DIBACA VERBATIM

- Tanpa surat izin yang efektif dan ditandatangani, pekerjaan hanya boleh berupa perencanaan, threat modeling pasif, review konfigurasi yang memang dimiliki, dan pembuatan template laporan. **Jangan menjalankan scanning atau pengujian aktif terhadap target yang belum diotorisasi.**
- Dokumen otorisasi UMKABA yang diberikan pada 28 November 2026 masih berupa **draf simulasi tanpa tanda tangan, sehingga belum menjadi izin pengujian**.
- Jika otorisasi efektif diterbitkan, scope yang tercatat adalah domain utama `umkaba.ac.id` saja; tanpa DoS; maksimal 1 request/detik per host dan 2 koneksi bersamaan; tanpa brute force, akses database produksi, atau eksfiltrasi data.
- Setiap perubahan scope harus mendapat persetujuan baru. Root harus memeriksa target, tanggal berlaku, pemilik sistem, metode yang diizinkan, dan kondisi penghentian sebelum dispatch.
- Draf bukan izin: surat yang belum ditandatangani tidak dapat menjadi dasar approval receipt.

## Langkah

1. **Bukti otorisasi** — kumpulkan dan verifikasi surat izin (penandatangan, tanggal berlaku, pemilik sistem, metode yang diizinkan, stop condition).
2. **Authorization gate root** — bila tidak ada otorisasi efektif: BERHENTI sebelum pengujian aktif. Hanya perencanaan/threat modeling pasif/template laporan.
3. **Normalisasi scope + stop condition** — tulis scope persis, rate limit, concurrency limit, dan kondisi penghentian.
4. **Security lead: test plan** — metode yang diizinkan, urutan pengujian, bukti yang akan dikumpulkan.
5. **Tester terotorisasi: bounded test** — hanya dalam scope dan limit yang disetujui.
6. **Evidence collector** — bukti yang aman (redaksi credential/data sensitif) dan dapat diverifikasi.
7. **Security reviewer** — verifikasi temuan dan dampak (apakah benar-benar exploitable, seberapa parah).
8. **Root: laporan + panduan remediasi** — temuan, bukti, dampak, langkah perbaikan.

## Definition of done

- [ ] Otorisasi efektif terverifikasi (atau pekerjaan dibatasi ke perencanaan saja bila belum ada).
- [ ] Scope persis tercatat dan dipatuhi; tidak ada pengujian di luar scope.
- [ ] Rate/concurrency limit dipatuhi (UMKABA bila berlaku: 1 req/detik/host, 2 koneksi).
- [ ] Bukti aman: credential dan data sensitif diredaksi.
- [ ] Setiap temuan terverifikasi dampaknya, bukan sekadar dugaan tool.
- [ ] Laporan berisi panduan remediasi yang dapat ditindaklanjuti.

## Catatan keamanan

- Jangan mengubah planning permission menjadi izin scanning — keduanya berbeda.
- Jangan menyimpan credential, token, atau data hasil eksfiltrasi di workspace. Bila bukti mengandung data sensitif, redaksi sebelum disimpan.
- Temuan kritis (mis. akses produksi) dilaporkan ke root segera, bukan ditunggu sampai laporan akhir.
- Approval receipt (`contracts/APPROVAL-RECEIPT.md`) wajib sebelum pengujian aktif, dengan `authorization_basis` berisi surat izin yang berlaku.
