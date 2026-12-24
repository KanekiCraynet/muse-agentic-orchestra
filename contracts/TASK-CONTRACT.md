# TASK-CONTRACT.md — Kontrak Tugas (dikirim saat spawn)

Setiap spawn worker WAJIB membawa task contract. Root mengisi semua field; field yang tidak relevan diisi `null` secara eksplisit (bukan dikosongkan diam-diam).

```yaml
task_id: "MUSE-YYYYMMDD-001"
parent_task_id: null  # atau task_id parent bila ini sub-task
objective: "Satu deliverable yang dapat diverifikasi"
context:
  project: "nama proyek"
  source_files: []          # path file yang relevan, sudah diverifikasi ada
  relevant_decisions: []    # keputusan sebelumnya yang mengikat
scope:
  in_scope: []              # apa yang dikerjakan
  out_of_scope: []          # apa yang eksplisit TIDAK dikerjakan
acceptance_criteria: []     # kriteria lulus yang dapat diuji
risk_tier: "T0 | T1 | T2 | T3"
security_gate: "allow — <class> / <auth> / <scope> / <target> / <reason>"  # X3-C1 — five-segment gate decision; the D5 comparator (gateway.py check_dispatch). Null only when the task has no security-relevant decision. The coordinator passes this value to gateway.py check-dispatch --contract (fail-closed: a missing --contract blocks); once X3-C2 is active, the comparator is read back from the hash-chained decision log (decision-log/hash_chain.py get) instead of from memory or brief text.
assigned_agent:
  id: "exact-agent-id"
  brief_path: "absolute-or-verified-path"   # harus ada di disk
skills:
  - name: "exact-live-skill-name"
    path: "verified SKILL.md path"          # harus ada di disk
    reason: "why selected"
tools:
  allowed: []           # namespace/connector yang boleh dipakai
  forbidden: []         # yang dilarang (mis. write connector tanpa approval)
permissions:
  network: "none | read-only | approved"
  external_side_effects: false   # true hanya bila ada approval receipt
write_scope:
  mode: "read-only | assigned-paths-only"
  paths: []             # path yang boleh ditulis; kosong = read-only
output:
  format: "markdown | patch | code | table | dataset | report"
  required_sections: []
  evidence_required: true
handoff:
  recipient: "Muse Root or named domain lead"
  blockers_escalation: "return blocker; do not silently expand scope"
bounds:                          # C9 — wajib diisi per task; tidak ada default global
  max_wall_clock: "e.g. 2h"     # parent menetapkan per task, sesuai jenis task
  max_tokens: "e.g. 200000"     # parent menetapkan per task
  idle_interval: "e.g. 15m"     # tanpa output/file baru selama ini = stuck (playbook §7.3); per task, bukan satu angka global
  on_timeout: "return partial results + blocker; do not silently continue"
effort_tier:                      # C1 — satu baris: tier + alasan (playbook §7.5); parent boleh eskalasi tier mid-task dengan catatan di run log
  tier: "Tier 0 | Tier 1 | Tier 2 | Tier 3"
  reason: "why this tier"
checkpoints:                      # A4 — worker menulis checkpoint JSON setelah tiap langkah besar
  checkpoint_dir: "~/workspace/muse-orchestra/checkpoints/"
  checkpoint_path: null           # path checkpoint terakhir, diisi worker; null bila belum ada
  pause_points:
    - "before any T3 / externally-visible step: write checkpoint, STOP, return partial + 'awaiting approval'"
    - "on quiet / stuck (C9 idle interval): parent reads the last checkpoint instead of re-briefing"
  rule: "Missing/stale checkpoint at a pause point = failed acceptance criterion (A2 node N7)."
weakest_condition: null           # C19 — OPSIONAL, bukan gate: satu baris parent, "which condition is weakest?" (recurs / cheap to verify / writable intermediate state / contained failure / justifies token spend). DO NOT ADOPT sebagai blocking form (review 10 spawn terakhir: 0/10 gagal — tidak memprediksi trouble).
```

## Aturan pengisian

1. **Objective tunggal dan terverifikasi.** Satu task contract = satu deliverable. Bila ada dua deliverable independen, buat dua contract.
2. **Brief path dan skill path harus terverifikasi** sebelum spawn (cek `test -f`). Jangan menulis path dari ingatan.
3. **Write scope eksplisit.** `assigned-paths-only` harus mencantumkan path. Reviewer/evidence collector default `read-only`.
4. **Risk tier menentukan approval.** T3 wajib melampirkan approval receipt (`APPROVAL-RECEIPT.md`) sebelum worker menjalankan aksi — bukan sesudahnya.
5. **Tidak ada perluasan scope diam-diam.** Bila worker menemukan pekerjaan tambahan yang diperlukan, ia mengembalikan blocker/pertanyaan ke root, bukan mengerjakannya sendiri.
6. **Satu write owner per artifact.** Bila dua worker menyentuh area yang sama, root membagi file/path secara eksplisit di `write_scope.paths` masing-masing.
7. **Bounds wajib diisi per task (C9).** `max_wall_clock`, `max_tokens`, `idle_interval`, dan `on_timeout` diisi parent saat spawn, disesuaikan dengan jenis task. Tidak ada default global di doktrin ini — angka global akan salah menilai worker riset yang sah lambat. Saat timeout: kembalikan hasil parsial + blocker; jangan lanjut diam-diam.
8. **Checkpoint wajib di pause point (A4).** Worker menulis checkpoint JSON (`checkpoints/checkpoint.schema.json`) setelah tiap langkah besar, dan berhenti di pause point sebelum langkah T3/eksternal (kembalikan `partial` + "awaiting approval"). Checkpoint yang hilang/stale di pause point = acceptance criterion gagal (A2 node N7).
9. **Tier dipilih di contract (C1).** Satu baris `effort_tier` + alasan; eskalasi mid-task dicatat di run log. C19 hanya prompt opsional satu baris (`weakest_condition`), bukan gate — jangan jadikan formulir blocking. Checklist A3 (declare → execute → announce) TIDAK ada di contract ini: tidak diadopsi, menunggu hasil A/B 10 spawn (playbook §12.6).
10. **security_gate (X3-C1, G-X3).** Field ini adalah comparator D5: keputusan gate lima-segmen yang dicatat parent saat spawn. Worker TIDAK menulis field ini — bila packet decision berbeda dari nilai ini, D5 memblokir. Bila nilai ini dan packet diubah bersamaan (joint edit), D5 tidak menangkapnya; yang menangkap adalah log hash-chained X3-C2 (comparator dibaca dari log) + re-run D5 oleh aktor kedua X3-C3 — keduanya deteksi, bukan pencegahan (lihat node N9 di sop-graph).
11. **Parent re-renders sebelum spawn (X5-4, G-X5).** Parent menjalankan `contracts/spawn_brief.py` sendiri sebelum setiap spawn (render-or-nothing + sidecar SHA-256); exit 2 = do not spawn. Spawn tanpa sidecar renderer gagal di acceptance check (X5-5). Lihat playbook §7.4.
