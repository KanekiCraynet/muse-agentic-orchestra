# Workflow: Bounty Pipeline (pointer)

**Domain:** semua tim bounty (lihat `registry/teams/bounty-*.yaml`) · **Risk tier umum:** T2 (T3 bila submit).
**Status:** pointer — alur bounty generik TIDAK diduplikasi di sini; sumber otoritatifnya adalah sistem packet di `TEAM-ROSTER.md` ("Task packets") dan registry.

## Kenapa pointer

Blueprint §6 mendefinisikan workflow generik W-A (bounty pipeline). Di v1.0, alur itu sudah hidup sebagai **packet system** (10 packet: news-image, token-radar, game, webapp, dashboard, research, simulation, code, forecast-radar, trading-bot) dengan core roles, mandatory skills, dan gates per packet. Menulis ulang alur yang sama di sini akan menciptakan dua sumber kebenaran yang akan drift. Dokumen ini hanya memetakan packet → workflow detail.

## Peta packet → workflow

| Packet (TEAM-ROSTER.md) | Workflow detail | Tim |
|---|---|---|
| `packet-news-image` | `workflows/bounty-news-image.md` | bounty-news-image |
| `packet-token-radar` | — (pakai packet + `registry/teams/bounty-dashboards.yaml`) | bounty-dashboards |
| `packet-game` | — (pakai packet + `registry/teams/bounty-games.yaml`) | bounty-games |
| `packet-webapp` | — (pakai packet + `registry/teams/bounty-webapps.yaml`) | bounty-webapps |
| `packet-dashboard` | — (pakai packet + `registry/teams/bounty-dashboards.yaml`) | bounty-dashboards |
| `packet-research` | — (pakai packet + `registry/teams/bounty-research.yaml`) | bounty-research |
| `packet-simulation` | — (pakai packet + `registry/teams/bounty-simulations.yaml`) | bounty-simulations |
| `packet-code` | — (pakai packet + `registry/teams/bounty-webapps.yaml`) | bounty-webapps |
| `packet-forecast-radar` | — (pakai packet + `registry/teams/bounty-dashboards.yaml`) | bounty-dashboards |
| `packet-trading-bot` | — (pakai packet + `registry/teams/crypto-research.yaml`) | crypto-research |

## Aturan umum semua packet

1. **Solo-first:** parent mengerjakan sendiri bila pekerjaan sekuensial; spawn core roles hanya bila tes solo-first lolos.
2. **Core roles adalah member tim yang dinamai** (packet rule 1) — bila belum, terapkan remedy (pindahkan ke core tim) sebelum dispatch.
3. **Mandatory skills ter-tag ke tim packet** (packet rule 2) agar `custom-skills/roster-scratch/aggregate.py` membuktikan packet dapat dimuat.
4. **Gates wajib** sebelum submit; submit (T3) dengan gate gagal tidak keluar; hasil gate tercatat di handoff packet.
5. **Max workers 2** (policy v1.0 fan-out default); 3 hanya untuk tugas ringan independen setelah resource preflight.
6. **Submit hanya via CLI agent key** yang disetujui user; jangan via Chrome user. Fee = USDC sekali per akun per bounty; hanya bounty free-entry kecuali user menyetujui paid secara eksplisit.
7. **Skor dev bersifat provisional** — jangan klaim kemenangan sebelum final.

## Definition of done (semua packet)

- [ ] Packet yang dipakai tercatat; core roles + skills terverifikasi live.
- [ ] Semua gate packet lolos dengan bukti.
- [ ] Repo publik + badge LIVE + bundle tercatat.
- [ ] Submit hanya setelah approval eksplisit user (T3 + approval receipt).
