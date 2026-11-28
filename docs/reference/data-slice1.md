# Slice 1 (0x80011A0C..0x80028FFF) — data identified while naming functions

> **Research notes.** Written while the port was being brought up and tested; kept
> because later bot / NPC work and a readable-source effort will need them. Function names are
> the names in `symbols.toml` and are informed guesses unless a line says *observed* or
> *confirmed*. One-off scripts and screenshots these notes mention were not kept in the public
> tree. The organised summary is [GAME_INTERNALS.md](../GAME_INTERNALS.md).

Everything here is **read from the disassembly of `disc/SLUS_004.86`** (static analysis only, nothing was run).
"Seen in" lists the functions (names from `proposed_symbols.toml` of this slice or from `symbols.toml`) whose
code is the evidence. Field meanings marked *(inferred)* are interpretations; offsets and widths are what the
instructions use. Items already documented in `sdk-symbols.md` / `input-and-throw.md` are only
repeated where this slice adds or corrects something.

`$gp` = **0x8009DCC8** (`lui gp,0x800A; addiu gp,-0x2338` at 0x800583AC in the startup object; the EXE header gp
field is 0). gp-relative accesses below are given as absolute addresses.

## 1. System struct `g` = 0x800CE2AC (size 0x4D8, cleared by Game_ClearState)

| offset | abs | type | meaning | seen in |
|---|---|---|---|---|
| +0x004 | 0x800CE2B0 | s16 | general frame/step counter reset at scene changes *(inferred)* | MatchIntro_Step0_Begin, Match_QuitToTitle, Scene13_Step0 |
| +0x006 | 0x800CE2B2 | u8 | screen fade / brightness (0..0x80) | Scene12_*, Scene14_*, Title_DrawLogo, Fx_DrawFlatQuad_80017DBC |
| +0x008, +0x064 | 0x800CE2B4, 0x800CE310 | DRAWENV[2] (0x5C each) | draw environments of the two buffers | Gfx_SetVideoMode, Gfx_SwapBuffers |
| +0x0C0, +0x0D4 | 0x800CE36C, 0x800CE380 | DISPENV[2] (0x14 each) | display environments; `screen.x` at +0xC8/+0xDC, `screen.y` at +0xCA/+0xDE | Gfx_SetVideoMode, Screen_AdjustOffset |
| +0x0E8/EA/EC | | s16 x3 | ambient colour (0x666 default) | Light_InitDefault |
| +0x0F4, +0x144, +0x194 | | GsCOORDINATE2 x3 | coordinate systems (0x50 each) | Gfx_InitCoordinates |
| +0x1E4, +0x1EC | | SVECTOR, VECTOR | rotation / translation used to build +0x198 | Gfx_InitCoordinates |
| +0x1FC | 0x800CE4A8 | camera block | +0x00 eye xyz (written), +0x0C target xyz (g+0x208/20C/210), then g+0x21C pitch, g+0x220 yaw, g+0x224 distance (default 0x2AF8), g+0x228 extra (shake/timer, *(inferred)*) | Camera_InitDefault, Camera_UpdateView, MatchEnd_OrbitCamera |
| +0x22C | 0x800CE4D8 | light records, 0x18 bytes each (3 used) | +4 / +0x10 / +0x14 words (angles and intensity, *(inferred)*), +0xC r,g,b bytes (g+0x238.., g+0x250.., g+0x268..) | Light_InitDefault, Light_UpdateFlatLights, Scene12_Draw, Scene13_FadeLights |
| +0x284 + i*0x14 | 0x800CE530.. | pad records (known) | +0 held, +0xC pressed; g+0x290 = pad 0 pressed is the usual menu test | many |
| +0x334 | 0x800CE5E0 | s16 | "threads running" flag: set by Thread_RunList, cleared by the RCnt3 watchdog | Thread_RunList, Thread_RCnt3WatchdogCb |
| +0x336 | 0x800CE5E2 | s16 | watchdog tick counter | Thread_RCnt3WatchdogCb |
| +0x338, +0x33C | | u32 | event handles of OpenEvent(RCntCNT3) / OpenEvent(RCntCNT1) | Game_InitSystem, Game_ClearState |
| +0x340..+0x34C | 0x800CE5EC.. | u32 x4 | SwCARD event handles | MemCard_CheckSlot, MemCard_*Sw* |
| +0x350..+0x35C | 0x800CE5FC.. | u32 x4 | HwCARD event handles | MemCard_CheckSlot, MemCard_Format |
| +0x360 | 0x800CE60C | ptr | active thread list head (sorted by priority) | Thread_InsertSorted, Thread_FreeNode |
| +0x368 | 0x800CE614 | ptr | thread node currently running | Thread_RunList, Thread_Exit, LoadThread_* |
| +0x36C | 0x800CE618 | ptr | free thread node list | Thread_InitPool, Thread_AllocNode |
| +0x370 + idx*2 | 0x800CE61C.. | s16[4] | thread state by node index: 1 running, 0x10 finished (set by Thread_Exit), 0x11 closed (Thread_ReapFinished / Thread_Kill). Scenes poll `g->0x370[W->0x3A] == 0x11` to know a load finished | Thread_*, MatchIntro_Step1_WaitLoad |
| +0x378 | 0x800CE624 | u32 | frame counter (bit tests for blinking, player update order) | Match_Phase1_Play, many |
| +0x37C | 0x800CE628 | s32 | scene-local countdown timer | MatchIntro_Step7_KingSpeech, Continue_Step1_Menu / Step2 |
| +0x380 | 0x800CE62C | s32 | scene id (known) | Scene_Set |
| +0x384 | 0x800CE630 | s32 | scene-finished flag (known) | |
| +0x388 | 0x800CE634 | s32 | **scene step** (index of the jump tables 0x80010010 / 0x80010024 / 0x800100BC) | Scene_Set, all Scene*_Run |
| +0x38C, +0x394 | | s32 | further per-scene counters, zeroed by Scene_Set | Scene_Set |
| +0x390 | 0x800CE63C | s32 | scene sub-step | Title_Step0_Load, Continue_Step* |
| +0x398 | 0x800CE644 | s32 | active buffer index (0/1), flipped in Gfx_SwapBuffers | |
| +0x3B0 | 0x800CE65C | s16 | pause flag (known) | Ent_UpdateAndDrawAll |
| +0x3B8 | | ptr | entity list heads base = 0x800EAD00 | Ent_InitPools, Ent_UpdateAndDrawAll |
| +0x3BC | | ptr | order-table array used by the entity drawer | Ent_UpdateAndDrawAll |
| +0x3C0 | 0x800CE66C | u16 | LoadImage throttle counter (mod 32) | Gfx_LoadImageThrottled |
| +0x3C2 | 0x800CE66E | s16 | flag cleared by the DrawSync callback | Gfx_DrawSyncCb_ClearBusy |
| +0x3C4 / +0x3C6 | 0x800CE670 / 72 | s16 | CD request ring write / read index | Cd_QueueRequest, Cd_LoaderThread |
| +0x3C8 + i*8 | 0x800CE674.. | {ptr file, s16 mode, s16 done}[8] | CD request ring. mode 1 seek, 2 read, 3 seek+read | Cd_QueueRequest, Cd_LoaderThread |
| +0x408 | | DISPENV | copy made by the unused debug entry | Debug_CheckEnterScene16_Unused, Debug_AdjustDispEnv_Unused |
| +0x41C / +0x41E | 0x800CE6C8 / CA | s16 | saved scene id / flag for scene 16 | Scene_16_Handler |
| +0x420 | 0x800CE6CC | ptr | **primitive buffer cursor** (every drawing function loads it, emits prims, stores it back) | all Fx_/Hud_/Text_ drawers |
| +0x42C | | s32 | when non-zero the CD thread does not set the request done flag | Cd_LoaderThread |
| +0x450 | 0x800CE6FC | u8[0x80] | kanji glyph work buffer | Font_RenderKanjiGlyph |
| +0x4D0 | 0x800CE77C | s32 | **sound request posted by loader threads** (main thread executes it; -1 when idle *(inferred)*) | LoadThread_*, Load_RequestVoiceBank |
| +0x4D4 | 0x800CE780 | u8 | busy byte the threads wait on after posting | same |

## 2. Thread (coroutine) pool — 0x8010D570, 4 nodes x 0x424 bytes

Node: `+0x00 next`, `+0x04 prev`, `+0x08 BIOS thread handle (OpenTh)`, `+0x0C s16 node index`,
`+0x0E s16 priority`, `+0x14 4 argument words` (copied by Thread_Spawn; LoadThread_PlayerTextures uses +0x18 as
its done mask), stack grows down from `+0x420`.
Scheduler: `main` calls Thread_RunList(g, g->0x360) every frame, which `ChangeTh`'s into each node in turn; a
thread gives the CPU back with `ChangeTh(0xFF000000)` (main thread) and ends through Thread_Exit. The RCnt3 event
handler Thread_RCnt3WatchdogCb forces the main thread back after 2 ticks. 0x8009DCEC holds the pointer to the
kernel table used to reach the TCBs (Thread_InitTcbStatus writes SR = 0x404 into TCB 1..3).
Threads seen: Cd_LoaderThread (priority 5, permanent) and the LoadThread_* loaders (priority 0, index in `W->0x3A`).

## 3. Entity pool (2D sprites / billboards / small models)

- Free pool **0x8010ED2C**: 192 nodes x 0xCC bytes (0x9900). Node 0 is the free-list sentinel, first free at 0x8010ED30.
- List heads **0x800EAD00**: 5 heads x 0xCC (flag 0x8000 in +0x4A); `Ent_Alloc(listIdx)` links into one of them.
  0x800EB030 = tail pointer fixed up by Ent_Free.
- Node fields used in this slice: `+0 prev`, `+4 next`, `+0x32 s16 current frame`, `+0x38 ptr frame script`
  (pairs `{s16 frame, s16 duration}`, negative frame = loop), `+0x3C s16 script cursor`, `+0x3E s16 timer (+2 per
  frame)`, `+0x40 s16 loop count`, `+0x4A u16 flags` (0x8000 list head, 0x4000 3D model, 0x2000 cleared by
  Ent_UpdateModelPose, 0x1000 world-space billboard), `+0x4C ptr model info (byte +0x62 = part count)`,
  `+0x58 s32`. Ent_Free zeroes +8..+0x78.
- UV writer table **0x80078FC8** (4 entries, flip modes): Spr_SetUV_Normal, Spr_SetUV_FlipV, Spr_SetUV_Flip2, Spr_SetUV_Flip3.

## 4. Graphics globals

| address | what | seen in |
|---|---|---|
| 0x8010E9C8, 0x8010E9F0 (+ buf*0x14) | two GsOT headers per buffer; the functions index `0x8010E9CC[buf*0x14]` / `0x8010E9F4[buf*0x14]` (OT `org` pointers) for AddPrim and `0x8010E9D8` / `0x8010EA00` (`tag`) for DrawOTag | Gfx_SwapBuffers, all drawers |
| 0x8010EA18 | world-screen MATRIX passed to SetRotMatrix / SetTransMatrix before every 3D effect | Fx_*, Ent_DrawBillboard, Gfx_SetObjectMatrices |
| 0x80078F38 | 32 function pointers: 31 x Gfx_ThrottleNop + Gfx_DrawSyncWait; called with counter g->0x3C0 before each LoadImage/ClearImage | Gfx_LoadImageThrottled, Gfx_LoadTim |
| 0x800EB348 | ring of 32 RECTs (8 bytes), index s16 0x8009DCF0 | Gfx_LoadTim, TexAnim_* |
| 0x80119E94 | CLUT work buffer, 0x800 bytes per entry, ring index s16 0x8009DCF2 | TexAnim_Type2_ClutFade, TexAnim_Type3_ClutFade |
| 0x801E0000 | decompression output buffer; 0x801E7C00 = 1024-byte LZ window | Lz_Decompress, Gfx_LoadCompressedTim |
| 0x800DCD94.. | LIBGS TMD handler table filled with GsTMDfast* pointers | Gfx_InitTmdHandlerTable |
| 0x1F800000 | scratchpad: DivideFT4 work area {ndiv 3, 0x200, 0xF0}; matrix scratch | Hud_DrawDividedQuad, Gfx_SetObjectMatrices |

**Texture-animation slots** 0x800EB2E8: 8 slots x 12 bytes `{ptr def, s16 delay counter, s16 step, s16 frame index}`.
`def` = `{ptr frame list, s16 type (index into table 0x80078FB8), s16 delay, s16 loop, s16 count}`; frame records
are 12 bytes `{ptr data, RECT}`. Types: 0/1 TexAnim_Type0_FrameSequence, 2 TexAnim_Type2_ClutFade,
3 TexAnim_Type3_ClutFade. Defs in the image: 0x80078170, 0x8007817C, 0x8007823C, 0x8007826C.

**Text**: VRAM text cache at (0x380, 0x100) written by Font_RenderString (BIOS kanji ROM via Krom2RawAdd, 16 px
cells; RECT at 0x8009DCC8, glyph CLUT data 0x80083FAC); 0x80077BF8 = six 2-byte SJIS symbols treated as one
character (circle, cross, triangle, square and two more); 0x8009DCD0 (gp+8) = ticker scroll position;
0x8010D544 = strip count used by Text_DrawTicker. 8x8 font: tpage (0x3C0, 0x100), CLUT x 0x1F0; jump table
0x80010144 (0x21 entries, chars 0x20..0x40) maps ' ' -> 0x40, '!' -> 0x3E, ',' -> 0x3B, '-' -> 0x3D, '.' -> 0x3A,
'@' -> 0x3C, everything else `toupper(ch) - 0x30`.

## 5. CD files

File record = 12 bytes `{u32 dest address, u32 byte size, u32 LBA}` (Cd_SeekFile reads +8, Cd_ReadFile reads
+0 / +4). Records referenced in this slice:

| address | dest | used by |
|---|---|---|
| 0x80077D70 | 0x80148000 | LoadThread_Boot |
| 0x80077D7C + char*0x30 + slot*0xC | 0x801B0000 | Load_CharacterTexture (char < 14, 4 records per character) |
| 0x80077F74 + char*0xC | 0x801B0000 | Load_CharacterTexture (char >= 14) |
| 0x8007804C + stage*0xC | 0x80170000 | LoadThread_Stage (stage id = `W->0x50`) |
| 0x800780AC | 0x801B0000 | Scene00_Boot_Run |
| 0x800780B8 | 0x80148000 | LoadThread_Boot (also the movie state address) |
| 0x800780C4 | 0x80170000 | LoadThread_PlayerTexturesWithFile |
| 0x800780E8 | 0x801B0000 | LoadThread_Stage |
| 0x800780F4 | 0x801B0000 | LoadThread_Title |
| 0x80078100 | 0x801B0000 | LoadThread_Scene12 |
| 0x8007810C | 0x801B0000 | LoadThread_Scene14 |
| 0x80078118 | 0x80130000 (0x50014 bytes) | Scene15_Run |

Other load-time tables: 0x80078B7C[char] (u32, offset of the model data after the TIM, 0 = no TIM);
character model buffers 0x80130000 + slot*0x6000 (0x1800 words each).

## 6. Config / save block — 0x800DAFE4, 0x94 bytes (0x25 words)

Loaded from the memory-card file `bu00:BASLUS-00486PoyPoy` (string at 0x80077C08, digits patched for port/slot):
0x200-byte file image at **0x800DE87C**, payload at +0x100 (0x800DE97C), 8-bit sum of the first 0x1FF bytes in
byte 0x1FF (0x800DEA7B). DIRENTRY scratch array: 0x800DE498 (0x28 bytes each).

| offset | abs | type | meaning | seen in |
|---|---|---|---|---|
| +0x00..+0x37 | 0x800DAFE4 | u16[7][4] | key layout A: rows pickup, throw, duck, jump, slam, special, suplex (row meanings from input-and-throw.md) x 4 players | Config_LoadOrInitDefaults |
| +0x38..+0x6F | 0x800DB01C | u16[7][4] | key layout B | same |
| +0x70 | 0x800DB054 | s16 | default 1 | same, MatchEnd_Step5 |
| +0x72 | 0x800DB056 | u8 | default 1; bit 0x80 selects Sound_Request(4) instead of (5) at boot (sound output option, *(inferred)*) | Config_LoadOrInitDefaults, CardCheck_Step2_Access |
| +0x73 | 0x800DB057 | s8 | screen X offset, -7..7 | Screen_AdjustOffset, Gfx_SetVideoMode, Movie_Play |
| +0x74 | 0x800DB058 | s8 | screen Y offset, -8..8 | same |
| +0x75 | 0x800DB059 | u8 | default 2 (meaning not read) | Config_LoadOrInitDefaults |
| +0x76 | 0x800DB05A | u8 | flag bits (bit0 cleared at boot, toggled in Scene12_Step3_FadeOut) | |
| +0x77 | 0x800DB05B | u8 | default 0 | |
| +0x78..+0x7B | 0x800DB05C | u8[4] | default 1 per player (meaning not read) | |
| +0x7C..+0x93 | 0x800DB060 | u32[6] | saved Cup record: word 0 default 100, word 1 default low bits 0x5780; copied into `W->0x1C6C + p*0x18` | Cup_CopyRecordFromConfig, MatchEnd_Step7_RematchMenu |

**Default key table 0x80078124** (14 x u16): `0x40, 0x80, 0x40, 0xB0, 0x18, 0, 0` (layout A / CPU) then
`0x40, 0x40, 0x40, 0xB0, 0x18, 0x80, 0x20` (layout B). Config_LoadOrInitDefaults stores source entries 4 and 5 of
each group swapped (rows +0x28 then +0x20, +0x60 then +0x58), so layout B ends up as pickup 0x40, throw 0x40,
duck 0x40, jump 0xB0, slam 0x80, special 0x18, suplex 0x20. **This is the ROM source of "layout B" that
`input-and-throw.md` section 5 could not locate** (0x80078132..0x8007813F).

## 7. Match / world struct `W` = 0x800DB090 (additions to the known layout)

| offset | abs | type | meaning | seen in |
|---|---|---|---|---|
| +0x39 | 0x800DB0C9 | u8 | player count (set to 2 for the King fight) | Match_Phase1_Play, MatchEnd_Step0_Begin |
| +0x3A | 0x800DB0CA | s16 | node index of the current loader thread | Loader_Spawn, MatchIntro_SpawnStageLoader |
| +0x3C | 0x800DB0CC | u16 | **match phase**: 0 intro, 1 play, 2 end (index of table 0x80078E9C). The earlier note "1 while the match accepts input" is this value | Match_RunPhase |
| +0x40 | 0x800DB0D0 | u16 | step inside the phase (index of 0x80078EA8 / 0x80078EC8) | Match_Phase0_Dispatch, Match_Phase2_Dispatch |
| +0x44 | 0x800DB0D4 | s16 | secondary step counter | MatchIntro_StartStageLoad, MatchEnd_Step3 |
| +0x48 | 0x800DB0D8 | s32 | match countdown, decremented once per play frame; drawn /90 by Hud_DrawTimerPart0 | Match_Phase1_Play, Hud_DrawTimer* |
| +0x4C | 0x800DB0DC | s32 | delay timer of the intro steps (45 at start) | MatchIntro_Step0/1/3 |
| +0x50 | 0x800DB0E0 | s32 | stage id (BGM = Sound_Request(0x301 + stage)) | MatchIntro_Step1_WaitLoad, MatchIntro_SpawnStageLoader |
| +0x54 | 0x800DB0E4 | u32 | bit0: circular arena (radius 0x1770) instead of rectangle +/-0x1388 x +/-0x1D4C | Stage_IsOutsideArena, Match_ClampPlayersToArena |
| +0x58..+0x66 | | u8 | 12 colour bytes eased toward white in the scene-13 cutscene | Scene13_FadeLights |
| +0xD4 + i*0x80 | 0x800DB164.. | object[0x34] | **52 objects**, not only the 4 players (Obj_ReleaseAll / Obj_InitIndices loop to 0x34); obj+0x60 = own index, obj+0x48 parent, obj+0x68 s16 radius | Obj_InitIndices, Obj_ReleaseAll |
| +0x1AD4 + p*0x18 | 0x800DCB64.. | per-player stats | +4 s16 hearts (0 = out), +0x15 s8 character id (0xE = King, uses voice bank 0xF06E), +0x16 / +0x17 u8 keys of the voice-bank lookup | Match_Phase1_Play, Load_RequestVoiceBank |
| +0x1C44[p] | 0x800DCCD4 | u8[4] | player -> pad index (0,1,2,3 or 0,4,5,..) | CardCheck_Step1_Menu |
| +0x1C48 | 0x800DCCD8 | u32 | bit mask used by LoadThread_VoicesFromMask | Title_Step1_Main |
| +0x1C4C | 0x800DCCDC | u8 | game mode byte: 0xFF = practice (Start quits to the title) | Match_RunPhase, many |
| +0x1C4D | 0x800DCCDD | u8 | 6 selects BGM 0x308 instead of the stage BGM | MatchIntro_Step1_WaitLoad |
| +0x1C60[p] | 0x800DCCF0 | u16[4] | round score per player | MatchIntro_StartStageLoad, MatchEnd_ComputeRanks |
| +0x1C6C + p*0x18 | 0x800DCCFC | u32[6] per player | career record; word 0 = running total capped at 999999 | Score_AddRoundToTotal, Cup_CopyRecordFromConfig |
| +0x1CCD[p] | 0x800DCD5D | s8[4] | character id whose texture is loaded in slot p | LoadThread_PlayerTextures |
| +0x1CD1[p] | 0x800DCD61 | s8[4] | voice-bank index loaded for player p | Load_RequestVoiceBank |
| +0x1CDA / +0x1CDB | | u8 | counter bumped every 1800 play frames while +0x1CDB < 2 | Match_Phase1_Play |
| +0x1CDF | | u8 | when non-zero the intro skips the stage load | MatchIntro_Step0_Begin |

Tables: 0x80078E08 = 4 player colour words (0xA6BFBF, 0x4D4D4D, 0x9999BF, 0xA68080);
0x80078CF0 = 18 character ids in voice-bank order (0x1C, 0x23, 0x26, ...); 0x80080284 = u16 bank ids;
0x80010134 = sound commands {0x38, 0x39, 0x3A, 0x3B} (one per player slot).

## 8. Function-pointer / jump tables owned by this slice

| table | entries | indexed by | targets |
|---|---|---|---|
| 0x80078EA8 | 8 | `W->0x40` in phase 0 | MatchIntro_Step0..Step7 |
| 0x80078EC8 | 8 | `W->0x40` in phase 2 | MatchEnd_Step0..Step7 |
| 0x80078F38 | 32 | throttle counter | Gfx_ThrottleNop x31, Gfx_DrawSyncWait |
| 0x80078FB8 | 4 | tex-anim def type | TexAnim_Type0 (x2), Type2, Type3 |
| 0x80078FC8 | 4 | sprite flip mode | Spr_SetUV_* |
| 0x80010010 | 5 (jump table) | `g->0x388` in scene 10 | Continue_Step0..4 |
| 0x80010024 | 6 (jump table) | `g->0x388` in scene 12 | Scene12_Step0..3, Cup_StepFinish, 0x80037714 |
| 0x800100BC | 7 (jump table) | `g->0x388` in scene 14 | Scene14_Step0..4, Cup_StepFinish, Scene14_Step6 |
| 0x80010144 | 0x21 (jump table) | char - 0x20 | Text8_MapChar cases |
| 0x800101C8, 0x800102B8, 0x80010478 | jump tables | sound command / SFX class / bank id - 0xF001 | inside Sound_Command, Sound_PlaySfx, Sound_LoadBank |

## 9. Sound

Sound_Request(id) ranges: `< 0x100` Sound_Command, `0x100..0xFFF` Sound_PlayMusic, `0x1000..0xEFFF`
Sound_PlaySfx, `>= 0xF000` Sound_LoadBank. For SFX ids (0x1000..0xA000) Sound_Request also keeps the last three
ids in 0x8009DD4C / 0x8009DD50 / 0x8009DD54.

| address | what |
|---|---|
| 0x8007A490 | bank table, 0x7D records x 0x2C: id, name ("ANTO", "CATH", "CHIBI", "CURRY", ...), CD positions/sizes |
| 0x8007B9E4 | music table, 0x28-byte records: id 0x101 "SELECT.SEQ", 0x102 "SHOP.SEQ", 0x301 "SD_XA_PRACTICE", 0x302 "SD_XA_GRASS", ... |
| 0x8007C074 | SFX table, 0x17F records x 0x2C: id (0x1001 "sd_pause", 0x1002 "sd_select", 0x1003 "sd_deside", ...), bank / program / tone, volumes |
| 0x8009DEB0 | s16 SEQ access handles, indexed by 0x8009DEBC (gp+0x1F4, current sequence, 0 = none) |
| 0x800DE7E8.. | ids of the loaded banks (13 words); 0x800DDF5C.. / 0x800DE7EC.. VAB ids per slot |
| 0x801A7E30, 0x801A8A60, 0x801ABB20, 0x801AC750 | bank load addresses used by the Sound_LoadBank_Slot helpers |
| 0x8009DD28 (gp+0x60) | sound loader state byte (Sound_LoadBank refuses while 0x33..0x4D) |
| 0x8009DF34 (gp+0x26C) | pending bank request id |

## 10. Movie (boot FMV)

State struct pointer at 0x8009DE6C (gp+0x1A4), struct at 0x80148000 (0x804 bytes cleared):
`+0x10 ptr decoded-image buffer`, `+0x14 RECT[2] frame rects`, `+0x24 buffer index`, `+0x28 RECT current slice`,
`+0x30 frame-done flag`, `+0x34 end-of-stream flag` (Movie_StreamEndCb), `+0x3C / +0x40 frame width / height`,
`+0x44 frame number`, `+0x48 ring buffer` (StSetRing(.., 0x4D sectors)). Stream ends at frame 0x8C
(StSetStream(1, 1, 0x8C, 0, cb)). 0x800DE760 = flag that makes the DCT-out callback call StCdInterrupt.
