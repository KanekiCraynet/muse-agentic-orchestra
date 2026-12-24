# Workflow: Orchestra Maintenance

**Domain:** orchestra-maintenance (meta — perbaikan Orchestra itu sendiri) · **Risk tier umum:** T2 (perubahan policy/registry = T2; rollout ke semua task = T3 bila mengubah perilaku live).
**Path base:** semua path brief di bawah relatif terhadap `~/workspace/custom-skills/` (brief_base di `config/domain-routing.yaml`), bukan terhadap direktori file ini.

## Trigger

Perubahan pada policy, roster/registry, skill router, kontrak, workflow, atau evaluasi Orchestra — termasuk rekonsiliasi registry, penambahan domain, dan perbaikan routing berdasarkan bukti pilot.

## Lead, worker, QA

| Peran | Agent | Brief |
|---|---|---|
| Arsitektur target | `engineering-multi-agent-systems-architect` | `agency-agents-repo/engineering/engineering-multi-agent-systems-architect.md` |
| Lifecycle & routing | `specialized-workflow-architect` | `agency-agents-repo/specialized/specialized-workflow-architect.md` |
| Indeks & ranking skill | Skill retrieval specialist (ditunjuk root dari general bench; verifikasi brief sebelum spawn) | — |
| Permission & approval gate | `automation-governance-architect` | `agency-agents-repo/specialized/automation-governance-architect.md` |
| Benchmark & analisis kegagalan | `specialized-model-qa` | `agency-agents-repo/specialized/specialized-model-qa.md` |
| Koordinasi lintas domain | `specialized-chief-of-staff`, `agents-orchestrator` | `agency-agents-repo/specialized/` |

## Langkah

1. **Root: kumpulkan registry + kapabilitas runtime saat ini** — disk live sebagai source of truth; jangan andalkan roster lama.
2. **Multi-agent systems architect: arsitektur target** — apa yang berubah dan mengapa, dengan bukti (bukan preferensi nama).
3. **Workflow architect: lifecycle dan routing** — dampak pada task lifecycle, kontrak, dan domain routing.
4. **Skill retrieval specialist: indeks dan ranking** — dampak pada skill router dan evaluasi retrieval.
5. **Governance architect: permission dan approval gate** — apakah perubahan mengubah risk tier atau approval yang dibutuhkan.
6. **Model QA: benchmark + analisis kegagalan** — ukur sebelum/sesudah bila memungkinkan (routing-test-cases, blind set).
7. **Root: integrasi dan rollout bertahap** — terapkan, verifikasi, catat lesson.

## Definition of done

- [ ] Setiap perubahan menghasilkan **diff** (apa yang berubah, file mana).
- [ ] **Migration note** ditulis (apa yang harus diperbarui pemakai lama).
- [ ] **Compatibility check** dilakukan (apakah kontrak/config lama masih valid).
- [ ] **Rollback path** tersedia (cara kembali ke versi sebelumnya).
- [ ] Registry/routing yang diubah terverifikasi terhadap disk live (path benar-benar ada).
- [ ] Tidak ada registry tandingan yang dibuat — satu source of truth per registry.
- [ ] Perubahan policy besar disetujui user sebelum berlaku (T3 bila mengubah perilaku live).

## Catatan keamanan

- Jangan menghapus atau me-rename skill/agent/connector tanpa persetujuan eksplisit dan migration note — penghapusan adalah T3.
- Jangan mengklaim persona spawn atau adapter runner berfungsi sebelum tervalidasi.
- Perubahan pada `config/orchestra-policy.yaml` atau `config/domain-routing.yaml` dicatat di `lessons/LESSONS.md` dengan alasan dan bukti.
