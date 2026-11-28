# Slice 1 report — game functions 0x80011A0C..0x80028FFF

> **Research notes.** Written while the port was being brought up and tested; kept
> because later bot / NPC work and a readable-source effort will need them. Function names are
> the names in `symbols.toml` and are informed guesses unless a line says *observed* or
> *confirmed*. One-off scripts and screenshots these notes mention were not kept in the public
> tree. The organised summary is [GAME_INTERNALS.md](../GAME_INTERNALS.md).

Static analysis only. Nothing was built, recompiled or run; nothing outside `notes/symbols-game/slice1/` was
written; nothing was committed. Every name is `status = "guessed"`.

## 1. Counts

| | count |
|---|---|
| Analyzer function starts in the slice | 283 |
| Already named in `symbols.toml` (left untouched) | 40 |
| **Proposed here** (`proposed_symbols.toml`) | **243** (100 % of the unnamed ones) |
| — of which `_Unused` (no direct caller, no pointer in the image, no address-taken edge) | 28 |
| — of which switch-case fragments the analyzer split off as functions (`Text8_MapChar_case*`, `_tail`) | 7 |
| — generic address-suffixed names (`Fx_Draw*_8001xxxx`) | 5 |

The slice effectively ends at 0x800279C8: `Sound_FrameUpdate` (already named) spans 0x800279C8..0x80029400, so
no unnamed function starts between 0x800279C8 and 0x80028FFF.

`scripts/build.py` checks: every pc is an `analysis.json` function start inside the slice and absent from
`symbols.toml`; names are unique C identifiers and do not collide with any of the 730 existing names; the whole
worklist is covered; the TOML parses back (243 entries, all `emit = false`, `status = "guessed"`).

### How deeply each function was read

The three groups below are my own rough split (not counted by a script); the first is roughly 70 functions.

- **Read instruction by instruction** (mostly the small/shared ones): scene helpers, thread
  pool, entity pool, CD request ring and loader thread, memory-card helpers, config load/defaults, texture
  upload helpers, `Lz_Decompress` (first third), `Math_StepToward`, arena tests, `Sound_Request` dispatch,
  `Sound_SetOutputMode`, the movie callbacks, `Load_CharacterTexture`, `LoadThread_PlayerTextures`, screen adjust.
- **Read from the first 30–120 instructions plus an evidence summary** (calls with constant arguments, absolute
  loads/stores, strings, tables): the match intro/end steps, dispatchers, `Ent_UpdateAndDrawAll`, HUD timer,
  font drawers, `Movie_GetNextFrame`, sound back-ends.
- **Named from the evidence summary only** (`scripts/fsum.py sum`: ordered SDK/game calls, constants, data
  addresses, callers, table membership): the large scene step functions (scenes 10, 12, 13, 14, 2, 0), the
  `Fx_Draw*` effects, `Sound_LoadBank_Slot*`, `MatchEnd_Tally*`. Their notes list what the summary shows;
  control flow inside them was not followed.

## 2. Subsystem overview

| range | subsystem | main functions |
|---|---|---|
| 0x80011CA8–0x800126C8 | frame plumbing | `Gfx_SwapBuffers`, `Thread_RunList`, `Thread_ReapFinished`, `Thread_RCnt3WatchdogCb`, `Scene_Set` |
| 0x80012ACC–0x800131F4 | init | `Game_ClearState`, `Thread_InitPool`, `Ent_InitPools`, `Camera_InitDefault`, `Light_InitDefault`, `Gfx_SetVideoMode`, `Config_LoadOrInitDefaults`, `Config_LoadFromCard` |
| 0x8001391C–0x80014B30 | pools and VRAM uploads | `Ent_Alloc` / `Ent_Free`, `Gfx_LoadImageThrottled`, `Lz_Decompress`, `Gfx_LoadTim`, `Gfx_LoadCompressedTim`, `TexAnim_*` (handlers of `Task_RunSlots`) |
| 0x80014BA8–0x80016154 | entity drawing, camera, lights | `Ent_UpdateAndDrawAll`, `Ent_DrawSprite2D`, `Ent_DrawBillboard`, `Ent_DrawModel`, `Gfx_SetObjectMatrices`, `Camera_UpdateView`, `Light_UpdateFlatLights` |
| 0x800161B0–0x80018358 | effect / HUD primitives | `Fx_Draw*`, `Hud_DrawTimer*`, `Player_DrawGroundSprite`, `Continue_DrawBackdrop` |
| 0x80018358–0x80018B40 | CD loader thread and coroutine API | `Cd_LoaderThread`, `Cd_QueueRequest`, `Cd_SeekFile`, `Cd_ReadFile`, `Thread_Spawn`, `Thread_Exit`, `Thread_Kill` |
| 0x80018B40–0x80019420 | kanji-ROM text | `Font_RenderString` (to VRAM cache), `Text_DrawCachedLine`, `Text_DrawTicker`, `Text_CountChars` |
| 0x800195A4–0x80019E68 | memory card | `MemCard_CheckSlot`, `MemCard_ReadDirectory`, `MemCard_FindFile`, `MemCard_ReadFile` / `WriteFile` / `CreateFile` / `Format`, `Mem_ByteSum` |
| 0x8001A10C–0x8001B5A4 | match phase 0 (intro) | `MatchIntro_Step0..7` (table 0x80078EA8), `LoadThread_Stage`, `MatchIntro_DrawRoundCard`, `Match_ClampPlayersToArena`, `Stage_IsOutsideArena` |
| 0x8001B6B0–0x8001DCD4 | match phase 2 (end / results) | `MatchEnd_Step0..7` (table 0x80078EC8), `MatchEnd_ComputeRanks`, `MatchEnd_OrbitCamera`, `Score_AddRoundToTotal` |
| 0x8001DCD4–0x8001EA6C | scene 10 | `Scene10_Continue_Run`, `Continue_Step0..4` |
| 0x8001EA6C–0x8001F124 | scene 1 | `Match_QuitToTitle`, `Scene01_Title_Run`, `Title_Step0..3`, `LoadThread_Title` |
| 0x8001F124–0x8001F56C | scene 6 | `Scene06_Demo_Run` (runs `Match_RunPhase` itself) |
| 0x8001F56C–0x80020BC8 | scene 12 | `Scene12_Run`, `Scene12_Step0..3`, `Cup_StepFinish`, `Scene12_Draw` |
| 0x80020BC8–0x80021358 | scene 13 | `Scene13_Run`, `Scene13_Step0..2`, `Scene13_FadeLights` |
| 0x80021358–0x80021E64 | scene 14 | `Scene14_Ending_Run`, `Scene14_Step0..6` |
| 0x80021E64–0x800228FC | scene 2 | `Scene02_CardCheck_Run`, `CardCheck_*` |
| 0x800228FC–0x80022FE0 | scene 0 and 15 | `Scene00_Boot_Run`, `Boot_DrawWaitScreen`, `Screen_AdjustOffset`, `Scene15_Run` |
| 0x80022FE0–0x80023AD4 | FMV | `Movie_Play`, `Movie_GetNextFrame`, `Movie_DecDctOutCb`, `Movie_StreamEndCb` |
| 0x80023AD4–0x80024324 | loader threads | `LoadThread_Boot`, `LoadThread_PlayerTextures`, `Load_CharacterTexture`, `LoadThread_Voices`, `Load_RequestVoiceBank` |
| 0x80024324–0x80024CBC | 8x8 text, debug leftovers | `Text8_DrawStringOT`, `Text8_MapChar`, `Debug_AdjustDispEnv_Unused` |
| 0x80024E38–0x800279C8 | sound back-ends | `Sound_Command`, `Sound_PlayMusic`, `Sound_PlaySfx`, `Sound_LoadBank` (+7 slot helpers), `Sound_SetOutputMode` |

Structural findings that matter for readable source (details and evidence in `DATA.md`):

1. **The game is built on a small coroutine system over BIOS threads.** `Thread_Spawn(entry, priority, args)`
   opens a BIOS thread on a 0x424-byte pool node; `main` runs every node once per frame (`Thread_RunList`);
   threads yield with `ChangeTh(0xFF000000)` and finish with `Thread_Exit`. All disc loading is done this way:
   a permanent `Cd_LoaderThread` serves an 8-entry request ring, and each scene spawns a `LoadThread_*` that
   queues file records `{dest, size, LBA}` and decompresses/uploads them. Scenes poll
   `g->0x370[W->0x3A] == 0x11` to learn that their loader finished.
2. **`W->0x3C` (0x800DB0CC) is the match phase (0 intro, 1 play, 2 end)**, not an "input accepted" flag, and
   `W->0x40` is the step inside the phase. `g->0x388` / `g->0x390` are the scene step / sub-step for all other
   scenes; `Scene_Set(id)` resets them.
3. **`g->0x420` (0x800CE6CC) is the primitive-buffer cursor**; `0x8010E9CC[buf*0x14]` and
   `0x8010E9F4[buf*0x14]` are the two order tables. A HUD mod (charge indicator) can draw exactly like
   `Text8_DrawStringOT` or `Hud_DrawDividedQuad` do: take the cursor, `SetPolyFT4`/`SetTile`, `AddPrim`, store
   the cursor back.
4. **The ROM source of key "layout B"** (open item in `input-and-throw.md`) is the second half of the
   table at 0x80078124 (bytes 0x80078132..0x8007813F), copied into the config block 0x800DAFE4 by
   `Config_LoadOrInitDefaults` when no save file is found; a save file overrides it.
5. `Sound_Request` id ranges map to four back-ends with name tables in the image (bank names, `*.SEQ`,
   `SD_XA_*`, `sd_*` effect names) — useful for naming sound ids later.

## 3. Least-certain names (treat as placeholders)

| pc | name | why uncertain |
|---|---|---|
| 0x8001F56C… | `Scene12_*` | the screen was not identified (one character model, 13 quads, digit panel; entered with `Scene_Set(0xC)` from the continue screen). Kept numeric on purpose |
| 0x80020BC8… | `Scene13_*` | two characters face each other in the arena with a light fade; could be the King challenge or an award scene |
| 0x80022EA8 | `Scene15_Run` | shows a still picture loaded to 0x80130000; which picture is unknown |
| 0x80021E64… | `Scene02_CardCheck_Run`, `CardCheck_*` | strings prove memory-card access and key/pad setup; it may in fact be the Options screen (`notes/gameplay` lists Round/Sound/Camera/COM Lv/Strength there, which I did not match to the code) |
| 0x8001EAE0… | `Scene01_Title_Run`, `Title_*` | "title" inferred from `Match_QuitToTitle` → `Scene_Set(1)` and the gameplay note that Start in practice returns to the title; `Title_DrawLogo`'s "PRESS START" is a guess |
| 0x8001DCD4… | `Scene10_Continue_Run`, `Continue_*` | inferred from the "CREDITS n" string and a REMATCH/QUIT menu with countdown |
| 0x8001F124 | `Scene06_Demo_Run` | "attract demo" inferred (runs a match with defaults and returns to scene 1) |
| 0x8001A9F4 | `MatchIntro_Step3_Countdown` | what the two banners at 0x80079708 / 0x80079738 show was not checked |
| 0x8001AC70, 0x8001AD60 | `MatchIntro_Step4_LoadVoiceP0`, `Step5_LoadVoices` | which players each step serves was not followed |
| 0x8001B6B0–0x8001CC50 | `MatchEnd_Step0..7` suffixes | step order is certain (table), the descriptive suffixes come from call lists |
| 0x8001D344, 0x8001D740 | `MatchEnd_TallyRow`, `MatchEnd_TallyBonus` | named from context only |
| 0x80017984 | `Player_DrawGroundSprite` | a projected semi-transparent quad per player; shadow vs. marker not determined |
| 0x80017170, 0x800173B0, 0x80017580 | `Hud_DrawTimerPart0..2` | they read the countdown `W->0x48` and draw digit quads; which part is minutes/seconds, and whether the /90 unit is a "second", is not established |
| 0x80017718, 0x8001783C | `Hud_SetDigitTexture*` | argument meaning not worked out |
| 0x800161B0, 0x80016794, 0x80016B6C, 0x80017B34, 0x80017DBC | `Fx_Draw*_ADDR` | primitive type and callers known, the in-game effect is not |
| 0x80015578, 0x80015634 | `Spr_SetUV_Flip2/3` | flip direction not read |
| 0x800156AC | `Ent_UpdateModelPose` | only the first block read |
| 0x80014734, 0x80014938 | `TexAnim_Type2/3_ClutFade` | "fade" from the 0x20-step counter and 5-bit channel masks; direction (in/out) not read |
| 0x80024610, 0x80024814 | `Text8_DrawString`, `Text8_DrawStringAlt` | argument order unknown; the two bodies were not diffed |
| 0x800257A0 | `Sound_Cmd_RestartCdAndSeqVolume` | which command id uses it is unknown |
| 0x80027184–0x8002782C | `Sound_LoadBank_SlotA..G` | letters are arbitrary; each pairs a VAB slot with a load address |
| 0x80023D44, 0x80023FC0, 0x8002420C, 0x80024274 | `LoadThread_*` | bodies read at summary level; their spawners are in other slices (0x8004B248, 0x8004DF78, 0x80037714, 0x8004FBD0) |
| 0x80013DC4, 0x80013E74, 0x80013F38 | `Data_*_Unused` | unreferenced data-fixup helpers; the data format they belong to is unknown |

"`_Unused`" means: no `direct` edge, no `address_taken` edge and no pointer word in the image
(`scripts/refs.py`). A computed jump or a caller in undiscovered code would not be seen.

Corrections to earlier notes that follow from this slice (not applied anywhere, for the merger to decide):
the `W+0x3C` "1 while the match accepts input" wording in `sdk-symbols.md` §5.1 (see finding 2), and
`W+0xD4` is an array of 0x34 objects (`Obj_ReleaseAll` and `Obj_InitIndices` loop over 0x34 entries).

## 4. Not done

- Bodies of the large functions were not traced end to end (see §1); in particular `Scene12_Draw` (3184 bytes),
  `Sound_Command` (2112), `Sound_PlaySfx` (1956), `Sound_LoadBank` (3760), `MatchEnd_Step5_ResultsTally` (1868),
  `Movie_Play` (1408), `CardCheck_Step1_Menu` / `CardCheck_Draw`.
- Sound command ids (< 0x100) were not enumerated; only the range split and tables are documented.
- Callee functions outside the slice (0x80045508, 0x80045618, 0x80045A94, 0x80048F68, 0x8002F88C, 0x8002F4CC,
  0x80037E18, 0x80034AFC, 0x80043EB8, 0x80056120 …) are referred to by address; I named none of them and did not
  look at the sibling slices' proposals, so cross-slice names in my notes may need a pass once all three merge.
- The config bytes +0x70, +0x75, +0x77, +0x78..0x7B and the Cup record words were located but not decoded.
- No runtime confirmation of anything; the scene identities in particular would be settled quickly by a RAM
  read of `g->0x380` (0x800CE62C) on each screen.
- `tools/sync_symbols.py` was not run on the proposal.

## 5. Files (all under `notes/symbols-game/slice1/`)

- `proposed_symbols.toml` — 243 `[[func]]` entries.
- `DATA.md` — globals, struct offsets, tables, file records, with the functions that are the evidence.
- `REPORT.md` — this file.
- `scripts/s1lib.py` (loader for image / analysis / symbols), `scripts/fsum.py` (`sum`: per-function evidence
  summary; `dis` / `c`: annotated and compact disassembly with constant propagation), `scripts/refs.py`
  (who references an address), `scripts/build.py` (tables → TOML with validation).
  Run from `scripts/`; capstone is picked up from `<workspace>/tools/pytools` by `s1lib.py`.
- `work/names_p1..p4.txt` — the hand-written `addr|name|note` tables (p4 overrides earlier parts),
  `work/names.json` (generated), `work/summary.txt` (output of `fsum.py sum`, regenerable).
