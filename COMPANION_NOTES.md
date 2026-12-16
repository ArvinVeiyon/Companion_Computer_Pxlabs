# PXLABS Terra Companion — Working Notes

| Field | Value |
|---|---|
| Document | PXL-TERRA-COMP-001 (working notes, seed for the companion manual) |
| Revision | 0.3 |
| Date | 2026-12-12 |
| Vehicle | Terra (differential rover, CA_AIRFRAME 6, 6S, CAN ESCs) |
| Host | Vind-Roz — Raspberry Pi 5 Model B Rev 1.0, Ubuntu 24.04.1 LTS |
| Location | `/home/roz/pxlabs_docs/COMPANION_NOTES.md` |
| Status | DRAFT — append findings here; formal companion documentation will be written from this file |

## 1. Purpose

This file is the single place on Terra's companion where facts are kept for the later companion documentation. Add to it whenever the companion configuration changes. Keep entries dated (UTC).

## 2. Network interfaces

| Interface | Role | Address |
|---|---|---|
| `eth0` | Wired link to ROZ-NAV2 / recovery | 10.10.10.10/24 (ROZ-NAV2 = 10.10.10.11) |
| `drone-wfb` | WFB-NG IP tunnel to ground station | 10.5.5.87/24 (GS = 10.5.5.78) |
| `wlx782288d993c0` | 8812EU (rtl88x2eu, 0bda:a81a), USB 4-2 | WFB card |
| `wlx782288d98f91` | 8812EU (rtl88x2eu, 0bda:a81a), USB 2-2 | WFB card |

2.1 Onboard Pi Wi-Fi is disabled on purpose (`dtoverlay=disable-wifi-pi5`) to avoid 5 GHz interference with WFB.

2.2 WFB: unit `wifibroadcast@drone`, channel 161 (5805 MHz) in `/etc/wifibroadcast.cfg`, adapters in `WFB_NICS` of `/etc/default/wifibroadcast`. This wfb-ng build passes BOTH adapters to every `wfb_tx`/`wfb_rx` and selects TX itself — there is no fixed TX card.

2.3 Wi-Fi regulatory domain is `BO` (set for WFB). It disables 5 GHz ch36–48.

2.4 Access from the ground station: `ssh -p 2222 roz@127.0.0.1` (over the WFB tunnel). ROZ-NAV2: `ssh -J roz@127.0.0.1:2222 roz@10.10.10.11`.

## 3. Internet uplink using one WFB adapter (`pxlabs-wfb-wifi`)

3.1 Two modes:
- `full-wfb` (default) — both adapters on WFB.
- `internet` — exactly one selected adapter becomes a Wi-Fi client (DHCP, route metric 50); the other stays on WFB and carries TX. Never 0 WFB adapters.

3.2 Files:

| Path | Purpose |
|---|---|
| `/usr/local/sbin/pxlabs-wfb-wifi` | Companion script (status, mode, net, rollback) |
| `/etc/systemd/system/pxlabs-wfb-wifi-guard.service` | Boot guard: returns to full-wfb if a switch was not confirmed |
| `/etc/pxlabs/wfb-wifi.conf` | `WFB_UNIT`, `WFB_ALL_NICS`, `CONFIRM_TIMEOUT` |
| `/etc/sudoers.d/pxlabs-wfb-wifi` | `roz` may run the script without a password |
| `/etc/wpa_supplicant/wpa_supplicant-nl80211-<card>.conf` | Generated per switch |
| `/etc/systemd/network/70-pxlabs-wifi-uplink.network` | Generated per switch (DHCP, metric 50) |

3.3 Control from the ground station (WSL): `~/wfb/WSL_Ground_Station_Pxlabs/tools/companion_wifi/pxlabs-companion-wifi` (`status | mode internet --card IFACE [--dry-run] | mode full-wfb | net list/add/remove | rollback | log | install`), or the Windows app `PXLABS_Projects\Tools\PXLABS_Companion_WiFi`.

3.4 Safety: every switch is a transaction. WFB must be healthy in 30 s and Wi-Fi connected in 120 s, and the operator must confirm within 60 s; otherwise it rolls back to full-wfb automatically.

3.5 Allowed client frequencies (from 2026-12-12):
- 2.4 GHz ch1–13 — **not usable on Terra**: the 8812EU adapters are deaf on 2.4 GHz in hardware (RF test 2026-12-10, only the ELRS receiver a few cm away was heard, at −71 dBm).
- 5 GHz ch36–48 (5180–5240 MHz) — usable in internet mode only. WFB sets region `BO` at every start (`wifi_region = 'BO'` in `/etc/wifibroadcast.cfg`), which disables ch36–48. After WFB is healthy the script runs `iw reg set IN` (`WIFI_REGION_INTERNET` in the script / `/etc/pxlabs/wfb-wifi.conf`). IN keeps 5725–5875 MHz at 30 dBm, the same as BO. Rollback or `full-wfb` restarts WFB, which sets BO again. The boot guard re-applies IN when Terra boots in internet mode.
- 5 GHz ch52–64 (5260–5320 MHz, DFS).
- ch149–165 are always refused (WFB band), plus a check that the client is ≥60 MHz from the live WFB channel. *(2026-12-16: ch149 allowed again while `rtw_bw_mode`=0; the check is now a ≥40 MHz EDGE gap to WFB's real width — see the 2026-12-16 sections below. ch153–165 still never.)*

NOTE: The rtl88x2eu driver ignores `disable_ht40` / `disable_vht` and connects at VHT 80 MHz. That is why ch149 is not allowed: an 80 MHz client there would cover WFB ch161. *(Fixed 2026-12-16 by the module cap `rtw_bw_mode=0`.)*

CAUTION: The router `Nilan_5GHz` channel is now FIXED (2026-12-12, ch36). It was Automatic before and moved from ch149 (2026-12-10) to ch36 (2026-12-12). Keep it on ch36–48: on ch149–165 internet mode fails and rolls back. *(Superseded 2026-12-16: the channel is Airtel-locked to Automatic and lands on ch149; works at 20 MHz with the driver cap.)*

3.6 Configuration from Windows / WSL (2026-12-12): region and allowed channels are kept in `/etc/pxlabs/wfb-wifi.conf` (`WIFI_REGION_INTERNET`, `FREQS_ALLOWED`) and changed with `pxlabs-wfb-wifi config show | config set region IN|US|none | config set band24 on|off | config set ch5 "<channels>"`. From the GS: `pxlabs-companion-wifi config ... [--json]` or the Windows app 1.4 "Uplink settings". 5 GHz choices: ch36–64 and 100–128; ch149–165 can never be selected. In internet mode a change is re-applied live to the Wi-Fi adapter only; if Wi-Fi does not reconnect in 120 s or WFB is unhealthy, the previous config is restored. Planned: G-Control (QGC) integration using the `--json` form.

3.7 First working switch (2026-12-12 04:22 UTC): card `wlx782288d98f91` → Nilan_5GHz ch36, 192.168.1.151/24, default via 192.168.1.1 metric 50, signal −74/−75 dBm, ping 8.8.8.8 ~10 ms, download ~3.3 MB/s. WFB on `wlx782288d993c0` alone: video lost 0 at the time of the test.

## 4. History

| Date (UTC) | Entry |
|---|---|
| 2026-12-05 | External RTL8821CU uplink adapter removed; companion reachable only over WFB. |
| 2026-12-10 | `pxlabs-wfb-wifi` v1.2 installed. Three internet switches failed (2.4 GHz deaf); rollback worked every time. |
| 2026-12-12 | Script updated (region IN in internet mode, ch36–48, WFB-distance guard; ch149 tried and removed). Installed from `/home/roz/pxlabs_install/companion_wifi/`. First internet-mode switch committed: Nilan_5GHz ch36. |

## 5. Open items

- [x] Install the 2026-12-12 script; add Nilan_5GHz; first internet-mode switch (2026-12-12).
- [x] Router Nilan_5GHz channel fixed (Vinoth, 2026-12-12); Terra verified on 5180 MHz (ch36) 06:41 UTC.
- [x] 2.4 GHz removed from allowed channels (`config set band24 off`, 2026-12-12 06:50 UTC); allowed = ch36–64.
- [ ] Longer soak: WFB loss with internet mode active and the rover moving.
- [ ] G-Control integration of internet mode + uplink settings (`--json` CLI ready).
- [ ] Runtime failover if the remaining WFB card drops (not implemented; log-only first).
- [ ] Rover cold-boot "no WFB on first switch-on" — unresolved; check `journalctl -b -1` after the next occurrence.
- [ ] Old netplan stanza for the removed RTL8821CU still in `50-cloud-init.yaml` (harmless).
- [ ] `system_files_sync` armed-check bug (any heartbeat on tcp:5760 counts as armed).

## 2026-12-16 — Internet over one WFB card on router ch149 (20 MHz driver cap)
- Router Nilan_5GHz is Airtel-locked to Auto (lands on ch149). 8812eu default rtw_bw_mode=33 linked 80 MHz on ch149 (covers WFB ch161).
- Fix: /etc/modprobe.d/8812eu-pxlabs.conf `options 8812eu rtw_bw_mode=0` (20 MHz cap; WFB already 20 MHz, unaffected). pxlabs-wfb-wifi allows ch149 (5745) only while rtw_bw_mode=0 and >= 60 MHz from WFB; 153-165 never.
- Verified 16:51 UTC: wlx782288d98f91 on Nilan_5GHz ch149 width 20 MHz, -66 dBm, 192.168.1.151; ~0.95 MB/s download; WFB on wlx782288d993c0 ch161 kept all sessions, 0 % ping loss (one 536 ms spike under load).
- Backup + undo: ~/pxlabs_backup/2026-12-16_wifi_bw20/RESTORE.sh (then reboot).

## 2026-12-16 (later) — Companion guard made WFB-width-aware (handoff `HANDOFF_2026-12-16_wfb_width_guard.md`)
- Gap closed: the guard compared channel centres only and assumed WFB = 20 MHz. `pxlabs-wfb-wifi` now reads the widest `bandwidth = N` in `/etc/wifibroadcast.cfg` (default 20) and computes WFB's occupied range: 20 = c−10..c+10, 40 = c−10..c+30 (HT40+), 80 = VHT80 block (start 36/52/100/116/132/149 ≤ ch) 5000+5s−10..5000+5s+70.
- A 20 MHz client frequency is kept only with a ≥ 40 MHz edge gap to that range (`WFB_GUARD_SPACING_MHZ` 60 − 20). At WFB 20 MHz the result is identical to the old centre rule.
- WFB > 40 MHz (`WFB_BW_MAX_INTERNET`): `begin internet` refused ("reduce bandwidth to 20 on every WFB node"); the boot guard returns an internet-mode boot to full-wfb. `begin internet` also refuses when no allowed channel clears WFB.
- `config show` adds `wfb_bandwidth`, `wfb_low`, `wfb_high`. `rtw_bw_mode` check for 5745 kept. `WFB_CFG` can be overridden from the environment for dry-run tests (sudo `env_reset` strips it for the NOPASSWD path).
- Dry-run test on a sandboxed copy (no RF, no live state): 161@20 ok (ch149 kept) · 161@40 ok (ch149 kept, 5795–5835) · 157@40 ch149 removed · 161@80 refused (5735–5815) · 36@80 refused · 36@20 same list as the old rule. The boot-guard ≥80 branch was NOT exercised (it restarts WFB).
- Commit: see `git log -- System_files/usr/local/sbin/pxlabs-wfb-wifi` (GS side: copy the script into `WSL_Ground_Station_Pxlabs/tools/companion_wifi/companion/`).
