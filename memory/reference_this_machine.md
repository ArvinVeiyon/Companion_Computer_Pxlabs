---
name: this_machine
description: "Operating quirks of the companion Pi that the two manuals do not cover — measurement hygiene, domain IDs, param access, CPU budget"
metadata: 
  node_type: memory
  type: reference
  originSessionId: ed82ad73-5296-4ccf-a23b-4d17a56b063d
  modified: 2026-11-15T16:23:00.135Z
---

# Working on this machine — what the manuals do not cover

Split out of `MEMORY.md` on 2026-08-22 to keep the index under its size cap. The hardest
traps (sudo password, `pkill` self-kill, "I am a major CPU consumer") stayed in the index;
everything below lives here.

## Measurement hygiene
✅ **Boot clock is RIGHT since 2026-11-15 — RTC battery fitted and verified** (kernel `rpi-rtc: setting system clock`, no chrony step). ⚠️ Boots BEFORE 11-15 still have a wrong start time (bogus `11-12 00:03` etc.) — don't correlate those journals across a boot. ⚠️ Long power-off holdover untested. The RELAY still boots wrong. → [[relay-ntp-setup]]
🔑 **START A PERCEPTION MEASUREMENT, THEN GO QUIET.** Commanding throughout starved the camera
on 08-09 and produced **two wrong answers**. Spikes vanish before `ps` can see them — use
**`~/ros2_ws/tools/cpu_catcher.sh`**.
⚠️ **No rate or CPU number is trustworthy without `ps -eo pid,pcpu --sort=-pcpu` first** — the
rate you measure may be reporting CPU starvation, not the thing you meant to measure.
🔑 **Prove a node dead with `pgrep`, never with `ros2 node list`** — the daemon cache showed
ghost `/camera/*` nodes for minutes after a stop (08-22).
⛔ **Never read a quiet topic as evidence — prove a NON-ZERO baseline first.** The same rule
applies to any *detector*: prove the detector itself was live across the window (the
`create_participant` FC-reboot detector was blind for the whole 08-21 soak because
`microxrce-agent` was stopped with the stack). → [[fc_hardfaults]]
🔴 **09-02: the `ros2` CLI ITSELF is an unreliable ruler here.** `ros2 topic hz /scan` and
`ros2 topic echo /scan --once` BOTH returned nothing while `rover-scan` + `rover-camera` logged
perfectly healthy and `topic list` showed the topic registered. ⛔ **`--no-daemon` is NOT a valid
flag on `topic hz`** (arg error — it exists on `list`/`echo` only), so the usual workaround does
not apply. **Result: the FPV video's `/scan` cost went UNMEASURED.** Don't call `/scan` dead on CLI
silence — reach for a ruler that isn't the ros2 CLI. → [[independent_rulers]]

## Proving `vision_streaming` is ACTUALLY streaming (not just `active`)
✅ **09-02 method, fast and decisive:** `pgrep -af "[f]fmpeg"` should show the encoder at **~110% CPU**,
and `printf '<pw>\n' | sudo -S ss -unap | grep 5602` should show **`wfb-server` bound on 5602**
receiving the RTP. Encoder live + radio path bound = genuinely streaming.
⛔ **Do NOT use `/proc/<pid>/io` `wchar`** — RTP goes out via `sendto`, which does **not** increment
it. You will see ~200 B/s (just the `-progress pipe:1` output) and wrongly conclude the stream is
dead. 🔑 The node resolves the camera by ID, so a `/dev/videoN` shift is normal and handled: it
logged "conf says `/dev/video0`, resolved to `/dev/video8`" and worked.

## Domains, tools, access
⚠️ **Replays need `ROS_DOMAIN_ID=42`; the LIVE stack is domain 0.**
⚠️ **`fps` is INERT in QGC.**
✅ **I can read/write PX4 params myself:** `python3 ~/ros2_ws/tools/set_param.py NAME [value]`
(refuses while armed). **Don't ask the operator to read QGC.** ⚠️ writes are **RAM ONLY** —
finish with `param save`. 🔑 autopilot is `1:1`; never read vehicle state from the GCS at `255:190`.

## Sessions survive the link (09-04)
✅ **`tmux`/`screen`/`byobu` were ALREADY installed** — nothing to install; what was missing was
using them. **Long jobs go in `tmux new -As rover`** (bags, replay-maps, floor tests) or they die
with the SSH link. `~/.tmux.conf` = 50 k scrollback + mouse + `aggressive-resize`.
✅ **sshd now probes dead peers** — `ClientAliveInterval 30` / `CountMax 4` in
`/etc/ssh/sshd_config.d/60-keepalive.conf` (was 0 = never probe, so dead sessions parked).
🔑 **That reaps the SESSION, not the WORK — it makes tmux MORE necessary.** → setup_manual §E4b

## Interfaces (09-03) — the names in the older docs are WRONG
🔑 **Uplink is `wlx8c86dd5beed9`** (static `192.168.1.240/24`, route metric 50) — measured 09-03 as
a **TP-Link Archer T2U PLUS `2357:0120` (RTL8821AU)** on driver **`rtl88xxau_wfb`**, syspath `4-2`.
🔴 **THE ADAPTER WAS SWAPPED AND NO DOC CAUGHT IT** — every doc said "RTL8821CU
`wlx90de80d824d6`"; **`0bda:c811` is not in `lsusb` at all** and that stanza is commented out in
`50-cloud-init.yaml`. **Read `ip -br addr` + `lsusb`, never a NIC name or chipset out of a doc.**
⚠️ WFB NICs are the OTHER two: `wlx782288d98f91` (`1-1.1`) / `wlx782288d993c0` (`1-1.3`),
`0bda:a81a` on `rtl88x2eu`.
🔑 **No `wlan*` at all** — `disable-wifi-pi5` overlay is live (plain `disable-wifi` is silently
ignored on a Pi 5; that is why it was twice recorded as done while the radio was still up).
✅ **`eth0` = wired recovery, added 09-03** — `ssh roz@10.10.10.10` (laptop `10.10.10.20/24`) or
`roz@Vind-Roz.local`. ⚠️ **address exists ONLY with carrier**; empty `ip -br addr show eth0` with
no cable in is CORRECT, not a fault. Judge it by `networkctl status eth0` → `routable`.
⚠️ **Cable-untested as of 09-03.** → setup_manual §E5b

## `claude` IS A SHELL FUNCTION, NOT THE BINARY (added 2026-09-07)
🔑 **`~/.bashrc` defines a `claude()` wrapper that launches Claude inside tmux session `vindroz`**
(attach if it exists, create if not), so an SSH/PuTTY drop no longer kills the session. Detach
`Ctrl-b d`; reattach with `claude` or `~/claude-tmux.sh`. Defined ABOVE the pre-existing
"Claude Auto-Wake" block so that block's bare `claude` call goes through it too.
⚠️ **`which claude` still prints the nvm binary — use `type claude` to see the wrapper.**
✅ **Bypasses tmux automatically** when already in tmux (`$TMUX`), on a non-tty (so pipes and
scripts are unaffected), when `-p`/`--print` is passed, or if tmux is missing. **`command claude`
forces the raw binary.**
⚠️ **tmux does NOT survive a companion reboot** — rerun the wrapper afterwards; the conversation
itself persists in `~/.claude/projects/-home-roz/<session-uuid>.jsonl` and resumes with
`claude --resume <uuid>`. ⛔ **Never run two `claude` processes against the same `.jsonl`.**
⚠️ Backup of the pre-wrapper file: `~/.bashrc.bak-tmuxwrap-20260907_222109`.

## READING RC CHANNELS — MAVLink IS THE RELIABLE RULER (2026-09-07)
🔑 **`ros2 topic echo /fmu/out/input_rc` returned NOTHING three times on a topic that was provably
live**, `--no-daemon` included. **MAVLink `RC_CHANNELS` via pymavlink on `tcp:5760` answered instantly**
and gave all 18 channels. ⇒ **when the ros2 CLI goes quiet, reach for MAVLink rather than concluding
anything** — and never read the silence as "the TX is off". (Another instance of the ros2-CLI-as-
unreliable-ruler trap above; [[independent_rulers]].)
⚠️ **The status topic is `/fmu/out/vehicle_status_v1`, NOT `/fmu/out/vehicle_status`** — the old name
resolves to nothing and `ros2 topic echo` reports it as "not published yet", which reads like a dead
FC. ⚠️ **The bridged `/fmu/` set is THIN and appears lazily** — after an FC reboot only ~12 topics
existed; `manual_control_setpoint`, `actuator_outputs` and `esc_status` were **absent**, so do not
plan a measurement around them without checking `ros2 topic list` first.

## 🗂️ FILESYSTEM LAYOUT — REORGANISED 2026-09-12 (83 loose `$HOME` files → 4)

- `~/rover_data/{maps,bags,logs,fc}` — **MUTABLE DATA.** ⛔ deliberately NOT inside `ros2_ws`:
  a map `.db` is ~166 MB and GitHub hard-rejects >100 MB blobs.
- `~/apps/` — source and build trees; all were git clones. 🔑 **Nothing in `$HOME` was ever a live
  service dependency** — services run from `/usr/local/bin`, DKMS from `/usr/src`.
- `~/bin/` — loose scripts. `~/apps/stray_home_ws/` — a colcon workspace someone built in `$HOME`
  (moved, NOT deleted).
- ⛔ **`~/ros2_ws` and `~/codex-work` DID NOT MOVE** — systemd references them by absolute path.
- 🔴 **THE MAP MOVED: `~/house_map_v4.db` → `~/rover_data/maps/house_map_v4.db`** (3 configs +
  3 tools updated, `ros2_ws` `2fa781a`). **Any doc still naming the old path is STALE.**
- ✅ **DISK 61% (22 G free) as of 2026-10-29, re-checked 10-30** (was 85% / 8.7 G); `rover_data/bags` now 6.6 G, journal capped 200 M. ⛔ `map_run_20260809_185011`
  is NOT disposable — it is the replay adjudication bag. The two `mapping_run*_20260802` are
  false-map era.

## 🔑 BOOT-CLOCK TRAP — moved from `MEMORY.md` 2026-09-18

**This box's journal restamps early boot.** `ExecMainStartTimestamp` plus `NRestarts=0` once forged a
completely convincing "service up 11 hours" on a unit that was **4 minutes old**.
⛔⛔ **CHECK `/proc/uptime` BEFORE READING ANY DURATION OFF A TIMESTAMP.**
🔑 Same family as the other ruler traps here: `active` proves nothing, `is-active` proves nothing,
and a quiet topic is not evidence — prove a non-zero baseline first.

## 🧹 2026-10-30 CLEANUP (operator-approved, each item checked unreferenced/not running first)
- **Deleted from `ros2_ws`:** `rc_control/camera_sw_node_obsolute.py` (`063c614`) · `shutdown_reboot_node_obsolute.py`
  (`4259557`) · `shutdown_reboot_node.py.save` (`1b14f6b`) · 4 stale `.save`/`.swp` in `collision_manual_mode` +
  `obstacle_distance` (`88c6408`) + their `build/` copies. ✅ **RC CH10 shutdown/reboot is LIVE in
  `rc_control_node.py`** (reads `rc_mapping.yaml` `shutdown_reboot_node:` section — a label, not the deleted file).
- **Deleted from the system:** `/var/lib/aide/aide.db.feb22.bak` + `aide.db.new` (~240 MB; live `aide.db` kept) ·
  `/etc/sys_version.save` · `/etc/vision_streaming.conf.bak` (+ `codex-work/System_files` copies, `8196412`).
- **Docs:** `ros2_ws/docs/ros2_architecture.md` → `docs/archive/` (`28ec54f`). `todos.md` swept of done items.
- **Claude Code:** synced plugins `carta-investors`/`engineering`/`cowork-plugin-management` disabled → `reference_services`.
- Checked and clean: no orphan pkgs in `build`/`install` (731 M / 365 M, all have src).


## Index lines moved out of `MEMORY.md` at the 2026-11-15 compaction (verbatim, as they stood)
- > ⚠️ **INDEX, NOT A STORE. One line per entry — leave a POINTER, not the fact.** 🔑 Judge by that, not by line count. 🔴🔴 **CAP = 24.4 KB AND IT TRUNCATES THE TAIL SILENTLY — no error, no marker** (verified 09-18 in the claude binary). **17.1 KB is the recompaction TARGET, never the ceiling** — ⛔ don't read the hook's nag as the limit, and ⛔ don't obey it mid-task. **KEEP ≥4 KB HEADROOM (≤20.4 KB).** ⚠️ measure with **`wc -c`**: python `len()` counts CHARACTERS and reads ~6% low on this emoji-heavy file.
- **feedback (RULES) — 🔴 OPEN THE FILE, THE ONE-LINER IS NOT THE RULE:** `ask_before_param_change` **(⛔ NEVER WRITE A VEHICLE PARAM WITHOUT AN EXPLICIT YES; reading is free)** · `always_push` **(commit ⇒ PUSH, never ask; →master ⛔ NOT main)** · `verify_after_editing` · `notify_before_recording` · `describe_before_executing` **(⛔ "armed" is NOT "go")** · `answer_short` · `close_todos_on_completion` **(done ⇒ remove, or ✅ DONE+date+HOW, same session)** · `explain_in_prose` · `defer_memory_updates` · `debug_before_documenting` · `scope_px4_params_by_control_flags` · `test_before_concluding` · `log_the_discriminator` · `independent_rulers` · `check_docs_before_measuring` · `eliminate_hypothesis_whole_family` · `crash_recovery_checkpoint` · `use_dds_not_mavlink` · `camera_qgc_only` · `dkms_arch` · `wlan0_persistent_name`
- ✅ **"uXRCE UART REBOOTS THE COMPANION" = RC CH10, NOT A FAULT** (2014=reboot · 1514=shutdown · 1011=safe). 🔑 **CHECK CH10 BEFORE debugging any companion restart** — but 🔑 **CH10 AND EVERY CLEAN REBOOT LEAVE A SYSTEMD SHUTDOWN SEQUENCE, so a journal that just STOPS EXONERATES IT.** → `rc_ch10_reboots_companion`
- ✅ **FC HARDFAULTS CLOSED 08-29 — ⛔ DON'T REOPEN.** 🔴 **ONLY LIVE HAZARD: the fw is OUR OWN BUILD ⇒ ANY reflash from upstream or `~/apps/fc_firmware` BRINGS THEM BACK — verify by GIT HASH, not `flight_sw_version`.** `a52c38b07d`, tag `pxlabs-v1.17.0-r2-Beta`. → `fc_hardfaults`
- 🔑 **BOOT-CLOCK TRAP — `/proc/uptime` BEFORE READING ANY DURATION OFF A TIMESTAMP.** ⚠️ **a GAP in a timestamped log is not a fault either — grep `timesyncd` for a clock STEP first.** → `this_machine`
- **Numbered backlog → `todos.md`.** ✅ #22/#25/#26/#27 live there; **#23/#24 never used.** 🔑 **numbers are the contract between the two files — never cite one that doesn't exist.** ⛔ **`5. Antenna tracker HW` was DROPPED 09-19. Do not resurrect it.**
- 🔴 **NO Wi-Fi fallback — remote = WFB → relay:2222**; ⚠️ eth0 wired `ssh roz@10.10.10.10` UNTESTED → setup_manual §E5b. **[OUTDOOR] O1-O5:** 360 lidar (TO BUY; ⛔ STL-19 GONE to another project) · DroneCAN GPS · lidar SLAM · GPS Nav2 · outdoor safety. ⚠️ **`align_mode:=HW` untested** — kills the depth-glitch class, saves 71%/core.
- `vind-rly` RPi5 | `ssh vind-admin@10.5.5.77` | tunnel 2222→:22 | NO RTC BATTERY (boots `Aug 23`); ✅ time = companion chrony · ✅ fan OK 11-15 → `relay_ntp_setup`. 🔴 **SD IS MARCH-VINTAGE, repo has NO REMOTE — a pull DEPLOYS NOTHING.** Cluster · CPE610 · ping traps → file.
- 🔴🔴 **2 LIVE PATs STILL UNREVOKED (08-20): `~/git_key` + a CLASSIC scope-`repo` token in `~/.claude/history.jsonl`.** ⛔ **OPERATOR MUST REVOKE IN A BROWSER.** ✅ Revoking breaks nothing (all remotes SSH). 🔑 **NEVER PASTE A SECRET INTO A PROMPT.** → `codexwork_token_in_remote`
- **Service state → `reference_services`** (⚠️ `tfmini` DISABLED — MUST enable for the DRONE · `rover-ekf-bridge` **and `rover-nav2`** DISABLED on purpose — both MOVE the rover, manual start per run; 🔑 **restarting `rover-nav2` IS the costmap clear**). 🔴🔴 **`active` PROVES NOTHING (twice: all `active`, depth/`/scan`/`/odom` 0.0 Hz) — MEASURE RATES.**

- 🔧 **12-21 Codex bridge:** `~/bin/ask_codex.sh [-C dir] "prompt"` = `codex exec -s read-only`, stdin closed (else it hangs), answers saved `~/pxlabs_docs/codex/`. Needed `apt bubblewrap` + `/etc/apparmor.d/bwrap` (userns allow for /usr/bin/bwrap; Ubuntu 24.04 blocks unprivileged userns). ROZ-NAV2 has NO internet → sync ros2_ws by `git push roz@10.10.10.11:ros2_ws main:refs/heads/sync-from-companion -f` + `git merge --ff-only` there.
- 🔴 **12-21: sudo is NOT always password-protected.** `/etc/sudoers.d/roz-codex` (02-22) = NOPASSWD for `systemctl`, `journalctl`, `tee`, `cp`, `apt` ⇒ effectively passwordless root (tee/cp into /etc). ⛔ So a "negative test" with `sudo -n systemctl restart X` REALLY RESTARTS X (did it to rover-odometry 01:08, harmless). Operator decision whether to narrow it.
- 12-21 `rover-autonav-watchdog` installed then DISABLED (redundant); AutoNav unit now never gives up (`StartLimitIntervalSec=0`).
