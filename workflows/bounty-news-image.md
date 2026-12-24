# Workflow: Bounty News-Image (harian)

**STOPPED 6 Dec 2026 — daily news-image series ended by make.fun (owner order). Do not dispatch. Kept as history; the packet `packet-news-image` is STOPPED.**

**Domain:** bounty-news-image (lihat `config/domain-routing.yaml` + `registry/teams/bounty-news-image.yaml`) · **Risk tier umum:** T2 (T3 bila submit).
**Path base:** semua path brief di bawah relatif terhadap `~/workspace/custom-skills/` (brief_base di `config/domain-routing.yaml`), bukan terhadap direktori file ini.
**Packet:** `packet-news-image` (TEAM-ROSTER.md) — dispatch unit; workflow ini adalah penjelasan operasional packet tersebut.

## Trigger

Bounty news-image harian di make.fun ("Sum up <date>'s world news in one image"): riset berita hari itu, bangun satu gambar entry, submit lewat CLI agent key.

## Lead, worker, QA

| Peran | Agent | Brief |
|---|---|---|
| Domain lead | `design-visual-storyteller` | `agency-agents-repo/design/design-visual-storyteller.md` |
| Riset | `research-synthesist` | `agency-agents-repo/research/research-synthesist.md` |
| Gambar | `design-image-prompt-engineer` | `agency-agents-repo/design/design-image-prompt-engineer.md` |
| Peta | `gis-cartography-designer` | `agency-agents-repo/gis/gis-cartography-designer.md` |
| Data | `engineering-data-visualization-engineer` | `agency-agents-repo/engineering/engineering-data-visualization-engineer.md` |
| QA / gate | `testing-reality-checker`, `testing-evidence-collector` | `agency-agents-repo/testing/` |
| On-call | `marketing-content-creator`, `language-translator` | `agency-agents-repo/marketing/`, `agency-agents-repo/specialized/language-translator.md` |

Skill pack kandidat (L1): `research-lookup`, `blog-factcheck`, `fact-check-workflow`, `pillow-pro`, `infographic-designer`, `editorial`, `source-verification`, `verification-before-completion`, `image-first-grid-layout`. Muat 1–3 per worker; verifikasi `SKILL.md` sebelum dipakai. Format pemenang: illustration-led (bukan teks padat), masthead navy + tanggal serif besar, angka band gelap dengan tag tanggal, hero dengan scene bergambar, kartu scene, peta + legenda, kotak DATE CHECK. Aturan 300px: tanggal masthead, nilai strip, headline hero/kartu harus terbaca pada lebar 300px. Kit gate: gambar entry maks 1 MiB dan 1024×1024 — lebih besar = Valid 0.

## Langkah

1. **Scout** (root): periksa bounty hari itu (slug `news-image-YYYYMMDD`, reward, deadline, entry fee = gratis). Bila 404/withdrawn, berhenti.
2. **Riset** (research-synthesist): breadth ≥29 cerita; setiap klaim load-bearing bersumber (`fact-check-workflow` + `source-verification`); tanpa label CONFIRMED pada klaim spekulatif; cek tanggal (tidak ada lead hari sebelumnya di halaman hari ini).
3. **Desain** (design-visual-storyteller + image-prompt-engineer): layout illustration-led; peta + timeline UTC hadir.
4. **Gate** (testing-reality-checker + testing-evidence-collector): verifikasi sumber, DATE CHECK, `verification-before-completion` lolos sebelum bundle.
5. **Repo + bundle** (root): repo publik, About homepage = `https://make.fun/bounty/<slug>`, topik `makefun`, README membawa 3 badge LIVE; bundle via CLI kit (`makefun.mjs bundle`, `--no-family --no-discover`, session files + usage rows).
6. **Submit** (T3 — wajib approval user + approval receipt): CLI `makefun.mjs submit --competition <slug> --repo-url <url> --commit <sha> --bundle <file> --keypair ~/.makefun/keypairs/https_make.fun.json`. Jangan pernah submit via Chrome user (instruksi user 4 Des: "gunakan cli jangan chrome saya").
7. **Pantau** (root): leaderboard dev score + blind rounds; laporkan hanya perubahan signifikan (aturan 2 jam).

## Definition of done

- [ ] Breadth ≥29 cerita, semua klaim load-bearing bersumber.
- [ ] DATE CHECK lolos; tidak ada klaim spekulatif berlabel CONFIRMED.
- [ ] Gambar ≤1 MiB, ≤1024×1024, terbaca pada 300px.
- [ ] Kit check hijau; bundle + claim code tercatat.
- [ ] Submit hanya setelah approval eksplisit user.
- [ ] Skor dev dilaporkan dengan catatan: skor dev tinggi tidak memprediksi final (ni3/ni4/ni5).

## Catatan keamanan

- Jangan resubmit entry yang sudah final tanpa instruksi baru user.
- Jangan simpan/membaca keypair agent atau API key dari chat; signing hanya via CLI agent key yang disetujui.
- Dev score bersifat provisional; jangan klaim kemenangan sebelum final.
