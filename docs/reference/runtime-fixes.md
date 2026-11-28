# Runtime fixes: multitap, memory-card messages, memory growth

> **Research notes.** Written while the port was being brought up and tested; kept
> because later bot / NPC work and a readable-source effort will need them. Function names are
> the names in `symbols.toml` and are informed guesses unless a line says *observed* or
> *confirmed*. One-off scripts and screenshots these notes mention were not kept in the public
> tree. The organised summary is [GAME_INTERNALS.md](../GAME_INTERNALS.md).

run was headless (software renderer at 1x) from private copies of the build directory with private
card directories; `saves/` was not written (checksums of its three card files unchanged). No
window, real pad, real keyboard or sound was used.

Evidence classes: **O** observed at run time (screenshot looked at, RAM / counter read, file
parsed); **R** read in source or disassembly, not exercised.

Screenshots: `shots/`. Raw outputs: `data/`. Scripts: `scripts/` (section 7).

## 1. Multitap: 3 and 4 human players (F1) — fixed

**Change.** `CMakeLists.txt`: `MAX_PLAYERS 5` (the framework compiles the multitap out below 5).
`game.toml [controller]`: `default_mode = "digital"`, `p2_mode = "digital"`, `lock_mode = true`,
`multitap = true`, `multitap_port = 1`, `multitap_analog = false`. `players = 4` unchanged.

**How seats 3 and 4 were driven.** The debug server could only inject seats 1 and 2. There is no
input-script or virtual-device facility for the other seats in a headless run (headless never
samples SDL devices), so `patches/0002-debug-input-seats-3-plus.patch` adds `port=3..8` to
`set_input` / `press` / `clear_input`: the pad word is written to that seat's SIO pad slot exactly
as the existing `port=2` path does. From there everything is the real path: runtime multitap
protocol, BIOS pad driver, the game's own multitap decoder. Nothing was written into guest RAM.

| Check | Result | Class |
|---|---|---|
| Port 1 buffer `0x800DCEAC` byte 1 is `0x80`, tap pad A id `0x41`; game handler index for port 1 = 3 (multitap decoder) | yes: `00 80 00 41 ff ff ..` | O |
| Pad map `0x800DCCD4` = `00 01 02 03` | yes (after PLAYER SET UP) | O |
| 3P and 4P rows switch to human | yes, `human = [-1,-1,-1,-1]` | O |
| 4 humans: each picks his own character with his own pad | Harry / Joey / Kool / Arnold (`shots/mt_4_and_3_humans_setup_entry_match.png`) | O |
| 4 humans: each pad moves only its own character | Practice and a Flat Land match; 8 of 8 moves isolated, others exactly 0 (`shots/mt_4_humans_each_pad_moves_own.png`, final binary: `mt_4_humans_flat_land_final_binary.png`) | O |
| 3 humans + 1 CPU: same | 6 of 6 isolated | O |
| Tap on, one pad only: menus and match | P1 alone drives title, MODE SELECT, set-up, match; 2 of 2 isolated | O |
| Tap on, two pads: 2P = tap pad B | set-up accepts 2P, 4 of 4 isolated (`shots/mt_2_humans_tap_on.png`) | O |
| Launcher Multitap switch off (`settings.toml [controller] multitap = false`) | two plain ports: buffers `00 41 ff ff`, pad map `00 04 05 06`, P1 / P2 isolated, 3P row refuses to become human (`shots/mt_2_humans_tap_off.png`) | O |
| Normal (non-debug) input path still reaches seat 1 | `set_input layer=host` (virtual gamepad through the ordinary offline pad resolution) moved P1 by 1470, others 0 | O |
| Keyboard-only play controls player 1 | the keyboard is read in the same resolution function as that virtual pad and P1's device defaults to "keyboard"; a headless run has no keyboard focus, so key presses themselves could not be sent | R |

**Analog-mode risk (O2 of the modes report).** `lock_mode = true` with both modes digital makes the
runtime clamp every seat to digital after all settings are read, refuse the Analog toggle (F3 /
pad Misc1) and switch off "DualShock on tap" (R: `main.cpp` lock block, `toggle_live_pad_mode`).
Observed: an instance started with a player's `settings.toml` values (`p1_mode = "analog"`,
`multitap_analog = true`) still presented pad id `0x41` and P1 played normally. So a stale or
hand-edited setting cannot produce a dead controller.

**Shipped defaults.** Multitap on, in port 1; all seats digital and locked; Analog toggle disabled;
P1 device keyboard, P2-P5 none until the player assigns devices in the launcher (R: `main.cpp`
defaults; the launcher-written `settings.toml` shows the same).

**Keyboard layout.** `config/keybinds.ini` had the framework default for players 2-5: the same
arrows / X S Z A as everyone. R: the runtime merges a player's keyboard section into whatever
device that seat uses (`pad_sources_for`, `capture_pad_slot_view`: `btn &= pad_from_keyboard(player)`),
so with one keyboard and pads on seats 2-4 the keyboard would steer every seated player. The file
now gives player 2 the number pad and players 3-5 no keys (one inert placeholder each, because a
fully unbound player is reset to the default map on load). All key names checked against SDL's
scancode table. **Not exercised** (needs a focused window). `build-release/keybinds.ini` is the
owner's copy of the old file and was left alone: delete it (the next build copies the new one) or
copy `config/keybinds.ini` over it. Packaged builds do not ship this file, see section 4.

Side effect: `Replay not recorded: a multitap is attached` is now true; the framework records no
replays for multitap sessions.

## 2. Memory-card messages (F2) — fixed, and the game's format offer now works

**Root cause (R, then O).** `MemCard_CheckSlot` (0x80019A7C) maps the four card events to
1 / 2 = usable, -1 = no card (timeout event), -2 = unformatted ("new card" event after
`_card_load`), -3 = error. The native card service in `psxrecomp/runtime/src/native_bios_card.c`
answered an empty slot with the error event and an unformatted card's `_card_load` with the error
event, so both became -3, "Failed to access".

**Fix (`patches/0003-native-card-timeout-unformatted-format-events.patch`).**
- Empty slot: event `0x100` (timeout) and card status `0x11`, as the console BIOS reports it.
- `_card_load` on a readable card without the "MC" header: event `0x2000`.
- Second defect found while testing the first: the game offers to format, and `MemCard_Format`
  (0x80019D28) waits for a hardware card event after `format()`. The native `format()` delivered
  none, so choosing **Yes** hung the game on that prompt for good (O, before the fix: card
  formatted on disk, screen stuck). `format()` now queues its completion as the port's next card
  result and clears the new-card flag.

| Case | Load (Exhibition Select + OK, and Cup Select) | Save at the lobby terminal | Class |
|---|---|---|---|
| No card | "ERROR[1P] No Memory card found." | "No Memory card found. Please insert a Memory Card." | O `shots/mc_no_card.png` |
| Unformatted (0xFF image) | "ERROR[1P] Memory card not formatted." | "Memory card not formatted. Do you want to format the Memory card?" Yes / No, cursor on No | O `shots/mc_unformatted.png` |
| Unformatted, answer Yes | | formats, then "Data saved successfully."; the card file has the "MC" header and `BASLUS-00486PoyPoy`, checksum valid; a second save shows the overwrite prompt and succeeds | O `shots/mc_unformatted_format_yes_then_save.png` |
| Good card (the 100 % save) | Exhibition proceeds to PLAYER ENTRY; CHARACTER SELECT shows CLASS KING, 9,667,000 | overwrite prompt, "Data saved successfully." | O `shots/mc_good_load_overwrite.png` |
| Corrupt save | "ERROR[1P] Failed to load data." | overwrite prompt, saved | O `shots/mc_corrupt.png` |
| Full card without a Poy Poy save | "No game data found on the Memory card." | "Not enough blocks available." then "Please insert another Memory Card or delete some files." | O `shots/mc_full.png` |
| Save only in slot 2 | "No game data found on the Memory card." | saves to slot 1 | O `shots/mc_slot2.png` |

All as in the modes report except the two fixed rows. Every run ended with `dispatch_stats`
miss_total 0 and `unknown_dispatch_log` total 0. Not tested: answering No to the format offer
beyond seeing the cursor there; formatting a card in slot 2; a card that fails while being
written.

## 3. Memory growth (O1) — bounded by design, not a leak; nothing patched

**What grows.** Fixed-size diagnostic history rings that the framework keeps in every build
(`PSX_DEBUG_TOOLS` is already OFF here), touched for the first time as they fill:

- The 752 MB anonymous mapping directly after the executable is its `.bss`. Symbols of 1 MB or
  more add up to 715 MB; the big ones are rings: `g_fntrace_ring` 144, `s_taps` (audio PCM
  history) 64, `sio_irq_buf` 40, `s_sreg_trace` 36, `sio_txn_buf` 34, `s_events` 32, `sio_trace_buf`
  28, several `s_ring` of 24-32 MB.
- The other large anonymous mappings are `calloc`s made once at start-up, identified with a
  malloc-logging shim (`scripts/bigalloc.c`, `data/bigalloc_*.log`): `debug_server_history_init`
  (write and MMIO histories: 26 + 26 + 128 + 72 + 20 + 40 + 20 MiB, "mandatory late-probe histories
  belong to the execution session, not TCP"), `debug_server_init` (31.6 + 18 + 10 + 208 MiB, only
  with the debug server on), `debug_server_record_display_frame` 64 MiB, `gp0_execute_command`
  48 MiB. Totals: 744 MiB with the debug server on, 476 MiB with it off.

**Why it is bounded (R).** Every one is a ring indexed modulo a compile-time capacity, e.g.
`sio_irq_idx = (sio_irq_idx + 1) % SIO_IRQ_RING_CAP` (`sio.c`), `seq & (FNTRACE_RING_CAP - 1)`,
`calloc(WRITE_TRACE_ALL_CAP, ...)` once. No allocation happens per frame; the C heap stayed
constant in the earlier report.

**Evidence that it levels off (O, attract loop, debug server on, `data/soak_rss.tsv`,
`data/memmap_frame_*.json` from `scripts/memmap.py`, which reads the kernel's page map):**

| Guest frame | RSS | What was still filling |
|---|---|---|
| 23,845 | 578 MB | `sio_irq_buf` 17.8 of 40, `sio_trace_buf` 14 of 28, `s_events` 10 of 16 |
| 59,251 | 642 MB | those three now full (+22, +14, +6 MB) |
| 127,754 | 666 MB | |
| 139,378 - 151,273 | 666 MB | |
| 174,057 (48 guest minutes) | 668 MB | one 24 MB ring at 8 MB, one calloc ring +20 MB over the last 115,000 frames |
| 162,908 - 201,014 (56 guest minutes) | 668.4 MB, identical in the last four samples | nothing |

Growth fell from about 2.3 MB per guest minute to zero over the last 10 guest minutes (the run
was then stopped; `dispatch_stats` still 0 misses at frame 201,014). The rest of the capacity belongs to
rings that are written rarely or only when a trace is switched on (`g_fntrace_ring` 2 of 144 MB).
The absolute ceiling, if every ring were ever filled, is the mapped size: about 1.4 GB virtual.
Expect about 0.7 GB resident in a long session; more only with tracing enabled.

**Can it be turned off?** Not at run time at this framework pin; I found no setting or environment
variable (R). It is a framework design shared by all its titles, so I did not patch it. One
compile-time switch exists for the audio history (`PSX_DISABLE_AUDIO_PCM_HISTORY`, 64 MB), not
tried. Not measured: the OpenGL window, a session with real audio output.

## 8. Not done, not verified

- One disassembly listing I asked for during the card work (the game's card-event set-up routine
  at 0x80019420, to read which event handle is which) was refused by the tool's approval gate and
  I did not retry it. The event order used in section 2 comes from the game's own mapping in
  `MemCard_CheckSlot` and is confirmed by the messages the fixed build shows.
- Nothing in a real window: OpenGL renderer, sound by ear, real pads on seats 1-4, the launcher's
  Controls / Multitap / Mods pages, real keyboard input, and the new keyboard layout.
- Whether a physical pad's Analog button really does nothing (R only).
- `[controller] select_shortcuts` is left at the framework default: with a pad, Select + R1 /
  Select + L1 / Select + R3 open the framework's save-state menu, fast-forward and rewind. Poy Poy
  itself uses Select (camera) and Select + Start (soft reset). The framework documents
  `select_shortcuts = false` for such titles; that is the maintainer's choice and was not changed.
- No release package rebuilt; Windows untouched.
