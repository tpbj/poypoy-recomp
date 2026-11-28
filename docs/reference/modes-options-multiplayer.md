# Modes, options, multiplayer, memory-card cases, stability: test results

> **Research notes.** Written while the port was being brought up and tested; kept
> because later bot / NPC work and a readable-source effort will need them. Function names are
> the names in `symbols.toml` and are informed guesses unless a line says *observed* or
> *confirmed*. One-off scripts and screenshots these notes mention were not kept in the public
> tree. The organised summary is [GAME_INTERNALS.md](../GAME_INTERNALS.md).

modified except `build-mp/mc-*/`, `build-mp/saves-*/` card directories), headless software renderer at
1x, debug ports 4374 / 4375. Nothing was built, committed or fixed. Nobody listened to the audio and
no real window, gamepad or keyboard was used.

Evidence classes used below:

- **O** observed: screenshot looked at, RAM value read, debug-server counter, or log line from a run.
- **P** observed after a RAM poke (the poke is named). The game logic ran, but the situation was forced.
- **I** inferred: from reading code or tables, not exercised.

Screenshots are in `shots/`, raw result files in `data/`, scripts in `scripts/` (see section 6).

## 1. Checklist

Counts: **44 PASS, 4 FAIL, 2 NOT TESTED** (50 rows). The four FAIL rows are two defects: the missing
multitap (rows 1.3, 1.4) and the memory-card status messages (rows 5.1, 5.2).

| # | Item | Result | Evidence | Class |
|---|---|---|---|---|
| 1.1 | PLAYER SET UP: a slot can be set to human only when a pad is present for it | PASS | Without a pad in port 2, Left on the 2P row does nothing (`shots/mp_setup_2P_refused_without_pad.png`); with a pad it switches (`mp_setup_2P_human_port2.png`). This is why the earlier agent could not switch 2P: the debug `port=2` pad is plugged in only once it has been driven. Code: 0x80049774 allows 1 human, 2 if port 2 holds a digital pad, 4 if either port holds a multitap | O + I |
| 1.2 | 2 human players, two direct ports, each pad moves only its own character | PASS | Real injection on port 1 and port 2 through the runtime's SIO. Practice arena, 40 frames per direction: P1 Right (+1400, 0), P2 Left (−1400, 0), P1 Up (0, +1470), P2 Down (0, −1400), all other players 0 (`shots/mp2_isolation_port2_sheet.png`, script `mp_isolation.py mp2 --port2 2`). 2P also operated PLAYER ENTRY, GLOVE SET UP and the card Select with its own pad | O |
| 1.3 | 3 human players (multitap) in this build | **FAIL** | The build cannot present a multitap, see section 3. 3P row refuses to become human (`human` flags stayed `[-1,-1,cpu,cpu]`) | O + I |
| 1.4 | 4 human players (multitap) in this build | **FAIL** | Same cause | O + I |
| 1.5 | Game-side 3-player logic (multitap simulated in the pad buffer) | PASS | `faketap.py` writes a multitap-format buffer for port 2. 3 humans + 1 CPU in Practice: each of the three pads moved only its own character by exactly 1400 units, others 0 (`shots/mp3_isolation_sheet.png`) | P |
| 1.6 | Game-side 4-player logic (multitap simulated in the pad buffer) | PASS | 4 humans: each pad chose its own character (Harry / Joey / Kool / Arnold, `shots/mp_entry_each_pad_own_column.png`) and glove, and moved only its own character: deltas 1400, −1560, 1352, −1320 (X) and 1400, −1679, −1554, 1320 (Z), all others 0 (`shots/mp4_isolation_sheet.png`) | P |
| 1.7 | 3-player match with 4P set to OFF | PASS | Desert match with three HUD panels, player count byte 3 (`shots/three_player_match_4P_off.png`) | O |
| 2.1 | Options: Round 1–5 | PASS | Rounds played until RESULTS: 1→1, 2→2, 3→3, 4→4, 5→5 (`data/options_effect.jsonl`, `shots/round2_timeup_results_sheet.png`, `round5_results.png`). Round ends were forced by time-up (2.1 uses the timer poke) | O + P |
| 2.2 | Options: Sound stereo / monaural | PASS | Desert, 1800 frames each, active SPU voices with left ≠ right volume: stereo 220 of 410 and 214 of 487 samples, monaural 0 of 499 and 0 of 533 (`data/misc_stereo.out`). Flat Land has no panned voices in either mode. Not listened to | O |
| 2.3 | Options: Camera A / B / C | PASS | Start-of-match camera block (pitch, yaw, distance): A (500, 0, 14000), B (682, 0, 18800), C (512, 0, 16800); screenshots `shots/camera_A_start.png`, `camera_B_start.png`, `camera_C_start.png` (taken on different stages) | O |
| 2.4 | Options: COM level 1–3 | PASS | AI level byte of every player at match start: 32 / 96 / 160, as the code formula 32 + 64·level says. Behaviour sample on Flat Land with an idle P1 at Strength 1: COM 1 hit him 3 times in 2909 frames and did not retire him; COM 3 hit him 5 times and retired him at frame 2136 (`data/handicap.jsonl`). The behaviour sample is one round each | O (level) + O weak (behaviour) |
| 2.5 | Options: Strength 1–3 | PASS | It is a damage handicap for P1. Single-hit damage taken by P1 versus CPU players in the same rounds: Strength 1: 25 / 33 / 40 / 46 (CPU 20–35); Strength 2: 20 / 25 / 27 (same as CPU); Strength 3: 13 / 16 / 18 / 19 (CPU 20–35). Matches the code factor (4 − value)/3 at 0x8002D088 | O + I |
| 2.6 | Options survive a save and a restart | PASS | Saved with Round 5 / monaural / Camera C / COM 3 / Strength 3; after a fresh boot with that card the same values were active before any input, and gone with the card in slot 2 only | O |
| 3.1 | Pause and resume (Start) | PASS | "PAUSED" shown (`shots/pause.png`); timer 3529 before and after 180 paused frames, all positions frozen, pause flag 1 → 0, timer 3451 after resuming | O |
| 3.2 | Camera switch (Select) | PASS | Three different views, the fourth press returns to the first kind of view (`shots/select_camera_cycle.png`). The first view follows the players, so its numbers change over time | O |
| 3.3 | Soft reset (hold Select, then Start) | PASS | From a match: title after 141 frames (`shots/soft_reset_title.png`); from PLAYER ENTRY: title after about 145 frames | O |
| 3.4 | Red heart (health) | PASS | Pickup kind 0 collected: health rises 4–5 per sample for several samples (Park P2 +30 in total, Flat Land P3) | O |
| 3.5 | White heart (luck bonus) | PASS | Pickup kind 5 collected: luck counter 0 → 1 → 2 … on every stage | O |
| 3.6 | Flashing ball (glove power) | PASS | PSY gauge jumps (+5188 Iceberg, +11252 Moai Land) while a kind-3 pickup is present | O |
| 3.7 | Red ball / blue ball (speed up / unstable) | PASS | Kinds 1 and 2 exist on every stage and set the status timer to 176–179 when taken. Which kind is red and which blue, and the actual speed change, were not measured | O (timer) / I (meaning) |
| 3.8 | Black ball (time bomb) | PASS | Pickup kind 4 is the only kind seen in the explosion state 6 (`data/misc_pickups.out`) | O |
| 3.9 | Wooden box contents | PASS | Box (type 5) carried and thrown, pickups (type 7) appear in the same rounds on every real stage. That a broken box is what spawned a given pickup was not isolated | O / I |
| 3.10 | Supplier robot | PASS | Dropper object (type 0) cycles states 1–2 and items appear in state 4 ("delivered") on all six real stages; visible as the white cone in `shots/stage_iceberg_sheet.png` | O |
| 3.11 | Missiles and bombs | PASS | Types 3 and 4 reach explosion state 6 on every stage; explosions visible in the stage sheets. Chain reactions were not isolated | O |
| 3.12 | Throwing another player | PASS | Human P1 grabbed the standing player 3 in Practice (victim state 8 → 9, P1's held pointer = player 3's object), threw him: state 10, 1465 above ground, landed 7160 units away (`shots/throw_player_carry.png`, `throw_player_fly.png`, `data/misc_throwp.out`). CPU players also grabbed and threw P1 in real matches | O |
| 3.13 | Iceberg: penguins, slippery floor | PASS | Penguin objects (type 35) present, knocked into state 5, visible in `shots/stage_iceberg_sheet.png`; stage flag word 0x10003 has the "slippery" bit | O |
| 3.14 | Desert: tornado, wind | PASS | Players 2 and 4 in state 23 (captured) at frames 2971–3090, lifted and spun with debris (`shots/desert_tornado_capture.png`); dust clouds in `stage_desert_sheet.png`. No solid funnel is visible in these 1x software screenshots; I do not know whether the original draws one | O |
| 3.15 | Robots: centre robot, laser | PASS | Green beam sweeping from the centre robot, hit players covered in yellow sparks (`shots/robots_laser_stun.png`); players in state 24 (hazard stun) one after another at frames 1301–1415; robot also visible throughout `shots/stage_robots_sheet.png` | O |
| 3.16 | Park: rock that turns into a dinosaur, lights fading | PASS | Rock in the centre, dinosaur running, dark panels (`shots/stage_park_sheet.png`); object type 38 cycles states 0→1→2/3→0 | O |
| 3.17 | Moai Land: heads walk and spit black balls | PASS | Heads at changing positions (`shots/stage_moai_sheet.png`); head object cycles states 0→1→2→3, its shots (type 33) explode | O |
| 3.18 | Flat Land and Practice (no hazards) | PASS | Only logs / trees / standard items; Practice has no timer, CPU players stand still, Start returns to the title | O |
| 3.19 | Time running out | PASS | One Flat Land round ran the full clock (7162 frames) and ended with players alive; "TIME UP!!" then TECHNICAL BONUS shown (`shots/round2_timeup_results_sheet.png`, that one forced by timer poke) | O + P |
| 3.20 | Draw | PASS | The game has no draw screen. With round scores forced equal (7 each) RESULTS shows "1st" for all four (`shots/tie_results.png`) | P |
| 3.21 | RESULTS, REMATCH, Quit | PASS | Quit → title. REMATCH → PLAYER ENTRY → GLOVE SET UP → STAGE SELECT → new match with scores 0 (`shots/rematch_after.png`, `rematch_second_match.png`) | O |
| 3.22 | PoyPoy Cup: lose, continue, game over | PASS | Junior Cup lost four times (forced): continue screen with CREDITS 3 → 2 → 1, REMATCH starts a new match each time; at CREDIT 0 only QUIT is offered, then the presenter scene, then the lobby (`shots/cup_continue_gameover_sheet.png`) | O + P |
| 4.1 | Exhibition with a loaded card (Select on PLAYER SET UP) | PASS | 1P card icon lights, OK loads and goes on to PLAYER ENTRY, GLOVE SET UP, STAGE SELECT and a match (`shots/mc_exhibition_with_loaded_card.png`). 2P with his own pad loads from slot 2 (`shots/mc_slot2_2P_load.png`) | O |
| 4.2 | Key-configuration layouts | NOT TESTED | No screen exposes them. Options has exactly five rows, and no button on any pre-match screen opened anything else. The two layouts in the save block exist (input-and-throw.md), but I found no way for a player to choose | O (absence) |
| 4.3 | Back / cancel path of every screen | PASS | Options: Triangle → MODE SELECT. PLAYER SET UP: EXIT (right of OK) → MODE SELECT. MODE SELECT, PLAYER ENTRY, GLOVE SET UP, STAGE SELECT and Cup CHARACTER SELECT ignore Triangle / Circle / Square; the only way back is the soft reset, which works. Whether the original has the same dead ends is inferred from the code testing only Cross and directions (`data/misc_back.out`) | O / I |
| 5.1 | No card present | **FAIL** (wording) | Load: "ERROR[1P] Failed to access the Memory card." Save: "Error! Insert a Memory Card again." No crash, no file written. The game has a separate "No Memory card" message that never appears (section 2, F2) | O + I |
| 5.2 | Unformatted card | **FAIL** (wording) | Same two messages as 5.1; the card is left untouched. The game's "Memory card not formatted." never appears | O + I |
| 5.3 | Full card | PASS | Load: "No game data found on the Memory card." Save: "Not enough blocks available." then "Please insert another Memory Card or delete some files." (`shots/mc_full_save.png`) | O |
| 5.4 | Corrupt save (one bit flipped at card offset 0x2110) | PASS | Load in Exhibition and in the Cup: "ERROR[1P] Failed to load data." (`shots/mc_corrupt_load.png`); saving over it works after the overwrite prompt | O |
| 5.5 | Overwrite prompt | PASS | "Another data saved already. Are you sure you wish to overwrite this data?" Yes / No; No returns to the save menu, Yes saves (`shots/mc_save_and_overwrite_prompt.png`) | O |
| 5.6 | Card in slot 2 | PASS | Save only in slot 2: 1P gets "No game data found", options are not restored at boot, the lobby terminal saves to slot 1; 2P's Select + OK loads from slot 2 without error | O |
| 5.7 | Save and load round trip | PASS | Money poked to 77, saved, restarted: CHARACTER SELECT shows 77,000 (`shots/mc_roundtrip_money77.png`); card file has the directory entry `BASLUS-00486PoyPoy`, checksum byte valid | O + P |
| 6.1 | Attract loop untouched from boot | PASS | 45.8 guest minutes (165,043 frames): title ↔ demos on several stages, 0 dispatch misses, 0 unknown dispatches, 0 interpreted instructions, 0 audio underruns, no error line in the log (`data/attract_monitor.jsonl`, `shots/attract_sheet.png`) | O |
| 6.2 | Long soak | PASS | 41.9 guest minutes of bot-driven Exhibition: 9 matches / 27 rounds over the six real stages, same four counters all 0, log clean (`data/soak.jsonl`, `soak_monitor.jsonl`). A third instance used for the tests above ran 265,268 frames (73.7 guest minutes) with the same zeros. Memory use: see O1 | O |
| 7.1 | FMV plays to the end | PASS | The game's movie frame counter ran 0 → 139 of 140 in 573 guest frames, MDEC decoded 300 macroblocks per frame, frames look right (`shots/boot_fmv_sheet.png`), then Konami logo, "WAIT A MOMENT", title | O |
| 7.2 | Music changes per scene, sound statistics non-zero | PASS | Menus: sequence 1 (SELECT.SEQ), 127 key-ons per 5 s. Lobby: sequence 2 (SHOP.SEQ). Stages: XA stream with a different channel per stage (Practice 0, Flat 1, Moai 2, Park 3, Robots 4, Desert 5, Iceberg 6), results jingle channel 7; `cd_in` audible 206k–219k of 220k samples per 5 s in every stage. Title: silent (O5). Not listened to (`data/boot_probe.json`) | O |
| 7.3 | Sound by ear, real window, physical pad, keyboard | NOT TESTED | Not possible without a person at the machine | — |

## 2. Failures and oddities

### F1 — No multitap: at most two human players (blocks 3- and 4-player games)

- **What happens.** The 3P and 4P rows of PLAYER SET UP cannot be switched to human.
- **Cause (read in the framework source).** `CMakeLists.txt` line 47 passes `MAX_PLAYERS 4`, so the
  runtime is compiled with `PSX_MAX_PLAYERS=4` (402 occurrences in `build-mp/build.ninja`). In
  `psxrecomp/runtime/src/sio.c` the multitap exists only under `#if PSX_MAX_PLAYERS >= 5`
  (`sio_multitap_active()` lines 220–226, `sio_set_multitap()` lines 1070–1082, which otherwise forces
  the flag to 0). `main.cpp` line 10663 does try to arm it because `players = 4` gives four offline
  seats, but the call is a no-op. Seats 3 and 4 are sampled and never reach the game.
- **Seen at run time.** Port 1 buffer `00 41 ff ff` (plain digital pad, never id 0x80), pad map
  `[0, 4, 5, 6]`, 3P stays CPU. The log still prints `Replay not recorded: a multitap is attached`
  (that test also fires on "more than 2 seats"), so replays are disabled for nothing.
- **Reproduce.** `scripts/run.sh 4374` (background), then
  `PSX_DBG_PORT=4374 scripts/mm.py set_input buttons=0xFFFF port=2`, drive to PLAYER SET UP, move to
  the 3P row, press Left; `scripts/mm.py r8 0x800DCEAC 4` shows `0041ffff`.
- **Game side is fine.** Rows 1.5 / 1.6: with a multitap-format buffer the game runs 3 and 4 humans
  correctly. See section 3 for the proposed change.

### F2 — "No card" and "unformatted card" both report a generic access error

- **What happens.** Both cases show "Failed to access the Memory card." (load) and "Error! Insert a
  Memory Card again." (save). The executable also contains "No Memory card" and "Memory card not
  formatted." (`strings disc/SLUS_004.86`), and `MemCard_CheckSlot` (0x80019A7C) returns different
  codes depending on which of the four card events fires after `_card_info`, so the game does tell
  these cases apart on a console.
- **Probable cause (not verified).** `psxrecomp/runtime/src/native_bios_card.c` knows only
  `CARD_SUCCESS`, `CARD_ERROR` (0x8000) and `CARD_NEW` (0x2000); an absent card gets `CARD_ERROR`
  (e.g. line 484), where the console BIOS delivers the timeout event.
- **Effect.** Wording only. Nothing is written, nothing crashes, and the game never offers to format
  a card, so an unformatted image stays unusable until the launcher's card manager formats it.
- **Reproduce.** `VARIANTS="blank none" scripts/mc_all.sh` (needs `build-mp/mc-base/card1.mcd`, made
  by `PSX_DBG_PORT=4375 scripts/mc.py probe base` on a fresh card directory). Screenshots
  `shots/mc_unformatted_load.png`, `mc_unformatted_save.png`, `mc_no_card_load.png`, `mc_no_card_save.png`.

### O1 — Resident memory keeps growing (bounded mapping, no plateau reached)

| Run | Frames | RSS at start → end |
|---|---|---|
| Attract, debug server on | 165,043 | 405 MB → 667 MB |
| Soak, debug server on | 150,811 | 426 MB → 671 MB |
| Attract, debug server off, 10 min wall | not counted | 287 MB at process start, 466 MB after 30 s → 609 MB |

- Growth slows but had not stopped: in the soak 607 MB at frame 50,514 and 671 MB at frame 150,565,
  about 0.64 kB per frame or 2.3 MB per guest minute.
- It is not the debug server (third row) and not the C heap (`[heap]` constant at 16.6 MB). It is in
  two anonymous mappings of 752 MB and 428 MB whose resident part rises (233 → 235 MB and
  303 → 305 MB in 75 s). Total virtual size stayed 1,338,300 kB.
- So this looks like large preallocated buffers being touched for the first time, not an unbounded
  leak; the ceiling would be about 1.3 GB. I did not run long enough to see it level off, and I did
  not identify the buffers. Only the headless software path was measured.
- Reproduce: `scripts/rss_nodebug.sh 600`, or `scripts/soak_all.sh 40` and read `rss_kb` in the
  monitor file.

### O2 — Analog pad mode would make a controller disappear (inferred, not testable here)

The game accepts only pad id 0x41 (digital) on a direct port and on multitap slots (handler table
0x80078E18; multitap decoder 0x800133EC checks `id >> 4 == 4`). `build-mp/settings.toml` holds
`p1_mode = "analog"` and `multitap_analog = true`. `game.toml` sets `default_mode = "digital"` and
the headless pad was digital, so play works, but a player who presses the Analog toggle (F3 or the
pad's extra button) would present id 0x73 and lose control until he toggles back. The debug
`pad_type` override is compiled out of this build (`PSX_NO_DEBUG_TOOLS`), so I could not show it.

### O3 — Test-tool behaviour that misled an earlier investigation

`set_input port=2` plugs a pad into port 2 only from the first call onwards, and it then stays
plugged for the life of the process; `connected=0` is ignored in this build. Until that first call
the game sees an empty port 2 and correctly refuses a second human. Send
`set_input buttons=0xFFFF port=2` before entering PLAYER SET UP.

### O4 — Continue screen never times out

On the Cup continue screen at CREDIT 1 nothing happened for about 53,000 frames (15 guest minutes)
without input; the scene timer stayed at 128. The notes call one of its steps a "countdown". I do
not know what the original does here.

### O5 — Title screen is silent

0 audible SPU samples and 0 CD samples in 5 s on the title. The sound tables contain no title track
(SELECT.SEQ, SHOP.SEQ and thirteen `SD_XA_*` streams), so this is probably by design (inferred).

### O6 — No cancel on most pre-match screens

See row 4.3. Probably original behaviour; listed so that nobody is surprised.

### O7 — My own mistake: a stray file in the repo root

A screenshot call with a relative path wrote `r2_final.png` into the repo root (relative paths are
resolved by the game process, whose working directory is the repo). I deleted it. `git status` also
shows changes in `tools/`, `notes/gameplay/scripts/`, `bot/` and `completion/`; those are not mine.

## 3. Multiplayer configuration finding

**How the port presents pads today (observed + read):** two direct controller ports, nothing else.
`players = 4` in `game.toml` gives the launcher four seats and makes the runtime try to attach a
multitap, but this build has the multitap compiled out (F1).

**What a player gets today:**

- One controller: P1. Works.
- Two controllers, no multitap: P1 on port 1, P2 on port 2. Works (row 1.2).
- Three or four controllers: seats 3 and 4 do nothing.

**What the game wants (read at 0x80049774, exercised with the simulated tap):**

- Multitap in port 1: players 1–4 = tap pads A–D (pad map 0, 1, 2, 3). This is the manual's setup.
  I read this mapping but did not exercise it, because port 1 carried the real injected pad.
- Multitap in port 2: P1 on port 1, players 2–4 = tap pads A–C (pad map 0, 4, 5, 6). This is the
  layout rows 1.5 / 1.6 exercised.
- Cards: each human loads from his own slot (1P slot 1, 2P slot 2 observed).

**Proposed change (not applied, not built, not tested):** the framework's convention for one
multitap is a pad ceiling of 5 (tap pads = seats 1–4, lone pad on the other port = seat 5).

`CMakeLists.txt`, in `psxrecomp_add_game_runtime(...)`:

```cmake
    MAX_PLAYERS 5
```

`game.toml`, keep `players = 4` (four seats in the launcher, and 4 ≥ 3 arms the tap) and replace the
`[controller]` block with:

```toml
[controller]
default_mode = "digital"
p2_mode = "digital"
lock_mode = true          # the game only decodes digital pads (id 0x41), see O2
multitap = true           # default for 3+ seats; players can still turn it off in the launcher
multitap_port = 1         # manual: controllers in 1-A .. 1-D
multitap_analog = false   # tap seats must stay digital for this game
```

Is the framework default right for this game? Port 1 is right (it is also the default), and
"multitap on" is right for a 4-player party game. The default that is wrong is `multitap_analog`
left at `true` in the generated `settings.toml`, and the pad ceiling of 4.

After the rebuild, check:

1. Port 1 buffer `0x800DCEAC` byte 1 is `0x80` and the pad map `0x800DCCD4` reads `00 01 02 03`.
2. The 3P and 4P rows switch to human.
3. With the launcher's Multitap switch off, two controllers still give P1 / P2 on the two ports.
4. With it on and only two controllers, 2P (tap pad B) still works. I expect so; not exercised.

The debug server can inject only seats 1 and 2, so seats 3 and 4 need real pads or another
injection path; `scripts/faketap.py` is the game-side reference.

## 5. Not covered, and limits of what was covered

- Red ball versus blue ball: only "a status timer starts" was measured.
- Wooden box → pickup link and missile chain reactions were seen only as co-occurrence.
- COM level behaviour rests on one round per setting; the level byte itself is solid.
- Camera A/B/C start screenshots are from different stages (the numbers are comparable).
- Hazards were captured during bot play, each on one or two matches.
- The P1 bot was kept alive by rewriting its health in the census, gallery, stereo and hazard runs.
- Key layouts (4.2), glove effects and Cup progression were out of scope or not reachable.
- Rows marked P depend on a RAM poke: timer (2.1, 3.19, 3.22), scores (3.20), money (5.7), the
  simulated multitap (1.5, 1.6).
