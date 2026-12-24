# Workflow: Academic NLP Research (Skripsi / Thesis)

**Domain:** academic_nlp · **Risk tier umum:** T1–T2.
**Path base:** semua path brief di bawah relatif terhadap `~/workspace/custom-skills/` (brief_base di `config/domain-routing.yaml`), bukan terhadap direktori file ini.

## Trigger

Skripsi, proposal, tinjauan pustaka, analisis statistik, eksperimen ML/NLP, fine-tuning, distilasi, evaluasi model, atau penulisan paper.

## Lead, worker, QA

| Peran | Agent | Brief |
|---|---|---|
| Domain lead | `research-synthesist` | `agency-agents-repo/research/research-synthesist.md` |
| Metodologi/statistik | `academic-statistician` | `agency-agents-repo/academic/academic-statistician.md` |
| ML/NLP engineer | `engineering-ai-engineer`, `engineering-llm-post-training-engineer` | `agency-agents-repo/engineering/` |
| Data & pipeline | `engineering-data-engineer` | `agency-agents-repo/engineering/engineering-data-engineer.md` |
| Evidence/replikasi | `testing-evidence-collector`, `testing-reality-checker` | `agency-agents-repo/testing/` |
| Penulisan teknis | `engineering-technical-writer`, `specialized-document-generator` | `agency-agents-repo/engineering/`, `agency-agents-repo/specialized/` |

Skill pack kandidat: `literature-review`, `academic-writing-skills`, `citation-management`, `research-lookup`, `source-verification`, `statistical-analysis`, `alterlab-statistical-analysis`, `alterlab-transformers`, `transformers`, `fine-tuning-frameworks-skills`, `knowledge-distillation`, `tokenizers`, `quantization`, `ml-paper-writing`, `jupyter-notebook`, `pandas-pro`, `scikit-learn`.

## Langkah

1. **Research synthesist** — susun pertanyaan riset, peta literatur, dan tabel bukti. Setiap klaim penting harus punya sumber yang bisa diperiksa.
2. **Academic statistician** — periksa desain eksperimen, variabel, pembagian data, metrik, asumsi statistik, dan cara membandingkan model.
3. **LLM post-training engineer / AI engineer** — implementasi pipeline model (fine-tuning/distilasi). Satu owner untuk notebook/skrip eksperimen.
4. **Data engineer** (bila perlu) — preprocessing, validasi dataset, reproducibility.
5. **Evidence collector** — kumpulkan log, konfigurasi, versi model, seed, metrik, waktu inferensi, dan penggunaan resource.
6. **Reality checker + research synthesist** — periksa apakah kesimpulan benar-benar didukung hasil eksperimen.
7. **Penulisan akademik + integrasi root** — narasi disusun dari hasil yang sudah diverifikasi.

**Larangan:** jangan menulis kesimpulan sebelum tabel hasil, konfigurasi eksperimen, dan definisi metrik tersedia.

## Definition of done

- [ ] Semua sumber dapat diverifikasi (sitasi lengkap, bukan klaim tanpa sumber).
- [ ] Dataset punya provenance dan split yang jelas (train/val/test).
- [ ] Eksperimen terdokumentasi (config, seed, versi model, runtime).
- [ ] Baseline dan model pembanding adil (setting yang sama).
- [ ] Metrik didefinisikan sebelum evaluasi, bukan dipilih setelah melihat hasil.
- [ ] Hasil disertai seed/config/runtime.
- [ ] Kesimpulan dibatasi oleh bukti — tidak melebihi apa yang ditunjukkan data.

## Catatan keamanan

- Eksperimen training/ML berat: **1 worker** pada satu waktu (resource policy).
- Dataset yang mengandung data pribadi: jangan diunggah/dibagikan ke luar tanpa izin; anonimisasi bila perlu.
- Jangan mengarang hasil eksperimen atau sitasi — klaim tanpa bukti masuk "unverified".
