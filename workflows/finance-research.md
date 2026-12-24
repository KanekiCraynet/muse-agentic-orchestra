# Workflow: Finance & Crypto Research

**Domain:** finance_research · **Risk tier umum:** T1–T2. Eksekusi transaksi DILARANG di workflow ini.
**Path base:** semua path brief di bawah relatif terhadap `~/workspace/custom-skills/` (brief_base di `config/domain-routing.yaml`), bukan terhadap direktori file ini.

## Trigger

Analisis aset, riset saham/kripto, backtesting, perhitungan risiko, analisis portofolio, atau laporan pasar.

## Lead, worker, QA

| Peran | Agent | Brief |
|---|---|---|
| Domain lead | `finance-investment-researcher` | `agency-agents-repo/finance/finance-investment-researcher.md` |
| Analisis finansial | `finance-financial-analyst`, `finance-fpa-analyst` | `agency-agents-repo/finance/` |
| Data/statistik | `academic-statistician`, `engineering-data-engineer` | `agency-agents-repo/academic/`, `agency-agents-repo/engineering/` |
| Independent review | `testing-reality-checker` | `agency-agents-repo/testing/testing-reality-checker.md` |

Skill pack kandidat: `stock-analysis`, `alterlab-timesfm`, `alterlab-statistical-analysis`, `exploratory-data-analysis`, `pandas-pro`, `scikit-learn`, `data-visualization`, `market-research-reports`.

## Langkah

1. **Pertanyaan / universe aset** (root) — apa yang ditanyakan, aset apa saja, horizon waktu.
2. **Finance research lead** — rencana analisis dan sumber data.
3. **Pengumpulan data + validasi sumber/tanggal** — harga dan data dicatat dengan tanggal dan sumber; data live dibedakan dari historis.
4. **Analisis fundamental/teknis/statistik** — sesuai pertanyaan; asumsi ditulis eksplisit.
5. **Reality check independen** — apakah kesimpulan didukung data, atau overfitting/overclaim.
6. **Ringkasan risiko dan ketidakpastian** — apa yang tidak diketahui, skenario buruk, batasan data.
7. **Root menyampaikan riset saja** — laporan, bukan eksekusi.

## Definition of done

- [ ] Sumber data segar dan tercatat (sumber + tanggal per angka penting).
- [ ] Data historis, data live, asumsi, dan opini dipisah dengan jelas.
- [ ] Backtest menyertakan biaya, slippage, periode out-of-sample, dan risiko overfitting (bila ada backtest).
- [ ] Risiko dan ketidakpastian diringkas eksplisit.
- [ ] Reality check independen dilakukan.
- [ ] Tidak ada order/swap/withdrawal/transfer yang dieksekusi.

## Catatan keamanan — LARANGAN KERAS

- **Jangan mengeksekusi trade, swap, transfer, atau transaksi keuangan apa pun.** Workflow ini riset saja.
- Jangan pernah meminta, menyimpan, atau memakai private key/seed phrase.
- Setiap aksi on-chain hanya terjadi lewat approval user sendiri di wallet-nya — bukan oleh agent.
- Jangan menyajikan opini sebagai fakta harga, dan jangan menjanjikan return.
