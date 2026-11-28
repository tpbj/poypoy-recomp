# Headless test speed: measurements

> **Research notes.** Written while the port was being brought up and tested; kept
> because later bot / NPC work and a readable-source effort will need them. Function names are
> the names in `symbols.toml` and are informed guesses unless a line says *observed* or
> *confirmed*. One-off scripts and screenshots these notes mention were not kept in the public
> tree. The organised summary is [GAME_INTERNALS.md](../GAME_INTERNALS.md).

(Mesa 22.3.6, "NV134"), Debian 12. Stock binary: `build-re/PoyPoy_Recompiled` (private copy of
build-release made at 22:12). Prototype binary: `<workspace>/perf-sandbox/poypoy-recomp/build-base/`.

## Summary

| | title | 3D lobby | Iceberg match |
|---|---|---|---|
| Before (what `--headless` did by default) | 38 f/s = 0.64x | 33 f/s = 0.54x | 38 f/s = 0.63x |
| **Recommended config, stock binary, no rebuild** | **~215 f/s = 3.6x** | **193 f/s = 3.2x** | **~185 f/s = 3.1x** |
| Recommended config + 5-line framework patch (prototype) | ~400 f/s = 6.7x | 266 f/s = 4.4x | ~232 f/s = 3.9x |

All three rows produce the **same guest behaviour**: identical `frame_fingerprint` judge columns
on every frame (details below).

1. `frame` counts guest VBlanks. Each one is exactly 564 480 guest CPU cycles
   (33 868 800 Hz / 60), read from the `cyc` column of `frame_fingerprint` on every frame of
   every run. So guest-time / wall-time = frames per wall-second / 60. The stock default
   really was about 0.6x real time.
2. Cause of the slowness: `--headless` always uses the **software rasteriser**, and with no saved
   player choice the internal resolution is **4x**. The software renderer then draws every
   primitive twice, once at native size and once into a 4096x2048 mirror. Setting the internal
   resolution to 1x removes the mirror: 5x faster, guest behaviour identical.
3. Why the earlier attempts "made no difference": three orphaned `build-re` instances were still
   running when I started (pids 46694, 46759, 47570, parent = systemd). One of them owned port
   4372, so later runs could not bind the port and every debug command (`frame`, `video_info`,
   `screenshot_hires`, `host_profile`) was answered by the old 4x instance. `tools/bench.sh` causes
   this: `kill -9 %1` kills the `timeout` wrapper, not the game. I killed those three (they were
   `build-re/` on port 4372, i.e. this task's lane) before measuring. With a clean port, the 1x
   setting, `--headless-opengl` and the log line all behave as documented.
4. `idle_skip = true` makes this game **slower** (about -17%) on the stock runtime, and
   `idle_skip_store_counters` on the audited `v_wait` loop gives nothing: this game does not wait
   for the frame in `VSync`. It waits in its own task-scheduler loop (below), which the stock
   detector refuses to skip.
5. With 1x, the remaining single-core time is ~70% recompiled code + runtime checks and ~28%
   rasteriser (`phase_profile`). At the title 95% of guest cycles, and in a match 53%, are the
   scheduler's frame-wait poll. A 5-line change to the framework's idle-skip detector removes
   that; prototype built and checked in the sandbox.

## How it was measured

`scripts/perfbench.py` starts one private instance, queues a fixed input route with
`input_route_append` / `input_route_start at_frame=2000` (inputs are consumed once per guest
VBlank, so they land on the same guest frames in every run), then reads

- `frame_wall_ring`: the runtime's wall-clock stamp of every guest VBlank → frames per
  wall-second per window;
- `frame_fingerprint`: per-frame judge columns `cyc, wc, ws, mmio, mc, sp, sc, qc` (guest cycle
  counter, RAM write count and sum, ordered hash + count of device-register writes, scratchpad
  writes). `scripts/fpdiff.py A B` compares two runs frame by frame. `PSX_DEBUG_FMV_QUIET=0` is
  set as the framework doc asks for identity runs.

Windows (guest frames): title 1400–2000, menus 2000–2700, match 3300–4800 (route "match":
Start, Cross x4, Down, Cross, Cross = Iceberg; screenshot at 4801 shows the live match with the
timer at 01:28), lobby 2900–4400 (route "lobby": Start, Down, Cross, Cross, Cross; screenshot at
4400 shows the 3D lobby). Each instance starts from an empty private memory-card folder.

Noise: repeated runs of the same config varied by about ±6% (title 202–223, match 178–190).
Another test instance used one core during most runs. No `ninja` build was running at the
start of any run listed below (recorded per run). Cells are from 1–3 runs each.

## Levers tried

Stock binary `build-re`, one instance. f/s = guest frames per wall second; (x) = guest/wall.

| # | Setting | title | lobby | match | Behaviour-safe | Evidence |
|---|---|---|---|---|---|---|
| 0 | Default: software, internal resolution 4x, idle_skip off (`r_s4`, `r_s4_lobby`) | 38.2 (0.64x) | 32.5 (0.54x) | 38.0 (0.63x) | reference | log: `supersampling 4x`; `video_info` effective_scale 4 |
| 0b | Same + `idle_skip = true` (the config in build-re when I started; `s4_a`) | 33.5 (0.56x) | not run | 34.2 (0.57x) | yes | fpdiff vs #1 at same card state: identical, 4820 frames |
| 1 | **Internal resolution 1x** (`PSX_INTERNAL_RESOLUTION=native` or settings.toml), idle_skip off (`r_ref`, `r_ref2`, `final_cfg`, `n1_lobby`) | 202–223 (3.4–3.7x) | 193 (3.2x) | 178–190 (3.0–3.2x) | **yes** | fpdiff `r_ref` vs `r_s4`: all 8 judge columns identical on frames 1–4820 |
| 2 | 1x + `idle_skip = true` (`r_idle`) | 148 (2.5x) | not run | 154 (2.6x) | yes, but slower | fpdiff vs `r_ref`: identical |
| 3 | 1x + `idle_skip_store_counters`, sites `0x80069390`, `0x800693DC` (v_wait; `r_ext`) | 164 (2.7x) | not run | 150 (2.5x) | yes by the framework's contract; no gain | `cyc, mmio, mc, sp, sc, qc` identical; `wc`/`ws` differ from frame 20 (fewer counter stores, which is the documented effect) |
| 4 | 1x + store-counter sites `0x80011DB4`, `0x80011DD0` on the **stock** runtime (`r_sched`) | 126 (2.1x) | not run | 130 (2.2x) | yes; slower | fpdiff identical; detector runs (41% of listed profile samples) but never skips |
| 5 | `--headless-opengl`, 1x (`r_gl1`) | 227 (3.8x) | not run | 170 (2.8x) | yes | fpdiff vs `r_ref`: identical |
| 6 | `--headless-opengl`, 4x (`r_gl4`) | 142 (2.4x) | not run | 122 (2.0x) | yes | fpdiff vs `r_ref`: identical |
| 7 | TCP `turbo enabled=1` | not measured | | | n/a | Read in `main.cpp` (~line 10858): in headless the frame end returns with `skip_pace = 1` before the turbo test is reached, so headless is always unpaced and turbo cannot change anything |
| 8 | `--memcard-dir saves-PORT` (private cards) | no speed effect | | | **changes the reference** | fresh card vs the shared `saves/` card: `wc/ws` differ from frame 8, `mmio` from frame 109. Card contents are a guest input; compare runs only at the same card state |

Sandbox build (current tree, regenerated sources, so its fingerprints are not comparable with
build-re's; it has its own reference `sb_ref`):

| # | Setting | title | menus | lobby | match | Behaviour-safe | Evidence |
|---|---|---|---|---|---|---|---|
| 9 | Sandbox, unpatched, 1x, idle_skip off (`sb_ref`, `sb_ref2`, `sb_ref_lobby`, `sb_ref_long`) | 208–214 (3.5x) | 239–249 (4.1x) | 187 (3.1x) | 182–186 (3.1x) | reference | |
| 10 | **Sandbox + patch**, 1x, idle_skip + store counters + sites `0x80011DB4`, `0x80011DD0` (`sb_proto`, `sb_proto2`, `sb_proto_lobby`, `sb_proto_long`) | 389–406 (6.5–6.8x) | 450–469 (7.5–7.8x) | 266 (4.4x) | 230–234 (3.8–3.9x) | **yes on what was run** | fpdiff vs #9: all 8 judge columns identical on match route frames 1–12000, lobby route frames 1–4420, and in all 8 instances of the 8-way parallel run |

Boot (frame 1 → 1300, wall): 6.6–7.3 s at 1x, 19.5–22.6 s at 4x. `idle_skip` did not shorten boot
here (8.6–9.3 s with it on).

Not tried: `PSX_RUNTIME_IPO`, `PSX_PGO` / selective runtime PGO (framework doc reports 4–5% on
another title), `PSX_DIRECT_GUEST_MEMORY`, `PSX_NATIVE_STATIC_CALLS` (the last two need
regenerated sources and their own behaviour qualification).

## Where the time goes

At 4x software: another run's `phase_profile` shows gpu 85–88% in a match; my `host_profile`
numbers agree (rasteriser functions dominate).

At 1x software, match (`phase_profile`, 10 s window): static code 71%, gpu 28%, interpreter 1%.
`host_profile` lists only its top 60 PCs (31–33% of samples), so its percentages are shares of
that list, not of all time: `psx_check_interrupts` 30%, `raster_gouraud_triangle` 22%,
`raster_textured_rect_scaled` 12%, `texel_fetch` 7%.

`gcp_ring key=ra` (share of guest cycles by return address): `0x80011DCC` is 95.0% of the title
window and 52.8% of the match window. That is this loop in the boot EXE:

```
80011D94  task_run(sys=$s1, list=$s0):  sh 1, 0x334(sys)
80011DB4:   beqz $s0, 0x80011DD0            ; list finished?
80011DBC:   sw   $s0, 0x368($s1)            ; current task
80011DC0:   lw   $a0, 8($s0)
80011DC4:   jal  ChangeTh (0x80058608)      ; BIOS B0:10, run the task's thread
80011DCC:   lw   $s0, 0($s0)                ; next task
80011DD0:   lh   $v0, 0x334($s1)
80011DD8:   bnez $v0, 0x80011DB4            ; until the flag is cleared
80011DE0:   sw   $zero, 0x368($s1) ... return
```

Once every task has run, `$s0` is 0 and the loop is `beqz` → `lh` → `bnez`: a read-only poll of
the halfword at `sys+0x334`, no store, no MMIO, all registers constant. No instruction in the
EXE stores to `0x334(reg)` other than the `sh` at 0x80011DB0 (scanned all `sh/lh/lhu` with that
offset), so the flag is cleared through another pointer; I did not identify the writer. The loop
can only end when something else writes the flag, and nothing in the loop body writes memory.

The framework's idle-skip detector sees this loop (two block edges per pass, anchors 0x80011DB4
and 0x80011DD0) but `psx_idle_note_check` has a deliberate early return for "several edges per
pass and no counter store", so it never skips it. That is why `idle_skip` only costs time here.

### v_wait audit (lever 3), for the record

`VSync` 0x80069220, `v_wait` 0x80069368 (PsyQ 3.4 LIBETC VSYNC.OBJ per
`notes/symbols/proposed_symbols.toml`; disassembled with `scripts/disasm.py`).

1. 0x8006936C: stores `timeout << 15` to `0x10(sp)`; returns at once if the VSync count at
   `*0x8009D24C` has reached the target.
2. **0x80069390**: load counter, subtract 1, store, reload; if it equals -1 take the timeout path
   (0x800693B0: print via 0x8006765C, `ChangeClearPAD(0)`, `ChangeClearRCnt(3, 0)`, jump to exit).
3. **0x800693DC**: reload the VSync count, branch back to 0x80069390 while below the target.
4. 0x800693F4: exit.

Same structure as the R4 reference audit in `config_schema.md`: the only counter-dependent exit
is the `== -1` timeout test and the counter is a private stack slot. So the two sites are
eligible, but the loop is not where this game spends its wait, and the measured gain is nil.

## Recommended headless test configuration

Works today with the stock binary, no rebuild.

`build-re/settings.toml` (complete file, already in place):

```toml
# Headless testing: render the software surface at native PS1 resolution.
# (Default when no choice is saved is 4x, which makes --headless ~5x slower.)
[video]
internal_resolution = "1x"
```

`build-re/game.toml`, `[runtime]` section (already in place; the rest of the file unchanged):

```toml
[runtime]
window_title = "PoyPoy Recompiled"
memcard_dir = "saves"
overlay_cache = true
idle_skip = false
```

Command line (start as a background job; `scripts/run_headless.sh [PORT] [LIMIT] [BUILD]` does
exactly this):

```sh
PSX_DEBUG_SERVER=1 PSX_INTERNAL_RESOLUTION=native \
  timeout -s KILL 900 build-re/PoyPoy_Recompiled --no-launcher --headless \
  --debug-port 4372 --memcard-dir saves-4372 \
  --disc <workspace>/disc/poypoy.cue > <scratch>/perf/headless-4372.log 2>&1
```

- `PSX_INTERNAL_RESOLUTION=native` does the same as the settings file and does not depend on
  which `settings.toml` the build copy happens to contain; either one is enough. Check the log
  for `internal resolution ... 1x requested` and the absence of a `supersampling` line.
- `--memcard-dir saves-PORT` (relative to the executable's folder) gives each instance its own
  cards. Without it every instance, including build-release on port 4370, reads and rewrites
  `<repo>/saves/card1.mcd` and `card2.mcd`, and the card contents change guest behaviour from
  frame 8. Delete the folder first when a run must be reproducible.
- Stop with `scripts/stop_headless.sh PORT` (kills the game pid). Before starting, check
  `pgrep -a -x PoyPoy_Recompil` for a leftover on the same port.
- Verified with this exact setup (`final_cfg`, files only, no env override): title 223 f/s
  (3.7x), menus 249 f/s (4.1x), match 188 f/s (3.1x), fingerprint identical to `r_ref`.
- `screenshot` (native VRAM) is unaffected. `screenshot_hires` reports `scale: 1` at this
  setting; use a separate 4x instance if a test needs the supersampled image.

`--headless-opengl` at 1x is not faster in a match (170 vs ~185 f/s) and depends on the GL
driver, so plain `--headless` is the recommendation.

## Parallel instances

`scripts/parallel.py` runs N instances at once (ports 4372+, private cards) and reports the
match window. Another test instance was using one core during these runs.

Recommended config, stock binary:

| N | title f/s per instance (min / mean) | match f/s per instance (min / mean) | total match f/s |
|---|---|---|---|
| 1 | 217 | 181 | 181 (3.0x) |
| 2 | 204 / 205 | 169 / 171 | 342 (5.7x) |
| 3 | 149 / 174 | 156 / 161 | 482 (8.0x) |
| 4 | 155 / 158 | 122 / 136 | 545 (9.1x) |
| 6 | 113 / 118 | 99 / 101 | 608 (10.1x) |
| 8 | 84 / 88 | 74 / 78 | 622 (10.4x) |

Patched sandbox build:

| N | title (min / mean) | match (min / mean) | total match f/s |
|---|---|---|---|
| 1 | 388 | 225 | 225 (3.7x) |
| 2 | 382 / 385 | 220 / 222 | 443 (7.4x) |
| 3 | 355 / 364 | 186 / 199 | 596 (9.9x) |
| 4 | 237 / 330 | 164 / 182 | 727 (12.1x) |
| 8 | 162 / 186 | 97 / 106 | 851 (14.2x) |

Per-instance speed holds for **2 instances** (-5%), drops about 10% at 3 and 25% at 4, and
roughly halves at 6–8. The CPU has 4 physical cores; beyond 4 instances the gain is
hyper-threading only (4 → 8 instances adds 14–17% total). Every instance stayed above real time
at N = 8 (74 f/s minimum). All four instances of the stock N = 4 run and all eight of the
patched N = 8 run had fingerprints identical to the single-instance reference, so running in
parallel does not change guest behaviour. Instances of one build copy share `cache/` and
`overlay_captures.json`; no problem appeared, but this game never compiled an overlay.

## Will the normal windowed game run at full speed on this PC?

Likely yes, with headroom, but I did not open a window, so this is inferred.

- The windowed default is the OpenGL renderer at 4x internal resolution. With a hidden GL
  context on the same driver (`--headless-opengl`, 4x) the game ran at 142 f/s at the title and
  122 f/s in the Iceberg match, i.e. 2.0–2.4x the 60 f/s it needs. The log shows
  `OpenGL context created (4.3 (Core Profile) Mesa 22.3.6; NV134)`.
- Not covered by that number: presenting to the Wayland compositor, vsync, audio output, and the
  launcher. nouveau usually cannot raise a GTX 1070 above its boot clocks, so GPU headroom is
  smaller than the card suggests.
- If OpenGL fails to initialise, the runtime falls back to the software renderer, and at 4x that
  is 0.55–0.65x real time: the game would play in slow motion with one core at 100%.

What a person should check at a real window:

1. Start normally and look in the run log for `renderer backend requested: opengl` and
   `OpenGL context created (...)`. A line saying software means the fallback happened.
2. In a match, the game should look and sound normal speed (the timer counts one second per
   second). If it is slow, set Internal resolution to 2x or 1x on the launcher's Display page
   (or `internal_resolution = "2x"` under `[video]` in `build-release/settings.toml`).
3. With `PSX_DEBUG_SERVER=1`, `tools/dbg.py perf` reports presented frames per second and
   `tools/dbg.py video_info` reports `backend` and `effective_scale`.
4. The proprietary NVIDIA driver would remove the nouveau clocking limit; that needs root and is
   only worth it if step 2 shows a problem.
5. Do not run the executable with `--help`: it opens a real window (reported by the parent).

## Not verified

- The windowed game itself (no window was opened); audio; present/vsync cost.
- Lever 7 (turbo) was read in source, not measured.
- Lobby numbers for levers 2–6; each cell is 1–3 runs with about ±6% spread.
- The patch beyond 12 000 frames of the Exhibition route and 4 420 frames of the Cup route: no
  other stage, no 2-player input, no save/load, no savestates, no long soak.
- Who clears the scheduler flag at `sys+0x334`, and why multi-edge polls shifted R4's timing.
- Picture equality by image comparison. The evidence is the fingerprint: every RAM and
  device-register write, including everything the game sends to the GPU, matched on every frame.
  Screenshots were only inspected to confirm the scenes (title, round card, match, lobby).
- `host_profile` covers a third of samples; shares quoted from it are relative to its list.
- Build-time options (IPO, PGO, direct guest memory, static calls) were not tried.
