# Workflow: Software Delivery

**Domain:** software (lihat `config/domain-routing.yaml`) · **Risk tier umum:** T1–T2; T3 bila deploy/publish, hapus data, ubah akun, transaksi, atau side effect eksternal lain (tier = sumbu tertinggi, `config/orchestra-policy.yaml`).
**Path base:** semua path brief di bawah relatif terhadap `~/workspace/custom-skills/` (brief_base di `config/domain-routing.yaml`), bukan terhadap direktori file ini.

## Trigger

Membangun, memperbaiki, mengoptimalkan, menguji, atau review aplikasi/web/API — terutama Laravel, PHP, MySQL, WordPress, dan aplikasi berbasis web.

## Lead, worker, QA

| Peran | Agent | Brief |
|---|---|---|
| Domain lead | `engineering-software-architect` | `agency-agents-repo/engineering/engineering-software-architect.md` |
| Backend | `engineering-backend-architect`, `engineering-senior-developer` | `agency-agents-repo/engineering/` |
| Frontend/UI | `engineering-frontend-developer`, `design-ui-designer`, `design-ux-architect` | `agency-agents-repo/engineering/`, `agency-agents-repo/design/` |
| Database | `engineering-database-optimizer`, `engineering-database-reliability-engineer` | `agency-agents-repo/engineering/` |
| Platform/release | `engineering-devops-automator`, `engineering-git-workflow-master`, `engineering-sre` | `agency-agents-repo/engineering/` |
| QA/review | `test-engineer`, `code-reviewer`, `engineering-code-reviewer` | `agent-skills/repo/agents/`, `agency-agents-repo/engineering/` |
| On-call | `accessibility-auditor`, `web-performance-auditor`, `security-auditor` | `agent-skills/repo/agents/` |

Skill pack kandidat: `laravel-expert`, `mysql-pro`, `senior-backend`, `senior-frontend`, `api-and-interface-design`, `spec-driven-development`, `testing-skills`, `code-review-skills`, `frontend-skills`, `desain-skills`, `accessibility-skills`, `webapp-testing`, `web-performance`, `find-docs`, `verification-before-completion`. Muat 1–3 per worker; verifikasi `SKILL.md` sebelum dipakai.

## Langkah

1. **Intake + risk + acceptance criteria** (root). Tentukan scope, deliverable, dan kriteria lulus sebelum kode ditulis.
2. **Codebase discovery** (read-only). Pahami struktur proyek; jangan langsung menulis kode.
3. **Architecture & task breakdown** (software architect). Pecah menjadi unit independen dengan dependency jelas.
4. **Implementasi** — backend owner (Laravel/API) dan frontend owner hanya bila perubahan menyentuh area itu. Satu implementer = write owner untuk file/modul yang ditugaskan.
5. **QA** — test plan + automated/manual checks oleh test-engineer; reviewer membaca diff dan bukti test, tidak mengubah file implementasi yang sama.
6. **Review khusus bila relevan** — keamanan, aksesibilitas, performa.
7. **Integrasi root** — inspeksi diff, jalankan verifikasi, periksa regresi.
8. **Approval user untuk aksi T3** (deployment produksi, publish, hapus data, ubah akun, transaksi — wajib approval receipt sebelum eksekusi).

## Definition of done

- [ ] Perubahan sesuai scope; tidak ada file di luar write scope yang berubah.
- [ ] Test relevan berjalan dan hasilnya terlampir (lulus/gagal).
- [ ] Tidak ada secret yang masuk ke repo.
- [ ] Migration memiliki rencana aman (bila ada perubahan skema).
- [ ] Dokumentasi diperbarui.
- [ ] Hasil sebelum/sesudah dicatat.
- [ ] Deployment tidak dilakukan tanpa approval (T3).

## Catatan keamanan

- Jangan commit secret, credential, atau key. Periksa diff sebelum integrasi.
- Perubahan auth, pembayaran, atau data pengguna: reviewer independen wajib; edit lokal kode auth/pembayaran/data tetap T2; menjadi T3 + approval receipt hanya saat aksinya konsekuensial/eksternal (deploy, ubah akun, transaksi, hapus/ubah data produksi, publish).
- Dependency baru diperiksa lisensi dan keamanannya sebelum dipakai.
