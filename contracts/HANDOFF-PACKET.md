# HANDOFF-PACKET.md — Handoff Packet (perpindahan konteks)

Setiap worker yang menyerahkan pekerjaan — ke root, ke domain lead, atau ke worker lain — WAJIB menyertakan 9 item berikut. Tidak ada handoff "hanya ringkasan".

## 9 item wajib

1. **Ringkasan tujuan dan pekerjaan yang selesai.** Objective dari task contract + apa yang benar-benar selesai (bukan yang direncanakan).
2. **File/path yang dibaca atau diubah.** Daftar lengkap. Bedakan read vs write. Sertakan path absolut.
3. **Keputusan penting dan alasan.** Setiap keputusan yang memengaruhi hasil, dengan alasan singkat.
4. **Skill yang digunakan beserta path.** Nama skill + path `SKILL.md` yang benar-benar dibaca/dipakai.
5. **Tool/command yang dijalankan dan hasil yang teramati.** Perintah + output yang diamati (bukan yang diharapkan). Sertakan kegagalan juga.
6. **Test/evidence yang berhasil dan yang gagal.** Test yang lulus dan yang gagal, dengan bukti (log/output). Jangan sembunyikan kegagalan.
7. **Asumsi, keterbatasan, serta hal yang belum diverifikasi.** Dipisah eksplisit dari fakta.
8. **Risiko atau blocker yang perlu keputusan root/user.** Apa yang menghambat, dan keputusan apa yang dibutuhkan dari siapa.
9. **Next action yang spesifik.** Satu langkah berikut yang konkret, dengan pemilik yang disarankan.

## Format

```markdown
## Handoff — <task_id>
- Status: complete | partial | blocked | failed
- 1. Tujuan & selesai:
- 2. File dibaca/diubah:
- 3. Keputusan:
- 4. Skill dipakai:
- 5. Tool/command & hasil teramati:
- 6. Test/evidence (lulus/gagal):
- 7. Asumsi & belum terverifikasi:
- 8. Risiko/blocker:
- 9. Next action (pemilik):
```

## Aturan

- Handoff yang menyembunyikan test gagal atau blocker adalah handoff yang tidak valid — root mengembalikannya.
- Bila pekerjaan belum selesai, status `partial` atau `blocked`, bukan `complete`.
- Handoff disimpan di `runs/YYYY/MM/<task-id>/worker-results/` bersama result contract.
