# Workflow: Facebook Content (slot harian)

**Domain:** facebook-content (lihat `config/domain-routing.yaml` + `registry/teams/facebook-content.yaml`) · **Risk tier umum:** T1 (T3 bila posting).
**Path base:** semua path brief di bawah relatif terhadap `~/workspace/custom-skills/` (brief_base di `config/domain-routing.yaml`), bukan terhadap direktori file ini.
**Slot:** 1 post asli per hari, 19:00–21:00 WIB (target ~19:30). Akun fokus: akun personal user (bukan Page).

## Trigger

Slot harian Facebook: satu post asli (60% coding/freelance personal branding, 40% kuromanga.id) + komentar pertama berisi penjelasan lengkap.

## Lead, worker, QA

| Peran | Agent | Brief |
|---|---|---|
| Domain lead | `marketing-content-creator` | `agency-agents-repo/marketing/marketing-content-creator.md` |
| Visual/story | `design-visual-storyteller` | `agency-agents-repo/design/design-visual-storyteller.md` |
| Strategi | `marketing-social-media-strategist` | `agency-agents-repo/marketing/marketing-social-media-strategist.md` |
| Gambar | `design-image-prompt-engineer` | `agency-agents-repo/design/design-image-prompt-engineer.md` |
| SEO | `marketing-seo-specialist` | `agency-agents-repo/marketing/marketing-seo-specialist.md` |
| QA / gate | `design-brand-guardian`, `testing-reality-checker` | `agency-agents-repo/design/`, `agency-agents-repo/testing/` |
| On-call | `marketing-content-creator`, `language-translator` | `agency-agents-repo/marketing/`, `agency-agents-repo/specialized/language-translator.md` |

Skill pack kandidat (L1): `social-media-strategy`, `content-calendar`, `copywriting`, `antislop-copywriting`, `seo-content-writer`, `blog-factcheck`, `verification-before-completion`. Muat 1–3 per worker; verifikasi `SKILL.md` sebelum dipakai. Gaya: hook-first — buka dengan hook atau sisi buruk/mendesak agar penonton bertanya "kenapa" dan "apa yang terjadi"; penjelasan penuh di komentar pertama, bukan gambar padat teks.

## Langkah

1. **Ide** (root + strategist): pilih topik hari itu (coding/freelance atau kuromanga.id); cek timeline hari itu agar tidak duplikat.
2. **Draf** (strategist): copy hook-first + komentar pertama (cerita lengkap); bila ada gambar, buat poster asli (tanpa art berhak cipta).
3. **Gate** (brand-guardian + reality-checker): nada sesuai akun, klaim terverifikasi, tidak ada janji yang tidak bisa dipenuhi.
4. **Approval user + receipt** (T3): tidak ada post tanpa approval copy persis + media dari user DAN approval receipt (`contracts/APPROVAL-RECEIPT.md`) yang menyebut aksi persis, target Page/akun, expiry, dan rollback (hapus post). Connector preflight facebook_cli: status/auth, target terkonfirmasi (akun personal fokus; Page hanya bila posting ke Page dan terkonfirmasi managed), bedakan read vs write.
5. **Posting** (root, setelah receipt `used` atomik): via connector facebook_cli; verifikasi post benar-benar tayang. Hasil ambigu: cek timeline dulu; post ulang hanya bila terbukti belum tayang, dengan receipt baru.
6. **Tindak lanjut**: pantau komentar awal; jawab pertanyaan faktual bila ada.

## Definition of done

- [ ] 1 post asli per slot; hook-first; komentar pertama berisi penjelasan.
- [ ] Copy + media disetujui user sebelum posting (T3).
- [ ] Post terverifikasi tayang; link tercatat.
- [ ] Tidak ada duplikat dengan post hari yang sama.

## Catatan keamanan

- Posting ke Page (mis. Kuro Manhua) hanya bila Page terkonfirmasi di daftar managed Pages; bila tidak muncul, post diblokir sampai user mengirim link Page / konfirmasi admin.
- Jangan posting ke Story akun personal (tidak didukung).
- Jangan klaim orang lain berterima kasih / merespons bila tidak ada buktinya.
