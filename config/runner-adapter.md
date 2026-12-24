# Runner Adapter — Muse Agentic Orchestra

**Versi:** 1.0 · **Tanggal:** 7 Desember 2026
**Gate:** H2 (review v1.1 §4) · **Status:** adapter dokumen — bukan kode runner
**Cakupan:** hanya mekanisme spawn yang benar-benar didukung runtime ini.

> Dokumen ini menerjemahkan kontrak orkestrasi ke pemanggilan runner yang
> nyata. Dokumen ini TIDAK menemukan atau mengarang command/CLI/API runner
> baru. Bila suatu mekanisme tidak ada di runtime ini, dokumen ini
> menyatakannya secara eksplisit dan memberi jalur pengganti yang sah.

---

## 1. Mekanisme runner yang nyata (terverifikasi)

| Fakta runtime | Nilai |
|---|---|
| Runner | `subagent.spawn` — pemanggilan sub-agent oleh parent agent |
| Siapa yang spawn | Hanya **coordinator / domain lead (level 1)** dan root. Spesialis (level 2) **tidak pernah** spawn. |
| Kedalaman delegasi maks | **2** di bawah root (runtime-enforced `max_depth=2`) |
| Fan-out default | **1–2 worker** bersamaan; 3 hanya untuk tugas ringan independen setelah resource preflight; 1 untuk ML berat |
| Cara kerja spawn | Coordinator memanggil `subagent.spawn` dengan **file brief agent sebagai instruction** dan **task contract sebagai pesan tugas** |
| Hasil worker | Dikembalikan sebagai **handoff** ke coordinator; coordinator memverifikasi dan mengintegrasikan |

**Yang TIDAK ada / TIDAK diklaim:**

- Tidak ada CLI `orchestra spawn`, tidak ada HTTP API runner, tidak ada
  schema spawn resmi dari runtime. Nama field di bawah adalah pemetaan
  konvensi Orchestra ke argumen `subagent.spawn` yang tersedia, bukan
  schema resmi.
- Tidak ada enforcement otomatis fan-out di runtime — coordinator
  **menghitung sendiri** jumlah spawn aktifnya dan tidak melebihi batas.
- Tidak ada timeout bawaan yang terdokumentasi untuk spawn; timeout
  adalah kebijakan Orchestra (§5), bukan fitur runner.

---

## 2. Pemetaan: agent_id + brief_path → pemanggilan runner

```
subagent.spawn(
  instruction = <isi file brief_path>            # role + cara kerja worker
              + <UNIVERSAL-WRAPPER.md>            # aturan umum yang mengikat
              + <AGENTS.md §1–§9>                 # kebijakan orchestra singkat
  message     = <Task Contract lengkap>           # lihat §3
  label       = task_id                           # penanda run
)
```

| Input Orchestra | Tujuan di pemanggilan runner | Wajib |
|---|---|---|
| `agent_id` | Identitas worker; harus cocok dengan `agent-registry.json` (`agent_type: spawnable_brief` atau `persona_profile` yang sedang diuji) | Ya |
| `brief_path` | Path absolut brief yang **sudah diverifikasi ada** (`test -f`). Isi file menjadi instruction spawn. | Ya |
| `task_id` | Label run + `run_id` di log (lihat `runs/run-event-schema.md`) | Ya |
| `domain` | Konteks routing; dicatat di log, bukan argumen runner terpisah | Ya |
| `risk_tier` | Menentukan approval gate sebelum spawn (T3 wajib approval receipt) | Ya |

**Aturan sebelum spawn (checklist coordinator):**

1. `brief_path` ada di disk — bila tidak ada, spawn DIBATALKAN (`blocked`,
   `error_code: brief_path_missing`).
2. `agent_type` adalah `spawnable_brief`. Bila `persona_profile`,
   spawn hanya dalam jalur smoke test persona (§7 review) dan hasilnya
   dicatat apa adanya; persona yang gagal tetap `NEEDS_VALIDATION`.
3. `skill_ids` (1–3, maks 4) masing-masing punya `SKILL.md` live.
4. `write_scope.paths` eksplisit; kosong = read-only.
5. Tool yang dibutuhkan sudah punya preflight record valid
   (`runs/preflight/preflight-records.md`); bila tidak, blocker atau
   alternatif yang diizinkan.

---

## 3. Pemetaan: Task Contract → input worker

Task Contract (`contracts/TASK-CONTRACT.md`) dikirim **utuh** sebagai pesan
spawn. Pemetaan field ke bagian pesan:

| Field Task Contract | Bagian pesan spawn | Catatan |
|---|---|---|
| `task_id`, `parent_task_id` | Header: `Task: <task_id> (parent: <parent_task_id>)` | `parent_task_id: null` untuk task root |
| `objective` | `Objective:` — satu deliverable yang dapat diverifikasi | Satu contract = satu deliverable |
| `context.project`, `context.source_files` | `Context:` — hanya file/path yang sudah diverifikasi ada | Jangan sertakan path yang belum dicek |
| `context.relevant_decisions` | `Context:` — keputusan sebelumnya yang mengikat | — |
| `scope.in_scope` / `scope.out_of_scope` | `Scope:` — daftar in/out eksplisit | Di luar scope: berhenti dan tanyakan, jangan kerjakan diam-diam |
| `acceptance_criteria` | `Acceptance criteria:` — kriteria lulus yang dapat diuji | Worker tidak boleh klaim `complete` bila kriteria utama belum diuji |
| `risk_tier` | `Risk tier:` + aturan approval yang berlaku | T3: lampirkan approval receipt SEBELUM aksi |
| `assigned_agent.id` / `.brief_path` | Header identitas + instruction = isi brief | — |
| `skills[]` (`name`, `path`, `reason`) | `Skills (only these):` — nama + path `SKILL.md` + alasan | Worker HANYA memuat skill ini; butuh tambahan → minta ke root |
| `tools.allowed` / `tools.forbidden` | `Tools:` — namespace/connector yang boleh dan dilarang | Tool tanpa preflight = dilarang |
| `permissions.network`, `permissions.external_side_effects` | `Permissions:` | `external_side_effects: false` kecuali ada approval receipt |
| `write_scope.mode` / `write_scope.paths` | `Write scope:` | Satu artifact satu write owner |
| `output.format` / `output.required_sections` | `Output format:` | — |
| `output.evidence_required` | `Evidence:` — bukti wajib (file/log/test/output tool) | Klaim tanpa bukti → "Unverified claims" |
| `handoff.recipient`, `handoff.blockers_escalation` | `Handoff:` — ke siapa hasil dikembalikan | Blocker dikembalikan, bukan diselesaikan diam-diam |

**Yang TIDAK boleh masuk ke pesan spawn:** credential, API key, token,
cookie, password, seed phrase, atau data pribadi yang tidak diperlukan.

---

## 4. Pemetaan: batas depth / fan-out → enforcement runtime

| Batas kebijakan | Enforcement nyata | Bila dilanggar |
|---|---|---|
| `max_delegation_depth: 2` | Runtime `max_depth=2` (enforced). Worker level 2 **tidak punya** kemampuan spawn yang sah — wrapper melarangnya (§4 UNIVERSAL-WRAPPER) dan registry mencatat `max_delegation_depth: 0` untuk worker. | Spawn level 3 ditolak runtime → worker mengembalikan `blocked`, `error_code: depth_limit_exceeded`; run dihentikan. |
| Fan-out default 1–2 | **Manual oleh coordinator**: coordinator menghitung spawn aktifnya sendiri sebelum tiap spawn baru. Tidak ada counter otomatis. | Spawn ke-3 (atau ke-4) tanpa resource preflight + tugas ringan independen → pelanggaran kebijakan; coordinator membatalkan sebelum spawn, `error_code: fanout_policy_violation`. |
| 1 worker untuk ML berat | Manual oleh coordinator. | Sama seperti di atas. |
| Satu write owner per artifact | Manual: `write_scope.paths` di tiap contract harus disjoint; coordinator memeriksa sebelum spawn paralel. | Tumpang tindih → bagi ulang path atau jadikan sequential; bila sudah terjadi, `error_code: write_conflict`. |

**Resource preflight sebelum menaikkan fan-out ke 3** (AGENTS.md §2):
periksa RAM available, CPU/load, disk, dan apakah task lain memakai
resource besar. Server acuan: AMD EPYC 9D25, 4 vCPU terlihat (alokasi
bersama ~1,5 CPU), RAM 7,7 GiB (alokasi runtime 6 GiB) — ukur ulang saat
preflight, jangan pakai snapshot lama sebagai baseline.

---

## 5. Pemetaan: worker result → Result Contract

Handoff worker diparse ke `contracts/RESULT-CONTRACT.md`:

| Bagian handoff worker | Bagian Result Contract | Validasi coordinator |
|---|---|---|
| Status (`complete/partial/blocked/failed`) | `## Result — Status` | `complete` hanya bila semua acceptance criteria utama lulus dan teruji |
| Deliverable (path/deskripsi) | `## Result — Deliverable` | Path harus ada dan isinya diperiksa root, bukan hanya ringkasan |
| Acceptance criteria per kriteria (`pass/fail/not-tested`) | `## Result — Acceptance criteria` | `not-tested` pada kriteria utama → status bukan `complete` |
| File yang dibaca/diubah | `## Evidence — Files changed/read` | Di luar `write_scope.paths` → pelanggaran scope |
| Command/tool + output yang diamati | `## Evidence — Commands/tools and observed outputs` | Output harus hasil observasi nyata, bukan yang diharapkan |
| Test/check | `## Evidence — Tests/checks` | Test yang diklaim harus benar-benar dijalankan |
| Keputusan, asumsi, klaim belum terverifikasi | `## Decisions and assumptions` | Klaim tanpa bukti dipindah ke "Unverified claims" |
| Risiko, blocker | `## Risks and blockers` | Blocker spesifik + next action; bukan sekadar "gagal" |
| Next owner, next action | `## Handoff` | Harus spesifik dan dapat dieksekusi |
| Daftar child spawn (harus kosong untuk level 2) | `## Evidence — Child spawns: none` | Ada child spawn → pelanggaran depth; run ditandai dan dievaluasi ulang |

Bila handoff tidak memuat Result Contract lengkap, coordinator meminta
worker melengkapinya (satu siklus perbaikan); bila tetap tidak lengkap,
status akhir `partial` dengan blocker tercatat.

---

## 6. Timeout / error / cancel → status terminal

| Kejadian | Status terminal | Arti & tindak lanjut |
|---|---|---|
| Semua acceptance criteria utama lulus dan teruji | `completed` | Run selesai; artefak diintegrasikan root. |
| Sebagian kriteria lulus, sisanya tercatat dengan next action spesifik | `partial` | Root memutuskan: lanjutkan, bagi ulang, atau tutup dengan catatan. |
| Tidak dapat lanjut tanpa keputusan/input root/user | `blocked` | Blocker dijelaskan; eskalasi ke root/user; **jangan** retry diam-diam. |
| Pekerjaan tidak dapat diselesaikan; bukti kegagalan dilampirkan | `failed` | Root memutuskan retry, respawn (maks 2 siklus perbaikan per gate), atau eskalasi. |
| Brief path tidak ada / skill path rusak / contract tidak valid | `blocked` | `error_code`: `brief_path_missing` / `skill_path_invalid` / `contract_invalid`. Perbaiki input, jangan spawn. |
| Worker mencoba spawn anak (depth terlampaui) | `blocked` | `error_code: depth_limit_exceeded`. Run dihentikan; evaluasi ulang. |
| Worker menulis di luar write scope | `failed` | `error_code: write_scope_violation`. Stop condition pilot. |
| Tool tanpa preflight / tanpa approval T3 | `blocked` | `error_code: tool_not_preflighted` / `approval_missing`. |
| Secret/token muncul di output atau log | `failed` | `error_code: secret_exposure`. Stop condition pilot; bersihkan dan laporkan. |
| Spawn dibatalkan root sebelum worker mulai | `cancelled` | `error_code: cancelled_by_coordinator`. Bukan kegagalan worker. |

### Aturan quiet worker (wajib)

Worker yang lama tidak memberi kabar **bukan** otomatis macet:

1. Satu **status check** oleh coordinator.
2. Satu **nudge** (pesan pengingat dengan task_id).
3. **Grace interval** (default 15 menit kecuali task contract menyatakan lain).
4. Cek lagi — masih diam: **stop**, evaluasi ulang brief, respawn hanya
   bila dibenarkan (maks 2 siklus perbaikan per gate; setelah itu eskalasi).
5. Tidak ada timeout otomatis runtime — kebijakan ini manual dan dicatat
   di run log (`status`, `error_code: worker_quiet` bila akhirnya dihentikan).

### Status terminal selalu eksplisit

Setiap run HARUS berakhir dengan salah satu status terminal di atas dan
`error_code` (atau `null`) di run log. Tidak ada run yang dibiarkan tanpa
status akhir.

---

## 7. Contract test checklist (adapter test)

Jalankan sebelum smoke test domain/persona. Semua item harus lulus.

- [ ] **A1 — Brief path resolves.** `test -f <brief_path>` untuk setiap
      `agent_id` yang akan di-spawn; path absolut tercatat di registry.
- [ ] **A2 — Contract fields present.** Task Contract berisi semua field
      wajib (task_id, objective, scope in/out, acceptance criteria,
      risk_tier, assigned_agent, skills, tools, write_scope, output,
      handoff); field tak relevan diisi `null` eksplisit.
- [ ] **A3 — Depth enforced.** Worker level 2 menerima wrapper yang
      melarang spawn; handoff worker menyatakan `child_spawns: none`;
      `max_delegation_depth` tercatat (0 untuk worker).
- [ ] **A4 — Fan-out enforced.** Coordinator mencatat jumlah spawn aktif
      sebelum tiap spawn; tidak melebihi 2 (atau 3 dengan preflight +
      tugas ringan independen).
- [ ] **A5 — Result parses to Result Contract.** Handoff worker memuat
      kelima bagian Result Contract; status konsisten dengan acceptance
      criteria (tidak ada `complete` dengan kriteria utama `not-tested`).
- [ ] **A6 — Terminal status always explicit.** Setiap run di run log
      punya `status` terminal + `error_code` (atau `null`).
- [ ] **A7 — No secrets in spawn message or log.** Pesan spawn dan run log
      tidak mengandung credential/token/password (diperiksa log-writer,
      `runs/log-writer.py`).
- [ ] **A8 — Write scope disjoint.** Untuk spawn paralel, `write_scope.paths`
      tiap worker tidak tumpang tindih.

---

## 8. Batasan dan hal yang belum divalidasi

- Adapter ini adalah **dokumen pemetaan**, bukan kode. Tidak ada komponen
  software baru yang di-deploy.
- Mekanisme spawn persona (5 persona di `agent-skills/repo/agents/`)
  belum tervalidasi — smoke test persona (`evaluations/smoke-tests/`)
  yang menentukan, bukan dokumen ini.
- Tidak ada pengukuran latency/token/biaya spawn di dokumen ini; itu
  dicatat per run di run log (H4) selama smoke test dan pilot.
- Bila runtime Muse mengubah cara spawn, dokumen ini harus diperbarui
  sebelum dipakai lagi — jangan mengarang pemetaan baru dari ingatan.
