# config/ — catatan kepemilikan

## File di folder ini

| File | Pemilik | Status |
|---|---|---|
| `orchestra-policy.yaml` | S3 (tugas ini) | Ada — depth, fan-out, risk tier, approval, resource policy. |
| `domain-routing.yaml` | S3 (tugas ini) | Ada — trigger → domain lead → worker pool, semua nama terverifikasi live. |
| `skill-routing-map.yaml` | **S2** | **Ada — dikirim S2 selama run ini (7 Des 2026, ~00:27 WIB).** File ini milik S2; S3 tidak menulis atau mengubahnya. Bila ada konflik antara peta ini dan `domain-routing.yaml`, eskalasikan ke koordinator. |
| `agent-registry.json`, `agent-reference-registry.json`, `skill-registry.json`, `tool-registry.json`, `lint-registries.py` | **S1/S2** | Ada — dikirim S1/S2 selama run ini ke folder yang sama. Milik S1/S2; S3 tidak menulis atau mengubahnya. |

## Yang sengaja TIDAK ada di sini

Blueprint §14 juga mencantumkan `agent-registry.json`, `skill-registry.json`, dan `tool-registry.json`. Ketiganya dimiliki S1/S2 (P0–P2) — S1/S2 yang menulisnya ke folder ini selama run yang sama; S3 **tidak** menulis atau mengubahnya. Direktori `muse-orchestra/` merujuk ke registry tersebut, bukan menduplikasinya.

Ketiganya adalah registry mesin: inventaris hasil generate dari satu VM live (brief agent, skill, dan dokumen connector di disk itu), sengaja tidak disertakan di repo publik. `lint-registries.py` melaporkan ketiadaannya sebagai SKIP (bukan lolos diam-diam), memvalidasi penuh bila file ada, dan `--require-machine-registries` menjadikannya kegagalan untuk mode ketat di VM live. `agent-reference-registry.json` disertakan di repo dan selalu wajib.
