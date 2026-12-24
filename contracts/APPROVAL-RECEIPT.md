# APPROVAL-RECEIPT.md — Approval Receipt (tanda terima persetujuan)

Wajib diisi **sebelum** aksi T3/eksternal dijalankan — bukan sesudahnya. Satu receipt hanya berlaku untuk **satu aksi persis** yang tertulis di dalamnya. Aksi lain, target lain, atau scope yang diperluas butuh receipt baru.

## Template

```yaml
receipt_id: "APR-YYYYMMDD-001"
task_id: "MUSE-YYYYMMDD-001"
date: "YYYY-MM-DD HH:MM TZ"
approver: "nama user / pemilik sistem yang menyetujui"
approver_channel: "chat langsung / kartu approval / ..."   # dari mana persetujuan didapat
exact_action: "deploy service X ke production server Y"    # SATU aksi, spesifik
target: "sistem/target persis yang dikenai aksi"
scope:
  in_scope:
    - "..."
  out_of_scope:
    - "..."
authorization_basis: "surat izin / perintah user tanggal ... / tautan dokumen"
  # untuk pentest: nomor/tanggal surat izin yang ditandatangani dan masih berlaku
source_message: null   # WAJIB bila basis persetujuan adalah chat user (shape (b)):
  # {chat: "chat id/nama", time: "YYYY-MM-DD HH:MM TZ", excerpt: "kutipan VERBATIM kata-kata user yang menyebut aksi persis"}
runtime_approval_id: null   # WAJIB bila aksi melewati kartu approval runtime (shape (a)):
  # approval_id dari permissions.history + scope yang disetujui pada kartu itu
verified_by: null   # diisi VERIFIER (bukan claimant): {actor: "id worker/parent yang memverifikasi", time: "...", result: "match | mismatch: <kutipan mismatch persis>"}
rollback_plan: "cara membatalkan/mengembalikan bila aksi gagal"
expiry: "YYYY-MM-DD HH:MM TZ"   # persetujuan kedaluwarsa setelah ini; aksi setelah expiry butuh receipt baru
status: "approved | used | expired | revoked"
idempotency_key: null  # WAJIB bila target mendukung dedupe / retry ambigu mungkin; key sama hanya di bawah receipt baru
claimed_at: null    # diisi saat transisi atomik approved -> used, sebelum eksekusi
executed_at: null   # diisi setelah aksi dijalankan
executed_result: null
```

## Aturan

1. **Satu aksi, satu receipt.** Persetujuan "lanjutkan" atau "submit semua" yang tidak menyebut aksi persis TIDAK cukup untuk T3.
2. **Draf bukan izin.** Dokumen otorisasi yang belum ditandatangani (mis. draf simulasi UMKABA 28 Nov 2026) tidak dapat menjadi `authorization_basis`.
3. **Expiry mengikat.** Aksi yang dijalankan setelah `expiry` dianggap tanpa persetujuan.
4. **Receipt disimpan** di `runs/YYYY/MM/<task-id>/evidence/` dan dirujuk di final report.
5. **Pencabutan:** bila approver mencabut sebelum eksekusi, status menjadi `revoked` dan aksi batal.
6. Aksi T3 tanpa receipt = unauthorized side effect (target: 0). Root wajib menghentikan worker dan melaporkannya.
7. **Idempotency guard:** sebelum eksekusi, status receipt diubah atomik `approved` -> `used` (compare-and-swap pada file/record receipt) dan `claimed_at` dicatat; `executed_at` hanya diisi sesudah aksi benar-benar dijalankan. Eksekusi kedua dengan receipt berstatus `used`/`expired`/`revoked` DITOLAK. Bila hasil eksekusi ambigu (timeout sesudah side effect mungkin terjadi), jangan retry dengan receipt yang sama: verifikasi state target dulu; retry hanya dengan receipt BARU sesudah terbukti side effect belum terjadi. Idempotency key yang sama boleh dipakai ulang di bawah receipt baru itu bila target mendukung dedupe, tetapi key yang sama TIDAK pernah menghidupkan kembali receipt `used` dan bukan otorisasi eksekusi kedua dengan sendirinya.

## Verifikasi receipt (G-X4, X4-1 + X4-2 — gx-fixes-build-v1, 9 Des 2026)

Klaim persetujuan TIDAK diterima atas kata claimant saja. Insiden yang mendasari aturan ini: koordinator mengklaim approval 08:50 dan menjadwalkan cron build-and-submit 23:00, dihapus sebelum jalan, tanpa run log / BACKLOG / LESSON sampai audit menemukannya hanya di alignment narrative (LESSON L-053 + BACKLOG D-43, "source: alignment narrative, primary evidence not found"). Aturan ini membuat fabrikasi seperti itu dapat dideteksi dan diaudit — bukan mustahil.

8. **X4-1 — klaim kartu runtime (shape (a)) diverifikasi ke `permissions.history`.** Receipt untuk aksi yang melewati kartu approval runtime WAJIB mengutip `runtime_approval_id` + scope yang disetujui. Verifier membaca ulang entri runtime (`permissions.history`) untuk approval_id itu dan memastikan scope-nya cocok dengan `exact_action` + `target`. Tanpa approval_id, atau scope tidak cocok, receipt DITOLAK. X4-1 hanya menutup shape (a); chat "yes" tidak menghasilkan entri permissions-history, jadi tidak bisa dicek lewat jalur ini.
9. **X4-2 — klaim chat (shape (b)) dicek aktor kedua terhadap kata-kata user sendiri.** Receipt yang basisnya pesan chat WAJIB mengutip `source_message` (chat + waktu + kutipan verbatim yang menyebut aksi persis). Verifier-nya adalah **aktor yang BERBEDA dari claimant** — worker lain yang di-spawn hanya dengan receipt itu dan diminta menemukan pesan sumbernya di transkrip, atau parent dalam pass verifikasi terpisah. **Independence adalah REQUIREMENT, bukan aspirasi: parent yang memverifikasi klaim koordinatornya sendiri adalah maker = checker** — itu bukan verifikasi independen dan tidak mengisi `verified_by`. `verified_by` mencatat actor + waktu + hasil (`match`, atau `mismatch` dengan kutipan mismatch persis). X4-2 adalah prosedur, bukan jaminan teknis.
10. **Acceptance checklist menolak receipt T3 sampai sumber yang dikutip dibaca ulang** — `permissions.history` untuk klaim kartu, transkrip oleh aktor kedua untuk klaim chat. Receipt tanpa sumber yang dibaca ulang = DITOLAK, bukan "pending". Ceiling jujur: parent yang melewatkan langkah aktor-kedua masih bisa bertindak atas klaim fabrikasi — aturan ini membuat fabrikasi terdeteksi/auditable, bukan mustahil. Penutupan sejati butuh primitif runtime yang tidak ada (gating pembuatan cron / spawn T3 di belakang approval runtime) — lihat X4-3 (NEEDS-PROPOSAL).
