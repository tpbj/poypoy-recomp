# PsyQ SDK and BIOS function identification

> **Research notes.** Written while the port was being brought up and tested; kept
> because later bot / NPC work and a readable-source effort will need them. Function names are
> the names in `symbols.toml` and are informed guesses unless a line says *observed* or
> *confirmed*. One-off scripts and screenshots these notes mention were not kept in the public
> tree. The organised summary is [GAME_INTERNALS.md](../GAME_INTERNALS.md).

Scope: boot executable `disc/SLUS_004.86` only (load 0x80010000, text 0x8E000, entry 0x8005832C).
Everything here is **static analysis**. Nothing was built, recompiled or run. Nothing outside
`notes/symbols/` was written. `proposed_symbols.toml` is a proposal; it is **not** merged into `symbols.toml`.

## 1. Result in numbers

| | count |
|---|---|
| Analyzer functions (analysis.json) | 1525 (876 game range, 642 SDK range, 7 false starts in data after 0x80077BF8) |
| Proposed `[[func]]` entries | **729** |
| — `confirmed` | **554** (all SDK) |
| — `guessed` | **175** (87 SDK, 88 game) |
| SDK-range functions with a proposal | 641 of 642 (the 642nd is the entry PC, already `BootEntry` in symbols.toml) |
| Game-range functions with a proposal | 88 of 876 |
| BIOS A0/B0/C0 thunks | 45 of 45 named and confirmed; every PsyQ signature name agrees with the analyzer's `bios_call` tag |

Confirmed entries by evidence class:

| class | count | meaning |
|---|---|---|
| whole object | 516 | the complete `.text` of one PsyQ object matches at exactly one image location (relocated bytes masked) and the address is one of its public labels |
| whole function | 37 | one function slice of an object matches at exactly one location, ≥32 fixed bytes, no competing object |
| reloc-resolved | 1 | `SpuWrite`: S_W.OBJ/S_R.OBJ are byte-identical apart from one call; the call target is the confirmed `_spu_write` |

Guessed SDK entries (87):

| class | count | why not confirmed |
|---|---|---|
| order alignment | 30 | LIBSND functions whose bytes differ from every signature build; named by position between byte-matched neighbours in the PsyQ 3.3 object label order (24 are large enough to score: opcode-sequence similarity to the same-named 3.3/3.4/3.5 function is ≥0.94 for 22 of them, 0.77 for `SpuVmKeyOn`, 0.55 for `SpuVmSetVol`; the other 6 are 2–8 instruction stubs/wrappers) |
| static/“part” | 34 | function starts inside an exactly matched object that have no public label; synthetic names `lib_OBJ_sub_ADDR` / `lib_OBJ_part_ADDR` |
| manual | 11 | tiny wrappers/getters whose byte pattern is ambiguous; resolved by callee + position (see notes) |
| ambiguous slice | 7 | function slice unique in image but present in several objects |
| ambiguous/tiny object | 3 | `GsSortObject4` (identical code to `GsSortObject4J`), `StSetMask`, `SpuVmDamperOn` (too little fixed content) |
| unidentified | 2 | 0x8006ED98, 0x8006EDAC (20-byte helpers in the LIBSND SSINIT area) |

Per library (confirmed / guessed): LIBAPI 38/0, LIBC 7/0, LIBCARD 8/0, LIBPRESS 22/0, LIBGPU 96/0, LIBGS 36/8,
LIBGTE 127/13, LIBCD 56/1, LIBETC 28/0, LIBSND 96/49, LIBSPU 36/2, LIBTAP 3/14, startup 1/0.

## 2. SDK version

Strings in the image:

- `$Id: sys.c,v 1.116 1995/12/01 07:03:58 suzu Exp $` (libgpu)
- `$Id: bios.c,v 1.71 1995/12/01 08:36:19 makoto Exp $` (libcd)
- `$Id: intr.c,v 1.73 1995/11/10 05:29:40 suzu Exp $` (libetc)
- `$Id: ut_f.c,v 1.3 1995/08/23 06:29:32 ayako Exp $` (libsnd)
- `PS-X Control PAD Driver  Ver 3.0` (in data at 0x8009DC8C; nothing in the text references it directly)

Signature evidence (whole objects matched per library, `objects/bytes`, from `match_psyq.py`):

| library | 3.3 | **3.4** | 3.5 |
|---|---|---|---|
| LIBGPU | 1/592 | **3/13832** | – |
| LIBCD | 11/6116 | **13/14912** | 8/1024 |
| LIBGS | 21/7700 | **24/12108** | 14/2572 |
| LIBGTE | 26/22556 | 25/22172 | 27/13620 |
| LIBSPU | 23/7216 | **25/11984** | 20/3356 |
| LIBETC | 5/3316 | 5/3316 | 3/1204 |
| LIBPRESS | 2/2388 | **4/4264** | – |
| LIBTAP | – | 1/4656 | 1/4656 |
| LIBSND | **32/8716** | 4/128 | 32/5132 |

Conclusion: the game is linked against **PsyQ 3.4-level libraries** (libgpu/libcd/libgs/libspu/libpress/libetc/libapi/
libcard/libtap all match the 3.4 set as whole objects), except **LIBSND, which is a build between the 3.3 and 3.4
signature sets**: monolithic `VMANAGER.OBJ`/`SSINIT.OBJ` and old names (`SeqPlay`, `Snd_play`, `GetMetaEvent`) as in 3.3,
but several functions differ from both. LIBSND names therefore use the 3.3 spelling.
The multitap library (LIBTAP `InitTAP`/`StartTAP`) is used instead of `InitPAD`/`PadInit`.

## 3. Method

Scripts in `notes/symbols/scripts/` (run in this order from `notes/symbols/`; `mdis.py` needs
`PYTHONPATH=<workspace>/tools/pytools` for capstone, the others are stdlib only):

1. `match_psyq.py` — loads every object signature from `vendor/psx_psyq_signatures` (git clone of
   lab313ru/psx_psyq_signatures, commit e9e46e7, all 16 SDK versions 2.6–4.7), turns it into a byte regex with `??`
   wildcards for relocated bytes and finds all 4-aligned matches in the image → `work/sigmatch.json`. ~30 s.
2. `match_funcs.py` — same, but per function slice (object split at its non-local labels) → `work/funcmatch.json`. ~3 min.
3. `build_sdk_names.py` — per address picks the strongest evidence (whole object > function slice > ambiguous),
   prefers 3.4 then 3.3, drops foreign hits that fall inside an exactly matched object, refuses `confirmed` when
   identical code carries different names, and attaches the analyzer's BIOS tag.
4. `refine_sdk_names.py` — LIBSND order alignment, opcode-sequence similarity as corroboration, and 12 documented
   manual resolutions (table `MANUAL` in the script).
5. `game_names.py` — curated game-side names (table `CURATED`, each with its evidence) plus the two handler tables.
6. `build_proposed.py` — writes `proposed_symbols.toml`, `extra_labels.tsv`, `sdk_address_map.tsv`; validates C
   identifiers, unique names/pcs, every pc is an analyzer function start, TOML parses.
7. `string_check.py` — independent cross-check: every rodata string of the form `Name:`/`Name(` is traced to the
   function that references it. **14 of 14** strings that spell a function name land on the function the signatures
   named (`ResetGraph`, `SetGraphReverse`, `SetGraphDebug`, `DrawSyncCallback`, `SetDispMask`, `DrawSync`, `ClearOTag`,
   `ClearOTagR`, `DrawOTag`, `PutDrawEnv`, `PutDispEnv`, `CD_init`, `CdInit`); the other rows are strings whose
   prefix is not a symbol (`tpage:` → `DumpTPage`, `VSync: timeout` → `v_wait`, …). No contradiction found.

Helpers: `common.py` (image loader, minimal MIPS field decoder), `xrefs.py` (linear constant propagation to find
absolute data references that analysis/refs.json misses, e.g. `base[idx].field`), `mdis.py` (annotated disassembly).

Naming conventions in the TOML:

- PsyQ names verbatim, except names that collide with host libc identifiers get a `psx_` prefix (`psx_printf`,
  `psx_open`, `psx_read`, `psx_memcpy`, `psx_rand`, `psx_exit`, …) because `psx_symbols.h` emits
  `#define func_XXXXXXXX <name>`.
- Per-object static copies are suffixed with the object (`memclr_INTR`, `memclr_INTR_DMA`, `memclr_INTR_VB`).
- 0x8005832C (entry) is left out because `symbols.toml` already calls it `BootEntry`; its PsyQ labels
  (`stup2`/`__SN_ENTRY_POINT`) and the non-function labels `stup1`/`stup0` are in `extra_labels.tsv`.

## 4. Address map

| range | content |
|---|---|
| 0x80010000–0x80011A0C | rodata (SDK debug strings, game strings, jump tables) |
| 0x80011A0C–0x80058324 | **game code** (876 analyzer functions; `main` is the first one) |
| 0x80058324–0x80077BF8 | **SDK code** (642 analyzer functions) |
| 0x80077BF8–0x8009E000 | data (handler tables from 0x80078E18, key-config defaults at 0x80078124, …). The 7 analyzer “functions” at 0x8007D5C0+ are data. |

SDK blocks in link order (`sdk_address_map.tsv` has the per-object breakdown):

| range | library |
|---|---|
| 0x80058324–0x800583E8 | startup (2MBYTE.OBJ: `__main`, entry, `jal main`) |
| 0x800583E8–0x80058788 | LIBAPI / LIBC / LIBCARD BIOS thunks, `SetRCnt` family, `_card_clear` |
| 0x80058788–0x80059850 | LIBPRESS (MDEC) + `printf`/`exit` thunks |
| 0x80059850–0x8005CE68 | LIBGPU (SYS, PRIM, EXT) |
| 0x8005CE68–0x8005F5A4 | LIBGS |
| 0x8005F5A4–0x80064C50 | LIBGTE (incl. `GsTMDfast*`, `rsin`/`rcos`, `RotMatrix*`) |
| 0x80064C50–0x800686B0 | LIBCD (incl. streaming `St*`) |
| 0x800686B0–0x80069404 | LIBETC (interrupt/VSync) + exception thunks |
| 0x80069404–0x80073B18 | LIBSND |
| 0x80073B18–0x80076998 | LIBSPU |
| 0x80076998–0x80077BC8 | LIBTAP (multitap pad driver; `InitTAP` 0x80077B5C, `StartTAP` 0x80077B7C, `StopTAP` 0x80077B9C) |
| 0x80077BC8–0x80077BF8 | LIBAPI thunks `PAD_dr`, `SysDeqIntRP`, `SysEnqIntRP` |

No unique whole-object signature hit lies in the game range.

## 5. Shortlist: controller path and main loop (all **guessed**, from disassembly only)

### 5.1 Data layout derived from the code

- `g` = game state struct at **0x800CE2AC** (`$s0` in `main`).
  - `g+0x284 + i*0x14` (0x800CE530…), i = 0..7: per-pad state. `+0` held, `+4` previous held, `+0xC` pressed edge,
    `+0x10` released edge. **Active-high**: `held = ~(buf[2]<<8 | buf[3])`, so Select 0x0100, Start 0x0800, Up 0x1000,
    Right 0x2000, Down 0x4000, Left 0x8000, L2 0x01, R2 0x02, L1 0x04, R1 0x08, Triangle 0x10, Circle 0x20,
    **Cross 0x40**, Square 0x80. The upper 16 bits of `held` are all ones (32-bit NOR). Pad index = port*4 + multitap slot.
  - `g+0x328[port]` (s16): index of the pad handler for that port; `g+0x32C[port]`: pointer to the raw pad buffer.
  - `g+0x380` (0x800CE62C): scene id; `g+0x384` (0x800CE630): scene-finished flag; `g+0x39C` (0x800CE648): restart
    request; `g+0x3A0[pad]`: soft-reset hold counter; `g+0x3B0`: paused-by-player (0 = running).
- Raw pad buffers handed to `InitTAP`: **0x800DCEAC** (port 1, 0x22 bytes) and **0x800DCECE** (port 2).
- `W` = match/world struct at **0x800DB090**:
  - `W+0x00/+0x08/+0x10/+0x18/+0x20/+0x28/+0x30` : seven arrays of 4×u16 **per-player button masks** (key config).
    `Match_SetupDefaults` (0x8001F344) fills them from the table at 0x80078124 = `0x40, 0x80, 0x40, 0xB0, 0x18, 0, 0`
    (so +0x00 = Cross, +0x08 = Square, +0x10 = Cross, +0x18 = Square|Circle|Triangle).
  - `W+0x39` (0x800DB0C9): player count; `W+0x3C` (0x800DB0CC): 1 while the match accepts input.
  - `W+0xD4 + p*0x80` (0x800DB164…): player struct `P`; `P+0x54` → actor; `P+0x60` player number; `P+0x78` carried object.
    Actor: `+0x42` state id, `+0x44` sub-phase, `+0x4A`/`+0x0E` flag words, `+0x50`/`+0x52` counters.
  - `W+0x1BF4 + p*0x14` (0x800DCC84…): controller record; `+6 == -1` means human; CPU players get synthetic
    held/pressed in `+0xC`/`+0x10`.
  - `W+0x1C44[p]` (0x800DCCD4…): pad index used by player p.

### 5.2 Per-frame controller path

| pc | proposed name | role |
|---|---|---|
| 0x800126EC | `Game_InitSystem` | `InitTAP(0x800DCEAC,0x22,0x800DCECE,0x22)`, `StartTAP` |
| 0x80012818 | `Game_InitVideoAndState` | picks pad handler index per port from the controller ID byte |
| 0x80011A0C | `main` | each frame: `jalr table[g->0x328[0]](g,0)` and `(g,1)` (table 0x80078E18, entries 0–4) |
| 0x800132EC | `PadHandler_Digital` | writes held/previous/pressed/released for pad port*4 |
| 0x800133EC / 0x80013584 | `PadHandler_Multitap` / `Pad_ReadMultitapSlot` | same per multitap slot |
| 0x800134E4 | `Pad_ClearPort` | no pad / unknown pad |
| 0x80013600 | `Pad_CheckSoftReset` | Select+Start for 60 frames |
| 0x80013738 | `Pad_TestButtons` | `(pad, useHeld, mask)` |
| 0x80013798 | `Game_CheckPause` | Start → pause |
| **0x800296E8** | **`Player_Update`** | **fetches held/pressed for one player (human pad or CPU record) and calls the player state handler `table 0x80078FE8[actor->0x42](P, actor, held, pressed)`** |
| 0x800353EC | `Cpu_UpdateInput` | fills the CPU controller record |
| **0x800299B4** | **`PlayerState_00_Normal`** | walking; `held & W[0x00][p]` → grab → state 1; `held & W[0x10][p]` → state 7; `pressed & W[0x18][p]` → state 14 |
| **0x80029F88** | **`PlayerState_01_CarryThrow`** | **prime throw-charge candidate**: tests the grab mask on held and pressed, counters actor+0x50 (+2 per press / +5) and actor+0x52, flag 0x200 in actor+0x4A when the button is released, sub-phase actor+0x44 |
| 0x8002A2C8 | `PlayerState_02` | also tests the grab mask on held |
| 0x8002A3C8, 0x8002A934 | `PlayerState_03`, `_04` | read `W[0x00]` and `W[0x08]` masks |
| 0x8002AB50 | `PlayerState_07` | reads `W[0x10]` mask |
| 0x8002B394 | `PlayerState_17` | reads `W[0x18]` mask |
| 0x8002BA4C / 0x8002B834 | `Player_FindGrabTarget` / `…2` | called when the grab button is held |
| 0x8002B668 / 0x8002B7C0 | `Dpad_ToAngle` / `Angle_StepToward` | steering helpers |
| 0x8002F6C0 | `Player_SetAnim` | `(P, animId)` |

`PlayerState_00..42` are all 43 entries of table 0x80078FE8 (41 distinct functions; states 27, 29 and 40 share one). Because buttons are compared
against per-player mask arrays rather than constants, **splitting the overloaded buttons may be possible largely by
changing the masks in `W+0x00..+0x30` / the default table 0x80078124**, with code changes confined to
`PlayerState_00_Normal` and `PlayerState_01_CarryThrow`. This is a hypothesis from static reading.

Other pad readers (menus etc., they read pad 0 or index the pad array directly): 0x80011F0C, 0x80011F60, 0x80019E68,
0x8001AF14, 0x8001BA4C, 0x8001BBEC, 0x8001C0A4, 0x8001C7F0, 0x8001CC50, 0x8001DF4C, 0x8001E1A4, 0x8001E70C,
0x8001EC94, 0x8001F124, 0x8001F878, 0x80020BC8, 0x800215B0, 0x80021724, 0x80021F34, 0x80022718, 0x80022C58,
0x80023554, 0x80024444, 0x8003BDD0, 0x80049374, 0x80049774, 0x8004A148, 0x8004A7EC, 0x8004AD48, 0x8004B2A0,
0x8004B910, 0x8004BD84, 0x8004C770, 0x8004DC24, 0x8004E33C, 0x8004E42C, 0x8004E588, 0x8004E6D8, 0x8004EFA4,
0x8004F9C4, 0x8005007C, 0x800502D8, 0x80050538, 0x80051D4C, 0x80052284, 0x80052750, 0x80052F28, 0x80053204
(`python3 scripts/xrefs.py 0x800CE530:0x800CE5D0`).

### 5.3 Main loop / mode state machine

`main` (0x80011A0C): `__main`; `Game_InitSystem`; one more init (0x80013070); then an outer restart loop
(`Sound_Request(0xF)`, `Game_InitVideoAndState(g)`) around the frame loop:

1. `GsClearOt` ×2, `GsSetWorkBase`
2. not paused → **`Game_RunScene(g)`** (0x80011FD0): `jalr table 0x80078E2C[g->0x380]`, 17 scene handlers
   `Scene_00_Handler` … `Scene_16_Handler` (0x80012094 … 0x80012664, 0x80024444). Each calls one scene body and
   advances `g->0x380` when `g->0x384` is set. Scene bodies: 0→0x800228FC, 1→0x8001EAE0, 2→0x80021E64, 3→0x800491E4,
   4→0x8001A3B4, **5→0x80019E68 `Match_RunPhase`**, 6→0x8001F124/0x8001EA6C, 7→0x8004E8B4, 8→0x8004C53C, 9→0x8004D994,
   10→0x8001DCD4, 11→0x8004E168, 12→0x8001F56C, 13→0x80020BC8, 14→0x80021358, 15→0x80022EA8.
   paused → 0x80045618 / 0x80011F0C instead.
3. 0x80014BA8, `Task_RunSlots` (0x80014534), optional 0x80055368/0x80055AC8/0x80053B34 when `g->4` is set
4. 0x80011D94, 0x80011CA8 (calls `ResetGraph`/`PutDispEnv`: display flip), `Sound_FrameUpdate` (0x800279C8)
5. the two pad handlers (5.2), `Game_CheckPause`, 0x80011DFC; loop while `g->0x39C == 0`

In-match chain: `main → Game_RunScene → Scene_05_Handler → Match_RunPhase (table 0x80078E9C) → Match_Phase1_Play
(0x80019F0C) → Player_Update(p) → PlayerState_NN`.

The game also uses BIOS threads (`OpenTh` 1 call site, `ChangeTh` 32) — e.g. 0x8002408C switches thread; loaders
probably run as coroutines. Not analysed further.

### 5.4 The handler-pointer block at 0x80078E18 (useful for analysis/indirect.json)

0x80078E18–0x80079480 is 410 consecutive function pointers: many small tables laid end to end. Sub-table bases and
the function that indexes them (from `xrefs.py 0x80078E18:0x80079480`):

`0x80078E18` pad handlers ← main, 0x80023554 · `0x80078E2C` scenes ← Game_RunScene · `0x80078E70` ← 0x800491E4 ·
`0x80078E9C` ← Match_RunPhase · `0x80078EA8` ← 0x8001A408 · `0x80078EC8` ← 0x8001B5A4 · `0x80078EE8` ← 0x8004E8B4 ·
`0x80078F20`, `0x80078F2C` ← 0x8004E168 · `0x80078F38` ← 0x80013AD0, 0x80013B40, 0x80014280, 0x800143F0 ·
`0x80078FB8` ← Task_RunSlots · `0x80078FC8` ← 0x80014DB0, 0x80015048 · `0x80078FD8` ← 0x8004C53C ·
**`0x80078FE8` player states ← Player_Update** · `0x80079094` (player absent/out states) ← Player_Update ·
`0x800790BC` ← 0x80038D44, 0x80039E18 · `0x80079140`, `0x80079208` ← 0x80037E18 · `0x800791DC` ← 0x800387A8 ·
`0x8007926C` ← 0x8003A758 · `0x80079280` ← 0x80042184 · `0x80079294` ← 0x800421C4 · `0x800792A8` ← 0x80042D24 ·
`0x800792BC` ← 0x8005621C, 0x80056914 · `0x800792D0` ← 0x80056A44 · `0x800792E4`, `0x80079354` ← 0x800322EC ·
`0x800792F4` ← 0x80043EB8 · `0x80079318` ← 0x80043208 · `0x80079330` ← 0x80043CB8 · `0x80079348` ← 0x8003A244 ·
`0x80079374` ← 0x80032FE8 · `0x80079384` ← 0x80033A58 · `0x800793A4` ← 0x80034388 ·
`0x800793B8` (CPU AI states) ← Cpu_UpdateInput · `0x800793F4` ← 0x80034AFC · `0x80079418` ← 0x80030A0C ·
`0x80079438` ← 0x800572FC · `0x8007944C` ← 0x80051E2C.

All 410 targets are already analyzer function starts; no new seeds are proposed here.

## 6. What is NOT verified

- **No runtime verification of anything.** No build, no recompiler run, no game run, no debugger session. Every game
  name, struct offset, button meaning and “throw charge” interpretation in §5 comes from reading MIPS and is a
  hypothesis; the semantic labels (“grab”, “carry/throw”, “Normal”, “scene”) are the least certain part.
  In particular I did not establish which actor field is the throw power, nor what states 7 and 14 are.
- `main` is marked `guessed` to respect the “confirmed = exact signature or BIOS thunk” rule, although it is the
  relocated `jal` target of the exactly matched startup object.
- The signature set is third-party data (lab313ru/psx_psyq_signatures); I did not compare it with original Sony
  libraries. “Confirmed” means “bytes equal that set’s object with relocations masked, at exactly one place”.
  Masked relocation fields are not checked, so two SDK functions with identical code and different data/callee would
  be indistinguishable; the two such collisions found were handled (`GsSortObject4`/`GsSortObject4J` stays guessed;
  `SpuRead`/`SpuWrite` was resolved to `SpuWrite` through its callee).
- The 37 function-level LIBSND matches are exact against the 3.3 (some 3.4/3.5) function bytes, but the game’s LIBSND
  build itself is not in the set; the 30 order-aligned LIBSND names and 11 manual names are guesses with the stated
  evidence. `Snd_crescendo` (0.75), `Snd_decrescendo` (0.63), `SpuVmKeyOn` (0.77) and `SpuVmSetVol` (0.55) have the
  weakest similarity.
- The 34 `*_sub_*` / `*_part_*` names are placeholders; some `_part_` addresses are probably labels inside
  hand-written GTE assembly rather than real functions (analyzer function boundaries were taken as given).
- The exact PsyQ release is inferred (“3.4-level, LIBSND between 3.3 and 3.4”); no `Library Programs` version string
  exists in the image, and the pad-driver string “Ver 3.0” is not referenced from text.
- 788 game-range functions remain unnamed. Memory-card code (functions referencing `bu00:` strings: 0x800131F4,
  0x800197C0, 0x80019D28, 0x8004BB80, 0x8004BEF4, 0x8004C0DC, 0x8004C228, 0x8004C29C), the menu scenes and the
  thread/coroutine use were only located, not analysed.
- Overlays / code loaded from disc after boot were not examined; `analysis/indirect.json` was not worked on.
- `tools/sync_symbols.py` was not run against the proposal (it would write `psx_symbols.h`); the proposal was only
  checked for TOML validity, C-identifier names, unique names and unique pcs.
