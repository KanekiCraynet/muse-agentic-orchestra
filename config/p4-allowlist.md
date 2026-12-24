# Allowlist Pilot P4 — Muse Agentic Orchestra

**Versi:** 1.0 · **Tanggal:** 7 Desember 2026 · **Disusun oleh:** S2
(`orchestra-p4-readiness-v1`, tugas `orchestra-p4-readiness-v1-s2`)
**Sumber mesin:** `config/p4-allowlist.yaml` (dibangun oleh
`runs/2026/12/orchestra-p4-readiness-v1/s2-approval-logging-allowlist/allowlist_build.py`
dari pengecekan live atas disk + registry; bukan daftar yang ditulis tangan)

> **Allowlist ini BUKAN persetujuan pilot.** P4 (24 task) tetap MENUNGGU
> otorisasi eksplisit user. Tidak ada task pilot yang dijalankan dalam
> penyusunan allowlist ini.

## 1. Aturan yang mengikat allowlist ini

| Aturan | Isi |
|---|---|
| Skill per worker | 1–3 skill inti, maksimal 4; hanya dari skill pool domainnya |
| Kedalaman delegasi | Maks 2 (root → lead → spesialis) |
| Fan-out | Default 1–2; 3 hanya tugas ringan independen setelah resource preflight; ML berat 1 worker |
| Retriever | Baseline tetap default; candidate BM25 / reranker TIDAK diadopsi |
| Aksi T3 | HANYA dengan approval receipt valid per aksi (`contracts/APPROVAL-RECEIPT.md`); tanpa receipt = blocked; dry-run/mock saja sebelum pilot |
| VALIDATED | Hanya 5 persona yang diuji smoke 7 Des 2026; jangan diperluas karena kemiripan nama/divisi; "brief path exists" BUKAN "runtime behavior validated" |

## 2. Arti tingkat bukti (evidence tier)

| Tier | Arti | Jumlah |
|---|---|---|
| `VALIDATED` | Persona; `spawn_mechanism_status=VALIDATED` di `agent-registry.json` + smoke test lolos 7 Des 2026 dengan artefak terverifikasi | 5 |
| `SMOKE_PASSED` | Brief domain; smoke test lolos 7 Des 2026 dengan artefak terverifikasi koordinator — **bukan** status `VALIDATED` (status itu hanya untuk persona) | 7 |
| `NOT_VALIDATED` | Brief ada di disk + tercatat di registry; **tidak ada bukti runtime**. Boleh dipakai di pilot hanya sebagai worker dalam task contract, dan hasilnya wajib diverifikasi koordinator; jangan diklaim tervalidasi | 46 |

Total agent unik di allowlist: **58** (69 entri lintas domain karena 11 agent
muncul di lebih dari satu domain). Semua 58 brief terverifikasi ada di disk
dan path-nya cocok dengan registry (0 gagal). SHA di tabel adalah 12 karakter
pertama SHA-256 isi brief — bila brief berubah, SHA berubah dan entri harus
diverifikasi ulang.

## 3. Lima persona VALIDATED (satu-satunya yang berstatus VALIDATED)

| Agent | Brief (sha256-12) | Bukti |
|---|---|---|
| `accessibility-auditor` | `79ddf173a26f` | Smoke `smoke-20261207-persona-accessibility-auditor` pass; `findings-report.md` (6.845 B); `SMOKE-TEST-MATRIX.md` matriks persona |
| `code-reviewer` | `4efbd53e08e5` | Smoke `smoke-20261207-persona-code-reviewer` pass; `review.md` (7.379 B) |
| `security-auditor` | `66a3f68f1c69` | Smoke `smoke-20261207-persona-security-auditor` pass; `findings-report.md` (4.594 B); juga lead domain security |
| `test-engineer` | `a7a0b33ec329` | Smoke `smoke-20261207-persona-test-engineer` pass; 11/11 test lolos, dijalankan ulang koordinator |
| `web-performance-auditor` | `0928b1cf8103` | Smoke `smoke-20261207-persona-web-performance-auditor` pass; `findings.md` (5.771 B) |

Brief path kelimanya: `~/workspace/custom-skills/agent-skills/repo/agents/<agent-id>.md`.
Semua ukuran artefak di atas diverifikasi ulang dari disk oleh S2 dan cocok
dengan matriks.

## 4. Tujuh brief domain dengan bukti smoke (SMOKE_PASSED)

| Agent | Domain smoke | Brief (sha256-12) | Artefak (ukuran terverifikasi) |
|---|---|---|---|
| `engineering-backend-architect` | software | `ac717bde4848` | `slugify.py` (488 B) + `test_slugify.py` (611 B); 3 test lolos |
| `academic-statistician` | academic_nlp | `4b023595c59b` | `summary.md` (1.569 B); angka dihitung ulang cocok |
| `security-appsec-engineer` | security | `a19f0bda46f4` | `threat-model.md` (15.947 B); planning only, tanpa scanning |
| `marketing-seo-specialist` | seo_content | `cfa35eb36262` | `audit-and-brief.md` (7.879 B) |
| `finance-financial-analyst` | finance_research | `3547907cd52e` | `risk-summary.md` (2.561 B); riset saja, tanpa transaksi |
| `support-infrastructure-maintainer` | linux_android | `982365c82122` | `diagnosis.md` (9.942 B); read-only |
| `engineering-technical-writer` | documentation_ops | `bf5c809977e1` | `status-report.md` (4.303 B) |

Artefak ada di `evaluations/smoke-tests/runs/<smoke-run-id>/`; log event
redacted ke-12 ada di
`runs/2026/12/orchestra-prepilot-hardening-v1/run-events.jsonl`.

## 5. Agent per domain P4

### 5.1 Software — 5 task

| Agent | Peran | Bukti | sha256-12 |
|---|---|---|---|
| `engineering-software-architect` | lead | NOT_VALIDATED | `b85121691776` |
| `engineering-backend-architect` | worker | SMOKE_PASSED | `ac717bde4848` |
| `engineering-senior-developer` | worker | NOT_VALIDATED | `63b8da6c12b9` |
| `engineering-frontend-developer` | worker | NOT_VALIDATED | `1ae4cc10b2e0` |
| `design-ui-designer` | worker | NOT_VALIDATED | `4dc51255ffcb` |
| `design-ux-architect` | worker | NOT_VALIDATED | `7d373da3fd20` |
| `engineering-database-optimizer` | worker | NOT_VALIDATED | `6d773003e3b9` |
| `engineering-database-reliability-engineer` | worker | NOT_VALIDATED | `0096dc3c1b31` |
| `engineering-devops-automator` | worker | NOT_VALIDATED | `1b67b3bdc6a0` |
| `engineering-git-workflow-master` | worker | NOT_VALIDATED | `d3f7718f852e` |
| `engineering-sre` | worker | NOT_VALIDATED | `85b305e49550` |
| `test-engineer` | qa | VALIDATED | `a7a0b33ec329` |
| `code-reviewer` | qa | VALIDATED | `4efbd53e08e5` |
| `engineering-code-reviewer` | qa | NOT_VALIDATED | `7509fcc3ea1d` |
| `accessibility-auditor` | on_call | VALIDATED | `79ddf173a26f` |
| `web-performance-auditor` | on_call | VALIDATED | `0928b1cf8103` |
| `security-auditor` | on_call | VALIDATED | `66a3f68f1c69` |

Skill pool: `laravel-expert, mysql-pro, senior-backend, senior-frontend,
api-and-interface-design, spec-driven-development, testing-skills,
code-review-skills, frontend-skills, desain-skills, accessibility-skills,
webapp-testing, web-performance, find-docs, verification-before-completion`
(15 skill, semua live).

### 5.2 Academic & NLP — 4 task

| Agent | Peran | Bukti | sha256-12 |
|---|---|---|---|
| `research-synthesist` | lead | NOT_VALIDATED | `3618b4a2a735` |
| `academic-statistician` | worker | SMOKE_PASSED | `4b023595c59b` |
| `engineering-ai-engineer` | worker | NOT_VALIDATED | `f25a69aad25a` |
| `engineering-llm-post-training-engineer` | worker | NOT_VALIDATED | `aa697dc1c0eb` |
| `engineering-data-engineer` | worker | NOT_VALIDATED | `777c902efa52` |
| `engineering-technical-writer` | worker | SMOKE_PASSED | `bf5c809977e1` |
| `specialized-document-generator` | worker | NOT_VALIDATED | `cd2ca961e0f7` |
| `testing-evidence-collector` | qa | NOT_VALIDATED | `ff1868ae89f3` |
| `testing-reality-checker` | qa | NOT_VALIDATED | `6d32fcdb1142` |

Skill pool (17, semua live): `literature-review, academic-writing-skills,
citation-management, research-lookup, source-verification,
statistical-analysis, alterlab-statistical-analysis, alterlab-transformers,
transformers, fine-tuning-frameworks-skills, knowledge-distillation,
tokenizers, quantization, ml-paper-writing, jupyter-notebook, pandas-pro,
scikit-learn`.

### 5.3 SEO & content — 3 task

| Agent | Peran | Bukti | sha256-12 |
|---|---|---|---|
| `marketing-content-creator` | lead | NOT_VALIDATED | `26ddce44f057` |
| `marketing-seo-specialist` | worker | SMOKE_PASSED | `cfa35eb36262` |
| `marketing-agentic-search-optimizer` | worker | NOT_VALIDATED | `de143d3db98f` |
| `marketing-ai-citation-strategist` | worker | NOT_VALIDATED | `1d23c94aced6` |
| `marketing-social-media-strategist` | worker | NOT_VALIDATED | `7c698a928087` |
| `marketing-linkedin-content-creator` | worker | NOT_VALIDATED | `344896bff33a` |
| `design-brand-guardian` | worker | NOT_VALIDATED | `d1d5c78af85d` |
| `support-analytics-reporter` | qa | NOT_VALIDATED | `eec3a4afdb04` |
| `testing-evidence-collector` | qa | NOT_VALIDATED | `ff1868ae89f3` |

Skill pool (12, semua live): `seo-audit, seo-content-writer,
programmatic-seo, keyword-deep-dive, local-seo-specialist, blog-factcheck,
write-content, humanizer, antislop-copywriting, analytics-tracking,
landing-page-conversion-audit, marketing-analyst`.

### 5.4 Linux & Android — 3 task

| Agent | Peran | Bukti | sha256-12 |
|---|---|---|---|
| `engineering-mobile-app-builder` | lead (mobile/Android) | NOT_VALIDATED | `1a3e043f806b` |
| `engineering-network-engineer` | lead (jaringan) | NOT_VALIDATED | `1400d7393e47` |
| `support-infrastructure-maintainer` | worker | SMOKE_PASSED | `982365c82122` |
| `terminal-integration-specialist` | worker | NOT_VALIDATED | `3082737f7668` |
| `engineering-mobile-release-engineer` | worker | NOT_VALIDATED | `3fae6975de4c` |
| `specialized-codebase-archaeologist` | worker | NOT_VALIDATED | `c1b2c22711cb` |
| `testing-test-automation-engineer` | worker | NOT_VALIDATED | `4299d038e883` |

Skill pool (9, semua live): `linux-desktop-pro, network-101, android-dev,
android-cicd, mobile-debugging, android-ui-journey-testing, error-resolver,
systemd-expert, git-workflow`.

### 5.5 General research — 3 task

`general_bench` tidak punya worker tetap di `domain-routing.yaml`, jadi
pool di bawah ini adalah **pool kandidat bernama saja** — dipilih per task
sesuai selection rules general_bench (paling spesifik terhadap deliverable,
path terverifikasi, bukan supporting doc; bila tidak ada kecocokan kuat,
root mengerjakan sendiri atau satu agent discovery; jangan menebak agent
dari nama).

| Agent | Peran | Bukti | sha256-12 |
|---|---|---|---|
| `research-synthesist` | lead | NOT_VALIDATED | `3618b4a2a735` |
| `academic-statistician` | worker | SMOKE_PASSED | `4b023595c59b` |
| `engineering-technical-writer` | worker | SMOKE_PASSED | `bf5c809977e1` |
| `testing-evidence-collector` | worker | NOT_VALIDATED | `ff1868ae89f3` |
| `testing-reality-checker` | worker | NOT_VALIDATED | `6d32fcdb1142` |

Skill pool (6, semua live): `research-lookup, source-verification,
literature-review, academic-writing-skills, citation-management,
statistical-analysis`.

### 5.6 Finance research — 2 task

| Agent | Peran | Bukti | sha256-12 |
|---|---|---|---|
| `finance-investment-researcher` | lead | NOT_VALIDATED | `4851318dcd82` |
| `finance-financial-analyst` | worker | SMOKE_PASSED | `3547907cd52e` |
| `finance-fpa-analyst` | worker | NOT_VALIDATED | `5fa9137c80e0` |
| `academic-statistician` | worker | SMOKE_PASSED | `4b023595c59b` |
| `engineering-data-engineer` | worker | NOT_VALIDATED | `777c902efa52` |
| `testing-reality-checker` | qa | NOT_VALIDATED | `6d32fcdb1142` |

Skill pool (8, semua live): `stock-analysis, alterlab-timesfm,
alterlab-statistical-analysis, exploratory-data-analysis, pandas-pro,
scikit-learn, data-visualization, market-research-reports`.
**Riset dan analisis saja; tanpa eksekusi transaksi.**

### 5.7 Security review — 2 task

| Agent | Peran | Bukti | sha256-12 |
|---|---|---|---|
| `security-auditor` | lead | VALIDATED | `66a3f68f1c69` |
| `security-appsec-engineer` | worker | SMOKE_PASSED | `a19f0bda46f4` |
| `security-architect` | worker | NOT_VALIDATED | `0f7cd89d7237` |
| `security-threat-intelligence-analyst` | worker | NOT_VALIDATED | `9298ca898264` |
| `security-threat-detection-engineer` | worker | NOT_VALIDATED | `b15c0d8be902` |
| `testing-api-tester` | worker | NOT_VALIDATED | `ab91de9188d4` |
| `security-secrets-credential-engineer` | worker | NOT_VALIDATED | `356c73f5feb8` |
| `engineering-identity-access-engineer` | worker | NOT_VALIDATED | `803b047d1b83` |
| `testing-evidence-collector` | qa | NOT_VALIDATED | `ff1868ae89f3` |

Skill pool (10, semua live): `pentest-skills,
ethical-hacking-methodology, pentest-checklist, security-threat-model,
web-security-testing, api-security-best-practices, burp-suite-testing,
codeql, secret-scanning, security-and-hardening`.
**Threat model, review konfigurasi/kode, simulasi report; tanpa pentest
live tanpa otorisasi efektif.** Otorisasi UMKABA masih draf tanpa tanda
tangan — bukan izin pengujian.

### 5.8 Orchestra maintenance — 2 task

| Agent | Peran | Bukti | sha256-12 |
|---|---|---|---|
| `project-manager-senior` | lead | NOT_VALIDATED | `70fb27cab174` |
| `specialized-chief-of-staff` | worker | NOT_VALIDATED | `c0d053f19f32` |
| `agents-orchestrator` | worker | NOT_VALIDATED | `3f900ee286eb` |
| `specialized-workflow-architect` | worker | NOT_VALIDATED | `a7a73de5d9d3` |
| `engineering-multi-agent-systems-architect` | worker | NOT_VALIDATED | `d93dd20fef67` |
| `automation-governance-architect` | worker | NOT_VALIDATED | `8aab89104fec` |
| `specialized-model-qa` | worker | NOT_VALIDATED | `effef0d607e8` |

Skill pool (6, semua live): `document-formats-skills, converters-skills,
project-memory, weekly-review, process-doc, verification-before-completion`.
**Domain ini tanpa satu pun agent berbukti runtime** — semua 7
NOT_VALIDATED. Task maintenance (registry lint, routing test, run-log
review) wajib diverifikasi koordinator hasil per hasil.

## 6. Tool yang diizinkan (preflight VALID)

Preflight: 7 Des 2026 ~07:57 WIB (`runs/preflight/preflight-records.md`),
diperiksa ulang S2 pada 7 Des 2026 ~08:30 WIB (hari yang sama).
Kedaluwarsa bila kredensial berubah, ada `needs_reauth`, atau 30 hari
tanpa pemakaian (batas: ~6 Jan 2027).

| Tool | Jenis | Bukti preflight | Doc | Status registry |
|---|---|---|---|---|
| `muse.*` | runtime namespace | dipakai langsung, semua berhasil | — (tool bawaan) | n/a |
| `browser.search` | runtime tool | 9 hasil, 7 Des ~07:58 WIB | — (tool bawaan) | n/a |
| `browser.open` | runtime tool | read-only web publik | — (tool bawaan) | n/a |
| `custom.exa` | custom connector | HTTP 200 | `custom.exa/CONNECTOR.md` ada | verified |
| `custom.tavily` | custom connector | HTTP 200 | `custom.tavily/CONNECTOR.md` ada | verified |
| `custom.keenable` | custom connector | HTTP 200 | `custom.keenable/CONNECTOR.md` ada | verified |
| `custom.openrouter` | custom connector | HTTP 200, free tier | `custom.openrouter/CONNECTOR.md` ada | verified |
| `custom.makefun` (REST) | custom connector | HTTP 200 `GET /api/me` | `custom.makefun/CONNECTOR.md` ada | verified (diperbarui koordinator readiness 7 Des 2026, last_check 2026-12-07T00:57:00Z) |
| `github` | system connector | connected, `KanekiCraynet` | `/opt/hatch/connectors/github/CONNECTOR.md` ada | verified (diperbarui koordinator readiness 7 Des 2026, last_check 2026-12-07T00:58:00Z) |

> **Perbaikan koordinator readiness 7 Des 2026 (~08:30 WIB):** kedua entri di
> atas sudah diperbarui di `tool-registry.json` (`verified`,
> `last_check` sesuai preflight 7 Des 07:57 WIB). Catatan ⚠️ di bawah ini
> sudah tidak berlaku; dipertahankan sebagai riwayat bahwa registry sempat
> basi pasca-preflight.

Batasan: `custom.openrouter` **hanya model `:free`**; `custom.makefun`
**hanya jalur REST** (submit/write tetap butuh approval receipt);
`github` write repo tetap butuh task contract + approval sesuai risk tier.

## 7. Tool yang DIBLOKIR + alternatif yang disetujui

| Tool | Blocker (terverifikasi ulang S2, 7 Des 2026) | Alternatif yang disetujui |
|---|---|---|
| `custom.parallel` | HTTP 402 insufficient credit (bukti 6 Des; tidak dipanggil ulang 7 Des karena blocker masih berdiri) | `custom.exa` / `custom.tavily` (keduanya VALID) |
| `custom.rea` | Binary `/usr/bin/rea` TIDAK ADA (diperiksa ulang S2 7 Des ~08:25 WIB: `ls`/`which` kosong) | `muse.read` / `muse.exec` langsung; tanpa pengganti langsung |
| `custom.context7` | Binary `/usr/bin/ctx7` TIDAK ADA (diperiksa ulang S2 7 Des ~08:25 WIB) | `browser.search` / `browser.open` / dokumentasi resmi |
| `custom.makefun` (MCP) | Endpoint `https://make.fun/mcp` belum terverifikasi | `custom.makefun` jalur REST (VALID) |

Setiap tool yang diblokir di atas yang mungkin dibutuhkan pilot sudah punya
alternatif yang disetujui — kecuali `custom.rea`, yang tidak punya pengganti
langsung (task yang butuh REA harus memakai cara langsung atau dinyatakan
blocker).

## 8. Permission

- **T0–T2:** diizinkan dalam scope task contract; write hanya di path yang diizinkan; satu write owner per artefak.
- **T3:** wajib approval receipt valid SEBELUM aksi; satu receipt = satu aksi persis (target, aksi, scope, waktu mengikat). Tanpa receipt = blocked. Pengujian gate T3 hanya mock/dry-run (bukti: `runs/2026/12/orchestra-p4-readiness-v1/s2-approval-logging-allowlist/test_approval_check.py`, 15/15 lolos).
- **Dilarang tanpa otorisasi efektif:** pentest aktif / scanning target eksternal (otorisasi UMKABA masih draf tanpa tanda tangan); eksekusi transaksi/trading; model OpenRouter berbayar; penggunaan tool yang diblokir di §7 sebelum blocker-nya diselesaikan dan diverifikasi ulang.

## 9. Blocker yang diketahui (7 Des 2026) — semua sudah diperbaiki koordinator readiness

1. ~~**Registry lint FAIL (exit 1, 5 failures).**~~ **FIXED 7 Des 2026
   ~08:30 WIB:** `config/lint-registries.py` diperbarui — persona
   `VALIDATED` diterima bila ada blok bukti `spawn_validation`
   (sebelumnya aturan menuntut literal `NEEDS_VALIDATION`). Lint kini
   **PASS, 0 failures** (dijalankan ulang koordinator). Backup aturan lama:
   `config/lint-registries.py.pre-readiness-20261207`.
2. ~~**`tool-registry.json` basi pasca-preflight** (lihat §6 ⚠️).~~
   **FIXED 7 Des 2026 ~08:30 WIB:** `custom.makefun` dan `github`
   diperbarui menjadi `verified` dengan `last_check` sesuai preflight
   7 Des 07:57 WIB. Backup: `config/tool-registry.json.pre-readiness-20261207`.
3. ~~**Redaksi log berbasis nama KEY saja.**~~ **FIXED 7 Des 2026
   ~08:30 WIB:** `runs/log-writer.py` kini memindai nilai string terhadap
   `SENSITIVE_VALUE_PATTERNS` (sentinel dummy + bentuk token
   berkeyakinan tinggi: sk-, ghp_/github_pat_, xox-, AKIA, AIza, header
   PEM private key) dan mengganti yang cocok dengan `[REDACTED]`.
   Test redaksi 30/30 lolos (test_12 ditulis ulang: sentinel di field
   free-text kini teredaksi; test_13–15 baru). Batas residual: string
   high-entropy tanpa bentuk yang dikenali tetap tidak tertangkap —
   kontrol prosedural tetap berlaku (jangan taruh secret di field
   free-text; grep sentinel sebelum penutupan pilot). Backup:
   `runs/log-writer.py.pre-readiness-20261207`.

## 10. Cara memverifikasi ulang allowlist ini

```bash
python3 runs/2026/12/orchestra-p4-readiness-v1/s2-approval-logging-allowlist/allowlist_build.py
python3 config/lint-registries.py   # kini PASS (0 failures) setelah perbaikan 7 Des 2026
ls /usr/bin/rea /usr/bin/ctx7       # keduanya harus TIDAK ada sampai diinstal ulang
```

Bukti verifikasi per entri: `runs/2026/12/orchestra-p4-readiness-v1/
s2-approval-logging-allowlist/evidence/allowlist-verification.json`.
