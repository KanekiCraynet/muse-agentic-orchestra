# Workflow: SEO & Content

**Domain:** seo_content · **Risk tier umum:** T1–T2 (publish = T3).
**Path base:** semua path brief di bawah relatif terhadap `~/workspace/custom-skills/` (brief_base di `config/domain-routing.yaml`), bukan terhadap direktori file ini.

## Trigger

Optimasi website, artikel SEO, topical cluster, keyword research, konten brand, social media, atau evaluasi performa konten.

## Lead, worker, QA

| Peran | Agent | Brief |
|---|---|---|
| Content lead | `marketing-content-creator` | `agency-agents-repo/marketing/marketing-content-creator.md` |
| SEO | `marketing-seo-specialist`, `marketing-agentic-search-optimizer`, `marketing-ai-citation-strategist` | `agency-agents-repo/marketing/` |
| Distribusi | `marketing-social-media-strategist`, `marketing-linkedin-content-creator` | `agency-agents-repo/marketing/` |
| Brand | `design-brand-guardian` | `agency-agents-repo/design/design-brand-guardian.md` |
| Measurement | `support-analytics-reporter` (substitusi — lihat playbook §4.4) | `agency-agents-repo/support/support-analytics-reporter.md` |
| Evidence | `testing-evidence-collector` | `agency-agents-repo/testing/testing-evidence-collector.md` |

Skill pack kandidat: `seo-audit`, `seo-content-writer`, `programmatic-seo`, `keyword-deep-dive`, `local-seo-specialist`, `blog-factcheck`, `write-content`, `humanizer`, `antislop-copywriting`, `analytics-tracking`, `landing-page-conversion-audit`, `marketing-analyst` (skill — dapat dimuat worker measurement).

## Langkah

1. **Tujuan website/konten** (root) — audiens, metrik sukses, batasan brand.
2. **Audit SEO + keyword research** — baseline, keyword & intent map.
3. **Content brief + search intent** — sudut, struktur, sumber yang harus dikutip.
4. **Draft writer** — draf sesuai brief.
5. **Fact-check / verifikasi sumber** — setiap klaim faktual diperiksa; sumber dicatat.
6. **Review brand / editorial** — konsistensi suara brand, ejaan, nada.
7. **On-page check + analytics plan** — meta, struktur heading, internal link, rencana pengukuran.
8. **Approval user + receipt** — copy dan media final disetujui eksplisit DAN approval receipt (`contracts/APPROVAL-RECEIPT.md`) menyebut aksi persis (publish/schedule), target situs/akun, expiry, rollback (unpublish/batalkan jadwal). Connector preflight untuk target publish.
9. **Publish/schedule hanya dengan receipt** — agent boleh menyiapkan konten dan jadwal, tetapi tidak menerbitkan atau mengubah akun tanpa receipt T3 yang ditandai `used` atomik sebelum eksekusi. Hasil ambigu: verifikasi state target; publish ulang hanya bila terbukti belum terjadi, dengan receipt baru (idempotency key sama bila target mendukung dedupe).

## Definition of done

- [ ] Search intent terpenuhi dan keyword map diikuti.
- [ ] Semua klaim faktual terverifikasi dengan sumber.
- [ ] Konsistensi brand dan editorial lulus review.
- [ ] On-page check lulus (meta, heading, link).
- [ ] Approval manusia didapat sebelum publish/schedule.
- [ ] Rencana measurement tercatat (metrik + kapan dievaluasi).

## Catatan keamanan

- Jangan mempublikasikan atau mengubah akun (website, sosial media, Page) tanpa approval eksplisit atas copy dan media final.
- Jangan mengarang statistik, kutipan, atau sumber — klaim tanpa sumber ditandai unverified.
- Konten yang menyebut pihak ketiga (harga, klaim produk, lisensi) harus diverifikasi ke sumber aslinya.
