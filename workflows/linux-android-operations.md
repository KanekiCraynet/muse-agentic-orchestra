# Workflow: Linux / Android / Network Operations

**Domain:** linux_android · **Risk tier umum:** T1–T2 (flashing/unlock/reset destruktif = T3).
**Path base:** semua path brief di bawah relatif terhadap `~/workspace/custom-skills/` (brief_base di `config/domain-routing.yaml`), bukan terhadap direktori file ini.

## Trigger

Troubleshooting Ubuntu/Linux, jaringan, router, Android, build mobile, debugging perangkat, atau kontribusi aplikasi mobile.

## Lead, worker, QA

| Peran | Agent | Brief |
|---|---|---|
| Domain lead (mobile/Android) | `engineering-mobile-app-builder` | `agency-agents-repo/engineering/engineering-mobile-app-builder.md` |
| Domain lead (jaringan) | `engineering-network-engineer` | `agency-agents-repo/engineering/engineering-network-engineer.md` |
| Linux/runtime | `support-infrastructure-maintainer`, `terminal-integration-specialist` | `agency-agents-repo/support/`, `agency-agents-repo/spatial-computing/` |
| Android/mobile | `engineering-mobile-release-engineer`, `engineering-mobile-app-builder` | `agency-agents-repo/engineering/` |
| Diagnosis | `specialized-codebase-archaeologist`, `testing-test-automation-engineer` | `agency-agents-repo/specialized/`, `agency-agents-repo/testing/` |

Skill pack kandidat: `linux-desktop-pro`, `network-101`, `android-dev`, `android-cicd`, `mobile-debugging`, `android-ui-journey-testing`, `error-resolver`, `systemd-expert`, `git-workflow`.

## Langkah

1. **Gejala dan constraint** (root) — apa yang rusak, sejak kapan, apa yang sudah dicoba, apa yang tidak boleh rusak.
2. **Diagnostik read-only** — kumpulkan log, state, versi, konfigurasi. Jangan ubah apa pun dulu.
3. **Pengumpulan bukti** — log dan output perintah disimpan sebagai evidence.
4. **Ranking hipotesis** — dari yang paling mungkin dan paling murah diuji.
5. **Recovery path dulu** — sebelum test/fix yang memutasi apa pun: catat precondition, backup terverifikasi, dan cara kembali bila gagal. Mutasi destruktif tanpa recovery terverifikasi dilarang; aksi destruktif = T3 + approval receipt.
6. **Satu test terkontrol per waktu** — ubah satu variabel per percobaan; catat hasil tiap percobaan. Test read-only boleh sebelum langkah 5, test mutasi tidak.
7. **Perbaikan berisiko paling rendah** — pilih fix dengan reversibility terbaik, satu variabel per percobaan.
8. **Verifikasi pasca-perubahan** — gejala hilang? Tidak ada regresi? Bila gagal, jalankan recovery path langkah 5.

## Definition of done

- [ ] Bukti diagnostik tercatat (log, state sebelum/sesudah).
- [ ] Test dilakukan satu variabel per percobaan, hasilnya tercatat.
- [ ] Perbaikan terverifikasi pasca-perubahan (gejala hilang, tanpa regresi).
- [ ] Recovery path tercatat dan teruji bila memungkinkan.
- [ ] Tidak ada perubahan destruktif tanpa precondition dan recovery path terverifikasi.

## Catatan keamanan

- Jangan melakukan reset, flashing, unlock bootloader, atau perubahan destruktif sebelum precondition dan jalur pemulihan terverifikasi — dan untuk aksi destruktif, wajib approval manusia (T3) dengan rollback plan.
- Jangan menjalankan perintah yang menghapus data tanpa backup yang terverifikasi.
- Perintah yang menyentuh perangkat fisik dicatat lengkap (perintah + output teramati) agar dapat direproduksi atau dibatalkan.
- Credential perangkat (mis. kunci SSH, token) tidak ditulis ke log yang dibagikan.
