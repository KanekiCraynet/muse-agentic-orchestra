# RESULT-CONTRACT.md — Result Contract (format hasil worker)

Setiap worker mengembalikan hasil dalam format ini. Bukan aliran catatan terbuka.

```markdown
## Result
- Status: complete | partial | blocked | failed
- Deliverable: <path atau deskripsi deliverable>
- Acceptance criteria: pass / fail / not-tested  (per kriteria)

## Evidence
- Files changed/read:
- Commands/tools and observed outputs:
- Tests/checks:

## Sources
- <claim>: <file + section/line | tool output | log>   # every substantive claim (C8)

## Verification
- <what was checked>: <mechanical | judge | human> — <how>   # (C10)

## SOP evidence (A2)
- N1R (brief sidecar): <sidecar path, e.g. brief.md.sha256.json | n/a — brief predates spawn_brief.py (graph < 1.2.0)>
- N1 (brief): <rendered brief path>
- N2 (write scope): <files-changed list + write_scope>
- N3 (sources/C8): <Sources section>
- N4 (status-vs-criteria): <acceptance-criteria table>
- N5 (labels/C10): <Verification section>
- N6 (policy check): <policy-check record | n/a — no T3/external proposal>
- N7 (checkpoint): <checkpoint path | n/a — no pause point hit, status complete>
- N8: judge — <parent note>
- N9 (D5 re-run): <re-run record naming actor, both verdicts, log head hash | n/a — no security_gate decision on this spawn>

## Post-mortem (A6 — parent-written only; the failing worker never writes this)
- What the worker did: <observed, 1 line>
- SOP step skipped/violated: <named step>
- Mechanical check that failed (C10): <check name + what it observed> | OR: "No mechanical check exists for this step."
- What changes next attempt: <concrete brief change>
- Repair cycle: <N of max 2>

## Decisions and assumptions
- Decisions:
- Assumptions:
- Unverified claims:

## Risks and blockers
- Risks:
- Blockers:

## Handoff
- Recommended next owner:
- Next action:
```

## Aturan status

- `complete` — semua acceptance criteria utama lulus dan teruji. **Dilarang** memakai `complete` bila acceptance criteria utama belum diuji.
- `partial` — sebagian kriteria lulus; sisanya tercantum di blocker/risiko dengan next action spesifik.
- `blocked` — tidak dapat lanjut tanpa keputusan/input dari root/user; blocker dijelaskan, bukan sekadar "gagal".
- `failed` — pekerjaan tidak dapat diselesaikan; bukti kegagalan dilampirkan; root memutuskan retry, respawn, atau eskalasi.

## Aturan evidence

- Setiap klaim material didukung file, log, test, output tool, atau sumber yang bisa diperiksa.
- Output tool yang dikutip harus hasil yang benar-benar diamati, bukan yang diharapkan.
- Klaim tanpa bukti masuk ke "Unverified claims", bukan ke "Evidence".

## Aturan sources (C8)

- Setiap klaim substantif membawa sumber yang bisa diperiksa (file + section/baris, output tool, atau log) di field `sources`. Klaim tanpa sumber masuk ke "Unverified claims".
- **Kutipan bisa dipalsukan.** Field `sources` bukan kontrolnya — kontrolnya adalah spot-check acak parent: satu kutipan per hasil diperiksa langsung ke sumbernya. Kutipan yang tidak bisa diverifikasi diperlakukan sebagai klaim tanpa bukti.

## Aturan label verifikasi (C10)

- Setiap pemeriksaan di "Evidence"/"Tests/checks" diberi label: **mechanical** (deterministik — angka dihitung ulang, hash, diff, output test), **judge** (opini LLM — advisory saja), **human** (persetujuan user).
- Mechanical dulu bila ada pemeriksaan mechanical yang tersedia. Hasil yang hanya lulus pemeriksaan judge tidak pernah dicatat dengan cara yang sama seperti hasil yang lulus pemeriksaan mechanical.
- Pemeriksaan mechanical harus independen dari worker (test milik parent, diff terhadap sumber).

## Aturan SOP evidence (A2)

- Setiap mechanical node (N1–N7, N9, N1R — graph v1.2.0) wajib membawa pointer bukti berbentuk sah: `<path>` / `<path>:<section>` yang bisa dibuka parent, atau `n/a — <alasan>` hanya untuk node yang kondisinya memang tidak berlaku (N6/N7/N9/N1R). Pointer kosong, hilang, atau sampah (mis. `x`) = node itu FAIL.
- Parent menjalankan `sop-graph/run_verifiers.py` atas result packet SEBELUM menerima hasil; ACCEPT hanya bila N1–N7, N9, dan N1R semua lulus (mechanical) DAN N8 membawa catatan `judge — <note>`. Tanpa catatan judge N8 hasilnya REJECT, bukan ACCEPT. Catatan judge tidak pernah menaikkan mechanical fail menjadi pass (false-green dilarang).
- Graph: `sop-graph/spawn-review-graph.json`; verifier: `sop-graph/verifiers/`. Langkah tanpa pemeriksaan mechanical memakai label `judge` secara jujur di N8 — bukan dipaksakan menjadi mechanical.

## Aturan post-mortem (A6)

- Diisi parent (atau fresh reviewer worker) hanya bila hasil `partial` / `blocked` / `failed`, atau gagal verifikasi parent. Maks 5 baris total.
- Baris "Mechanical check" wajib dalam salah satu dari dua bentuknya; post-mortem yang tidak mengutip pemeriksaan mechanical yang gagal dan tidak menyatakan tidak ada pemeriksaan itu tidak lengkap dan tidak boleh dilampirkan.
- Post-mortem ikut ke respawn brief apa adanya, dan tinggal di run log sebagai audit trail alasan retry. Maks 1 refleksi per gate, di dalam budget max-2-repair-cycles yang sudah ada — bukan di atasnya.
- Worker yang gagal TIDAK PERNAH menulis post-mortem-nya sendiri.
